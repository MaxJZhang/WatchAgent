# ADR-0002：以 TalkToTheHand 为采集二开底座

日期：2026-12-02｜状态：Proposed，M1 通过后才能 Accepted

## 背景

候选项目都很新，没有目标国行设备组合的稳定证据。需要在完整功能与可审查、可改造范围之间取舍。

## 决定

固定 TalkToTheHand commit，先验证原版，再按时间分段并补 SHA-256、幂等 ACK 和上传队列。watch-ai-recorder 只作校验、接口和功能参考；ClawHark 只作长录/表盘参考。

## 备选

watch-ai-recorder 功能更全，但双麦、手机后台麦克风和后端管线超出首版；ClawHark 依赖 Drive 且主要测试 Pixel；Day Recorder 无许可证。

## 影响与验证

不继承现成日报和人物后端，需要自行实现。M1 若发现采集底座存在难以修复的问题，可用同一 benchmark 比较 watch-ai-recorder 并新增替代 ADR。
