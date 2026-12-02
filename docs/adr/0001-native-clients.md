# ADR-0001：手机与手表使用原生 Kotlin/Compose

日期：2026-12-02｜状态：Accepted

## 背景

核心风险在 microphone FGS、Wear Data Layer、后台队列、手表 UI 和本地提醒，而不是普通内容页面。

## 决定

Wear 与 Android 共用 Kotlin 工程和协议模型，分别使用 Wear Compose 与 Jetpack Compose。

## 备选与理由

Flutter 可复用 Omi UI，但核心设备能力仍需原生桥，增加一套语言与插件风险。全量跨端在普通 CRUD 上有优势，却不减少本项目最危险的工作。

## 影响与回滚

Omi 的 Flutter UI 只能参考交互，不能直接复制运行。若未来出现大型跨平台内容产品，再另评展示层；采集与提醒仍保留原生模块。
