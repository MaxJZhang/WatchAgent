# 开源项目调研与复用建议

版本：v0.1｜核验日期：2026-12-02

## 1. 调研口径

本次核验官方仓库、许可证、README、部分源码和 Android 官方文档。没有编译候选项目，也没有在用户的 Watch7、小米和 iMac 上实测。因此“有实现”不等于“目标设备可用”，“有 Release”不等于长录稳定。

项目分为四类：**二开底座**、**复用模块**、**产品参考**、**排除**。许可证按代码与模型权重分别判断；公开仓库没有许可证不等于可自由复制。

## 2. 结论

没有一个项目能在这套国行设备上开箱完成全部需求。最省工作量的路线不是整仓照搬 Omi，而是：

- 以 **TalkToTheHand** 验证并改造手表采集、分段和手机传输。
- 从 **watch-ai-recorder** 选择性复用 SHA-256、ACK、后台接口和页面；关闭手机第二路录音。
- 用 **ClawHark** 对照长录、离腕暂停和表盘设计，首版不引入 Google Drive。
- 用 **Omi** 的人物、日报和任务状态设计产品，不搬它的整套云依赖。
- ASR 用真实音频比较 **FunASR** 和 **whisper.cpp** 后再定，不以项目宣传或公开 GPU 数字代替 M1 实测。

## 3. Wear OS 完整项目

| 项目 | 已核验能力 | 许可与维护迹象 | 适配判断 |
|---|---|---|---|
| [TalkToTheHand](https://github.com/romntica/TalkToTheHand) | Kotlin；Wear + Mobile；microphone FGS；AudioRecord + MediaCodec；AAC/ADTS；按大小分段；ChannelClient；WorkManager；表盘 complication | MIT；GitHub API 显示 2025-12-15 创建、2026-11-01 推送、20 commits、2 stars | **首选采集底座。** 结构较轻，ADTS 对异常中止友好。需改为按时间分段、补内容校验和幂等 ACK；代码由 Gemini 辅助生成且社区很小，必须真机回归 |
| [watch-ai-recorder](https://github.com/PaulCoffe/watch-ai-recorder) | Wear + Android + FastAPI + Web；Watch Only 模式；ChannelClient；离线队列；SHA-256；转写、分离、摘要、待办和时间线 | MIT；2026-11-26 创建、11-28 推送、27 commits、1 star | **最完整的功能参考。** 项目极新；双麦同步、手机透明 Activity/悬浮窗权限、单一 M4A 长文件都不是首版所需。可参考代码，不建议整仓作为长期基线 |
| [ClawHark](https://github.com/etticat/clawhark) | 16kHz、30 分钟 AAC 分片、重试、手机中继、离腕/睡眠暂停、表盘、健康数据、Drive 上传 | MIT；2026-02-28 创建、11-30 推送、14 commits、1 star | **长录与表盘模块参考。** 作者主要使用 Pixel Watch 3 + Pixel 9；“16 小时”是作者调优口径，不是 Watch7 证据。Drive 链路替换为自有后端 |
| [WristRecorder](https://github.com/tberghuis/WristRecorder) | Wear + Mobile；录音、播放、实体键；ZIP + ChannelClient | MIT；2026-11 有提交 | **仅参考 UI 和文件管理。** 8kHz PCM、整包 ZIP、缺少持久传输队列，不适合长录底座 |
| [Day Recorder](https://github.com/mcann1423/day-recorder) | 15 分钟 AAC/M4A、低电量停止、传输队列、SHA-256；功能设计贴近 | GitHub API `license=null`；2026-11-29 推送 | **不得复制代码。** 可观察行为；作者补充明确许可后再评估二开 |

2026-12-02 已固定 TalkToTheHand 候选 commit `920b1f1`，MIT 许可证全文与修改记录见[第三方固定记录](../../third_party/TalkToTheHand.md)；尚未编译、vendor 或真机验证。

### 采集底座的关键差异

TalkToTheHand 的优势是流式 ADTS AAC 和较小范围；watch-ai-recorder 的优势是端到端功能和校验；ClawHark 的优势是长录产品化细节。首版只保留一个采集代码底座，避免同时维护三套录音服务。

首版采用 **10–15 分钟独立分段、失败整段重传、内容校验后 ACK**。`ChannelClient` 本身不持久化、不自动重试，也不提供完整的断点续传协议。只有实测证明整段重传代价过高时，才基于 `sendFile(startOffset)` 与追加写入实现字节级续传。

AAC 先于 Opus。候选完整应用已有 AAC 路径；Opus 还需要验证 Watch7 编码器、封装、NDK 和实际功耗，不能仅凭理论压缩率引入。

## 4. 官方平台约束

[Android microphone FGS 文档](https://developer.android.com/develop/background-work/services/fgs/service-types#microphone)要求 `RECORD_AUDIO`、`FOREGROUND_SERVICE_MICROPHONE` 和 `foregroundServiceType="microphone"`。应用可以在用户启动后回到后台继续采集，但从后台或普通 `BOOT_COMPLETED` 接收器冷启动受到限制。首版以用户在可见手表页面主动开始为准，不承诺开机即录。

[Wear Data Layer 客户端文档](https://developer.android.com/training/wearables/data/client-types)说明：`MessageClient` 不持久化且不重试；`ChannelClient` 适合大文件和流，但离线不可用；`DataClient/Asset` 可离线同步但会产生额外副本。本项目选择“本地持久队列 + ChannelClient + 自有重试/ACK”。

[中国版 Wear OS 文档](https://developer.android.com/training/wearables/creating-app-china)提示部分中国手机没有预装 Google Play services。国行 Watch7 与小米的配对方式、Play services 和 Data Layer 可用性是第一项证伪实验，不能从其他 Wear OS 设备推断。

## 5. ASR、分离与声纹

| 项目 | 已核验能力与许可 | 适用判断 |
|---|---|---|
| [FunASR](https://github.com/modelscope/FunASR) | 工具 MIT，模型权重分别许可；CPU 路径；VAD、ASR、标点、说话人组件 | **基线管线。** [Paraformer-zh](https://huggingface.co/funasr/paraformer-zh) 模型卡标注 Apache-2.0、中文英文混合、16kHz、时间戳；可组合 FSMN-VAD、CT-Punc、CAM++。M1 速度、内存和真实手表音频质量未知 |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | MIT；Apple Silicon 的 NEON、Accelerate、Metal、Core ML；VAD；多语模型 | **原生对照方案。** 部署与 M1 支持明确；不含完整中文分离和实名身份系统，需另配组件。`tinydiarize` 是实验性 speaker-turn，不作中文分离依据 |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | Apache-2.0，模型另计；支持 M1、ONNX、分离、声纹等 | whisper.cpp 路线的分离/声纹候选；比 FunASR 多一层时间戳与标签集成 |
| [WhisperX](https://github.com/m-bain/whisperX) | BSD-2-Clause；faster-whisper、对齐与 pyannote 组合 | **专项对照。** 中英混说时对齐模型选择和覆盖率需单独测，不设为默认 |
| [pyannote.audio](https://github.com/pyannote/pyannote-audio) | 代码 MIT；权重许可和下载条件另计 | 重叠语音分离的增强候选；M1/MPS 完整管线未验证 |
| [3D-Speaker](https://github.com/modelscope/3D-Speaker) / [WeSpeaker](https://github.com/wenet-e2e/wespeaker) | 代码 Apache-2.0；权重可能随数据集许可 | 声纹模型备选，不在首版同时引入完整框架 |

### 必须区分的输出

VAD 只找语音；ASR 只转文字；diarization 输出录音内的 `speaker_0/1`；embedding 只是向量；1:N 声纹匹配还必须支持开放集拒识。任何一个环节都不能直接输出陌生人姓名。

FunASR 的 CAM++ 聚类标签只在本录音内有效。跨分段、跨天必须使用注册声纹、聚类质心和人工合并/拆分；低置信度保留未知。

## 6. 完整第二大脑与记忆项目

| 项目 | 判断 |
|---|---|
| [Omi](https://github.com/BasedHardware/omi) | MIT、社区和提交量较大，含硬件、Flutter、macOS、后端；有人物详情、每日回顾、任务候选与记忆模型。**产品参考，不整仓搬迁。** 没有 Wear OS 客户端，后端涉及 Firebase/GCP、Redis 等服务，改造和运维超出个人首版需要 |
| [mem0](https://github.com/mem0ai/mem0) | Apache-2.0；适合事实提取和语义检索对照，不提供手表采集、人物状态机、日报和提醒。托管平台分数不能当作开源自托管结果 |
| [Graphiti](https://github.com/getzep/graphiti) | Apache-2.0；适合有有效期的人物关系与事件。只有结构化 SQL 无法满足时再试，首版不引入图数据库 |
| [Letta](https://github.com/letta-ai/letta) | 更适合有自主调度和工具调用的 Agent；首版敏感录音不需要自主改写记忆 |
| [Zep](https://github.com/getzep/zep) | 当前公开仓不是 Zep 产品服务端，排除“开源自托管 Zep 服务端”的设想；需要时看 Graphiti |
| [Screenpipe](https://github.com/screenpipe/screenpipe) | 桌面音频/屏幕时间线有参考价值，但当前为商业许可证，不作为代码底座 |
| [Khoj](https://github.com/khoj-ai/khoj) | AGPL-3.0，且缺少目标采集和人物任务链；只参考自动化与通知 |

首版采用结构化 SQL + FTS5。删除一段对话时，关联摘要、任务候选、向量与人物统计都要能追溯并重建；这比提前引入“长期记忆框架”更重要。

## 7. 商业产品与硬件对照

Omi、Plaud、Bee 可用于比较佩戴位置、续航、日报和人物功能，但其厂商续航和准确率不能套到 Watch7。Plaud 的公开模板不等于 SDK、固件和云后端开源；Bee CLI 的 conversations/facts/todos/daily 导出结构可参考，核心设备和云并不开源。

若 Watch7 实测试验无法达到可用录音时长或拾音质量，专用硬件是产品路线变更，不是继续在手表代码上堆补丁。是否购买硬件需用户另行决定。

## 8. 许可证与固定版本规则

1. 每个二开项目固定 commit，不直接跟随 `main`；保存 LICENSE、来源和修改记录。
2. Day Recorder 等无许可证仓库不复制源码、资源或翻译文本。
3. FunASR 工具 MIT 不覆盖全部模型；SenseVoiceSmall 等自定义模型许可需单独审查。
4. pyannote、WeSpeaker 等权重逐项核验；FFmpeg 保存构建参数，避免无意中引入 GPL/nonfree 组件。
5. 建立 `THIRD_PARTY_NOTICES.md` 和模型 revision 清单；未来商用前重新做法务审查。

## 9. 主要证据

- [TalkToTheHand 录音服务](https://github.com/romntica/TalkToTheHand/blob/main/wear/src/main/java/com/jinn/talktothehand/presentation/VoiceRecorderService.kt)、[录音实现](https://github.com/romntica/TalkToTheHand/blob/main/wear/src/main/java/com/jinn/talktothehand/presentation/VoiceRecorder.kt)、[文件传输](https://github.com/romntica/TalkToTheHand/blob/main/wear/src/main/java/com/jinn/talktothehand/presentation/FileTransferManager.kt)
- [watch-ai-recorder 数据层与接口](https://github.com/PaulCoffe/watch-ai-recorder/blob/main/docs/CONTRACTS.md)、[录音服务](https://github.com/PaulCoffe/watch-ai-recorder/blob/main/wear/src/main/java/dev/watchairecorder/wear/service/WatchRecorderService.kt)
- [ClawHark 支持设备与限制](https://github.com/etticat/clawhark/blob/main/docs/SUPPORTED_DEVICES.md)
- [Omi Daily Summary 模型](https://github.com/BasedHardware/omi/blob/main/backend/models/daily_summary.py)、[任务页面](https://github.com/BasedHardware/omi/blob/main/app/lib/pages/action_items/action_items_page.dart)
- [Oil Book：如何使用 AI 长期开发一个复杂项目](https://book.oiloil.org/articles/agent-long-project-management)。本次只读取公开可见部分，采用其中许可证/维护性选型、原生技术判断和里程碑独立验收建议；未声称读取付费部分。
