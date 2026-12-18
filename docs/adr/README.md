# 架构决策记录

状态含义：Proposed（待用户确认）→ Accepted（已接受）→ Superseded（被新 ADR 替代）。Accepted 后发生实质变化时新增 ADR，不改写历史。

| ID | 决策 | 状态 |
|---|---|---|
| [0001](0001-native-clients.md) | 手机与手表使用原生 Kotlin/Compose | Accepted |
| [0002](0002-capture-foundation.md) | 以 TalkToTheHand 为采集二开底座 | Accepted（2026-12-13；条件：重启后一次可见交互） |
| [0003](0003-lightweight-backend.md) | iMac 使用 FastAPI + SQLite + 单 worker | Accepted |
| [0004](0004-cloud-role.md) | 腾讯云只承担轻量加密入口 | Accepted |
| [0005](0005-chunk-replica-model.md) | 音频副本使用不可变清单与每端状态 | Accepted |
| [0006](0006-local-qwen.md) | 本地 Qwen 转写与选择性术语纠错 | Accepted（运行验收待完成） |
| [0007](0007-qwen-always-review.md) | Qwen3.8 按块常开纠错（默认 always） | Accepted（用户确认切换，运行验收待完成） |

新 ADR 至少包含：背景、决定、备选、理由、影响、验证和回滚。
