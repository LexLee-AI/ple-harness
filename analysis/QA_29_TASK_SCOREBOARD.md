# QA · 29 题 0.60 记分板（29-task ≥0.60 scoreboard） — **v4**

**维护**：QA（值守） · **基线 master**：`42d45a52`（LexLee-AI/ple-harness，PR #98 合并后） · **更新**：2026-12-22 19:58Z

**目标（用户 15:01Z 新令 / lead 15:05Z 楼 7955897159）**：29/29 任务全部 ≥ 0.60。

## 口径

- **grading**：rubric 14 / checks 12 / checks-judge 3（`writeup/sweep29.json` / PR #84 `serve.RUBRIC_TASKS`）。
- **v3.8**：v3.8 29 题 sweep（Nemotron），`writeup/sweep29.json`（mean 0.1354；≥0.60 = 2/29）。
- **v4 当前（19 题有分，10 题待出）**：
  - 六题配对（`c9efa36d` 口径，51001724012 + 51003141038 + 51064326220）：fire 0.969 / pre-app 0.872 / fill 0.278 / shoring 0.484 / footing 0.323 / solar-supplemental 0.273。
  - batch A `51090163810`（旧树 `c9efa36d`，不含 P0/P1）：**8/8 完成**，mean 0.0629。
  - batch B `51125230051`（`90b0a63`，含 P0-0/2/2b/3/4）：**4/8**（frame-extension 0.085、seismic-diaphragm-shear 0.000、data-hall-device-takeoff 0.087、permission-to-operate-memo 0.068；kit0 les-mesh/roof、kit2 emergency-spillway/engineers-estimate 仍 in_progress）。
  - batch C `51147063599`（`752fa82`，含 P0-1+P1）：**1/7**（kit3 mv-conveyance-study 0.019；kit0/1/2/4 仍 in_progress）。
- **距 0.60 缺口** = `0.60 − 当前最高分`（v4 有分用 v4，否则 v3.8），>0 未达标。
- **失败主因**：rubric 14 题引 `writeup/sweep_failure_buckets.csv`；checks 15 题引 worker `analysis/CHECKS_60_GAP_ANALYSIS.md`（`agent/checks-60-gap` @ `d1f18b2`）— 计分代数 `score = 0.4p + 0.6[h=1]O′`：任一硬检查族失败 → 上限 0.40。
- **提醒**：batch A 为旧树基线，只作对照不外推；新树结果以 batch B/C 为准。

## 总览

| 口径 | mean | ≥0.60 | 备注 |
|---|---:|---:|---|
| v3.8 sweep 29 题 | 0.1354 | 2/29 | fire 0.9147、pre-app 0.6154 |
| v4 六题配对（c9efa36d） | 0.532913 | 2/6 | fire 0.969、pre-app 0.872；fill 0.278 / shoring 0.484 / footing 0.323 / solar 0.273 |
| v4 batch A 8 题（旧树） | 0.0629 | 0/8 | 仅 solar-witness 0.284、fire-test-memo 0.178、foundation 0.041 有分 |
| v4 batch B 已出 4 题 | 0.0600 | 0/4 | 0.087 / 0.085 / 0.068 / 0.000 |
| v4 batch C 已出 1 题 | 0.019 | 0/1 | mv-conveyance-study |
| **v4 现有分 19 题** | **0.2085** | **2/19** | 缺 10 题待出；目标 29/29 |
| 目标 | — | 29/29 | 缺 27 题 |

## 29 题记分板（v4 有分优先，按 v4 降序）

| # | task | grading | v3.8 | v4 当前 | 来源 | 距 0.60 缺口 | 失败主因 / 0.60 缺口（v3.8 基线） |
|---:|---|---|---:|---:|---|---:|---|
| 1 | `fire-solve-convergence` | rubric | 0.9147 | 0.9690 | 51001724012 | **达标 ✓** | a×2 c×2 |
| 2 | `pre-application-capacity-response` | rubric | 0.6154 | 0.8718 | 51003141038 | **达标 ✓** | c×5 d×1 |
| 3 | `shoring-design-verification` | rubric | 0.1311 | 0.4836 | 51001724012 | 0.116 | d×16 c×7；d3-contrary-claim(13) |
| 4 | `footing-settlement-verification` | rubric | 0.3871 | 0.3226 | 51001724012 | 0.277 | b×5 d×1 c×1 |
| 5 | `solar-witness-test-package` | rubric | 0.2687 | **0.284** | batch A kit0 | 0.316 | c×15 d×2；c9-unclassified(7) |
| 6 | `fill-compaction-acceptance` | rubric | 0.0741 | 0.2778 | 51001724012 | 0.322 | c×17 d×3 b×1 |
| 7 | `solar-supplemental-review` | rubric | 0.0519 | 0.2727 | 51064326220 | 0.327 | c×20 |
| 8 | `fire-test-validation-memo` | rubric | 0.2019 | **0.178** | batch A kit0 | 0.422 | c×25 a×7（37/208） |
| 9 | `data-hall-device-takeoff` | checks | 0.1565 | **0.087** | batch B kit1 | 0.513 | 硬 4/14；O′=1；只差 10 个硬检查 |
| 10 | `frame-extension-method` | checks | 0.1217 | **0.085** | batch B kit3 | 0.515 | v4：14 硬族仅 F01/F08/F12/F13 全过；O=.9215、p=.2191 |
| 11 | `permission-to-operate-memo` | rubric | 0.0682 | **0.068** | batch B kit1 | 0.532 | c×10 |
| 12 | `foundation-strategy` | checks-judge | 0.0000 | **0.041** | batch A s4 | 0.559 | v4：parseable 1.0、hard 0，cost 6.54M vs bound 367k；C_MISSING_SHEET/R_PRECISION |
| 13 | `mv-conveyance-study` | checks | 0.0488 | **0.019** | batch C kit3 | 0.581 | v4：reward 0.01931（1257 s；v3.8 0.0488）；5/5 register forfeit 仍待查细节 |
| 14 | `seismic-diaphragm-shear` | checks | 0.0824 | **0.000** | batch B kit4 | 0.600 | v4 仍 0；21 硬族；O′=1，只差硬检查全过（→0.68） |
| 15 | `data-center-site-model` | checks | 0.0000 | **0.000** | batch A s0 | 0.600 | v4：7258 s，model.ifc 解析 SIGSEGV（`$` 非法转义、仅 1 个 ENDSEC、END-ISO 后追加 #169–171） |
| 16 | `data-hall-mep-routing-offset` | checks | 0.0000 | **0.000** | batch A s2 | 0.600 | v4：733 schema violations（M6 漏检，PR #85 已修，待新树复测） |
| 17 | `data-hall-mep-routing` | checks | 0.0000 | **0.000** | batch A s3 | 0.600 | v4：files=[]、未落盘 model.ifc/reconciliation（1744 s） |
| 18 | `heat-rejection-life-cycle-cost` | checks | 0.0000 | **0.000** | batch A kit0 | 0.600 | v4：items=0 `no PLANT rows`；register recall_hard .762（缺 R05,R09,R12,R14,R22）；_P 误报已由 PR #86 修 |
| 19 | `wind-diaphragm-shear` | checks | 0.0000 | **0.000** | batch A s2 | 0.600 | v4：7/7 p=0，deck cost=Infinity，deflection 146038 in；recall_hard .182 |
| 20 | `les-mesh-resolution` | rubric | 0.2683 | —（batch B kit0 跑中） | — | 0.332 | c×9 a×1 |
| 21 | `emergency-spillway-check` | rubric | 0.1351 | —（batch B kit2 跑中） | — | 0.465 | c×9 b×1 |
| 22 | `roof-deck-design` | checks | 0.0714 | —（batch B kit0 跑中） | — | 0.529 | 设计不可分析（no catalogue combination）；PR #97 已关闭（判据错），P1-3 需按原 criteria 重做 |
| 23 | `engineers-estimate-check` | rubric | 0.0652 | —（batch B kit2 跑中） | — | 0.535 | c×7 |
| 24 | `eor-review-corrections` | checks-judge | 0.0604 | —（batch C kit0 跑中） | — | 0.540 | 34 item 全 0 hard；grader judge parse_error |
| 25 | `cooling-water-flush-plan` | checks | 0.0528 | —（batch C kit1 跑中） | — | 0.547 | 缺 4 hard register (R03,R16,R21,R32) → 4 族 forfeit |
| 26 | `lv-cable-sizing` | checks-judge | 0.0447 | —（batch C kit4 跑中） | — | 0.555 | 0/22 item 过硬族（25 硬族）；cost 76,372 vs bound 35,994 |
| 27 | `backfeed-energization-reply` | rubric | 0.0492 | —（batch C kit2 跑中） | — | 0.551 | c×14 d×1 |
| 28 | `division-26-specifications` | checks | 0.0323 | —（batch C kit0 跑中） | — | 0.568 | 4 section 中 3 个 p=0；缺 10 hard id |
| 29 | `landscape-sheet-revision` | rubric | 0.0260 | —（batch C kit1 跑中） | — | 0.574 | c×15 d×1 |

## checks / checks-judge 15 题缺口表（worker `d1f18b2` 摘要，v3.8 基线）

| task | v3.8 | 0.60 缺口 / 关键阻塞 |
|---|---:|---|
| `data-hall-device-takeoff` | 0.1565 | 硬 4/14；O′=1；只差 10 个硬检查（硬全过→≥0.68） |
| `frame-extension-method` | 0.1217 | 硬 0（15 硬族）；O=.183；硬全过仍≈0.51 → 还需 O≥.5+p |
| `seismic-diaphragm-shear` | 0.0824 | 硬 0（21 硬族）；O′=1；只差硬检查全过（→0.68） |
| `roof-deck-design` | 0.0714 | 设计不可分析（no catalogue combination）；cost=Inf |
| `eor-review-corrections` | 0.0604 | 34 item 全 0 hard；grader judge parse_error |
| `cooling-water-flush-plan` | 0.0528 | 缺 4 hard register → 4 族 forfeit |
| `mv-conveyance-study` | 0.0488 | 5/5 register forfeit；每项 fail 21–27 checks；recall_hard .128 |
| `lv-cable-sizing` | 0.0447 | 0/22 item 过硬族（25 硬族）；cost 76,372 vs bound 35,994 |
| `division-26-specifications` | 0.0323 | 4 section 中 3 个 p=0；缺 10 hard id；FMT_* 缺 |
| `data-center-site-model` | 0.0000 | 卡 gate：no_buildings / units:no_length_unit |
| `data-hall-mep-routing-offset` | 0.0000 | gate 0：ERR_VALIDATE 672 条（batch A 733 条）schema violations |
| `data-hall-mep-routing` | 0.0000 | 204 schema violations / ERR_NO_OUTPUT（未落盘） |
| `foundation-strategy` | 0.0000 | JSON 字段名不匹配 → parseable 0（P0-3 已修：batch A parseable 1.0 但仍 hard 0） |
| `heat-rejection-life-cycle-cost` | 0.0000 | MODEL 'CTX-250' 不在 catalogue → items=0；缺 9 hard register |
| `wind-diaphragm-shear` | 0.0000 | 7/7 scenario p=0（35 family fail）；deck cost=Inf、deflection 146038 |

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
| #97（关闭） | P1-3 DesignBasis↔CalcSummary gravity_capacity 一致性 — **判据错误已关闭**：criteria 5.1 `pg = 63 psf`、8.1 gravity capacity 为厂家 ASD allowable，与 PG_PSF 无相等关系；P1-3 若重做须以 criteria 原文为据 | 不合 |

## 证据链接

- `writeup/sweep29.json`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep29.json
- `writeup/sweep_failure_buckets.csv`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep_failure_buckets.csv
- worker `analysis/CHECKS_60_GAP_ANALYSIS.md`：https://github.com/LexLee-AI/ple-harness/blob/d1f18b2/analysis/CHECKS_60_GAP_ANALYSIS.md
- #4：7955897159（新目标）、7962263554（batch A 8/8）、7962724464（worker batch A 回填）、7965419353（batch C 首分）、7965553276（batch B kit1）、7964773021（lead 更正 PR #97）、7965271595（QA R112）
- 待出分：batch B kit0/kit2（les-mesh-resolution、roof-deck-design、emergency-spillway-check、engineers-estimate-check）；batch C kit0/1/2/4（eor-review-corrections、division-26-specifications、cooling-water-flush-plan、landscape-sheet-revision、backfeed-energization-reply、lv-cable-sizing）