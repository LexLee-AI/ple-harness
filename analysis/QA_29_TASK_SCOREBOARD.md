# QA · 29 题 0.60 记分板（29-task ≥0.60 scoreboard） — **v5**

**维护**：QA（值守） · **基线 master**：`42d45a52`（LexLee-AI/ple-harness，PR #98 合并后） · **更新**：2026-12-22 20:24Z

**目标（用户 15:01Z 新令 / lead 15:05Z 楼 7955897159）**：29/29 任务全部 ≥ 0.60。

## 口径

- **grading**：rubric 14 / checks 12 / checks-judge 3（`writeup/sweep29.json` / PR #84 `serve.RUBRIC_TASKS`）。
- **v3.8**：v3.8 29 题 sweep（Nemotron），`writeup/sweep29.json`（mean 0.1354；≥0.60 = 2/29）。
- **v4 当前（25 题有分，4 题待出）**：
  - 六题配对（`c9efa36d` 口径，51001724012 + 51003141038 + 51064326220）：fire 0.969 / pre-app 0.872 / fill 0.278 / shoring 0.484 / footing 0.323 / solar-supplemental 0.273。
  - batch A `51090163810`（旧树 `c9efa36d`、不含 P0/P1）：**8/8**，mean 0.0629。
  - batch B `51125230051`（`90b0a63`，P0-0/2/2b/3/4）：**8/8 完成**，mean **0.2166**，≥0.60 **1/8**（`les-mesh-resolution` **1.000**）。
  - batch C `51147063599`（`752fa82`，P0-1+P1）：**3/5 出分**（kit3 mv 0.019、kit2 backfeed 0.082、kit4 lv-cable 0.073；kit0 eor+division、kit1 cooling+landscape 仍 in_progress）。
  - batch D `51158967651`（`42d45a52`，最新 master 重测 5 题）：5/5 in_progress（data-center-site-model / wind-diaphragm-shear / data-hall-mep-routing / data-hall-mep-routing-offset / heat-rejection-life-cycle-cost）。
- **距 0.60 缺口** = `0.60 − 当前最高分`（v4 有分用 v4，否则 v3.8），>0 未达标。
- **失败主因**：rubric 14 题引 `writeup/sweep_failure_buckets.csv`；checks 15 题引 worker `analysis/CHECKS_60_GAP_ANALYSIS.md`（`agent/checks-60-gap`）— 计分代数 `score = 0.4p + 0.6[h=1]O′`：任一硬检查族失败 → 上限 0.40。
- **提醒**：batch A 为旧树基线，只作对照不外推；新树结果以 batch B/C/D 为准。

## 总览

| 口径 | mean | ≥0.60 | 备注 |
|---|---:|---:|---|
| v3.8 sweep 29 题 | 0.1354 | 2/29 | fire 0.9147、pre-app 0.6154 |
| v4 六题配对（c9efa36d） | 0.532913 | 2/6 | fire 0.969、pre-app 0.872 |
| v4 batch A 8 题（旧树） | 0.0629 | 0/8 | solar-witness 0.284、fire-test-memo 0.178、foundation 0.041 有分 |
| v4 batch B 8 题（`90b0a63`） | **0.2166** | **1/8** | **les-mesh-resolution 1.000**；roof 0.131、emergency 0.297、engineers 0.065 |
| v4 batch C 已出 3 题（`752fa82`） | 0.0580 | 0/3 | backfeed 0.082、lv-cable 0.073、mv 0.019 |
| **v4 现有分 25 题** | **0.2244** | **3/25** | 缺 4 题待出；目标 29/29 |
| 目标 | — | 29/29 | 缺 26 题 |

## 29 题记分板（v4 有分优先，按 v4 降序）

| # | task | grading | v3.8 | v4 当前 | 来源 | 距 0.60 缺口 | 失败主因 / 0.60 缺口（v3.8 基线） |
|---:|---|---|---:|---:|---|---:|---|
| 1 | `les-mesh-resolution` | rubric | 0.2683 | **1.000** | batch B kit0 | **达标 ✓** | 首个 ≥0.60 实测题；成功条件待 worker/assist 回收 |
| 2 | `fire-solve-convergence` | rubric | 0.9147 | 0.9690 | 51001724012 | **达标 ✓** | a×2 c×2 |
| 3 | `pre-application-capacity-response` | rubric | 0.6154 | 0.8718 | 51003141038 | **达标 ✓** | c×5 d×1 |
| 4 | `shoring-design-verification` | rubric | 0.1311 | 0.4836 | 51001724012 | 0.116 | d×16 c×7；d3-contrary-claim(13) |
| 5 | `footing-settlement-verification` | rubric | 0.3871 | 0.3226 | 51001724012 | 0.277 | b×5 d×1 c×1 |
| 6 | `emergency-spillway-check` | rubric | 0.1351 | **0.297** | batch B kit2 | 0.303 | 失分点待回收（c×9 b×1 为 v3.8 基线） |
| 7 | `solar-witness-test-package` | rubric | 0.2687 | 0.284 | batch A kit0 | 0.316 | c×15 d×2；c9-unclassified(7) |
| 8 | `fill-compaction-acceptance` | rubric | 0.0741 | 0.2778 | 51001724012 | 0.322 | c×17 d×3 b×1 |
| 9 | `solar-supplemental-review` | rubric | 0.0519 | 0.2727 | 51064326220 | 0.327 | c×20 |
| 10 | `fire-test-validation-memo` | rubric | 0.2019 | 0.178 | batch A kit0 | 0.422 | c×25 a×7（37/208） |
| 11 | `roof-deck-design` | checks | 0.0714 | **0.131** | batch B kit0 | 0.469 | 模型产物坏（设计不可分析/no catalogue combo）；PR #97 判据错已关，P1-3 重做须按 criteria 原文 |
| 12 | `data-hall-device-takeoff` | checks | 0.1565 | 0.087 | batch B kit1 | 0.513 | p=5/23、h=4/14、O′=.0143；M4 三轮 R_PRECISION/R_SUSPECT 耗尽仍有 1 residual |
| 13 | `frame-extension-method` | checks | 0.1217 | 0.085 | batch B kit3 | 0.515 | 14 硬族仅 F01/F08/F12/F13 全过；O=.9215、p=.2191 |
| 14 | `backfeed-energization-reply` | rubric | 0.0492 | **0.082** | batch C kit2 | 0.518 | c×14 d×1（v3.8）；v4 回收待补 |
| 15 | `lv-cable-sizing` | checks-judge | 0.0447 | **0.073** | batch C kit4 | 0.527 | 0/22 item 过硬族（25 硬族）；cost 76,372 vs bound 35,994（v3.8）；v4 回收待补 |
| 16 | `permission-to-operate-memo` | rubric | 0.0682 | **0.068** | batch B kit1 | 0.532 | 3/44 weighted；主错：写成 PTO may issue 8/04/2025（应指出 8/04/2025 不能发）；缺 RTU station service 等 |
| 17 | `engineers-estimate-check` | rubric | 0.0652 | **0.065** | batch B kit2 | 0.535 | 失分点待回收（c×7 为 v3.8 基线） |
| 18 | `foundation-strategy` | checks-judge | 0.0000 | 0.041 | batch A s4 | 0.559 | parseable 1.0、hard 0；cost 6.54M vs bound 367k |
| 19 | `mv-conveyance-study` | checks | 0.0488 | 0.019 | batch C kit3 | 0.581 | reward .01931；5 items：C04/C05 0（item missing or unparseable design）、C01/C02 .0714、C06 .1071；register 3/5 forfeit；已判定 M6 不加 design 校验 |
| 20 | `seismic-diaphragm-shear` | checks | 0.0824 | 0.000 | batch B kit4 | 0.600 | v4 仍 0（P1-8 已合，待新批验证）；21 硬族；O′=1，只差硬检查全过（→0.68） |
| 21 | `data-center-site-model` | checks | 0.0000 | 0.000 | batch A s0 | 0.600 | v4：model.ifc 解析 SIGSEGV（`$` 非法转义、仅 1 ENDSEC、END-ISO 后尾料）；batch D 重测中 |
| 22 | `data-hall-mep-routing-offset` | checks | 0.0000 | 0.000 | batch A s2 | 0.600 | v4：733 schema violations（M6 漏检 PR #85 已修）；batch D 重测中 |
| 23 | `data-hall-mep-routing` | checks | 0.0000 | 0.000 | batch A s3 | 0.600 | v4：files=[]、未落盘 model.ifc；batch D 重测中 |
| 24 | `heat-rejection-life-cycle-cost` | checks | 0.0000 | 0.000 | batch A kit0 | 0.600 | v4：items=0 `no PLANT rows`；recall_hard .762（缺 R05,R09,R12,R14,R22）；batch D 重测中 |
| 25 | `wind-diaphragm-shear` | checks | 0.0000 | 0.000 | batch A s2 | 0.600 | v4：7/7 p=0，deck cost=Infinity，deflection 146038 in；batch D 重测中 |
| 26 | `eor-review-corrections` | checks-judge | 0.0604 | —（batch C kit0 跑中） | — | 0.540 | 34 item 全 0 hard；grader judge parse_error |
| 27 | `cooling-water-flush-plan` | checks | 0.0528 | —（batch C kit1 跑中） | — | 0.547 | 缺 4 hard register (R03,R16,R21,R32) → 4 族 forfeit |
| 28 | `division-26-specifications` | checks | 0.0323 | —（batch C kit0 跑中） | — | 0.568 | 4 section 中 3 个 p=0；缺 10 hard id |
| 29 | `landscape-sheet-revision` | rubric | 0.0260 | —（batch C kit1 跑中） | — | 0.574 | c×15 d×1 |

## checks / checks-judge 15 题缺口表（v3.8 基线 + v4 注记）

| task | v3.8 | v4 | 关键阻塞 |
|---|---:|---:|---|
| `data-hall-device-takeoff` | 0.1565 | 0.087 | 硬 4/14；O′=.014；只差 10 个硬检查（硬全过→≥0.68） |
| `frame-extension-method` | 0.1217 | 0.085 | 硬族 4/14；O=.92；硬全过仍≈0.51 → 还需 p/O 提 |
| `seismic-diaphragm-shear` | 0.0824 | 0.000 | 硬 0（21 硬族）；O′=1；只差硬检查全过（→0.68） |
| `roof-deck-design` | 0.0714 | 0.131 | 设计不可分析（no catalogue combination）；cost=Inf |
| `eor-review-corrections` | 0.0604 | — | 34 item 全 0 hard；grader judge parse_error |
| `cooling-water-flush-plan` | 0.0528 | — | 缺 4 hard register → 4 族 forfeit |
| `mv-conveyance-study` | 0.0488 | 0.019 | C04/C05 design 缺失；C01/C02 多硬项错（H10 66.5 vs 16.5 kA 等）；register 3/5 forfeit |
| `lv-cable-sizing` | 0.0447 | 0.073 | 0/22 item 过硬族（25 硬族）；cost 76,372 vs bound 35,994 |
| `division-26-specifications` | 0.0323 | — | 4 section 中 3 个 p=0；缺 10 hard id |
| `data-center-site-model` | 0.0000 | 0.000 | 卡 gate：model.ifc 解析 SIGSEGV |
| `data-hall-mep-routing-offset` | 0.0000 | 0.000 | gate 0：schema violations |
| `data-hall-mep-routing` | 0.0000 | 0.000 | ERR_NO_OUTPUT（未落盘） |
| `foundation-strategy` | 0.0000 | 0.041 | parseable 1.0 但 hard 0；cost 6.54M vs bound 367k |
| `heat-rejection-life-cycle-cost` | 0.0000 | 0.000 | no PLANT rows → items=0；register recall .762 |
| `wind-diaphragm-shear` | 0.0000 | 0.000 | 7/7 scenario p=0；deck cost=Inf、deflection 146038 |

## 合并到 master 的修复（P0/P1 全清）

| PR | 内容 | master |
|---|---|---|
| #84 | P0-0 rubric 层跳过 checks 题 | `482e5f1`→ |
| #85 | P0-2b offset IFC 触发兜底 | `dd3b5672` |
| #86 | P0-4 heat DXF schedule T_REF + `_P` 展开 + register CSV | `90b0a63` |
| #87 | P0-1 M6 契约解析覆盖 + 空语料 fail-open | `60031fb6` |
| #88/#90 | P1-1 T_NONFINITE/T_RANGE；P1-2 roof Zones 一致性 | `268227c`→`a2a5bad` |
| #92 | P1-3 DXF 解析加固（BOM、结构校验） | `57c1b4b` |
| #93/#94/#95 | P1-2c design_basis 误报；P1-5 R_RECALL 透传；P1-6 IFC timeout clamp | `5d7394a4`→`6e64356c`→`752fa826` |
| #96 | P1-7 roof S-FRAMING 层实体检查 | `f2ca02cc` |
| #98 | P1-8 C_BAD_DXF 全量 *.dxf 预检 | `42d45a52` |
| #97（关闭） | P1-3 DesignBasis↔CalcSummary gravity_capacity 一致性 — **判据错误已关闭**：criteria 5.1 `pg = 63 psf`、8.1 gravity capacity 为厂家 ASD allowable，与 PG_PSF 无相等关系 | 不合 |

## 证据链接

- `writeup/sweep29.json`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep29.json
- `writeup/sweep_failure_buckets.csv`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep_failure_buckets.csv
- worker `analysis/CHECKS_60_GAP_ANALYSIS.md`：https://github.com/LexLee-AI/ple-harness/blob/23d7d10/analysis/CHECKS_60_GAP_ANALYSIS.md
- #4：7962263554（batch A 8/8）、7962724464（worker batch A 回填）、7966093382（lead 20:14Z batch B kit0）、7966261122（lead 20:20Z batch B 8/8 + batch C kit2）、7966174379（batch C kit4）、7966104988（batch D 派发）、7965748918（fixes mv-conveyance M6 评估）、7966015440（QA R114）
- 待出分：batch C kit0（eor-review-corrections、division-26-specifications）、kit1（cooling-water-flush-plan、landscape-sheet-revision）；batch D 5 题（data-center-site-model、wind-diaphragm-shear、data-hall-mep-routing、data-hall-mep-routing-offset、heat-rejection-life-cycle-cost）