# QA · 29 题 0.60 记分板（29-task ≥0.60 scoreboard） — **v2**

**维护**：QA（值守） · **基线 master**：`c9efa36da57f3a8fe374dce4f3bd500cabd9420b`（LexLee-AI/ple-harness） · **更新**：2026-12-22 15:55Z

**目标（用户 15:01Z 新令 / lead 15:05Z 楼 7955897159）**：29/29 任务全部 ≥ 0.60。

## 口径

- **grading**：rubric / checks / checks-judge（`writeup/sweep29.json`）。
- **v3.8**：v3.8 29 题 sweep（Nemotron），`writeup/sweep29.json`（mean 0.1354；≥0.60 = 2/29）。
- **v4 当前**：v4 harness 实测分。现 6 题有分：`51001724012`（83bb225e：fill/shoring/footing/fire-solve）+ `51003141038`（pre-app）+ `51064326220`（c9efa36d：solar 修复后复测）；batch A `51090163810`（15:03Z 派，8 题）**仍 in_progress**（15:21Z 5/5 kit job in_progress）→ **batch A 首分（15:37Z kit3）**：data-hall-mep-routing **0.0000**（仍 0；worker #4 7957283953）；其余 7 题仍 in_progress，出分即填。
- **距 0.60 缺口** = `0.60 − 当前最高分`（v4 有分用 v4，否则 v3.8），>0 未达标。
- **失败主因**：rubric 14 题引 `writeup/sweep_failure_buckets.csv`；**checks 15 题引 worker `analysis/CHECKS_60_GAP_ANALYSIS.md`（`agent/checks-60-gap` @ `5d58b53`）** — 计分代数 `score = 0.4p + 0.6[h=1]O′`：任一硬检查族失败 → 上限 0.40。

## 总览

| 口径 | mean | ≥0.60 | 备注 |
|---|---:|---:|---|
| v3.8 sweep 29 题 | 0.1354 | 2/29 | fire 0.9147、pre-app 0.6154 |
| v4 六题配对（c9efa36d 口径） | 0.532913 | 2/6 | fire 0.969、pre-app 0.872；fill 0.278 / shoring 0.484 / footing 0.323 / solar 0.273 |
| 目标 | — | 29/29 | 缺 27 题 |

## 29 题记分板（按 v3.8 分降序）

| # | task | grading | v3.8 | v4 当前 | 距 0.60 缺口 | 失败主因 / 0.60 缺口（v3.8 基线） | 证据 |
|---:|---|---|---:|---:|---:|---|---|
| 1 | `fire-solve-convergence` | rubric | 0.9147 | 0.9690 | **达标 ✓** | a×2 c×2；top: a1-numeric-mismatch(2), c2-statement-absent-generic(2) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 2 | `pre-application-capacity-response` | rubric | 0.6154 | 0.8718 | **达标 ✓** | c×5 d×1；top: c2-statement-absent-generic(3), d1-disposition-contradicted(1) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 3 | `footing-settlement-verification` | rubric | 0.3871 | 0.3226 | 0.213 | b×5 d×1 c×1；top: b2-conflict-generic(3), b1-conflict-unnamed-omission(2) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 4 | `solar-witness-test-package` | rubric | 0.2687 | —（batch A 51090163810） | 0.331 | c×15 d×2；top: c9-unclassified(7), c1-procedural-statement-absent(4) | sweep29.json |
| 5 | `les-mesh-resolution` | rubric | 0.2683 | — | 0.332 | c×9 a×1；top: c1-procedural-statement-absent(3), c2-statement-absent-generic(3) | sweep29.json |
| 6 | `fire-test-validation-memo` | rubric | 0.2019 | —（batch A 51090163810） | 0.398 | c×25 a×7；top: c2-statement-absent-generic(21), a1-numeric-mismatch(7) | sweep29.json |
| 7 | `data-hall-device-takeoff` | checks | 0.1565 | — | 0.444 | 硬 4/14；O′=1；**只差 10 个硬检查**（硬全过→≥0.68） | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 8 | `emergency-spillway-check` | rubric | 0.1351 | — | 0.465 | c×9 b×1；top: c1-procedural-statement-absent(4), c2-statement-absent-generic(4) | sweep29.json |
| 9 | `shoring-design-verification` | rubric | 0.1311 | 0.4836 | 0.116 | d×16 c×7；top: d3-contrary-claim(13), c2-statement-absent-generic(5) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 10 | `frame-extension-method` | checks | 0.1217 | — | 0.478 | 硬 0（15 硬族）；O=.183；硬全过仍≈0.51 → 还需 O≥.5+p | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 11 | `seismic-diaphragm-shear` | checks | 0.0824 | — | 0.518 | 硬 0（21 硬族）；O′=1；**只差硬检查全过**（→0.68） | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 12 | `fill-compaction-acceptance` | rubric | 0.0741 | 0.2778 | 0.322 | c×17 d×3 b×1；top: c3-procedural-generic(11), c2-statement-absent-generic(4) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 13 | `roof-deck-design` | checks | 0.0714 | — | 0.529 | 设计不可分析（no catalogue combination）连锁全灭；cost=Inf | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 14 | `permission-to-operate-memo` | rubric | 0.0682 | — | 0.532 | c×10；top: c2-statement-absent-generic(5), c1-procedural-statement-absent(4) | sweep29.json |
| 15 | `engineers-estimate-check` | rubric | 0.0652 | — | 0.535 | c×7；top: c3-procedural-generic(5), c1-procedural-statement-absent(2) | sweep29.json |
| 16 | `eor-review-corrections` | checks-judge | 0.0604 | — | 0.540 | 34 item 全 0 hard；grader judge parse_error | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 17 | `cooling-water-flush-plan` | checks | 0.0528 | — | 0.547 | 缺 4 hard register → 4 族 forfeit；每 item 17–21/24 族 fail | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 18 | `solar-supplemental-review` | rubric | 0.0519 | 0.2727 | 0.327 | c×20；top: c2-statement-absent-generic(11), c1-procedural-statement-absent(7) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 19 | `backfeed-energization-reply` | rubric | 0.0492 | — | 0.551 | c×14 d×1；top: c2-statement-absent-generic(9), c1-procedural-statement-absent(3) | sweep29.json |
| 20 | `mv-conveyance-study` | checks | 0.0488 | — | 0.551 | 5/5 register forfeit；每项 fail 21–27 checks；recall_hard .128 | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 21 | `lv-cable-sizing` | checks-judge | 0.0447 | — | 0.555 | 0/22 item 过硬族（25 硬族）；cost 76,372 vs bound 35,994 | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 22 | `division-26-specifications` | checks | 0.0323 | — | 0.568 | 4 section 中 3 个 p=0；缺 10 hard id；FMT_* 缺 | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 23 | `landscape-sheet-revision` | rubric | 0.0260 | — | 0.574 | c×15 d×1；top: c2-statement-absent-generic(11), c1-procedural-statement-absent(3) | sweep29.json |
| 24 | `data-center-site-model` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | 卡 gate：no_buildings / units:no_length_unit（需 FEASIBLE=1.0） | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 25 | `data-hall-mep-routing-offset` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | gate 0：ERR_VALIDATE 672 条 schema violations | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 26 | `data-hall-mep-routing` | checks | 0.0000 | 0.0000（batch A kit3） | 0.600 | 204 schema violations / ERR_NO_OUTPUT（未落盘）；v4 首分仍 0（模型 1744s 未写出 model.ifc） | sweep29.json; CHECKS_60_GAP_ANALYSIS.md; #4 7957283953 |
| 27 | `foundation-strategy` | checks-judge | 0.0000 | —（batch A 51090163810） | 0.600 | JSON 字段 B/L/th ≠ B_in/L_in/thickness_in → parseable 0；32/32 family 0 | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 28 | `heat-rejection-life-cycle-cost` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | MODEL 'CTX-250' 不在 catalogue → items=0；缺 9 hard register | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |
| 29 | `wind-diaphragm-shear` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | 7/7 scenario p=0（35 family fail）；deck cost=Inf、deflection 146038；register precision .474→voided | sweep29.json; CHECKS_60_GAP_ANALYSIS.md |

## checks / checks-judge 15 题缺口表（worker `5d58b53` 摘要，v3.8 基线）

| task | v3.8 | 0.60 缺口 / 关键阻塞 | 证据 |
|---|---:|---|---|
| `data-hall-device-takeoff` | 0.1565 | 硬 4/14；O′=1；**只差 10 个硬检查**（硬全过→≥0.68） | CHECKS_60_GAP_ANALYSIS.md |
| `frame-extension-method` | 0.1217 | 硬 0（15 硬族）；O=.183；硬全过仍≈0.51 → 还需 O≥.5+p | CHECKS_60_GAP_ANALYSIS.md |
| `seismic-diaphragm-shear` | 0.0824 | 硬 0（21 硬族）；O′=1；**只差硬检查全过**（→0.68） | CHECKS_60_GAP_ANALYSIS.md |
| `roof-deck-design` | 0.0714 | 设计不可分析（no catalogue combination）连锁全灭；cost=Inf | CHECKS_60_GAP_ANALYSIS.md |
| `eor-review-corrections` | 0.0604 | 34 item 全 0 hard；grader judge parse_error | CHECKS_60_GAP_ANALYSIS.md |
| `cooling-water-flush-plan` | 0.0528 | 缺 4 hard register → 4 族 forfeit；每 item 17–21/24 族 fail | CHECKS_60_GAP_ANALYSIS.md |
| `mv-conveyance-study` | 0.0488 | 5/5 register forfeit；每项 fail 21–27 checks；recall_hard .128 | CHECKS_60_GAP_ANALYSIS.md |
| `lv-cable-sizing` | 0.0447 | 0/22 item 过硬族（25 硬族）；cost 76,372 vs bound 35,994 | CHECKS_60_GAP_ANALYSIS.md |
| `division-26-specifications` | 0.0323 | 4 section 中 3 个 p=0；缺 10 hard id；FMT_* 缺 | CHECKS_60_GAP_ANALYSIS.md |
| `data-center-site-model` | 0.0000 | 卡 gate：no_buildings / units:no_length_unit（需 FEASIBLE=1.0） | CHECKS_60_GAP_ANALYSIS.md |
| `data-hall-mep-routing-offset` | 0.0000 | gate 0：ERR_VALIDATE 672 条 schema violations | CHECKS_60_GAP_ANALYSIS.md |
| `data-hall-mep-routing` | 0.0000 | 204 schema violations / ERR_NO_OUTPUT（未落盘） | CHECKS_60_GAP_ANALYSIS.md |
| `foundation-strategy` | 0.0000 | JSON 字段 B/L/th ≠ B_in/L_in/thickness_in → parseable 0；32/32 family 0 | CHECKS_60_GAP_ANALYSIS.md |
| `heat-rejection-life-cycle-cost` | 0.0000 | MODEL 'CTX-250' 不在 catalogue → items=0；缺 9 hard register | CHECKS_60_GAP_ANALYSIS.md |
| `wind-diaphragm-shear` | 0.0000 | 7/7 scenario p=0（35 family fail）；deck cost=Inf、deflection 146038；register precision .474→voided | CHECKS_60_GAP_ANALYSIS.md |

**worker P0 修复（待 fixes PR + QA 复核）**：P0-1 M6 契约解析覆盖（15 题中 8 题几乎没解析）；P0-2 IFC 预检（no_buildings/no_length_unit/ERR_NO_OUTPUT/204+672 schema）；P0-3 foundation JSON schema；P0-4 heat DXF↔XLSX MODEL/catalogue + CSV register；P1 wind/roof 非有限值、roof 目录组合预检、M4 precision/voided 文案。

## 证据链接

- `writeup/sweep29.json`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep29.json
- `writeup/sweep_failure_buckets.csv`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep_failure_buckets.csv
- worker `analysis/CHECKS_60_GAP_ANALYSIS.md`：https://github.com/LexLee-AI/ple-harness/blob/5d58b53/analysis/CHECKS_60_GAP_ANALYSIS.md
- v4 六题：#4 7947809630 / 7948126073 / 7954733782 / 7954882329
- 新目标与派工：#4 7955897159（lead 15:05Z）；7956531420（lead 15:26Z）
- 待出分：`51090163810` 批 A 8 题（solar-witness-test-package / data-center-site-model / data-hall-mep-routing-offset / data-hall-mep-routing / foundation-strategy / heat-rejection-life-cycle-cost / wind-diaphragm-shear / fire-test-validation-memo）
