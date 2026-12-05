# Watch Agent 开发指南

适用范围：从 M0 开始的工程落地、任务交付和迭代维护。产品边界、跨端契约和完成标准分别由 [PRD](01-prd.md)、[架构](02-architecture.md)与[开发策略](05-development-strategy.md)定义，本文不复制这些规范。

## 1. 开始一个任务前

1. 阅读[当前进展](06-progress.md)，确认任务属于当前里程碑，不越过尚未通过的门槛。
2. 阅读任务关联的 PRD 需求 ID、架构章节和 ADR；采集底座相关任务必须注意 ADR-0002 尚未 Accepted。
3. 复制[任务模板](templates/task.md)到任务或 PR 记录，写清用户可观察结果、允许修改范围、失败路径、回滚和验收。
4. 修改现有代码前先读目标文件导出、直接调用方和共享工具。发现规范冲突时选现行版本并报告，不自行糅合。

**当前只有最小空工程，没有产品功能。**仓库已有 Wear/Mobile 空壳、Gradle 构建和文档检查；应用自动化测试与真机验收尚未建立。

| 操作 | 当前命令状态 | 建立后必须记录 |
|---|---|---|
| 环境安装 | JDK 21、Gradle wrapper 8.9、AGP 8.7.3、Kotlin 2.0.21；Android SDK platform 35、build-tools 35.0.0、platform-tools | 依赖下载缓存与代理要求；SDK 许可已接受 |
| Wear/Mobile 构建 | `./gradlew :wear:assembleDebug :mobile:assembleDebug` | 双端 APK 路径、包名与签名一致性 |
| 双端安装与启动 | `adb -s <watch-serial> install -r wear/build/outputs/apk/debug/wear-debug.apk`<br>`adb -s <phone-serial> install -r mobile/build/outputs/apk/debug/mobile-debug.apk`<br>`adb -s <watch-serial> shell am start -W -n com.watchagent/com.watchagent.wear.MainActivity`<br>`adb -s <phone-serial> shell am start -W -n com.watchagent/com.watchagent.mobile.MainActivity` | 两台设备同时在线时必须用 `-s` 指定；两个 APK 同包名同签名，不能安装到同一台设备，重复 `-r` 会覆盖；`adb uninstall com.watchagent` 会删除该端应用数据。M0-04/M0-05 已验证双端安装/启动/首屏与重装；Xiaomi/HyperOS 全新 ADB 安装会弹“继续安装”，需在手机上确认（`adb install --no-streaming` 可稳定复现）；Mac↔手表无线单播被隔离，手表需经手机中继（见进展页） |
| iMac 后端与 worker | 未建立 | Python 依赖、服务启动、数据目录、数据库迁移和停止方式 |
| 单元/集成/UI 测试 | 文档检查与文档单元测试已建立；应用测试未建立 | 各层命令、必要设备和报告位置 |
| 格式、lint、类型检查 | 未建立 | 固定工具版本及单模块/全仓命令 |
| 文档检查 | `python3 scripts/check_docs.py`<br>`python3 -m unittest discover -s tests -v` | 检查本地链接与标题锚点；跳过 `.git` 与嵌套 checkout（如 `.claude/worktrees`）；测试正常、失败和路径边界 |
| 合成音频 | `scripts/generate_synthetic_audio.sh`（macOS：say/afconvert/ffmpeg） | 固定稿 SHA-256、实际时长、输出目录；音频不入库 |
| CI | GitHub Actions [ci.yml](../.github/workflows/ci.yml)：push/PR 运行文档检查、单元测试和双端 debug 构建；远端为 SHA-256，checkout 使用 v6 及以上 | 首次运行链接、失败记录与本地复现方式 |

### Android 最小空工程

- 模块：`:wear`、`:mobile`；applicationId 均为 `com.watchagent`，namespace 分别为 `com.watchagent.wear` 和 `com.watchagent.mobile`。
- 构建：`./gradlew :wear:assembleDebug :mobile:assembleDebug`；APK 位于各模块 `build/outputs/apk/debug/`。
- 工具链：本机 `~/WatchAgent-tools`，Microsoft OpenJDK 21.0.13.1、Gradle wrapper 8.9、AGP 8.7.3、Kotlin 2.0.21、Android SDK platform 35、build-tools 35.0.0、platform-tools 37.0.3；`local.properties` 指向该 SDK，已被忽略。
- 本机 JDK 实际可用路径为 `~/WatchAgent-tools/jdk5/jdk-21.0.13.1+2/Contents/Home`；顶层同名 `jdk-21.0.13.1+2` 是不完整解压（`libjvm.dylib` 签名无效），构建时不要使用。
- 签名：M0 使用 AGP 调试签名，两模块共用 `~/.android/debug.keystore`；发布签名和离线备份按“受控材料与签名密钥”在真机分发前配置。
- 已验证：2026-12-02 双端 debug APK 构建成功；包名均为 `com.watchagent`，证书 SHA-256 `3d54cd88...` 一致；启动 Activity 分别为 `com.watchagent.wear.MainActivity` 和 `com.watchagent.mobile.MainActivity`。
- 已验证（2026-12-03）：双端安装、启动、首屏可见性与 M0-05 卸载/重装；手表经临时手机中继；手机全新安装需确认 MIUI“继续安装”弹窗。待验证：Data Layer、录音与长录（M1）。

### 手表 ADB 连接（M1）

Mac 与手表之间的无线单播曾被隔离；手表重启后无线调试关闭，重新打开时端口会变。以手表无线调试页面或 `dns-sd -L adb-<serial>-… _adb-tls-connect._tcp local` 解析出的 `IP:端口` 为准，每次重新搭建。

Mac 能直连手机 Wi-Fi 时：

```bash
adb -s <phone-serial> shell 'nc -4 -L -p 5581 /system/bin/nc -4 <watch-ip> <watch-port>'
adb connect <phone-ip>:5581
```

Mac 与手机不在同一网段时（2026-12-05 A3 复测实测），用 USB 隧道，不依赖 Mac 与手机的局域网。第一条命令会在手机侧持续运行，放在单独终端或后台：

```bash
adb -s <phone-serial> shell 'nc -4 -L -p 5581 /system/bin/nc -4 <watch-ip> <watch-port>'
adb -s <phone-serial> forward tcp:5590 tcp:5581
adb connect 127.0.0.1:5590
```

手表熄屏或重启会断开；重新打开无线调试后端口变化，必须重建中继。录音期间保持手表充电可减少断连。

### 依赖清单

2026-12-03 由 `debugRuntimeClasspath` 解析；直接依赖均声明 Apache-2.0（以 Gradle 缓存 POM 为准）。升级、新增或移除依赖时更新本表，新引入项目同时登记到[第三方登记](../THIRD_PARTY_NOTICES.md)。

| 模块 | 依赖 | 版本 |
|---|---|---|
| 双端 | `org.jetbrains.kotlin:kotlin-stdlib`（传递） | 2.0.21 |
| Wear | `androidx.compose:compose-bom` | 2024.12.01（解析 Compose 1.7.6） |
| Wear | `androidx.activity:activity-compose` | 1.9.3 |
| Wear | `androidx.wear.compose:compose-foundation` | 1.4.0 |
| Wear | `androidx.wear.compose:compose-material` | 1.4.0 |
| Mobile | `androidx.compose:compose-bom` | 2024.12.01（解析 Compose 1.7.6、Material3 1.3.1） |
| Mobile | `androidx.activity:activity-compose` | 1.9.3 |

构建工具链版本见上；复现解析结果：

```bash
./gradlew :wear:dependencies --configuration debugRuntimeClasspath
./gradlew :mobile:dependencies --configuration debugRuntimeClasspath
```

## 2. 当前环境与待补信息

下表只记录可用于开发的环境事实。具体私人路径、签名、token、恢复密钥及设备私密标识存放在本地受控配置，不提交到 Git。

| 环境 | 已知事实 | 待补信息 |
|---|---|---|
| 手表 | 国行无蜂窝 Samsung Galaxy Watch7 44mm，唯一采集端；One UI 8.0 Watch / Wear OS 6；已与小米 17 Ultra 配对，Data Layer 未验证 | 精确 build 号与服务状态在 M1 设备证据中复核 |
| 手机 | 小米 17 Ultra，HyperOS 4；中继、展示、粗定位和唯一提醒调度器；已与手表配对 | 精确 build、Data Layer 可用性、安装与后台限制在 M1 实测 |
| iMac | iMac21,1（Apple M1）、16 GB 内存；macOS 27.2.1（26B131）；当前卷 494.4 GB、可用约 196 GiB；基本全天在线 | 受控数据目录已记入本机 `.env`；磁盘实测与需求基线 1 TB 不一致，待确认；恢复配置待 M2a，步骤见[重装与恢复清单](runbooks/reinstall-recovery.md) |
| Android 构建 | 本机 `~/WatchAgent-tools`：Microsoft OpenJDK 21.0.13.1、Gradle 8.9、Android SDK 35、build-tools 35.0.0、platform-tools 37.0.3；`local.properties` 指向 SDK | 发布签名与目标设备安装待补 |
| 腾讯云 | 上海 2C2G、50 GB SSD、300 GB/月、3 Mbps，Ubuntu 26.04 LTS | 实际网络、TLS、安全组、WireGuard/Caddy 配置；M2b 才需要 |
| LLM API | 用户已有，默认不自动外发 | 协议、模型、单价、字段、保留设置、停用方式；首次外发前需要 |
| 备份 | 原音目录由用户既有 WPS 云备份覆盖 | WPS 本地路径只记本机 `.env`，M1 前补；应用不承诺删除 WPS 历史副本 |

第三方代码、权重和许可证按[登记文件](../THIRD_PARTY_NOTICES.md)维护。引入时固定版本；没有许可证的项目不复制源码或资源。

## 3. 最小开发闭环

### A. 定义

- 一个任务对应一个可验收模块或一组共享契约，引用需求 ID，不以“优化一下”作为目标。
- 正常路径和至少一条失败路径同时设计；涉及跨端写入时明确状态所有者、幂等键、版本冲突及崩溃边界。
- 只改任务需要的文件。新增服务、数据库、消息队列、跨端框架或采集设备前先走 ADR。

### B. 实现与自测

- 原音不可变；派生结果保留来源、模型/管线版本和证据。用户修订、任务确认与删除记录不能被重算静默覆盖。
- 配置集中管理，区分开发信任配置与生产配置。测试和生产数据隔离。
- 按[开发策略测试矩阵](05-development-strategy.md#4-测试与追踪)选择适用测试。传输、删除、权限、迁移、认证与恢复必须覆盖反向用例。
- 命令失败、测试跳过或真机未测要原样记录。编译成功只证明编译成功。

### C. 独立审阅

每个代码模块自测完成后，按[开发策略的 Linus 审阅](05-development-strategy.md#linus审阅)新开独立 subagent。审阅对象必须包含最终累计改动、调用方、契约和测试证据；阻断项关闭并复审后才可标模块完成。纯文档任务执行链接、事实来源和一致性检查即可。

### D. 交付与回滚

- 交付说明列出修改范围、用户可观察结果、已运行测试及结果、未验证项、迁移/兼容影响和回滚方式。
- 协议或数据库变化要写兼容区间与升级顺序；旧端无法读取新格式时保留待传文件，不得清理。
- 更新所有受影响的规范文档，并更新[进展页](06-progress.md)。被替代的旧实现与说明要移除，不并存两套事实。
- 发布时保存应用/后端 commit、协议与 schema 版本、模型与 prompt 配置、测试集和报告编号。个人原型尚未到发布阶段。

## 4. 分支、提交与 PR

M0 初始化 Git 后采用短分支、小 PR，主分支保持可构建。提交和 PR 不是真机或模型验收的替代品。

PR 说明至少包含：

1. 任务 ID、需求 ID、关联 ADR/契约；
2. 实际改动及不包含的范围；
3. 正常、失败、回归测试命令和结果；
4. 数据、权限、兼容和回滚影响；
5. 独立审阅版本、结论与未验证项；
6. 文档和[进展页](06-progress.md)更新。

不要提交 `.env`、签名文件、恢复密钥、真实私人音频、逐字稿、声纹、可识别日志或私有模型输入输出。`.gitignore` 只是第一层保护，提交前仍需检查内容。复制 [`.env.example`](../.env.example) 为 `.env` 填写本机值；当前文档检查与测试不读取它。

### 受控材料与签名密钥

- 受控材料根目录必须在仓库外，建议 `~/WatchAgent-private`；实际绝对路径写入本地 `.env` 的 `WATCHAGENT_PRIVATE_DIR`，不提交。子目录固定为 `signing/`（Android keystore 与 `key.properties`）、`media/`（真实音频、逐字稿、声纹等私人实验材料；原音主副本仍由用户 WPS 备份覆盖）、`evidence/`（原始日志、模型输入输出）和 `backups/`（加密数据库快照等受控备份；恢复密码单独保管）。
- 签名密钥（尚未生成；接入受控签名和分发前生成）：keystore 与 `key.properties` 只放 `<受控根>/signing/`，不进入 Git、CI、聊天或截图；密码存密码管理器，与备份分开保管。
- 离线备份：生成后立即导出加密副本到两个不同物理位置的离线介质，记录 SHA-256；在干净环境按备份恢复并构建签名 APK，确认可覆盖安装升级。丢失密钥将无法发布升级版本。
- 公共 CI 只运行文档检查与测试，不持有签名材料或凭据。`.gitignore` 与 CI 文件名检查只是第一层保护；提交前仍要人工检查内容，经审核的合成样例需显式加入（`git add -f`）。

## 5. 实验和真机证据

- 真机结论记录设备型号、OS build、应用 commit、上游版本、测试条件、实际链路和报告编号。
- 模型实验另记权重 revision、参数、线程/量化、语料切分、归一化脚本、计时边界、耗时、内存和失败分母。
- 原始私人材料留在受控目录；仓库只放审核后的脱敏汇总、合成样例和受控报告编号。
- 原版上游与本地补丁的结果分开记录。模拟器结果、作者宣传和其他设备结果不能写成 Watch7/小米实测通过。
- 实验失败时保留结果并回到对应阶段，不通过修改口径追认成功。详见 [Benchmark](03-benchmark.md)。

## 6. 文档维护

文档导航和事实权威见[文档中心](README.md)。日常只把状态写进[进展页](06-progress.md)，不另建互相竞争的周报或 TODO 文件。若使用外部周报，引用本页的任务 ID 和证据编号。

每次迭代至少检查：

- README 的当前状态和文档入口是否仍准确；
- 文档改动后已运行文档检查及其单元测试；
- 当前里程碑、PRD、架构、ADR 和 Benchmark 是否一致；
- 已建立的工程命令是否已补入本文；
- 完成事项是否有证据，待办是否仍是真正下一步；
- 是否误把目标、计划、模拟结果或部分样本写成全面通过。
