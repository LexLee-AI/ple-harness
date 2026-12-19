# Stage 2 成本账 — list price（google-cloud/gemini-4-neon，$3/$15 per M in/out）

- 编制：QA 会话 `38461066311196674`
- 时间：2026-12-19 07:15 UTC（D-01 之后；派工 07:20Z）
- 派工依据：`analysis/WIN_PLAN.md`（master，07:10Z）§2 L4 成本 + §4「[QA] 更新目标口径 + 成本账（list price，逐题 tokens × 单价）」；`submission.yaml` 已改 `google-cloud/gemini-4-neon`（PR #16 → master `018016f`）。
- 本账只看 dev artifacts 的 **token 用量 × 声明模型 list price**；dev 实际跑的是 NVIDIA nemotron 免费层（$0）。Stage 2 官方会用声明模型重跑（3 × 56 = 168 task runs），那部分成本由主办方计——本账用于「自家成本上限 + Pareto 成本口径 + 终版 sweep 可比性」。

## 0. 口径与公式

- 单价（WIN_PLAN 原文）：**input $3 / 1M tokens，output $15 / 1M tokens**。
- `cost(task) = total_prompt_tokens × 3 / 1e6 + total_completion_tokens × 15 / 1e6`
  - `total_prompt_tokens` **已包含** `total_cached_tokens`（cached 是 prompt 的子集，不另外加）。
  - 默认 **cached 不折价**（全按 $3/M 计）＝ 保守上界，严格对齐 WIN_PLAN 的「$3/$15 per M in/out」；`--cached-fraction` 仅做敏感性（§2）。
- 数据源（逐题）：`origin/stage2-artifacts`（commit `164c3be`）的 29 题 artifacts：
  - `artifacts/manifest.json` → `tasks[task].reward`、`harness.tree`、`harness.model_api`；
  - `artifacts/<task>/trajectory.json` → `final_metrics.{total_prompt_tokens,total_cached_tokens,total_completion_tokens,total_steps}`（与 `RESULTS_S2.md` 逐题表逐位一致）。
  - 该批 manifest：`created = 2026-12-18T23:58:29Z`；`harness.model_api = google-cloud/gemma-4-26b`（D-01 之前的旧声明模型）；`harness.tree = 0b139397284c…`（29 题同一 tree）；`dirty = false`。
- 复算脚本（本 commit 新增）：`qa/cost_account.py`
  ```bash
  python3 qa/cost_account.py <artifacts_dir> --expect-tasks 29            # 逐题表 + 汇总（默认 flat list price）
  python3 qa/cost_account.py <artifacts_dir> --expect-tasks 29 --json     # 机器可读
  python3 qa/cost_account.py <artifacts_dir> --cached-fraction 0.25       # 敏感性（不是官方价）
  ```
  缺 `trajectory.json` / `final_metrics` 或任务数 ≠ `--expect-tasks` 时退出码 1（不静默放绿）。

## 1. 29/29 baseline（v3.8 sweep，nemotron worker+judge；flat list price）

**总计 $631.82；均 $21.79/task；中位 $17.84；最小 $1.74（shoring-design-verification）；最大 $59.93（data-center-site-model，reward 0）。**
输入 $574.46（90.9%）+ 输出 $57.36（9.1%）；**cost / reward-point = $160.86**（mean cost ÷ mean reward 0.1354）。
tokens：prompt 191,487,486（cached 175,923,264 = 91.9%）+ completion 3,823,990；steps 3,100。

- **6 个零分题花了 $285.44 = 总成本的 45.2%**（data-center-site-model 59.93 / data-hall-mep-routing 57.73 / foundation-strategy 55.90 / data-hall-mep-routing-offset 52.05 / heat-rejection-life-cycle-cost 38.43 / wind-diaphragm-shear 21.40）。
- 最贵 5 题 = 总成本 42.8%；其中 4 个 reward = 0、第 5 个（mv-conveyance-study）0.0488。
- 最划算：`pre-application-capacity-response` $4.15 → 0.6154（0.148 reward/$）、`fire-solve-convergence` $7.95 → 0.9147（0.115/$）、`shoring-design-verification` $1.74 → 0.1311、`footing-settlement-verification` $6.86 → 0.3871（0.056/$）。
- 最贵低分：`mv-conveyance-study` $44.96 → 0.0488（$922/reward-point）、`lv-cable-sizing` $41.35 → 0.0447（$926/pt）、`division-26-specifications` $20.69 → 0.0323（$641/pt）。
- 与 `RESULTS_S2.md` 的 ρ(reward, prompt) = −0.62 一致：**花 token 最多的题拿分最少** → 成本项的主要杠杆不是「多跑」而是 M7 预算闸（砍掉 6 个 0 分题的长尾 ≈ 省 45%）。
- 168-run 投影：$21.79 × 168 ≈ **$3,661**（flat list price；官方重跑 56 hidden × 3 次，量级参考，不是账单）。

### 1.1 逐题表（按 cost 降序；`$/reward pt` 为空 = reward 0）

| # | task | domain | grading | reward | steps | prompt tok | cached tok | compl tok | cost $ | $/reward pt |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `data-center-site-model` | Civil | checks | 0.0000 | 203 | 17,283,227 | 16,437,696 | 538,437 | 59.93 | — |
| 2 | `data-hall-mep-routing` | Mechanical | checks | 0.0000 | 171 | 18,833,925 | 17,937,216 | 82,131 | 57.73 | — |
| 3 | `foundation-strategy` | Civil | checks-judge | 0.0000 | 211 | 17,008,527 | 15,174,720 | 325,239 | 55.90 | — |
| 4 | `data-hall-mep-routing-offset` | Mechanical | checks | 0.0000 | 194 | 16,763,923 | 16,249,728 | 117,084 | 52.05 | — |
| 5 | `mv-conveyance-study` | Electrical | checks | 0.0488 | 170 | 12,796,817 | 11,115,456 | 438,194 | 44.96 | 922.1 |
| 6 | `lv-cable-sizing` | Electrical | checks-judge | 0.0447 | 173 | 12,538,784 | 10,874,688 | 248,687 | 41.35 | 925.5 |
| 7 | `heat-rejection-life-cycle-cost` | Mechanical | checks | 0.0000 | 168 | 11,435,717 | 10,300,224 | 274,585 | 38.43 | — |
| 8 | `frame-extension-method` | Civil | checks | 0.1217 | 123 | 9,761,040 | 9,155,520 | 110,262 | 30.94 | 254.2 |
| 9 | `eor-review-corrections` | Structural | checks-judge | 0.0604 | 101 | 7,941,720 | 7,465,920 | 153,223 | 26.12 | 432.6 |
| 10 | `cooling-water-flush-plan` | Mechanical | checks | 0.0528 | 99 | 6,449,026 | 5,446,848 | 183,757 | 22.10 | 418.8 |
| 11 | `wind-diaphragm-shear` | Structural | checks | 0.0000 | 113 | 6,414,735 | 6,126,912 | 144,052 | 21.40 | — |
| 12 | `division-26-specifications` | Electrical | checks | 0.0323 | 95 | 6,331,935 | 5,780,544 | 113,127 | 20.69 | 641.0 |
| 13 | `roof-deck-design` | Structural | checks | 0.0714 | 114 | 6,195,233 | 5,862,912 | 116,293 | 20.33 | 284.6 |
| 14 | `data-hall-device-takeoff` | Electrical | checks | 0.1565 | 109 | 5,817,050 | 5,453,184 | 115,397 | 19.18 | 122.6 |
| 15 | `solar-witness-test-package` | Electrical | rubric | 0.2687 | 131 | 5,657,328 | 5,222,976 | 57,868 | 17.84 | 66.4 |
| 16 | `seismic-diaphragm-shear` | Structural | checks | 0.0824 | 94 | 5,244,400 | 4,908,288 | 115,085 | 17.46 | 212.0 |
| 17 | `permission-to-operate-memo` | Electrical | rubric | 0.0682 | 113 | 5,265,470 | 4,891,392 | 65,931 | 16.79 | 246.2 |
| 18 | `backfeed-energization-reply` | Electrical | rubric | 0.0492 | 93 | 2,843,398 | 2,663,232 | 43,412 | 9.18 | 186.7 |
| 19 | `les-mesh-resolution` | Mechanical | rubric | 0.2683 | 101 | 2,463,126 | 2,221,824 | 51,869 | 8.17 | 30.4 |
| 20 | `fire-solve-convergence` | Mechanical | rubric | 0.9147 | 50 | 2,382,285 | 2,202,816 | 53,449 | 7.95 | 8.7 |
| 21 | `fire-test-validation-memo` | Mechanical | rubric | 0.2019 | 66 | 2,165,038 | 1,962,048 | 89,703 | 7.84 | 38.8 |
| 22 | `footing-settlement-verification` | Civil | rubric | 0.3871 | 69 | 2,027,225 | 1,755,072 | 52,024 | 6.86 | 17.7 |
| 23 | `emergency-spillway-check` | Civil | rubric | 0.1351 | 54 | 1,807,544 | 1,548,096 | 54,998 | 6.25 | 46.2 |
| 24 | `engineers-estimate-check` | Civil | rubric | 0.0652 | 36 | 1,429,971 | 1,199,616 | 100,489 | 5.80 | 88.9 |
| 25 | `landscape-sheet-revision` | Civil | rubric | 0.0260 | 56 | 1,605,706 | 1,438,272 | 42,019 | 5.45 | 209.7 |
| 26 | `pre-application-capacity-response` | Electrical | rubric | 0.6154 | 52 | 1,198,264 | 1,015,872 | 36,964 | 4.15 | 6.7 |
| 27 | `fill-compaction-acceptance` | Civil | rubric | 0.0741 | 44 | 672,600 | 578,688 | 41,545 | 2.64 | 35.7 |
| 28 | `solar-supplemental-review` | Electrical | rubric | 0.0519 | 65 | 667,869 | 547,008 | 39,012 | 2.59 | 49.8 |
| 29 | `shoring-design-verification` | Civil | rubric | 0.1311 | 32 | 485,603 | 386,496 | 19,154 | 1.74 | 13.3 |
| | **total / mean** | | | **mean 0.1354** | **3,100** | **191,487,486** | **175,923,264** | **3,823,990** | **631.82 / 21.79** | **160.86** |

- 复算校验：prompt 合计 191,487,486、cached 175,923,264、completion 3,823,990、steps 3,100，与 `RESULTS_S2.md` 逐位相同；cost 合计 $631.82。

## 2. 敏感性：cached 输入若折价（**非官方价，只作参考**）

| cached 计费 | total $ | mean/task $ | median $ | max $ |
|---|---:|---:|---:|---:|
| **1.0（口径默认，flat list）** | **631.82** | **21.79** | 17.84 | 59.93 |
| 0.25 | 235.99 | 8.14 | 6.42 | 22.94 |
| 0.10 | 156.83 | 5.41 | 4.21 | 15.54 |

- prompt 里 91.9% 是 cached（175.9M / 191.5M），所以 cached 折价与否 ×4 倍差异。**没有任何官方确认 gemini-4-neon 的 cached 价** → 写成本时必须给 tokens 原值 + 写明口径；对外只报 flat list price 口径。

## 3. v4 样本成本（run `50446885016`，2 题，**INVALID**，仅记成本）

| task | reward | steps | prompt | cached | completion | cost $ | 同题 v3.8 cost $ |
|---|---:|---:|---:|---:|---:|---:|---:|
| `footing-settlement-verification` | 0.1774 | 104 | 3,747,844 | 3,427,776 | 86,513 | 12.54 | 6.86（+83%） |
| `fill-compaction-acceptance` | 0.0370 | 104 | 987,883 | 827,904 | 45,889 | 3.65 | 2.64（+38%） |
| **mean** | 0.1072 | 104 | 2,367,864 | 2,127,840 | 66,201 | **8.10** | 4.75（+70%） |

- 这个 run 被 429 污染 + v4 层对 footing 未生效（见 checklist §24.5），**不能当 G1 / 成本基线**；只说明 429 重试 + 多出的 v4 轮次会把 token 推高（该 run 的增量在 token 里含重试与冗长轨迹）。

## 4. 终版 sweep 必须记（QA 验收硬项，缺一不签）

1. `manifest.created`、`harness.tree`、`harness.model_api`、commit 40-hex。
2. 逐题 29 行：prompt / cached / completion / steps（直接来自 `trajectory.json final_metrics`，不许手填）。
3. 逐题 cost 与 **mean / median / max cost/task**、input/output 拆分、cached 口径（默认 flat = cached 全价；若换口径必须写明）。
4. token 合计 + cached share（%）。
5. 复现命令与输出：`python3 qa/cost_account.py artifacts --expect-tasks 29`（贴原文）。
6. 与 v3.8（本文件 §1）同比：Δmean cost/task、Δprompt/task、Δsteps/task。
7. zero-reward spend 单列（v3.8 = $285.44，45.2%）。
8. 若 M7 预算闸上线：记录触发次数 / 被截的题 / 截后 reward 与 cost。

## 5. 还不能写进 Writeup 的成本表述（黑名单）

1. 「每题 $21.79 是 Google 实际账单」→ 是按声明模型 list price 的换算；dev 实际是 NVIDIA 免费端点（$0）。
2. 「cached 折后 $8.14/task」→ 没有官方 cached 价确认，只能当敏感性备忘。
3. 「v4 比 v3.8 成本高 70%」→ 50446885016 是 INVALID run（429 污染）。
4. 「M7 已把成本控制在 <$x/task」→ M7 尚未实现（worker 在做，12/24 检查点）。
5. 「成本已被 Pareto 支配/不支配」→ 要等终版 sweep 的 mean cost/task 才能说。
