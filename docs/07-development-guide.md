# Watch Agent 开发指南

适用范围：从 M0 开始的工程落地、任务交付和迭代维护。产品边界、跨端契约和完成标准分别由 [PRD](01-prd.md)、[架构](02-architecture.md)与[开发策略](05-development-strategy.md)定义，本文不复制这些规范。

## 1. 开始一个任务前

1. 阅读[当前进展](06-progress.md)，确认任务属于当前里程碑，不越过尚未通过的门槛。
2. 阅读任务关联的 PRD 需求 ID、架构章节和 ADR；采集底座相关任务必须注意 ADR-0002 尚未 Accepted。
3. 按风险选用[任务模板](templates/task.md)，同一功能合并记录，写清用户可观察结果、允许修改范围、失败路径、回滚和验收。
4. 修改现有代码前先读目标文件导出、直接调用方和共享工具。发现规范冲突时选现行版本并报告，不自行糅合。

**当前只有最小空工程，没有产品功能。**仓库已有 Wear/Mobile 空壳、Gradle 构建和文档检查；空工程已做真机验收，采集实验另在固定上游进行，尚无应用自动化测试。

| 操作 | 当前命令状态 | 建立后必须记录 |
|---|---|---|
| 环境安装 | JDK 21、Gradle wrapper 8.9、AGP 8.7.3、Kotlin 2.0.21；Android SDK platform 35、build-tools 35.0.0、platform-tools | 依赖下载缓存与代理要求；SDK 许可已接受 |
| Wear/Mobile 构建 | `./gradlew :wear:assembleDebug :mobile:assembleDebug` | 双端 APK 路径、包名与签名一致性 |
| 双端安装与启动 | `adb -s <watch-serial> install -r wear/build/outputs/apk/debug/wear-debug.apk`<br>`adb -s <phone-serial> install -r mobile/build/outputs/apk/debug/mobile-debug.apk`<br>`adb -s <watch-serial> shell am start -W -n com.watchagent/com.watchagent.wear.MainActivity`<br>`adb -s <phone-serial> shell am start -W -n com.watchagent/com.watchagent.mobile.MainActivity` | 两台设备同时在线时必须用 `-s` 指定；两个 APK 同包名同签名，不能安装到同一台设备，重复 `-r` 会覆盖；`adb uninstall com.watchagent` 会删除该端应用数据。M0-04/M0-05 已验证双端安装/启动/首屏与重装；Xiaomi/HyperOS 全新 ADB 安装会弹“继续安装”，需在手机上确认（`adb install --no-streaming` 可稳定复现）；Mac↔手表无线单播被隔离，手表需经手机中继（见进展页） |
| iMac 后端与 worker | 未建立 | Python 依赖、服务启动、数据目录、数据库迁移和停止方式 |
| 单元/集成/UI 测试 | 文档检查与文档单元测试、M1.5 ASR 运行器测试已建立；应用测试未建立 | 各层命令、必要设备和报告位置 |
| 格式、lint、类型检查 | 未建立 | 固定工具版本及单模块/全仓命令 |
| 文档检查 | `python3 scripts/check_docs.py`<br>`python3 -m unittest discover -s tests -v` | 检查本地链接与标题锚点；跳过 `.git` 与嵌套 checkout（如 `.claude/worktrees`）；测试正常、失败和路径边界 |
| 合成音频 | `scripts/generate_synthetic_audio.sh`（macOS：say/afconvert/ffmpeg） | 固定稿 SHA-256、实际时长、输出目录；音频不入库 |
| CI | GitHub Actions [ci.yml](../.github/workflows/ci.yml)：main 推送、PR 或手动触发基础检查与按需构建；远端为 SHA-256，checkout 使用 v6 及以上 | 首次运行链接、失败记录与本地复现方式 |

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

### M1.5 双引擎 ASR 快测（iMac）

- 运行时：`~/WatchAgent-tools/runtime/funasr-llamacpp-v1.4.29/`（FunASR GitHub Release `v1.4.29` 的 `funasr-llamacpp-macos-arm64.tar.gz`，归档 SHA-256 与发布 `SHA256SUMS` 一致）。
- 固定权重：`~/WatchAgent-tools/models/funasr-gguf/`；Nano 使用 `funasr-encoder-f16.gguf` + `qwen3-0.6b-q8_0.gguf`，Paraformer 使用 `paraformer-q8.gguf`，两者都加 `fsmn-vad.gguf`。revision、文件 SHA-256 与许可见[第三方模型记录](../third_party/models.md)。
- 同样本运行（输入为手表 AAC 或已有 WAV，输出含原始转写，写在受控目录；脚本拒绝写入仓库和覆盖已有目录）：

```bash
python3 scripts/m1_5_asr_run.py "$WATCHAGENT_PRIVATE_DIR"/media/<样本目录>/*.aac \
  --runtime-dir ~/WatchAgent-tools/runtime/funasr-llamacpp-v1.4.29 \
  --models-dir ~/WatchAgent-tools/models/funasr-gguf \
  --out "$WATCHAGENT_PRIVATE_DIR"/evidence/<运行编号>/
```

- 每个样本先由 `ffmpeg` 解码为 16 kHz 单声道 16-bit WAV，再依次运行 Nano 与 Paraformer（v1.4.29 命令行没有线程或 batch 参数，线程条件见[第三方模型记录](../third_party/models.md)）。用 PATH 中的 BSD `time -l`（本机为 `/usr/bin/time`）记录墙钟耗时、峰值 RSS 与 swaps；解码失败、引擎非零退出、空输出或测量解析失败都写入 `summary.json` 并让命令退出非零。输出目录与私有文件权限分别为 0700/0600；被强杀时系统临时目录可能残留临时 WAV。长段退化对照时加 `--vad-maxseg-ms 15000`（传给两个引擎并记入 `summary.json`；默认不传，使用运行时默认 30 s）。脚本测试：`python3 -m unittest tests.test_m1_5_asr_run -v`。
- 只处理本机小样本，不进入正式后端或生产链路；真人样本与转写只留受控目录。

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

同一改动、依赖和环境下复用已有结果。修复后只重跑失败项和受影响的回归项。条件变化、证据缺失或故障无法定位时扩大范围。

| 改动 | 本地最小验证 |
|---|---|
| 文档 | 核对事实和失效引用，运行 `python3 scripts/check_docs.py`。无需重测检查器 |
| 脚本、测试、固定稿 | 运行对应测试文件，例如 `python3 -m unittest discover -s tests -p 'test_workflow.py'`，覆盖错误路径 |
| 单端界面 | 只构建受影响端，如 `./gradlew :wear:assembleDebug`，检查正常、空或失败态 |
| 共享契约、构建链或高风险路径 | 验证全部受影响端、兼容性、故障与恢复，保留完整独立审查 |
| M1 上游补丁 | 在固定上游构建和复现目标故障，候选版本收敛后按 Benchmark A 真机验收。主仓库空工程无法验证补丁 |

### C. 独立审阅

按[开发策略的风险分级](05-development-strategy.md#linus审阅)选择自查或独立审阅。需要独立审阅时一次提交功能累计改动、调用方、契约和测试证据，阻断项关闭后仅复审受影响范围。

### D. 交付与回滚

- 交付说明列出修改范围、用户可观察结果、已运行测试及结果、未验证项、迁移/兼容影响和回滚方式。
- 协议或数据库变化要写兼容区间与升级顺序；旧端无法读取新格式时保留待传文件，不得清理。
- 更新所有受影响的规范文档，交付、暂停交接或阶段结论变化时集中更新[进展页](06-progress.md)。被替代的旧实现与说明要移除，不并存两套事实。
- 发布时保存应用/后端 commit、协议与 schema 版本、模型与 prompt 配置、测试集和报告编号。个人原型尚未到发布阶段。

## 4. 分支、提交与 PR

默认只在本地工作。同一大功能可有多次本地提交，以下两种情况才允许向 GitHub 同步。

- **大功能交付**。预先约定的用户场景完整可用，如「手表断连后恢复传输并在手机确认入队」。累计改动已满足完成标准，相关验收与审阅通过，集中推送一次。单个组件、测试通过、文档更新或小修复不构成触发条件。
- **用户明确要求同步**。包括「暂停并同步」。仅说暂停、会话结束、旧记录或自动检查均不触发。未完成工作只推送到工作分支，保留待测和阻塞项，不自动合并。

先核对当前分支、origin 地址、待推全部提交及其内容，排除隐私材料和无关改动。脱离分支的工作树先建立具名工作分支。按实际原因只执行下列一条，不全局导出变量，不使用绕过选项。创建 PR 或合并另按用户指示执行。

```bash
WATCHAGENT_SYNC=module git push -u origin "$(git branch --show-current)"
WATCHAGENT_SYNC=manual git push -u origin "$(git branch --show-current)"
```

本地 [pre-push](../.githooks/pre-push) 检查声明、同名当前分支和快进关系。它不能判断业务完成度或用户授权，也不覆盖 GitHub API。新克隆在仓库根目录安装一次，共享同一 Git 目录的工作树共用。若已有钩子或自定义 hooksPath，先核对并整合，避免覆盖。

```bash
if ! git config --get core.hooksPath && test ! -e .git/hooks/pre-push; then
  install -m 755 .githooks/pre-push .git/hooks/pre-push
fi
```

更新时核对安装副本后再替换。回滚时仅移走与本项目副本一致的已安装钩子，恢复原有配置，撤销对应流程文件改动。推送失败保留本地提交，检查分支与远端差异，禁止强推。

CI 在 PR、main 推送和手动触发时做文件名、文档与 Python 测试检查。单端改动只构建该端，文档和独立工具改动跳过 APK。共享文件、未知范围、缺失基线或手动触发构建两端。普通工作分支推送不开第二轮 CI。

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
- 公共 CI 只运行基础检查与按需 debug 构建，不持有签名材料或凭据。`.gitignore` 与 CI 文件名检查只是第一层保护；提交前仍要人工检查内容，经审核的合成样例需显式加入（`git add -f`）。

## 5. 实验和真机证据

- 真机结论记录设备型号、OS build、应用 commit、上游版本、测试条件、实际链路和报告编号。
- 模型实验另记权重 revision、参数、线程/量化、语料切分、归一化脚本、计时边界、耗时、内存和失败分母。
- 原始私人材料留在受控目录；仓库只放审核后的脱敏汇总、合成样例和受控报告编号。
- 原版上游与本地补丁的结果分开记录。模拟器结果、作者宣传和其他设备结果不能写成 Watch7/小米实测通过。
- 实验失败时保留结果并回到对应阶段，不通过修改口径追认成功。详见 [Benchmark](03-benchmark.md)。

## 6. 文档维护

文档导航和事实权威见[文档中心](README.md)。日常只把状态写进[进展页](06-progress.md)，不另建互相竞争的周报或 TODO 文件。若使用外部周报，引用本页的任务 ID 和证据编号。

交付时按影响范围核对：

- README 的当前状态和文档入口是否仍准确；
- 文档链接已检查，检查器变化时已跑对应测试；
- 当前里程碑、PRD、架构、ADR 和 Benchmark 是否一致；
- 已建立的工程命令是否已补入本文；
- 完成事项是否有证据，待办是否仍是真正下一步；
- 是否误把目标、计划、模拟结果或部分样本写成全面通过。
