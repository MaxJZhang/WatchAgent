# TalkToTheHand 上游固定记录

- 上游：https://github.com/romntica/TalkToTheHand
- 固定 commit：`920b1f1c48f93ffb3aab93d51a244509ed90d3d9`
- 分支：`main`（仓库无 tag；固定时 `HEAD` 与 `refs/heads/main` 均指向该 commit）
- commit 时间：2026-11-01T07:30:46Z（提交说明：fix(wear): swap record and stop complication icons）
- 固定日期：2026-12-02
- 许可证：MIT，Copyright (c) 2025 Jinn；全文见 [licenses/TalkToTheHand-MIT.txt](licenses/TalkToTheHand-MIT.txt)，SHA-256 `0f7cac946254533f7e0697b95f603908c80d4ed3c192d3f831da23f9ea8a5e3f`
- 构建配置（静态读取该 commit）：Gradle 9.4.1、AGP 9.2.1、Kotlin 2.2.10、compileSdk 35、minSdk wear 30 / mobile 33；2026-12-03 本地构建成功，见下。
- 本地构建（2026-12-03）：`sh ./gradlew :wear:assembleDebug :mobile:assembleDebug`（上游 gradlew 无可执行位）；JDK 21.0.13.1、Gradle 9.4.1、SDK 35，BUILD SUCCESSFUL，5m46s。Wear `com.jinn.talktothehand` 1.3.0 (v7)、minSdk 30、61,052,336 B、SHA-256 `8acf1bf2dcea1ee5c188a8f881e27fe80ba15baae2804014e60b76fecd97f990`；Mobile 1.2.1 (v6)、minSdk 33、13,402,003 B、SHA-256 `1f971199501e5bdd6903293a601f57aa3a09464e8e93fbd3f43ae9b05a4664cf`；两者 debug 证书 SHA-256 `3d54cd88d12fda9d2b5f1b3a34cad390713a212b07e39eb8cc71d7731bd3a1ef`。产物只在上游目录 `~/WatchAgent-tools/upstream/TalkToTheHand-920b1f1/`，未 vendor、未安装真机；完整报告在受控 evidence `M1-TalkToTheHand-build-920b1f1.md`。
- vendor 状态：未 vendor 完整源码，仅存许可证和下述补丁。
- 本地修改（2026-12-05，M1 补丁）：基线 `920b1f1`，本地分支 `watchagent-m1-patches`，补丁 commit `4eeecc8`；补丁文件 [patches/m1-capture-reliability.patch](patches/m1-capture-reliability.patch)，SHA-256 `1566876a19f796040fb7c10470976a7a0f815ab79dbb10c6ffeaa65a76010a8d`。
  1. VoiceRecorder 标准模式写入全部 PCM，取消长静音裁剪与预卷，使文件时长与墙钟一致；Aggressive 模式仍控制麦克风电源。
  2. BootReceiver 使用 `goAsync()` 保活；启动路径先直接 `startForegroundService`，失败再回退 Activity 桥。
  3. 首次启动请求电池优化白名单（`REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`）；未经白名单的重启不会恢复。
  4. 丢弃 0 B 分块；Channel 打开、取流和复制增加超时，阻塞写入能否按时中断尚待验证。
  5. 修正会话锁时间格式 `HH:ss`→`HH:mm:ss`。
- 本地构建（2026-12-05）：`sh ./gradlew :wear:assembleDebug :mobile:assembleDebug`，BUILD SUCCESSFUL；patched Wear APK 61,389,799 B，SHA-256 `a1b3b0c54a6da44f07101f7d19cf91e3a137debbf327056507397052af5a0439`；Mobile 未改动，沿用 1.2.1。构建前需在上游目录写入被忽略的 `local.properties`（`sdk.dir`）。`aapt` 核实包名 `com.jinn.talktothehand`、1.3.0 (v7)、minSdk 30、targetSdk 35；`apksigner` 证书 SHA-256 `3d54cd88…` 与已安装版本一致，可用 `adb install -r` 覆盖。
- 本地修改（2026-12-13，M1 加固候选）：在 `4eeecc8` 之上 commits `9cb6892`、`df8a685`、`69b1f0d`、`ee23398`、`c7e9224`、`c20f7cf`、`1a86380`、`aa516a6`（同一本地分支 `watchagent-m1-patches`）；增量补丁 [patches/m1-capture-hardening.patch](patches/m1-capture-hardening.patch)，SHA-256 `8a222bf54c4c992179f88cee1a0601a2ed8fca8df2b2c7a6b0ff351267bb838e`。需先应用 `m1-capture-reliability.patch` 再应用本补丁。
  1. 手机接收端先写入应用私有目录 `files/recordings`（语音）与 `files/logs`（遥测）的临时文件，`fsync` 后改名并再 `fsync` 目录项；只有两个流都成功关闭、写入字节数与 channel path 中的期望值一致时才发送 ACK。关闭失败、短读、空载荷、持久化或改名失败都不会 ACK，手表保留源文件。
  2. Watch→phone channel path 增加期望字节数段（`/voice_recording/<bytes>/<name>`，遥测同理）；不带长度段的旧音频路径被显式拒绝且不回 ACK，双端必须同版本升级。
  3. 手表复制完成后校验实际字节数；复制阻塞超过 120 s 时由独立于 worker 的看门狗关闭 channel，worker 被取消时也能释放手机端复制线程。
  4. 0 B 文件不再在恢复或周期检查时直接删除，改为保留并跳过传输，记录日志。
  5. 永久音频焦点丢失后每 5 s 重试请求焦点，重新获得后自动 RESUME；覆盖重启恢复会话停在 PAUSED 的路径。
  6. 活跃会话保护：会话锁每 30 s 心跳并记录 `elapsedRealtime`；超过 120 s 无心跳且 `:recorder` 进程不存在才视为废弃。应用内打开、设置变更或第二次开机广播遇到活跃/冻结会话时等待其结束，不恢复 `_temp`；ACK 删除拒绝仍属活跃会话的文件（含 `_recovered` 归一化比较）。
  7. 引擎异常结束（麦克风/编码错误）时等待录音任务收尾，封装当前分段、上报停止、解锁会话并在 5 s 后重启，避免 `isRecording` 常真饿死自动恢复。
- 本地构建（2026-12-13）：`sh ./gradlew :wear:assembleDebug :mobile:assembleDebug`，BUILD SUCCESSFUL；Wear APK 61,402,935 B，SHA-256 `b260eb9ffe1cae2ee0907e06d734e924cd65281bfb630f7da78263d1274f52e9`；Mobile APK 14,528,430 B，SHA-256 `648d157072f4a5f0e3dc018c90ba6134de6823f8898a7cb26a3b769c16bf2fbc`；包名 `com.jinn.talktothehand`、版本 1.3.0 (v7)/1.2.1 (v6)、minSdk 30/33 与 debug 证书 `3d54cd88…` 不变；未安装真机。APK 体积受 zipalign 对齐填充影响，不以体积变化判断内容。
- 候选复测状态：独立审查五轮，最终无阻断/重要项；次要项中“异常收尾未 join 录音任务”已修，其余接受并记录（pre-unlock 存储不可用时约 5–6 s 重试直至解锁；复制持续 ≥120 s 会无限重试但保留源文件；旧手表音频无长度段被拒；遥测 ACK 会丢失快照后追加行，遥测默认关闭；ACK 守卫仍基于心跳，但被进程/恢复门屏蔽）。已于 2026-12-13 装机完成 A3H-20261213-01：录音 3 段 + 恢复尾段正常，但手机 0 段（WorkManager 网络约束/退避）、17:43 重启后 microphone FGS `SecurityException` 未开录，判定不通过（见[进展页](../docs/06-progress.md#4-当前待办m15)与私有报告 `m1-fault-report-A3H-20261213-01.md`）。随后 `1a86380`/`aa516a6` 移除传输网络约束、改线性 15 s 退避，并捕获 FGS SecurityException、发“点击恢复”通知、申请 POST_NOTIFICATIONS。A3H2-20261213-02 已用 `aa516a6` 装机复测：手机收到 7/7 文件（3 段 + 恢复尾段 31.96 s + 重启后 3 段），蓝牙断连/手机冷杀/手表重启无静默丢段；重启后需一次可见启动（Android 16 限制），纯后台自动开录未满足。2026-12-13 删除时机、手机→手表配置命令、传输故障注入（杀手机/慢传输/重试/0 B）均通过；M1 门槛 A 完成；ADR-0002 Accepted（条件：重启后一次可见交互）。ChannelClient close/EOF、掉电目录持久化、两个开机广播时序仍待真机验证。手机端改为应用私有存储后，卸载应用会删除尚未取走的录音；复测取证需用 `adb exec-out run-as com.jinn.talktothehand` 读取 `files/recordings/` 与 `files/logs/`。旧脚本 `m1-fault-run-20261205.py` 仍读公共 Downloads，复测前必须改路径。
- 补丁复测状态：M1 门槛 A 已完成（2026-12-13）。A3H2-20261213-02 用 `aa516a6` 通过核心场景；删除时机、手机→手表配置命令、传输故障注入通过；ADR-0002 Accepted（条件：重启后一次可见交互）。详见[进展页](../docs/06-progress.md#4-当前待办m15)。

核验命令：

```bash
git ls-remote https://github.com/romntica/TalkToTheHand.git HEAD refs/heads/main
curl -fsSL https://raw.githubusercontent.com/romntica/TalkToTheHand/920b1f1c48f93ffb3aab93d51a244509ed90d3d9/LICENSE | shasum -a 256
```
