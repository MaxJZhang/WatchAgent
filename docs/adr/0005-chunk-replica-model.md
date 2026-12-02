# ADR-0005：音频副本使用不可变清单与每端状态

日期：2026-12-02｜状态：Accepted

## 背景

v0.1 用一个全局传输状态机表示手表、手机、iMac 三端进度，`phone_received → pending_watch` 会抹掉“手机仍有有效副本”的事实；清理也无法成为跨设备原子动作。双视角审查建议拆分。

## 决定

用两类数据代替全局状态机：

- `chunk_manifest`：不可变幂等键 `device_id + session_id + chunk_index`、SHA-256、时长、采集参数。
- `chunk_replica`：每个设备各自的 `receiving / verified / stored / durably_stored / cleanup_pending / deleted / corrupt` 状态。

“已完整保存”由 iMac 副本的 `durably_stored` 推导；手表和手机副本各自确认清理。持久化顺序固定为临时文件写入并校验 → 文件 fsync → 原子 rename → 数据库事务提交 → 返回 `durably_stored`。

## 理由

用 manifest 表达“是什么”，用 replica 表达“各端现在有什么”，避免把三端事实压进一个状态，也避免传输状态与 ASR 处理状态重新混起来。

## 影响与验证

重复上传由唯一约束兜底，不依赖三端同时一致。需要在 rename 前、rename 后 DB 提交前、ACK 前三个崩溃窗口验证：不产生指向不存在文件的有效记录，孤儿文件可对账，重复上传幂等。个人原型不承诺物理断电零损失。
