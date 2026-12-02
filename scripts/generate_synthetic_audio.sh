#!/bin/bash
# Generate non-sensitive synthetic audio from the fixed script.
# macOS only: uses say, afconvert and ffmpeg. Generated files stay out of Git.
set -euo pipefail

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
script="$root/tests/fixtures/synthetic-script.txt"
out_dir="${WATCHAGENT_FIXTURE_DIR:-$root/test-media/generated}"
target_seconds="${1:-2100}"
voice="${WATCHAGENT_TTS_VOICE:-Tingting}"
rate="${WATCHAGENT_TTS_RATE:-160}"

for tool in say afconvert ffmpeg ffprobe shasum; do
  command -v "$tool" >/dev/null 2>&1 || { echo "missing required tool: $tool" >&2; exit 1; }
done

mkdir -p "$out_dir"
base_aiff="$out_dir/synthetic-base.aiff"
base_wav="$out_dir/synthetic-base-16k.wav"
base_aac="$out_dir/synthetic-base.aac"
if [ $((target_seconds % 60)) -eq 0 ]; then
  label="$((target_seconds / 60))min"
else
  label="${target_seconds}s"
fi
loop_aac="$out_dir/synthetic-${label}.aac"

say -v "$voice" -r "$rate" -f "$script" -o "$base_aiff"
afconvert -f WAVE -d LEI16@16000 -c 1 "$base_aiff" "$base_wav"
ffmpeg -y -loglevel error -i "$base_wav" -c:a aac -b:a 64k -f adts "$base_aac"

base_seconds=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$base_wav")
repeats=$(awk -v t="$target_seconds" -v b="$base_seconds" 'BEGIN { n=int((t+b-1)/b); if (n<1) n=1; print n }')
ffmpeg -y -loglevel error -stream_loop "$((repeats - 1))" -i "$base_wav" -t "$target_seconds" \
  -c:a aac -b:a 64k -f adts "$loop_aac"
# ADTS has no reliable container duration; derive it from decoded AAC frames.
final_frames=$(ffprobe -v error -count_frames -select_streams a:0 -show_entries stream=nb_read_frames \
  -of default=noprint_wrappers=1:nokey=1 "$loop_aac")
final_rate=$(ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate \
  -of default=noprint_wrappers=1:nokey=1 "$loop_aac")
final_seconds=$(awk -v f="$final_frames" -v r="$final_rate" 'BEGIN { printf "%.3f", f * 1024 / r }')

printf 'script_sha256=%s\nbase_seconds=%s\nrepeats=%s\noutput=%s\nfinal_seconds=%s\n' \
  "$(shasum -a 256 "$script" | awk '{print $1}')" "$base_seconds" "$repeats" "$loop_aac" "$final_seconds"
