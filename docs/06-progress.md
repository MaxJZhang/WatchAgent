# Watch Agent 开发进展

更新日期：2026-12-18 · 当前阶段：**M1.5 第一批真实拾音，进行中** · 规范基线：v0.3

> 本页是项目状态的唯一日常总账。[执行清单](04-execution-plan.md)定义完整阶段计划，本页只记录实际完成、当前可执行任务、阻塞和下一步。没有证据的项目不标完成，不填写没有依据的百分比。

## 1. 当前快照

2026-12-18 用户已确定 [Qwen 双模型选型](adr/0006-local-qwen.md) 并按 [ADR-0007](adr/0007-qwen-always-review.md) 默认启用 Qwen3.8 按块常开纠错。[部署手册和单块验证脚本](runbooks/qwen-local.md)已提供，私有 `qwen-v1` 完成 oMLX 0.8.5 双实例部署与合成固定稿/5 段有真值朗读/6 段自然录音对照：Qwen3-ASR prompt 默认关闭；纠错默认 `always` 批量模式（Qwen3.8 7/7 成功、真实样本每批约 1.4–3.0s、4 条有效修正无误改）；Qwen3.5-4B 因 5GB 守卫 prefill 失败不采用。纠错进程峰值 footprint 短样本约 3.0–3.3 GB、长录音压力约 4.3 GB（替代采样）；本机无 Xcode/Instruments，VM Tracker 正式 6GB 验收与 M1.5 人耳试听仍待完成。Qwen3.8 许可链证据已核查并登记（本地评估可用，分发前复核保留）。

| 维度 | 实际状态 | 证据或缺口 |
|---|---|---|
| 产品与范围 | v0.3 已形成 | [需求基线](00-requirements-baseline.md)、[PRD](01-prd.md) |
| 系统与数据契约 | v0.3 已形成，尚未由实现验证 | [架构](02-architecture.md)、[ADR](adr/README.md) |
| 开源选型 | TalkToTheHand 候选 commit 已固定并保存 MIT 全文；双端 debug APK 已本地编译、安装并完成短录音 Data Layer 冒烟；A3 配置复测已跑通 2 MB 分段、应用打开恢复与 ACK 删除，但蓝牙断连静默丢音、重启启动依赖电池白名单；2026-12-13 加固候选 `c20f7cf` 的 A3H 传输/重启失败；修复 `aa516a6` 后 A3H2 核心场景通过：7/7 文件到达手机、恢复尾段 31.96 s、重启后可见启动继续录音；纯后台自动开录受 Android 16 限制；ASR/分离/声纹候选已修订，生产验收待完成，后续选型见 ADR-0006 | [固定记录](../third_party/TalkToTheHand.md)、[调研](research/01-open-source-landscape.md)、[第三方登记](../THIRD_PARTY_NOTICES.md) |
| 开发环境 | 手表、手机、iMac 与配对事实已登记；受控根目录在本机 `.env` | [开发指南环境表](07-development-guide.md#2-当前环境与待补信息)；磁盘实测 494.4 GB，与需求基线 1 TB 不一致 |
| 测试材料 | 合成固定稿、35 分钟合成音频、故障记录表和重装/恢复清单已准备；M0-05 重装演练已通过 | [固定稿](../tests/fixtures/synthetic-script.txt)、[故障模板](benchmark/fault-record.md)、[重装清单](runbooks/reinstall-recovery.md)；音频仅在本机 `test-media/generated/` |
| 工程底座 | Git、最小 Wear/Mobile 空工程与 CI 已建立 | [忽略规则](../.gitignore)、[CI 工作流](../.github/workflows/ci.yml)、[构建说明](07-development-guide.md#android-最小空工程)；双端 debug APK 已构建并安装到目标设备启动；仍无产品功能；`cff4369` 的 android job 曾因 `setup-android@v3` 失败，v4 修复后 [CI run 47115348934](https://github.com/MaxJZhang/WatchAgent/actions/runs/47115348934) 通过 |
| 自动化质量 | 文档与工具检查已建立，双端空工程此前构建通过 | 文档检查器审阅（2026-12-02）通过；嵌套 checkout 误扫修复经[独立审阅](reviews/02-doc-checker-review.md)通过；M0-04 代码修复复审通过，真机安装/启动/首屏证据见[03](reviews/03-m0-04-shell-review.md)；CI 的 verify 与 android 在功能分支推送运行 [47114065021](https://github.com/MaxJZhang/WatchAgent/actions/runs/47114065021) 及 main 合并运行 [47115348934](https://github.com/MaxJZhang/WatchAgent/actions/runs/47115348934) 均通过；无应用自动化测试 |
| 真机能力 | 空工程与原版双端安装已验证；A3 首轮尾段已找回（2,429,255 B/594.40 s，SHA `a413f5a5…`），应用打开可恢复 `_temp`→`_recovered` 并重传、ACK 后删除；A3 配置复测收到 2 个完整 2 MB 段（568 s/510 s）；首段墙钟/解码差约 52 s，上游 VAD 丢静音且无缺口记录；未加电池白名单时手表重启不恢复/不重传，加白名单后恢复与重传生效（0 B 文件也被传输）但未自动开录；补丁版 A3P-20261205-01：3 个 511 s 段（解码差 +2.5~+6.1 s）、重启尾段 32.02 s 恢复重传；BootRecovery 自动创建会话但 PAUSED，RESUME 后继续；2026-12-13 A3H 传输 0 段、重启后 FGS 受限；修复后 A3H2 核心场景通过：7/7 文件到达（3 段 + 恢复尾段 31.96 s + 重启后 3 段），蓝牙断连/手机冷杀/手表重启无静默丢段，重启后需一次可见启动（Android 16 限制）；删除时机、手机→手表配置命令、传输故障注入（杀手机/慢传输/重试/0 B）通过；M1 门槛 A 通过 | 纯后台自动开录受 OS 限制（用户已接受）；Mac↔手表无线直连不稳定，测试用手机热点/中继 |
| ASR 与摘要 | 未验证（质量） | 2026-12-18 固定 FunASR 对照并部署 Qwen 双模型：Qwen3-ASR-1.7B-8bit 在 6 段自然录音 6/6 成功（旧版整文件 RTF 0.163）；5 段有真值朗读 Qwen 无 prompt CER 10.2–44.4%，远讲/多人中英优于 Nano/Para，Nano 背景噪声数字专名最好（12.8%），Para 摩擦最好（17.7%）；Qwen prompt 出现术语泄漏已默认关闭；无 prompt 别名纠错 6/6 正确；按块常开纠错 Qwen3.8 7/7 成功、4 条有效修正、数字格式改动被过滤；Qwen3.5-4B 因内存守卫不采用；人工试听与 Instruments 6GB 正式验收待完成 |
| 部署与发布 | 仅有空工程 debug APK；无后端、远程入口、发布版本或恢复演练 | 双端空壳 APK 已安装到目标设备；无发布产物 |

**结论：M0 工程准备已完成，M1 平台证伪已完成（2026-12-13）。M1.5 已固定 FunASR 对照与 Qwen 双模型链路（ADR-0006/0007）：6 段自然录音与 5 段有真值朗读完成对照；Qwen prompt 默认关闭、纠错默认按块常开（Qwen3.8 7/7 成功、4 条有效修正）；Qwen3.5-4B 因 5GB 守卫不采用；第一轮 6 段自然录音已完成默认 always 复测（2 条建议待人工核对）；657 s 合成长录音复测发现批输出截断，已实现截断/契约错误二分拆批重试并复测 32/32 段完成；6 段自然录音拼接 438.4 s 真实长录音复测发现 edit 键漂移触发 schema 错误，已扩展契约错误二分重试并复测 27/27 非空段完成；M1 A3H2 516 s 单段连续手表录音复测 rc=0、27/27 段完成。第二轮 5 段人工试听已完成：样本 1/4 能听清，2/5 部分听不清，3 摩擦基本听不清，反馈手表/皮肤/衣物摩擦噪声严重；降噪 A/B 无单一全面提升，M1.5 暂未通过，需先调整佩戴/采集并同条件复测；扩展 MossFormer2/FRCRN/VoiceIsolator 对照同样无单一全面提升（VoiceIsolator 样本 2/4 改善、样本 3 变差）；VAD 默认阈值调至 0.35 修复摩擦样本漏段（样本 3 VAD CER 22.8→16.5%，恢复否定句；M1 A3H2 516 s 长录音回归 rc=0、27/27 段 ok）；VoiceIsolator 回放听感最佳但 ASR 组合无整体优势，不设默认；Instruments 6GB 正式验收仍待；通过后再进入 M2a。**

## 2. 里程碑状态

状态只使用：`未开始`、`进行中`、`阻塞`、`已完成`。阶段“已完成”必须满足对应退出证据；按[开发策略](05-development-strategy.md#linus审阅)完成对应风险级别的审阅。

| 阶段 | 状态 | 已完成事实 | 下一道退出条件 |
|---|---|---|---|
| M0 基线与工程准备 | 已完成 | 需求、架构、计划和文档协作规则已写；Git、忽略规则、环境模板与 CI 工作流已建立并通过首次 CI 运行；TalkToTheHand 候选 commit 与许可已固定；目标设备与 iMac 环境事实已登记；合成固定稿/音频、故障记录与重装清单已准备；双端空工程与同签名 APK 已构建并完成真机安装/启动/首屏验收（手表经临时手机中继）；M0-05 全新克隆、clean 构建与双端卸载-重装-启动-首屏通过；M0-04 代码修复复审通过；双端依赖清单已登记；CI 的 setup-android 弃用问题已修复并通过推送与 main 合并运行 | 已满足；发布签名与离线备份按审阅结论延后至分发前 |
| M1 平台证伪 | 已完成 | 固定 commit `920b1f1` 双端已安装；短录音 Data Layer 冒烟通过；A3 首轮尾段已在手表找回（594.40 s）并经应用打开重传成功；配置 2 MB + Auto Start 后 A3-20261205-01 收到 2 个完整段（515.73 s/514.89 s），重启尾段 488.35 s 经打开应用恢复并 SHA 一致；首段墙钟/解码差约 52 s，上游 VAD 丢静音且无缺口记录；未加白名单重启无恢复，加白名单后重启恢复/重传生效（0 B 文件也被传）但 Activity 桥未自动开录；补丁 `4eeecc8` 已安装并完成 A3P-20261205-01：3 个 511 s 段，时间轴差降至 +2.5~+6.1 s，重启尾段 32.02 s 恢复重传；BootRecovery 自动创建会话但 PAUSED，RESUME 后继续；重启后首段待观察；加固候选 `c20f7cf` 的 A3H 失败；修复 `aa516a6` 后 A3H2 核心场景通过（7/7 文件、恢复尾段 31.96 s、重启后可见启动继续）；删除时机、手机→手表配置命令、传输故障注入均通过；ADR-0002 Accepted（条件：重启后一次可见交互） | 已满足；下一阶段 M1.5 |
| M1.5 第一批真实拾音 | 进行中 | 样本与快测方法已定义；2026-12-17 固定 FunASR 对照运行时/权重并完成合成冒烟；2026-12-18 完成 Qwen 双模型部署与验证：6 段自然录音 + 5 段有真值朗读（工况 1–5，用户确认）对照 Qwen/Nano/Paraformer；Qwen prompt 默认关闭，按块常开纠错默认 always（ADR-0007）；2026-12-18 第二轮人工试听反馈摩擦/皮肤噪声导致 2/5 部分听不清、3 基本听不清；降噪 A/B 无单一全面提升；VAD 阈值 0.35 修复样本 3 漏段并在 516 s 长录音回归 27/27 段 ok；已准备第三轮佩戴/袖口对照材料 `media/m1-5-round3/`；需先调整佩戴/采集并复测；Instruments 6GB 正式验收仍待 | 人耳可辨度及同样本快测确认 |
| M2a 可恢复的本地入库 | 未开始 | 清单、副本、回执与删除契约已设计 | Benchmark B、故障注入及恢复报告 |
| M2b 远程入口 | 未开始 | 云职责已限定 | 独立安全、撤销、断链和恢复补试验收 |
| M3a 单段转写 | 未开始 | 管线与失败语义已设计 | 单段证据可定位、幂等重跑、失败不阻塞后续段 |
| M3b 默认引擎与压力测试 | 未开始 | 对照方案和指标已定义 | 固定语料两臂报告，选定默认引擎与降级范围 |
| M4a 静态日报 | 未开始 | 三层日报与发布故事已定义 | 真实授权谈话的重点找回和用户反馈 |
| M4b 手机 P0 与五日试用 | 未开始 | P0 页面与追踪关系已定义 | PRD 发布故事、Benchmark D P0 项及五日观察 |
| M5a 手动人物与受控提醒 | 未开始 | 范围已定义为 P1 | 手动历史、提醒可靠性及导出验收 |
| M5b 授权声纹 | 未开始 | 开放集评价方法已定义 | 跨日、未知身份及撤回/合并/拆分实验 |
| M6 主动现场回顾 | 未开始，可选 | 显式点按边界已定义 | 身份、弱网和延迟独立验收 |

## 3. 已完成记录

| 日期 | 完成事项 | 验证边界 |
|---|---|---|
| 2026-12-02 | 明确单用户授权录音、手表唯一麦克风、三端职责、保存期与外部 LLM 边界 | 属于需求决定，未做设备验证 |
| 2026-12-02 | 完成开源项目、平台约束、ASR 与许可证调研 | 未编译上游，未固定 commit，未复测外部资料时效性 |
| 2026-12-02 | 完成 PRD、系统架构、Benchmark 和 M0–M6 执行清单 | 属于设计与计划，尚无对应实现 |
| 2026-12-02 | 完成产品与工程双视角审查并吸收到现行规范 | 评审意见不等于测试；历史稿不作为第二套规范 |
| 2026-12-02 | 记录原生客户端、轻量后端、云职责和副本模型决策 | ADR-0001/0003/0004/0005 为 Accepted；0002 待 M1 |
| 2026-12-02 | 补齐文档中心、开发指南、任务模板和本进展总账 | 仅文档交付，不代表 M0 工程任务完成 |
| 2026-12-02 | 修正历史评审的现行规范入口和 M0 依赖顺序；新增文档检查器及回归测试 | 本地文档检查与 9 项测试通过；最终版本[独立审阅通过](reviews/02-doc-checker-review.md)；CI 尚未启用 |
| 2026-12-02 | M0-02：初始化 Git、忽略规则、环境模板、受控材料/签名约定与 CI；推送远端 SHA-256 仓库 | 文档检查 23 文件、9 项测试本地通过；checkout@v4 因 SHA-256 失败后改用 v6；[CI run 46902013822](https://github.com/MaxJZhang/WatchAgent/actions/runs/46902013822) 全部步骤通过 |
| 2026-12-02 | M0-03：固定 TalkToTheHand 候选 commit，保存 MIT 许可证与无修改记录 | commit 920b1f1 与 `git ls-remote` 一致；许可证 SHA-256 校验通过；未 vendor/编译；参考项目与模型权重未固定 |
| 2026-12-02 | M0-01：登记 Watch7 44mm、One UI 8.0 Watch/Wear OS 6、HyperOS 4、配对状态、macOS 27.2.1 与 iMac 资源 | 设备信息由用户提供，未做真机服务验证；受控根目录记入本机 `.env`；磁盘实测 494.4 GB 与基线 1 TB 不一致 |
| 2026-12-02 | M0-05 材料准备：合成固定稿、35 分钟合成音频、故障记录表、重装/恢复清单 | 固定稿 SHA-256 `ef29243c…`；AAC 实际 2100.096 秒、10 次循环；10 项测试通过；私有根与 `test-media/` 隔离；设备重装未演练（待 M0-04） |
| 2026-12-02 | M0-04 构建部分：最小 Wear/Mobile 空工程、共享 applicationId 与调试签名 | 双端 debug APK 构建成功；包名均为 `com.watchagent`；签名 SHA-256 `3d54cd88…` 一致；目标设备未连接，安装/启动未验证 |
| 2026-12-03 | 修订 ASR、匿名分离与声纹候选及 M1.5/M3b 实验方案 | 主候选改为 Nano GGUF + FSMN-VAD，Paraformer 降级/对照；共用 segmentation-3.0 + ERes2NetV2；同步 README、调研、架构、Benchmark、执行清单和第三方登记。仅文档调研，未下载权重、未做 M1 实测、未锁定默认引擎；28 个 Markdown 文件链接/锚点检查与 10 项单元测试通过 |
| 2026-12-03 | 修复 `cff4369` 的 CI android job：`setup-android@v3` 在 Node 20 弃用后失败，升级到 `v4` | YAML 校验通过；推送后 [CI run 47114065021](https://github.com/MaxJZhang/WatchAgent/actions/runs/47114065021) 的 verify 与 android 均通过 |
| 2026-12-03 | M0-04 Linus审阅修复：首屏文字居中、安装/启动命令按设备拆分并写明同包覆盖与卸载数据风险、统一签名口径、删除未使用的 Wear foundation 直接依赖 | 独立复审代码修复通过；真机可见性与安装仍待验证；CI 复跑已通过；审阅记录见[03](reviews/03-m0-04-shell-review.md) |
| 2026-12-03 | M0-04 依赖清单：登记双端直接依赖、解析版本、工具链与许可来源 | 版本由 `debugRuntimeClasspath` 解析，Apache-2.0 来自缓存 POM；未引入新依赖，构建与真机状态不变 |
| 2026-12-03 | 修复文档检查器误扫嵌套 checkout（如 `.claude/worktrees`）；扫描集合与 `git ls-files '*.md'` 一致 | 28 个 Markdown、11/11 测试通过；独立[Linus审阅](reviews/02-doc-checker-review.md)通过；远程 CI 已通过，真机未验证 |
| 2026-12-03 | 合并 [PR #2](https://github.com/MaxJZhang/WatchAgent/pull/2)（本分支）与 [PR #1](https://github.com/MaxJZhang/WatchAgent/pull/1) 到 main；main 合并运行 [47115348934](https://github.com/MaxJZhang/WatchAgent/actions/runs/47115348934) 的 verify 与 android 均通过 | main 为 `b59dca1`；真机安装与首屏可见性未验证 |
| 2026-12-03 | M0-04 真机验收：双端空壳安装、启动、首屏可见性与同签名覆盖安装通过 | 手机 25128PNA1C / CP2A.260605.016，手表 SM-L310 / BP2A.250325.020.L310ZCS2BZF4；`am start -W` 均 Status ok；截图在受控 evidence 目录；Mac↔手表无线单播被隔离，手表经临时手机 TCP 中继连接；Data Layer 未验证 |
| 2026-12-03 | M1 准备：本地编译已固定的 TalkToTheHand `920b1f1`，双端 debug APK 通过包名/启动 Activity/minSdk/签名校验 | Wear 1.3.0 (v7) minSdk 30、Mobile 1.2.1 (v6) minSdk 33，包名 `com.jinn.talktothehand`，debug 证书 `3d54cd88…`；产物只在上游目录，未安装/未真机验证；报告在受控 evidence |
| 2026-12-03 | M0-05 设备重装演练：全新克隆、clean 构建、双端卸载-重装-启动-首屏通过 | clone `ee2fc3d`：29 个 Markdown、11/11 测试；clean build 72 tasks；手机 USB 全新安装需确认 MIUI“继续安装”，`am start -W` Status ok 288 ms；手表经手机中继卸载/重装，Status ok 1229 ms；截图在受控 evidence 目录；手机浅色首屏下状态栏图标对比度低，待 UI 阶段处理；Data Layer 未验证 |
| 2026-12-03 | M1 冒烟：原版双端安装、可见录音与手表→手机 Data Layer 传输 | 手机 1.2.1、手表 1.3.0；手机经 USB+MIUI 确认，手表经手机 USB 中继（61MB push install）；2 秒短录音生成 4,383 B AAC，手机 Downloads 收到并解码为 16kHz mono 1.088s/32.2kbps；完整故障注入/删除/熄屏未验证 |
| 2026-12-03 | M1 A3 首轮故障注入：屏幕熄灭、蓝牙断 60 秒、手机冷杀；手表重启尾段丢失 | 手机收到首段 21.5 分钟音频（5.25MB AAC 16kHz mono 32.5kbps）；原版约 22 分钟切段，23:10 自动开新段，第二段 9:50/2.43MB 暂停后随手表重启丢失；30–45 分钟/≥2 段未达；当前音频 2240.48s 与 M0-05 记录的 2100.096s 不一致；原始日志/音频在私有 evidence；上游已内置 `max_chunk_mb`/`auto_start_enabled`，待配置 2MB+Auto Start 复测 |
| 2026-12-05 | A3 首轮尾段找回：手表 `filesDir` 中的 `20261203_231018_recovered.aac` 为 2,429,255 B/594.40 s，SHA-256 `a413f5a5…` | 首轮“第二段丢失”修正为文件留在手表：Auto Start 关闭且应用未运行故未重传；应用进程重启后重传成功，手机/手表 SHA 一致，ACK 后手表删除；期间 WorkManager 曾残留 RUNNING 状态，force-stop 后恢复 |
| 2026-12-05 | A3 配置复测 A3-20261205-01：手机 Settings 写入并核实 `max_chunk_mb=2`、`auto_start_enabled=true`；37 分钟合成音频，覆盖熄屏、蓝牙断 61 s、手机应用冷杀、t+25 min 手表重启 | 手机收到 2 个完整段：`20261205_111245_568s.aac` 2,101,544 B/515.73 s（SHA `d8ac6f1e…`）、`20261205_112214_510s.aac` 2,103,113 B/514.89 s（SHA `4e220e89…`）；首段文件名 568 s 与解码差约 52 s，上游 VAD 长静音停止写入且不记录缺口，差值落在蓝牙断连窗口但无法判断该区间是静音还是丢音；重启尾段 2,004,009 B/488.35 s 未自动恢复，打开应用后 `_temp`→`_recovered` 重传（SHA `9362919e…` 一致）并 ACK 删除；首次尝试因残留 HFP 通话占用音频焦点中止 |
| 2026-12-05 | 电池白名单重启复测：加入 `deviceidle` 白名单后手动开录 9 s（`_temp` 0 B）并重启手表 | 重启后手机收到 `20261205_123242_recovered.aac`（0 B，界面 Saved），BootReceiver 恢复/重传路径执行；未加白名单的同条件重启无进程、无恢复、无重传；用户确认重启后未自动开录（Activity 桥后台启动被拦截）；0 B 文件不应传输，已入补丁 |
| 2026-12-05 | M1 采集补丁：标准模式写入全部 PCM、BootReceiver goAsync + 直接前台服务、首次请求电池白名单、0 B 丢弃、传输超时、锁时间格式 | 上游本地分支 `watchagent-m1-patches` commit `4eeecc8`（基线 `920b1f1`）；补丁文件 `third_party/patches/m1-capture-reliability.patch` SHA-256 `1566876a…`；双端构建通过，patched Wear APK 61,389,799 B SHA-256 `a1b3b0c5…`；已安装并按 A3P-20261205-01 复测 |
| 2026-12-05 | A3 补丁复测 A3P-20261205-01：手机热点 + USB 隧道连接，补丁版 Wear APK 覆盖安装；2 MB + Auto Start，白名单预先授予；37 分钟音频与相同故障序列 | 3 个完整段均以 511 s 命名，解码 515.22/517.11/513.54 s（差 +2.5~+6.1 s；未补丁首段为 −52 s）；蓝牙断连与手机冷杀期间继续录音；重启前第四段 32.02 s 截断，重启后作为 `20261205_132159_recovered.aac` 130,384 B 重传（SHA `97d9a06d…`）；BootRecovery 自动创建新会话但显示 PAUSED，用户 RESUME 后 RECORDING；重启后首段待观察；0 B 未触发 |
| 2026-12-05 | 开发指南补充手表 ADB 连接：手机 nc 中继与 `adb forward` USB 隧道 | 复测中 Mac 与手机不在同一网段，USB 隧道可用；文档检查与单元测试在本次分支提交中运行 |
| 2026-12-13 | 调整本地开发、风险分级、GitHub 同步与 CI 范围，安装本仓库推送钩子 | 本地 14 项测试、29 份 Markdown 链接检查通过。临时 SHA-256 仓库验证推送拦截与放行、多提交与跨端改名的构建选择、敏感文件名拦截。未推送，远端 CI 待验。无新真机结论，回滚见[开发指南](07-development-guide.md#4-分支提交与-pr) |
| 2026-12-13 | M1 加固候选补丁 `c20f7cf`（`9cb6892`…`c20f7cf` 六个本地提交）：手机端应用私有存储、`fsync` 文件与目录、长度校验后才 ACK；手表端期望长度校验、复制看门狗、0 B 保留、焦点自愈；活跃会话心跳/进程保护、异常引擎收尾重启 | 独立审查五轮，最终无阻断/重要项；双端 BUILD SUCCESSFUL；Wear APK 61,399,951 B SHA-256 `32a30852…`、Mobile 14,528,430 B `648d1570…`；仅静态审查与构建，未装机，未注入关闭失败/短读/卡死/冻结故障 |
| 2026-12-13 | A3H-20261213-01 真机复测：`c20f7cf` 双端安装；手表家庭 Wi-Fi；相同 A3 故障序列 | 录音 3 段 + 恢复尾段，解码 517.44/512.93/515.62/31.96 s，差 +1.9~+5.4 s；手机 `files/recordings` 从未创建、监听服务未绑定，WorkManager 任务因 `NetworkType.CONNECTED` 约束/指数退避延迟数小时；17:43 重启后 microphone FGS `SecurityException` 未开录，19:29 用户交互后重启可自动开录；判定不通过，见私有报告 `m1-fault-report-A3H-20261213-01.md`；修复 `1a86380`/`aa516a6` 已构建，待重测 |
| 2026-12-13 | A3H2-20261213-02 修复版真机复测：`aa516a6`；家庭 Wi-Fi；相同 A3 故障序列；重启后用户从应用列表打开应用 | 手机收到 7/7 文件：3 段 517.35/515.02/516.20 s、恢复尾段 31.96 s、重启后 516.12/516.37/442.36 s（最后 439 s 段在用户停止后传输）；蓝牙断连/手机冷杀/重启无静默丢段，重启缺口约 48 s 可见；传输修复与 BootRecovery 通过；纯后台自动开录受 Android 16 限制；私有报告 `m1-fault-report-A3H2-20261213-02.md` |
| 2026-12-13 | M1 收尾：删除时机、手机→手表配置命令、传输故障注入（杀手机/慢传输/重试/0 B） | ACK 日志确认 7 个源文件在手机持久化后删除；配置 2→3→2 MB 到达手表；杀手机时手机无目标、手表源文件保留（channel 提前关闭）；10.5 MB 触发 120 s 看门狗保留源文件；2 MB 重试成功并 ACK 删除；私有报告 `m1-fault-report-injection-20261213.md`；ADR-0002 Accepted |
| 2026-12-17 | M1.5 准备：固定 FunASR llama.cpp 运行时 v1.4.29 与三组 GGUF 权重的 revision、SHA-256 与 MIT/Apache-2.0 许可；新增同样本双引擎运行器 `scripts/m1_5_asr_run.py` 与 6 项测试；合成音频工具冒烟；独立 Linus审阅复审通过 | 运行时归档与发布 `SHA256SUMS` 一致；四个权重逐文件 SHA-256 与 HuggingFace API LFS `oid` 一致；20 项本地测试与 31 个 Markdown 检查通过；私有 evidence `m1-5-smoke-20261217-01` 对合成 219.07 s AAC 两引擎均退出 0：Nano 33.407 s/峰值 RSS 2,115.6 MiB/0 swaps，Paraformer 17.052 s/383.6 MiB/0 swaps；仅工具冒烟，无真实样本或质量结论；审阅基线 `4a43520`→`1b2ef04`，初审 3 项阻断（仓库路径大小写/符号链接保护、验证状态超前、解码与同样本 WAV 契约测试）修复关闭后通过 |
| 2026-12-18 | M1.5 真实样本运行：经手机中继从手表导出 6 段授权真实录音到受控 `media/m1-5/`，运行器新增 `--vad-maxseg-ms` 并对双引擎执行 30 s 与 15 s VAD 上限对照 | 6 个 AAC 本地与手表 SHA-256 一致、均可解码；私有 evidence `m1-5-20261218-01`（30 s，旧版运行器未记录 `vad_maxseg_ms`，未传参数使用运行时默认 30 s）与 `-02`（15 s，`vad_maxseg_ms=15000`）：各 12 次引擎运行退出 0、无空转写、0 swaps；15 s 下 Nano 合计 50.600 s/RTF 0.115/峰值 RSS 约 2.0 GiB，Paraformer 27.671 s/RTF 0.063/约 0.26–0.30 GiB；首段 Nano 22→148 字；对照报告 `comparison.md`、`comparison-15s.md`；无人工试听基准，质量结论待定 |
| 2026-12-18 | 评估“全 oMLX”方案：核查本机 oMLX 0.4.0/brew 0.3.8、上游 prompt 支持、模型许可与内存守卫；下载固定 Qwen3-ASR-1.7B-8bit（2.3G）与 DeepFilterNet-mlx（24M，补根 config 才被 0.4.0 识别）；对 6 段真实样本试跑 Qwen3-ASR、DeepFilterNet 与 Qwen3.5-9B 纠错 | 私有 evidence `omlx-eval-20261218-01/report.md`；Qwen3-ASR 6/6 成功、RTF 0.163、每文件仅 1 个整段无 VAD 时间戳、带 prompt 输出与不带完全相同；DeepFilterNet 需 16k→48k 升采样（直接 16k 返回 500），A/B 中 4/6 样本至少一个现有引擎明显退化并出现重复/外语插入；Qwen3.5-9B 在 balanced 守卫被 507 拒绝，aggressive 下两样本纠错各约 27 s、收益有限；Whisper Large-v3 未下载未测；结论：不整体采用，待用户决定是否将 Qwen3-ASR 列为第三候选，未改默认链路 |
| 2026-12-18 | Qwen 双模型链路部署验证：私有 `qwen-v1` 安装 oMLX 0.8.5 双实例（ASR 18421 / LLM 18422，API Key 鉴权），固定 Silero VAD、Qwen3-ASR 与 Qwen3.8 权重并核验摘要；修复 SYSTEM 提示下纠错 JSON 被 Markdown 代码块包裹的问题；合成 smoke 与 6 段真实样本 A/B/C 矩阵 | 私有报告 `qwen-v1/validation-report.md`；合成 smoke 全链路与 review 替换通过；真实 18 次运行全部 exit 0、每次 3 条 decode_warnings、无 ASR/review 失败；平均端到端 RTF A/B/C 0.211/0.213/0.208；LLM footprint 2993–3124MB、ASR 2707MB、无 507/eviction、swap 未增长；提示词改变全部 6 段输出但效果有正有负；真实样本 review 仅单别名实验触发 1 次成功；未运行 Instruments，6GB 正式验收与门槛 C 质量结论仍待 |
| 2026-12-18 | 第二轮人工朗读对照：导出 5 段手表 AAC 并按录制顺序映射工况 1–5（用户确认），完成 Qwen A/B/C 与 Nano/Paraformer 30/15 s 带真值 CER 比对 | 私有报告 `media/m1-5-round2/comparison.md`；Qwen 无 prompt CER 10.2%–44.4%，远讲/多人中英优于 Nano/Para；Nano 在背景噪声数字专名最好（12.8%），Para 在摩擦最好（17.7%）；Qwen 开启 prompt 出现术语泄漏（噪声样本 CER 1.05）与诱导替换（worker→blocker），当前不应开启；无 prompt 纠错 6 次建议全部正确并使 CER 下降；Nano 摩擦样本出现无关粗俗词插入；平均 RTF Qwen A/B/C 0.172/0.179/0.228、Nano 约 0.10、Para 约 0.05 |
| 2026-12-18 | 常开纠错模式与 Qwen3.5-4B 对照：实现 `review_mode=always` 结构化 edits 与安全过滤，下载核验 Qwen3.5-4B-OptiQ-4bit，在合成固定稿+5 段朗读+中性句上对照 Qwen3.8 | 私有报告 `qwen-v1/always-comparison.md`；两模型均频繁提出数字/日期/缩写格式修改被守卫拒绝；Qwen3.8 采纳 4 条 edits、1/7 次 rc=2（JSONDecodeError），footprint 3.0–3.3GB；Qwen3.5 采纳 2 条、2/7 次 rc=2（超限/非法响应），footprint 4523MB 且更慢（review 最大 14.7s）；中性句无编辑；默认保持 `review_mode=aliases`，常开仅作受控试验；42 项测试通过 |
| 2026-12-18 | 常开模式批量改进：每批最多 6 段/800 字符、max_tokens=512、few-shot 提示、无效/数字编辑丢弃并拒绝 glossary 错误键；重新对照 Qwen3.8 与 Qwen3.5-4B；默认切换为 `review_mode=always`（仅配 Qwen3.8） | Qwen3.8 7/7 rc=0，真实样本每批 review 1.35–3.01s，采纳 5 条 edits（4 条有效修正、1 条无收益大小写），拒绝 17 条（15 条数字格式、1 条 ambiguous、1 条 glossary 错误键）；合成首批冷加载批耗时 26.0s；CER 样本1 37.11→36.08%、样本3 22.78→21.52%、样本4 10.20→9.52%、样本5 44.44→42.74%，中性句无编辑；Qwen3.5-4B 5/7 因 5GB 守卫 prefill 限额失败、footprint 4523MB；47 项测试通过；`config/qwen-pilot.json` 与私有 `qwen-v1/pilot.json` 默认 `prompt=false`、`review_mode=always` |
| 2026-12-18 | Qwen 链路独立 Linus审阅：基线 `96fd24c`→`ab13889`，修复提交 `bd3468e` 及非阻断文档/测试修订 | 独立 subagent 审阅：两项阻断（大小写不敏感仓库路径绕过、关键事实过滤边界文档不符）关闭后结论“通过”；47 项测试与 34 个 Markdown 检查通过；非阻断项（失败状态语义、批处理边界、废弃代码、权限/哈希、文档/登记）已处理；第一轮 6 段批量常开复测已完成；剩余 Instruments 6GB 正式验收与 M1.5 人工试听 |
| 2026-12-18 | 默认 always 配置第一轮 6 段自然录音复测与音频电平检查 | 6/6 rc=0，review_batches 全部 ok、无 review_failed；采纳 2 条 edits（其中 1 条可疑，无真值待人工核对），拒绝 old==new 2 条、numeric 2 条；RTF 0.181–0.306（首批冷加载约 7.3s）；1 个空段；两轮近削波样本占比 0.0000–0.0189%，未见大面积削波；人工试听与真值核对仍待 |
| 2026-12-18 | 修复 always 模式精确 glossary 映射被数字守卫拒绝（如 `千问三ASR→Qwen3-ASR`）：精确错误→正确映射对放行，非映射数字/否定/时段编辑仍拒绝 | 47 项测试与 34 个 Markdown 检查通过；文档同步并清理真实转写片段；独立 Linus 审阅受影响范围复核通过（阻断项关闭，无新增阻断）；剩余 Instruments 6GB 正式验收与 M1.5 人工试听 |
| 2026-12-18 | 657 s 合成长录音默认 always 复测：首次第 4 批输出截断（finish_reason=length，512 tokens），后续 8 段 review_unavailable；实现截断二分拆批重试并补测试 | 修复前私有证据 `qwen-d72669b03364a231.json`：rc=2、32 段、4 批中 1 批 failed、8 段 skipped、RTF 0.287、ASR footprint 峰值 4.06 GB、LLM 4.43 GB；修复后 `qwen-4834e5a1da369ee3.json`：rc=0、32/32 段完成纠错、8 条 batch 记录（1 条 truncated 后拆为 3+3 成功）、1 条建议未匹配合成固定稿期望待人工核对、RTF 0.311、ASR 峰值 4.05 GB、LLM 4.08 GB、swap 未增长；47 项测试与文档检查通过；私有报告 `qwen-v1/long-run-report.md`；独立 Linus 审阅受影响范围复核通过（非阻断文档建议已处理）；Instruments 正式验收仍待 |
| 2026-12-18 | 6 段自然录音顺序拼接 438.4 s 真实长录音压力复测：第 3 批模型输出部分 edit 用 `previous` 键代替 `old` 触发 schema 错误，后续 12 段 review_unavailable；扩展契约错误二分重试并补测试 | 修复前私有证据 `qwen-7c82618c6cf5324b.json`：rc=2、28 段（27 ok + 1 empty_review）、3 批中 1 批 failed ValueError、12 段 review_unavailable、RTF 0.221、ASR footprint 峰值 4.04 GB、LLM 4.06 GB；修复后 `qwen-3a65cf5e0057b001.json`：rc=0、27/27 非空段完成纠错、7 条 batch 记录（1 条 invalid 拆为 3+3 成功）、2 条建议、5 条拒绝、无 review_failed、RTF 0.252、ASR 峰值 4.09 GB、LLM 4.33 GB、swap 未增长；47 项测试与文档检查通过；私有报告 `qwen-v1/real-long-run-report.md`；独立 Linus 审阅受影响范围复核通过（非阻断文档/格式建议已处理）；人工试听与 Instruments 正式验收仍待 |
| 2026-12-18 | 单段连续真实手表长录音默认 always 复测：M1 A3H2 516 s 连续录音（合成固定稿，非私人谈话） | 私有证据 `qwen-fc0661e1d91206a0.json`：rc=0、27/27 段完成纠错、7 条 batch 记录（1 条 truncated 拆为 3+3 成功）、5 条建议、24 条拒绝、3 条 decode_warnings、RTF 0.353、ASR footprint 峰值 4.05 GB、LLM 4.35 GB、swap 未增长；47 项测试与文档检查通过；私有报告 `qwen-v1/continuous-long-run-report.md`；人工试听与 Instruments 正式验收仍待 |
| 2026-12-18 | 第二轮 5 段人工试听完成并做降噪 A/B：用户反馈 1/4 能听清、2/5 部分听不清、3 摩擦基本听不清，实际工况与假定有偏差（手表/皮肤/衣物摩擦噪声严重）；对 5 段评估 hp120/hp200/afftdn/DeepFilterNet3 + Qwen3-ASR 无 prompt | 人工记录 `media/m1-5-round2/notes.txt`；私有报告 `evidence/denoise-eval-20261218-01/report.md`：原音 CER 36.1/35.8/10.1/12.6/44.4%，hp120 36.1/35.8/8.9/10.6/44.4%，afftdn 39.2/39.5/7.6/14.6/41.9%，DeepFilterNet3 35.1/45.9/24.1/16.6/31.6%；无单一降噪全面提升，样本 2/4 多方案退化；M1.5 暂未通过（需先处理噪声/摩擦并同条件复测）；第一轮自然录音 notes 未填；47 项测试与文档检查通过 |
| 2026-12-18 | 扩展强降噪模型 A/B：MossFormer2 SE 48K fp16 MLX、FRCRN SE 16K fp32 MLX、Inworld Voice Isolator v1，与 hp120/afftdn/DFN3 在 5 段朗读上对比 Qwen3-ASR CER | 私有报告 `evidence/denoise-eval-20261218-01/report.md`：微平均 orig 27.67%、hp120 26.94%、afftdn 28.57%、DFN3 29.84%、MossFormer2 30.38%、FRCRN 34.54%、VoiceIsolator 27.12%；VoiceIsolator 样本 2/4 改善但样本 3 变差且 MPS 约 37–47 s/30 s；MossFormer2/FRCRN 多数退化（FRCRN 样本 3 64.56%）；无单一模型全面提升；47 项测试与文档检查通过；模型仅私有评估未进入默认链路 |
| 2026-12-18 | VAD 漏段修复与 VoiceIsolator 组合复测：默认 `threshold` 0.50→0.35（停顿 480 ms/保护 240 ms 不变），对 5 段朗读默认 always 全链路复测 | 私有报告 `evidence/vad-fix-20261218-01/report.md`；第二轮 VAD CER：样本1 37.1%（不变）、2 27.5→24.8%、3 22.8→16.5%（恢复“不要放香菜”否定句）、4 12.6→8.6%、5 44.4%（不变），微平均约 27.5→25.5%；5/5 rc=0、review 批全 ok；raw CER 36.1/24.8/16.5/8.6/44.4%，建议 CER 36.1/24.8/17.7/8.6/63.3%（样本5 4 条建议变差，raw 未覆盖）；合成/中性音频分段不变；VoiceIsolator+原音 VAD 微平均 27.3%、VoiceIsolator+自身 VAD 27.7%，均不及原音+VAD 0.35，且 MPS 约 37–47s/30s；默认保留原音+新 VAD，VoiceIsolator 仅作回放增强候选；47 项测试与文档检查通过 |
| 2026-12-18 | VAD 0.35 真实长录音回归与采集端复测准备 | 私有证据 `qwen-0ab644ec0cf02e56.json`（M1 A3H2 516 s，threshold 0.35）：rc=0、27/27 段 ok、覆盖 511.36 s、1 条 truncated 拆批成功、edits 2、RTF 0.403、ASR/LLM footprint 峰值 4.08/4.37 GB、swap 未增长；对比 0.50 基线 `qwen-fc0661e1d91206a0.json`：19/27 段边界变化、总字符数均 2048、无漏段/失败回归（无逐字真值，不能判更准）；新建私有第三轮佩戴/袖口对照材料 `media/m1-5-round3/`；47 项测试与文档检查通过 |
| 2026-12-18 | VAD 0.35 自然录音回归（6 段自然录音拼接 438.4 s，无需新录音） | 新报告 `qwen-477082606db64217.json`：27 段全部 ok、覆盖 389.9 s（0.50 基线 28 段含 1 空段、覆盖 375.9 s）、raw 1734 vs 1698 字、raw 相似度 0.938、review 5 批全 ok（基线含 1 invalid 重试）、edits 2、RTF 0.234；第三轮佩戴对照改为可选，不强制用户录制 |
| 2026-12-18 | Qwen3.8 许可链证据核查（公开 Hugging Face API、模型卡与许可证文本） | 教师 `Qwen/Qwen3.8-2.4T-A95B` rev `4f885e51…` 为 Qwen3.8-Max License（允许使用/修改/分发/蒸馏衍生，须保留版权与许可声明；>1 亿 MAU 或 >2000 万美元月收入需显著展示模型名；连续 12 个月收入 >5000 万美元的 MaaS/AI 办公助手业务需另行授权）；基础 `Qwen/Qwen3.5-4B` rev `851bf6e8…` 为 Apache-2.0 并附 LICENSE；蒸馏仓 `empero-ai/Qwen3.8-4B-Distill` rev `c83cb7aa…` 模型卡声明 Apache-2.0，量化仓 `RolanDorisTech/Qwen3.8-4B-Distill-MLX-4bit` rev `cf55f7bb…` README 声明 Apache-2.0，两仓均无独立 LICENSE；全文/模型卡哈希存私有 `qwen-v1/licenses/`，教师许可全文登记 `third_party/licenses/Qwen3.8-Max.txt`；结论：本地单用户评估可用，分发前保留声明并向发布方复核许可链（非法律意见） |

## 4. 当前待办：M1.5

M1 已于 2026-12-13 完成（门槛 A 通过；ADR-0002 Accepted；条件：Android 16 重启后一次可见交互，用户已接受；历史证据见第 3 节）。

2026-12-18 当前证据：
- 6 段自然手表录音（`~/WatchAgent-private/media/m1-5/`）完成 Nano/Paraformer 30 s/15 s 与 Qwen 链路对照；私有报告 `m1-5-20261218-01/comparison.md`、`-02/comparison-15s.md`、`omlx-eval-20261218-01/report.md`。
- 5 段有真值朗读稿（`media/m1-5-round2/`，工况 1–5 经用户确认）完成 Qwen A/B/C 与 Nano/Paraformer 30/15 s 的 CER、关键词与 RTF 对照；私有报告 `media/m1-5-round2/comparison.md`。
- Qwen 双模型链路在私有 `qwen-v1` 部署验证；默认 `config/qwen-pilot.json`：`prompt=false`、`review=true`、`review_mode=always`（仅配 Qwen3.8，ADR-0007）；Qwen3.5-4B 批量常开在 5GB 守卫下失败，不采用；报告 `qwen-v1/validation-report.md`、`qwen-v1/always-comparison.md`。
- 剩余：第二轮人工试听已完成（1/4 能听清，2/5 部分听不清，3 摩擦基本听不清），第一轮自然录音 notes 未填；降噪 A/B 无单一全面提升（hp120/afftdn/DeepFilterNet3/MossFormer2/FRCRN/VoiceIsolator；VoiceIsolator 样本 2/4 改善、样本 3 变差，回放听感最好但不设默认）；VAD 阈值 0.35 修复样本 3 漏段（恢复否定句，微平均 27.5→25.5%），并在 M1 A3H2 516 s 与 6 段自然录音拼接 438.4 s 上回归通过（27/27 段 ok、覆盖 389.9 s、无新录音）；第三轮佩戴/袖口对照改为可选；需先调整佩戴/采集或接受物理佩戴未验证的限制；Instruments VM Tracker 6GB 正式验收（本机仅有 Command Line Tools）；默认 always 已在第一轮 6 段自然录音复测（6/6 成功，2 条建议待人工核对）；657 s 合成长录音、6 段自然录音拼接 438.4 s 与 M1 A3H2 516 s 单段连续手表录音在截断/契约错误二分重试后均完成非空段纠错；Qwen3.8 许可链证据已核查（本地评估可用，分发前保留声明并复核）。

下次继续：

1. 噪声处理：已用现有 5 段朗读 + 6 段自然录音 + M1 A3H2 长录音完成 VAD/降噪自动回归，不需要你再录；第三轮佩戴/袖口对照改为可选（若不做，物理佩戴改善标记未验证）。据此判定 M1.5 出口（目标场景有可用证据 → M2a；可调整 → 同条件复测；不可用 → 暂停正式入库开发）。私有清单 `~/WatchAgent-private/media/listening-checklist.md`，第二轮记录 `media/m1-5-round2/notes.txt`，降噪 A/B 报告 `evidence/denoise-eval-20261218-01/report.md`，VAD 修复报告 `evidence/vad-fix-20261218-01/report.md`。
2. 补 Instruments 6GB 正式验收（合成 657 s、6 段自然录音拼接 438.4 s、M1 A3H2 516 s 单段连续手表录音与第一轮 6 段自然录音复测已完成）；服务启动与停止见[部署手册](runbooks/qwen-local.md)，当前服务已停止。
3. 通过后进入 M2a 本地入库（[ADR-0005](adr/0005-chunk-replica-model.md) 持久化回执）；M1 传输/删除/配置/故障注入证据已闭环。私有证据还包括 `m1-fault-report-*.md`、`m1-A3H2-*.aac`、`m1-5-smoke-20261217-01/`、`qwen-*/`。

## 5. 当前阻塞与待用户补充

这些信息不妨碍继续评审，但会阻塞对应工程或实验。用户只需提供事实，不应把密码、token 或私人样本贴入文档。

M0-01 已登记手表、手机、iMac 与配对事实；下表只留后续阶段仍需的信息。

| 信息 | 影响 | 需要时点 |
|---|---|---|
| iMac 原音 WPS 本地路径 | 私有存储与 M2a 入库设计 | M1 前 |
| iMac 磁盘实测 494.4 GB 与需求基线 1 TB 不一致 | 存储容量与备份评估 | M1 前确认 |
| Mac 与手表的无线调试单播被隔离 | M1 安装/调试需要稳定的手表 ADB 路径；当前临时手机中继仅用于验收 | M1 前修复或保留中继方案 |
| 发布签名密钥与离线备份 | 真机分发与升级安装 | M1 前 |
| LLM API 协议、模型、价格、数据保留配置 | 外部摘要披露、费用和停用路径 | 首次外发前 |
| 家庭网络公网条件、腾讯云实际配置 | 远程入口部署与安全测试 | M2b 前 |
| 授权谈话机会及参与者许可 | 真实拾音、ASR、日报与五日试用 | 每个相应实验前 |

M0-04 与 M0-05 已完成：双端安装/启动/首屏与重装演练通过，上游原版 APK 已本地构建。当前未关闭的是 Mac↔手表无线直连隔离（2026-12-05 用手机 nc 中继 + USB `adb forward` 隧道绕开，见开发指南）、发布签名与离线备份（分发前）、WPS 路径（M1 前）。上表其余为环境信息缺口，不应被写成已修复问题。

## 6. 下次更新入口

**下一任务见[当前待办](#4-当前待办m15)：M1.5 真实音频 ASR 快测。**M1 已完成（门槛 A 通过；ADR-0002 Accepted；条件：Android 16 重启后一次可见交互，用户已接受）。M1.5 已完成 6 段自然录音与 5 段有真值朗读对照，Qwen 双模型链路已部署（prompt 关闭、默认按块常开纠错，ADR-0007），Qwen3.5-4B 不采用；等待用户试听确认与 Instruments 6GB 正式验收；通过后再进入 M2a。M0-01 至 M0-05 已完成。

功能交付、暂停交接或阶段结论变化时集中更新本页：

1. 改“当前快照”和相关里程碑状态，写明证据编号或链接。
2. 在“已完成记录”追加一行：日期、任务 ID、可观察结果、验证范围；失败或跳过必须写明。
3. 从当前待办移除已闭环项，保留下一可执行任务和真实阻塞。
4. 若任务失败，不标完成；记录触发条件、影响、回退状态和复测要求。
5. 每周至少核对一次当前 commit、阶段出口和下一步；本页不替代任务中的详细测试报告。
