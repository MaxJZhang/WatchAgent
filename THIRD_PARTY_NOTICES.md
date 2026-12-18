# 第三方项目与许可证登记

状态：候选登记，更新于 2026-12-18；TalkToTheHand 候选 commit 已固定并保存许可证，已本地编译双端 debug APK（未 vendor/发布/真机验证）。M1.5 已固定 FunASR llama.cpp 运行时与 Nano/Paraformer/VAD GGUF 权重 revision、文件 SHA-256 与许可，见[模型固定记录](third_party/models.md)；尚未进入应用或生产链路。

| 项目 | 当前用途 | 代码许可 | 注意事项 |
|---|---|---|---|
| [TalkToTheHand](https://github.com/romntica/TalkToTheHand) | 拟二开采集底座（未 vendor） | MIT | 固定 commit [920b1f1](third_party/TalkToTheHand.md)；许可全文与修改记录见该文件；2026-12-03 本地编译通过；真机验证待 M1 |
| https://github.com/PaulCoffe/watch-ai-recorder | 校验、接口、页面参考 | MIT | 不采用手机第二路录音 |
| https://github.com/etticat/clawhark | 长录与表盘参考 | MIT | Drive 不进入首版 |
| https://github.com/BasedHardware/omi | 人物、日报、任务设计参考 | MIT | 后端依赖逐项审查 |
| https://github.com/modelscope/FunASR | ASR/VAD 与 GGUF 原生运行时候选；M1.5 快测实际使用 | MIT | M1.5 使用 Release `v1.4.29` 的 macOS arm64 预编译归档（归档与二进制 SHA-256 见[模型固定记录](third_party/models.md)），未 vendor；模型权重单独许可 |
| https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-2512 | ASR 主候选来源模型 | Apache-2.0 | 固定 revision；实际 M1.5 使用其 GGUF 转换产物 |
| https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-GGUF | ASR 主候选 GGUF 权重；M1.5 实际使用 | Apache-2.0 | 2026-12-17 固定 revision；encoder f16 + decoder q8_0 文件 SHA-256 见[模型固定记录](third_party/models.md) |
| https://huggingface.co/funasr/paraformer-zh | ASR 降级/对照候选来源模型 | Apache-2.0 | 来源模型卡声明 Apache-2.0；M1.5 实际使用 FunAudioLLM/Paraformer-GGUF 的 q8 文件 |
| https://huggingface.co/funasr/fsmn-vad | VAD 候选来源模型 | Apache-2.0 | 来源模型卡声明 Apache-2.0；M1.5 实际使用 FunAudioLLM/fsmn-vad-GGUF 的 `fsmn-vad.gguf`，见[模型固定记录](third_party/models.md) |
| https://huggingface.co/funasr/ct-punc | Paraformer 路线标点候选权重 | 引入前复核模型卡 | 固定 revision 并保存 LICENSE |
| https://github.com/k2-fsa/sherpa-onnx | 匿名分离与开放集声纹运行时候选 | Apache-2.0 | 模型各自许可 |
| https://huggingface.co/pyannote/segmentation-3.0 | 语音 segmentation 候选权重 | MIT | 使用 sherpa-onnx 转换产物时仍保存原模型许可 |
| https://www.modelscope.cn/models/iic/speech_eres2netv2_sv_zh-cn_16k-common | 聚类与声纹主候选权重 | Apache-2.0 | 同时登记实际 ONNX 文件、来源与 SHA-256 |
| https://huggingface.co/funasr/campplus | 声纹可选对照权重 | 引入前复核模型卡 | 不再作为默认；仅在 ERes2NetV2 需要对照时引入 |
| https://github.com/ggml-org/whisper.cpp | 跨体系公共样本对照 | MIT | Whisper 权重与依赖另核验；不作默认引擎 |
| https://github.com/pyannote/pyannote-audio | 分离质量增强对照 | MIT | community-1 权重为 CC-BY-4.0；仅在需要时引入 |
| https://github.com/RapidAI/RapidSpeech.cpp | 仅引用公开 M1 Pro 测量 | 未发现许可证 | 不复制代码、不作为运行时依赖 |
| https://github.com/mcann1423/day-recorder | 仅行为观察 | 未发现许可证 | 不复制代码或资源 |

2026-12-02 已固定 TalkToTheHand 候选 commit `920b1f1`，详见[第三方固定记录](third_party/TalkToTheHand.md)。参考项目仅登记，未引入、未固定 commit。

## 模型权重

2026-12-17 为 M1.5 同样本快测固定以下运行时与权重，均只存于本机 `~/WatchAgent-tools/`，未 vendor 或进入应用：FunASR llama.cpp 运行时 Release `v1.4.29`（macOS arm64，MIT），Fun-ASR-Nano GGUF（encoder f16 + Qwen3-0.6B decoder q8_0）、Paraformer GGUF（q8）和共用 FSMN-VAD GGUF（均 Apache-2.0）。来源、revision、文件大小、SHA-256 与许可全文见[模型固定记录](third_party/models.md)。其余候选权重仍未引入；引入时逐项记录来源、revision、许可全文与适用范围。

FFmpeg、模型权重、字体、SDK 二进制和其他间接依赖在引入时追加。此表不是法律意见；未来分发或商用需重新审查。

## Qwen 本地链路

[部署清单](docs/runbooks/qwen-local.md)登记以下本机验证组件；权重与源码只在仓库外 `~/WatchAgent-private/qwen-v1/` 与 `~/WatchAgent-tools/`，不随仓库分发。此前 Nano / Paraformer 候选登记只适用于 M1.5 对照与回退。

| 组件 | 来源、版本与摘要 | 许可与注意事项 |
|---|---|---|
| oMLX v0.8.5 | `jundot/omlx` tag `v0.8.5` commit `318f6c65e1ba74772233e67b0c0e1b094f5ba96c`；本机因 GitHub git 拉取失败改用同 commit 源码/tarball 安装，lock 在私有目录 | Apache-2.0（全文见 [licenses/Apache-2.0.txt](third_party/licenses/Apache-2.0.txt)）；固定传递依赖：mlx-lm `0d4d3d04f8ab7ce4a51e7209e8615755a48ba94d`、mlx-embeddings `32981fa4e8064ed664b52071789dd18271fe4206`、mlx-vlm `36494b42c7676081aa3c14878b3175b90c2fedf4`、mlx-audio `1157775c1999654b1ebde41ed03d88108e23f88b`；源码保留在 `qwen-v1/src` |
| Silero VAD v6.3 | `snakers4/silero-vad` commit `63d4a2a7bfce8cd9bb39ed8fa0afcb5236d73e01`，`silero_vad.onnx` SHA-256 `f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31` | MIT（全文见 [licenses/Silero-VAD-MIT.txt](third_party/licenses/Silero-VAD-MIT.txt)） |
| Qwen3-ASR-1.7B-8bit | `mlx-community/Qwen3-ASR-1.7B-8bit` rev `a8379a2e2f9e313c9292cdf1af4055ab56d50d55`；`model.safetensors` SHA-256 `bf304b009cc7eca79283056f787b44c952d24ac22cec787b39732bba3c23c13c` | Apache-2.0（转换卡与来源 `Qwen/Qwen3-ASR-1.7B` 均声明） |
| Qwen3.8-4B-Distill-MLX-4bit | `RolanDorisTech/Qwen3.8-4B-Distill-MLX-4bit` rev `cf55f7bbf47c3bef9aa725ba6d5cfd274caa858c`；`model.safetensors` SHA-256 `e85e19d5f88637ac0d7ea779d425c4b2d734a222078440f30f72c78db67fddcb`，`tokenizer.json` `06b9509352d2af50381ab2247e083b80d32d5c0aba91c272ca9ff729b6a0e523` | 量化卡 README 与来源 `empero-ai/Qwen3.8-4B-Distill` rev `c83cb7aa2999d2f35c43e9ae0634a30eb8985a1e` 模型卡声明 Apache-2.0，但量化/蒸馏仓均未附独立 LICENSE 文件；基础 `Qwen/Qwen3.5-4B` rev `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a` 为 Apache-2.0，教师 `Qwen/Qwen3.8-2.4T-A95B` rev `4f885e51d6bbfee5866446d56d3f96f336c39723` 为 Qwen3.8-Max License（允许使用/修改/分发/蒸馏衍生，须保留版权与许可声明；商业规模阈值见[全文](third_party/licenses/Qwen3.8-Max.txt)）；仅本机评估，分发前保留声明并复核许可链 |
| Qwen3.5-4B-OptiQ-4bit | `mlx-community/Qwen3.5-4B-OptiQ-4bit` rev `4d4b423e71999777417dd587f429c9ad06e15dc0`；`model.safetensors` `5d59fea455202270c0f7f71a1902516b06457df5600c3182e1ff9163c33287c1`，`optiq_vision.safetensors` `2f3a952d401ef2e5735c0b56a0b718e338224a0d7af717f80a9315c26bdd8577`，`optiq/mtp.safetensors` `a5b658f4145445564c3f7990fd7c3b551b8a2de990c0a743ddde05736e8ded30`，`tokenizer.json` `87a7830d63fcf43bf241c3c5242e96e62dd3fdc29224ca26fed8ea333db72de4` | Apache-2.0（上游 `Qwen/Qwen3.5-4B` 同）；仅下载用于对照，未进入默认链路 |
| MossFormer2 SE 48K fp16 MLX | `starkdmi/MossFormer2-SE-fp16` rev `dd04b1b736b9f49951433b7f051cd8d32eb024b6`；`model.safetensors` `61e63484df9c2be7e1111ca0346d431422a98b263331021a67c2d7ddb2f67a85`；来源 `alibabasglab/MossFormer2_SE_48K` rev `eff8c97925c8bec812af707814b3e5d777fd4503` | Apache-2.0；仅私有降噪评估，未进入默认链路 |
| FRCRN SE 16K fp32 MLX | `moonbox-dev/FRCRN_SE_16K-MLX` rev `221cc452801836688a1701761bf2d2aa65a7c7df`；`fp32/model.safetensors` `a8338a1874a5860392f3206755e738698c72792b3086b94509913ad30d3e5760`；来源 `alibabasglab/FRCRN_SE_16K` rev `3766e6a64b` | Apache-2.0；仅私有降噪评估，未进入默认链路 |
| Inworld Voice Isolator v1 | `inworld/voice-isolator` rev `9b0285b3fe8403aa8e2f1dbb2165a80a4294c970`；`denoiser.safetensors` `647335a6aeb4dc706b895532c209d51e0e84a4849d17b339f00d4392a050ae53` | Apache-2.0；仅私有降噪评估，未进入默认链路 |
| NumPy 2.2.6 / ONNX Runtime 1.23.2 | client venv（VAD 推理） | BSD-3-Clause / MIT |
| FFmpeg 8.1（系统 Homebrew） | 解码与重采样，不 vendor | 构建选项与 GPL/LGPL 许可分发前复核 |
