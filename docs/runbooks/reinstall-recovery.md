# 重装与恢复清单

状态：M0 准备版。仓库级重建与 M0-05 设备重装演练已于 2026-12-03 验证（手表经临时手机中继；手机全新安装需确认 MIUI“继续安装”），Data Layer 待 M1；受控发布签名尚未建立。

## 1. 边界

- 仓库可重建：克隆后运行文档检查与单元测试；不依赖私有材料。
- 私有材料：`$WATCHAGENT_PRIVATE_DIR`（本机 `.env` 记录，不入库），子目录 `signing/`、`media/`、`evidence/`、`backups/`。
- 合成材料：`test-media/generated/`，非敏感、可重建、不入库；见 [test-media/README.md](../../test-media/README.md)。
- 签名密钥：只放私有根 `signing/`；离线备份和恢复密码分开保管，规则见[开发指南](../07-development-guide.md)。

## 2. 从空环境重建仓库

1. 安装 Git 和 Python 3.10+；CI 使用 Python 3.14。
2. `git clone https://github.com/MaxJZhang/WatchAgent.git`
3. 进入目录，按[开发指南](../07-development-guide.md#4-分支提交与-pr)安装本地推送钩子，复制 `.env.example` 为 `.env`，填写 `WATCHAGENT_PRIVATE_DIR` 和 WPS 原音路径；不要提交 `.env`。
4. 运行 `python3 scripts/check_docs.py`。
5. 运行 `python3 -m unittest discover -s tests -v`。
6. 预期：文档链接/锚点通过，全部单元测试通过；CI 在 main 推送、PR 和手动触发时 运行同一组命令。

## 3. 恢复私有材料

1. 从离线备份恢复私有根及 `signing/`、`media/`、`evidence/`、`backups/`，确认权限为当前用户可读写。
2. 恢复 keystore 与 `key.properties`，保持它们只在私有根；受控发布签名尚未建立，M0 仅用调试签名，接入后再演练备份副本的签名构建。
3. 恢复后运行仓库检查；不得把私有材料复制进仓库或 `test-media/`。
4. 完整数据库/删除记录恢复与对账按 M2a 的恢复流程执行，本清单不替代。

## 4. 设备重装（M0-05 已验证 2026-12-03）

1. 构建：`./gradlew :wear:assembleDebug :mobile:assembleDebug`；需要 JDK 21 与 Android SDK 35，工具链记录见[开发指南](../07-development-guide.md#android-最小空工程)。
2. 安装：`adb -s <watch-serial> install -r wear/build/outputs/apk/debug/wear-debug.apk` 和 `adb -s <phone-serial> install -r mobile/build/outputs/apk/debug/mobile-debug.apk`。两个 APK 同包名同签名，不得安装到同一台设备；重复 `-r` 是覆盖升级，`adb uninstall com.watchagent` 会删除该端应用数据。Mac 无法直连手表时，先用受控中继并把中继端点作为 `<watch-serial>`。Xiaomi/HyperOS 手机全新安装会弹“继续安装”，需在手机上确认；否则 `adb install` 返回 `INSTALL_FAILED_USER_RESTRICTED`，可改用 `adb install --no-streaming` 重试。
3. 启动：`adb -s <watch-serial> shell am start -W -n com.watchagent/com.watchagent.wear.MainActivity` 和 `adb -s <phone-serial> shell am start -W -n com.watchagent/com.watchagent.mobile.MainActivity`。
4. 授予录音、通知和蓝牙权限；确认录音状态可见。
5. 手表与手机重新配对，验证 Data Layer 双向小文件（Benchmark A1）。
6. 用合成固定稿做短录音与传输 smoke，再执行 Benchmark A3。
7. 记录设备 build、应用 commit、实际链路和结果；不得用模拟器结果替代真机。

## 5. 验收检查表

| 项目 | 证据 | 当前状态 |
|---|---|---|
| 空目录克隆后可运行文档检查与测试 | 第 2 节命令 | M0 已验证，需随每次重装复验 |
| `.env`、私有根和生成音频未入库 | `git status`、`git check-ignore` | M0 已验证 |
| 合成音频可从固定稿重建 | [生成脚本](../../scripts/generate_synthetic_audio.sh) | M0 已验证 |
| 双端空工程 APK 可构建且同签名 | `./gradlew :wear:assembleDebug :mobile:assembleDebug` | M0 已验证 |
| 双端空壳安装、启动与首屏可见 | M0-04 记录与受控截图 | M0-04 已验证 |
| M0-05 仓库全新克隆/clean 构建/双端卸载重装 | 受控 evidence `m0-05-acceptance.txt` | M0-05 已验证 |
| 签名恢复后可覆盖安装升级 | 签名 APK 与安装日志 | 未建立（接入受控签名后） |
| 双端配对与 Data Layer | Benchmark A1 报告 | 待 M1 |
| 私有材料与合成材料隔离 | 目录边界与检查 | M0 已验证 |

## 6. 回滚与风险

- 丢失签名密钥将无法发布覆盖升级；离线备份必须可用，恢复密码单独保管。
- 重装前不要删除私有根；先确认备份可读，再迁移。
- 合成音频可随时重建；真实音频、逐字稿和声纹不可从仓库恢复。
- 设备安装失败时保留旧版本与原始日志，不通过清空私有材料“修复”。
