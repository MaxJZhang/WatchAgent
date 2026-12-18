import json
import os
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
            self.assertEqual(report["segments"][1]["status"], "empty_review")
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
                (base / "evidence").symlink_to(q.ROOT, target_is_directory=True)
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
        with self.assertRaises(ValueError):
            q.review_batch([(0, "", "SRA说明")], CFG)

    def test_apply_batch_edits_drops_unsafe_and_keeps_safe(self):
        items = [(0, "", "二零二六年用 SRA 说明"), (1, "", "正常文本")]
        results = q.apply_batch_edits(items, {"edits": [
            {"id": 0, "old": "二零二六年", "new": "2026年", "reason": "数字格式"},
            {"id": 0, "old": "SRA", "new": "SLA", "reason": "术语"},
            {"id": 1, "old": "正常文本", "new": "正常文本", "reason": "保持原样"},
        ]})
        self.assertEqual(results[0][0], "二零二六年用 SLA 说明")
        self.assertEqual([e["new"] for e in results[0][1]], ["SLA"])
        self.assertEqual(results[0][2][0]["why"], "numeric change")
        self.assertEqual(results[1][0], "正常文本")
        self.assertEqual(results[1][1], [])
        self.assertEqual(results[1][2][0]["why"], "invalid edit")
        wrong = q.apply_batch_edits([(0, "", "势利路")], {"edits": [
            {"id": 0, "old": "势利路", "new": "胜利路", "reason": "专名"}]},
            wrong_keys={"胜利路"})
        self.assertEqual(wrong[0][1], [])
        self.assertEqual(wrong[0][2][0]["why"], "glossary key")
        with self.assertRaises(ValueError):
            q.apply_batch_edits(items, {"edits": [
                {"id": 2, "old": "SRA", "new": "SLA", "reason": "术语"}]})

    def test_apply_edits_validation(self):
        raw = "用 SRA 和 OPL 说明"
        out, edits = q.apply_edits(raw, {"edits": [
            {"old": "SRA", "new": "SLA", "reason": "术语"},
            {"old": "OPL", "new": "OKR", "reason": "术语"},
        ]})
        self.assertEqual(out, "用 SLA 和 OKR 说明")
        self.assertEqual(len(edits), 2)
        bad = [
            {"edits": [{"old": "SRA", "new": "SLA", "reason": ""}]},
            {"edits": [{"old": "SRA", "new": "SLA", "reason": "x", "extra": 1}]},
            {"edits": [{"old": "SRA", "new": "SRA", "reason": "x"}]},
            {"edits": [{"old": "SRA", "new": "SLA1", "reason": "x"}]},
            {"edits": [{"old": "SRA", "new": "SLA", "reason": "x"}] * 6},
            {"edits": [{"old": "SRA", "new": "SLA", "reason": "x"},
                       {"old": "RA", "new": "A", "reason": "x"}]},
            {"edits": [{"old": "缺", "new": "有", "reason": "x"}]},
        ]
        for answer in bad:
            with self.subTest(answer=answer), self.assertRaises(ValueError):
                q.apply_edits(raw, answer)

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
                 patch.object(q, "detect", return_value=[[0, 16], [16, 32], [32, 64]]), \
                 patch.object(q, "transcribe", side_effect=["一", "二", "长" * 501]), \
                 patch.object(q, "review_batch", side_effect=ValueError("bad")) as review:
                with self.assertRaises(SystemExit) as status:
                    q.run(args)
            self.assertEqual(status.exception.code, 2)
            report = json.loads(next((base / "evidence").glob("*.json")).read_text())
            segments = report["segments"]
            self.assertEqual(segments[0]["review_failed"], "ValueError")
            self.assertEqual(segments[1]["review_failed"], "ValueError")
            self.assertEqual(segments[2]["review_skipped"], "too_long")
            self.assertEqual(report["review_batches"][0]["status"], "failed")
            self.assertEqual(review.call_count, 1)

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
