# 独立 QA 报告 — T5 Writeup 草稿（v3.6）

- **QA session**: `38461066311196674`（分支 `agent/qa`，目录 `qa/`）
- **审计时间**: 2026-12-18 05:45 UTC（13:45 CST）；**增补 05:52 UTC**（纳入总指挥 13:48 词数最严口径指令、`agent/assist` 当前 tip `bf74819` 状态）
- **审计对象状态**: `b57cd7a` → `d3cc8c0` → `3f05548`（B2 已修）→ `bf74819`（新增 `WRITEUP_strict.md` 备用稿，主稿仍为原稿）
- **基线**: `origin/master` = `e733078`；数字口径 = `RESULTS.md`（master）
- **被审对象**: `agent/assist` `b57cd7a`（总指挥指定的审计对象），并追踪到审计期间 tip `d3cc8c0` → `3f05548` → `bf74819`；本报告标注各版本差异
- **范围**: 只读审计；未改 `writeup/`、`artifacts/`、`serve.py`、`master` 或任何他人分支

## 0. 结论

**状态（截至 `bf74819`）：B2 已修；仍有 2 个必须先修的内容问题（B1、B3），且主稿在最严词数口径下超限（见 §1 增补）——仍不建议直接合入 `writeup/`。SHA/新 run 是“冻结前 gate”。**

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

`solar4`（run 50228665200）与预算受限的 GLM-5.2 smoke 目前 **in_progress / 未定**。若出分后要加行，必须同时检查：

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