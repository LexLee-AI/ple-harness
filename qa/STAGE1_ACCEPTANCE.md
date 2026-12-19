# Stage 1 验收清单（QA · v1.0 · 2026-12-20）

**用途**：lead 18:12Z 契约（#4 7872320014）+ 用户指示「Stage 1 官方要求做到满分」→ QA 把官方 5 项评分标准 + 4 道最低门槛做成逐条可打勾/可打回的验收清单。重写稿到达时，QA 按本文件逐条 ✅ / ⚠️ / ❌，结论发 #4。
**官方原文来源**：`kaggle.com/competitions/physical-engineerings-last-exam/overview/description`，QA 于 2026-12-20 02:2xZ 用抓取工具复核（ quotations 下为逐字原文）；最低门槛中 kit/License/artifacts 细则取自 assist 09:26Z #4 7836235921（其 12-18 核对竞赛页原文）。
**机械检查脚本**：`python3 qa/stage1_check.py <candidate_worktree>`（只读；自动跑 G0-1…G0-6 与 R5-3 图检查，输出 `ok/WARN/FAIL` 行 + 退出码）。**内容判定**（R1–R4）仍需人工按 §3 逐条核。

**判定规则**：`✅ 过` = 该 tick 的证据齐全且数字可溯源；`⚠️ 过但带注` = 有证据但弱/缺一项非核心；`❌ 打回` = 缺核心证据或数字对不上 → 稿子打回并写明缺哪条 + 补法。Gate 0 任一 ❌ → 全稿打回，不评 rubric。任一 rubric 项内有 ❌ → 该项不算「满分对齐」。

---

## §1 官方原话（验收的唯一尺子）

**Minimum Requirements（资格门槛）原文**

> 1. Coverage of all 5 Stage 1 rubric criteria, a Media Gallery cover image, and 3 figures: (1) an architecture diagram, (2) a score-vs-cost plot, and (3) a failure breakdown on the 29 dev tasks.
> 2. Your GitHub repo URL under `Project Links` and 40-character commit SHA (`git rev-parse HEAD`) at the top of the Writeup. That commit must include `submission.yaml` (set to one of the 11 `google-cloud/*` models), ……[抓取片段在此截断；assist 09:26Z 记录全文为：根目录 `serve.py` / `harness.py`、Apache-2.0 或 MIT `LICENSE`、unpacked `artifacts/`（≤512 MiB、≤10,000 文件、无 LFS/symlink），并通过 `uv run python -m kit check` 和 `kit artifacts`]

> 1. Submit a Kaggle Writeup (up to 2,000 words) covering all 5 rubric criteria with 3 required figures: (1) an architecture diagram, (2) a score-vs-cost plot, and (3) a dev-set failure breakdown. Un-submitted drafts are not judged.

> The **Top 100 submissions** from Stage 1 advance to Stage 2. Entries must pass automated `kit check / artifacts/` verification before being scored on the Stage 1 Writeup Rubric and may be pre-screened on a small hidden-task subset.

**Stage 1 Writeup Rubric（100 分）原文**

| # | 标准（分） | What Judges Look For（逐字） |
|---|---|---|
| 1 | **Insight & Failure Analysis**（25） | Teach something non-obvious about engineering agents. Show real dev-set failures (misreading a drawing callout, picking the wrong code clause, unit errors, stopping early), controlled ablations ("We added X, and the dev score went from A to B"), and ideas that failed. |
| 2 | **Engineering Reasoning**（25） | Walk through a concrete dev-set task and compare your agent's trajectory against a licensed engineer's workflow. Show where its reasoning held up, where it took shortcuts, and which domain skills (reading CAD/PDF drawings, checking code tables, running solvers) separated passes from failures. |
| 3 | **Cross-Model Generalizability**（15） | Test on the 29 public dev tasks with at least two models (including any local open-weight or personal API models), ideally across model families. Report which changes help every model, which help only one, and how model choice shifts accuracy and token cost. Put the comparison table in your Writeup and commit your single target `google-cloud/<id>` `model_api` in `submission.yaml` for Stage 2. |
| 4 | **Efficiency & Scaling**（20） | Plot dev-set score against compute budget (calls, tokens, runtime, or parallel verification attempts). Mark where accuracy plateaus and estimate remaining headroom. |
| 5 | **Clarity & Visuals**（15） | Write for an ML researcher without a civil, mechanical, or electrical background, and put your headline finding near the top. Include the 3 required figures and keep the writeup under 2,000 words (not a 6,000-word dump). |

11 个 sponsored models（`submission.yaml` 的 `model_api` 必须取其一）：`google-cloud/` + `gemini-4-argon | gemini-4-carbon | gemini-4-neon | gemini-4-hydrogen | gemini-3.8-flash | gemini-3.1-pro-preview | claude-opus-5-5 | gpt-oss-120b | glm-5.2 | gemma-4-26b | llama-4-maverick`。

---

## §2 Gate 0 — 资格门槛（4 条，任一 ❌ = 全稿打回）

| ID | 检查点 | QA 怎么验 | 产出要求 |
|---|---|---|---|
| **G0-1** | Writeup ≤2000 词（含顶部 SHA 行；「up to 2,000」+「under 2,000」双措辞 → 按硬上限 2000 判，目标 ≤1995 留边际） | `qa/stage1_check.py` G0-1：三口径 (a) WRITEUP.md 含 H1 `split()`；(b) KAGGLE_PACK Description 块；(c) (b)+SHA 行。三者 max ≤2000 | 三数写进验收评论；并注明 `sync_pack.py` 的 `body = N words` 口径**含 H1**，不等于 Kaggle 粘贴字数 |
| **G0-2** | Writeup 顶部 40 位 `git rev-parse HEAD` SHA + Project Links 填 repo URL；该 commit 真实存在且 = 送审 commit | `stage1_check.py` G0-2（顶部 12 行正则 `[0-9a-f]{40}`，且 KAGGLE_PACK 无任意 `<…SHA_40…>` 占位，含 `SUBMITTED_COMMIT_SHA_40`）；`git cat-file -t <sha>` = commit；`git rev-parse HEAD` 相等。**两态约定（PR #48）**：TEMPLATE=草稿树留占位符；FINAL=§4 块首行贴真 40-hex 且删占位符（词数 1976→1977）。FINAL 态另须核：该 SHA 指向的 commit 在远端可达，且在该 commit 上 `kit check`/`kit artifacts` rc=0 | SHA 行必须是真 40-hex；占位符 `<…>` 一律 ❌ |
| **G0-3** | `submission.yaml` `model_api` ∈ 11 个 `google-cloud/<id>`；全稿只声明**一个**目标 `model_api` | G0-3 读 `submission.yaml`；正文检索 `model_api` / 其他 `google-cloud/` 声明 | 当前= `google-cloud/gemini-4-neon` |
| **G0-4** | 该 commit 根含 `submission.yaml`、`serve.py` 或 `harness.py`、Apache-2.0/MIT `LICENSE`、unpacked `artifacts/`（≤512 MiB、≤10,000 文件、无 LFS/symlink） | G0-4/G0-5；`uv run python -m kit check` + `kit artifacts` rc=0（fixes 出包记录，QA 复核日志） | 出包候选 commit 上跑，不在 master 上跑 |
| **G0-5** | Kaggle 表单已 **Submit**（非草稿；「Un-submitted drafts are not judged」）+ Media Gallery cover（560×280）+ 3 图已上传并插入正文 | 提交后 Kaggle 页面截图/回执；cover dims 检查（R5-3b）；KAGGLE_PACK §3 清单 | 首次提交后可反复重交迭代 |

---

## §3 Rubric 五项 — 逐条勾选（对官方原话）

### R1 · Insight & Failure Analysis（25）

| tick | 官方原话锚点 | 满分证据要求 | 怎么验 / 打回条件 | 现状（master 561996c） |
|---|---|---|---|---|
| R1.1 | "Teach something non-obvious about engineering agents" | ≥3 条反直觉、可证伪的发现，每条一句陈述 + 数字（例：nudge/gate 是涨分主引擎；无 recompute 的 verifier；token–score 负相关 ρ=−0.62） | 每条能不能对应到数字/表；纯口号式教训 ❌ | 有 3 条教训（弱） |
| R1.2 | "real dev-set failures (misreading a drawing callout, picking the wrong code clause, unit errors, stopping early)" | **29 dev 题口径**失败分解（图 3 + 文字），官方举例的 4 类失败至少各 1 例有计数（来自 `writeup/sweep_failure_buckets.json`：198/323 criteria、867/1159 分、20 条 does not state） | 图注须写 "on the 29 dev tasks"；用旧 7-run 口径/单题轶事顶替 ❌ | 有图 Figure 2（29 题口径），4 类映射需在正文点明 |
| R1.3 | "controlled ablations ("We added X, and the dev score went from A to B")" | **消融表**（建议 PNG 表或 3–4 行紧凑文字）：base → +nudge/gate → +verifier → +ledger → +v4 层 → +hardcheck；每行 "We added X, dev score A → B"；每格标 **n 题** 与 **单次 trial 噪声 ±0.05–0.15**；明示「跨版本混杂、非同树同裁判则标 non-controlled」 | 缺表 ❌；缺 n/噪声 ❌；拿不同任务子集当同尺对比 ❌；数字对不上源 ❌ | **缺**（13 次消融未成表） |
| R1.4 | "ideas that failed" | 失败尝试**单列** ≥3 条：如 verifier 退化成 PASS / `["x"]` 可满足 recompute / parser 漏 11/29 / G1 fail；每条带数字或复现点 | 与 R1.3 混写、或没有单列 ❌ | **未单列** |
| R1.5 | （诚实性） | 以上所有数字过 §4 X3 溯源；受控/非受控有标注 | 任一数字无源 ❌ | — |

### R2 · Engineering Reasoning（25）

| tick | 官方原话锚点 | 满分证据要求 | 怎么验 / 打回条件 | 现状 |
|---|---|---|---|---|
| R2.1 | "a concrete dev-set task" | 点名 1 道真题（建议 `fire-test-validation-memo`）+ 1–2 句面向非土木读者的背景 | 没点名/无背景 ❌ | 有 fire-test 走查 |
| R2.2 | "a licensed engineer's workflow" | 持证工程师工作流 **5 步**逐步列出，每步注明领域技能类型（读图 / 查表 / 跑求解器 / 写 memo） | 无逐步拆解 ❌ | 有工程师流，未标技能层 |
| R2.3 | "compare your agent's trajectory" | 逐步对照表：**工程师 5 步 vs agent 46 步**（按阶段归并 agent 步）；标出哪里站得住（26/48 条）、哪里抄近路（20 条 does not state；49/208 分） | 数字须对得上该题 grade 原件；无对照 ❌ | 数字在，未成 5-vs-46 对照 |
| R2.4 | "which domain skills (reading CAD/PDF drawings, checking code tables, running solvers) separated passes from failures" | 三类技能各给 ≥1 个 pass/fail 证据；建议加一行 hard-check 题对照（如 wind 失败 × 某题通过） | 三类缺一 ❌ | **缺** |
| R2.5 | （轨迹可溯源） | 引用的步数/引文能在 run 日志/grade 文件找到 | 编造引文 ❌ | 待抽核 |

### R3 · Cross-Model Generalizability（15）

| tick | 官方原话锚点 | 满分证据要求 | 怎么验 / 打回条件 | 现状 |
|---|---|---|---|---|
| R3.1 | "Test on the 29 public dev tasks with at least two models" | **≥2 模型 × 全部 29 题**（第二模型：qwen 回放，NVIDIA 免费 key）。4 题配对不算 | 只有 4 题/子集 ❌；只有 1 模型 ❌ | **只有 4 题配对** |
| R3.2 | "ideally across model families" | 跨家族（gemini-4-neon 名义目标 vs Nemotron vs qwen）并写明家族 | 单家族不 ❌ 但注 ⚠️ | — |
| R3.3 | "Put the comparison table in your Writeup" | 对比表**或表图**（PNG，省词数）：每模型 score / prompt tokens / steps / 名义 $ | 表不在 Writeup ❌；表数字不可溯源 ❌ | **缺表** |
| R3.4 | "which changes help every model, which help only one" | 两栏逐改动 + 数字 | 缺 ❌ | **缺** |
| R3.5 | "how model choice shifts accuracy and token cost" | 量化 Δscore / Δtokens | 缺 ❌ | **缺** |
| R3.6 | "commit your single target google-cloud/<id> model_api in submission.yaml" | `submission.yaml` 只 1 个 model_api；正文不声明第二个目标 | 出现两个 target ❌ | ✅ |

### R4 · Efficiency & Scaling（20）

| tick | 官方原话锚点 | 满分证据要求 | 怎么验 / 打回条件 | 现状 |
|---|---|---|---|---|
| R4.1 | "Plot dev-set score against compute budget (calls, tokens, runtime, or parallel verification attempts)" | score–budget 图（29 题口径）≥2 个维度：现有 prompt tokens + steps；**补 calls 与 runtime 至少一个** | 旧 10-run 图/单维度 ❌ | 三联图在（tokens/steps/budget 箱） |
| R4.2 | "Mark where accuracy plateaus" | 图上显式标 platform（如 2–4M prompt tokens 分箱）+ n/CI | 没标平台 ❌ | 有平台 2–4M |
| R4.3 | "estimate remaining headroom" | 写出 **headroom 上界估计**（数值 + 依据：token–score 外推 / 失败桶可回收点数 / 满分上限）| 缺 ❌ | **缺** |
| R4.4 | （可复算） | ρ=−0.62 等统计量 QA 用 `sweep29.json` 复算一致 | 对不上 ❌ | 待复算 |

### R5 · Clarity & Visuals（15）

| tick | 官方原话锚点 | 满分证据要求 | 怎么验 / 打回条件 | 现状 |
|---|---|---|---|---|
| R5.1 | "Write for an ML researcher without a civil, mechanical, or electrical background" | 行业词（footing/shoring/deck/IFC…）首现一句白话或图消化；无未解释缩写 | 行话裸奔 ❌ | 部分（需抽读） |
| R5.2 | "put your headline finding near the top" | 开头 TL;DR 3–5 条带数字 | 头条第 5 段以后 ❌ | 有 TL;DR |
| R5.3 | "Include the 3 required figures" | ① architecture diagram（**v5**：须画 v4 层 ledger/audit/hard-check/hard-cap/convergence）② score-vs-cost plot ③ failure breakdown **on the 29 dev tasks**；+ Table 1 图；caption 编号 Figure 1/2/3 且正文引用 | 缺一 ❌；旧 arch_s2(v3.8) ❌ 打回换 v5；图注无 29 dev tasks ❌ | 3 图 + Table1 在，**arch 仍是 architecture_s2.png（v3.8）** ⚠️ |
| R5.4 | "keep the writeup under 2,000 words (not a 6,000-word dump)" | X1 三口径 ≤2000 | >2000 ❌ | 1995 / 1976（边际 24 词） |
| R5.5 | （结构） | 章节标题能一一 map 到 5 项 rubric（同名小标题最佳） | 找不到对应 ❌ | 有 map 但标题未用官方名 |

---

## §4 交叉门（X1–X5，全稿适用）

- **X1 词数**：`qa/stage1_check.py` G0-1 三口径；硬限 2000（严格解读「under 2,000」→ 建议 ≤1995）。**注意**：`writeup/sync_pack.py` 的 `body = N words` 含 H1 标题，Kaggle 粘贴块不含 → 两数会差标题词数，评论里并列报告，勿混用。
- **X2 claims_lint**：`python3 tools/claims_lint.py` 退出码 0（`VERDICT: PASS`）。WARN 允许但要在评论说明：当前 master 基线 = 22 条 disclosure 豁免；H4 gemma-4-26b 提及 10 文件（WRITEUP.md 1 行、KAGGLE_PACK.md 4 行）；H5 `/tmp/ple_merge.sh` 1 行（在 `artifacts_plan/STAGE2_RUNBOOK.md`，与写稿无关）。重写稿目标：writeup 两文件 gemma 提及 → 0 或统一改 disclosure 句式。
- **X3 数字溯源（QA 全量映射表）**：稿里每个数字必须能指到源之一：`writeup/sweep29.json`、`writeup/sweep_failure_buckets.json`、`RESULTS_S2.md`、`RESULTS.md`、`analysis/summary_stats.json`、`analysis/criteria_breakdown.csv`、run id + artifacts manifest / grade 文件。**QA 已复算的锚点（sweep29.json, n=29）**：mean 0.1354；max 0.9147；min 0；零分 6（checks 5 + checks-judge 1）；rubric n=14 mean 0.2326；checks n=12 mean 0.0472；checks-judge n=3；Σprompt = 191,487,486。重写稿提交时 QA 另附「数字 → 源：值」表进 #4。打回：任一数字无源 / 对不上 / 把名义 $ 写成「已花费」。
- **X4 图与封面**：3 必需图 + cover 560×280 + Table 1 图；PNG 存在、可读、宽 ≥2000 px（现有 2320–3320）；caption 数字与正文一致；arch 必须 v5。
- **X5 红线口径（TEAM.md §4 + #4 7871172669）**：所有 `$` = gemini-4-neon 牌价**名义记账**（$3/$15 per M token），不得写「已花费/已支付」，实际现金 $0；dev 用的 stand-in 模型（nvidia/nemotron-3.5-lightning-30b-a3b）与 judge 必须披露；`submission.yaml` model_api 与正文声明一致。

---

## §5 当前基线（master `561996c`，QA 2026-12-20 02:2xZ 实跑 `stage1_check.py`）

| 门 | 状态 | 实测 / 证据 | 缺口（→ owner） |
|---|---|---|---|
| G0-1 词数 | ✅（边际小） | WRITEUP 1995（含 H1）/ KAGGLE_PACK 1976；+SHA 行后 1977（边际 23 词） | 重写后必须重测 |
| G0-2 SHA | ❌ | KAGGLE_PACK §2 仍是占位符 `<FINAL_MASTER_SHA_40 — …>`；WRITEUP.md 内 40-hex = 0 处 | 出包时写真 SHA（fixes） |
| G0-3 model_api | ✅ | `google-cloud/gemini-4-neon` | — |
| G0-4 LICENSE/entry | ✅ | Apache-2.0；`serve.py` 在根（无 `harness.py`，二选一即可） | — |
| G0-5 artifacts/ | ❌（master / agent/v4-serve） | 均 0 文件；带 artifacts 的远端分支只有 `agent/artifacts-recover@fb80ff8`（12-18 旧树：30 文件 1.6 MiB，`model_api=openai-compatible/deepseek-ai/DeepSeek-V3.2`，无 KAGGLE_PACK）→ **不可用** | 需在最新 master 上切出包候选 commit（fixes） |
| G0-6 claims_lint | ✅ | rc=0 PASS；22 disclosure 豁免；H4 ×10 文件、H5 ×1（WARN） | 重写稿清 writeup 内 gemma 提及 |
| G0-7 Kaggle 已提交 | ⏳ | 未提交（草稿不评） | fixes/lead 出第一版提交 |
| R5-3 图 | ⚠️ | 4 图齐：architecture_s2.png 2528×1526（**旧 v3.8**）、failure_decomposition.png 3320×1520、score_vs_cost.png 3320×1300、run_table.png 2320×2840；cover 560×280 ✅ | 换 arch v5（worker） |
| R1 / R2 / R3 / R4 | ❌/缺 | 见 §3 现状列：R1 缺消融表+失败尝试单列；R2 缺 5×46 对照+技能分层；R3 仅 4 题配对、无 29×2 表；R4 缺 headroom + calls/runtime | 按 lead 契约三战线：pilot 回收 → qwen 29 题回放 → 重写 → 出包 |

---

## §6 重写稿验收流程（QA 打勾/打回模板）

1. 收稿：拿到候选 commit（worktree 或 `git fetch` ref）→ `python3 qa/stage1_check.py <worktree>`（贴原样输出）。
2. 逐条过 §2（G0-1…G0-7）+ §3（R1.1…R5.5）+ §4（X1…X5）。
3. 数字映射：抽/全量列「稿中数字 → 源文件:行/键」。
4. #4 评论格式：
   ```
   ## QA Stage-1 验收：<commit>（§STAGE1_ACCEPTANCE v1.0）
   VERDICT: PASS（100/100 对齐）| FAIL（N 项打回）
   | 项 | 判定 | 证据 | 打回原因/补法 |
   G0-1 … G0-7
   R1.1 … R1.5 / R2.1 … R2.5 / R3.1 … R3.6 / R4.1 … R4.4 / R5.1 … R5.5
   X1 三口径词数: a / b / c
   X2 claims_lint: rc / VERDICT / WARN
   X3 数字溯源: k 个数字全部命中 / 未命中列表
   X4 图: 文件名+尺寸+是否 v5
   ```
5. 打回 → 点名 owner（worker=证据/图；fixes=出包/SHA；assist=qwen 数据）+ 贴可复现命令。