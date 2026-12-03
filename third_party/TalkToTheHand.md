# TalkToTheHand 上游固定记录

- 上游：https://github.com/romntica/TalkToTheHand
- 固定 commit：`920b1f1c48f93ffb3aab93d51a244509ed90d3d9`
- 分支：`main`（仓库无 tag；固定时 `HEAD` 与 `refs/heads/main` 均指向该 commit）
- commit 时间：2026-11-01T07:30:46Z（提交说明：fix(wear): swap record and stop complication icons）
- 固定日期：2026-12-02
- 许可证：MIT，Copyright (c) 2025 Jinn；全文见 [licenses/TalkToTheHand-MIT.txt](licenses/TalkToTheHand-MIT.txt)，SHA-256 `0f7cac946254533f7e0697b95f603908c80d4ed3c192d3f831da23f9ea8a5e3f`
- 构建配置（静态读取该 commit）：Gradle 9.4.1、AGP 9.2.1、Kotlin 2.2.10、compileSdk 35、minSdk wear 30 / mobile 33；尚无本地编译证据。
- vendor 状态：未 vendor；本仓库不含上游代码。
- 本地修改：无。M1 先验证原版；开始二开后，每次修改记录基线 commit、补丁 commit 和相同条件下的复测结果。

核验命令：

```bash
git ls-remote https://github.com/romntica/TalkToTheHand.git HEAD refs/heads/main
curl -fsSL https://raw.githubusercontent.com/romntica/TalkToTheHand/920b1f1c48f93ffb3aab93d51a244509ed90d3d9/LICENSE | shasum -a 256
```
