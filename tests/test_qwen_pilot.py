import json
import os
import stat
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import qwen_pilot as q

CFG = json.loads((q.ROOT / "config/qwen-pilot.json").read_text())


class QwenPilotTest(unittest.TestCase):
    def test_silence_and_short_interjection(self):
        self.assertEqual(q.spans([0]*30, 15360, CFG), [])
        self.assertEqual(q.spans([0, 1, 0], 1300, CFG), [[0, 1300]])

    def test_bounds_and_pauses(self):
        for scores in ([1]*3000, [1]*720 + [0]*16 + [1]*700, [1]+[0]*120+[1]):
            end = len(scores)*512 - 3
            segments = q.spans(scores, end, CFG)
            self.assertEqual(segments[0][0], 0)
            self.assertEqual(segments[-1][-1], end)
            self.assertTrue(all(0 < b-a <= 24*q.RATE for a, b in segments))
            self.assertTrue(all(a[1] <= b[0] for a, b in zip(segments, segments[1:])))

    def test_patch(self):
        pairs = [("欧姆LX", "oMLX"), ("Fast API", "FastAPI")]
        raw = "欧姆LX 不用 Fast API"
        self.assertEqual(q.patch(raw, pairs, {"accept": [0, 1]}), "oMLX 不用 FastAPI")
        self.assertEqual(q.patch(raw, pairs, {"accept": []}), raw)
        for ids in ([True], [-1], [2], [1,1]):
            with self.assertRaises(ValueError):
                q.patch(raw, pairs, {"accept": ids})
        with self.assertRaises(ValueError):
            q.patch(raw*2, pairs, {"accept": [0]})
        with self.assertRaises(ValueError):
            q.patch(raw, pairs + [("Fast", "FAST")], {"accept": [1,2]})

    @patch.object(q, "post")
    def test_loopback_contract(self, post):
        post.return_value = {"text": "Fast API"}
        raw = q.transcribe(bytes(32000), CFG, ["FastAPI"])
        self.assertIn(b'RIFF', post.call_args.args[2])
        self.assertIn(b'name="prompt"', post.call_args.args[2])
        post.return_value = {"choices": [{"finish_reason": "stop",
                                          "message": {"content": '{"accept":[0]}'}}]}
        pairs = [(raw, "FastAPI")]
        self.assertEqual(q.review(raw, "", pairs, CFG), "FastAPI")
        self.assertFalse(json.loads(post.call_args.args[2])["chat_template_kwargs"]["enable_thinking"])
        post.return_value["choices"][0]["finish_reason"] = "length"
        with self.assertRaises(ValueError):
            q.review(raw, "", pairs, CFG)

    def test_decode_records_tail_warnings_without_xerror(self):
        tail = (b"[aac @ 0x1] Input buffer exhausted before END element found\n"
                b"[aist#0:0/aac @ 0x2] [dec:aac @ 0x3] Error submitting packet to decoder: Invalid data found when processing input\n")
        proc = SimpleNamespace(returncode=0, stdout=b"pcm", stderr=tail)
        with patch.object(q.subprocess, "run", return_value=proc) as run:
            pcm, warnings = q.decode(q.Path("sample.aac"))
        self.assertEqual(pcm, b"pcm")
        self.assertEqual(len(warnings), 2)
        command = run.call_args.args[0]
        self.assertNotIn("-xerror", command)
        self.assertIn("-protocol_whitelist", command)
        with patch.object(q.subprocess, "run",
                          return_value=SimpleNamespace(returncode=183, stdout=b"", stderr=b"err")):
            with self.assertRaises(ValueError):
                q.decode(q.Path("sample.aac"))

    def test_validate_config_rejects_bad_shapes_and_types(self):
        self.assertEqual(q.validate_config(CFG), ["oMLX", "FastAPI", "Qwen3-ASR"])
        bad = [
            None, {}, {**CFG, "extra": 1},
            {**CFG, "asr_port": "18421"}, {**CFG, "asr_port": True}, {**CFG, "llm_port": 0},
            {**CFG, "asr": ""}, {**CFG, "threshold": True}, {**CFG, "threshold": 0},
            {**CFG, "pause_ms": 480.0}, {**CFG, "max_seconds": 24.0},
            {**CFG, "pause_ms": -1}, {**CFG, "pad_ms": -1}, {**CFG, "max_seconds": 0},
            {**CFG, "prompt": 1}, {**CFG, "review": "true"},
            {**CFG, "review_mode": "bad"}, {**CFG, "review_mode": 1},
            {**CFG, "aliases": []}, {**CFG, "aliases": {"a": 1}},
            {**CFG, "aliases": {f"k{i}": f"v{i}" for i in range(25)}},
            {**CFG, "aliases": {f"k{i}": f"v{i}" for i in range(17)}},
            {**CFG, "aliases": {"": "x"}}, {**CFG, "aliases": {"a": "x\ny"}},
        ]
        for cfg in bad:
            with self.subTest(cfg=cfg), self.assertRaises(ValueError):
                q.validate_config(cfg)

    def test_detect_rejects_wrong_vad_digest_before_imports(self):
        with TemporaryDirectory() as folder:
            bad = q.Path(folder) / "vad.onnx"
            bad.write_bytes(b"not vad")
            with self.assertRaises(ValueError):
                q.detect(b"", bad, CFG)

    def test_post_loopback_contract_and_http_error(self):
        class Response:
            def __init__(self, status, payload):
                self.status = status
                self.payload = payload
            def read(self, _limit):
                return self.payload
        class Conn:
            def __init__(self):
                self.closed = False
            def request(self, method, path, body, headers):
                self.request_args = (method, path, body, headers)
            def getresponse(self):
                return self.response
            def close(self):
                self.closed = True
        with patch.dict(os.environ, OMLX_API_KEY="secret"):
            conn = Conn()
            conn.response = Response(200, b'{"ok": true}')
            with patch.object(q.http.client, "HTTPConnection", return_value=conn) as connection:
                self.assertEqual(q.post(18421, "audio/transcriptions", b"body", "text/plain"),
                                 {"ok": True})
            connection.assert_called_once_with("127.0.0.1", 18421, timeout=120)
            self.assertEqual(conn.request_args, ("POST", "/v1/audio/transcriptions", b"body",
                                                 {"Authorization": "Bearer secret",
                                                  "Content-Type": "text/plain"}))
            self.assertTrue(conn.closed)
            failed = Conn()
            failed.response = Response(401, b"")
            with patch.object(q.http.client, "HTTPConnection", return_value=failed):
                with self.assertRaises(ValueError) as error:
                    q.post(18422, "chat/completions", b"{}")
            self.assertIn("HTTP 401", str(error.exception))
            self.assertTrue(failed.closed)

    @patch.object(q, "post")
    def test_review_rejects_malformed_responses(self, post):
        pairs = [("Fast API", "FastAPI")]
        for response in (
            {}, {"choices": []}, {"choices": [None]},
            {"choices": [{"finish_reason": "stop"}]},
            {"choices": [{"finish_reason": "stop", "message": {"content": None}}]},
            {"choices": [{"finish_reason": "stop", "message": {"content": "not json"}}]},
            {"choices": [{"finish_reason": "stop", "message": {"content": '{"accept": 1}'}}]},
        ):
            post.return_value = response
            with self.subTest(response=response), self.assertRaises(ValueError):
                q.review("Fast API", "", pairs, CFG)

    @patch.object(q, "post")
    def test_transcribe_rejects_malformed_response(self, post):
        for response in ({}, {"text": None}, {"text": 1}, []):
            post.return_value = response
            with self.subTest(response=response), self.assertRaises(ValueError):
                q.transcribe(bytes(32000), CFG, [])

    def test_default_config_disables_prompt_and_enables_always_review(self):
        self.assertIs(CFG["prompt"], False)
        self.assertEqual(CFG["review_mode"], "always")
        self.assertEqual(CFG["threshold"], 0.35)

    def test_run_success_saves_report_and_suggestions(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "prompt": True, "review_mode": "aliases"}))
            args = SimpleNamespace(audio=audio, config=config,
                                   vad=None, vad_only=False)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(64), [])), \
                 patch.object(q, "detect", return_value=[[0, 32], [32, 64]]), \
                 patch.object(q, "transcribe", side_effect=["Fast API 接口", "无关文本"]) as transcribe, \
                 patch.object(q, "review", return_value="FastAPI 接口") as review:
                q.run(args)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            self.assertEqual([r["raw"] for r in report["segments"]], ["Fast API 接口", "无关文本"])
            self.assertEqual(report["segments"][0]["suggestion"], "FastAPI 接口")
            self.assertNotIn("suggestion", report["segments"][1])
            self.assertEqual(report["segments"][0]["start_sample"], 0)
            self.assertEqual(report["segments"][1]["end_sample"], 64)
            self.assertEqual(report["decode_warnings"], [])
            self.assertEqual(transcribe.call_args_list[0].args[2], ["oMLX", "FastAPI", "Qwen3-ASR"])
            review.assert_called_once()
            evidence = base / "evidence"
            self.assertEqual(stat.S_IMODE(evidence.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(next(evidence.glob("*.json")).stat().st_mode), 0o600)

    def test_run_without_prompt_or_review_skips_them(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            cfg = {**CFG, "prompt": False, "review": False}
            config = base / "pilot.json"
            config.write_text(json.dumps(cfg))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(64), [])), \
                 patch.object(q, "detect", return_value=[[0, 64]]), \
                 patch.object(q, "transcribe", return_value="Fast API") as transcribe, \
                 patch.object(q, "review") as review:
                q.run(args)
            self.assertEqual(transcribe.call_args.args[2], [])
            review.assert_not_called()

    def test_run_records_asr_failure_and_empty_output(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            args = SimpleNamespace(audio=audio, config=q.ROOT / "config/qwen-pilot.json",
                                   vad=None, vad_only=False)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(64), [])), \
                 patch.object(q, "detect", return_value=[[0, 32], [32, 64]]), \
                 patch.object(q, "transcribe", side_effect=[ValueError("HTTP 500"), ""]), \
                 patch.object(q, "review") as review:
                with self.assertRaises(SystemExit) as status:
                    q.run(args)
            self.assertEqual(status.exception.code, 2)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            self.assertEqual(report["segments"][0]["status"], "asr_failed:ValueError")
            self.assertEqual(report["segments"][0]["review_skipped"], "asr_failed")
            self.assertEqual(report["segments"][1]["status"], "empty_review")
            self.assertEqual(report["segments"][1]["review_skipped"], "empty")
            review.assert_not_called()

    def test_run_rejects_unsafe_paths_and_bad_config(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps(CFG))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)
            bad_config = base / "bad.json"
            bad_config.write_text(json.dumps({**CFG, "asr_port": "x"}))
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"):
                with self.assertRaises(ValueError):
                    q.run(SimpleNamespace(audio=audio, config=bad_config, vad=None, vad_only=False))
                with self.assertRaises(ValueError):
                    q.run(SimpleNamespace(audio=q.ROOT / "README.md", config=config,
                                          vad=None, vad_only=False))
                with patch.dict(os.environ, OMLX_API_KEY=""):
                    with self.assertRaises(ValueError):
                        q.run(args)
                with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR="/", OMLX_API_KEY="test"):
                    with self.assertRaises(ValueError):
                        q.run(args)
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps(CFG))
            (base / "evidence").symlink_to(q.ROOT, target_is_directory=True)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"):
                with self.assertRaises(ValueError):
                    q.run(SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False))

    def test_run_rejects_case_variant_repo_paths(self):
        with TemporaryDirectory() as folder:
            fake_root = q.Path(folder) / "FakeRepo"
            fake_root.mkdir()
            (fake_root / "a.wav").write_bytes(b"fixture")
            variant = q.Path(folder) / "fakerepo"
            if not variant.exists():
                self.skipTest("case-sensitive filesystem")
            config = fake_root / "pilot.json"
            config.write_text(json.dumps(CFG))
            with patch.object(q, "ROOT", fake_root), \
                 patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(variant), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"):
                with self.assertRaises(ValueError):
                    q.run(SimpleNamespace(audio=variant / "a.wav", config=config,
                                          vad=None, vad_only=False))
            private = q.Path(folder) / "private"
            private.mkdir()
            (private / "a.wav").write_bytes(b"fixture")
            with patch.object(q, "ROOT", fake_root), \
                 patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(private), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"):
                with self.assertRaises(ValueError):
                    q.run(SimpleNamespace(audio=variant / "a.wav", config=config,
                                          vad=None, vad_only=False))
            self.assertFalse((fake_root / "evidence").exists())

    def test_run_rejects_input_changed_during_processing(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps(CFG))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)

            def mutate(src):
                src.write_bytes(b"changed")
                return bytes(16), []

            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), patch.object(q, "decode", side_effect=mutate):
                with self.assertRaises(ValueError):
                    q.run(args)

    @patch.object(q, "post")
    def test_review_batch_contract_and_validation(self, post):
        post.return_value = {"choices": [{"finish_reason": "stop", "message": {
            "content": '{"edits":[{"id":0,"old":"SRA","new":"SLA","reason":"缩写"}]}'}}]}
        results = q.review_batch([(0, "", "SRA说明")], CFG)
        self.assertEqual(results[0], ("SLA说明", [{"old": "SRA", "new": "SLA", "reason": "缩写"}], []))
        body = json.loads(post.call_args.args[2])
        self.assertEqual(body["messages"][0]["content"], q.SYSTEM_ALWAYS)
        self.assertEqual(body["max_tokens"], 512)
        self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
        post.return_value["choices"][0]["finish_reason"] = "length"
        with self.assertRaises(q.ReviewTruncated):
            q.review_batch([(0, "", "SRA说明")], CFG)
        post.return_value = {"choices": [{"finish_reason": "stop", "message": {
            "content": "not json"}}]}
        with self.assertRaises(q.ReviewInvalid):
            q.review_batch([(0, "", "SRA说明")], CFG)
        post.return_value = {"choices": [{"finish_reason": "stop", "message": {
            "content": '{"edits":[{"id":0,"previous":"SRA","new":"SLA","reason":"x"}]}'}}]}
        with self.assertRaises(q.ReviewInvalid):
            q.review_batch([(0, "", "SRA说明")], CFG)
        cfg = {**CFG, "aliases": {"胜利路": "示例路"}}
        post.return_value = {"choices": [{"finish_reason": "stop", "message": {
            "content": '{"edits":[{"id":0,"old":"势利路","new":"胜利路","reason":"专名"}]}'}}]}
        result = q.review_batch([(0, "", "势利路")], cfg)
        self.assertEqual(result[0][1], [])
        self.assertEqual(result[0][2][0]["why"], "glossary key")
        cfg = {**CFG, "aliases": {"千问三ASR": "Qwen3-ASR"}}
        post.return_value = {"choices": [{"finish_reason": "stop", "message": {
            "content": '{"edits":[{"id":0,"old":"千问三ASR","new":"Qwen3-ASR","reason":"术语"}]}'}}]}
        result = q.review_batch([(0, "", "用 千问三ASR 说明")], cfg)
        self.assertEqual(result[0][0], "用 Qwen3-ASR 说明")
        self.assertEqual(result[0][2], [])

    def test_apply_batch_edits_drops_unsafe_and_keeps_safe(self):
        items = [(0, "", "二零二六年用 SRA 说明"), (1, "", "正常文本"),
                 (2, "", "不是上午三百元")]
        results = q.apply_batch_edits(items, {"edits": [
            {"id": 0, "old": "二零二六年", "new": "2026年", "reason": "数字格式"},
            {"id": 0, "old": "SRA", "new": "SLA", "reason": "术语"},
            {"id": 1, "old": "正常文本", "new": "正常文本", "reason": "保持原样"},
            {"id": 2, "old": "不是", "new": "是", "reason": "否定"},
            {"id": 2, "old": "上午", "new": "下午", "reason": "时间"},
            {"id": 2, "old": "三百元", "new": "300元", "reason": "数字"},
            {"id": 2, "old": "三百元", "new": "300美元", "reason": "单位"},
        ]})
        self.assertEqual(results[0][0], "二零二六年用 SLA 说明")
        self.assertEqual([e["new"] for e in results[0][1]], ["SLA"])
        self.assertEqual(results[0][2][0]["why"], "numeric change")
        self.assertEqual(results[1][0], "正常文本")
        self.assertEqual(results[1][1], [])
        self.assertEqual(results[1][2][0]["why"], "invalid edit")
        whys = {item["why"] for item in results[2][2]}
        self.assertTrue({"negation change", "time change", "numeric change"} <= whys)
        self.assertEqual(results[2][1], [])
        wrong = q.apply_batch_edits([(0, "", "势利路")], {"edits": [
            {"id": 0, "old": "势利路", "new": "胜利路", "reason": "专名"}]},
            wrong_keys={"胜利路"})
        self.assertEqual(wrong[0][1], [])
        self.assertEqual(wrong[0][2][0]["why"], "glossary key")
        with self.assertRaises(ValueError):
            q.apply_batch_edits(items, {"edits": [
                {"id": 9, "old": "SRA", "new": "SLA", "reason": "术语"}]})
        raw = "aa bb cc dd ee ff"
        tokens = raw.split()
        edits = [{"id": 0, "old": t, "new": t.upper(), "reason": "大小写"} for t in tokens]
        limited = q.apply_batch_edits([(0, "", raw)], {"edits": edits})
        self.assertEqual(len(limited[0][1]), 5)
        self.assertEqual(limited[0][2][0]["why"], "limit")
        with self.assertRaises(ValueError):
            q.apply_batch_edits([(0, "", "用 SRA 和 OPL 说明")], {"edits": [
                {"id": 0, "old": "SRA", "new": "SLA", "reason": "x"},
                {"id": 0, "old": "RA", "new": "A", "reason": "x"}]})
        too_many = [{"id": 0, "old": chr(97 + i) * 2, "new": chr(65 + i) * 2, "reason": "x"}
                    for i in range(31)]
        with self.assertRaises(ValueError):
            q.apply_batch_edits([(0, "", " ".join(e["old"] for e in too_many))],
                                {"edits": too_many})
        raw = "日期2026-12-18金额叁佰元编号３００"
        variants = q.apply_batch_edits([(0, "", raw)], {"edits": [
            {"id": 0, "old": "2026-12-18", "new": "2026年12月18日", "reason": "日期格式"},
            {"id": 0, "old": "叁佰元", "new": "贰佰元", "reason": "金额"},
            {"id": 0, "old": "３００", "new": "300", "reason": "全角数字"},
        ]})
        self.assertEqual(variants[0][1], [])
        self.assertEqual({item["why"] for item in variants[0][2]}, {"numeric change"})
        exact = q.apply_batch_edits([(0, "", "用 千问三ASR 说明")], {"edits": [
            {"id": 0, "old": "千问三ASR", "new": "Qwen3-ASR", "reason": "术语"}]},
            allowed_pairs={("千问三ASR", "Qwen3-ASR")})
        self.assertEqual(exact[0][0], "用 Qwen3-ASR 说明")
        self.assertEqual(exact[0][2], [])

    def test_glossary_exact_pairs_still_enforce_other_checks(self):
        exact = q.apply_batch_edits([(0, "", "上午")], {"edits": [
            {"id": 0, "old": "上午", "new": "下午", "reason": "时段"}]},
            allowed_pairs={("上午", "下午")})
        self.assertEqual(exact[0][0], "下午")
        plain = q.apply_batch_edits([(0, "", "上午")], {"edits": [
            {"id": 0, "old": "上午", "new": "下午", "reason": "时段"}]})
        self.assertEqual(plain[0][1], [])
        self.assertEqual(plain[0][2][0]["why"], "time change")
        wrong = q.apply_batch_edits([(0, "", "势利路")], {"edits": [
            {"id": 0, "old": "势利路", "new": "胜利路", "reason": "专名"}]},
            wrong_keys={"胜利路"}, allowed_pairs={("势利路", "胜利路")})
        self.assertEqual(wrong[0][2][0]["why"], "glossary key")
        ambiguous = q.apply_batch_edits([(0, "", "SRA SRA")], {"edits": [
            {"id": 0, "old": "SRA", "new": "SLA", "reason": "术语"}]},
            allowed_pairs={("SRA", "SLA")})
        self.assertEqual(ambiguous[0][2][0]["why"], "ambiguous")
        empty = q.apply_batch_edits([(0, "", "SRA")], {"edits": [
            {"id": 0, "old": "SRA", "new": "SLA", "reason": ""}]},
            allowed_pairs={("SRA", "SLA")})
        self.assertEqual(empty[0][2][0]["why"], "invalid edit")

    def test_run_always_reviews_batches_and_marks_skips(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "review_mode": "always", "aliases": {"SRA": "SLA"}}))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(128), [])), \
                 patch.object(q, "detect", return_value=[[0, 16], [16, 32], [32, 64]]), \
                 patch.object(q, "transcribe", side_effect=["SRA 说明", "正常文本", ""]), \
                 patch.object(q, "review_batch", return_value={
                     0: ("SLA 说明", [{"old": "SRA", "new": "SLA", "reason": "术语"}], []),
                     1: ("正常文本", [], [])}) as review:
                q.run(args)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            segments = report["segments"]
            self.assertEqual(segments[0]["suggestion"], "SLA 说明")
            self.assertEqual(segments[0]["review_edits"][0]["new"], "SLA")
            self.assertEqual(segments[1]["review_edits"], [])
            self.assertNotIn("suggestion", segments[1])
            self.assertEqual(segments[2]["review_skipped"], "empty")
            self.assertEqual(report["review_batches"], [
                {"ids": [0, 1], "seconds": report["review_batches"][0]["seconds"], "status": "ok"}])
            self.assertEqual([item[0] for item in review.call_args.args[0]], [0, 1])
            self.assertEqual(review.call_count, 1)

    def test_run_always_splits_batches_by_size(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "review_mode": "always"}))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)
            ranges = [[i * 16, (i + 1) * 16] for i in range(8)]
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(256), [])), \
                 patch.object(q, "detect", return_value=ranges), \
                 patch.object(q, "transcribe", side_effect=[f"文本{i}" for i in range(8)]), \
                 patch.object(q, "review_batch", side_effect=lambda items, cfg: {
                     idx: (raw, [], []) for idx, _, raw in items}) as review:
                q.run(args)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            self.assertEqual([len(call.args[0]) for call in review.call_args_list], [6, 2])
            self.assertEqual([len(b["ids"]) for b in report["review_batches"]], [6, 2])
            with TemporaryDirectory() as folder3:
                base3 = q.Path(folder3).resolve()
                audio3 = base3 / "sample.wav"
                audio3.write_bytes(b"fixture")
                config3 = base3 / "pilot.json"
                config3.write_text(json.dumps({**CFG, "review_mode": "always"}))
                args3 = SimpleNamespace(audio=audio3, config=config3, vad=None, vad_only=False)
                with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base3), OMLX_API_KEY="test"), \
                     patch.object(q.os, "umask"), \
                     patch.object(q, "decode", return_value=(bytes(128), [])), \
                     patch.object(q, "detect", return_value=[[0, 16], [16, 32], [32, 48], [48, 64]]), \
                     patch.object(q, "transcribe", side_effect=["甲", "", "乙", "丙"]), \
                     patch.object(q, "review_batch", side_effect=lambda items, cfg: {
                         idx: (raw, [], []) for idx, _, raw in items}) as review3:
                    q.run(args3)
                self.assertEqual([[i for i, _, _ in call.args[0]] for call in review3.call_args_list],
                                 [[0], [2, 3]])
            with TemporaryDirectory() as folder2:
                base2 = q.Path(folder2).resolve()
                audio2 = base2 / "sample.wav"
                audio2.write_bytes(b"fixture")
                config2 = base2 / "pilot.json"
                config2.write_text(json.dumps({**CFG, "review_mode": "always"}))
                args2 = SimpleNamespace(audio=audio2, config=config2, vad=None, vad_only=False)
                with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base2), OMLX_API_KEY="test"), \
                     patch.object(q.os, "umask"), \
                     patch.object(q, "decode", return_value=(bytes(128), [])), \
                     patch.object(q, "detect", return_value=[[0, 16], [16, 32]]), \
                     patch.object(q, "transcribe", side_effect=["甲" * 450, "乙" * 400]), \
                     patch.object(q, "review_batch", side_effect=lambda items, cfg: {
                         idx: (raw, [], []) for idx, _, raw in items}) as review2:
                    q.run(args2)
                self.assertEqual([len(call.args[0]) for call in review2.call_args_list], [1, 1])

    def test_run_always_failure_stops_remaining_and_skips_long(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "review_mode": "always"}))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(128), [])), \
                 patch.object(q, "detect", return_value=[[0, 16], [16, 32], [32, 64], [64, 96]]), \
                 patch.object(q, "transcribe", side_effect=["一", "二", "长" * 501, "三"]), \
                 patch.object(q, "review_batch", side_effect=ValueError("bad")) as review:
                with self.assertRaises(SystemExit) as status:
                    q.run(args)
            self.assertEqual(status.exception.code, 2)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            segments = report["segments"]
            self.assertEqual(segments[0]["review_failed"], "ValueError")
            self.assertEqual(segments[1]["review_failed"], "ValueError")
            self.assertEqual(segments[2]["review_skipped"], "too_long")
            self.assertEqual(segments[3]["review_skipped"], "review_unavailable")
            self.assertEqual(report["review_batches"][0]["status"], "failed")
            self.assertEqual(review.call_count, 1)

    def test_run_always_splits_truncated_batch_and_stops_on_single(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "review_mode": "always"}))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)
            calls = []

            def review(items, cfg):
                calls.append([i for i, _, _ in items])
                if len(items) > 1:
                    raise q.ReviewTruncated("truncated")
                idx, _, raw = items[0]
                return {idx: (raw, [], [])}

            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(128), [])), \
                 patch.object(q, "detect", return_value=[[0, 16], [16, 32], [32, 64], [64, 96]]), \
                 patch.object(q, "transcribe", side_effect=["一", "二", "三", "四"]), \
                 patch.object(q, "review_batch", side_effect=review):
                q.run(args)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            self.assertEqual(calls, [[0, 1, 2, 3], [0, 1], [0], [1], [2, 3], [2], [3]])
            self.assertEqual([b["status"] for b in report["review_batches"]],
                             ["truncated", "truncated", "ok", "ok", "truncated", "ok", "ok"])
            self.assertTrue(all("review_failed" not in r for r in report["segments"]))

        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "review_mode": "always"}))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(128), [])), \
                 patch.object(q, "detect", return_value=[[0, 16], [16, 32], [32, 64]]), \
                 patch.object(q, "transcribe", side_effect=["一", "二", "三"]), \
                 patch.object(q, "review_batch", side_effect=q.ReviewTruncated("truncated")) as review:
                with self.assertRaises(SystemExit) as status:
                    q.run(args)
            self.assertEqual(status.exception.code, 2)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            self.assertEqual(review.call_count, 2)
            self.assertEqual([b["status"] for b in report["review_batches"]],
                             ["truncated", "failed"])
            self.assertEqual(report["segments"][0]["review_failed"], "ReviewTruncated")
            self.assertEqual(report["segments"][2]["review_skipped"], "review_unavailable")

    def test_run_always_retries_invalid_schema_batch(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "review_mode": "always"}))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)

            def review(items, cfg):
                if len(items) > 1:
                    raise q.ReviewInvalid("schema")
                idx, _, raw = items[0]
                return {idx: (raw, [], [])}

            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(128), [])), \
                 patch.object(q, "detect", return_value=[[0, 16], [16, 32]]), \
                 patch.object(q, "transcribe", side_effect=["一", "二"]), \
                 patch.object(q, "review_batch", side_effect=review):
                q.run(args)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            self.assertEqual([b["status"] for b in report["review_batches"]],
                             ["invalid", "ok", "ok"])
            self.assertTrue(all("review_failed" not in r for r in report["segments"]))

        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "review_mode": "always"}))
            args = SimpleNamespace(audio=audio, config=config, vad=None, vad_only=False)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), \
                 patch.object(q, "decode", return_value=(bytes(128), [])), \
                 patch.object(q, "detect", return_value=[[0, 16], [16, 32]]), \
                 patch.object(q, "transcribe", side_effect=["一", "二"]), \
                 patch.object(q, "review_batch", side_effect=q.ReviewInvalid("schema")) as review:
                with self.assertRaises(SystemExit) as status:
                    q.run(args)
            self.assertEqual(status.exception.code, 2)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            self.assertEqual(review.call_count, 2)
            self.assertEqual([b["status"] for b in report["review_batches"]],
                             ["invalid", "failed"])
            self.assertEqual(report["segments"][0]["review_failed"], "ReviewInvalid")
            self.assertEqual(report["segments"][1]["review_skipped"], "review_unavailable")

    def test_review_failure_preserves_raw_and_stops_review(self):
        with TemporaryDirectory() as folder:
            base = q.Path(folder).resolve()
            audio = base / "sample.wav"
            audio.write_bytes(b"fixture")
            config = base / "pilot.json"
            config.write_text(json.dumps({**CFG, "review_mode": "aliases"}))
            args = SimpleNamespace(audio=audio, config=config,
                                   vad=None, vad_only=False)
            with patch.dict(os.environ, WATCHAGENT_PRIVATE_DIR=str(base), OMLX_API_KEY="test"), \
                 patch.object(q.os, "umask"), patch.object(q, "decode", return_value=(bytes(16), ["tail warning"])), \
                 patch.object(q, "detect", return_value=[[0, 4], [4, 8]]), \
                 patch.object(q, "transcribe", return_value="Fast API"), \
                 patch.object(q, "review", side_effect=TimeoutError) as review:
                with self.assertRaises(SystemExit) as status:
                    q.run(args)
                self.assertEqual(status.exception.code, 2)
                review.assert_called_once()
                report = json.loads(next((base / "evidence").glob("*.json")).read_text())
                self.assertEqual([r["raw"] for r in report["segments"]], ["Fast API"] * 2)
                self.assertEqual(report["segments"][0]["review_failed"], "TimeoutError")
                self.assertEqual(report["decode_warnings"], ["tail warning"])
                self.assertEqual(audio.read_bytes(), b"fixture")
