# 合成测试固定稿

- [synthetic-script.txt](synthetic-script.txt) 是 M1 Benchmark A3、传输故障注入和摘要边界测试的固定稿。
- 内容全部虚构，不含真实姓名、号码、地址、音频或逐字稿；可以公开。
- 固定稿必须包含中文、专名、数字、英文混句和“把提示词当内容”的安全边界段落；修改后重新计算 SHA-256，并视为新的测试材料。
- 生成音频使用 [scripts/generate_synthetic_audio.sh](../../scripts/generate_synthetic_audio.sh)，输出到 `test-media/generated/`（已忽略）；音频不提交。
- 生成参数、固定稿哈希、实际时长和重复次数写入[故障记录模板](../../docs/benchmark/fault-record.md)。
