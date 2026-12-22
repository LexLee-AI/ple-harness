# 29 题记分板素材 · checks / checks-judge 15 题（worker 维护）

> 供 QA 回填 `analysis/QA_29_TASK_SCOREBOARD.md` 的 v4 列；v3.8 基线来自 `writeup/sweep29.json`，v4 来自 batch A `51090163810`（base `c9efa36d`）/ batch B `51125230051`（base `90b0a63`）。更新：2026-12-22 20:30Z。

| task | grading | v3.8 | v4 | v4 来源 | 备注 |
|---|---|---:|---:|---|---|
| data-hall-device-takeoff | checks | 0.1565 | **0.087** | batch B kit1 19:55:57Z | 2783 s；p=5/23 h=4/14 O′=0.0143；M4 终 residual R_SUSPECT；v3.8 p=9/23 |
| frame-extension-method | checks | 0.1217 | **0.085** | batch B kit3 18:14:58Z | 0→硬family仅 4/14 全过；P0-0 首次生效 |
| seismic-diaphragm-shear | checks | 0.0824 | **0.000** | batch B kit4 19:11:25Z | 5225 s；提交 5 文件但 register 仅 30 行自由文本（无 R01–R40 硬 id）；21 硬族 |
| roof-deck-design | checks | 0.0714 | **0.131** | batch B kit0 20:13:45Z | 6300 s；p=.3274 h=0；cost 199,640 vs bound 167,228、feasible=false；register recall_hard .4815；M4 precision 误报 .449 vs grader .986 |
| eor-review-corrections | checks-judge | 0.0604 | — | batch C 未派 | 34 item hard=0；曾有 judge parse_error |
| cooling-water-flush-plan | checks | 0.0528 | — | batch C 未派 | 缺 4 hard register id |
| mv-conveyance-study | checks | 0.0488 | **0.019** | batch C kit3 19:49:06Z | 1257 s；C04/C05 缺失或不可解析 design；C01 H10 66.5 vs 16.5 kA；S06 profit 20 vs 7.9494；3/5 register forfeit |
| lv-cable-sizing | checks-judge | 0.0447 | **0.073** | batch C kit4 20:14:37Z | 2829 s；0/22 item 过硬族；cost 101,918 vs bound 35,994；register recall_hard .56；C_BAD_DXF/T_GRID_INCOMPLETE 未清 |
| division-26-specifications | checks | 0.0323 | — | batch C 未派 | 缺 10 hard id |
| data-center-site-model | checks | 0.0000 | **0.000** | batch A kit1 18:10:09Z | model.ifc 损坏→parser SIGSEGV（P0-2 待 batch C 验证） |
| data-hall-mep-routing-offset | checks | 0.0000 | **0.000** | batch A kit2 16:52:47Z | 733 schema violations；M6 files=[] 漏检（P0-1/2b 已修） |
| data-hall-mep-routing | checks | 0.0000 | **0.000** | batch A kit3 15:37:18Z | 未产出 model.ifc，仅 solution.py |
| foundation-strategy | checks-judge | 0.0000 | **0.041** | batch A kit4 16:52:07Z | P0-3 后 parseable=1.0，但 hard/objective 仍 0 |
| heat-rejection-life-cycle-cost | checks | 0.0000 | **0.000** | batch A kit0 17:49:39Z | no PLANT rows；v4 register 缺 R05,R09,R12,R14,R22 |
| wind-diaphragm-shear | checks | 0.0000 | **0.000** | batch A kit1 18:10:09Z | cost=Inf、deflection 146038 in；recall_hard .182 |

## 同批非 checks 题（供 29 题总表旁注，不属 checks 15 题）

| task | grading | v4 | 来源 |
|---|---|---:|---|
| fire-test-validation-memo | rubric | 0.178 | batch A kit2 |
| solar-witness-test-package | rubric | 0.284 | batch A kit0 |
| permission-to-operate-memo | rubric | 0.068 | batch B kit1 19:55:57Z |
| les-mesh-resolution | rubric | 1.000 | batch B kit0 20:13:45Z |
| emergency-spillway-check | rubric | 0.297 | batch B kit2 20:18:05Z |
| engineers-estimate-check | rubric | 0.065 | batch B kit2 20:18:05Z |
| backfeed-energization-reply | rubric | 0.082 | batch C kit2 20:18:35Z |

## batch A checks 6 题汇总
- 6 题：data-hall-mep-routing / offset / data-center / wind / heat 均 0.000，foundation 0.041；6 题均值 **0.0069**。
- batch A 全部 8 题（含 2 rubric）均值 **0.0629**。
