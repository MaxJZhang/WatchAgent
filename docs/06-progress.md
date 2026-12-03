# Watch Agent 开发进展

更新日期：2026-12-03 · 当前阶段：**M0 工程准备，进行中** · 规范基线：v0.3

> 本页是项目状态的唯一日常总账。[执行清单](04-execution-plan.md)定义完整阶段计划，本页只记录实际完成、当前可执行任务、阻塞和下一步。没有证据的项目不标完成，不填写没有依据的百分比。

## 1. 当前快照

| 维度 | 实际状态 | 证据或缺口 |
|---|---|---|
| 产品与范围 | v0.3 已形成 | [需求基线](00-requirements-baseline.md)、[PRD](01-prd.md) |
| 系统与数据契约 | v0.3 已形成，尚未由实现验证 | [架构](02-architecture.md)、[ADR](adr/README.md) |
| 开源选型 | TalkToTheHand 候选 commit 已固定并保存 MIT 全文；双端 debug APK 已本地编译、安装并完成短录音 Data Layer 冒烟；完整 M1 故障注入未做；ASR/分离/声纹候选已修订，未引入模型权重或锁定默认引擎 | [固定记录](../third_party/TalkToTheHand.md)、[调研](research/01-open-source-landscape.md)、[第三方登记](../THIRD_PARTY_NOTICES.md) |
| 开发环境 | 手表、手机、iMac 与配对事实已登记；受控根目录在本机 `.env` | [开发指南环境表](07-development-guide.md#2-当前环境与待补信息)；磁盘实测 494.4 GB，与需求基线 1 TB 不一致 |
| 测试材料 | 合成固定稿、35 分钟合成音频、故障记录表和重装/恢复清单已准备；M0-05 重装演练已通过 | [固定稿](../tests/fixtures/synthetic-script.txt)、[故障模板](benchmark/fault-record.md)、[重装清单](runbooks/reinstall-recovery.md)；音频仅在本机 `test-media/generated/` |
| 工程底座 | Git、最小 Wear/Mobile 空工程与 CI 已建立 | [忽略规则](../.gitignore)、[CI 工作流](../.github/workflows/ci.yml)、[构建说明](07-development-guide.md#android-最小空工程)；双端 debug APK 已构建并安装到目标设备启动；仍无产品功能；`cff4369` 的 android job 曾因 `setup-android@v3` 失败，v4 修复后 [CI run 47115348934](https://github.com/MaxJZhang/WatchAgent/actions/runs/47115348934) 通过 |
| 自动化质量 | 文档检查（29 个 Markdown）、11 项单元测试与双端 debug 构建本地通过 | 文档检查器审阅（2026-12-02）通过；嵌套 checkout 误扫修复经[独立审阅](reviews/02-doc-checker-review.md)通过；M0-04 代码修复复审通过，真机安装/启动/首屏证据见[03](reviews/03-m0-04-shell-review.md)；CI 的 verify 与 android 在功能分支推送运行 [47114065021](https://github.com/MaxJZhang/WatchAgent/actions/runs/47114065021) 及 main 合并运行 [47115348934](https://github.com/MaxJZhang/WatchAgent/actions/runs/47115348934) 均通过；无应用自动化测试 |
| 真机能力 | 空工程安装/重装已验证；原版双端安装、短录音 Data Layer 冒烟通过；A3 首轮首段 21.5 分钟在熄屏/蓝牙/手机冷杀后到达，但分段长度与重启尾段不达标 | 补丁分段/重启恢复并复测；删除、长录、手机→手表命令待 M1；Mac↔手表无线直连仍被隔离 |
| ASR 与摘要 | 未验证 | 无授权真实样本、模型对照、日报样例或质量结果 |
| 部署与发布 | 仅有空工程 debug APK；无后端、远程入口、发布版本或恢复演练 | 双端空壳 APK 已安装到目标设备；无发布产物 |

**结论：M0 工程准备已完成，但尚无可运行产品。下一阶段 M1 平台证伪：用已构建的原版 TalkToTheHand 在 Watch7 与小米 17 Ultra 上验证节点发现、Data Layer、可见启动与录音分段；不要提前建设声纹、现场回顾或复杂长期记忆。**

## 2. 里程碑状态

状态只使用：`未开始`、`进行中`、`阻塞`、`已完成`。阶段“已完成”必须满足对应退出证据；代码模块另需最终版本的独立 Linus 审阅通过。

| 阶段 | 状态 | 已完成事实 | 下一道退出条件 |
|---|---|---|---|
| M0 基线与工程准备 | 已完成 | 需求、架构、计划和文档协作规则已写；Git、忽略规则、环境模板与 CI 工作流已建立并通过首次 CI 运行；TalkToTheHand 候选 commit 与许可已固定；目标设备与 iMac 环境事实已登记；合成固定稿/音频、故障记录与重装清单已准备；双端空工程与同签名 APK 已构建并完成真机安装/启动/首屏验收（手表经临时手机中继）；M0-05 全新克隆、clean 构建与双端卸载-重装-启动-首屏通过；M0-04 代码修复复审通过；双端依赖清单已登记；CI 的 setup-android 弃用问题已修复并通过推送与 main 合并运行 | 已满足；发布签名与离线备份按审阅结论延后至分发前 |
| M1 平台证伪 | 进行中 | 候选底座已调研；固定 commit `920b1f1` 双端 debug APK 已编译并安装；短录音 Data Layer 冒烟通过；A3 首轮故障注入中，熄屏/蓝牙断 60 秒/手机冷杀后首段 21.5 分钟到达手机，但原版约 22 分钟才切段，第二段 9:50/2.43MB 在手表重启后丢失；上游已内置 `max_chunk_mb`（默认 5MB）与 `auto_start_enabled`（默认关）；30–45 分钟/≥2 段未达；ADR-0002 仍为 Proposed | 配置约 2MB 分段 + Auto Start 并复测 A1–A3；确定采集底座是否可用 |
| M1.5 第一批真实拾音 | 未开始 | 样本与 Nano/Paraformer 快测方法已定义 | 人耳可辨度及两种 ASR 同样本快测 |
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

## 4. 当前待办：M1

M0 已完成。M1 的目标是用已固定的原版 TalkToTheHand 在目标设备上验证平台风险：

1. 安装原版双端 APK，记录节点发现、蓝牙双向传输、可见启动、熄屏、真实分段条件和上游删除时机。
2. 用合成固定稿做 30–45 分钟故障注入，覆盖蓝牙断连、手机冷杀、手表重启和未封装尾段；原版与配置复测的结果分开记录。
3. 通过依据见 [Benchmark A](03-benchmark.md)；Data Layer 不可用时暂停后续链路并另立传输 ADR，ADR-0002 据实完成取舍。

当前进展（2026-12-03）：原版双端已安装；短录音 Data Layer 冒烟通过；A3 首轮（A3-20261203-01）中熄屏、蓝牙断 60 秒、手机冷杀后首段 21.5 分钟到达手机，但原版约 22 分钟切段，第二段 9:50/2.43MB 在手表重启后丢失，30–45 分钟/≥2 段未达。上游代码已内置 `max_chunk_mb`（默认 5MB，约 22 分钟）与 `auto_start_enabled`（默认关）+ `BootReceiver`/`FileTransferManager`；下一轮无需改代码，改为配置约 2MB 分段、开启 Auto Start 后按相同条件复测；删除时机、手机→手表命令和长录待补。

下次继续（2026-12-03 收尾）：

1. 手表充电/亮屏，开发者选项 → 无线调试打开；用手机 USB 中继启动手表端应用。
2. 手机端 Settings 拉取配置，chunk 设 2MB、Auto Start 开启并保存；用 `run-as com.jinn.talktothehand cat /data/user_de/0/com.jinn.talktothehand/shared_prefs/recorder_config.xml` 验证 `max_chunk_mb` 与 `auto_start_enabled`（路径以设备为准）。
3. 用相同合成音频和故障序列重跑 A3（Run ID `A3-20261204-01`），重点检查 4–5 个约 8 分钟段、重启后自动恢复、pending chunk 重传；启动手表应用后检查其 filesDir 是否有首轮第二段 `_temp/_recovered` 文件。
4. 首轮原始证据/报告在私有 evidence：`m1-fault-report-A3-20261203-01.md`、`m1-run-main.aac`、`m1-fault-run-20261203.log`；重跑脚本 `m1-fault-run.py`。

上游 debug APK 在 `~/WatchAgent-tools/upstream/TalkToTheHand-920b1f1/`（仓库外）；手机全新安装需确认 MIUI“继续安装”弹窗；Mac→手表无线 ADB 当前需手机中继。完整范围见[执行清单 M1](04-execution-plan.md)，不在此复制长期 backlog。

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

M0-04 与 M0-05 已完成：双端安装/启动/首屏与重装演练通过，上游原版 APK 已本地构建。当前未关闭的是 Mac↔手表无线直连隔离（M1 安装/调试前处理）、发布签名与离线备份（分发前）、WPS 路径（M1 前）。上表其余为环境信息缺口，不应被写成已修复问题。

## 6. 下次更新入口

**下一任务：M1 平台证伪。**上游原版 TalkToTheHand `920b1f1` 的双端 APK 已构建并通过校验，位于 `~/WatchAgent-tools/upstream/TalkToTheHand-920b1f1/`。下一步在双端安装并记录节点发现、Data Layer、可见启动、熄屏、分段与删除；手机全新安装需确认 MIUI“继续安装”，手表 ADB 需经手机中继。Data Layer 未验证前不进入 M1.5；M0-01 至 M0-05 已完成。

每个任务结束时按以下顺序更新本页：

1. 改“当前快照”和相关里程碑状态，写明证据编号或链接。
2. 在“已完成记录”追加一行：日期、任务 ID、可观察结果、验证范围；失败或跳过必须写明。
3. 从当前待办移除已闭环项，保留下一可执行任务和真实阻塞。
4. 若任务失败，不标完成；记录触发条件、影响、回退状态和复测要求。
5. 每周至少核对一次当前 commit、阶段出口和下一步；本页不替代任务中的详细测试报告。
