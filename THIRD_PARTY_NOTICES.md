# 第三方项目与许可证登记

状态：候选登记；TalkToTheHand 候选 commit 已固定并保存许可证，尚未 vendored、编译或发布。正式引入时补依赖许可证。

| 项目 | 当前用途 | 代码许可 | 注意事项 |
|---|---|---|---|
| [TalkToTheHand](https://github.com/romntica/TalkToTheHand) | 拟二开采集底座（未 vendor） | MIT | 固定 commit [920b1f1](third_party/TalkToTheHand.md)；许可全文与修改记录见该文件；真机验证待 M1 |
| https://github.com/PaulCoffe/watch-ai-recorder | 校验、接口、页面参考 | MIT | 不采用手机第二路录音 |
| https://github.com/etticat/clawhark | 长录与表盘参考 | MIT | Drive 不进入首版 |
| https://github.com/BasedHardware/omi | 人物、日报、任务设计参考 | MIT | 后端依赖逐项审查 |
| https://github.com/modelscope/FunASR | ASR/VAD/分离候选 | MIT | 模型权重单独许可 |
| https://huggingface.co/funasr/paraformer-zh | ASR 候选权重 | Apache-2.0 | 固定 revision 并保存模型卡 |
| https://huggingface.co/funasr/fsmn-vad | VAD 候选权重 | 引入前复核模型卡 | 固定 revision 并保存 LICENSE |
| https://huggingface.co/funasr/ct-punc | 标点候选权重 | 引入前复核模型卡 | 固定 revision 并保存 LICENSE |
| https://huggingface.co/funasr/campplus | 声纹候选权重 | 引入前复核模型卡 | 固定 revision 并保存 LICENSE |
| https://github.com/ggml-org/whisper.cpp | ASR 对照 | MIT | Whisper 权重与依赖另核验 |
| https://github.com/k2-fsa/sherpa-onnx | 分离/声纹备选 | Apache-2.0 | 模型各自许可 |
| https://github.com/mcann1423/day-recorder | 仅行为观察 | 未发现许可证 | 不复制代码或资源 |

2026-12-02 已固定 TalkToTheHand 候选 commit `920b1f1`，详见[第三方固定记录](third_party/TalkToTheHand.md)。参考项目仅登记，未引入、未固定 commit。

## 模型权重

当前未引入任何模型权重，因此没有可固定的 revision。上方 ASR/声纹模型行只是候选；M1.5/M3b 实际引入时逐项记录来源、revision、许可全文与适用范围。

FFmpeg、模型权重、字体、SDK 二进制和其他间接依赖在引入时追加。此表不是法律意见；未来分发或商用需重新审查。
