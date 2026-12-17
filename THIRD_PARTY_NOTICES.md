# 第三方项目与许可证登记

状态：候选登记，更新于 2026-12-17；TalkToTheHand 候选 commit 已固定并保存许可证，已本地编译双端 debug APK（未 vendor/发布/真机验证）。M1.5 已固定 FunASR llama.cpp 运行时与 Nano/Paraformer/VAD GGUF 权重 revision、文件 SHA-256 与许可，见[模型固定记录](third_party/models.md)；尚未进入应用或生产链路。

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
