# Watch7 中英转写部署与验收

2026-12-18 · [ADR-0006](../adr/0006-local-qwen.md) · [配置](../../config/qwen-pilot.json) · [单段验证脚本](../../scripts/qwen_pilot.py)

目标机器为 M1 16 GB。一个 worker 先做整块 ASR，再按块批量审核纠错（默认 `always`）。两个 oMLX 进程分开计量，6 GB 只约束纠错进程。此处是可重复的 M1.5 验证流程，尚未接入正式入库、人物或日报。原始记录始终有效，建议稿需要审核。

## 1. 固定依赖

使用 macOS 27 arm64、Python 3.11、uv、Git、ffmpeg、curl、jq、shasum。以下命令在仓库根目录的同一个 zsh 会话分节运行，任何安装或校验失败应停止。所有下载仅限公开工具与权重。工具放在仓库外，全程避免输出私有文本、开启 shell 跟踪或配置外部推理回退。

| 组件 | 选择与核验 |
|---|---|
| [oMLX v0.8.5](https://github.com/jundot/omlx/releases/tag/v0.8.5) | commit 318f6c65e1ba74772233e67b0c0e1b094f5ba96c，Apache-2.0。独立 CLI 环境，保留旧桌面和 Homebrew 安装。该版本[音频路由](https://github.com/jundot/omlx/blob/v0.8.5/omlx/api/audio_routes.py)转交 prompt，0.4.0 不转交 |
| [Silero VAD v6.3](https://github.com/snakers4/silero-vad/tree/63d4a2a7bfce8cd9bb39ed8fa0afcb5236d73e01) | MIT，ONNX CPU 单线程，独立校验权重。仅在 iMac 检测，手表不裁剪音频 |
| [Qwen3-ASR MLX](https://huggingface.co/mlx-community/Qwen3-ASR-1.7B-8bit/tree/a8379a2e2f9e313c9292cdf1af4055ab56d50d55) | 8bit，约 2.47 GB。[上游模型](https://huggingface.co/Qwen/Qwen3-ASR-1.7B)与转换卡均声明 Apache-2.0 |
| [Qwen3.8-4B-Distill MLX](https://huggingface.co/RolanDorisTech/Qwen3.8-4B-Distill-MLX-4bit/tree/cf55f7bbf47c3bef9aa725ba6d5cfd274caa858c) | 约 2.51 GB，RolanDorisTech 混合位宽量化。[empero-ai 蒸馏模型](https://huggingface.co/empero-ai/Qwen3.8-4B-Distill)基于 Qwen3.5-4B，使用 Qwen3.8 教师。量化卡与蒸馏卡声明 Apache-2.0，两仓均无独立 LICENSE；基础 Qwen3.5-4B 为 Apache-2.0，教师 Qwen3.8-2.4T-A95B 为 [Qwen3.8-Max License](../../third_party/licenses/Qwen3.8-Max.txt)（允许衍生，保留声明，大商业阈值见全文）。仅本机评估，分发前复核许可链 |

安装示例使用独立目录，首次运行需联网。下列命令不替换现有环境。安装前确认路径是新建的专用目录，后续复用同版本锁文件。

```zsh
umask 077
export WATCHAGENT_PRIVATE_DIR="${WATCHAGENT_PRIVATE_DIR:-$HOME/WatchAgent-private}"
export WA="$WATCHAGENT_PRIVATE_DIR/qwen-v1"
mkdir -p "$WA"/{asr/models,llm/models} "$WATCHAGENT_PRIVATE_DIR/evidence"
cp -n config/qwen-pilot.json "$WA/pilot.json"
uv venv --python 3.11 "$WA/client"
uv pip install --python "$WA/client/bin/python" numpy==2.2.6 onnxruntime==1.23.2
uv venv --python 3.11 "$WA/server"
uv pip install --python "$WA/server/bin/python" \
  'omlx[audio] @ git+https://github.com/jundot/omlx.git@318f6c65e1ba74772233e67b0c0e1b094f5ba96c'
"$WA/server/bin/omlx" serve --help
for env in client server; do
  uv pip freeze --python "$WA/$env/bin/python" > "$WA/$env.lock"
done
ffmpeg -version | head -1 > "$WA/ffmpeg-version.txt"
```

不要用系统 PATH 中的旧 omlx。若源码构建缺工具，先检查 Xcode Command Line Tools、Python 版本及 Git 连接。服务依赖的实际解析结果以本机 lock 为准；本机 lock 记录了私有本地源码路径（因 GitHub git 拉取不稳定改用同 commit 源码/tarball），不能直接移植到干净环境；干净环境按上面的 git URL 重装并重新生成锁文件。未验证的环境不能直接处理私有材料。

## 2. 下载和验证

首次下载约 5 GB，不执行模型仓库脚本。已有 ASR 目录可先复制到同名子目录，再用下面的命令核验。若发现权重校验失败，隔离该目录并重新下载，禁止继续加载。每个版本用新目录。

```zsh
(
  set -e
  curl -fLsS --retry 3 https://raw.githubusercontent.com/snakers4/silero-vad/63d4a2a7bfce8cd9bb39ed8fa0afcb5236d73e01/src/silero_vad/data/silero_vad.onnx -o "$WA/vad.onnx"
  cd "$WA"
  echo "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31  vad.onnx" | shasum -a 256 -c -
  for role in asr llm; do
    name=$(jq -er ".$role" pilot.json)
    rev=$(jq -er ".${role}_revision" pilot.json)
    if [[ "$role" == asr ]]; then
      owner=mlx-community
      digest=bf304b009cc7eca79283056f787b44c952d24ac22cec787b39732bba3c23c13c
      extra=(chat_template.json merges.txt model.safetensors.index.json preprocessor_config.json vocab.json)
    else
      owner=RolanDorisTech
      digest=e85e19d5f88637ac0d7ea779d425c4b2d734a222078440f30f72c78db67fddcb
      extra=(chat_template.jinja tokenizer.json)
    fi
    dir="$role/models/$name"
    mkdir -p "$dir"
    for file in README.md config.json tokenizer_config.json generation_config.json model.safetensors "${extra[@]}"; do
      if [[ "$file" == model.safetensors && -f "$dir/$file" ]]; then continue; fi
      curl -fLsS --retry 3 "https://huggingface.co/$owner/$name/resolve/$rev/$file" -o "$dir/$file.part"
      mv "$dir/$file.part" "$dir/$file"
    done
    echo "$digest  $dir/model.safetensors" | shasum -a 256 -c -
    shasum -a 256 "$dir"/* > "$role.sha256"
  done
)
```

## 3. 启动与检查

只绑定回环，两个实例使用独立配置、日志和模型目录。若端口已占用，先换两个空闲端口并同步修改私有 pilot.json。密钥仅本次会话使用，重启两端时一起更新。不要把模型服务暴露到局域网。保留默认系统安全设置。

```zsh
export OMLX_API_KEY="$(openssl rand -hex 32)"
export HF_HUB_OFFLINE=1
export NO_PROXY=127.0.0.1,localhost
"$WA/server/bin/omlx" serve --base-path "$WA/asr" --model-dir "$WA/asr/models" \
  --host 127.0.0.1 --port 18421 >"$WA/asr.log" 2>&1 &
ASR_PID=$!
"$WA/server/bin/omlx" serve --base-path "$WA/llm" --model-dir "$WA/llm/models" \
  --host 127.0.0.1 --port 18422 --memory-guard-gb 5.0 >"$WA/llm.log" 2>&1 &
LLM_PID=$!
```

待两进程就绪后执行。两个端口分别应只发现一个目标模型。若 ID 不符，检查目录和加载类型，ASR 应识别为 STT，纠错应支持文本聊天。模型 ID 变更需同步私有配置。无认证的推理请求应被拒绝。遇到初始化联网请求，应补齐本地依赖后再离线复测。

```zsh
for port in 18421 18422; do
  print -r -- "Authorization: Bearer $OMLX_API_KEY" | \
    curl --noproxy '*' -fsS -H @- "http://127.0.0.1:$port/v1/models" | jq -er '.data[].id'
done
```

LLM 仅开一个请求，模型设置中将最大上下文限制到 4096（如该版本提供），禁用工具和额外推理。脚本会传 `chat_template_kwargs.enable_thinking=false`、`temperature=0`；`aliases` 模式 `max_tokens=96`，默认 `always` 批量模式 `max_tokens=512`。不要将模型输出交给 shell。先独立验证纠错格式，在仓库根目录执行：

```zsh
"$WA/client/bin/python" - "$WA/pilot.json" <<'PY'
import json, sys
from scripts.qwen_pilot import review_batch
cfg = json.load(open(sys.argv[1]))
out = review_batch([(0, "", "用 Fast API 开发接口")], cfg)
print("术语命中" if out[0][0] == "用 FastAPI 开发接口" else "保留原文，需检查提示与模板")
PY
```

## 4. 单块试跑

在仓库外私有目录放置本次授权的本地音频。先用合成语音验证，不向公网传音频。脚本只接收受控目录中的本地常规音频文件，最大 128 MiB、解码时长 900 秒。长录使用既有 chunk 边界，禁止直接截断源文件。

```zsh
say -o "$WA/smoke.aiff" 'We use Fast API for local speech recognition.'
"$WA/client/bin/python" scripts/qwen_pilot.py --vad "$WA/vad.onnx" \
  --config "$WA/pilot.json" --audio "$WA/smoke.aiff" --vad-only
"$WA/client/bin/python" scripts/qwen_pilot.py --vad "$WA/vad.onnx" \
  --config "$WA/pilot.json" --audio "$WA/smoke.aiff"
```

每次创建独立的 evidence/qwen-随机值.json，终端只显示文件名和段数。报告包括输入与脚本哈希、配置声明的版本、样本区间、原文、可选建议、每段 `asr_s`、`review_batches` 批耗时与总 RTF（没有单独的解码/VAD 分项）。模型版本由安装清单核对，API 不证明实际加载的权重。报告、缓存、术语表均按私人材料保护。无声时 segments 为空，ASR 返回空文本时标记 empty_review。退出 2 表示有请求失败，报告保留已成功的结果。解码退出非零、空/超长或摘要校验失败立即停止；ffmpeg 警告（例如手表 AAC 尾部不完整包）写入报告 `decode_warnings`，不静默丢弃。VAD-only 的 RTF 不计入 ASR。

## 5. 调优顺序

1. 解码 16 kHz 单声道，VAD 每帧 32 ms。起点阈值 0.35（2026-12-18 第二轮摩擦样本漏段复测：0.50→0.35 使样本 2/3/4 VAD CER 27.5→24.8%、22.8→16.5%、12.6→8.6%，样本 1/5 不变，合成与中性音频分段不变）、停顿 480 ms、保护 240 ms。相距约 2 秒内的小段在上限内合并。超过 24 秒优先在末四分之一低语音概率处切开，保留短插话，区间采用左闭右开，除以 16000 得原媒体相对秒数。只支持段级定位。远讲漏检可对照更低阈值（如 0.25），误触发多再试 0.50，边界漏字再增加保护。纯噪声仍需人工核验。
2. Qwen3-ASR 原音单次识别，自动语种，384 个输出 token。0.4.0 上原音快测的 RTF 不等于本链路结果。长句疑似截断、异常重复或外语插入时，单独用 12–15 秒上限且关闭 prompt 复测，对照原音；脚本不自动覆盖。已有降噪 A/B 出现退化，默认不接增强模型；2026-12-18 第二轮 5 段 A/B 中 hp120/afftdn/DeepFilterNet3/MossFormer2 SE 48K/FRCRN SE 16K/VoiceIsolator v1 无单一全面提升，样本 2/4 多方案退化，不设为默认；VoiceIsolator 主观听感较好但 ASR 组合微平均不及原音+VAD 0.35，且 MPS 约 37–47 s/30 s，仅保留为回放增强候选。
3. 修改私有 aliases，键是已确认的错误写法，值是目标术语。每个场景单独配置，只给 5–12 个相关术语，最多 16 个目标、24 个别名。禁止把金额、人物、日期、时段词、否定关系和任务状态写入词表。prompt 只传目标词。测试中加入未说出的相似词，统计诱导误插。无关场景用空对象。2026-12-18 第二轮朗读对照发现 Qwen3-ASR prompt 在噪声/列表语境会泄漏术语列表并诱导替换，`config/qwen-pilot.json` 默认 `prompt=false`；恢复 prompt 前需修复并复测。
4. 仅原文唯一命中某一别名时送纠错。前文只给上一段末 120 字，当前段上限 500 字。LLM 只能返回候选编号，重叠、越界、非 JSON、超时、截断均丢弃建议。第一次纠错失败后本块剩余段跳过纠错。没有命中时不发请求。suggestion 仅供核对，不能自动覆盖 raw 或生成提醒。该限制会漏掉词表外的错误，人工确认后再扩词表。
   - 常开模式（`review_mode: "always"` 且 `review: true`）：每个非空且 ≤500 字的 ok 段都送纠错；按块批量调用（每批最多 6 段或 800 字符，`max_tokens=512`），输入含 `glossary` 和 `segments: [{id,previous,current}]`，LLM 返回 `{"edits":[{"id","old","new","reason"}]}`。逐条丢弃并记入 `review_rejected` 的编辑：old==new、长度超限、空理由/换行、旧串不唯一、old/new 含数字/全角/中文/财务数字字符、否定词或时段词集合变化、new 精确等于 glossary 错误键、超过每段 5 条；精确匹配 glossary 错误→正确映射的编辑除外（词表仍禁止金额、人物、日期、时段词、否定关系和任务状态）；人名、单位语义等其他事实不保证自动拦截，依赖提示词与人工核对。最终整批失败并记 `review_failed`、停止本块后续批的条件：单段仍失败，或 HTTP/超时等其他错误；批输出截断（`finish_reason` 非 `stop`）或契约错误（非 JSON、schema 错误、非法 id、同段编辑重叠/重复、总条数 >30）时先按二分拆批重试并在 `review_batches` 记 `truncated`/`invalid`，单段仍失败才记 `failed`。通过后只写 `suggestion`、`review_edits` 与 `review_batch`，原文不变；批耗时记入报告 `review_batches`；截断/契约错误重试时父 `truncated`/`invalid` 条目与成功子条目 ids 重叠，统计覆盖或耗时按行级 `review_batch` 或叶子条目，勿直接累加父条目。最终失败后本块剩余 ok 段记 `review_skipped=review_unavailable`，超长段记 `too_long`，空段记 `empty`，ASR 失败段记 `asr_failed`。默认 `review_mode: "always"`（2026-12-18 用户确认切换；仅配 Qwen3.8）；`"aliases"` 保留为兼容/保守模式。2026-12-18 批量改进后对照：Qwen3.8 批次 7/7 成功、真实样本每批约 1.4–3.0s、采纳 4 条有效修正且无误改；Qwen3.5-4B 批次 5/7 因 5GB 守卫 prefill 限额失败、footprint 4.5GB，不适合批量常开；常开仅配 Qwen3.8。
5. 同一授权输入分别试 `prompt=false/review=true`（默认）、`false/false`、`true/false`、`true/true`。分开统计 ASR、纠错调用率、纠错净收益（改对数减改错数）、关键词错率、漏词、英文 WER、中文 CER、重复和关键事实误改。若开提示造成误插，缩小词表或关闭提示。若纠错无净收益，关闭 review。M3b 用独立留出集按[门槛 C](../03-benchmark.md)验收，冷启动与热运行分列，匿名分离另计。

## 6. 6 GB 验收与回滚

只约束纠错服务及其子进程，ASR、VAD 单列。5.0 GiB 守卫约 5.37 GB，留给瞬时峰值约 0.63 GB。[oMLX 守卫](https://github.com/jundot/omlx/blob/v0.8.5/omlx/process_memory_enforcer.py)是进程监控，不能保证每次分配都被提前拦截。权重大小、RSS 或零 swap 均不能单独证明达标。未实测前只做受控验证。

- 在“活动监视器”查看纠错 PID 和子进程，使用 Instruments 的 VM Tracker / Metal 跟踪从冷加载、最长输入、连续请求到卸载的物理占用峰值，另记 RSS、系统内存压力和 swap 变化。统一内存不要重复相加。可用 `ps -o pid,ppid,rss,command -p "$LLM_PID"` 做瞬时辅助检查。发生 507、内存压力或峰值达到 6,000,000,000 字节都不放行；关闭 review，保留原文，不调高守卫。
- 401 检查同一会话密钥，404 核对 ID 和接口，超时先查私有日志及模型加载情况。若 ASR 出错，单独重跑失败材料，不能把失败当静音。若只需 ASR，私有配置设 review=false 并停止纠错服务。停止本会话启动的实例前核对 PID，再运行 `kill "$LLM_PID" "$ASR_PID"` 和 `unset OMLX_API_KEY`。恢复旧环境直接使用原有 M1.5 脚本，无需改写历史结果。
