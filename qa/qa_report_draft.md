# 独立 QA 报告 — T5 Writeup 草稿（v3.6）

- **QA session**: `38461066311196674`（分支 `agent/qa`，目录 `qa/`）
- **审计时间**: 2026-12-18 05:45 UTC（13:45 CST）；**增补 05:52 UTC**；**复审 06:05 UTC（agent/assist = `91408db`，3 个 must-fix 全部 PASS）**；**增补 06:32 UTC：PR #7 合并后复核（master `8cd2b7e`）+ solar4（run 50228665200）独立核对（§11–§12）**；**最终验收 07:28 UTC：master `2e1fb7a`（§13）→ GO（带 1 条非阻断 warning）**
- **审计对象状态**: `b57cd7a` → `d3cc8c0` → `3f05548`（B2 已修）→ `bf74819`（新增 `WRITEUP_strict.md` 备用稿，主稿仍为原稿）
- **基线**: `origin/master` = `e733078`；数字口径 = `RESULTS.md`（master）
- **被审对象**: `agent/assist` `b57cd7a`（总指挥指定的审计对象），并追踪到审计期间 tip `d3cc8c0` → `3f05548` → `bf74819`；本报告标注各版本差异
- **范围**: 只读审计；未改 `writeup/`、`artifacts/`、`serve.py`、`master` 或任何他人分支

## 0. 结论

**状态（截至 `91408db`）：B1、B2、B3 三个 must-fix 全部 PASS；最严词数口径 1950/1950（三口径全 ≤2000）——内容层允许提 PR 到 `writeup/`，但终验仍等 final commit（见 §10）。**

**状态更新（06:32 UTC，见 §11–§12）：PR #7 已合并为 master `8cd2b7e`，合并后静态复核 PASS（文本/图件与 `91408db` 一致、最严 1950/1950、pack 旧说明已修）；solar4 已 success（0.090909，4/22 criteria，7/77，75 steps，1,182,701 tokens），但它是 v3.4 / DeepSeek 的 `host_mode=false` 运行，Commit artifacts 步骤 skipped，master 无新增 artifacts 提交。当前仍不是终验 PASS：缺合规 `google-cloud/glm-5.2` + `host_mode=true` + `commit_artifacts=true` 的 artifacts run，且总指挥/assist 尚未决定是否把 solar4 作为第 11 行写入 Table 1/§5/Figure 2。**

| 编号 | 严重度 | 位置（`d3cc8c0` 行号） | 问题 | 建议 |
|---|---|---|---|---|
| B1 | 必须修 | `WRITEUP.md` L31、L11；`RESULTS.md` L10 | 首轮模型名不一致：WRITEUP 写 `deepseek-v4-pro`，`RESULTS.md` 写 `v1 (bailian v4-pro)`；而表注 L42 声称 “verbatim from RESULTS.md” | 以 `RESULTS.md` 为准改为 `bailian v4-pro`（或拿出证据同时更正 `RESULTS.md`，并改表注），保持同一名称 |
| B2 | ✅ 已修复（3f05548 / bf74819） | `WRITEUP.md` L77（§6 洞察 2） | `b57cd7a` / `d3cc8c0` 仍写 “**41%** of lost weight in the 5-run view”，与 7-run 的 27%（163/595）不一致；`3f05548` 已改为 “27% of lost weight (163 of 595 points)”，`bf74819` 复核仍为 27% | 保持；本报告保留原发现供审计追踪 |
| B3 | 必须修（`d3cc8c0` 新引入） | `WRITEUP.md` L11 | 新增的 GLM 句子与后半句自相矛盾：前句说 “GLM-5.2 worker, judge unchanged”，后句仍说 “worker and judge are SiliconFlow DeepSeek-V3.2 except run 1” | 把范围拆清：`Runs 1–10 used host_mode=false; runs 2–10 used DeepSeek-V3.2 worker+judge (run 1: bailian v4-pro). The google-cloud/glm-5.2 run uses host_mode=true + in-job proxy, GLM-5.2 worker, DeepSeek-V3.2 judge.` 若 GLM run 尚未发生，用将来时/条件句，别写成已发生 |

**通过的关键项**: 标题 78/80、副标题 125/140、三张必填图齐全且 <1 MB、封面 560×280、表 1 除 B1 外数字全部可复算、失败分解 103/595 六桶求和一致、v3.6 fair-play 披露齐全、`KAGGLE_PACK` 正文与 `WRITEUP` 正文逐字一致（仅末尾 `---` 差异）。

## 1. 词数与长度

| 文件/口径 | 词数/长度 | 限值 | 判定 |
|---|---:|---:|---|
| Title | 78 | ≤80 | PASS（余 2） |
| Subtitle | 125 | ≤140 | PASS（余 15） |
| `WRITEUP.md` 全文 `wc -w` | 2030 | — | 含 H1 与 HTML 合并说明 |
| `WRITEUP.md` 去 HTML 注释后（含 H1） | 1998 | — | 空白分词 |
| `WRITEUP.md` 正文（去 H1 + 去 HTML 注释） | **1979** | ≤2000 | PASS（余 21） |
| `KAGGLE_PACK.md` `<!-- BEGIN DESCRIPTION -->` 正文 | **1978** | ≤2000 | PASS；与 WRITEUP 正文仅差末尾 `---` |
| 正文 + 1 行 40 位 SHA | **1979** | ≤2000 | PASS（余 21） |

**注意（提交前 gate）**:

1. `KAGGLE_PACK.md` L3 / L152 写 “1997 words”，这是含 H1、按空白分隔的计数；实际 Project Description（不含 H1）是 1978 词，加上 1 行 SHA 为 1979。**注意这个宽松口径不满足总指挥 13:48 的最严口径要求（2093 > 2000）**，见 §1.1。
2. 以上是宽松口径。按总指挥 13:48 的最严口径，主稿 2093 已超限，严格版 1999 仅余 1 词；追加第 11 行或最终 40 位 SHA 前必须压缩并实测，详见 §1.1。
3. `b57cd7a` 正文同样是 1979 词（空白分词），B3 的改写不应增加净词数；可用 `KAGGLE_PACK` 里已压过的句子换词。

### 1.1 增补（05:52 UTC）— 三种词数口径与总指挥 13:48 决策

总指挥 13:48 在 #4 明确：**按最严口径（表格 `|`→空格、每个单元格算词）执行，目标 ≤2000 且尽量 ~1950 留余量；终验时 QA 以最严口径复核，同时写明三种口径与取舍**。assist 的三种口径（`text.split()` 空白、`|`→空格、正则）定义见 #4 05:46 UTC 评论。

按 assist 口径（正文去 `<!-- 合并说明 -->`、保留 H1、去尾部 `---`）在 `bf74819` 复算：

| 稿件 | 空白分隔（宽松） | 表格 `|`→空格（最严，主 gate） | 判定 |
|---|---:|---:|---|
| `WRITEUP.md`（主稿） | 1997 | **2093**（assist 05:48 数） | **FAIL（>2000）**；不能作为最终稿直接提交（除非 Kaggle 实时计数器证明只按空白计，但总指挥已决定按最严口径） |
| `WRITEUP_strict.md`（备用稿，bf74819） | 1915 | **1999** | PASS but 仅余 1 词，**未达到 ~1950 的目标余量**；再加第 11 行/最终 SHA 极易超限，需继续压到 ~1950 或最终以实时计数器为准 |

（若只算真正粘进 Project Description 的正文——不含被放进 Title 字段的 H1——严格值会比上表低约 19 词；但团队约定最严口径含 H1 保守计，故按上表 gate。`qa/FINAL_QA_CHECKLIST.md` C2 已写入三口径脚本与取舍。）

**行动**: 最终定稿必须让最严口径 ≤2000（目标 ≤1950），并保留至少 ~10 词余量；`bf74819` 的严格稿当前 1999，仍不足以安全追加 solar4/GLM 行，建议继续压缩表格（去掉 `grading` 列/改紧凑列）或改图表格。

## 2. 图片与必填图

审计了 `agent/assist` `d3cc8c0` 的 `assist/writeup_v35/figures/` 与 `assist/cover_560x280.png`：

| 文件 | 尺寸 | 字节 | 引用位置 | 判定 |
|---|---|---:|---|---|
| `figures/architecture.png` | 3200×2520 RGBA | 877,291 | `WRITEUP` L15（Figure 1） | PASS；<1 MB；图内为 v3.6 / 11-step ladder，文字与正文一致；个别文字贴近框线但未截断 |
| `figures/failure_decomposition.png` | 3300×1600 RGBA | 473,855 | `WRITEUP` L58（Figure 2） | PASS；<1 MB；标题 7 runs / 103 of 168 / 595 of 750 与 §5 一致 |
| `figures/score_vs_cost.png` | 3300×1240 RGBA | 367,832 | `WRITEUP` L84（Figure 3） | PASS；<1 MB；9 个有 token 记录的 run，与 Table 1 一致 |
| `assist/cover_560x280.png` | 560×280 RGB | 72,816 | `KAGGLE_PACK` L14 | PASS；封面尺寸精确 |

- 三张必填图都实际存在并在正文中被 `![](figures/...)` 引用；`KAGGLE_PACK` L35–L37 的 caption 与图内内容一致（Fig 2 数字顺序：missing 271 / uncaptured 163 / conflict 86 / hard 39 / disposition 33 / noise 3，求和 595；criteria 41+35+12+7+7+1=103，与图一致）。
- **低风险提示（非阻断）**: 正文图序是 `architecture → failure_decomposition → score_vs_cost`，而竞赛要求的列举顺序是 `(1) architecture, (2) score-vs-cost, (3) failure decomposition`。`KAGGLE_PACK` L39–L41 已写明可按图走 caption；如果改序成本低，建议在最终提交前改成 `architecture → score_vs_cost → failure_decomposition`（图号/段内引用同步改），否则保持现状也可接受。
- 合并注意：合入 `writeup/` 后需确认 `writeup/figures/` 的三张图已被 `assist/writeup_v35/figures/*.png` 覆盖（master 现有的 `architecture.png` 是旧版 v3.5/v3.6 前），否则正文相对路径指向旧图。这是合并动作的验收项。

## 3. Table 1 与 RESULTS.md 逐项核对

核对方法：读取 master `RESULTS.md` 表 1–11 行，按 `WRITEUP.md` Table 1 的 10 行逐列比对（score 四舍五入到 4 位、criteria、steps、wall s、total tokens = in + out）。

**结果：10 行中 9 行完全一致；1 行不一致（B1）。**

- **PASS — token 求和**: 第 2–10 行共 9 行，`in tok + out tok` 全部精确等于 WRITEUP 的 `total tokens`：
  - 1452044 = 1396454+55590；2310751 = 2252442+58309；1178462 = 1148754+29708；791442 = 766317+25125；2418881 = 2349848+69033；1247834 = 1210605+37229；1122182 = 1102661+19521；3777889 = 3708593+69296；995663 = 976332+19331。
- **PASS — 分数四舍五入**: 0.304878→0.3049、0.096774→0.0968、0.216346→0.2163、0.146341→0.1463、0.241935→0.2419、0.065217→0.0652、0.235577→0.2356，均与 `RESULTS.md` 一致。
- **PASS — steps / wall s / criteria**: 与 `RESULTS.md` 对应列全部一致（含 run 10 的 `26/48 (49/208)`，正文写成 `26/48 · 49/208`，等价）。
- **FAIL — run 1 模型名（B1）**: WRITEUP L31/L11 = `deepseek-v4-pro`；`RESULTS.md` L10 = `v1 (bailian v4-pro)`。这不是取整差异，且 L42 声称 “verbatim from RESULTS.md”。
- **说明 — solar3**: `RESULTS.md` 共 11 行，WRITEUP 表只列 10 行，表下注 L42 说明 solar3（run 11）在 request 4 遭 TPM 崩溃（0.000）。口径自洽；如后续把 solar3 作为第 11 行加入表格，须重新核对全文“7 rubric runs”口径（见 §5）。

## 4. 失败分解与 41% vs 27%

- §5（L62–L72）六桶与 Figure 2 一致：`163 + 271 + 86 + 33 + 39 + 3 = 595`；`35 + 41 + 12 + 7 + 7 + 1 = 103`；百分比 27/46/14/6/7/1 与 595 分母吻合（27.4/45.5/14.5/5.5/6.6/0.5，四舍五入）。
- §5 开头 L60 与 §6.5 L80 的 “seven rubric runs / one model family / one trial per cell” 与 Table 1 的 runs 4–10 一致。
- **B2（已在 3f05548 修复）**: `b57cd7a`/`d3cc8c0` 的 §6 洞察 2 L77 为 `41% of lost weight in the 5-run view`；按 7-run 口径应为 **163/595 = 27%**。`3f05548` 已改为 “27% of lost weight (163 of 595 points)”，`bf74819` 保持；本项关闭。
- 其他正文数字抽查：0.79–3.78 M tokens、17–84 min、cached 87–95%、output 19.5k–69k / 1.7–3.8%、yield 0.26 vs 0.017、+42% tokens / +0.145 score 与 RESULTS 数据吻合；`engineers-estimate` 的 3.78M/84min/0.0652 与 Table 行 9 对应；`fire-test` 9 files / 54,053 chars / 26/48 与 run 10 注释对应。

## 5. v3.6 披露与合规

`b57cd7a` 的披露位置（均存在且与 `submission.yaml`、`fixes/v36_compliance_review.md` 一致）:

- TL;DR L5：声明 `google-cloud/glm-5.2`，并写明 in-job SiliconFlow `zai-org/GLM-5.2`。
- §1 L11：`submission.yaml` declares `google-cloud/glm-5.2`；dev judge `deepseek-ai/DeepSeek-V3.2`。
- §2 L27：v3.6 proxy 路由与 dev judge 明确写出。
- §6.5 L80：dev judge model + one model family + scope。
- §8 L92：最终 harness commit 占位（`e18045c`，v3.6）——待最终冻结替换。
- 与 master `submission.yaml` 对照：`model_api: google-cloud/glm-5.2`，无 `model_base_url`，与文中一致；fair-play 结论引用 `fixes/v36_compliance_review.md`（不重复判定）。

**但 `d3cc8c0` 的 L11 改写引入了 B3 的范围矛盾**（见 §0），合入前必须改。

## 6. SHA 占位符与冻结 gate（现在不是阻断，提交前必须清零）

当前 `d3cc8c0` 中仍为占位/候选 SHA：

1. `WRITEUP.md` L3 team line：`v3.6 (e18045c)`；L92 §8：`Final harness: commit e18045c`。
2. `KAGGLE_PACK.md` L24：`TODO: 40-char SHA...`；L27：候选 `e18045c7854804bde446276cf9bfe76570197b3c`；L140/SHA 说明与正文里的短 SHA 同步。
3. `KAGGLE_PACK` 的 Project Description 首行要求是 **40 位完整 SHA**，不是短 SHA；最终必须同时出现在：Project Description 第一行、team line / §8 的短 SHA、以及 pack 的候选说明（交付物本身不提交 pack，但避免人工粘贴旧值）。
4. 正式最终 SHA 必须是**最后一次产生 artifacts 的提交**（manifest 对整棵 repo tree 做哈希；`fixes/v36_compliance_review.md` 提醒：最后一次 artifacts run 后不要改 `RESULTS.md` 等树内容，否则 review 会警告 `harness changed after...`）。

## 7. 新 run 的整合风险（solar4 / GLM-5.2 smoke）

`solar4`（run 50228665200）当时仍 in_progress（**更新 06:32 UTC：已 success 出分，独立核对见 §12；以下 1–4 条仍适用**），GLM-5.2 smoke 预算受限、尚未派发。若出分后要加行，必须同时检查：

1. **Table 1 加行** → 词数余量只剩个位数，需在 Kaggle 编辑器 realtime counter 复测，必要时压 §1/§4–§8。
2. **失败分解分母会变**：当前 §5 / Figure 2 写死 “7 rubric-grade runs / 103 of 168 / 595 of 750”。如果新增一个 rubric 评分 run（solar4 或 GLM smoke 有 grade.json）并把分数写进 `RESULTS.md`，则要么： (a) 重算 `analysis`/Figure 2 并更新 §5 六桶（工作量大）；或 (b) 明确把 §5/Figure 2 限定为 “runs 4–10 subset”，不要写 “all failed criteria across the seven rubric runs” 与 “七 runs” 之外的 “all”。**只加 Table 行而不改 §5 的 “all” 表述会自相矛盾**。
3. 若新增 second model family（GLM-5.2 worker），§6.5 的 “one model family” 和 §8/§2 的 worker 描述都要更新；判分仍为 DeepSeek-V3.2 judge 时写明“judge unchanged”。
4. 若 solar4 因余额/TPM 0 分或未完成，建议只在表注说明，不要把它写成正分/完整 rubric run；但若 RESULTS.md 有行，Table 1 不列就必须在表注说明原因。

## 8. 给 writeup 作者的最小编辑清单（不改结构）

1. L31、L11：`deepseek-v4-pro` → `bailian v4-pro`（或反证并改 `RESULTS.md`），保证 L42 “verbatim” 成立。
2. ~~L77：41% → 27%~~（`3f05548` 已修，关闭）。
3. L11：按 §0 B3 的范围重写 worker/judge/host_mode 句（`bf74819` 仍未修）。
4. 冻结时：替换三处 SHA 占位；若 `KAGGLE_PACK` 的正文被重新生成，`WRITEUP` 与 pack 的正文逐字一致（允许末尾 `---` 差异）。
5. 合并 `writeup/` 时：确保三张图覆盖到 `writeup/figures/`，且删掉合并说明 HTML 注释；检查 `git diff --stat` 只动 `writeup/`（Main 负责）。
6. 可选：将图 2/图 3 顺序调成与竞赛列举顺序一致（architecture → score_vs_cost → failure_decomposition）。

## 9. 待终验

本报告不替代 `qa/FINAL_QA_CHECKLIST.md`。总指挥在 #4 宣布 final commit 后，QA 会话按该清单执行逐项检查（含真实 Kaggle 表单 6 项 checklist、实时词数、40 位 SHA、`kit validate/check/artifacts`、artifacts 合规与 `verify_artifacts.py`）。当前不能给出最终 PASS。

## 10. 复审 `agent/assist` `91408db`（06:05 UTC）— 3 个 must-fix 复核

**复审对象**: `agent/assist` `91408db`（`b57cd7a → 3f05548 → bf74819 → b6d4b38 → 91408db`）；基线 `origin/master` = `e733078` + `RESULTS.md`；`91408db` 自身只改 `assist/writeup_v35/`（`WRITEUP.md`、`KAGGLE_PACK.md`、`README.md`、`figures/run_table.png`、`make_figures.py`），未碰 `writeup/`/master。

### 10.1 must-fix 逐项

| 项 | 结果 | 证据（`91408db`） |
|---|---|---|
| **B1 首轮模型名** | **PASS** | `WRITEUP.md` L11 写明 `except run 1 (Bailian deepseek-v4-pro)`；Table 1 图 `figures/run_table.png` 行 1 的 9 列依次为：1 / `v1 (bailian v4-pro)` / wind / checks / 0.000 / — / 25 / — / 1328，与 `RESULTS.md` L10 首列 `v1 (bailian v4-pro)` 逐字一致；表题 “numbers verbatim from RESULTS.md” 成立 |
| **B2 41% vs 27%** | **PASS** | `WRITEUP.md` L67（§6 洞察 2）为 `27% of lost weight (163 of 595 points)`；全文无旧的 `41%` 口径（仅保留 MISSING 的 `41 criteria`） |
| **B3 GLM/worker/judge 范围矛盾** | **PASS** | `WRITEUP.md` L11 分句清晰：Runs 1–10 用 `ple-kit.yml`（`host_mode=false`），SiliconFlow `deepseek-ai/DeepSeek-V3.2` worker+judge，run 1 例外（Bailian `deepseek-v4-pro`）；submission-model run 用 `google-cloud/glm-5.2` + `host_mode=true` + in-job proxy（GLM-5.2 worker；judge `deepseek-ai/DeepSeek-V3.2`）；`submission.yaml` 声明 `google-cloud/glm-5.2`。不再自相矛盾 |

### 10.2 最严词数口径与新 Table 1

- Table 1 已改为图片 `figures/run_table.png`（3279×1300 RGBA，364,610 B < 1 MB）；正文 `![Table 1](figures/run_table.png)`（L29）+ 独立 caption（L33），**全文无 markdown 表格行**（检查无行首 `|`）。目检图片：9 列 × 10 数据行齐全，表头/脚注/solar3 注可读，数值与 `RESULTS.md` 逐行一致（含 run 1 `bailian v4-pro`，token=in+out 全对）。
- 词数（`91408db` 复算；保守含 H1、去注释、去尾部 `---`）：

| 口径 | 数 | 限值 | 判定 |
|---|---:|---:|---|
| A 空白分隔 | **1950** | ≤2000 | PASS（余 50；达到总指挥 ~1950 目标） |
| B 表格展开（竖线→空格，最严 gate） | **1950** | ≤2000 | PASS（无表格，等于 A） |
| C 正则词元（参考） | 1966 | — | PASS（≤2000） |
| 实际 Project Description 正文（去 H1） | 1931 | ≤2000 | PASS；+1 行 SHA = 1932（余 68） |
| `KAGGLE_PACK` 描述正文 | 1931 | — | 与 WRITEUP 正文逐字一致（`equal_body=True`） |

- Title 78/80、Subtitle 125/140 PASS。
- 必填 3 图仍 <1 MB：`architecture.png` 877,291 B、`failure_decomposition.png` 473,855 B、`score_vs_cost.png` 367,832 B；封面 `cover_560x280.png` 560×280 PASS。
- `KAGGLE_PACK` §3 图库上传顺序已改为**竞赛列举顺序**：`architecture` → `score_vs_cost` → `failure_decomposition`；caption 仍按正文编号 Figure 1 / Figure 3 / Figure 2，并注明 Table 1 图作 inline 第 4 张（若编辑器只允许图库图片则一并上传）。PASS。
- v3.6 披露（TL;DR / §1 / §2 / §6.5）仍齐全；`KAGGLE_PACK` 正文与 WRITEUP 同步（`equal_body=True`）。

### 10.3 不影响 PR 的剩余项（提交前必须处理）

1. **`KAGGLE_PACK.md` 操作说明过期（doc nit，必须改 pack）**：L49–L51 仍写 “The table is the only rich element… use the form's table tool (8 columns, 11 rows incl. header)”。Table 1 已改图片，这段会误导 Main；应改为“正文无 markdown 表格；按顺序粘贴正文/标题，Table 1 内嵌 `run_table.png`（必要时作为第 4 张图上传）”。另 L3/L145 的 `body = 1950 words` 是含 H1 的保守计数，实际 Project Description 是 1931（+1 SHA = 1932），建议注明口径。
2. **SHA 占位符仍是 `e18045c`/TODO**（预期，冻结前 gate）：最终 40 位 SHA 必须在描述第一行、team line、§8 清除旧值。**冻结顺序/自引用风险**：若 final commit 是 workflow `commit_artifacts=true` 自动生成的提交 D，而之后为了在 repo 内回填 D 的 SHA 再提交 E，则 `manifest.harness.tree` 对应 D 的树，E 会让 review 出现 “harness changed after…” 警告（且最终 SHA 变成 E，循环无法闭合）。请总指挥明确：建议将最终 40 位 SHA 只放在 Kaggle Project Description 第一行（repo 文本在 final artifacts run 前定稿，artifact run 后不再改仓）；或明确允许 post-run 回填的警告并接受最终树差。不要在终验前擅自回填提交。
3. **solar4/GLM 第 11 行**：若加 rubric run 行，必须同时重算/限定 §5 + Figure 2 的 “all 103 / seven rubric runs”；词数 1950 含 H1，+ 第 11 行（run_table 图本来不算词，但 §3/§7 若加一句）需重新按最严口径与 Kaggle 实时计数器复核。
4. **PR 结论**：**内容层 PASS，可提 PR 到 `writeup/`**（由 assist 提，QA 不碰 writeup）；建议先修 §10.3(1) 的 pack 操作说明，PR 标题/正文标 “待 final SHA 与终验”，不点 Submit。终验仍需按 `qa/FINAL_QA_CHECKLIST.md` 在 final commit + artifacts 就绪后执行。

## 11. PR #7 合并后复核（`master` = `8cd2b7e`，06:14:19Z 合并；复核时间 06:30 UTC）

**复核对象**：`origin/master` = `8cd2b7e`（Merge PR #7，parent `e733078` + `agent/writeup-merge`）。导出干净快照 `/tmp/qa_master` 后只读检查。

### 11.1 合并范围与内容一致性

- **只动 `writeup/`**：`git diff --stat e733078..8cd2b7e` = 10 个文件，全部在 `writeup/`（`WRITEUP.md`、`KAGGLE_PACK.md`、`cover_560x280.png`、`make_cover.py`、`make_figures.py`、`sync_pack.py`、4 张 `figures/*.png`），无 `assist/`、无 `artifacts/`、无 `serve.py`/workflow/RESULTS 改动。
- **正文一致**：master `writeup/WRITEUP.md` 与 `agent/assist@91408db:assist/writeup_v35/WRITEUP.md` 的 diff 仅删除末尾 `---` + `<!-- 合并说明 … -->` 注释（无正文改动）；`grep -RIn 'assist/\|合并说明' writeup/` 只命中 `KAGGLE_PACK.md:156` 的 checklist 提醒句（“HTML comment … (合并说明) is **not** pasted”），正文/注释中无残留。
- **图件一致（5/5 sha256 相同）**：
  - `architecture.png` `f6b19075…98c8c8`（3200×2520，877,291 B）
  - `failure_decomposition.png` `a114f602…e21eb0`（3300×1600，473,855 B）
  - `run_table.png` `c7e774b3…fff915`（3279×1300，364,610 B）
  - `score_vs_cost.png` `2ae0dc1e…a3c221`（3300×1240，367,832 B）
  - `cover_560x280.png` `66219acc…4501d0`（560×280，72,816 B）
- **最严词数复算（master 快照；去 HTML 注释、去尾部 `---`、保守保留 H1）**：A 空白 **1950** / B 表格展开 **1950** / C 正则 1966；去 H1 实际粘贴正文 A/B **1931**（H1 占 19 词），+1 行 40 位 SHA = 1932；`KAGGLE_PACK` 描述正文 1931，与 `WRITEUP` 去 H1 后 `equal_body=True`（12,824 chars 逐字一致）。Title 78/80、Subtitle 125/140。
- **格式**：`grep -nE '^\s*\|' writeup/WRITEUP.md` 无命中（无 markdown 表格）；正文只余 2 个非表格竖线（`|E|` 公式绝对值）。`KAGGLE_PACK` 旧“table tool / 8 columns / 11 rows”说明已删（6013754），现明确 Table 1 为 `run_table.png` 图片、必要时作第 4 张图库图；§3 图库顺序为 `architecture → score_vs_cost → failure_decomposition`，caption 编号保持 Figure 1 / 3 / 2。
- **artifacts 目录**：`git ls-tree -d origin/master artifacts` 为空；master 无 `dev artifacts` 提交。

### 11.2 §10.3 遗留项在合并后的状态

| §10.3 项 | 合并后状态 |
|---|---|
| 1 pack 旧表工具说明 | **已修**（`6013754` 合入；复核通过） |
| 2 SHA 占位/冻结口径 | **总指挥 14:15 已定口径**：final 40 位 SHA 只写 Kaggle Project Description 第一行；repo 文本在 artifact run 前定稿、run 后不回填。master `WRITEUP.md` L3/L82 的 `e18045c` 是 v3.6 harness 版本号；但 `KAGGLE_PACK.md` L24 仍有 `TODO: 40-char SHA…`、L27 仍有候选 `e18045c7854804bde446276cf9bfe76570197b3c`——**粘贴前必须由总指挥/assist 换成最终 40 位 SHA，严禁把 TODO 或候选值粘进 Kaggle**（pack 是操作文档，不在提交正文内，故不算 repo 静态 FAIL，但不是可提交状态） |
| 3 solar4/GLM 第 11 行 | solar4 已出分（见 §12）；主会话/assist 尚未决定是否并如何纳入 writeup。**若纳入，不能只加表行**：当前 §5/Figure 2/§6.5 写死 “seven rubric runs / 103 of 168 / 595 of 750 / one model family”，必须重算第 8 个 rubric run 的六桶与图，或显式限定口径为 runs 4–10；词数需重测；若 GLM 冒烟也入表，模型族数说明同步改 |
| 4 提 PR | **已合并为 `8cd2b7e`**；本 §11 即合并后 QA 复核 |

### 11.3 结论

**合并后静态复核 PASS（针对 `8cd2b7e` 的 `writeup/` 内容）**：文本、图件、词数、pack 同步、旧说明清理均与 `91408db` 复审一致；**不等于最终提交 PASS**。终验阻断项不变且新增事实：

1. 尚无合规 `google-cloud/glm-5.2` + `host_mode=true` + `commit_artifacts=true` 的 artifacts run → master 无 `artifacts/manifest.json`，A/B 段无法开始；
2. `KAGGLE_PACK` 的 SHA TODO/候选值未替换，Kaggle 描述第一行未写入最终 40 位 SHA；
3. solar4/GLM 是否入 writeup 未决（若入须重算 §5/Fig 2）；
4. Kaggle 表单 6 项/实时词数/图库/Preview 尚未实测。

## 12. solar4（run `50228665200`）独立核对（06:30 UTC）

从 `gh run download 50228665200 -R ijok86037-cyber/ple-harness -n ple-logs-50228665200 -D /tmp/solar4` 解包后读取 `results.json`、`verifier/grade.json`、`verifier/reward.json`、`deliverables/capture.json`、`attempt1/jobs/dev/.../result.json`、`artifacts/.../trajectory.json`、`harbor.log` 与 `ple_run.log`；另用 `gh run view` / `gh api` 核对步骤与 master。

### 12.1 Run 元数据

| 项 | 值 |
|---|---|
| run id / workflow | `50228665200` / `ple-kit`（workflow_dispatch，事件 `workflow_dispatch`） |
| headSha / 版本 | `b22c8ed9d00daf2d7f8b3a85501ae71a78543836`（v3.4） |
| 结果 / 时间 | **success**；created `2026-12-18T04:58:54Z`，completed `2026-12-18T06:24:08Z`（job `04:58:57Z–06:24:08Z`，约 1h25m） |
| 模型 / judge | worker `openai-compatible/deepseek-ai/DeepSeek-V3.2`；judge `deepseek-ai/DeepSeek-V3.2`（均 SiliconFlow，不是 `google-cloud/*`） |
| task / kind | `solar-supplemental-review`（dev） / rubric，`portable_weighted_rubric_equivalent` |
| score | **0.090909**（`complete=true`，`unmeasured=[]`，`date=2026-12-18T06:24:01Z`） |
| 步数 / 用时 | **75 steps**（trajectory：74 agent + 1 user；`final_metrics.total_steps=75`；`notes="serve stop condition: done"`）；task `seconds=1590` |
| tokens | input **1,157,239** / cached **1,087,616**（占 input 93.98%）/ output **25,462** → total **1,182,701**（与 trajectory `final_metrics` 一致） |
| 评分细目 | grade.json：22 条 criteria，**4 passed**（idx 13/18/19/21，权重 2+2+2+1=7），weighted **7.0 / 77.0**；`score 0.090909`、`reward.json` 同值。assist 06:26 汇报的 4/22、7.0/77、75 steps、tokens 与独立读取结果**全部一致** |
| 交付物 | capture.json 3 files：`filesystem/Bramwick_Commons_Screen_Memo.docx` 39,258 B；`verify_memo.py` 2,261 B；`verify_memo_final.py` 3,730 B；`ple_run.log`：`ok solar-supplemental-review (3 file(s), 0.3 MiB)`、runner 上 `1 of 29 dev tasks usable, 28 missing` |

### 12.2 合规与污染检查

- **不是合规 artifacts run**：v3.4 `b22c8ed`（非当前 master 的 v3.6）、worker/judge 为 `openai-compatible/deepseek-ai/DeepSeek-V3.2`（非声明的 `google-cloud/glm-5.2`）、`host_mode=false`（无 in-job proxy）、task 是 `solar-supplemental-review`。其 `artifacts/` 目录只存在于 runner 工作区/日志里，**不得**恢复或合入 `artifacts/`。
- **未污染 master**：`gh run view 50228665200 --json jobs` 显示步骤 9 `Commit artifacts: completed skipped`；`origin/master` 仍为 `8cd2b7e`；`git log origin/master` 无 `dev artifacts` 提交；`git ls-tree -d origin/master artifacts` 为空。无需 revert。
- **价值**：可作 `RESULTS.md` 第 12 行（assist 已给建议行，由 Main 更新；QA 不碰 master）；可说明 v3.4 429 等待梯子把 solar3 的崩溃变为完整跑完（solar3 0.000 → solar4 0.091）。worker 仍为 DeepSeek，故 “one model family” 暂不受影响，但若纳入 writeup 的 §5/Figure 2，必须把口径从 7 个 rubric run 扩为 8 个（重算或显式限定 runs 4–10）。

### 12.3 预算与下一 run 风险（不派 eval，仅提示）

- 总指挥 13:55 记录余额 **¥2.8625**；assist 06:26 值守记录 14:15 巡检时余额 **¥2.0684**（QA 未直接登录计费页，此数为转述，需总指挥复核）。若按 fixes 06:04 的 GLM-5.2 估算，footing 历史相近配置约 **¥2.58（#5）–¥3.15（#8）**，当前余额已低于较坏情形，且差异不足 ¥0.3；一旦中途耗尽，Run rc≠0 → Commit artifacts 跳过 → 仍无合规 artifacts。
- 触发规则：**有 in_progress 不派、余额不够不派**。QA 只读 `gh run list --limit 8`：当前最新 8 条均 completed，无 in_progress（solar4 是最新一条）。是否派 GLM 冒烟、是否加 `TOKEN_BUDGET` 硬上限或先充值，由总指挥决定；QA 不派 workflow。
- 若最终无法产出合规 `google-cloud/glm-5.2` artifacts run，则 **final commit/终验无法完成**，应在 #4 明确升级给总指挥/用户，而不是用 solar4 的 DeepSeek artifacts 替代。

### 12.4 本 QA 回合结论

- PR #7 合并后 writeup 静态复核：**PASS**（内容层，`8cd2b7e`）。
- solar4 独立核对：**数据与 assist 汇报一致，PASS；合规性 = 不可用于最终 artifacts，且确认未污染 master**。
- 最终提交 QA：**尚未开始/不能给 PASS**；等合规 GLM-5.2 artifacts run 完成、master 冻结、总指挥给出最终 40 位 SHA 后按 `qa/FINAL_QA_CHECKLIST.md` 执行。


## 13. 最终验收 — master `2e1fb7aaf4b6973af81b75313ed226eac91b1be1`（07:28 UTC，对应 #4 评论 7833389892 / 7833457097）

**结论：GO（可提交）— 0 个阻断项，1 条非阻断 warning，外加 2 条复制/表单操作前条件。** GO 是合规/验收 GO，不代表分数：dev artifacts score **0.000**，1/29 tasks usable，0 deliverable files。

### 13.1 验收对象与提交链

- `FINAL_SHA = 2e1fb7aaf4b6973af81b75313ed226eac91b1be1`；`git rev-parse origin/master` 相同；clone 后 detached checkout 工作区 clean（`git status --porcelain` 空）。
- 提交链：`a99ed6a`（solar4 + v3.4–v3.6 hashes）→ `269a4c1`（temporary dev spend guard：`TOKEN_BUDGET=420000`、`DELIVERABLE_NUDGE_AT=6,10,16,24,34`、`VERIFY_ROUNDS=0`）→ **`951bb6c`**（github-actions[bot] `dev artifacts: footing-settlement-verification`，父 `269a4c1`）→ **`2e1fb7a`**（父 `951bb6c`，MainAgent，只改 `RESULTS.md` + `submission.yaml`）。
- `git diff 951bb6c..2e1fb7a`：仅 `RESULTS.md`（26 行改动：run 13 行 L26、头部说明、观察 8）和 `submission.yaml`（10 行改动：删除 dev guard 3 行 env，回到 v3.6 a99ed6a 版），总 +23/−13；`writeup/` 零改动（`git diff 8cd2b7e..2e1fb7a -- writeup/` 为空）；无 `artifacts/` 改动；无 `local.env`/大日志/脏改动。
- `submission.yaml`：`name: lex-ple-harness`；`model_api: google-cloud/glm-5.2`；无 `model_base_url`；env 只剩 `MAX_OUTPUT_TOKENS: "16000"`、`COMPACT_AT_TOKENS: "48000"`、`REASONING_EFFORT: "high"`；`LICENSE` = Apache-2.0；根目录 `submission.yaml`、`serve.py`、`LICENSE`、`artifacts/manifest.json` 齐全。

### 13.2 run 13（`50241293502`）合规性核对

- `gh run view 50241293502`：`headSha = 269a4c1cc153e15c50076e0eb952547b7b397104`，conclusion **success**，created `06:36:07Z`，updated `07:18:01Z`；步骤 6 Write local.env、7 Start in-job model proxy (glm-5.2)、8 Run、9 Commit artifacts、10 Verifier output、11 Upload logs 均 **success**。
- 下载 `ple-logs-50241293502` 到 `/tmp/qa_run13`，独立运行 `agent/artifacts` 分支的 `verify_smoke.py`：**VERDICT: PASS**（rc=0）——
  - egress start：`allow=[]`, `exceptions=['host.docker.internal:4000']`, `forward=serve:8765`；
  - **17** 条 `allowed`（host=host.docker.internal, port=4000, reason="the evaluator's model server"）；0 refused/failed；**17** 条 closed（up 1,713,003 / down 6,735,571 bytes）；
  - `serve.log`：`listening on 8765` / `task: workdir /filesystem, model glm-5.2, 1 MCP server(s)`；
  - `results.json`：model **`google-cloud/glm-5.2`**，judge `deepseek-ai/DeepSeek-V3.2`，score **0.0**，complete true，unmeasured []，date `2026-12-18T07:17:53Z`；task `footing-settlement-verification` status ok，kind ok，measured true，seconds **444**，tokens in **496,519** / cache **338,496** / out **31,906**（合计 528,425；worker GLM 估算 ¥2.83，与 RESULTS 观察 8 的 ¥2.83 一致）。
- `grade.json`：reward 0.0，candidate `"NOT DELIVERED -- no rendering of Thelbridge_Verification_Memo_Item051_BlockC.pdf.txt"`；`capture.json` files `{}`；trajectory **21 steps**（20 agent + 1 user），`notes="serve stop condition: done"`，final_metrics 与 results tokens 一致；final_message 明说 token budget 在写 docx 前耗尽、docx 不存在。
- **manifest/提交链合规**：`artifacts/manifest.json` `format=1`，`dev_set=85ad6d96…`，`harness.model_api=google-cloud/glm-5.2`，`harness.commit=269a4c1…`，`harness.dirty=false`，`harness.tree=0b21cbf0…`，`tasks.footing-settlement-verification.tree` 与顶层 tree 相同；`manifest.created=2026-12-18T07:17:53Z`；manifest 文件记录 40 个 harness 文件（blob id）；任务 `files={}`、`final_message` blob `daed6312c50cd2ae9c2ada21bbb8fffab3ab92a0` 与最终 `final_message.md` 的 `git hash-object` **一致**；`artifacts/footing-settlement-verification/{final_message.md,trajectory.json}` 与 run 13 日志包内文件 `cmp` **逐字节一致**。
- **不是旧 DeepSeek artifacts**：模型为 `google-cloud/glm-5.2`，run 13 为当前提交链的 parent 的 artifacts；未使用 `agent/artifacts-recover`。

### 13.3 官方工具链（在 clean checkout 的 `2e1fb7a` 上）

| 检查 | 结果 | 证据 |
|---|---|---|
| `kit validate`（官方 google-research/ple kit `5cf736f` 的 `.venv`） | **PASS**（rc=0） | `ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2); egress none` |
| `kit artifacts`（同上；非 Docker） | **PASS / accepted，rc=0** | `artifacts/: 1 of 29 dev tasks usable, 28 missing`；`ok footing-settlement-verification (0 file(s), 0.2 MiB)`；`accepted=true`，`problems=[]`，`counts={ok:1, empty:0, refused:0, missing:28}`；`provenance={manifest:"ok", dev_set:"same", harness:"changed", edited:[]}`；`claimed=0.0` |
| `fixes/verify_artifacts.py`（只读调用 `agent/fixes` 分支版本） | **PASS**（rc=0，5/5） | A `google-cloud/glm-5.2`；B manifest model_api 一致；D dirty False；C 1 task tree == harness tree；E 1 of 1 tasks has payload |
| `kit check`（需 Docker 构建 + smoke） | **未运行（环境限制）** | 本 QA 云电脑无 Docker（`docker: command not found`），且官方文档要求本地 Docker daemon + 模型代理；不能伪造输出。替代证据：run 13 的真实 workflow 已 `success` 走完 build/proxy/Run/Commit artifacts/Upload logs，`verify_smoke.py` 5/5 PASS；留给有 Docker 的环境/总指挥如需可补跑 |
| `tests/test_harness_v3.py` | **8/8 PASSED**（rc=0） | 在含 `openai 3.26.1`/`websockets 15.0.1` 的 venv 运行 |
| `fixes/test_review_fixes.py` | **9/9 PASSED**（rc=0） | F1/F2/F3×2/F4/F4b/F5/F6/F10 ok；合计 **17/17** |

**`kit artifacts` 的 2 条 warnings**：
1. `28 of 29 dev tasks have no folder and count 0: …` — 预期（只跑了 1 个 dev task；28 个任务按规则计 0）。
2. **`the harness changed after these artifacts were made (changed since the run: RESULTS.md, submission.yaml): the reproduction run checks whether this harness gets similar scores`** — 关键 warning，见 §13.5。

### 13.4 artifacts 卫生 / 仓库卫生

- `artifacts/` 共 **5** 个文件、Git 跟踪 5 个、总 **181,290 B**（约 0.17 MiB；远小于 512 MiB/10,000 files 上限）：`.gitattributes` 194 B、`.gitignore` 93 B、`manifest.json` 4,311 B、`footing-settlement-verification/final_message.md` 2,022 B、`trajectory.json` 166,478 B。
- 无 symlink（`find artifacts -type l` 空）；无 LFS 指针；无文件 >5 MiB（全仓库也无 >1 MiB 文件）；`writeup/figures/*.png` 均 <1 MiB。
- `artifacts/.gitignore` 内容 = kit 写入的 `!*`（确保 artifacts 被跟踪）；`.gitattributes` = kit 写入的 `* -text -filter -ident -working-tree-encoding`（逐字节）；manifest 未被手改（`edited=[]`，`manifest=ok`）。
- 密钥扫描：`sk-…`/`gho_…`/`github_pat_…`/`AKIA…`/`PRIVATE KEY`/`hf_…`/本地 `.env`/`local.env`/cookie 文件均无命中；workflow 仅引用 `${{ secrets.* }}`；`submission.yaml`、`serve.py` 无硬编码 key；artifacts 内也无 key 样式文本。

### 13.5 唯一非阻断 warning：`harness changed after artifacts`

- 事实：manifest 记录的是运行时的 `269a4c1` 树（含临时 dev guard）；最终 `2e1fb7a` 回退了 `submission.yaml` 的 3 个 dev env 并加了 `RESULTS.md` 观察 8，所以 `harness.tree` 不匹配；`kit artifacts` 明确列出 changed files = **`RESULTS.md`, `submission.yaml`**，`provenance.harness="changed"`。
- 官方定性（`docs/artifacts.md` 的 "Warned about, then graded as it is"；而 "Refused" 列表无此项）：**不是 refused，不是 0 files 的 refused，`accepted=true`、`problems=[]`，仍照常评分**；`kit artifacts` rc=0。`verify_smoke.py` 与 run 13 日志证明 artifacts 确实由声明模型 `google-cloud/glm-5.2` 在同一 `serve.py` 的 v3.6 上用 `eval/run.py` 导出，无手改。
- 风险披露：`docs/rules.md` fair-play 要求 artifacts 来自所提交 harness；严格审核者可能把 env 差异视为“harness 不同”，但官方工具只给 warning 并说 “the reproduction run checks whether this harness gets similar scores”。**QA 判定：非阻断，GO 基于总指挥已知情并决定回退 dev guard 的前提；该风险应由总指挥在提交记录中保留说明（不隐藏 warning）。** 若要求 0 warning，唯一办法是 final 保留 guard（不可取）或重跑，而当前账户已透支，不能重跑。

### 13.6 Writeup / 图件 / 封面 / SHA 填写

- **writeup 状态**：`writeup/WRITEUP.md` 与 8cd2b7e 完全相同（最终 commit 未改 writeup/）；冻结 v3.6（1950 词口径）。
- **词数（clean checkout 重算，去 HTML 注释/去尾部 `---`，保守含 H1）**：A 空白 **1950** / B 表格展开 **1950** / C 正则 **1966**；H1 19 词 → 去 H1 实际正文 **1931**，+1 行 40 位 SHA = **1932**；`KAGGLE_PACK` 描述正文 1931，与 WRITEUP 去 H1 `equal_body=True`（12,824 chars 逐字一致）。Title **78/80**，Subtitle **125/140**。
- **图件**（4 正文图 + cover 全部存在、≤1 MB、sha256 与 91408db 相同）：
  - `writeup/figures/architecture.png` 3200×2520，877,291 B，`f6b19075…98c8c8`，正文 `![Architecture…](figures/architecture.png)` L15；
  - `writeup/figures/run_table.png` 3279×1300，364,610 B，`c7e774b3…fff915`，正文 `![Table 1](figures/run_table.png)` L29；
  - `writeup/figures/failure_decomposition.png` 3300×1600，473,855 B，`a114f602…e21eb0`，正文 L48（Figure 2）；
  - `writeup/figures/score_vs_cost.png` 3300×1240，367,832 B，`2ae0dc1e…a3c221`，正文 L74（Figure 3）；
  - `writeup/cover_560x280.png` **560×280**，72,816 B，`66219acc…4501d0`（Card/Thumbnail 槽位用）。
- 格式：无 markdown 表格行（`^\s*\|` 0 命中；正文只有 `|E|` 的 2 个非表格竖线）；四张图按正文位置引用；Table 1 = 图片，Figure 1/3/2 编号与 pack §3 图库顺序（architecture → score_vs_cost → failure_decomposition）一致。
- **SHA 填写位置（按总指挥 15:35 决定）**：
  - 定稿最终 40 位 SHA = **`2e1fb7aaf4b6973af81b75313ed226eac91b1be1`**，只写 Kaggle Project Description **第一行**；
  - master `2e1fb7a:writeup/KAGGLE_PACK.md` L24 **仍是 `TODO: 40-char SHA …`**（总指挥决定不合分支、不改 master，避免 HEAD 变化），L27 仍是候选 `e18045c7854804bde446276cf9bfe76570197b3c`、L56/L135 仍是 `e18045c`（v3.6 版本号）；
  - **以 `agent/artifacts-sha` 分支 `14307bb9db8414dd1e5a79dfc1eab0abc3afe04e` 为复制指引**：该分支基于 `2e1fb7a`，`git diff 2e1fb7a..14307bb` 仅 1 文件 1 行——`KAGGLE_PACK.md` L24 `TODO…` → **`2e1fb7aaf4b6973af81b75313ed226eac91b1be1`**（40 位、等于 final SHA）。**粘贴 Kaggle 时必须用该行；绝不能贴 master 的 TODO 或 L27 候选 `e18045c…`**；分支其余旧短 SHA 按总指挥决定保留，只作 v3.6 harness 版本号。
- **scope 备注（非阻断）**：writeup 冻结在 runs 1–10 的消融口径（§1 明写 Runs 1–10；§3 rubric runs 4–10；§6.5 “seven rubric runs, three checks runs, one model family” 指 runs 1–10）；最终 `RESULTS.md` 新增的 run 12 solar4 (v3.4 DeepSeek 0.090909) 与 run 13 (GLM-5.2 0.000) 未并入 Table 1/Figure 2，系总指挥 15:22 “writeup 不动”决定；writeup 没有虚构 run 13 数据，失败分解 595/103 六桶仍与 runs 4–10 一致。注意者：Table 1 表注 “verbatim from RESULTS.md” 仅指所列表行；如组织方要求“所有 runs 必须列全”，这是唯一可能的表述争议点，但非工具/事实错误。

### 13.7 最终判定（go/no-go）

- **GO（可提交 `2e1fb7aaf4b6973af81b75313ed226eac91b1be1`）**：A 冻结/提交链 PASS（A2 以“已知情接受 harness-changed warning”通过）、B 工具链 PASS（`validate`、`artifacts accepted`、`verify_artifacts` 5/5、17/17 tests、`verify_smoke` 5/5；`kit check` 因无 Docker 未运行，已披露）、C writeup 全 PASS（1950/1950、4 图 + 560×280 封面、字数/标题/副标题/格式/图序均过）、D Kaggle 表单尚未由 QA 实测（由总指挥/用户操作）。
- **提交流程的 2 条硬条件**（不是 repo 阻断）：① Kaggle 描述第一行只填 `2e1fb7aaf4b6973af81b75313ed226eac91b1be1`（取 `14307bb` 的分支 pack 行；不复制 master TODO 或候选 e18045c）；② 接受并记录 `harness changed after artifacts` warning，不再改 master/writeup（任何新 commit 都会改 SHA）。
- **不可声称**：dev score 0.000（1/29 usable，0 files）——GO 仅为合规验收 GO，不是竞赛成绩 GO；Kaggle 6 项表单/实时词数/Preview/Submit 仍待用户与总指挥完成。
- 欠费事故（账户 -¥0.9190）与不再调用硅基流动：QA 知悉，与本 GO 判定独立。

## 14. Stage 2 QA 初查（2026-12-18 09:40 UTC）— 详见 `qa/STAGE2_QA_CHECKLIST.md`

- **现场变动**：只读 fetch 发现 `origin/master` 已由 `2e1fb7a` fast-forward 到 **`e5db1f1`**（父=`2e1fb7a`，09:37:04 UTC），截至最后 Issue #4 评论（7836490307）无总指挥合并公告；Stage 1 已提交 Writeup 首行仍 `2e1fb7a…`，请总指挥确认并在 Stage 2 重交时同步 SHA。
- **审计对象**：`e5db1f1` clean archive / clean git worktree（`agent/stage2-fixes` 与现 `origin/master` 同 SHA）；官方 kit `5cf736f`；本地无 Docker。
- **三块产出**：Minimum Requirements 4 条门槛清单（MR-1..MR-4）+ Stage 2 容器/构建/协议/运行时 12 条可测清单（S2-01..S2-12）+ 硬编码 SiliconFlow 端点/key 只读审计（§3），均写入 `qa/STAGE2_QA_CHECKLIST.md`。
- **独立核验**：`kit validate` rc=0 `ok: lex-ple-harness, google-cloud/gemini-4-neon (Gemini 4 Neon); egress none`；`kit artifacts --json`（clean worktree）accepted=true、problems=[]、`ok=1 / empty=0 / refused=0 / missing=28`、warning 28 missing + harness changed（8+ 文件；manifest commit 269a4c1）；离线测试 `test_harness_v3` ALL PASS、`test_review_fixes` 9 项 PASS、`test_stage2_env` 6/6 PASS（0.0.0.0:PORT WS 1.46 s）、`stage2_smoke` OK（bind 1.51 s、4 model calls、model id `gemini-4-neon`、effort high、max_completion_tokens 65536、output/answer.txt 13 B）；本地 `uv` 模拟 install 15 packages，venv 26 MB + src 3.2 MB。
- **硬编码审计结论**：`serve.py` 无 SiliconFlow/外部端点/key（唯一 URL 为 Apache 注释；只读 `MODEL_NAME`/`MODEL_BASE_URL` fallback `OPENAI_BASE_URL`/`MODEL_API_KEY` fallback `OPENAI_API_KEY`）；`taskbridge.py` 与官方 sample 字节一致（仅 127.0.0.1 本地回调，绑 `0.0.0.0:$PORT`）；`submission.yaml` 为 `google-cloud/gemini-4-neon`、无 `model_base_url`、1,973 B；workflow 无 SiliconFlow/in-job proxy/host_mode，在线 `check/eval` 缺 `MODEL_PROXY_URL` 即 exit 2；官方 `key_lines()` 全树 0 命中。历史文档仍提 SiliconFlow 不执行；旧 artifacts manifest/trajectory 的 `glm-5.2`（run 13）须替换。
- **当前判定：Stage 2 NO-GO / 待补件**（局部 PASS 不等于总 GO）：① `kit check --rebuild --cancel-test` 未跑（QA 无 Docker；需合规 `MODEL_PROXY_URL/KEY`，不得硅基流动），未打印 `ready to submit`；② artifacts 仍 1/29 usable、0 交付文件、28 missing，旧 run 13 产物需用免费合规路线重跑替换；③ Stage 2 Writeup 未按 29 题跨模型/失败分解/score-vs-budget 重写重交；④ `harness.py` 不存在但 `serve.py` 为官方 kit 入口且 validate 通过，待总指挥确认是否需薄入口；⑤ `origin/master` 突变需确认。
- **红线**：本轮未调用硅基流动、未 dispatch workflow/eval、未改 master/writeup/artifacts/他人分支、未点 Submit。


## 15. Stage 2 dev 运行态审计 — `aed1ad5`（2026-12-18 10:30 UTC）

**对象**：`origin/master` = `origin/stage2-artifacts` = `aed1ad59a5149eef1bf9650155389d0122e84c3d`（父 `e5db1f1`）；`git diff e5db1f1..aed1ad5` = `submission.yaml` 1 行 + `.github/workflows/ple-kit.yml` 139 行（+110/−31）。总指挥 09:58 UTC 公告（comment 7836975676）确认：dev 期 `model_api` 暂改 `google-cloud/gemma-4-26b`，29/29 后切回 `google-cloud/gemini-4-neon`。

### 15.1 独立核验（全部 rc=0）

- `kit validate`（clean worktree @ aed1ad5）→ `ok: lex-ple-harness, google-cloud/gemma-4-26b (Gemma 4 26B A4B); egress none`。
- `kit artifacts --json`（clean worktree）→ `accepted=true`、`problems=[]`、`counts={ok:1,empty:0,refused:0,missing:28}`；warnings = 28 missing + `harness changed`（changed since the run: `.github/workflows/ple-kit.yml, README.md, RESULTS.md, fixes/stage2_changes.md, serve.py and 3 more`）；`provenance={manifest:"ok", dev_set:"same", harness:"changed", edited:[]}`。
- 四个离线测试：`test_harness_v3` ALL PASSED、`test_review_fixes` rc=0、`test_stage2_env` 6/6 OK、`stage2_smoke` OK。
- **真实 CI 证据**：workflow run `50275846644`（head `aed1ad5`，`command=validate`）**success**（28 s）；步骤 2–6 成功、7 `Start in-job model proxy` skipped（非 check/eval）；`ple_run.log` 末行 = `ok: lex-ple-harness, google-cloud/gemma-4-26b (Gemma 4 26B A4B); egress none`。→ 新 workflow 的离线路径在 GitHub Actions 上确已跑通（补 S2-11 的 CI 执行证据）。
- 新 workflow 静态：secrets 仅 `HF_TOKEN` + `LOCAL_MODEL_KEY`；无 SiliconFlow / `api.siliconflow.cn` / `zai-org` / `MODEL_API_KEY` / `JUDGE_*` / `host_mode`；`upstream_url` 为 dispatch 输入（无硬编码端点）；proxy 步骤含 fast-fail（`$UPSTREAM_URL/models` 非 200 退出）+ `alias` 与 `alias-judge` 双 smoke；`Commit artifacts` 只 `git push origin HEAD:refs/heads/$TARGET_BRANCH`（默认 `stage2-artifacts`）；`Upload logs` 增收 `proxy.log`。
- kit 源码交叉核实：`kit/check.py:model_endpoint()` 将 localhost 改写为 `host.docker.internal` 并把 `host:port` 加入 egress allowlist；`eval/run.py:518-520` 在 judge 经 `MODEL_PROXY_URL` 时追加 `JUDGE_SUFFIX="-judge"`。→ 与 workflow 的 `MODEL_PROXY_URL=http://localhost:4000` + `JUDGE_MODEL=gemma-4-26b` + `gemma-4-26b-judge` 路由一致。

### 15.2 发现

| ID | 级别 | 内容 | 处置 |
|---|---|---|---|
| F1 | **P1（最终提交门禁）** | `submission.yaml` 头部注释仍写 `google-cloud/gemini-4-neon` + ple-bench 排行榜（27 行前），正文已是 `google-cloud/gemma-4-26b`；切回时若只改一行、漏改注释，或误把 dev 状态提交，均会造成声明与实际不一致 | QA 最终门禁强制四项：`grep '^model_api:'`=`google-cloud/gemini-4-neon`；头部注释同值；`kit validate` 输出 gemini-4-neon；Writeup 首行 40 位 SHA=最终 commit |
| F2 | **P1（规则文本冲突，需决策留痕）** | kit `docs/rules.md`（上游 `8320f04`，2026-11-09，早于 Stage 2）：「artifacts must be exported ... running the `model_api` declared in `submission.yaml`」「do not ... with another model」「The `model_api` ... must match the model your harness actually calls」。竞赛页（截图 OCR）：「本地开发期间...使用任何自托管的开放权模型或个人 LLM 订阅/API 密钥」「在提交之前切换到目标模型（在本地或个人 API 模型上生成之后）**不会让你被淘汰**，而且只要你在写作中记录了自己用了哪种本地模型和裁判设置...主办方将与官方裁判重新评分」 | 现行计划符合**竞赛页**、与 kit 旧文本表面冲突。缓解三件套：① Writeup 逐字披露 dev 模型（自托管 Gemma 4 26B A4B / llama.cpp / Kaggle T4×2 / ctx 262144）+ judge（同权重 `gemma-4-26b-judge`）+ 官方重评差异；② artifacts 确由 `eval/run.py` 从所提交的同一 harness 导出（唯一差异为 `submission.yaml` 的 `model_api` 一行）；③ **零风险备选**：最终仍声明 `google-cloud/gemma-4-26b`（artifacts 与声明完全一致，无任何文本冲突），代价是排行榜 hidden 均分 0.401 vs 0.507。**决策权在总指挥，QA 要求将选择与理由写入 #4 并在 Writeup 披露** |
| F3 | P2（硬化） | `Commit artifacts` 的 `target_branch` 为自由输入，误传 `master` 会把 artifacts 直接推到 master | push 前加守卫：`case "$TARGET_BRANCH" in master|main) exit 1;; esac` |
| F4 | P2（操作） | `checkout ref: ${{ inputs.target_branch }}` 使 `validate`/`test` 也检出该分支；若 master 前进而 `stage2-artifacts` 未同步，离线校验测的是旧树 | 每次离线 dispatch 显式 `target_branch=master`，或保持两分支同步（当前同 SHA） |
| F5 | P3（卫生） | `gh secret list` 仍见 `MODEL_API_KEY`（SiliconFlow 时代）；新 workflow 已不引用，但为落实红线建议删除（不可逆，需总指挥操作）。`mtest.yml`（GITHUB_TOKEN 打 `models.github.ai`）与 `smoke.yml` 为遗留调试 workflow | 在 29/29 artifacts **之前**清理，避免之后改树扩大 `harness changed` 清单 |
| F6 | **P2（就绪前置）** | `LOCAL_MODEL_KEY` **尚未设置**（`gh secret list` 仅 `HF_TOKEN`、`MODEL_API_KEY`）→ 当前 `check`/`eval` 会被 fast-fail（`secret LOCAL_MODEL_KEY is not set`） | 总指挥在 Kaggle 打印 KEY 后 `gh secret set LOCAL_MODEL_KEY`，再派 `check` |

### 15.3 结论

- **dev 运行态**：静态 + 离线 + CI validate **PASS**；在 F6 关闭后可跑 `command=check`，但 `kit check` 的 build / serve / smoke / mcp / cancel 属**首次真实执行**，QA 仍需 `check.json`、`build.log`、`serve.log`、`egress.log` 与 `ready to submit` 输出才算过。
- **最终提交态**：**NO-GO**（F1 未切回、artifacts 仍 1/29 且 0 交付文件、Writeup 未按 Stage 2 重写、最终 SHA 未产生）。

## §16 master `9d3af53` 复核 + B0 三步前的交付物体量风险

**master 现状（12-18 18:35 CST）**：`origin/master` = `origin/stage2-artifacts` = `9d3af53a8ac69a0633f35bc8ed702c79dab6cac5`，即 ff 合入 `agent/stage2-llama-compat` 后的树。QA 已在本地对该树跑过 7 个离线测试全绿、`kit validate` ok、`kit artifacts` accepted（missing=28 未变）。

**P0 两条已被合入消化**：P0-1（llama.cpp 上下文 400 致死）与 P0-2（`command=test` 因 `working-directory` 指向未克隆目录而必失败）都随 `9d3af53` 消失；QA 的 A/B 证据保留在 §9.1 作为回归基线——以后若 `serve.py` 的 `WINDOW_RE`/`PROMPT_RE` 再被改动，用 `tests/ctx400_smoke.py` 对 master 直接跑即可判定。

**B0 三步的任务 id 已核对**（`eval/dev_set.yaml`）：

| 步 | 任务 | grading | 交付物 | final_message |
|---|---|---|---|---|
| 2 | `data-hall-mep-routing` | checks | 单文件 `/app/files/…/output/solution.py` | false |
| 3 | `footing-settlement-verification` | rubric | `/filesystem/`、`/app/output/`、`/app/tools/.apps_data/` | true |

**风险（P2，但第 3 步就可能踩）**：13 个 rubric 题的 `deliverables` 里带 `/filesystem/`（另有 `/app/output/`、`/app/tools/.apps_data/`），而 `docs/artifacts.md` 的硬上限是 **单题 256 MiB / 2,000 个交付文件**，全量 **512 MiB / 10,000 文件**（单文件 95 MiB）。导出器只收"harness 创建或修改过的文件"，但工程类工具（`dc_structural` 一类）常在 `.apps_data/` 里写缓存，很容易把单题文件数顶穿。

**建议**：
1. 第 3 步 `commit_artifacts` 保持 **false**，只验 judge 连通；真正导出放到 29 题批量时。
2. 批量期间每完成一题就量一次：`du -sh artifacts/<task>` 与 `find artifacts/<task> -type f | wc -l`，对照 256 MiB / 2,000。
3. 若某题超限，**不要**事后从 `artifacts/` 里删文件（会改 folder digest，`provenance.edited` 变非空，官方按异常处理）；正确做法是在 harness 侧把缓存/临时目录指到非交付路径（`/tmp` 或 `$HOME`）。

（本条不改变 Stage 2 的 NO-GO：`kit check` 仍未跑、artifacts 仍 1/29、Writeup 未重写、未切回 `gemini-4-neon`。）

## §17 路线 A 裁决后的 QA 复核（2026-12-18 19:00 CST）

总指挥在 #4 裁决 **路线 A**：`model_api` 冻结 `google-cloud/gemma-4-26b`，不再切回 `gemini-4-neon`；理由是 Stage 2 分数取决于 serve.py 在隐藏题上的稳定性，而非声明模型强弱，且 manifest 与 submission 逐字一致可省掉全部解释成本。QA 据此：

1. 把 `qa/stage2_gate.sh` 的默认期望模型从 `gemini-4-neon` 改为 `gemma-4-26b`，并在脚本头注明裁决来源。
2. 对候选 `67aa57b` 复跑门禁：**pass=13 / fail=4**。4 条 FAIL = 头部注释仍写 gemini（新暴露，代码侧唯一）、artifacts 1/29、交付形态 28 题缺失（G-F 同一根因拆成两条）。
3. 新发现两处"照 gemini 配的"残留，均建议在 29 题导出前修：
   - `submission.yaml` 头部仍宣称 gemini 为 chosen、并列 1,048,576 上下文与 $3/$15（gemini 参数），与冻结值矛盾，且在文件第一屏；
   - `COMPACT_AT_TOKENS 200000 + MAX_OUTPUT_TOKENS 65536 = 265,536 > 262,144`（自托管窗口），compaction 边界必吃一次 400，靠 `9d3af53` 的修复才活下来；建议 `COMPACT_AT_TOKENS=180000`。
   - 附带：`REASONING_EFFORT=high` 在 Gemma 模板上每任务一次 400（`llama400_smoke` 的 "1 rejected" 即此），建议删除该 env。
4. 时序要求：以上三处必须在 artifacts 批量导出**之前**落地，否则 `manifest.harness` 摘要变 `changed`，终验要多一条解释。

**状态**：Stage 2 仍 NO-GO（G-F artifacts、G-G writeup 未完成；G-H 已由路线 A 关闭；G-I 待定稿）。`kit check` 链路已由 run `50277671015` 证明可行（替身上游），真 Gemma 的质量待 Kaggle GPU。
