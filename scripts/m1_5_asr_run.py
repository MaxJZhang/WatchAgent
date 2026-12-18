#!/usr/bin/env python3
"""M1.5 同样本双引擎快测：音频解码为 16 kHz 单声道 WAV 后依次运行 Nano 与 Paraformer。

输出含私人转写，必须写到仓库外的受控目录；每次运行新建目录，不覆盖已有结果。
在 macOS 用 /usr/bin/time -l 采集峰值 RSS 与 swaps，测量解析失败按失败记录。
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINES = ("nano", "paraformer")
REQUIRED_MODELS = {
    "nano": ("funasr-encoder-f16.gguf", "qwen3-0.6b-q8_0.gguf", "fsmn-vad.gguf"),
    "paraformer": ("paraformer-q8.gguf", "fsmn-vad.gguf"),
}
ALL_MODELS = sorted({name for files in REQUIRED_MODELS.values() for name in files})
RSS_RE = re.compile(r"^\s*(\d+)\s+maximum resident set size\s*$", re.M)
SWAPS_RE = re.compile(r"^\s*(\d+)\s+swaps\s*$", re.M)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_time_output(stderr):
    rss = RSS_RE.search(stderr)
    swaps = SWAPS_RE.search(stderr)
    if not rss or not swaps:
        return None
    return int(rss.group(1)), int(swaps.group(1))


def write_private(path, text):
    path.write_text(text, encoding="utf-8")
    os.chmod(path, 0o600)


def inside_repo(path):
    current = path
    while True:
        if current.exists() and os.path.samefile(current, ROOT):
            return True
        if current.parent == current:
            return False
        current = current.parent


def engine_command(engine, binary, model_dir, wav, vad_maxseg_ms=None):
    vad = ["--vad", str(model_dir / "fsmn-vad.gguf")]
    if vad_maxseg_ms is not None:
        vad += ["--vad-maxseg", str(vad_maxseg_ms)]
    if engine == "nano":
        return [str(binary), "--enc", str(model_dir / "funasr-encoder-f16.gguf"),
                "-m", str(model_dir / "qwen3-0.6b-q8_0.gguf"), *vad, "-a", str(wav)]
    return [str(binary), "-m", str(model_dir / "paraformer-q8.gguf"), *vad, "-a", str(wav)]


def run_engine(engine, binary, model_dir, wav, sample_dir, time_bin, vad_maxseg_ms=None):
    transcript = sample_dir / f"{engine}.txt"
    stderr_log = sample_dir / f"{engine}.stderr.txt"
    command = [time_bin, "-l", *engine_command(engine, binary, model_dir, wav, vad_maxseg_ms)]
    started = time.monotonic()
    proc = subprocess.run(command, capture_output=True, text=True, errors="replace")
    elapsed = time.monotonic() - started
    write_private(transcript, proc.stdout)
    write_private(stderr_log, proc.stderr)
    result = {
        "exit_code": proc.returncode,
        "wall_seconds": round(elapsed, 3),
        "peak_rss_bytes": None,
        "swaps": None,
        "transcript": transcript.name,
        "stderr": stderr_log.name,
    }
    measurements = parse_time_output(proc.stderr)
    if measurements is not None:
        result["peak_rss_bytes"], result["swaps"] = measurements
    if proc.returncode != 0:
        result["status"] = "engine_failed"
    elif measurements is None:
        result["status"] = "measurement_error"
    else:
        result["status"] = "ok" if proc.stdout.strip() else "empty_transcript"
    return result


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(2)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", nargs="+", type=Path)
    parser.add_argument("--runtime-dir", required=True, type=Path)
    parser.add_argument("--models-dir", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--vad-maxseg-ms", type=int, default=None)
    args = parser.parse_args(argv)

    if args.vad_maxseg_ms is not None and args.vad_maxseg_ms <= 0:
        fail("--vad-maxseg-ms must be positive")
    out = args.out.resolve()
    if inside_repo(out):
        fail(f"output must be outside the repository: {out}")
    if out.exists():
        fail(f"output already exists, refusing to overwrite: {out}")
    stems = [path.stem.casefold() for path in args.audio]
    if len(set(stems)) != len(stems) or "summary.json" in stems:
        fail("duplicate or reserved sample file stems")
    for path in args.audio:
        if not path.is_file():
            fail(f"missing audio input: {path}")

    ffmpeg = shutil.which("ffmpeg")
    time_bin = shutil.which("time")
    if not ffmpeg or not time_bin:
        fail("ffmpeg and time must be on PATH")

    runtime_dir = args.runtime_dir.resolve()
    model_dir = args.models_dir.resolve()
    binaries = {"nano": runtime_dir / "llama-funasr-cli",
                "paraformer": runtime_dir / "llama-funasr-paraformer"}
    missing = [str(path) for path in binaries.values()
               if not path.is_file() or not os.access(path, os.X_OK)]
    for name in ALL_MODELS:
        if not (model_dir / name).is_file():
            missing.append(str(model_dir / name))
    if missing:
        fail("missing runtime or model files: " + ", ".join(missing))

    out.mkdir(parents=True, exist_ok=False)
    os.chmod(out, 0o700)
    summary = {
        "created_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "threads_note": "runtime v1.4.29 CLI has no thread or batch flag; source sets encoder/Paraformer compute to 8 threads and leaves Nano decoder on llama.cpp defaults",
        "vad_maxseg_ms": args.vad_maxseg_ms,
        "runtime": {name: {"binary": str(binaries[name]), "sha256": sha256_file(binaries[name])}
                    for name in ENGINES},
        "models": {name: {"path": str(model_dir / name), "sha256": sha256_file(model_dir / name)}
                   for name in ALL_MODELS},
        "samples": [],
    }
    failures = 0
    with tempfile.TemporaryDirectory(prefix="m1-5-asr-") as work:
        for source in args.audio:
            sample_dir = out / source.stem
            sample_dir.mkdir()
            os.chmod(sample_dir, 0o700)
            entry = {"input": str(source.resolve()), "sha256": sha256_file(source), "status": "ok",
                     "decoded_seconds": None, "engines": {}}
            summary["samples"].append(entry)
            wav = Path(work) / f"{source.stem}.wav"
            decode = subprocess.run(
                [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
                 "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)],
                capture_output=True, text=True, errors="replace")
            if decode.returncode != 0 or not wav.is_file():
                write_private(sample_dir / "decode.stderr.txt", decode.stderr)
                entry["status"] = "decode_failed"
                entry["exit_code"] = decode.returncode
                failures += 1
                print(f"{source.stem}: decode_failed", flush=True)
                write_private(out / "summary.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
                continue
            try:
                with wave.open(str(wav), "rb") as decoded:
                    entry["decoded_seconds"] = round(decoded.getnframes() / decoded.getframerate(), 3)
            except (wave.Error, EOFError) as error:
                write_private(sample_dir / "decode.stderr.txt", f"invalid decoded wav: {error}\n")
                entry["status"] = "decode_failed"
                failures += 1
                print(f"{source.stem}: decode_failed", flush=True)
                write_private(out / "summary.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
                continue
            for engine in ENGINES:
                result = run_engine(engine, binaries[engine], model_dir, wav, sample_dir,
                                    time_bin, args.vad_maxseg_ms)
                entry["engines"][engine] = result
                if result["status"] != "ok":
                    failures += 1
                print(f"{source.stem} {engine}: {result['status']} "
                      f"exit={result['exit_code']} wall={result['wall_seconds']}s", flush=True)
            wav.unlink()
            write_private(out / "summary.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    write_private(out / "summary.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(f"summary: {out / 'summary.json'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
