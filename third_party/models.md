# FunASR GGUF 运行时与 M1.5 候选权重固定记录

引入日期：2026-12-17｜用途：M1.5 同样本双引擎快测（不进入应用或生产链路）｜仓库内未 vendor 任何二进制或权重。

## 运行时

- 上游：https://github.com/modelscope/FunASR 的 `runtime/llama.cpp`（CPU、单二进制、无 Python 运行时）。
- 发布：GitHub Release `v1.4.29`，资产 `funasr-llamacpp-macos-arm64.tar.gz`（7,357,524 B，本地另存为 `funasr-llamacpp-macos-arm64-v1.4.29.tar.gz`），发布时间 2026-11-23T11:50:21Z；发布说明记录源码 commit `ea49266c17efc980bd1b39aabae49967a02cc8b2`。
- 归档 SHA-256：`bda59474202b887190f59d25b7b42c714469efae71276072c12fa0a38de68792`，与发布 `SHA256SUMS` 对应行一致。
- 许可：MIT（FunASR），全文见 [licenses/FunASR-MIT.txt](licenses/FunASR-MIT.txt)。
- 本地路径：`~/WatchAgent-tools/runtime/funasr-llamacpp-v1.4.29/`（仓库外）。M1.5 使用的两个二进制：
  - `llama-funasr-cli`：5,690,224 B，SHA-256 `a94df70d4f775b24316b9899342051a1c0981e9b3d1b4a7768401253f667deae`
  - `llama-funasr-paraformer`：2,149,112 B，SHA-256 `5ea0b7feb3c13d895e27485f76f75aed102b8057f8166260c58179a7efa0bde7`
- 线程与批处理：2026-12-17 阅读 tag `v1.4.29` 的 `runtime/llama.cpp/paraformer/funasr-paraformer/funasr-paraformer.cpp` 与 `fun-asr-nano/funasr-cli/funasr-cli.cpp`：两个 CLI 均没有线程或 batch 参数；编码器与 Paraformer 的 CPU 后端在源码中设为 8 线程，Nano 的 Llama 解码器使用 `llama_context_default_params()` 默认线程，编码窗口逐个解码。与 [架构文档](../docs/02-architecture.md) “初始 4 线程”是条件差异，评测结果按实际运行条件记录。

## 权重

| 用途 | 仓库与 revision | 文件 | 大小（B） | SHA-256 | 许可 |
|---|---|---|---|---|---|
| Nano 编码器 | `FunAudioLLM/Fun-ASR-Nano-GGUF` @ `46e849502a867080d66d351b8dfb1018b607e509` | `funasr-encoder-f16.gguf` | 469,331,008 | `f92f91d01a24fbed6c863495b2ee8c6a6788144a02858b75743f0946668de8a2` | Apache-2.0 |
| Nano 解码器 | 同上 | `qwen3-0.6b-q8_0.gguf` | 804,753,280 | `819f385dc0e035dccc3d9e7edaf6b7b044b8ba7ace63cbcbf84c7e397eecbf27` | Apache-2.0 |
| Paraformer | `FunAudioLLM/Paraformer-GGUF` @ `1a5063b305a2b4e418ccffaf7be2c02a3cac6c89` | `paraformer-q8.gguf` | 236,929,024 | `42bf76ea1575a336aaca4c1b7c01a82b79113e6d04d0d6b799561bfcf07ee011` | Apache-2.0 |
| 共用 VAD | `FunAudioLLM/fsmn-vad-GGUF` @ `6840bae4c5c92ee8c04faaf4db23dd0105098d7f` | `fsmn-vad.gguf` | 1,720,512 | `1270f2559c495f4e7b6e739541151027d360761a3fda43fc147034f5719f5479` | Apache-2.0 |

- 许可依据：三个 GGUF 仓库模型卡均声明 `license: apache-2.0`；对应来源模型卡 [FunAudioLLM/Fun-ASR-Nano-2512](https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-2512)、[funasr/paraformer-zh](https://huggingface.co/funasr/paraformer-zh)、[funasr/fsmn-vad](https://huggingface.co/funasr/fsmn-vad) 也声明 Apache-2.0。全文见 [licenses/Apache-2.0.txt](licenses/Apache-2.0.txt)。
- 本地路径：`~/WatchAgent-tools/models/funasr-gguf/`（仓库外）。选型与架构文档一致：Nano 用 F16 encoder + Q8_0 decoder，Paraformer 用上游默认 Q8，两者共用 FSMN-VAD。
- 本地核验（2026-12-17）：四个文件的大小与 SHA-256 逐项与 HuggingFace API 的 LFS `oid` 一致（见上表）。下载以 huggingface.co 官方端点为主、部分分片回退 hf-mirror.com；镜像内容仅因哈希一致才采信。

核验命令：

```bash
curl -fsSL https://github.com/modelscope/FunASR/releases/download/v1.4.29/SHA256SUMS | grep funasr-llamacpp-macos-arm64
shasum -a 256 ~/WatchAgent-tools/downloads/funasr-llamacpp-macos-arm64-v1.4.29.tar.gz
for repo_rev in "FunAudioLLM/Fun-ASR-Nano-GGUF 46e849502a867080d66d351b8dfb1018b607e509" \
  "FunAudioLLM/Paraformer-GGUF 1a5063b305a2b4e418ccffaf7be2c02a3cac6c89" \
  "FunAudioLLM/fsmn-vad-GGUF 6840bae4c5c92ee8c04faaf4db23dd0105098d7f"; do
  set -- $repo_rev
  curl -fsSL "https://huggingface.co/api/models/$1/tree/$2?recursive=true" |
    python3 -c 'import json,sys; [print((x.get("lfs") or {}).get("oid"), x["path"]) for x in json.load(sys.stdin) if x["path"].endswith(".gguf")]'
done
shasum -a 256 ~/WatchAgent-tools/models/funasr-gguf/*.gguf
```
