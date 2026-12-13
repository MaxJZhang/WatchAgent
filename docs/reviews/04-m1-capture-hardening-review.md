# M1 采集加固候选 · Linus审阅

- 审阅者：Linus审阅 · AI subagent（独立只读子代理，general-purpose），按[开发策略](../05-development-strategy.md#linus审阅)执行
- 模块：M1 上游补丁 `9cb6892`…`c20f7cf`（基线 `920b1f1`，已测补丁 `4eeecc8`）
- 审阅日期：2026-12-13
- 首轮结论：**需修复**（1 阻断、1 重要、若干次要）
- 最终结论：**阻断与重要项全部关闭；无剩余阻断/重要项**；次要项已修或接受
- 验证边界：仅静态审查与双端构建。未装机，未注入关闭失败、短读、对端停止读取、进程冻结、重复 ACK，也未验证掉电后目录持久化与两个开机广播的时序。

## 1. 审阅范围

- 阅读 `git diff 920b1f1..c20f7cf` 及调用链：手机 `VoiceRecordingListenerService`、`MainActivity`、manifest；手表 `FileTransferManager`、`RecordingGuardian`、`BootReceiver`、`TransferAckListenerService`、`VoiceRecorder`、`VoiceRecorderService`、`SessionLock`、`RecorderConfig`、`ConfigListenerService`。
- 核对 channel path 与 manifest `pathPrefix`、旧路径兼容、ACK 删除路径、WorkManager 复制超时、音频焦点与重启恢复。
- 本记录只覆盖代码审查；A3 真机结论仍以[进展页](../06-progress.md#4-当前待办m15)为准。

## 2. 阻断项与处理

### 2.1 活跃录音文件可被恢复后 ACK 删除

- **位置**：`RecordingGuardian.kt` 的应用内启动路径、`FileTransferManager.kt` 的周期恢复、`TransferAckListenerService.kt` 的 ACK 删除。
- **触发**：录音进行中打开应用或应用设置，`handleStartup(false)` 看到会话锁即把正在写入的 `_temp` 改名为 `_recovered` 并排队传输；暂停中的文件不会再增长，复制字节数与期望长度一致，手机 ACK，手表按文件名删除；录音器仍持有 fd，后续音频写入已取消链接的 inode，最终改名失败，尾段丢失。
- **修复**：会话锁每 30 s 心跳；仅当心跳超过 120 s 且 `:recorder` 进程不存在时才恢复；应用内启动等待活跃会话结束；周期检查跳过活跃会话文件；ACK 删除拒绝活跃会话文件（含 `_recovered` 归一化比较）；恢复函数内再次确认。
- **复审**：关闭。残余为“进程冻结且心跳停止”的旧失败模式，已由进程存活检查覆盖；进程列表不可用时保守等待。

## 3. 重要项与处理

| 项 | 位置 | 处理 | 复审 |
|---|---|---|---|
| ACK 前未持久化目录项 | 手机接收服务 | `Files.move` 后用 `Os.fsync` 同步目录，失败不回 ACK | 关闭 |
| `BOOT_COMPLETED` 在 `LOCKED_BOOT_COMPLETED` 已开录后再次强制恢复 | `RecordingGuardian` 启动分支 | 会话锁记录 `elapsedRealtime`，仅锁早于本次开机或心跳停止才恢复；活跃会话直接跳过 | 关闭 |
| 冻结超过 120 s 的 `:recorder` 被当作死亡 | 恢复与等待条件 | 用 `ActivityManager.runningAppProcesses` 判断 `:recorder` 是否仍存在；未知时视为存活 | 关闭 |
| 引擎异常停止后 `isRecording` 常真、会话锁不释放 | `VoiceRecorderService` 监控循环 | `stopRequested` 区分用户停止；异常结束 join 录音任务、封装分段、上报停止、解锁并 5 s 后重启 | 关闭 |

## 4. 次要项

- **已修**：异常收尾未 join 录音任务，可能让传输快照落在最终 flush 之前。
- **接受**：pre-unlock 存储不可用时约 5–6 s 重启一次直至解锁；复制持续 ≥120 s 会无限重试但保留源文件；旧手表音频因无长度段被显式拒绝（双端必须同版本）；遥测 ACK 会丢失快照后追加行（遥测默认关闭）；ACK 守卫仍以心跳为准，但被进程与恢复门屏蔽。

## 4.1 2026-12-13 追加审查（传输与 FGS 修复）

- 范围：`c20f7cf..1a86380`（移除传输网络约束、线性 15 s 退避；捕获 microphone FGS `SecurityException`、发“点击恢复”通知），以及 `aa516a6` 的复审修复。
- 结论：两处原始问题均已修复；新发现 catch 内 `RemoteLogger` 在锁定启动时可能因 `filesDir` 不可用再次抛异常，且手表未运行时申请 `POST_NOTIFICATIONS` 导致通知可能不显示。`aa516a6` 已用 `runCatching` 包裹日志、`stopSelf(startId)` 并补上通知权限申请。
- 残余：telemetry 的 `REPLACE` 策略会在每次分段时重置其退避；`ForegroundServiceStartNotAllowedException` 由 Guardian 调用侧的通用捕获回退；均未真机验证。

## 5. 未验证项

- 真机注入关闭失败、短读、对端停止读取、0 B、重复 ACK、进程冻结与异常引擎结束。
- `ChannelClient.close()` 能否解除阻塞写入；复制看门狗的实际效果。
- 掉电后目录项持久化。
- 两个开机广播的实际到达顺序与间隔。
- 私有目录取证 `run-as` 路径与卸载删除风险。

以上未验证项通过前，候选补丁只用于合成材料；真实采样仍受 M1 与 [ADR-0005](../adr/0005-chunk-replica-model.md) 约束。
