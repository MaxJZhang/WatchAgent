import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.m1_5_asr_run import inside_repo, parse_time_output, sha256_file

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "m1_5_asr_run.py"

FAKE_TIME = """#!/bin/sh
if [ "$1" = "-l" ]; then shift; fi
"$@"
rc=$?
if [ -z "${FAKE_TIME_NOSTATS:-}" ]; then
  printf '        2048000  maximum resident set size\\n              2  swaps\\n' >&2
fi
exit $rc
"""

FAKE_FFMPEG = """#!/usr/bin/env python3
import os, sys, wave
if os.environ.get("FAKE_FFMPEG_FAIL"):
    sys.stderr.write("decode boom\\n")
    sys.exit(3)
args = sys.argv[1:]
def value(flag):
    return args[args.index(flag) + 1]
assert value("-ac") == "1"
assert value("-ar") == "16000"
assert value("-c:a") == "pcm_s16le"
with open(value("-i"), "rb") as source:
    assert source.read().startswith(b"fake audio payload")
with wave.open(args[-1], "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(16000)
    w.writeframes(b"\\0\\0" * 16000)
"""

ENGINE = """#!/usr/bin/env python3
import os, sys, wave
ENGINE = "{name}"
args = sys.argv[1:]
def value(flag):
    return args[args.index(flag) + 1]
def base(flag):
    return os.path.basename(value(flag))
if ENGINE == "nano":
    assert base("--enc") == "funasr-encoder-f16.gguf"
    assert base("-m") == "qwen3-0.6b-q8_0.gguf"
else:
    assert "--enc" not in args
    assert base("-m") == "paraformer-q8.gguf"
assert base("--vad") == "fsmn-vad.gguf"
maxseg = value("--vad-maxseg") if "--vad-maxseg" in args else "default"
wav_path = value("-a")
with wave.open(wav_path, "rb") as w:
    assert (w.getnchannels(), w.getframerate(), w.getsampwidth()) == (1, 16000, 2)
with open(os.environ["FAKE_CALL_LOG"], "a", encoding="utf-8") as log:
    log.write(f"{{ENGINE}} {{wav_path}} {{maxseg}}\\n")
sys.stderr.write(f"fake {{ENGINE}} log\\n")
{body}
"""

NANO_BODY = """if os.environ.get("FAKE_NANO_EMPTY"):
    sys.exit(0)
print("Nano 转写：12,480.50")
sys.exit(int(os.environ.get("FAKE_NANO_RC", "0")))"""

PARAFORMER_BODY = """print("Paraformer 转写：12,480.50")"""


def write_exec(path, text):
    path.write_text(text, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class TimeParseTest(unittest.TestCase):
    def test_reads_macos_time_l_fields_from_mixed_stderr(self):
        stderr = ("engine log\n        123456  maximum resident set size\n"
                  "                   7  swaps\n")
        self.assertEqual(parse_time_output(stderr), (123456, 7))
        self.assertIsNone(parse_time_output("engine log only\n"))


class RunTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.fakebin = base / "bin"
        self.fakebin.mkdir()
        self.call_log = base / "engine-calls.log"
        write_exec(self.fakebin / "time", FAKE_TIME)
        write_exec(self.fakebin / "ffmpeg", FAKE_FFMPEG)
        self.runtime = base / "runtime"
        self.runtime.mkdir()
        write_exec(self.runtime / "llama-funasr-cli", ENGINE.format(name="nano", body=NANO_BODY))
        write_exec(self.runtime / "llama-funasr-paraformer",
                   ENGINE.format(name="paraformer", body=PARAFORMER_BODY))
        self.models = base / "models"
        self.models.mkdir()
        for name in ("funasr-encoder-f16.gguf", "qwen3-0.6b-q8_0.gguf",
                     "paraformer-q8.gguf", "fsmn-vad.gguf"):
            (self.models / name).write_bytes(name.encode())
        self.samples = base / "samples"
        self.samples.mkdir()
        self.sample = self.samples / "m1.5-near-01.m4a"
        self.sample.write_bytes(b"fake audio payload")
        self.out = base / "out"

    def run_script(self, samples=None, env_extra=None, out=None, extra_args=()):
        env = {k: v for k, v in os.environ.items() if not k.startswith("FAKE_")}
        env["PATH"] = str(self.fakebin) + os.pathsep + env.get("PATH", "")
        env["FAKE_CALL_LOG"] = str(self.call_log)
        env.update(env_extra or {})
        args = [sys.executable, str(SCRIPT), "--runtime-dir", str(self.runtime),
                "--models-dir", str(self.models), "--out", str(out or self.out), *extra_args]
        args += [str(s) for s in (samples if samples is not None else [self.sample])]
        return subprocess.run(args, capture_output=True, text=True, env=env)

    def summary(self):
        return json.loads((self.out / "summary.json").read_text(encoding="utf-8"))

    def engine_calls(self):
        calls = {}
        for line in self.call_log.read_text().splitlines():
            engine, rest = line.split(" ", 1)
            wav, maxseg = rest.rsplit(" ", 1)
            calls[engine] = (wav, maxseg)
        return calls

    def test_both_engines_get_the_same_decoded_wav_and_private_output(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = self.summary()
        sample = summary["samples"][0]
        self.assertEqual(sample["status"], "ok")
        self.assertEqual(sample["decoded_seconds"], 1.0)
        self.assertEqual(sample["sha256"], sha256_file(self.sample))
        calls = self.engine_calls()
        self.assertEqual(set(calls), {"nano", "paraformer"})
        self.assertEqual(calls["nano"][0], calls["paraformer"][0])
        self.assertEqual(calls["nano"][1], "default")
        self.assertIsNone(summary["vad_maxseg_ms"])
        self.assertFalse(Path(calls["nano"][0]).exists())
        for engine, text in (("nano", "Nano 转写"), ("paraformer", "Paraformer 转写")):
            entry = sample["engines"][engine]
            self.assertEqual(entry["status"], "ok")
            self.assertEqual(entry["peak_rss_bytes"], 2048000)
            self.assertEqual(entry["swaps"], 2)
            transcript = self.out / self.sample.stem / entry["transcript"]
            self.assertIn(text, transcript.read_text(encoding="utf-8"))
        self.assertEqual(stat.S_IMODE(self.out.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.out / self.sample.stem).stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.out / "summary.json").stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(
            (self.out / self.sample.stem / sample["engines"]["nano"]["transcript"]).stat().st_mode), 0o600)
        self.assertEqual(summary["models"]["fsmn-vad.gguf"]["sha256"],
                         sha256_file(self.models / "fsmn-vad.gguf"))
        self.assertEqual(summary["runtime"]["nano"]["sha256"],
                         sha256_file(self.runtime / "llama-funasr-cli"))

    def test_vad_maxseg_option_reaches_both_engines_and_rejects_non_positive(self):
        result = self.run_script(extra_args=("--vad-maxseg-ms", "15000"))
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.engine_calls()
        self.assertEqual(calls["nano"][1], "15000")
        self.assertEqual(calls["paraformer"][1], "15000")
        self.assertEqual(self.summary()["vad_maxseg_ms"], 15000)
        invalid_out = Path(self.temp.name) / "invalid-maxseg"
        result = self.run_script(extra_args=("--vad-maxseg-ms", "0"), out=invalid_out)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(invalid_out.exists())

    def test_engine_failure_is_recorded_with_measurements_and_other_engine_runs(self):
        result = self.run_script(env_extra={"FAKE_NANO_RC": "7"})
        self.assertEqual(result.returncode, 1)
        engines = self.summary()["samples"][0]["engines"]
        self.assertEqual(engines["nano"]["status"], "engine_failed")
        self.assertEqual(engines["nano"]["exit_code"], 7)
        self.assertEqual(engines["nano"]["peak_rss_bytes"], 2048000)
        self.assertEqual(engines["paraformer"]["status"], "ok")
        self.assertTrue((self.out / self.sample.stem / engines["nano"]["stderr"]).is_file())

    def test_empty_transcript_and_missing_measurement_fail_loud(self):
        result = self.run_script(env_extra={"FAKE_NANO_EMPTY": "1"})
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.summary()["samples"][0]["engines"]["nano"]["status"],
                         "empty_transcript")
        other = Path(self.temp.name) / "out-nostats"
        result = self.run_script(env_extra={"FAKE_TIME_NOSTATS": "1"}, out=other)
        self.assertEqual(result.returncode, 1)
        engines = json.loads((other / "summary.json").read_text(encoding="utf-8"))["samples"][0]["engines"]
        self.assertEqual(engines["nano"]["status"], "measurement_error")
        self.assertIsNone(engines["nano"]["peak_rss_bytes"])

    def test_decode_failure_skips_engines_and_is_visible(self):
        result = self.run_script(env_extra={"FAKE_FFMPEG_FAIL": "1"})
        self.assertEqual(result.returncode, 1)
        sample = self.summary()["samples"][0]
        self.assertEqual(sample["status"], "decode_failed")
        self.assertEqual(sample["engines"], {})
        stderr = self.out / self.sample.stem / "decode.stderr.txt"
        self.assertIn("decode boom", stderr.read_text(encoding="utf-8"))
        self.assertEqual(stat.S_IMODE(stderr.stat().st_mode), 0o600)

    def test_refuses_overwrite_repo_output_and_invalid_inputs(self):
        self.out.mkdir()
        sentinel = self.out / "keep.txt"
        sentinel.write_text("keep", encoding="utf-8")
        result = self.run_script()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")

        forbidden = ROOT / "test-media" / "m1-5-should-not-exist"
        result = self.run_script(out=forbidden)
        self.assertEqual(result.returncode, 2)
        self.assertIn("outside the repository", result.stderr)
        self.assertFalse(forbidden.exists())

        variant_root = ROOT.parent / ROOT.name.lower()
        if variant_root.exists():
            variant = variant_root / "test-media" / "m1-5-should-not-exist-case"
            self.assertTrue(inside_repo(variant))
            result = self.run_script(out=variant)
            self.assertEqual(result.returncode, 2)
            self.assertIn("outside the repository", result.stderr)
            self.assertFalse(variant.exists())

        link = Path(self.temp.name) / "repo-link"
        try:
            link.symlink_to(ROOT, target_is_directory=True)
        except OSError:
            pass
        else:
            linked_out = link / "test-media" / "m1-5-should-not-exist-link"
            result = self.run_script(out=linked_out)
            self.assertEqual(result.returncode, 2)
            self.assertFalse((ROOT / "test-media" / "m1-5-should-not-exist-link").exists())

        self.assertFalse(inside_repo(self.out))
        self.assertTrue(inside_repo(ROOT / "docs"))

        missing_model = self.models / "paraformer-q8.gguf"
        missing_model.unlink()
        result = self.run_script(out=Path(self.temp.name) / "missing-model")
        self.assertEqual(result.returncode, 2)
        self.assertIn("paraformer-q8.gguf", result.stderr)
        self.assertFalse((Path(self.temp.name) / "missing-model").exists())
        missing_model.write_bytes(b"x")

        second = self.samples / "M1.5-NEAR-01.m4a"
        second.write_bytes(b"fake audio payload")
        result = self.run_script(samples=[self.sample, second],
                                 out=Path(self.temp.name) / "dup")
        self.assertEqual(result.returncode, 2, result.stderr)
        result = self.run_script(samples=[self.samples / "absent.m4a"],
                                 out=Path(self.temp.name) / "absent")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
