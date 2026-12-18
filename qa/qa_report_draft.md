# 独立 QA 报告 — T5 Writeup 草稿（v3.6）

- **QA session**: `38461066311196674`（分支 `agent/qa`，目录 `qa/`）
- **审计时间**: 2026-12-18 05:45 UTC（13:45 CST）；**增补 05:52 UTC**；**复审 06:05 UTC（agent/assist = `91408db`，3 个 must-fix 全部 PASS）**；**增补 06:32 UTC：PR #7 合并后复核（master `8cd2b7e`）+ solar4（run 50228665200）独立核对（§11–§12）**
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

