# QA · 29 题 0.60 记分板（29-task ≥0.60 scoreboard）

**维护**：QA（值守） · **基线 master**：`c9efa36da57f3a8fe374dce4f3bd500cabd9420b`（LexLee-AI/ple-harness） · **更新时间**：2026-12-22 15:10Z

**目标（用户 15:01Z 新令 / lead 15:05Z 楼 7955897159）**：29/29 任务全部 ≥ 0.60。

## 口径

- **grading**：rubric / checks / checks-judge（引自 `writeup/sweep29.json`）。
- **v3.8**：v3.8 29 题 sweep（Nemotron），源 `writeup/sweep29.json`（mean 0.1354；≥0.60 = 2/29）。
- **v4 当前**：v4 harness 实测分（有则填，无则 `—`）。当前只有 6 题有 v4 配对分：`51001724012`（83bb225e：fill/shoring/footing/fire-solve）+ `51003141038`（83bb225e：pre-app）+ `51064326220`（c9efa36d：solar 修复后复测）。其余 23 题待测（batch A = `51090163810`，15:03Z 派，8 题）。
- **距 0.60 缺口** = `0.60 − 当前最高分`（v4 有分用 v4，否则用 v3.8），>0 即未达标。
- **失败主因**：引自 `writeup/sweep_failure_buckets.csv` 的 bucket 类别（a=数字/输入错、b=漏报冲突/缺口、c=缺必要陈述、d=结论相反）；括号为该规则命中条数。checks 题无 rubric bucket，标 `—（checks 层）`。

## 总览

| 口径 | mean | ≥0.60 | 备注 |
|---|---:|---:|---|
| v3.8 sweep 29 题 | 0.1354 | 2/29 | fire 0.9147、pre-app 0.6154 |
| v4 六题配对（c9efa36d 口径） | 0.532913 | 2/6 | fire 0.969、pre-app 0.872；fill 0.278 / shoring 0.484 / footing 0.323 / solar 0.273 |
| 目标 | — | 29/29 | 缺 27 题（v3.8 口径 27 题 <0.60；v4 待测 23 题） |

## 29 题记分板（按 v3.8 分降序）

| # | task | grading | v3.8 | v4 当前 | 距 0.60 缺口 | 失败主因（v3.8 桶） | 证据 |
|---:|---|---|---:|---:|---:|---|---|
| 1 | `fire-solve-convergence` | rubric | 0.9147 | 0.9690 | **达标 ✓** | a×2 c×2；top: a1-numeric-mismatch(2), c2-statement-absent-generic(2) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 2 | `pre-application-capacity-response` | rubric | 0.6154 | 0.8718 | **达标 ✓** | c×5 d×1；top: c2-statement-absent-generic(3), d1-disposition-contradicted(1) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 3 | `footing-settlement-verification` | rubric | 0.3871 | 0.3226 | 0.213 | b×5 d×1 c×1；top: b2-conflict-generic(3), b1-conflict-unnamed-omission(2) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 4 | `solar-witness-test-package` | rubric | 0.2687 | —（batch A 51090163810） | 0.331 | c×15 d×2；top: c9-unclassified(7), c1-procedural-statement-absent(4) | sweep29.json |
| 5 | `les-mesh-resolution` | rubric | 0.2683 | — | 0.332 | c×9 a×1；top: c1-procedural-statement-absent(3), c2-statement-absent-generic(3) | sweep29.json |
| 6 | `fire-test-validation-memo` | rubric | 0.2019 | —（batch A 51090163810） | 0.398 | c×25 a×7；top: c2-statement-absent-generic(21), a1-numeric-mismatch(7) | sweep29.json |
| 7 | `data-hall-device-takeoff` | checks | 0.1565 | — | 0.444 | —（checks 层；待 worker 分析） | sweep29.json |
| 8 | `emergency-spillway-check` | rubric | 0.1351 | — | 0.465 | c×9 b×1；top: c1-procedural-statement-absent(4), c2-statement-absent-generic(4) | sweep29.json |
| 9 | `shoring-design-verification` | rubric | 0.1311 | 0.4836 | 0.116 | d×16 c×7；top: d3-contrary-claim(13), c2-statement-absent-generic(5) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 10 | `frame-extension-method` | checks | 0.1217 | — | 0.478 | —（checks 层；待 worker 分析） | sweep29.json |
| 11 | `seismic-diaphragm-shear` | checks | 0.0824 | — | 0.518 | —（checks 层；待 worker 分析） | sweep29.json |
| 12 | `fill-compaction-acceptance` | rubric | 0.0741 | 0.2778 | 0.322 | c×17 d×3 b×1；top: c3-procedural-generic(11), c2-statement-absent-generic(4) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 13 | `roof-deck-design` | checks | 0.0714 | — | 0.529 | —（checks 层；待 worker 分析） | sweep29.json |
| 14 | `permission-to-operate-memo` | rubric | 0.0682 | — | 0.532 | c×10；top: c2-statement-absent-generic(5), c1-procedural-statement-absent(4) | sweep29.json |
| 15 | `engineers-estimate-check` | rubric | 0.0652 | — | 0.535 | c×7；top: c3-procedural-generic(5), c1-procedural-statement-absent(2) | sweep29.json |
| 16 | `eor-review-corrections` | checks-judge | 0.0604 | — | 0.540 | —（checks 层；待 worker 分析） | sweep29.json |
| 17 | `cooling-water-flush-plan` | checks | 0.0528 | — | 0.547 | —（checks 层；待 worker 分析） | sweep29.json |
| 18 | `solar-supplemental-review` | rubric | 0.0519 | 0.2727 | 0.327 | c×20；top: c2-statement-absent-generic(11), c1-procedural-statement-absent(7) | sweep29.json; #4 7947809630 / R94 7954733782 |
| 19 | `backfeed-energization-reply` | rubric | 0.0492 | — | 0.551 | c×14 d×1；top: c2-statement-absent-generic(9), c1-procedural-statement-absent(3) | sweep29.json |
| 20 | `mv-conveyance-study` | checks | 0.0488 | — | 0.551 | —（checks 层；待 worker 分析） | sweep29.json |
| 21 | `lv-cable-sizing` | checks-judge | 0.0447 | — | 0.555 | —（checks 层；待 worker 分析） | sweep29.json |
| 22 | `division-26-specifications` | checks | 0.0323 | — | 0.568 | —（checks 层；待 worker 分析） | sweep29.json |
| 23 | `landscape-sheet-revision` | rubric | 0.0260 | — | 0.574 | c×15 d×1；top: c2-statement-absent-generic(11), c1-procedural-statement-absent(3) | sweep29.json |
| 24 | `data-center-site-model` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | —（checks 层；待 worker 分析） | sweep29.json |
| 25 | `data-hall-mep-routing-offset` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | —（checks 层；待 worker 分析） | sweep29.json |
| 26 | `data-hall-mep-routing` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | —（checks 层；待 worker 分析） | sweep29.json |
| 27 | `foundation-strategy` | checks-judge | 0.0000 | —（batch A 51090163810） | 0.600 | —（checks 层；待 worker 分析） | sweep29.json |
| 28 | `heat-rejection-life-cycle-cost` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | —（checks 层；待 worker 分析） | sweep29.json |
| 29 | `wind-diaphragm-shear` | checks | 0.0000 | —（batch A 51090163810） | 0.600 | —（checks 层；待 worker 分析） | sweep29.json |

## 证据链接

- `writeup/sweep29.json`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep29.json
- `writeup/sweep_failure_buckets.csv`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep_failure_buckets.csv
- v4 六题：#4 7947809630（fixes 10:50Z）/ 7948126073（lead 11:05Z）/ 7954733782（QA R94）/ 7954882329（lead 14:38Z 更正）
- 新目标与派工：#4 7955897159（lead 15:05Z）
- 待出分 run：`51090163810`（batch A 8 题：solar-witness-test-package / data-center-site-model / data-hall-mep-routing-offset / data-hall-mep-routing / foundation-strategy / heat-rejection-life-cycle-cost / wind-diaphragm-shear / fire-test-validation-memo；15:03Z，master c9efa36d）
