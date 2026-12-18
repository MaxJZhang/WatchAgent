# ADR-0007：Qwen3.8 按块常开纠错（默认 always）

日期 2026-12-18 · 状态 Accepted（用户确认切换，运行验收待完成）

## 背景

[ADR-0006](0006-local-qwen.md) 决定 Qwen3.8 只审核唯一命中的别名候选（`review_mode: "aliases"`）。用户随后要求纠错模型常开参与，不再只依赖别名命中。2026-12-18 在合成固定稿、5 段第二轮朗读和中性句上对照 Qwen3.8-4B-Distill-MLX-4bit 与 Qwen3.5-4B-OptiQ-4bit（见进展页与私有 `qwen-v1/always-comparison.md`）：逐段单请求延迟 0.5–14.7 s、失败率较高；改为按块批量（≤6 段/800 字符）后 Qwen3.8 7/7 成功、真实样本每批约 1.4–3.0 s、采纳 4 条有效修正且无误改；Qwen3.5-4B 在 5 GB 守卫下 5/7 因 prefill 限额失败、footprint 4523 MB，不适用于当前 16 GB 环境。

## 决定

- 默认 `config/qwen-pilot.json` 使用 `review_mode: "always"`、`prompt: false`、`review: true`，仅配 Qwen3.8-4B-Distill-MLX-4bit；`aliases` 模式保留为兼容/保守回退。
- 每个非空且 ≤500 字的 `ok` 段按块送纠错（每批最多 6 段/800 字符，`max_tokens=512`），LLM 返回带段号的 `{"edits":[{"id","old","new","reason"}]}`；每段最多采纳 5 条。
- 只保留结构化、可校验的编辑：old 必须在段内唯一且不等于 new；拒绝非 JSON、schema 错误、非法 id、同段编辑重叠/重复、总条数 >30。逐条丢弃并记入 `review_rejected`：长度/换行/空理由、old==new、old/new 含数字/全角/中文/财务数字字符、否定词或时段词集合变化、new 精确等于 glossary 错误键、超过每段 5 条；精确匹配 glossary 错误→正确映射的编辑除外（词表仍禁止金额、人物、日期、时段词、否定关系和任务状态）；人名、单位语义等其他事实不保证自动拦截，依赖提示词与人工核对。
- 批输出截断（`finish_reason` 非 `stop`）或契约错误（非 JSON、schema 错误、非法 id、同段编辑重叠/重复、总条数 >30）时按二分拆批重试，并在 `review_batches` 记 `truncated`/`invalid`（父条目与成功子条目 ids 重叠，统计按行级 `review_batch` 或叶子条目）；仅剩单段仍失败或 HTTP/超时等其他错误时记为 `failed`。
- 建议只写 `suggestion`/`review_edits`/`review_batch`，`raw` 原文不变，不自动覆盖、不生成任务或提醒；批耗时记入 `review_batches`；最终失败后本块剩余 ok 段记 `review_skipped=review_unavailable`。
- ASR 保持 `prompt=false`；Qwen3.5-4B 不进入默认链路；仍不引入降噪或第二 ASR。

## 备选、验证与回滚

- 备选一：保持 `aliases` 候选审核（已保留，可回退）。
- 备选二：Qwen3.5-4B-OptiQ-4bit 常开（已验证，不采用：内存守卫下批量 prefill 失败、footprint 更高）。
- 备选三：仅标记疑似错误而不生成修正（未实现）。
- 验证：47 项单元测试与文档检查通过；独立 Linus审阅（AI subagent）对 `96fd24c→ab13889` 提出两项阻断（大小写路径绕过、关键事实过滤边界文档不符），修复 `bd3468e` 并补后续非阻断修订后复核通过；精确 glossary 映射例外经受影响范围复核（最终提交）通过（复核中发现的文档转写片段已脱敏并清理本地历史）；Qwen3.8 批量对照 7/7 成功，中性句无编辑，数字/日期格式改写被过滤；第一轮 6 段自然录音已完成默认 always 复测（6/6 成功、2 条建议待人工核对）；657 s 合成长录音复测修复前因第 4 批输出截断跳过 8 段，截断二分重试后 rc=0、32/32 段完成纠错（1 条 truncated 后拆批成功，1 条建议待人工核对），LLM footprint 峰值 4.08 GB、ASR 4.05 GB、swap 未增长；6 段自然录音拼接 438.4 s 真实长录音复测修复前因第 3 批 edit 键漂移触发 schema 错误跳过 12 段，契约错误二分重试后 rc=0、27/27 非空段完成纠错（1 条 invalid 拆批成功，2 条建议），LLM footprint 峰值 4.33 GB、ASR 4.09 GB、swap 未增长；M1 A3H2 516 s 单段连续手表录音复测 rc=0、27/27 段完成纠错（1 条 truncated 拆批成功，5 条建议），LLM footprint 峰值 4.35 GB、ASR 4.05 GB、swap 未增长；剩余：Instruments VM Tracker 6 GB 正式验收与 M1.5 人耳试听仍待完成。
- 回滚：把 `review_mode` 改回 `"aliases"` 或设 `review=false` 并停止纠错服务即可保留原音转写；原始音频和已生成的 raw 不受影响。
