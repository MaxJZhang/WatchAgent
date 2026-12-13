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
- 补丁复测状态：已完成 A3P-20261205-01 主要取证，未通过门槛 A。实测与静态审查风险见[进展页](../docs/06-progress.md#4-当前待办m1)。

核验命令：

```bash
git ls-remote https://github.com/romntica/TalkToTheHand.git HEAD refs/heads/main
curl -fsSL https://raw.githubusercontent.com/romntica/TalkToTheHand/920b1f1c48f93ffb3aab93d51a244509ed90d3d9/LICENSE | shasum -a 256
```
