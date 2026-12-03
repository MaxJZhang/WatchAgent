# M0-04 最小 Wear/Mobile 空工程 · Linus审阅

- 审阅者：Linus审阅 · AI subagent（独立只读子代理，Explore）
- 模块：M0-04 最小 Wear/Mobile 空工程
- 基线：`8131ba3`；首轮被审版本：`cff4369`
- 审阅日期：2026-12-03
- 首轮结论：**需修复**
- 复审结论：**代码修复通过；M0-04 整体待审**（真机与 CI 证据未闭合）
- 修复快照：`949d053733bc6390c525bad4356163e181c46be42a5aadf831896fea0ac27d67`（提交前工作树；按 `git diff -- . ':(exclude)docs/reviews/03-m0-04-shell-review.md' | shasum -a 256` 复现，不含本记录）。最终锚点：包含本记录的提交本身（`git log -- docs/reviews/03-m0-04-shell-review.md`）。

## 1. 审阅范围

- 阅读累计 diff、双模块源码、manifest、资源、Gradle 配置、wrapper 属性、CI、README 和忽略规则，以及 AGENTS.md、执行清单、开发策略、开发指南、架构、Benchmark、进展页和重装清单。
- 复核现有 APK：包名均为 `com.watchagent`，minSdk 26，target/compileSdk 35；launcher 分别为 `com.watchagent.wear.MainActivity` 和 `com.watchagent.mobile.MainActivity`；证书 SHA-256 均为 `3d54cd88d12fda9d2b5f1b3a34cad390713a212b07e39eb8cc71d7731bd3a1ef`。
- 核对依赖解析：Compose 1.7.6、Material3 1.3.1、Wear Compose 1.4.0；Gradle 8.9 / AGP 8.7.3 / Kotlin 2.0.21 / JVM target 17 组合自洽。
- 未重复运行会生成构建产物的命令；核对了现有文档检查、10 项单元测试和双端构建证据。

## 2. 首轮阻断项与处理

### 2.1 双端安装说明不可执行，且同包会覆盖

- **位置**：`docs/07-development-guide.md:18`、`docs/runbooks/reinstall-recovery.md:31-32`（`cff4369`）。
- **触发条件**：两台设备同时连接时命令没有 `-s`，`adb` 以多设备错误退出；只连接一台设备并顺序执行两条命令时，后装 APK 会以相同 `applicationId`、签名和 versionCode 覆盖先装 APK。
- **影响**：无法按文档完成双端安装；误装会替换另一端的 launcher，后续版本还会复用同一应用数据目录。
- **修复**：开发指南与重装清单改为四条命令，分别使用 `<watch-serial>` 和 `<phone-serial>`，并写明两个 APK 不得安装到同一台设备、重复 `-r` 是覆盖升级、`adb uninstall com.watchagent` 会删除该端应用数据。applicationId 不变，双端同包是架构契约。
- **验证**：两台设备同时在线执行四条命令，`am start -W` 返回 `Status: ok`，`dumpsys` 确认各自 resumed Activity；待真机。

### 2.2 首屏文字位于 (0,0)，可见启动无保证

- **位置**：`wear/src/main/java/com/watchagent/wear/MainActivity.kt:12-15`、`mobile/src/main/java/com/watchagent/mobile/MainActivity.kt:15-19`（`cff4369`）。
- **触发条件**：Watch7 圆屏从矩形左上角排版会裁掉起始文字；targetSdk 35 在 Android 15+ 强制 edge-to-edge，手机文本未避开状态栏或挖孔。
- **影响**：构建和 `am start` 成功仍可能只显示被裁掉或被遮挡的文字，接近空白页，破坏本模块唯一的用户可观察结果。
- **修复**：两端使用 `Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center)` 居中现有 `Text`；手机保留 `Surface`。
- **验证**：本地双端重建通过；圆屏与手机首屏截图待 M0-04 真机验收。

### 2.3 真机验收证据缺失（未关闭）

- M0-04 完成标准要求两台目标设备安装并启动空页面；当前无设备连接，不能标完成。
- 需在最终版本记录双端 OS build、脱敏设备标识、安装结果、`am start -W` 输出、resumed Activity、首屏截图和同签名重装结果，再做最终复审。

## 3. 首轮非阻断项与处理

1. **签名口径矛盾**：`docs/07-development-guide.md` 原写“M0 使用调试签名”与“M0-04 生成受控密钥”并存，重装清单也要求恢复 keystore。现已统一为 M0 仅用调试签名；受控签名在接入和分发前生成并演练，开发指南与重装清单同步。
2. **进展页陈旧事实**：已将“最终版本独立审阅通过”限定为文档检查器的记录；“因为尚无代码”改为当前真实状态；新增 CI 失败与修复记录。
3. **Wear foundation 直接依赖未使用**：已删除 `androidx.wear.compose:compose-foundation:1.4.0` 直接声明；双端重建通过（Wear material 传递提供标准 foundation）。
4. **CI 仅构建、无 APK 断言**：暂缓。空壳阶段以 M0-04 真机 smoke 和本地包名/证书复核为主，引入应用测试时再补。

## 4. 未验证项

- 目标设备安装、冷启动和首屏可见性。
- 同签名升级与卸载数据影响。
- Data Layer（M1）。
- 受控发布签名、干净环境恢复和离线备份。

## 5. 复审

- 复审日期：2026-12-03；复审者：同一独立只读子代理。
- 复审对象：`cff4369` 之后的未提交工作树；审阅者独立运行 `python3 -B scripts/check_docs.py`（29 个 Markdown 通过），核对 APK metadata、证书、产物时间和完整 diff。
- 首轮阻断项复核：
  1. 首屏居中：代码修复通过；Watch7 圆屏与手机冷启动、大字体、首屏截图仍待真机。
  2. 双端安装命令：四条命令与同包覆盖/卸载数据风险说明通过；两台设备同时在线执行仍待真机。
  3. 真机验收证据：未关闭，M0-04 保持“进行中”。
- 其余修复：依赖删除、签名口径、进展页旧事实、CI 静态修改、审阅记录与文档索引均核对通过。
- 复审结论：**代码修复通过；M0-04 整体待审**（真机安装/启动/可见性、同签名升级与 CI android job 复跑未验证）。

## 2026-12-03 真机验收补记

- 设备：手机 `25128PNA1C`（`CP2A.260605.016`）；手表 `SM-L310`（`BP2A.250325.020.L310ZCS2BZF4`）。
- 连接：手机无线 ADB 直连；Mac 到手表无线单播超时，手表经手机上临时 `nc` 中继到连接端口完成配对与安装。中继仅用于本次验收，不是产品路径；M1 前需修复路由器隔离或保留受控中继方案。
- 安装/启动：双端 `install -r` 均 `Success`；`am start -W` 均 `Status: ok`，Activity 分别为 `com.watchagent/.mobile.MainActivity` 与 `com.watchagent/.wear.MainActivity`；同签名覆盖安装再次 `Success`。
- 首屏证据：截图保存在受控 evidence 目录（`m0-04-phone.png`、`m0-04-watch.png`），未进入仓库；文字居中可见、无裁切。
- 结论：原复审的真机未验证项已补齐，M0-04 可标完成；Data Layer、录音、长录与受控发布签名不在本验收范围。
