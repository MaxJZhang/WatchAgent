# TalkToTheHand 上游固定记录

- 上游：https://github.com/romntica/TalkToTheHand
- 固定 commit：`920b1f1c48f93ffb3aab93d51a244509ed90d3d9`
- 分支：`main`（仓库无 tag；固定时 `HEAD` 与 `refs/heads/main` 均指向该 commit）
- commit 时间：2026-11-01T07:30:46Z（提交说明：fix(wear): swap record and stop complication icons）
- 固定日期：2026-12-02
- 许可证：MIT，Copyright (c) 2025 Jinn；全文见 [licenses/TalkToTheHand-MIT.txt](licenses/TalkToTheHand-MIT.txt)，SHA-256 `0f7cac946254533f7e0697b95f603908c80d4ed3c192d3f831da23f9ea8a5e3f`
- 构建配置（静态读取该 commit）：Gradle 9.4.1、AGP 9.2.1、Kotlin 2.2.10、compileSdk 35、minSdk wear 30 / mobile 33；2026-12-03 本地构建成功，见下。
- 本地构建（2026-12-03）：`sh ./gradlew :wear:assembleDebug :mobile:assembleDebug`（上游 gradlew 无可执行位）；JDK 21.0.13.1、Gradle 9.4.1、SDK 35，BUILD SUCCESSFUL，5m46s。Wear `com.jinn.talktothehand` 1.3.0 (v7)、minSdk 30、61,052,336 B、SHA-256 `8acf1bf2dcea1ee5c188a8f881e27fe80ba15baae2804014e60b76fecd97f990`；Mobile 1.2.1 (v6)、minSdk 33、13,402,003 B、SHA-256 `1f971199501e5bdd6903293a601f57aa3a09464e8e93fbd3f43ae9b05a4664cf`；两者 debug 证书 SHA-256 `3d54cd88d12fda9d2b5f1b3a34cad390713a212b07e39eb8cc71d7731bd3a1ef`。产物只在上游目录 `~/WatchAgent-tools/upstream/TalkToTheHand-920b1f1/`，未 vendor、未安装真机；完整报告在受控 evidence `M1-TalkToTheHand-build-920b1f1.md`。
- vendor 状态：未 vendor；本仓库不含上游代码。
- 本地修改：无。M1 先验证原版；开始二开后，每次修改记录基线 commit、补丁 commit 和相同条件下的复测结果。

核验命令：

```bash
git ls-remote https://github.com/romntica/TalkToTheHand.git HEAD refs/heads/main
curl -fsSL https://raw.githubusercontent.com/romntica/TalkToTheHand/920b1f1c48f93ffb3aab93d51a244509ed90d3d9/LICENSE | shasum -a 256
```
