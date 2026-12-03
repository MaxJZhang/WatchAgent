# 开源项目调研与复用建议

版本：v0.2｜核验日期：2026-12-03

## 1. 调研口径

本次核验官方仓库、许可证、README、部分源码和 Android 官方文档。没有编译候选项目，也没有在用户的 Watch7、小米和 iMac 上实测。因此“有实现”不等于“目标设备可用”，“有 Release”不等于长录稳定。

项目分为四类：**二开底座**、**复用模块**、**产品参考**、**排除**。许可证按代码与模型权重分别判断；公开仓库没有许可证不等于可自由复制。

## 2. 结论

没有一个项目能在这套国行设备上开箱完成全部需求。最省工作量的路线不是整仓照搬 Omi，而是：

- 以 **TalkToTheHand** 验证并改造手表采集、分段和手机传输。
- 从 **watch-ai-recorder** 选择性复用 SHA-256、ACK、后台接口和页面；关闭手机第二路录音。
- 用 **ClawHark** 对照长录、离腕暂停和表盘设计，首版不引入 Google Drive。
- 用 **Omi** 的人物、日报和任务状态设计产品，不搬它的整套云依赖。
- ASR 以 **Fun-ASR-Nano-2512 GGUF + FSMN-VAD** 为主候选，以 **Paraformer-zh GGUF + FSMN-VAD** 为降级和对照；whisper.cpp 只保留跨体系公共样本对照。M3b 前不锁定生产默认，不以项目宣传或其他芯片数字代替本机实测。
- 匿名分离与声纹优先共用 **sherpa-onnx + pyannote segmentation-3.0 + ERes2NetV2**；CAM++ 降为对照，pyannote community-1 仅在实测分离不足时引入。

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

### 5.1 当前候选组合

**主候选不是已经验收的生产默认。**M1.5/M3b 仍须在同一批真实授权手表音频上证伪；本机没有模型实测结果，M3b 前不新增 Accepted ADR。

| 环节 | 当前候选 | 选择理由与已知边界 |
|---|---|---|
| ASR 主候选 A | [Fun-ASR-Nano-2512](https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-2512) 的 [GGUF](https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-GGUF)，F16 encoder + Q8_0 decoder + FSMN-VAD | 800M；中文、英文、日文及中文口音/方言；Apache-2.0。优先验证远场与噪声质量；没有已验证的原生词级时间戳，先用 VAD 段级证据 |
| ASR 对照/降级 B | [Paraformer-zh](https://huggingface.co/funasr/paraformer-zh) GGUF + FSMN-VAD，必要时另接 CT-Punc | 220M、非自回归、Apache-2.0；中文夹英文与热词路线成熟。用于吞吐、稳定性对照；GGUF 先用 VAD 段级证据，字级时间戳需另验支持该输出的 FunASR 路径 |
| ASR 运行时 | [FunASR llama.cpp/GGUF](https://github.com/modelscope/FunASR/tree/main/runtime/llama.cpp) | 工具 MIT；已有 macOS arm64 预编译包，内置 FSMN-VAD 和 SRT。先用 CPU、单 worker、`batch=1`、4 线程；官方 GGUF 二进制不含说话人聚类 |
| 匿名分离与声纹 | [sherpa-onnx](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/models.html) + [pyannote segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0) FP32 + [ERes2NetV2](https://www.modelscope.cn/models/iic/speech_eres2netv2_sv_zh-cn_16k-common) ONNX | sherpa-onnx Apache-2.0；segmentation MIT；ERes2NetV2 权重 Apache-2.0。同一 embedding 用于 chunk 内聚类和后续开放集匹配，避免两套向量 |
| 分离增强对照 | [pyannote community-1](https://github.com/pyannote/pyannote-audio#benchmark) | 代码 MIT、权重 CC-BY-4.0；speaker counting/assignment 与 exclusive 输出有优势。仅在当前组合 DER 或重叠处理不达标时引入，不与首版并行建设 |

### 5.2 公开证据及不可外推部分

- Fun-ASR-Nano 官方行业测试的 Nearfield/Farfield/Complex Background CER 分别为 7.79/5.79/14.59%，Paraformer v2 为 8.11/9.55/15.19%。这是厂商数据，不是 Watch7 证据，但足以把 Nano 纳入主候选。
- FunASR 的 184 段中文 CPU 对照在内置 VAD 后报告：SenseVoiceSmall 8.01%、Nano 8.30%、Paraformer 9.85%、whisper.cpp large-v3-turbo 23.15% micro-CER。该页没有披露足以映射到本机的 CPU 型号，因此只用于同体系初筛；Nano 也不是所有数据集都第一。
- RapidSpeech.cpp 报告 M1 Pro 上 Nano Q4 的 CPU/Metal RTF 中位数为 0.172/0.106，峰值 RSS 981/1118 MB。硬件、量化和运行时均与本候选不同，不能写成基础款 M1 的预期成绩。该仓库截至本次核验没有 LICENSE/COPYING，**只引用测量，不复制代码或增加依赖**。
- ERes2NetV2 中文 200k 模型卡的 CN-Celeb EER 为 3.81%，CAM++ 为 4.32%；3D-Speaker 的 Intel Xeon 3 秒音频 ONNX RTF 分别为 0.142/0.049。ERes2NetV2 更慢但模型仅约 71.4 MB，短语音和中文指标使其成为主候选；这些 EER 不能替代手表跨日开放集误接受测试。
- pyannote 官方统一口径下，community-1 在多数集合优于 legacy 3.1，但不同论文/仓库的 DER collar、重叠处理和数据划分可能不同，不把 3D-Speaker 与 pyannote 表格横向拼成排名。

### 5.3 不列为默认的候选

| 候选 | 当前判断 |
|---|---|
| SenseVoiceSmall | 非自回归、速度快，FunASR 184 段集合略优于 Nano；但模型卡是单独 Model License，且没有 Nano 的上下文路线。只作补充对照，不并列建设生产管线 |
| FireRedASR2-AED | 公开中文指标和词级时间戳很强；官方说明只在 Linux Ubuntu 22.04 测试，缺少 macOS/M1 长时证据，留作后续精度挑战者 |
| Qwen3-ASR 0.6B/1.7B | 52 语种超出当前需求，自回归解码与集成成本更高，缺少基础款 M1 持续负载证据 |
| MOSS-Transcribe-Diarize 0.9B | 联合输出文字、时间戳和匿名人物有吸引力；长输出依赖自回归生成和自定义代码，没有本机长时稳定性证据 |
| Apple SpeechAnalyzer | Apple Silicon 上有速度潜力，但模型随 OS 变化、缺少公开中文手表指标，还需要 Swift helper，也不提供本项目所需开放集声纹 |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | MIT，Apple Silicon 支持成熟；只作跨体系公共样本参照，不承担中文主引擎与完整压力测试。`tinydiarize` 不作中文分离依据 |
| [WhisperX](https://github.com/m-bain/whisperX) | 只有段级证据被实测证明不足时才评估；中英混说对齐模型和覆盖率需单独测 |

### 5.4 M1 资源与时间轴约束

ASR 与分离串行运行，每次只处理一个 10–15 分钟 chunk，不一次性展开全天 PCM。Nano Q8 权重约 1.27 GB；segmentation-3.0 FP32 约 5.7 MB；ERes2NetV2 约 71.4 MB。权重小不等于端到端 RSS 已有保证，仍须记录推理缓冲区、峰值 RSS、swap、OOM 和泄漏。

10 小时音频完整链路仍以不超过 8 小时为压力目标。为给传输、排队和外部 LLM 留出约 2 小时，建议 ASR + 匿名分离的串行总 RTF 不超过 0.6；这只是资源预算，不是实测结论。

Nano 文本段与 speaker turn 按原始媒体时间的最大重叠映射。重叠不足、多人竞争和短插话保留 `unknown/multi`；VAD 段级起止可用于证据，不伪造词级精度。聚类阈值、声纹实名阈值和 `num_speakers` 不照搬官方示例，均须用本项目开发/验证集标定。

### 必须区分的输出

VAD 只找语音；ASR 只转文字；diarization 输出录音内的 `speaker_0/1`；embedding 只是向量；1:N 声纹匹配还必须支持开放集拒识。任何一个环节都不能直接输出陌生人姓名。

ERes2NetV2 的聚类标签只在本 chunk 内有效。跨分段、跨天必须使用注册声纹、聚类质心和人工合并/拆分；低置信度保留未知。自动声纹只产生身份建议，人工确认路径不因模型上线而移除。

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
3. FunASR 工具 MIT 不覆盖全部模型；Nano/Paraformer/ERes2NetV2 当前模型卡为 Apache-2.0，SenseVoiceSmall 等自定义模型许可需单独审查。实际使用 GGUF/ONNX 转换产物时仍保存原权重许可。
4. pyannote、WeSpeaker 等权重逐项核验；segmentation-3.0 为 MIT，community-1 为 CC-BY-4.0；FFmpeg 保存构建参数，避免无意中引入 GPL/nonfree 组件。
5. RapidSpeech.cpp 与 Day Recorder 等无许可证仓库不复制源码、资源或翻译文本；公开测量与可观察行为可以作为研究证据，但不能替代使用许可。
6. 建立 `THIRD_PARTY_NOTICES.md` 和模型 revision 清单；未来商用前重新做法务审查。

## 9. 主要证据

- [TalkToTheHand 录音服务](https://github.com/romntica/TalkToTheHand/blob/main/wear/src/main/java/com/jinn/talktothehand/presentation/VoiceRecorderService.kt)、[录音实现](https://github.com/romntica/TalkToTheHand/blob/main/wear/src/main/java/com/jinn/talktothehand/presentation/VoiceRecorder.kt)、[文件传输](https://github.com/romntica/TalkToTheHand/blob/main/wear/src/main/java/com/jinn/talktothehand/presentation/FileTransferManager.kt)
- [watch-ai-recorder 数据层与接口](https://github.com/PaulCoffe/watch-ai-recorder/blob/main/docs/CONTRACTS.md)、[录音服务](https://github.com/PaulCoffe/watch-ai-recorder/blob/main/wear/src/main/java/dev/watchairecorder/wear/service/WatchRecorderService.kt)
- [ClawHark 支持设备与限制](https://github.com/etticat/clawhark/blob/main/docs/SUPPORTED_DEVICES.md)
- [Omi Daily Summary 模型](https://github.com/BasedHardware/omi/blob/main/backend/models/daily_summary.py)、[任务页面](https://github.com/BasedHardware/omi/blob/main/app/lib/pages/action_items/action_items_page.dart)
- [Oil Book：如何使用 AI 长期开发一个复杂项目](https://book.oiloil.org/articles/agent-long-project-management)。本次只读取公开可见部分，采用其中许可证/维护性选型、原生技术判断和里程碑独立验收建议；未声称读取付费部分。
- [FunASR 模型选择](https://github.com/modelscope/FunASR/blob/main/docs/model_selection.md)、[GGUF 运行时](https://github.com/modelscope/FunASR/tree/main/runtime/llama.cpp)、[中文 CPU 对照](https://github.com/modelscope/FunASR/blob/main/runtime/llama.cpp/BENCHMARKS.md)。
- [Fun-ASR-Nano 模型卡](https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-2512)、[Nano GGUF 量化与大小](https://huggingface.co/FunAudioLLM/Fun-ASR-Nano-GGUF)。
- [RapidSpeech.cpp M1 Pro 报告](https://github.com/RapidAI/RapidSpeech.cpp/blob/main/benchmarks/reports/2026-07-17-m1pro.md)及其[测量方法](https://github.com/RapidAI/RapidSpeech.cpp/blob/main/benchmarks/README.md)；只作硬件参考，未采用代码。
- [sherpa-onnx 分离组合](https://k2-fsa.github.io/sherpa/onnx/speaker-diarization/models.html)、[3D-Speaker 基准](https://github.com/modelscope/3D-Speaker)、[ERes2NetV2 中文模型卡](https://www.modelscope.cn/models/iic/speech_eres2netv2_sv_zh-cn_16k-common)与 [ONNX CPU RTF](https://github.com/modelscope/3D-Speaker/tree/main/runtime/onnxruntime)。
- [pyannote community-1/3.1 统一 DER 对照](https://github.com/pyannote/pyannote-audio#benchmark)、[FireRedASR2S](https://github.com/FireRedTeam/FireRedASR2S)、[whisper.cpp](https://github.com/ggml-org/whisper.cpp)。
