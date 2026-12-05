# Watch Agent

个人语音记录与回顾工具：三星 Galaxy Watch7 录音，经小米手机传到 iMac，完成转写、说话人区分、人物确认、日报和待办，再在手机与手表上展示。

**当前状态：M1 平台证伪进行中（2026-12-05，本轮暂停）。空工程与原版 TalkToTheHand `920b1f1` 均已在 Watch7 与小米 17 Ultra 上完成安装与短录音 Data Layer 冒烟；首轮“丢失”的手表尾段已找回（2,429,255 B/594.40 s，SHA-256 一致）并经应用打开恢复重传，ACK 后删除。A3 原版配置复测收到 2 个完整段（515.73 s/514.89 s），但首段墙钟/解码差约 52 s（上游 VAD 丢静音且无缺口记录），重启恢复依赖电池白名单。补丁 `4eeecc8` 已安装并完成 A3P-20261205-01：3 个 511 s 段，时间轴差降至 2.5–6.1 s，重启尾段 32.02 s 恢复重传；BootRecovery 自动创建会话但进入 PAUSED，RESUME 后继续，重启后首段待观察。剩余修复与收尾留待下次；门槛 A 未通过前不进入 M1.5。仓库仍无产品功能或应用自动化测试；CI 运行文档检查、单元测试和双端构建。**

**日常进展与下一步见 [开发进展](docs/06-progress.md)；开始开发前请读 [开发指南](docs/07-development-guide.md)。**

## 快速检查

当前唯一可运行的检查是文档链接/锚点与对应单元测试，需要 Python 3.10+：

```bash
git clone https://github.com/MaxJZhang/WatchAgent.git
cd WatchAgent
python3 scripts/check_docs.py
python3 -m unittest discover -s tests -v
```

CI（[ci.yml](.github/workflows/ci.yml)）在 push 和 PR 时运行同一组命令，并运行双端 debug 构建。私有材料、密钥和本地配置不进入仓库；约定见[开发指南](docs/07-development-guide.md)。

Android 空工程构建（需 JDK 21 与 Android SDK 35）：

```bash
./gradlew :wear:assembleDebug :mobile:assembleDebug
```

## 已确认的范围

- 单用户个人原型，允许侧载，由个人业余时间与 AI 协作开发。
- 手表是唯一麦克风；手机负责中继、粗定位、展示和本地提醒，不补录。10 小时不是硬指标，先实测续航、温升和后台存活，再逐步提高可用录音时长。
- 中文为主、夹杂英文；人物身份采用声纹匹配与人工确认，陌生人不能仅凭声音自动得到姓名。
- 现场回顾由用户主动点按触发；待办由系统提取、用户确认后才提醒。
- iMac M1 16GB/1TB 基本全天在线，运行处理服务和本地网页管理台。
- 原始音频默认保留 30 天，文本、日报和待办长期保留；粗定位只用于命名常用地点。
- 已有 LLM API。腾讯云位于上海，配置为 2核 CPU、2GB 内存、50GB SSD、300GB 月流量、3Mbps 峰值带宽，镜像 Ubuntu 26.04 LTS；默认只承担加密网络入口，不作为原始音频仓库或 ASR  worker。
- 仅在合法、授权的场景录音。不实现隐藏系统录音状态、绕过权限或规避监管的功能。

## 推荐技术起点

| 层 | 起点 | 当前判断 |
|---|---|---|
| 手表与手机采集 | `romntica/TalkToTheHand`，固定版本二开 | MIT、Kotlin、Wear + Mobile、AAC 分段与 ChannelClient；先验证国行 Watch7 与小米的 Data Layer |
| 完整功能参考 | `PaulCoffe/watch-ai-recorder` | MIT；参考 SHA-256、ACK、FastAPI 和页面，不采用手机第二路录音 |
| 长录与表盘参考 | `etticat/clawhark` | MIT；作者主要测试 Pixel Watch 3，不能据此承诺 Watch7 续航 |
| ASR 主候选 | Fun-ASR-Nano-2512 GGUF + FSMN-VAD | 中文夹英文与远场候选；官方 macOS arm64 原生运行时；先用 VAD 段级证据，M1 长时性能待测 |
| ASR 降级/对照 | Paraformer-zh GGUF + FSMN-VAD，必要时另接 CT-Punc | 非自回归、热词路线成熟；用于速度与稳定性对照；字级时间戳需另验对应 FunASR 路径 |
| 匿名分离与声纹 | sherpa-onnx + pyannote segmentation-3.0 + ERes2NetV2 | 同一 embedding 服务 chunk 内聚类与开放集匹配；阈值和 DER 必须实测 |
| 跨体系 ASR 对照 | whisper.cpp 多语模型 | 只跑公共/少量代表样本，不作中文主引擎或完整压力测试的默认一臂 |
| 产品模型参考 | `BasedHardware/omi` | 人物、日报、任务设计可借鉴；整仓后端依赖过重，不直接搬迁 |
| 服务端 | FastAPI + SQLite/FTS5 + 文件存储 + 单 worker | 先满足单用户，不引入 Redis、图数据库和独立向量数据库 |
| 客户端 | Kotlin + Jetpack Compose / Wear Compose | 与 Data Layer 和后台能力一致，避免再维护一套 Flutter 原生桥 |

## 文档

完整导航见[文档中心](docs/README.md)。

1. [开发进展](docs/06-progress.md)：实际完成、里程碑状态、当前待办、阻塞和下一步。
2. [开发指南](docs/07-development-guide.md)：环境信息、任务流程、验证、审阅、交付和文档维护。
3. [需求基线](docs/00-requirements-baseline.md)：已确认事实、假设和待补信息。
4. [开源项目调研](docs/research/01-open-source-landscape.md)：项目、许可证、适配程度与证据。
5. [产品 PRD](docs/01-prd.md)：场景、功能优先级、页面和验收口径。
6. [系统架构](docs/02-architecture.md)：组件、数据流、接口、数据模型与安全。
7. [评价 Benchmark](docs/03-benchmark.md)：测试集、指标、门槛和真机实验。
8. [执行清单](docs/04-execution-plan.md)：阶段、任务、依赖、验收和止损条件。
9. [开发策略与治理](docs/05-development-strategy.md)：AI 协作、测试、发布和文档规则。
10. [任务记录模板](docs/templates/task.md)：任务范围、失败路径、测试、回滚与审阅记录。
11. [产品与工程双视角审查](docs/reviews/01-product-engineering-review.md)：历史评审记录；现行规范以 v0.3 文档为准。
12. [架构决策记录](docs/adr/README.md)：重大选择的确认与变更。

## 功能路线的四个门槛

1. 在同一台国行 Watch7 与小米17 Ultra 上完成 Data Layer 双向小文件传输。
2. 从可见的手表页面主动启动 microphone 前台服务，回表盘、熄屏后录音仍继续，系统录音状态可见。
3. 完成一次跨分段的 30–45 分钟测试，覆盖蓝牙中断、手机冷杀和手表重启；任何缺口都必须可见，不能静默丢音。
4. 用第一段真实手表音频做 Nano 与 Paraformer 的小样本快测（M1.5），再在 M3b 用相同分离管线和完整指标锁定默认引擎；whisper.cpp 只作跨体系参照。

第 1–3 项属于 M1/M2a，第 4 项属于 M1.5/M3b；对应门槛未通过前，不进入后续实时人物回顾、自动提醒或复杂长期记忆。

## 仍需用户补充但不阻塞评审的信息

原始音频的 iMac 保存路径由用户既有 WPS 云备份覆盖，本项目不重复建设原音备份。手表是 40mm 还是 44mm、当前 Wear OS/One UI Watch 版本；小米当前系统版本；LLM API 的协议、模型与计费方式；iMac 的 macOS 版本及家庭网络是否有公网入口。上述信息只用于落实环境和成本，不改变当前产品主线。
