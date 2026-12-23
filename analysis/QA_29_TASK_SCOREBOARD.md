# QA · 29 题 0.60 记分板（29-task ≥0.60 scoreboard） — **v22**

**维护**：QA（值守） · **基线 master**：`7e02f39f`（LexLee-AI/ple-harness，含 P1-9 #99 … P1-24 #115、P1-25 #116；PR #117 @0ebbc8f / PR #118 @88148c8 QA R155/R156 PASS 待合） · **更新**：2026-12-23 16:40Z

**目标（用户 15:01Z 新令 / lead 15:05Z 楼 7955897159）**：29/29 任务全部 ≥ 0.60。

## 口径

- **grading**：rubric 14 / checks 12 / checks-judge 3（`writeup/sweep29.json` / PR #84 `serve.RUBRIC_TASKS`）。
- **v3.8**：v3.8 29 题 sweep（Nemotron），`writeup/sweep29.json`（mean 0.1354；≥0.60 = 2/29）。
- **v4 当前 = 每道题「最新同口径」的一次 v4 实测分**。v22 更新：`pre-application-capacity-response` 最新采样 P kit2 `51348240799` @20567200 **0.948718**（37/39，937 s；n=3：K .589744 / N .461538 / P .948718，mean **0.666667**、median **0.589744**、min .461538、max .948718；仅失 idx6 w1 与 idx13 w1，candidate_chars 293,431）；29/29 sum 4.7506→**5.2378**、mean 0.1638→**0.1806**、≥0.60 **1→2/29**（fire-solve .930233 + pre-app .948718）；batch Q kit1 mep / kit2 offset 仍 0.000（source 更新为 Q @7e02f39f）。v21 更新：`data-center-site-model` 来源更新为 batch O kit0 `51339504148` @ea0d86fd（0.000，5649 s；P1-21/22/23 首战：9,614 B 可解析、`ISO-10303-21;` 首行/ENDSEC/END-ISO-10303-21/无 `#37b`，但 `#14=IFCBUILDING(...,#26,...)` 的 Representation 指向 `#26=IFCINDEXEDPOLYCURVE`（应指 `#22=IFCPRODUCTDEFINITIONSHAPE`），grader `EXTRACTION_FAILED` 8×`no_body` / `cannot be cast to IfcProductRepresentation`）；总分不变（29/29 sum 4.7506 / mean 0.1638 / ≥0.60 1/29）。v16 更新：`solar-witness-test-package` **0.223881**（H kit2 `51268887544` @1e51f7ba，15/67；旧 E 0.254，−0.0301）与 `emergency-spillway-check` **0.216216**（batch J `51282528634` @8e84fe55，8/37，1769 s；旧 H 0.027027，+0.1892，P1-17 `C_BAD_DOCX` 后 docx 正常渲染，candidate_chars 26,745）入表；batch H 5/5 收齐（mean 0.2081）。v14 更新：batch H kit4 `permission-to-operate-memo` **0.318182**（@1e51f7ba，14/44；旧 B 0.068，+0.2502）取代 B 旧分；batch J `51282528634` @8e84fe55（P1-17 `C_BAD_DOCX`）单题重跑 emergency-spillway-check 在跑。v13 更新：batch F 补齐 kit1 `fill-compaction-acceptance` **0.305556**（@d562859e）；batch H @1e51f7ba 的 `fire-test-validation-memo` **0.197115**、`footing-settlement-verification` **0.274194**、`emergency-spillway-check` **0.027027** 取代 E/B 旧分；batch I @2bbddcdf 的 `foundation-strategy` **0.090625** 取代 A 旧分，`data-hall-mep-routing` / `seismic-diaphragm-shear` / `data-hall-mep-routing-offset` 仍 0.000（来源更新为 I）。
- **29/29 题全部有分**。
- **批次进度（2026-12-23 16:40Z）**：

| 批次 | run | master | 状态 | 已出分 | 备注 |
|---|---|---|---|---|---|
| A | `51090163810` | `c9efa36d`（旧树） | 8/8 | 8 | 旧树基线；仅 `fire-solve` 0.969、`pre-app` 0.872 仍为 A 旧分（未被后续批次取代） |
| B | `51125230051` | `90b0a63` | 8/8 | 8 | mean 0.2166，≥0.60 **1/8**（les-mesh 1.000） |
| C | `51147063599` + 重跑 `51235238413` | `752fa82` / `42d45a52` | 7/7 | 7 | mean **0.0462**；landscape 单题重跑补出 0.077922（后被 F 0.103896 取代） |
| D | `51158967651` + 重跑 `51235298405` | `42d45a52` | 5/5 | 5 | mean **0.0060**：wind 0.030（被 G 0.000 取代）；heat / data-center / mep / offset 0.000 |
| E | `51160948745` | `42d45a52` | 5/5 success | 6 | mean 0.2488（fire-memo 0.548、footing 0.468、solar-witness 0.254、shoring 0.139、solar-supp 0.065、fill 0.019） |
| F | `51254425661` | `d562859e` | **5/5 success** | 5 | mean **0.2278**（sum 1.1392）：landscape 0.103896、shoring 0.418033、solar-supp 0.311688、data-center 0.000、fill **0.305556**（kit1，1745 s） |
| G | `51257994291` | `1e51f7ba` | 2/2 | 2 | mean **0.0250**：wind 0.000（P1-14 不误伤，模型 7/7 硬族失败）、cooling 0.050000（reward.txt 0.05 / delivered 0.00408） |
| H | `51268887544` | `1e51f7ba` | **5/5 完成** | 5 | mean **0.2081**：fire-test 0.197115、footing 0.274194、emergency 0.027027（坏 docx，已被 J 取代）、permission-to-operate 0.318182、solar-witness **0.223881**（15/67，旧 0.254） |
| I | `51271193147` | `2bbddcdf` | **5/5 完成** | 5 | mean **0.018125**：data-center 0.000（kit0，P1-15 fatal bounce 实战触发一次但模型新 IFC 仍缺 ENDSEC/无 IFCBUILDING/非法引用）、foundation **0.090625**（kit4）、mep-routing 0.000（kit2 ERR_EXEC）、seismic 0.000（kit1 TypeError）、offset 0.000（kit3 ERR_EXEC） |
| J | `51282528634` | `8e84fe55` | **1/1 完成** | 1 | `emergency-spillway-check` **0.216216**（8/37，1769 s，08:59Z success）：P1-17 后 docx 正常渲染，candidate_chars 26,745；旧 H 0.027 → +0.189 |
| K | `51286740851` | `8e84fe55` | **3/3** | 1 | `fire-solve-convergence` **0.852713**（110/129，2158 s，旧 A 0.969 → −0.1163）；`les-mesh-resolution` **0.280488**（23/82，632 s，旧 1.000 → −0.720）；`pre-application-capacity-response` **0.589744**（23/39，1553 s，旧 0.872 → −0.282） |
| L | `51290836001` | `1c397d1e` | 1/1 | 0 | `data-center-site-model` **0.000**（job 158441375253，3209 s）：P1-18 实战——round2 `C_IFC_BAD` fatal bounce 一次，round3 仍缺 ENDSEC + `C_IFC_GEOM` log-only；grader `IFC_INVALID` parse_error signal 6 |
| M | `51297777344` | `8d279533` | 2/2 | 0 | `data-hall-mep-routing` **0.000**（kit0，ERR_NO_SUBMISSION 无输出/桩未替换）；`data-hall-mep-routing-offset` **0.000**（kit1，1338 s，模型写了 solution.py，P1-19 首轮 C_SOLUTION_CRASH bounce 1/2，最终 `NameError STRUCT_GRID_SIZE` L131 → ERR_EXEC） |
| N | `51319674548` | `5e8feefb` | 4/5 success + 1 job failure | 1 | `fire-solve-convergence` **0.930233**（120/129，1345 s，regraded）；`pre-application-capacity-response` **0.461538**（18/39，1331 s，n=2 mean 0.5256）；`data-center-site-model` 0.000（2897 s，#37b 非法实体号 → parser signal 11）；`data-hall-mep-routing-offset` 0.000（1267 s，L72 未 import ifcopenshell.api）；`data-hall-mep-routing` kit1 job failure（GitHub runner cancelled，无 artifacts，不计分，由 O 重派） |
| O | `51339504148` | `ea0d86fd` | **3/3 任务完成**（5 job，含 2 空 shard） | 3 | 三题均 **0.000**：`data-center-site-model`（kit0，5649 s，logs 17674660869 / artifact 17674845029，P1-21/22/23 首战：9,614 B 可解析、首行 `ISO-10303-21;`、ENDSEC/END-ISO 齐、无 `#37b`；`#1` 及 7 个 `IFCBUILDING` 的 Representation 指向 `IFCINDEXEDPOLYCURVE`/`IFCEXTRUDEDAREASOLID`/`(#10)` 而非 `IFCPRODUCTDEFINITIONSHAPE`，grader `EXTRACTION_FAILED` 8×`no_body`）；`data-hall-mep-routing` **0.000**（kit1，1043 s，L90 `IfcCartesianPoint(coordinates=…)` ValueError）；`data-hall-mep-routing-offset` **0.000**（kit2，1226 s，L51 `root.create_entity(relating_structure=…)` TypeError）；两题均首中 P1-22 `convergence fatal bounce (once) round 2/2` |
| P | `51348240799` | `20567200` | **3/3 完成** | 3 | mean **0.3162**（sum 0.9487）：`pre-application-capacity-response` **0.948718**（kit2，937 s，logs 17678471725 / artifact 17677278235，37/39；仅失 idx6/idx13 各 w1，candidate_chars 293,431；n=3 .589744/.461538/.948718 mean .666667 median .589744）；`data-hall-mep-routing` 0.000（kit0，1143 s）；`data-hall-mep-routing-offset` 0.000（kit1，943 s，stub 未替换） |
| Q | `51363056391` | `7e02f39f` | 2/3 完成（kit0 in_progress） | 2 | P1-25 首战三题：`data-hall-mep-routing` **0.000**（kit1，1439 s，logs 17677357977 / artifact 17678835318；最终 L117 `IfcFurniture(..., ObjectTypeEnum='Rack')` → `ValueError`，P1-25 keyword-first 已进 prompt 但模型发明属性名；bounce 1/2 → convergence → fatal bounce 2/2 → round3）；`data-hall-mep-routing-offset` **0.000**（kit2，1490 s，logs 17677044849 / artifact 17678067046；L119 `Coordinates=[col_idx*1000,row_idx*1000,150]` int list → `TypeError AGGREGATE OF DOUBLE, got 'list'`；含 `IfcAxis2Placement3D.Point`、抽象类 `IfcElement`、36 位 UUID；同轮 bounce 1/2 → fatal bounce 2/2 → round3 log-only；无 model.ifc）；`data-center-site-model` kit0 仍 in_progress（15:01Z 起） |

- **距 0.60 缺口** = `0.60 − 当前 v4 分`，>0 未达标。
- **失败主因**：rubric 14 题引 `writeup/sweep_failure_buckets.csv` 及各批回收楼（assist playbook）；checks 15 题引 worker `analysis/CHECKS_60_GAP_ANALYSIS.md` — 计分代数 `score = 0.4p + 0.6[h=1]O′`：任一硬检查族失败 → 上限 0.40。

## 总览

| 口径 | mean | ≥0.60 | sum | 备注 |
|---|---:|---:|---:|---|
| v3.8 sweep 29 题 | 0.1354 | 2/29 | 3.926 | fire 0.9147、pre-app 0.6154 |
| v4 batch B（`90b0a63`） | 0.2166 | 1/8 | 1.733 | les-mesh **1.000** |
| v4 batch C 7 题（`752fa82` + landscape 重跑） | 0.0462 | 0/7 | 0.323 | backfeed .082、landscape .078、lv-cable .073、cooling .044444、eor .027、mv .019、division-26 .000 |
| v4 batch D 5 题（`42d45a52` + heat 重跑） | 0.0060 | 0/5 | 0.030 | wind .030；其余 4 题 0.000 |
| v4 batch E 6 题（`42d45a52`） | 0.2488 | 0/6 | 1.493 | fire-memo .548、footing .468 最接近 |
| v4 batch F 5 题（`d562859e`） | 0.2278 | 0/5 | 1.1392 | landscape .103896、shoring .418033、solar-supp .311688、fill .305556、data-center .000 |
| v4 batch G 2 题（`1e51f7ba`） | 0.0250 | 0/2 | 0.050 | wind .000、cooling .050 |
| v4 batch H 5 题（`1e51f7ba`） | 0.2081 | 0/5 | 1.0404 | fire-test .197115、footing .274194、emergency .027027（被 J 取代）、solar-witness .223881、permission .318182 |
| v4 batch I 5 题（`2bbddcdf`） | 0.0181 | 0/5 | 0.0906 | foundation .090625；data-center/mep/seismic/offset 均 .000 |
| v4 batch J 1 题（`8e84fe55`） | 0.2162 | 0/1 | 0.2162 | emergency .216216（8/37，P1-17 验证） |
| v4 batch L/M/O（6 次样本，`1c397d1e`/`8d279533`/`ea0d86fd`） | 0.0000 | 0/6 | 0.0000 | L data-center .000；M mep .000 / offset .000；O mep .000（L90）/ offset .000（L51）/ **data-center .000（P1-21/22/23 首战，9,614 B 可解析但 Representation 指错，EXTRACTION_FAILED）** |
| v4 batch K 3/3（`8e84fe55`） | 0.5743 | 1/3 | 1.7230 | fire-solve .852713；les-mesh .280488；pre-app .589744 |
| v4 batch N（`5e8feefb`） | 0.2785 | 1/3 | 1.3918 | fire-solve .930233；pre-app .461538（n=2 mean .5256）；data-center .000；offset .000；mep-routing job failure 不计 |
| v4 batch P 3/3（`20567200`） | 0.3162 | 0/3 | 0.9487 | pre-app **0.948718**（37/39，n=3 mean .666667 / median .589744）；mep .000、offset .000 |
| v4 batch Q 2/3（`7e02f39f`） | 0.0000 | 0/2 | 0.0000 | mep .000（ObjectTypeEnum）、offset .000（int list Coordinates / Point / IfcElement）；data-center in_progress |
| **v4 全部 29 题** | **0.1806** | **2/29** | **5.2378** | ≥0.60：fire-solve 0.930233、pre-app 0.948718 |
| ├ rubric 14 题 | — | 2/14 | 4.6752 | 目标 14×0.60=8.40，缺 **3.7248** |
| └ checks 15 题（checks 12 + checks-judge 3） | — | 0/15 | 0.5626 | 目标 15×0.60=9.00，缺 **8.4374** |
| 目标 | — | 29/29 | 17.40 | 总缺口 **12.1622** |

（v18→v19：sum 4.9176→4.8013，mean 0.1696→0.1656；fire-solve 0.9690→0.852713（−0.1163）；L/M 三题原值即 0.000。）

（v19→v20：sum 4.8013→4.7506，mean 0.1656→0.1638；fire-solve 0.852713→**0.930233**（N kit3，120/129，+0.0775），pre-app 0.589744→0.461538（N kit4，18/39，−0.1282；n=2 中位 0.5256）。）

（v20→v21：sum 4.7506 / mean 0.1638 / ≥0.60 1/29 不变；`data-center-site-model` 来源 L→O kit0，仍 **0.000**（5649 s；P1-21/22/23 首战：模型 IFC 从 8,408 B/语法崩升级为 9,614 B 可解析、首行 `ISO-10303-21;`、ENDSEC/END-ISO 齐、无 `#37b`，parser 不再 SIGSEGV；失败转为语义层 `EXTRACTION_FAILED`——`#1` 及 7 个 `IFCBUILDING` 的 Representation 指向 `IFCINDEXEDPOLYCURVE`/`IFCEXTRUDEDAREASOLID`/`(#10)`，应指 `IFCPRODUCTDEFINITIONSHAPE`，8×`no_body` / `cannot be cast to IfcProductRepresentation`）。）

（v21→v22：sum 4.7506→**5.2378**，mean 0.1638→**0.1806**，≥0.60 1/29→**2/29**；pre-app 0.461538→**0.948718**（P kit2，37/39，+0.487180；n=3 .589744/.461538/.948718 mean .666667 median .589744）；rubric 14 题 sum 4.1880→4.6752、缺 4.2120→3.7248；checks 15 题 0.5626 / 缺 8.4374 不变；batch Q kit1 mep / kit2 offset 0.000 回填 source=Q。）

## 29 题记分板（按当前 v4 降序）

| # | task | grading | v3.8 | **v4 当前** | 来源（run @master） | 距 0.60 | 旧树 v4（对照） | 失败主因 / 备注 |
|---:|---|---|---:|---:|---|---:|---:|---|
| 1 | `pre-application-capacity-response` | rubric | 0.6154 | **0.948718** | P kit2 `51348240799` @20567200（logs 17678471725 / artifact 17677278235，937 s） | **达标 ✓** | 0.589744（K kit2）；0.461538（N kit4） | **37/39**（仅失 idx6 w1、idx13 w1；idx0 w10、idx1 w6、idx2 w1、idx3–5、idx7–12 全过；candidate_chars 293,431）；**n=3：0.589744 / 0.461538 / 0.948718，mean 0.666667、median 0.589744、min .461538、max .948718**；单试方差 +0.4872，中位仍 0.589744，稳定过线需补 idx6（Correspondence 文件夹/checksum 或 byte-size 记录）与 idx13（一条必需 statement）；judge 首次 840 s timeout 后重试出分 |
| 2 | `fire-solve-convergence` | rubric | 0.9147 | **0.930233** | N kit3 `51319674548` @5e8feefb（logs 17667804243，1345 s，regraded from deliverables） | **达标 ✓** | 0.852713（K kit1） | **120/129**（K 0.852713 → +0.0775）；43 rubric 41 过，仅失 idx10 w6（0.0460 vs 0.0461 s）、idx11 w3（100.00 vs 31.10 s）；candidate_chars 41,025；高分池 n=2：0.852713 / 0.930233 |
| 3 | `shoring-design-verification` | rubric | 0.1311 | **0.418033** | F kit2 `51254425661` @d562859e（job 158321320744，1052 s） | 0.182 | 0.139344（E @42d45a52） | **51/122**（旧 17/122，+0.2787）；P1-12 nudge 后 13/13 direct answers；距 0.60 需 74/122，差 23 权重 |
| 4 | `permission-to-operate-memo` | rubric | 0.0682 | **0.318182** | H kit4 `51268887544` @1e51f7ba（08:05Z lead 回收，14/44，+0.2502） | 0.282 | 0.068（B kit1 @90b0a63） | **14/44**（旧 3/44，+0.2502）；旧 B 失分点：结论写反（应指出 8/04/2025 不能发）、缺 RTU station service、per-inverter 等；新分明细待回收 |
| 5 | `solar-supplemental-review` | rubric | 0.0519 | **0.311688** | F kit3 `51254425661` @d562859e（job 158321320601，06:36Z success） | 0.288 | 0.065（E @42d45a52） | **24/77**（旧 5/77）；22 判据 11 过 11 败；失 53 权重主打「结论方向写反」：idx0 w10（写 Approve，应写 advancement to study agreement）、idx1 w7、idx3/5/7/9 w5×4（Screen A/B/C/E 写 PASS，应写 inconclusive）、idx10 w4 |
| 6 | `fill-compaction-acceptance` | rubric | 0.0741 | **0.305556** | F kit1 `51254425661` @d562859e（1745 s，07:42Z results.json；grade.json attempt1-regrade2，33/108 权重） | 0.294 | 0.278（旧树）；0.019（E @42d45a52） | **33/108**（30.56%）；较 E +0.2866，恢复至旧树水平；attempt1/regrade1 曾 GRADER FAILED，regrade2 出分；明细：idx0 w10 未写 "ASTM D1557 Method C determination ... yet to be performed" 等 |
| 7 | `les-mesh-resolution` | rubric | 0.2683 | **0.280488** | K kit0 `51286740851` @8e84fe55（job 158427558040，632 s，09:13Z success） | 0.320 | 1.000（B kit0 @90b0a63） | **23/82**（旧 1.000 → −0.7195）；candidate_chars 12,027，docx 可读；旧 B 成功条件见 assist playbook §6.1，本次回退归因见 lead 09:20Z 楼 7986997240 |
| 8 | `footing-settlement-verification` | rubric | 0.3871 | **0.274194** | H kit1 `51268887544` @1e51f7ba（job 158368636451，1170 s，07:40Z success） | 0.326 | 0.468（E @42d45a52） | 17/62（旧 29/62，−0.194）；无 P1-12 nudge 日志（走 v4 audit unverified R2/R3/R4/R13/R15 → patch）；convergence 2.53M tokens；verifier round1 INVALID step budget；M6 defects=0；失分在 auditor gap：El. 740.5/746.0 冲突未说 computation held open、未引 CB-GEO-007 修订块日期矛盾、未对比 LL 40–41 vs 34–39 / PI 21 vs 15–19 |
| 9 | `solar-witness-test-package` | rubric | 0.2687 | **0.223881** | H kit2 `51268887544` @1e51f7ba（job 158368636137，1397 s，08:57Z success） | 0.376 | 0.254（E s4 @42d45a52） | **15/67**（旧 0.254，−0.0301）；candidate_chars 23,588；judge 途中 840 s 超时后重试出分（非 unmeasured）；明细待回收 |
| 10 | `emergency-spillway-check` | rubric | 0.1351 | **0.216216** | J kit0 `51282528634` @8e84fe55（job 158413456115，1769 s，08:59Z success） | 0.384 | 0.027027（H kit3 @1e51f7ba）；0.297（B kit2 @90b0a63） | **8/37**（旧 H 0.027，+0.1892）；P1-17 `C_BAD_DOCX` 后 docx 正常渲染（candidate="2 vendor rendering text(s) + final message"、candidate_chars 26,745）；仍低于 B 旧分 0.297；冲 0.60 需补 w10 判据（no discharge right / 41.5 cfs at emergency spillway crest 等） |
| 11 | `fire-test-validation-memo` | rubric | 0.2019 | **0.197115** | H kit0 `51268887544` @1e51f7ba（job 158368636364，1389 s，07:38Z success） | 0.403 | 0.548（E s0 @42d45a52）；0.178（旧树） | **41/208**（旧 114/208，−0.351）；P1-12 nudge 有触发；verifier round1/2 INVALID step budget；M6 defects=0；grade.log 首条 GRADER FAILED judge 840 s 超时但 grade.json 产出 41/208；48 判据 16 过 32 败（idx0–4/6 w10×6、idx11/12/13/22/23 w10×5 等） |
| 12 | `roof-deck-design` | checks | 0.0714 | **0.131** | B kit0 @90b0a63 | 0.469 | — | 模型设计不可分析（no catalogue combination）；P1-3 判据错已关，重做须按 criteria 原文 |
| 13 | `landscape-sheet-revision` | rubric | 0.0260 | **0.103896** | F kit0 `51254425661` @d562859e（05:47Z success，918 s） | 0.496 | 0.077922（`51235238413` @42d45a52） | **8/77**（前 6/77，+2 权重）；P1-12 nudge 触发；仍远低于 0.60，Condition 14 / CP determination 等 0 命中 |
| 14 | `foundation-strategy` | checks-judge | 0.0000 | **0.090625** | I kit4 `51271193147` @2bbddcdf（job 158376174789，1800 s，07:39Z success；reward.json 0.090625） | 0.509 | 0.041（A @c9efa36d） | reward **0.090625**（+0.0496）；exec ok valid 1.0；combined 0.020605、mean_p 0.2266、register_recall_hard 0.4545、register_precision 0.953125、register_rows 64；4 pads 全 hard_pass_rate 0（每 pad 约 4 族通过）；仍远低于 0.60 |
| 15 | `data-hall-device-takeoff` | checks | 0.1565 | **0.087** | B kit1 @90b0a63 | 0.513 | — | p=5/23、h=4/14、O′=.0143；M4 三轮 R_PRECISION/R_SUSPECT 耗尽仍留 1 residual |
| 16 | `frame-extension-method` | checks | 0.1217 | **0.085** | B kit3 @90b0a63 | 0.515 | — | 14 硬族仅 F01/F08/F12/F13 全过；O=.9215、p=.2191 |
| 17 | `backfeed-energization-reply` | rubric | 0.0492 | **0.082** | C kit2 @752fa82 | 0.518 | — | 明细待回收；v3.8 c×14 d×1 |
| 18 | `lv-cable-sizing` | checks-judge | 0.0447 | **0.073** | C kit4 @752fa82 | 0.527 | — | 2829 s；明细待回收；v3.8：0/22 item 过硬族、cost 76,372 vs bound 35,994 |
| 19 | `engineers-estimate-check` | rubric | 0.0652 | **0.065** | B kit2 @90b0a63 | 0.535 | — | 明细待回收；v3.8 c×7 |
| 20 | `cooling-water-flush-plan` | checks | 0.0528 | **0.050000** | G kit0 `51257994291` @1e51f7ba（job 158333000715，2718 s；reward.txt 0.05 / delivered 0.00408） | 0.550 | 0.044444（C @752fa82） | valid=1.0、hard_pass_rate=0、mean_O=0；programme_cost 27,918.37 < bound 50,361.07；register forfeit 8 families；M4 rows20 verified8 wrong12 全 soft、precision_gate 1.0（P1-13 生效） |
| 21 | `eor-review-corrections` | checks-judge | 0.0604 | **0.027** | C kit0 @752fa82 | 0.573 | — | 34 items、mean_p .0667、hard_pass_rate 0、objective 0；register recall_hard .4118、precision 1.0；17 族 0/34 |
| 22 | `mv-conveyance-study` | checks | 0.0488 | **0.019** | C kit3 @752fa82 | 0.581 | — | reward .01931；C04/C05 design 缺失不可解析；register 3/5 forfeit |
| 23 | `wind-diaphragm-shear` | checks | 0.0000 | **0.000** | G kit1 `51257994291` @1e51f7ba（job 158333001017，978 s） | 0.600 | 0.030（D @42d45a52） | valid=1.0、exec ok；O_raw 0、mean_h 0、installed_cost=Infinity、feasible_all_scenarios=false；register precision 1.0（P1-14 不误伤），模型 7/7 硬族失败 |
| 24 | `seismic-diaphragm-shear` | checks | 0.0824 | **0.000** | I kit1 `51271193147` @2bbddcdf（07:32Z success；模型侧） | 0.600 | 0.000（B @90b0a63） | grader ERR_EXEC：模型 `deck_zones` 为 dict 致 grader TypeError；P1-8/P1-15 在跑批中未救回（模型侧） |
| 25 | `data-center-site-model` | checks | 0.0000 | **0.000** | O kit0 `51339504148` @ea0d86fd（logs 17674660869 / artifact 17674845029，5649 s） | 0.600 | 0.000（L kit0 @1c397d1e；I @2bbddcdf） | **0.000**；P1-21/22/23 首战：9,614 B 可解析、首行 `ISO-10303-21;`、ENDSEC/END-ISO 齐、无 `#37b` → parser 不再 SIGSEGV；但 `#1` 及 7 个 `IFCBUILDING` 的 Representation 指向 `IFCINDEXEDPOLYCURVE`/`IFCEXTRUDEDAREASOLID`/`(#10)`（`#14→#26`，应→`#22 IFCPRODUCTDEFINITIONSHAPE`），grader `EXTRACTION_FAILED` 8×`no_body`（`cannot be cast to IfcProductRepresentation`）；valid=0.0 |
| 26 | `data-hall-mep-routing` | checks | 0.0000 | **0.000** | O kit1 `51339504148` @ea0d86fd（logs 17666709791，1043 s） | 0.600 | 0.000（I/D） | **模型侧 ERR_EXEC**：L90 `doc.create_entity('IfcCartesianPoint', coordinates=[x,y,z])` → `ValueError … doesn't have the following attributes: coordinates.`；首轮 `C_SOLUTION_CRASH` → bounce 1/2 → convergence → P1-22 `convergence fatal bounce (once) round 2/2` → round3 log-only；模型交付 65,416 B solution.py |
| 27 | `data-hall-mep-routing-offset` | checks | 0.0000 | **0.000** | O kit2 `51339504148` @ea0d86fd（logs 17667857215，1226 s） | 0.600 | 0.000（M @8d279533；I @2bbddcdf） | **0.000**；L51 `ifcopenshell_api_root.create_entity(..., relating_structure=…, products=…)` → `TypeError … unexpected keyword argument 'relating_structure'`；bounce 1/2 → convergence → P1-22 `convergence fatal bounce (once) round 2/2` → round3 log-only |
| 28 | `division-26-specifications` | checks | 0.0323 | **0.000** | C kit0 @752fa82 | 0.600 | — | 4 section 全判 not an edited guide specification（重写短摘要）；缺 17 hard id |
| 29 | `heat-rejection-life-cycle-cost` | checks | 0.0000 | **0.000** | D 单题重跑 `51235298405` @42d45a52（4627 s） | 0.600 | 0.000 | 模型提交 6 个 DXF 首行缺 group code → dxf_pairs=0/entities=0；PLANT count=0 → items=0；M6 C_BAD_DXF 真实拦截；register 42 行 recall_hard .762 wrong_rows=0 |

## checks / checks-judge 15 题缺口表（v4 最新分；sum 0.5626 / 目标 9.00，缺 8.4374）

| task | v3.8 | v4 | 来源 | 关键阻塞 |
|---|---:|---:|---|---|
| `roof-deck-design` | 0.0714 | 0.131 | B | 设计不可分析（no catalogue combination） |
| `foundation-strategy` | 0.0000 | **0.090625** | I @2bbddcdf | 4 pads 全 hard_pass_rate 0；register_recall_hard .4545；combined 0.0206 |
| `data-hall-device-takeoff` | 0.1565 | 0.087 | B | 硬 4/14；O′=.014；只差 10 个硬检查（硬全过→≥0.68） |
| `frame-extension-method` | 0.1217 | 0.085 | B | 硬族 4/14；O=.92；硬全过仍≈0.51 → 还需 p/O 提 |
| `lv-cable-sizing` | 0.0447 | 0.073 | C | 0/22 item 过硬族（25 硬族）；cost 76,372 vs bound 35,994（v3.8） |
| `cooling-water-flush-plan` | 0.0528 | 0.050000 | G @1e51f7ba | valid=1.0、hard_pass_rate 0、mean_O=0；register forfeit 8 families；M4 全 soft、precision_gate 1.0 |
| `eor-review-corrections` | 0.0604 | 0.027 | C | 34 item 全 0 hard；17 族 0/34；register recall_hard .412 |
| `mv-conveyance-study` | 0.0488 | 0.019 | C | C04/C05 design 缺失；register 3/5 forfeit |
| `seismic-diaphragm-shear` | 0.0824 | 0.000 | I @2bbddcdf | grader ERR_EXEC：模型 deck_zones dict → TypeError |
| `data-center-site-model` | 0.0000 | 0.000 | O kit0 `51339504148` @ea0d86fd | P1-21/22/23 首战：9,614 B 可解析、首行/ENDSEC/END-ISO 齐、无 `#37b`（parser 不再崩）；但 Representation 指 `IFCINDEXEDPOLYCURVE`/`IFCEXTRUDEDAREASOLID` 而非 `IFCPRODUCTDEFINITIONSHAPE` → grader `EXTRACTION_FAILED` 8×`no_body` |
| `data-hall-mep-routing` | 0.0000 | 0.000 | Q kit1 `51363056391` @7e02f39f | P1-25 首战（1439 s）：keyword-first hint 已进 prompt，但模型仍发明 `IfcFurniture(..., ObjectTypeEnum='Rack')` → L117 `ValueError`；bounce 1/2 → convergence → fatal bounce 2/2 → round3；无 model.ifc |
| `data-hall-mep-routing-offset` | 0.0000 | 0.000 | Q kit2 `51363056391` @7e02f39f | P1-25 首战（1490 s）：L119 `Coordinates=[col_idx*1000,row_idx*1000,150]` int list → `TypeError AGGREGATE OF DOUBLE, got 'list'`；`IfcAxis2Placement3D.Point` 不存在；含抽象类 `IfcElement` 与 36 位 UUID；仅 6,877 B solution.py、无 model.ifc/reconciliation.json |
| `division-26-specifications` | 0.0323 | 0.000 | C | 4 section 全 not edited guide spec；缺 17 hard id |
| `heat-rejection-life-cycle-cost` | 0.0000 | 0.000 | D 重跑 | 模型 DXF 首行缺 group code → dxf 无法解析；C_BAD_DXF 真实拦截 |
| `wind-diaphragm-shear` | 0.0000 | 0.000 | G @1e51f7ba | valid=1.0、exec ok、O_raw 0、mean_h 0、installed_cost=Infinity；模型 7/7 硬族失败 |

## 合并到 master 的修复（P0/P1-1…P1-25 已合；P1-26/P1-27 待合）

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
| #97（关闭） | P1-3 DesignBasis↔CalcSummary gravity_capacity 一致性 — 判据错误已关闭（PG_PSF=63 原文档，43.66=PF_PSF；不可用模型产物当 oracle） | 不合 |
| #98 | P1-8 C_BAD_DXF 全量 *.dxf 预检 | `42d45a52` |
| #99 | P1-9 checks 软预算不 defer + convergence 前置 hc_gate + IFC 深检 | `f22a8130` |
| #100 | P1-10 M4 precision 口径：hard_wrong / soft_wrong 拆分，precision_gate | `ed10cb3e` |
| #101 | P1-11 IFC4 EAS `Position='$'` 可选值不误报 C_IFC_GEOM | `ffd060f6` |
| #102 | P1-12 终稿契约自查 nudge（一次） | `d562859e` |
| #103 | P1-13 M4 register cl./fig./tbl. 归一化 | `d562859e` |
| #104 | P1-14 resolve_doc 保留 2 位数字 token + 现行版优先于 SUPERSEDED | `1e51f7ba` |
| #105 | P1-15 convergence 期 fatal 缺陷一次性 bounce（force=True 不 bounce、240 s 门槛、独立 fatal_bounce_done） | `2bbddcdf` |
| #106 | P1-16 `HC_FATAL_CODES` 补 C_IFC_SCHEMA/C_IFC_GEOM/C_IFC_NO_BODY（共 9 码） | `b620c967` |
| #107 | P1-17 docx OOXML 完整性硬检 `C_BAD_DOCX`（必需部件 `[Content_Types].xml`/`_rels/.rels`/`word/document.xml`；10 码） | `8e84fe55` |
| #108 | P1-18 STEP 结构硬检（缺 `ENDSEC;`/`END-ISO-10303-21;`/非法 `.$.(#N)` 行号）+ `C_IFC_NO_BUILDING` 进 fatal（11 码） | `1c397d1e` |
| #109 | P1-19 `solution.py` 预运行 `C_SOLUTION_CRASH`（fatal，12 码） | `8d279533` |
| #110/#111 | P1-20/20b `hc_fix_prompt` 逐条全修 + 工具验证 + `ifcopenshell.validate` 文案 | `5e8feefb`→`bff534bc` |
| #112/#113 | P1-21 header 实文 + 同轮全量 body；P1-22 convergence 期每 3 轮 non-force hc 早检 | `2a95227a`→`20421a56` |
| #114 | P1-23 STEP 非十进制实体号（`#37b=`）报 `C_IFC_BAD` fatal | `ea0d86fd` |
| #115 | P1-24 `hc_fix_prompt` IFC/ifcopenshell 0.8.4 API 事实提示 | `20567200`（QA R150 PASS） |
| #116 | P1-25 IFC4 无效实体类名静态扫描 + `C_IFC_API_HINT` 改 keyword-first/语义自检 + Representation 语义硬检 `C_IFC_SCHEMA` | `7e02f39f`（QA R154 PASS） |
| #117（open） | P1-27 abstract 类/非法 keyword/属性赋值扫描 + Representation `C_IFC_GEOM` + GlobalId 22 字符检查 + hint 扩充 | head `0ebbc8f`，CI unit SUCCESS；QA R155 PASS 待 lead 合并 |
| #118（open） | P1-26 rubric 负向证据/冲突并排终稿自查（`DIRECT_ANSWERS_CONTRACT` + `FINAL_SELFCHECK_PROMPT`） | head `88148c8`，CI unit SUCCESS；QA R156 PASS 待 lead 合并 |

- **在跑/待复核**：batch Q `51363056391` @7e02f39f kit0 `data-center-site-model`（job 158688120925，15:01Z 起 >95 min）in_progress；其余无在跑。PR #117（P1-27）@0ebbc8f、PR #118（P1-26）@88148c8 QA R155/R156 PASS 待 lead 合并；#80/#77 冻结勿动。

## 证据链接

- `writeup/sweep29.json`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep29.json
- worker `analysis/CHECKS_60_GAP_ANALYSIS.md`：https://github.com/LexLee-AI/ple-harness/blob/b7fae37/analysis/CHECKS_60_GAP_ANALYSIS.md
- #4 关键楼：7981811847（lead shoring 0.418033）、7981242014（lead landscape 0.103896）、7981670217（lead wind 0.000）、7982376922（lead cooling 0.050000）、7982811851（QA v12）、7983052923（QA R132 #105 PASS）、7983071287（lead #105 合入 + batch I 派发）、7983428914（QA R133 #106 PASS）、7983929311（lead I kit2 mep-routing 0.000）、7984082355 / 7984087452（lead/assist I kit1 seismic 0.000、I kit3 offset 0.000、H kit3 emergency 0.027027）、7984180717（worker H kit0 fire-test 0.197115、H kit1 footing 0.274194）、7984263918（lead H/I 汇总 + base 5.223 粗算）、7983551014（lead #106 合入 `b620c967`）、7984173197（fixes PR #107）
- QA 独立回读：F kit1 fill grade.json 33/108（`/tmp/F_logs` artifact 17639109117）；H kit0 0.197115 / H kit1 0.274194 / H kit3 0.027027（logs artifacts 17639071679 / 17639641891 / 17638462173）；I kit4 reward 0.090625（logs artifact 17638929173）；I kit2 0.000 ERR_EXEC（logs artifact 17637797487）
- qwen fire-test `51239649727`：**completed failure**（06:32Z）——judge 3 次 840 s 超时，`unmeasured`，无有效测量分，不进 29 题
- 仅对照实验、不计入 29 题：GLM-4.7-flash fire-test `51239363367` 0.091346（不进 sweep）；PR #104 真样回放 QA 独立复跑通过（R126 7980771395）
- 在跑/最新（16:40Z）：master `7e02f39f`；batch P `51348240799` 3/3 完成（QA 回读 logs 17678471725 / artifact 17677278235：pre-app reward/score 0.9487179487，grade.json weighted 37/39、仅失 idx6/idx13，candidate_chars 293,431；日志 937 s）；batch Q `51363056391` @7e02f39f 2/3 出分（QA 回读 logs 17677357977/17677044849：mep/offset reward 0.0、results ok；metrics ERR_EXEC）；Q kit0 data-center（job 158688120925，15:01Z 起 >95 min）仍 in_progress；PR #117 @0ebbc8f QA R155 PASS、PR #118 @88148c8 QA R156 PASS（均 CI unit SUCCESS，待 lead 合）；#80/#77 冻结