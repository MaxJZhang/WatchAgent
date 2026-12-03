# 文档检查器模块审阅记录

日期：2026-12-02 · 模块：本地 Markdown 链接与标题锚点检查器 · 状态：通过

## 范围与版本

- 基线：无既有实现；当前目录不是 Git 仓库。
- 被审文件：`scripts/check_docs.py`、`tests/test_check_docs.py`。
- 审阅者：Linus审阅 · AI subagent（记录标识 `docs-checker-review-2026-12-02`）。
- 已知边界：只检查行内 Markdown 链接，不解析引用式链接；文档启用该语法前须扩展解析器。
- 首轮版本 SHA-256：脚本 `b6020d2b109c8d6c5f0b0c969f1690631ff249d49b8e61ef5b34aecb29ca8a98`；测试 `f9489c1ab011976c34430c534b269a5b9fe3a625e2e024854cf345544a803893`。
- 复审版本 SHA-256：脚本 `b65c46900a725ff62516b39507266dd758c2c4ef187bc31b4e7ea610cf888e49`；测试 `50ceb1ebcdc05e47f5aeb1632006d2fa55352995510c1d954a1849bd2a492ce4`。

## 首轮独立审阅与修复

结论为“需修复”。审阅者在临时目录独立复现问题，未修改仓库文件。

| 发现 | 影响 | 修复与回归证据 |
|---|---|---|
| 围栏代码被当作正文 | 示例链接误报；伪标题让坏锚点漏报，并占用重复标题后缀 | 标题和链接提取共用保留换行的围栏屏蔽；测试覆盖伪链接、伪标题及后缀 |
| 合法标题形式漏识别 | 前导空格、闭合 `#` 和 Setext 标题的真实锚点被误报 | 改为逐行标题迭代；测试覆盖三种形式及闭合井号重复标题 |
| 括号文件名被截断 | 合法文件被报成另一个不存在的路径 | 用平衡括号扫描替代链接正则；测试覆盖普通括号、转义右括号和 title |
| 畸形路径中止扫描 | `%00` 触发异常，丢失整批结果和源位置 | 捕获路径 `OSError`/`ValueError` 并继续；测试断言定位及原始目标 |
| CLI 失败契约无测试 | 退出码或 stderr 退化时原测试仍可能通过 | mock 错误结果，断言 `main() == 1`、stdout 为空且 stderr 含定位与 FAILED |

新增用例在旧实现上复现为 3 组断言失败和 1 个异常，证明测试能识别首轮缺陷。

## 最终实现者自测

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

结果：9 项测试通过，覆盖中文及重复标题、合法标题形式、代码围栏、括号与空格路径、外部 URL、仓库边界、缺失文件与错误锚点、非法路径和 CLI 失败语义。

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/check_docs.py
```

结果：23 个 Markdown 文件通过本地链接和标题锚点检查。自测不是模块审阅通过依据。

## 独立复审

- 复审对象：上述复审版本哈希对应的最终文件；主开发方在收到结论后再次核对哈希一致。
- 首轮发现关闭情况：5 项全部关闭。原审阅者重放原反例，并补测反引号/波浪号围栏、重复标题、quoted/parenthesized title、尖括号路径、非法路径后继续汇总和真实 CLI 失败入口。
- 回归结果：9/9 测试通过且无跳过；23 个 Markdown 文件检查通过、退出码 0；编码路径与锚点、查询参数、转义 `#`、仓库越界及 symlink 越界均符合契约。
- 新增发现与阻断项：无。审阅者未发现可删除而不损失已验证行为的投机抽象。
- 未验证项：不保证完整 CommonMark 或 GitHub 冷门 slug 规则一致；引用式链接、autolink、非 UTF-8、Windows 路径和权限错误不在本次验收范围。CI 尚未启用，外部 URL 不联网检查。
- 结论：**通过**。通过范围仅限上述哈希版本及已列验证范围；后续触及解析或路径契约的改动须复审受影响范围。

## 2026-12-03 增补审阅：嵌套 checkout 误扫修复

- 基线：`e1e82d0`；被审版本：该基线上的未提交工作树，`git diff` SHA-256 `1325ecd0f591382ba405dc61a7b73841819fbd98608fba61c77975694c6fa45b`；提交后以该提交为最终锚点。
- 审阅者：Linus审阅 · AI subagent（独立只读子代理）；结论：**通过**，无阻断项。
- 范围：`scripts/check_docs.py`、`tests/test_check_docs.py`、`docs/07-development-guide.md` 依赖清单、`docs/06-progress.md` 状态记录。

**问题与修复。** `rglob("*.md")` 会进入 `.claude/worktrees/<name>` 这类嵌套 checkout；本地一次运行扫描了 57 个文件，其中 29 个属于另一个 worktree，而 CI 与全新克隆只看到 28 个。嵌套 checkout 的坏链接可能误报外层仓库，外层计数也不能代表仓库真实文档集。新增 `markdown_documents()`：排除 `.git` 内部路径，以及任意祖先目录含 `.git` 文件或目录的路径；`find_errors()` 与 CLI 计数共用该入口。新增测试用嵌套 `.git` 文件及坏链接，断言外层检查不受影响。

**证据。** `python3 -B scripts/check_docs.py` 通过并报告 28 个 Markdown；`python3 -m unittest discover -s tests -v` 11/11 通过；实际扫描集合与 `git ls-files '*.md'` 的 28 个文件完全相等；以嵌套 worktree 自身为扫描根仍返回 29 个文件，证明仓库根自己的 `.git` 不会导致整仓跳过。双端 `debugRuntimeClasspath` 解析版本与依赖清单一致，抽查缓存 POM 均声明 Apache-2.0。

**非阻断项。** 进展页当前快照仍写 10 项测试；审阅后已改为 11 项，属文档修正，未改代码。

**未验证项。** 远程 CI、真机、完整 APK 构建和 symlink 样例未由审阅者执行；许可核对仅限 POM 声明，不是法律审计。后续触及扫描范围或路径契约的改动须复审受影响范围。
