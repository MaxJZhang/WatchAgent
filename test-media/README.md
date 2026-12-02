# 本地合成测试媒体

- `generated/` 由 [scripts/generate_synthetic_audio.sh](../scripts/generate_synthetic_audio.sh) 生成，已被 Git 忽略，不入库。
- 内容来自 [tests/fixtures/synthetic-script.txt](../tests/fixtures/synthetic-script.txt)，全部为虚构、非敏感材料。
- 与私有材料根目录 `$WATCHAGENT_PRIVATE_DIR` 分开；真实录音、逐字稿和声纹不得放在这里。
- 重新生成：`scripts/generate_synthetic_audio.sh`，默认生成 2100 秒（35 分钟）的 AAC/ADTS；脚本会打印固定稿 SHA-256 和实际时长。
- 故障报告记录固定稿 SHA-256、实际时长和生成参数，不把音频或原始日志提交到仓库。
