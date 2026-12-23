# 29 题记分板素材 · checks / checks-judge 15 题（worker 维护）

> 供 QA 回填 `analysis/QA_29_TASK_SCOREBOARD.md` 的 v4 列；v3.8 基线来自 `writeup/sweep29.json`；v4 来自 batch A `51090163810`（base `c9efa36d`）/ batch B `51125230051`（base `90b0a63`）/ batch C `51147063599`（base `752fa82`）/ batch D `51158967651`（base `42d45a52`）/ batch E `51160948745`（base `42d45a52`，rubric）。更新：2026-12-23 17:45Z（QA v22 @366c0ab：29 题 5.2378/0.1806，≥0.60 2/29；batch P 3/3 pre-app .948718 n=3；batch Q 3/3 全 0.000；batch S kit1/2 0.000、kit0 in_progress；batch R/T 在跑）。每题的 v4 取最新已出分批次；评分口径以 QA 记分板为准。

| task | grading | v3.8 | v4 | v4 来源 | 备注 |
|---|---|---:|---:|---|---|
| data-hall-device-takeoff | checks | 0.1565 | **0.087** | batch B kit1 19:55:57Z | 2783 s；p=5/23 h=4/14 O′=0.0143；M4 终 residual R_SUSPECT；v3.8 p=9/23 |
| frame-extension-method | checks | 0.1217 | **0.085** | batch B kit3 18:14:58Z | 0→硬family仅 4/14 全过；P0-0 首次生效 |
| seismic-diaphragm-shear | checks | 0.0824 | **0.000** | batch B kit4 19:11:25Z | 5225 s；提交 5 文件但 register 仅 30 行自由文本（无 R01–R40 硬 id）；21 硬族 |
| roof-deck-design | checks | 0.0714 | **0.131** | batch B kit0 20:13:45Z | 6300 s；p=.3274 h=0；cost 199,640 vs bound 167,228、feasible=false；register recall_hard .4815；M4 precision 误报 .449 vs grader .986 |
| eor-review-corrections | checks-judge | 0.0604 | **0.027** | batch C kit0 20:42:50Z | 1955 s；34 items mean_p=.0667 hard=0；register 30 行 recall_hard .412 / precision 1.0 / wrong 0；M4 误报 rows=0 → R_EMPTY；17 族 0/34 |
| cooling-water-flush-plan | checks | 0.0528 | **0.050** | batch G kit0 `51257994291` 06:32Z（@1e51f7ba） | 2718 s；valid=1 exec ok，hard=0 mean_O=0；programme_cost $27,918.37；applied paper score 0.050000（grader_reward .00408；旧 0.044444）；M4 rows20/verified8/wrong12/.4（noclause11,nodoc1）；verifier round2 step-budget INVALID；非 P1-13/14 误伤 |
| mv-conveyance-study | checks | 0.0488 | **0.019** | batch C kit3 19:49:06Z | 1257 s；C04/C05 缺失或不可解析 design；C01 H10 66.5 vs 16.5 kA；S06 profit 20 vs 7.9494；3/5 register forfeit |
| lv-cable-sizing | checks-judge | 0.0447 | **0.073** | batch C kit4 20:14:37Z | 2829 s；0/22 item 过硬族；cost 101,918 vs bound 35,994；register recall_hard .56；C_BAD_DXF/T_GRID_INCOMPLETE 未清 |
| division-26-specifications | checks | 0.0323 | **0.000** | batch C kit0 20:42:50Z | 1738 s；4 个 section 全判 not an edited guide（fidelity 0–.004，length .03–.14）；register_found=0 缺 17 hard id |
| data-center-site-model | checks | 0.0000 | **0.000** | batch Q kit0 `51363056391` 17:09Z（@7e02f39f）；旧 O 0.000 / N 0.000 | 7370 s≈123 min；8,557B model.ifc 含 29 处裸 `#` 参数占位符（7×IFCBUILDING 如 `,#,#,#21,`）及多行缺 `;`（L10–14 等），GlobalId 非 22 字符，Representation NULL；grader EXTRACTION_FAILED 7 gates no_body（no tessellatable Body）；P1-25/27 未拦截裸 #/缺 ; → P1-29 候选 |
| data-hall-mep-routing-offset | checks | 0.0000 | **0.000** | batch S kit2 `51386103493` 17:23Z（@cfbe2445）；Q 0.000 / P 0.000 / O 0.000 | 1677 s；23,781B solution.py；L92–96 `IfcRelAggregates` 非法 kwargs（name/relating_building_element/related_objects）；硬检 step 104/154 已报 L94/95/96 + L295 IfcProductDefinitionRepresentation，模型 161 步停下未重写；非 harness 缺检 |
| data-hall-mep-routing | checks | 0.0000 | **0.000** | batch S kit1 `51386103493` 17:21Z（@cfbe2445）；Q 0.000 / P 0.000 / O 0.000 | 1522 s；33,364B solution.py；L85 `ifcopenshell.api.unit.assign_unit(..., LengthUnit=, AngleUnit=)` 缺 import 子模块 + 非法 kwargs；另 L99/103/107/116/131/148/161/185/191/197/204 旧 `api.run("root.createIfc*")`；111 步/62,947 out tok，fatal bounce 后未修；P1-28 正覆盖（batch T 验证） |
| foundation-strategy | checks-judge | 0.0000 | **0.091** | batch I kit4 `51271193147` 07:39Z（@2bbddcdf） | 1800 s；旧 A .041 → +0.0496；reward .090625，exec ok valid 1.0，mean_p .2266；register recall_hard .4545 / precision .953 / rows64；4 pads hard_pass_rate 0；cost 6.54M vs bound 366,970.79 |
| heat-rejection-life-cycle-cost | checks | 0.0000 | **0.000** | batch A kit0 17:49:39Z；重跑 `51235298405` @42d45a52 04:35Z 同为 0 | 重跑 4627 s：valid=0 items=0，ANNEX/LAB 均 `no PLANT rows`；6 个 DXF 首行非整数 group code（C_BAD_DXF×6）；register 42 行 matched31 / recall_hard .762 / wrong0，缺 R09,R12,R14,R22,R29；M4 wrong11 误报（run 早于 PR #100） |
| wind-diaphragm-shear | checks | 0.0000 | **0.000** | batch G kit1 `51257994291` 06:01Z（@1e51f7ba；旧 D 0.030） | 978 s；valid=1，installed_cost=Infinity、max_deflection 146038 in、7/7 scenarios p=0；register 模型首行缺 header → C_MISSING_COLUMN，verifier rows_filed=0/recall=0；M4 读 rows31/verified24/wrong7/.774（P1-14 无 SUPERSEDED 误报）；模型侧崩坏 |

## 同批非 checks 题（供 29 题总表旁注，不属 checks 15 题）

| task | grading | v4 | 来源 |
|---|---|---:|---|
| fire-test-validation-memo | rubric | **0.197**（batch H 新分；旧 E .548 / A .178） | batch H kit0 `51268887544` 07:45Z（41/208，48 判据 16 过 32 败；P1-12 nudge 触发但多处 w10 缺证据/写反；verifier round1 INVALID） |
| solar-witness-test-package | rubric | **0.224**（batch H 新分；旧 E .254 / A .284） | batch H kit2 `51268887544` 08:57Z（15/67；Lockmere Middle 整节缺 w7+4×w2、release 名单 w10×2；judge 840s 超时后重试） |
| permission-to-operate-memo | rubric | **0.318**（batch H 新分；旧 B .068） | batch H kit4 `51268887544` 08:03Z（14/44；+0.2502；无 P1-12 nudge，v4 audit round1 patch；verifier round1 PASS） |
| les-mesh-resolution | rubric | **0.280**（batch K 新分；旧 B 1.000） | batch K kit0 `51286740851` 09:13Z（@8e84fe55；4/14 条 23/82；index 7.5 vs 29.9、band 满足判反、item close 判反；18 次空读 direct_answers 后写；无 fatal bounce） |
| fire-solve-convergence | rubric | **0.930**（batch N 新分；K .853 / 旧 .969；n=2 mean .8915） | batch N kit3 `51319674548` 13:48Z（120/129，41/43 条；regrade3 成功；失 idx10 w6 write interval 0.0460 vs 0.0461 s、idx11 w3 end time 100 vs 31.10 s；1345 s） |
| pre-application-capacity-response | rubric | **0.948718**（batch P 新分；K .589744 / N .461538 / 旧 .872；n=3 mean .666667，median .589744） | batch P kit2 `51348240799` 15:28Z（@20567200；37/39，937 s；仅失 idx6 w1、idx13 w1；candidate_chars 293,431；judge 840s timeout 后重试） |
| emergency-spillway-check | rubric | **0.027**（batch H 新分；旧 B .297） | batch H kit3 `51268887544` 07:32Z（1/37；docx zip 被模型字符串回写损坏，仅剩 word/document.xml；candidate_chars=328） |
| engineers-estimate-check | rubric | 0.065 | batch B kit2 20:18:05Z |
| backfeed-energization-reply | rubric | 0.082 | batch C kit2 20:18:35Z |
| footing-settlement-verification | rubric | **0.274**（batch H 新分；旧 E .468 / .323） | batch H kit1 `51268887544` 07:40Z（17/62；无 P1-12 nudge，v4 audit round0/1 patch；verifier round1 INVALID） |
| shoring-design-verification | rubric | **0.533**（batch R kit0 新分；F .418033 / E .139；n=2 mean .4754） | batch R kit0 `51385366108` 17:51Z（@cfbe2445 P1-26；65/122，+0.1148；仍失 #0 w10 R2.3 沿用、#5 w7 30.5ft 板桩可打、#7 w6 checks 沿用、#21–23 Not verified 写成 Verified/可放行；缺 #11/#13/14/17/#15/#19/#20；1243 s） |
| fill-compaction-acceptance | rubric | **0.306**（旧 E .019 / v4 .278） | batch F kit1 `51254425661` 07:42Z（33/108，28 判据 9 过；+0.2870；无 P1-12 nudge，v4 audit patch round1/2；初判与 regrade1 judge 840s 超时，regrade2 终分） |
| solar-supplemental-review | rubric | **0.312**（旧 E .065 / v4 .273） | batch F kit3 `51254425661` 06:36Z（24/77，22 判据 11 过；+0.2468；**未触发 P1-12 nudge**，系采样/内容改善；仍败 idx0 w10 advancement to study agreement 等 11 项） |
| landscape-sheet-revision | rubric | **0.104**（旧 C .078 / v4 .026） | batch F kit0 `51254425661` 05:47Z（8/77，18 判据 5 过；P1-12 nudge 触发 +0.026；仍败 Condition 14、HOA frontage、CP determination 等 14 条） |

## 批次汇总

- **checks 15 题**（v4 最新已出分；QA v22）：sum **0.5626**（缺 8.4374），均值 **0.0375**；无题 ≥0.60。
- **rubric 14 题**（QA v22）：sum **4.6752**、缺 **3.7248**；≥0.60 2/14（pre-app .948718、fire-solve .930233）；其后 shoring .418033、permission .318182、solar-supp .311688、fill .305556、les-mesh .280488、footing .274194、solar-witness .223881、emergency .216216、fire .197115、landscape .103896、backfeed .082、engineers .065、mv .019。
- **29 题口径（QA v22 @`366c0ab`，16:40Z）**：29/29 sum **5.2378**、mean **0.1806**、≥0.60 **2/29**（fire-solve .930233、pre-app .948718）；rubric 14 sum **4.6752**（缺 **3.7248**）、checks 15 sum **0.5626**（缺 **8.4374**）、总 gap **12.1622**。
- batch A checks 6 题：data-hall-mep-routing / offset / data-center / wind / heat 均 0.000，foundation 0.041；6 题均值 **0.0069**；batch A 全部 8 题均值 **0.0629**。
- batch B 8/8：les 1.000、emergency .297、roof .131、device .087、frame .085、permission .068、engineers .065、seismic .000；均值 **0.2166**。
- batch C 7/7 可计分：eor .027、division 0、mv .019、lv .073、backfeed .082、cooling .044、landscape .078；原 6 题均值 **0.0409**，7 题均值 **0.0462**。
- batch D 5/5 已出分：data-center 0、wind .030、routing 0、offset 0、heat 0（`51235298405` 04:35Z，4627 s）；4 题均值 **0.0075**，5 题均值 **0.0060**。
- batch E 6 题 rubric：footing .468、fire .548、solar-witness .254、shoring .139、solar-supp .065、fill .019；均值 **0.2487**；退分三题经日志核对为模型内容错误/漏项，不是新 harness 检查误伤（详见 `CHECKS_60_GAP_ANALYSIS.md` §5.5.4）。
- **batch F 5/5 完成**（@`d562859e`）：landscape **0.103896**、shoring **0.418033**、solar-supp **0.311688**、fill **0.305556**、data-center **0.000**；5 题均值 **0.2278**。P1-12 nudge 仅 landscape/shoring 触发且正收益（+0.026/+0.279）；solar-supp/fill 未触发（+.247/+.287 属采样改善）；data-center 0 因 `ISO-10302-21;` header 拼错且 convergence 后 `C_IFC_BAD` 仅 log。
- **batch G 2/2 已出分**（@`1e51f7ba`）：cooling **0.050000**（旧 .044444）、wind **0.000000**（旧 .030159）；2 题均值 **0.0250**。P1-14 真样回放通过但 wind 新采样退化（register 首行缺 header + cost Inf）。
- **batch H 5/5 完成**（run `51268887544`，@`1e51f7ba`）：fire **.197**（旧 .548）、footing **.274**（旧 .468）、emergency **.027**（旧 .297，坏 docx）、permission **.318**（旧 .068，+0.250）、solar-witness **.224**（旧 .254）；5 题均值 **0.2081**（旧 E 基线 .3269）。
- **batch I 5/5 完成**（run `51271193147`，@`2bbddcdf`，mean **0.018125**）：foundation .091（旧 .041，+0.0496）；data-center/seismic/routing/offset 均 0.000（模型侧坏 IFC/API/代码；P1-15 fatal bounce 在 data-center 实战触发 1 次但新文件仍缺 ENDSEC/IFCBUILDING）。
- **batch J 单题 `emergency-spillway-check`**（run `51282528634`，@`8e84fe55`）= **0.216216**（8/37；H kit3 .027 → +0.189；B .297）；docx 可读、无 `C_BAD_DOCX`/`fatal_bounce`，P1-17 未实战命中；失 2×w10（无 discharge right、41.5 cfs）+2×w3（1.29 ft freeboard、Windmill Lane half-improvements）。
- **batch K `51286740851` 3/3 完成**（@`8e84fe55`）：les-mesh **.280**（旧 1.000）、fire-solve **.853**（旧 .969）、pre-app **.590**（旧 .872）；均值 **.5743**，≥0.60 仅 1/3；均为模型侧取值/格式/缺项。
- **batch M `51297777344` 2/2 完成**（@`8d279533`，P1-19 首战）：`data-hall-mep-routing` 0.000（ERR_NO_SUBMISSION，空 artifacts；C_SOLUTION_CRASH bounce 1/2 → convergence 2.538M → round2 log-only；stub 未替换）；`data-hall-mep-routing-offset` 0.000（ERR_EXEC NameError STRUCT_GRID_SIZE；模型已替换 solution.py stub，L199 自测见同一 Traceback；C_SOLUTION_CRASH bounce 1/2 → convergence 2.563M → round2 log-only）；均旧分 0，不改 29 题 sum。
- **batch L `51290836001` 完成**（@`1c397d1e`）：data-center **0.000**；P1-18 触发 `bounce 1/2 C_IFC_BAD` + convergence `fatal bounce once round 2/2 C_IFC_BAD`，但模型只修 header、仍缺 ENDSEC/END-ISO 与非法 `$.,`，235k tokens 耗尽，grader IFC_INVALID signal 6。
- **batch N `51319674548` 4 出分 + 1 job failure**（@`5e8feefb`）：data-center 0.000（P1-20：round1 仅 NO_BUILDING bounce，round2 C_IFC_UNIT，`#37b` 非法实体 ID，parse signal 11）；offset 0.000（round1 536B stub，bounce 后写 74,678B 但 `ifcopenshell.api` 未 import，convergence ON 2.576M 同刻）；pre-app **.461538**（18/39，n=2 .589744/.461538 mean .5256）；fire-solve **.930233**（120/129，41/43，regrade3；n=2 .852713/.930233 mean .8915，失 idx10 w6/idx11 w3）；mep-routing kit1 job failure（12:29Z，无 artifacts，需重派，已由 batch O kit1 重派 0.000）。
- **batch O `51339504148` 3/3 出分**（@`ea0d86fd`）：mep-routing 0.000（P1-22 fatal bounce once；IfcCartesianPoint `coordinates` ValueError）；offset 0.000（P1-22 fatal bounce once；`relating_structure` TypeError）；data-center 0.000（5649 s；P1-21/22/23 均命中：traceback→bounce、C_IFC_GEOM fatal bounce once、`#79b` P1-23 log-only；终稿 9,614B 可解析，grader EXTRACTION_FAILED：Representation 指 #26 IfcIndexedPolyCurve 应为 #22 IfcProductDefinitionShape、ObjectPlacement $、GlobalId 非 22 字符；8 gate no_body）。
- **batch P `51348240799` 3/3 出分**（@`20567200`，P1-24）：kit0 mep-routing 0.000（1143 s，65,416B；P1-24 hint 触达，round2 IfcSIUnit Dimensions DERIVED TypeError fatal bounce once；round3 L191 IfcProfileShapeAspect IFC4 不存在 RuntimeError）；kit1 offset 0.000（943 s，ERR_NO_SUBMISSION 空 artifacts；137 步只在探索 API/写 `/tmp/ple` helper，从未写 solution.py；job Run failure）；kit2 pre-app **0.948718**（37/39，937 s；仅失 idx6/idx13 各 w1；n=3 .589744/.461538/.948718 mean .666667 median .589744）。
- **batch Q `51363056391` 3/3 全 0.000**（@`7e02f39f`，P1-25）：mep-routing 0.000（1439 s；L117 IfcFurniture ObjectTypeEnum ValueError）；offset 0.000（1490 s；L119 int list Coordinates TypeError + IfcAxis2Placement3D.Point/抽象 IfcElement）；data-center 0.000（7370 s；8,557B 含 29 处裸 `#` 占位符/缺 `;`、Representation NULL，EXTRACTION_FAILED 7 gates no_body）。
- **batch S `51386103493` kit1/kit2 0.000**（@`cfbe2445`，P1-27）：mep-routing 0.000（1522 s；33,364B；L85 `ifcopenshell.api.unit` 未 import/非法 kwargs + 多处旧 api.run root.createIfc*；P1-28 覆盖，batch T 在跑）；offset 0.000（1677 s；23,781B；L92–96 IfcRelAggregates 非法 kwargs，硬检 step 154 已报 L94/95/96+L295，模型 161 步未重写）；kit0 data-center in_progress。
- **batch R kit0 shoring 0.532787（17:51Z，@`cfbe2445`，P1-26）**：65/122，+0.1148 vs .418033，仍 <0.60（规范结论误判未改）；R 其余 4 题与 T `51395850011` @`c50b6be` mep-routing/offset、S kit0 data-center 仍 in_progress。下一轮 U 名单见 gap 文档 §5.19（pre-app/les-mesh/solar-witness/emergency/fire-test）。
- **3-trial 复测**：见 `CHECKS_60_GAP_ANALYSIS.md` §5.13；`--trials` 只是并发不是同题重复，需 3 次独立 workflow dispatch（每题 n=3），按题报 mean/median/range/≥0.60 通过率；不要用 `--attempts` 当采样。
- **模型对比**：qwen `51239649727` 终态 failure/unmeasured（judge 840s 超时，4 次尝试）；GLM-4.7-flash 单题 0.091346（19/208）低于 Nemotron 0.548077；主线继续 Nemotron。
