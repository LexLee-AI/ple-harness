# 29 题记分板素材 · checks / checks-judge 15 题（worker 维护）

> 供 QA 回填 `analysis/QA_29_TASK_SCOREBOARD.md` 的 v4 列；v3.8 基线来自 `writeup/sweep29.json`；v4 来自 batch A `51090163810`（base `c9efa36d`）/ batch B `51125230051`（base `90b0a63`）/ batch C `51147063599`（base `752fa82`）/ batch D `51158967651`（base `42d45a52`）/ batch E `51160948745`（base `42d45a52`，rubric）。更新：2026-12-23 03:45Z。每题的 v4 取最新已出分批次。

| task | grading | v3.8 | v4 | v4 来源 | 备注 |
|---|---|---:|---:|---|---|
| data-hall-device-takeoff | checks | 0.1565 | **0.087** | batch B kit1 19:55:57Z | 2783 s；p=5/23 h=4/14 O′=0.0143；M4 终 residual R_SUSPECT；v3.8 p=9/23 |
| frame-extension-method | checks | 0.1217 | **0.085** | batch B kit3 18:14:58Z | 0→硬family仅 4/14 全过；P0-0 首次生效 |
| seismic-diaphragm-shear | checks | 0.0824 | **0.000** | batch B kit4 19:11:25Z | 5225 s；提交 5 文件但 register 仅 30 行自由文本（无 R01–R40 硬 id）；21 硬族 |
| roof-deck-design | checks | 0.0714 | **0.131** | batch B kit0 20:13:45Z | 6300 s；p=.3274 h=0；cost 199,640 vs bound 167,228、feasible=false；register recall_hard .4815；M4 precision 误报 .449 vs grader .986 |
| eor-review-corrections | checks-judge | 0.0604 | **0.027** | batch C kit0 20:42:50Z | 1955 s；34 items mean_p=.0667 hard=0；register 30 行 recall_hard .412 / precision 1.0 / wrong 0；M4 误报 rows=0 → R_EMPTY；17 族 0/34 |
| cooling-water-flush-plan | checks | 0.0528 | **0.044** | batch C kit1 01:13:41Z（job cancel，verifier 已判） | 15011 s；hard=0 mean_O=0；programme_cost $119,214.41 vs 6 项 bound 合计 $50,361.07；6 items 各 18–21/24 族 fail；register recall_hard .267；M4 15 wrong vs verifier 0 wrong |
| mv-conveyance-study | checks | 0.0488 | **0.019** | batch C kit3 19:49:06Z | 1257 s；C04/C05 缺失或不可解析 design；C01 H10 66.5 vs 16.5 kA；S06 profit 20 vs 7.9494；3/5 register forfeit |
| lv-cable-sizing | checks-judge | 0.0447 | **0.073** | batch C kit4 20:14:37Z | 2829 s；0/22 item 过硬族；cost 101,918 vs bound 35,994；register recall_hard .56；C_BAD_DXF/T_GRID_INCOMPLETE 未清 |
| division-26-specifications | checks | 0.0323 | **0.000** | batch C kit0 20:42:50Z | 1738 s；4 个 section 全判 not an edited guide（fidelity 0–.004，length .03–.14）；register_found=0 缺 17 hard id |
| data-center-site-model | checks | 0.0000 | **0.000** | batch D kit0 02:05:07Z | 20725 s；EXTRACTION_FAILED，7 个 gate 全 `no_body`；`IfcExtrudedAreaSolid` 的 Placement 误填 `IfcDirection`；M6 `defects=0` 漏检 |
| data-hall-mep-routing-offset | checks | 0.0000 | **0.000** | batch D kit3 02:01:48Z | 20495 s；`ERR_VALIDATE` 618 schema/EXPRESS violations；M6 615 issues/3 defects 但 90min 后 defer、12.12M convergence 才 log-only |
| data-hall-mep-routing | checks | 0.0000 | **0.000** | batch D kit2 20:59:58Z | 2404 s；`ERR_EXEC`：L122 `cabinet.predefined_type='RACK'` → `IFC4.IfcFurniture` 无 `predefined_type`；M6 捕获 rc=1 但 convergence 才 log-only |
| foundation-strategy | checks-judge | 0.0000 | **0.041** | batch A kit4 16:52:07Z | P0-3 后 parseable=1.0，但 hard/objective 仍 0 |
| heat-rejection-life-cycle-cost | checks | 0.0000 | **0.000** | batch A kit0 17:49:39Z；重跑 `51235298405` @42d45a52 04:35Z 同为 0 | 重跑 4627 s：valid=0 items=0，ANNEX/LAB 均 `no PLANT rows`；6 个 DXF 首行非整数 group code（C_BAD_DXF×6）；register 42 行 matched31 / recall_hard .762 / wrong0，缺 R09,R12,R14,R22,R29；M4 wrong11 误报（run 早于 PR #100） |
| wind-diaphragm-shear | checks | 0.0000 | **0.030** | batch D kit1 01:24:28Z | 18135 s；p=.0754 hard=0 O=0；cost deck=Infinity、max_deflection .456in（batch A 146038in 已改善）；register recall_hard .273；M4 误报 rows26/wrong10 vs grader rows15/wrong2；convergence 时 T_REF 仅 log |

## 同批非 checks 题（供 29 题总表旁注，不属 checks 15 题）

| task | grading | v4 | 来源 |
|---|---|---:|---|
| fire-test-validation-memo | rubric | **0.548**（batch A .178） | batch E kit0 21:47:07Z（114/208，48 判据 34 过） |
| solar-witness-test-package | rubric | **0.254**（batch A .284） | batch E kit4 21:45:51Z（17/67，34 判据 16 过） |
| permission-to-operate-memo | rubric | 0.068 | batch B kit1 19:55:57Z |
| les-mesh-resolution | rubric | 1.000 | batch B kit0 20:13:45Z |
| emergency-spillway-check | rubric | 0.297 | batch B kit2 20:18:05Z |
| engineers-estimate-check | rubric | 0.065 | batch B kit2 20:18:05Z |
| backfeed-energization-reply | rubric | 0.082 | batch C kit2 20:18:35Z |
| footing-settlement-verification | rubric | **0.468**（旧 .323） | batch E kit1 21:27:58Z（29/62，5 败 33 权重） |
| shoring-design-verification | rubric | **0.139**（旧 .484） | batch E kit0 21:47:07Z（17/122，24 败 105 权重；结论写反+漏项；M3 DP_NO_DECISION 在 convergence 仅 log） |
| fill-compaction-acceptance | rubric | **0.019**（旧 .278） | batch E kit2 01:25:48Z（2/108，26 败；首次 judge 840s 超时，attempt1-regrade1 终分） |
| solar-supplemental-review | rubric | **0.065**（旧 .273） | batch E kit3 00:14:59Z（5/77，19 败；Screen A/B/C/E 整节缺失、2,400 kW 写错） |
| landscape-sheet-revision | rubric | **0.078**（旧 .026） | batch C 重跑 `51235238413` 04:03Z（6/77，18 判据 4 过；Condition 14、HOA frontage、CP determination、12/16 日期等 14 条未写） |

## 批次汇总

- **checks 15 题**（v4 最新已出分；heat 暂按 0 计、重跑中）：合计 0.5368，均值 **0.0358**。
- batch A checks 6 题：data-hall-mep-routing / offset / data-center / wind / heat 均 0.000，foundation 0.041；6 题均值 **0.0069**；batch A 全部 8 题均值 **0.0629**。
- batch B 8/8：les 1.000、emergency .297、roof .131、device .087、frame .085、permission .068、engineers .065、seismic .000；均值 **0.2166**。
- batch C 7/7 可计分：eor .027、division 0、mv .019、lv .073、backfeed .082、cooling .044、landscape .078；原 6 题均值 **0.0409**，7 题均值 **0.0462**。
- batch D 5/5 已出分：data-center 0、wind .030、routing 0、offset 0、heat 0（`51235298405` 04:35Z，4627 s）；4 题均值 **0.0075**，5 题均值 **0.0060**。
- batch E 6 题 rubric：footing .468、fire .548、solar-witness .254、shoring .139、solar-supp .065、fill .019；均值 **0.2487**；退分三题经日志核对为模型内容错误/漏项，不是新 harness 检查误伤（详见 `CHECKS_60_GAP_ANALYSIS.md` §5.5.4）。
