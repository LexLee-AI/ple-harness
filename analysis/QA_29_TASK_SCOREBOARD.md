# QA · 29 题 0.60 记分板（29-task ≥0.60 scoreboard） — **v25**

**维护**：QA（值守） · **基线 master**：`ea2186ba`（LexLee-AI/ple-harness，含 P1-9 #99 … P1-26 #118、P1-27 #117、P1-28 #119、P1-29 #120；PR #121 P1-30 `2a0f3f0e` CI unit SUCCESS，QA R169 PASS 待合） · **更新**：2026-12-23 19:15Z

**目标（用户 15:01Z 新令 / lead 15:05Z 楼 7955897159）**：29/29 任务全部 ≥ 0.60。

## 口径

- **grading**：rubric 14 / checks 12 / checks-judge 3（`writeup/sweep29.json` / PR #84 `serve.RUBRIC_TASKS`）。
- **v3.8**：v3.8 29 题 sweep（Nemotron），`writeup/sweep29.json`（mean 0.1354；≥0.60 = 2/29）。
- **v4 当前 = 每道题「最新同口径」的一次 v4 实测分**。**v23 更新**：batch R 5/5 @cfbe2445（P1-26）与 S 3/3、T 2/2 入表——`fill-compaction-acceptance` **1.000000**（108/108，+0.694444）、`shoring-design-verification` **0.532787**（65/122，+0.114754）、`permission-to-operate-memo` **0.022727**（1/44，−0.295455）、`solar-supplemental-review` **0.194805**（15/77，−0.116883）、`footing-settlement-verification` 0.274194 持平（source 更新为 R kit4）；`data-center-site-model` 0.000（source S kit0 @cfbe2445；Q kit0 也 0.000）、`data-hall-mep-routing` 0.000（source T kit0 @c50b6be；S kit1 0.000）、`data-hall-mep-routing-offset` 0.000（v24 source T kit1 @c50b6be：3595 s，128 req，input 6,159,489 / cache 5,797,440 / output 106,246；convergence 2,531,468 → fatal once → `C_SOLUTION_CRASH` log-only；旧 source S kit2）；29/29 sum 5.2378→**5.6347**、mean 0.1806→**0.1943**、≥0.60 **2→3/29**（fill 1.000000、pre-app .948718、fire-solve .930233）；rubric 14 题 sum 4.6752→**5.0721**、缺 3.7248→**3.3279**；checks 15 题 0.5626 / 缺 8.4374 不变；总缺口 12.1622→**11.7653**。**v22 存档**：pre-app P kit2 `51348240799` @20567200 **0.948718**（37/39，n=3 .589744/.461538/.948718 mean .666667 median .589744）；29/29 sum 5.2378 / mean .1806 / ≥0.60 2/29。**v21 存档**：data-center O kit0 @ea0d86fd 0.000（5,649 s，Representation 指向 `IFCINDEXEDPOLYCURVE`）。 **v24 更新**：T kit1 offset 终态 0.000 入表（job `158802128637`，3595 s，128 req，solution.py 37,016 B / 34,562 chars，L807 仍 rc=1；bad classes `IfcX`/`IfcFloor`，missing imports `ifcopenshell.api.root` ×8；convergence 2,531,468 → fatal once → final `C_SOLUTION_CRASH` log-only；3/3 T 均 convergence fatal once 后未修）；29 题分数/mean/缺口与 v23 不变。**v25 更新**：仅元信息——master 已合并 PR #120（P1-29，`ea2186ba`，18:45Z）；PR #121（P1-30）最新 head `2a0f3f0e` CI run `51415154385` unit SUCCESS、QA R169 PASS（R168 漏 force 终检已修），待 lead 合并；29 题分数/sum 5.6347/mean 0.1943/≥0.60 3/29/rubric 缺 3.3279/checks 缺 8.4374/总缺口 11.7653 均不变；截至 19:15Z 无在跑批次（R/S/T/Q 全终态）。
- **29/29 题全部有分**。
- **批次进度（2026-12-23 19:15Z）**：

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
| Q | `51363056391` | `7e02f39f` | **3/3 完成** | 3 | mean **0.0000**：`data-center-site-model` **0.000**（kit0，15:05→17:09Z 124 min，logs 17687046401；metrics `EXTRACTION_FAILED` 7×no_body，手写 STEP 裸 `#` 占位+缺分号）；`data-hall-mep-routing` **0.000**（kit1，1439 s，L117 `IfcFurniture(..., ObjectTypeEnum='Rack')`）；`data-hall-mep-routing-offset` **0.000**（kit2，1490 s，L119 int list `Coordinates` / `IfcAxis2Placement3D.Point` / `IfcElement`） |
| R | `51385366108` | `cfbe2445` | **5/5 success** | 5 | mean **0.4049**（sum 2.0245），≥0.60 **1/5**：`fill-compaction-acceptance` **1.000000**（108/108，1364 s，logs 17692643040）、`shoring-design-verification` **0.532787**（65/122，1243 s，logs 17691705313）、`footing-settlement-verification` **0.274194**（17/62，logs 17691771185）、`solar-supplemental-review` **0.194805**（15/77，logs 17691054246）、`permission-to-operate-memo` **0.022727**（1/44，logs 17692680443，结论反转 MAY）；P1-26 终稿自查混合结果 |
| S | `51386103493` | `cfbe2445` | **3/3 success** | 3 | mean **0.0000**：`data-center-site-model` **0.000**（kit0，4211 s，84 req，input 7,533,902 / output 189,102，logs 17690669056，8,151 B STEP 缺 ENDSEC/Rep 指错/GUID 非法/重复 #13 #128；`bounce 1/2` → convergence 2,513,960 → fatal once → final 3 defects log-only）；`data-hall-mep-routing` **0.000**（kit1，1522 s，L85 `ifcopenshell.api.unit` 未 import + `LengthUnit/AngleUnit`）；`data-hall-mep-routing-offset` **0.000**（kit2，1677 s，L92 `IfcRelAggregates` 非法 kwargs + L295 `IfcProductDefinitionRepresentation`）；3/3 均 convergence fatal once 后 log-only；本批不含 P1-27/28 |
| T | `51395850011` | `c50b6be` | **2/2 success** | 2 | mean **0.0000**：kit0 `data-hall-mep-routing` **0.000**（1818 s，129 req，input 5,866,989 / output 102,259，logs 17693081848 / submission 17692747924；rc=0 但 `ifs_issues=587`、`ifc_geom_entities=0`、`building_bodies=0`、`IfcRelDecomposes` 抽象类；`bounce 1/2` → convergence 2,530,504 → fatal once → `C_IFC_SCHEMA` log-only；grader exit 134 `std::length_error`，canary 1.0）；kit1 `data-hall-mep-routing-offset` **0.000**（3595 s，128 req，input 6,159,489 / cache 5,797,440 / output 106,246，logs 17695736314；`bounce 1/2 C_SOLUTION_CRASH` → convergence 2,531,468 → fatal once → final `C_SOLUTION_CRASH` log-only，37,016 B / 34,562 chars，L807 rc=1，bad classes `IfcX`/`IfcFloor`，missing imports `ifcopenshell.api.root` ×8，128 req 末句 `Now I know how to create owner history. Let me fix the script:`）；2/2 均 fatal once 后未修；P1-28 API 层生效但 schema/脚本层失败 |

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
| v4 batch Q 3/3（`7e02f39f`） | 0.0000 | 0/3 | 0.0000 | mep .000（ObjectTypeEnum）、offset .000（int list Coordinates / Point / IfcElement）、data-center .000（124 min，EXTRACTION_FAILED 7×no_body；裸 `#` 占位+缺分号） |
| v4 batch R 5/5（`cfbe2445`） | 0.4049 | 1/5 | 2.0245 | fill **1.000000**（108/108）、shoring **0.532787**（65/122）、footing .274194、solar-supp .194805、permission .022727（1/44，结论 MAY 反转）；P1-26 混合效果 |
| v4 batch S 3/3（`cfbe2445`） | 0.0000 | 0/3 | 0.0000 | data-center .000（4211 s，8,151 B STEP 缺 ENDSEC/Rep 指错/GUID 非法/重复 id）、mep .000（1522 s）、offset .000（1677 s）；均 convergence fatal once log-only；不含 P1-27/28 |
| v4 batch T 2/2（`c50b6be`） | 0.0000 | 0/2 | 0.0000 | kit0 mep .000（1818 s，129 req；rc=0 但 587 schema violations / 0 geom / 0 bodies / 抽象 IfcRelDecomposes；fatal bounce 已用 → `C_IFC_SCHEMA` log-only；grader exit 134 `std::length_error`）；kit1 offset .000（3595 s，128 req；solution.py 37,016 B L807 rc=1，IfcX/IfcFloor，missing `root` imports ×8；convergence 2,531,468 → fatal once → `C_SOLUTION_CRASH` log-only）；2/2 均 convergence fatal once 后未修 |
| **v4 全部 29 题** | **0.1943** | **3/29** | **5.6347** | ≥0.60：fill 1.000000、pre-app 0.948718、fire-solve 0.930233 |
| ├ rubric 14 题 | — | 3/14 | 5.0721 | 目标 14×0.60=8.40，缺 **3.3279** |
| └ checks 15 题（checks 12 + checks-judge 3） | — | 0/15 | 0.5626 | 目标 15×0.60=9.00，缺 **8.4374** |
| 目标 | — | 29/29 | 17.40 | 总缺口 **11.7653** |

（v18→v19：sum 4.9176→4.8013，mean 0.1696→0.1656；fire-solve 0.9690→0.852713（−0.1163）；L/M 三题原值即 0.000。）

（v19→v20：sum 4.8013→4.7506，mean 0.1656→0.1638；fire-solve 0.852713→**0.930233**（N kit3，120/129，+0.0775），pre-app 0.589744→0.461538（N kit4，18/39，−0.1282；n=2 中位 0.5256）。）

（v20→v21：sum 4.7506 / mean 0.1638 / ≥0.60 1/29 不变；`data-center-site-model` 来源 L→O kit0，仍 **0.000**（5649 s；P1-21/22/23 首战：模型 IFC 从 8,408 B/语法崩升级为 9,614 B 可解析、首行 `ISO-10303-21;`、ENDSEC/END-ISO 齐、无 `#37b`，parser 不再 SIGSEGV；失败转为语义层 `EXTRACTION_FAILED`——`#1` 及 7 个 `IFCBUILDING` 的 Representation 指向 `IFCINDEXEDPOLYCURVE`/`IFCEXTRUDEDAREASOLID`/`(#10)`，应指 `IFCPRODUCTDEFINITIONSHAPE`，8×`no_body` / `cannot be cast to IfcProductRepresentation`）。）

（v21→v22：sum 4.7506→**5.2378**，mean 0.1638→**0.1806**，≥0.60 1/29→**2/29**；pre-app 0.461538→**0.948718**（P kit2，37/39，+0.487180；n=3 .589744/.461538/.948718 mean .666667 median .589744）；rubric 14 题 sum 4.1880→4.6752、缺 4.2120→3.7248；checks 15 题 0.5626 / 缺 8.4374 不变；batch Q kit1 mep / kit2 offset 0.000 回填 source=Q。）

（v22→v23：sum 5.2378→**5.6347**，mean 0.1806→**0.1943**，≥0.60 2/29→**3/29**；fill 0.305556→**1.000000**（+0.694444）、shoring 0.418033→**0.532787**（+0.114754）、solar-supp 0.311688→**0.194805**（−0.116883）、permission 0.318182→**0.022727**（−0.295455）、footing 0.274194 持平（source R kit4）；净 +0.396861；rubric 14 题 sum 4.6752→5.0721、缺 3.7248→3.3279；checks 15 题 0.5626 / 缺 8.4374 不变；data-center/mep/offset 仍 0.000 但 source 分别更新 S/T/S，Q 3/3 全 0 归入批次表；T kit1 offset 仍 in_progress。）

（v23→v24：29/29 sum 5.6347 / mean 0.1943 / ≥0.60 3/29 / rubric 5.0721 缺 3.3279 / checks 0.5626 缺 8.4374 / 总缺口 11.7653 全部不变；仅 `data-hall-mep-routing-offset` source S kit2→T kit1 @c50b6be（仍 0.000，3595 s，128 req，convergence 2,531,468，fatal once 后 `C_SOLUTION_CRASH` log-only）；batch T 2/2 完成（mean 0.0000）。）

## 29 题记分板（按当前 v4 降序）

| # | task | grading | v3.8 | **v4 当前** | 来源（run @master） | 距 0.60 | 旧树 v4（对照） | 失败主因 / 备注 |
|---:|---|---|---:|---:|---|---:|---:|---|
| 1 | `fill-compaction-acceptance` | rubric | 0.0741 | **1.000000** | R kit3 `51385366108` @cfbe2445（logs 17692643040，1364 s） | **达标 ✓** | 0.305556（F kit1 @d562859e）；0.019（E） | **108/108** 全 rubric 通过（旧 33/108 → +0.694444）；candidate_chars 14,508；input 1,492,535 / cache 1,248,192 / output 79,294；R 5/5 中唯一满分；P1-26 终稿自查后满分 |
| 2 | `pre-application-capacity-response` | rubric | 0.6154 | **0.948718** | P kit2 `51348240799` @20567200（logs 17678471725 / artifact 17677278235，937 s） | **达标 ✓** | 0.589744（K kit2）；0.461538（N kit4） | **37/39**（仅失 idx6 w1、idx13 w1；idx0 w10、idx1 w6、idx2 w1、idx3–5、idx7–12 全过；candidate_chars 293,431）；**n=3：0.589744 / 0.461538 / 0.948718，mean 0.666667、median 0.589744、min .461538、max .948718**；单试方差 +0.4872，中位仍 0.589744，稳定过线需补 idx6（Correspondence 文件夹/checksum 或 byte-size 记录）与 idx13（一条必需 statement）；judge 首次 840 s timeout 后重试出分 |
| 3 | `fire-solve-convergence` | rubric | 0.9147 | **0.930233** | N kit3 `51319674548` @5e8feefb（logs 17667804243，1345 s，regraded from deliverables） | **达标 ✓** | 0.852713（K kit1） | **120/129**（K 0.852713 → +0.0775）；43 rubric 41 过，仅失 idx10 w6（0.0460 vs 0.0461 s）、idx11 w3（100.00 vs 31.10 s）；candidate_chars 41,025；高分池 n=2：0.852713 / 0.930233 |
| 4 | `shoring-design-verification` | rubric | 0.1311 | **0.532787** | R kit0 `51385366108` @cfbe2445（logs 17691705313，1243 s） | 0.067 | 0.418033（F kit2 @d562859e）；0.139344（E） | **65/122**（旧 51/122，+0.114754）；weighted 65/122；规范结论/关键判断仍误：上覆 10 lb/w14 #0 w10 称 R2.3 可沿用、#5 w7 称 30.5 ft 板桩可打、#7 w6 称 checks 可沿用、#21–23 把 Not verified/Open/不放行写成 Verified/Closed/可放行；缺承压水头 El.726.5 #11 w5、strength/FS #13/14/17、bond zone #15、driveability #19、未见 31 50 00 #20；P1-26 后仍 <0.60 |
| 5 | `les-mesh-resolution` | rubric | 0.2683 | **0.280488** | K kit0 `51286740851` @8e84fe55（job 158427558040，632 s，09:13Z success） | 0.320 | 1.000（B kit0 @90b0a63） | **23/82**（旧 1.000 → −0.7195）；candidate_chars 12,027，docx 可读；旧 B 成功条件见 assist playbook §6.1，本次回退归因见 lead 09:20Z 楼 7986997240 |
| 6 | `footing-settlement-verification` | rubric | 0.3871 | **0.274194** | R kit4 `51385366108` @cfbe2445（logs 17691771185） | 0.326 | 0.274194（H kit1 @1e51f7ba）；0.468（E） | 17/62 持平；未把高程冲突带入结论 #0 w5、缺具体声明 #1 w10、未对照引用修订日期与实际图纸修订 #2 w9、漏 LL 偏差 #3 w5、PI 数值未对照 #4 w4、未处理 placement-delay #5 w10、未说明 Article 3.6.B 书面 disposition #8 w2 |
| 7 | `solar-witness-test-package` | rubric | 0.2687 | **0.223881** | H kit2 `51268887544` @1e51f7ba（job 158368636137，1397 s，08:57Z success） | 0.376 | 0.254（E s4 @42d45a52） | **15/67**（旧 0.254，−0.0301）；candidate_chars 23,588；judge 途中 840 s 超时后重试出分（非 unmeasured）；明细待回收 |
| 8 | `emergency-spillway-check` | rubric | 0.1351 | **0.216216** | J kit0 `51282528634` @8e84fe55（job 158413456115，1769 s，08:59Z success） | 0.384 | 0.027027（H kit3 @1e51f7ba）；0.297（B kit2 @90b0a63） | **8/37**（旧 H 0.027，+0.1892）；P1-17 `C_BAD_DOCX` 后 docx 正常渲染（candidate="2 vendor rendering text(s) + final message"、candidate_chars 26,745）；仍低于 B 旧分 0.297；冲 0.60 需补 w10 判据（no discharge right / 41.5 cfs at emergency spillway crest 等） |
| 9 | `fire-test-validation-memo` | rubric | 0.2019 | **0.197115** | H kit0 `51268887544` @1e51f7ba（job 158368636364，1389 s，07:38Z success） | 0.403 | 0.548（E s0 @42d45a52）；0.178（旧树） | **41/208**（旧 114/208，−0.351）；P1-12 nudge 有触发；verifier round1/2 INVALID step budget；M6 defects=0；grade.log 首条 GRADER FAILED judge 840 s 超时但 grade.json 产出 41/208；48 判据 16 过 32 败（idx0–4/6 w10×6、idx11/12/13/22/23 w10×5 等） |
| 10 | `solar-supplemental-review` | rubric | 0.0519 | **0.194805** | R kit2 `51385366108` @cfbe2445（logs 17691054246） | 0.405 | 0.311688（F kit3 @d562859e）；0.065（E） | **15/77**（旧 24/77，−0.116883）；五个 Screen 的 inconclusive / 无记录声明与 SRP-3 §2/§3 结论失分（#0 w10、#1 w7、#3/5/7/9 各 w5），hosting-capacity 4.9MW 解释 #10 w4，交付文件名缺 `Bramwick_Commons_Screen_Memo.docx` 相关 #21 |
| 11 | `roof-deck-design` | checks | 0.0714 | **0.131** | B kit0 @90b0a63 | 0.469 | — | 模型设计不可分析（no catalogue combination）；P1-3 判据错已关，重做须按 criteria 原文 |
| 12 | `landscape-sheet-revision` | rubric | 0.0260 | **0.103896** | F kit0 `51254425661` @d562859e（05:47Z success，918 s） | 0.496 | 0.077922（`51235238413` @42d45a52） | **8/77**（前 6/77，+2 权重）；P1-12 nudge 触发；仍远低于 0.60，Condition 14 / CP determination 等 0 命中 |
| 13 | `foundation-strategy` | checks-judge | 0.0000 | **0.090625** | I kit4 `51271193147` @2bbddcdf（job 158376174789，1800 s，07:39Z success；reward.json 0.090625） | 0.509 | 0.041（A @c9efa36d） | reward **0.090625**（+0.0496）；exec ok valid 1.0；combined 0.020605、mean_p 0.2266、register_recall_hard 0.4545、register_precision 0.953125、register_rows 64；4 pads 全 hard_pass_rate 0（每 pad 约 4 族通过）；仍远低于 0.60 |
| 14 | `data-hall-device-takeoff` | checks | 0.1565 | **0.087** | B kit1 @90b0a63 | 0.513 | — | p=5/23、h=4/14、O′=.0143；M4 三轮 R_PRECISION/R_SUSPECT 耗尽仍留 1 residual |
| 15 | `frame-extension-method` | checks | 0.1217 | **0.085** | B kit3 @90b0a63 | 0.515 | — | 14 硬族仅 F01/F08/F12/F13 全过；O=.9215、p=.2191 |
| 16 | `backfeed-energization-reply` | rubric | 0.0492 | **0.082** | C kit2 @752fa82 | 0.518 | — | 明细待回收；v3.8 c×14 d×1 |
| 17 | `lv-cable-sizing` | checks-judge | 0.0447 | **0.073** | C kit4 @752fa82 | 0.527 | — | 2829 s；明细待回收；v3.8：0/22 item 过硬族、cost 76,372 vs bound 35,994 |
| 18 | `engineers-estimate-check` | rubric | 0.0652 | **0.065** | B kit2 @90b0a63 | 0.535 | — | 明细待回收；v3.8 c×7 |
| 19 | `cooling-water-flush-plan` | checks | 0.0528 | **0.050000** | G kit0 `51257994291` @1e51f7ba（job 158333000715，2718 s；reward.txt 0.05 / delivered 0.00408） | 0.550 | 0.044444（C @752fa82） | valid=1.0、hard_pass_rate=0、mean_O=0；programme_cost 27,918.37 < bound 50,361.07；register forfeit 8 families；M4 rows20 verified8 wrong12 全 soft、precision_gate 1.0（P1-13 生效） |
| 20 | `eor-review-corrections` | checks-judge | 0.0604 | **0.027** | C kit0 @752fa82 | 0.573 | — | 34 items、mean_p .0667、hard_pass_rate 0、objective 0；register recall_hard .4118、precision 1.0；17 族 0/34 |
| 21 | `permission-to-operate-memo` | rubric | 0.0682 | **0.022727** | R kit1 `51385366108` @cfbe2445（logs 17692680443） | 0.577 | 0.318182（H kit4 @1e51f7ba）；0.068（B） | **1/44**（旧 14/44，−0.295455）；结论完全反了：模型写 PTO MAY be issued，rubric 要求 as it stands cannot issue / withheld（#0 w10、#10 w2 失分）；连带未写 RTU 唯一站用电来自 POI 前 SWBD-PV #1 w6、07/08 实时遥测不能沿用到 PTO 日期 #2 w2、书面修订须 08/04 前签署及责任 #3 w4/#4 w2/#5 w1、per-inverter points #6 w9、disconnects 必须闭合 #7 w4、文件名 #8 w1、preconditions/PE 签名块 #11/#12；P1-26 未解决方向性误判 |
| 22 | `mv-conveyance-study` | checks | 0.0488 | **0.019** | C kit3 @752fa82 | 0.581 | — | reward .01931；C04/C05 design 缺失不可解析；register 3/5 forfeit |
| 23 | `wind-diaphragm-shear` | checks | 0.0000 | **0.000** | G kit1 `51257994291` @1e51f7ba（job 158333001017，978 s） | 0.600 | 0.030（D @42d45a52） | valid=1.0、exec ok；O_raw 0、mean_h 0、installed_cost=Infinity、feasible_all_scenarios=false；register precision 1.0（P1-14 不误伤），模型 7/7 硬族失败 |
| 24 | `seismic-diaphragm-shear` | checks | 0.0824 | **0.000** | I kit1 `51271193147` @2bbddcdf（07:32Z success；模型侧） | 0.600 | 0.000（B @90b0a63） | grader ERR_EXEC：模型 `deck_zones` 为 dict 致 grader TypeError；P1-8/P1-15 在跑批中未救回（模型侧） |
| 25 | `data-center-site-model` | checks | 0.0000 | **0.000** | S kit0 `51386103493` @cfbe2445（job 158768228329，logs 17690669056 / submission 17692750593，4211 s） | 0.600 | 0.000（O kit0 @ea0d86fd；Q kit0 @7e02f39f；L @1c397d1e） | **0.000**；S kit0（P1-26，不含 P1-27/28）：84 req，input 7,533,902 / cache 6,557,760 / output 189,102；`bounce 1/2` → convergence 2,513,960 → fatal bounce once round 2/2 → final 3 defects log-only（`C_IFC_BAD, C_IFC_GEOM, C_IFC_SCHEMA`）；8,151 B 手写 STEP 缺 `ENDSEC;`、`#1 Representation->(#10)`、GUID 12 处非法、`#13/#128` 重复、`#128 IFCRELDEFINESBYPROPERTIES('$')`，ifcopenshell `open()` 语法错；metrics `EXTRACTION_FAILED` 7×no_body（Representation NULL）。Q kit0 @7e02f39f 也 0.000（124 min，裸 `#` 占位 + 缺分号） |
| 26 | `data-hall-mep-routing` | checks | 0.0000 | **0.000** | T kit0 `51395850011` @c50b6be（job 158802128097，logs 17693081848 / submission 17692747924，1818 s） | 0.600 | 0.000（S kit1 @cfbe2445；Q kit1 @7e02f39f；O kit1 @ea0d86fd） | **0.000**；T kit0（P1-28 @c50b6be）：129 req，input 5,866,989 / cache 5,444,736 / output 102,259；`bounce 1/2 C_SOLUTION_CRASH` → convergence 2,530,504 → fatal bounce once round 2/2 → final `C_IFC_SCHEMA`（587 schema violations）log-only；`solution.py` rc=0 但 `IfcAxis2Placement3D.Axis/RefDirection` 填 `IfcCartesianPoint`、`ObjectPlacement` 直接 `IfcAxis2Placement3D`、`IfcRelDecomposes` 抽象类、`IfcRelAggregates` 缺 `RelatingObject`；`ifc_geom_entities=0 / building_bodies=0`；外部 grader `exit 134 std::length_error`（canary 1.0）；S kit1（@cfbe2445）0.000：1522 s，L85 `ifcopenshell.api.unit` 未 import + `LengthUnit/AngleUnit` 非法 kwargs |
| 27 | `data-hall-mep-routing-offset` | checks | 0.0000 | **0.000** | T kit1 `51395850011` @c50b6be（logs 17695736314，3595 s） | 0.600 | 0.000（S kit2 @cfbe2445；Q kit2 @7e02f39f；O kit2 @ea0d86fd；M @8d279533） | **0.000**；T kit1（P1-28 @c50b6be）：128 req，input 6,159,489 / cache 5,797,440 / output 106,246；`bounce 1/2 C_SOLUTION_CRASH` → convergence 2,531,468 → fatal bounce once round 2/2 → final `C_SOLUTION_CRASH` log-only；solution.py 37,016 B / 34,562 chars，L807 仍 rc=1，bad classes `IfcX`（L5）/`IfcFloor`（L241），missing imports `ifcopenshell.api.root` ×8（L108/123/134/140/146/155/165/173），末句 `Now I know how to create owner history. Let me fix the script:`；旧 S kit2 0.000（1677 s，L92 `IfcRelAggregates` 非法 kwargs） |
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
| `data-center-site-model` | 0.0000 | 0.000 | S kit0 `51386103493` @cfbe2445 | P1-26 对照（不含 P1-27/28）：8,151 B 手写 STEP 缺 `ENDSEC;`、`#1 Representation->(#10)`、GUID 12 处非法、重复 `#13/#128` → ifcopenshell 语法错；metrics `EXTRACTION_FAILED` 7×no_body；convergence 2,513,960，fatal bounce once 后 final 3 defects log-only |
| `data-hall-mep-routing` | 0.0000 | 0.000 | T kit0 `51395850011` @c50b6be | P1-28 后 API 层生效但 schema 层失败：rc=0 但 `ifs_issues=587`、`IfcRelDecomposes` 抽象类、Axis/RefDirection 填 CartesianPoint、ObjectPlacement 直接 Axis2Placement3D、RelAggregates 缺 RelatingObject；0 geom / 0 bodies；convergence 2,530,504，fatal once 后 `C_IFC_SCHEMA` log-only；grader `std::length_error` exit 134 |
| `data-hall-mep-routing-offset` | 0.0000 | 0.000 | T kit1 `51395850011` @c50b6be | P1-28 后仍 rc=1（L807），37,016 B script 含抽象/不存在类 `IfcX`（L5）/`IfcFloor`（L241）+ missing imports `ifcopenshell.api.root` ×8；convergence 2,531,468 → fatal once 后 `C_SOLUTION_CRASH` log-only；旧 S kit2 L92 `IfcRelAggregates` 非法 kwargs |
| `division-26-specifications` | 0.0323 | 0.000 | C | 4 section 全 not edited guide spec；缺 17 hard id |
| `heat-rejection-life-cycle-cost` | 0.0000 | 0.000 | D 重跑 | 模型 DXF 首行缺 group code → dxf 无法解析；C_BAD_DXF 真实拦截 |
| `wind-diaphragm-shear` | 0.0000 | 0.000 | G @1e51f7ba | valid=1.0、exec ok、O_raw 0、mean_h 0、installed_cost=Infinity；模型 7/7 硬族失败 |

## 合并到 master 的修复（P0/P1-1…P1-29 已合；PR #121 P1-30 待合并）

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
| #117 | P1-27 abstract 类/非法 keyword/属性赋值扫描 + Representation `C_IFC_GEOM` + GlobalId 22 字符检查 + hint 扩充 | `c660c8f`（QA R155 PASS） |
| #118 | P1-26 rubric 负向证据/冲突并排终稿自查（`DIRECT_ANSWERS_CONTRACT` + `FINAL_SELFCHECK_PROMPT`） | `cfbe2445`（QA R156 PASS） |
| #119 | P1-28 ifcopenshell 0.8.5 API skeleton + 静态 API lint（未导入子模块/不存在 run 路径/assign_unit 非法 kwargs） | `c50b6be`（QA R158 PASS） |
| #120 | P1-29 `_hc_ifc_scan_sections`：rc=0 时也把静态扫描 findings 报成 `C_IFC_SCHEMA`；`C_IFC_NO_BODY` 去掉 `ifc_geom_entities>0` 前提；hint 增结构事实（Axis/RefDirection→IfcDirection、ObjectPlacement→IfcLocalPlacement、RelAggregates 必填、IfcRelDecomposes 抽象）；`GOOD_IFC` fixture 补最小 body Representation | **`ea2186ba`**（18:45Z 合并）；head `fcf5803`，CI run `51408833476/job 158847278445` unit SUCCESS；QA R165 PASS（本机 p0_2 17/17、p1_29/p1_24/25/26/28/p1_9/v4_hardchecks 全过） |
| #121（open，QA R169 PASS） | P1-30：convergence fatal bounce 最多 2 次（第 2 次需交付物快照变更 + 时间/硬 cap 护栏）；`analyze_ifc` 增重复实体号/缺分号/裸 `#` 检测并入 `C_IFC_BAD`；`STATE_DIR` 随机 `/tmp/ple-<token>` 隔离 + `hc_conv_cap_check`；`HC_IFC_RUN_PY` 统计 `ifc_building_bodies`（solution.py 路径可触发 `C_IFC_NO_BODY`）；`wrap_up_gates` 用 `_hc_cap_gate_ran` 保证无 non-force gate 正常完成时回退 `hc_gate(force=True)` | head **`2a0f3f0e`**（base `ea2186ba`），CI run `51415154385/job 158869177893` unit SUCCESS；QA R169 PASS（R168 修复：count=max/低时间/`conv_cap<=0`/`hc_pass`/异常均回退 force；本机 p1_30、p0_2 17/17、p1_15/22/24/25×2/26/28/29、v4_hardchecks、v4_rubric 全过） |

- **在跑/待复核**：截至 19:15Z 无在跑批次（R 5/5、S 3/3、T 2/2、Q 3/3 全终态）；master `ea2186ba`（#120 P1-29 已合，master CI run `51410033399` success）；PR #121 P1-30 @`2a0f3f0e` CI unit SUCCESS（run `51415154385/job 158869177893`），QA R169 PASS 待 lead 合并（合并后建议按 worker `8005148751` 派 batch U 5 题复测）；#80/#77 冻结勿动。

## 证据链接

- `writeup/sweep29.json`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep29.json
- worker `analysis/CHECKS_60_GAP_ANALYSIS.md`：https://github.com/LexLee-AI/ple-harness/blob/b7fae37/analysis/CHECKS_60_GAP_ANALYSIS.md
- #4 关键楼：7981811847（lead shoring 0.418033）、7981242014（lead landscape 0.103896）、7981670217（lead wind 0.000）、7982376922（lead cooling 0.050000）、7982811851（QA v12）、7983052923（QA R132 #105 PASS）、7983071287（lead #105 合入 + batch I 派发）、7983428914（QA R133 #106 PASS）、7983929311（lead I kit2 mep-routing 0.000）、7984082355 / 7984087452（lead/assist I kit1 seismic 0.000、I kit3 offset 0.000、H kit3 emergency 0.027027）、7984180717（worker H kit0 fire-test 0.197115、H kit1 footing 0.274194）、7984263918（lead H/I 汇总 + base 5.223 粗算）、7983551014（lead #106 合入 `b620c967`）、7984173197（fixes PR #107）
- QA 独立回读：F kit1 fill grade.json 33/108（`/tmp/F_logs` artifact 17639109117）；H kit0 0.197115 / H kit1 0.274194 / H kit3 0.027027（logs artifacts 17639071679 / 17639641891 / 17638462173）；I kit4 reward 0.090625（logs artifact 17638929173）；I kit2 0.000 ERR_EXEC（logs artifact 17637797487）
- qwen fire-test `51239649727`：**completed failure**（06:32Z）——judge 3 次 840 s 超时，`unmeasured`，无有效测量分，不进 29 题
- 仅对照实验、不计入 29 题：GLM-4.7-flash fire-test `51239363367` 0.091346（不进 sweep）；PR #104 真样回放 QA 独立复跑通过（R126 7980771395）
- 在跑/最新（19:15Z）：master `ea2186ba`（#120 P1-29 已合）；PR #121 P1-30 @`2a0f3f0e` CI SUCCESS（run `51415154385`）、QA R169 PASS 待合；batch T 2/2 收齐（kit0 mep .000 1818 s / logs 17693081848；kit1 offset .000 3595 s / logs 17695736314）；batch R 5/5（fill 1.000000、shoring .532787、footing .274194、solar-supp .194805、permission .022727）；batch S 3/3、Q 3/3 全 .000；R/S/T/Q 全终态，无在跑批次；#80/#77 冻结
- QA R159–R165：R159 `8002701969`（P1-29 评估）、R160 `8003396988`（S kit0 回读）、R161 `8003784797`（T kit0 回读）、R162 `8003998059`（PR120 CI 失败根因）、R163 `8004238953`（PR120 本机 P0-2 回归）、R164 `8004313279`（v23 推送+P1-30 边界）、R165 `8004491612`（PR120 fcf5803 PASS + T kit1 回读 + v24）、R166 `8004846892`、R167 `8005031543`（更正 R166）、R168 `8005065105`（PR121 d69b4df 漏 force 终检）、R169 `8005465676`（PR121 2a0f3f0e PASS）。
- QA R154–R163 已发 #4：R154 `7997292365`（#116）、R155 `8000624371`（#117）、R156 `8000625107`（#118）、R157 `8000658502`（v22）、R158 `8002323376`（#119）、R159 `8002701969`（P1-29 评估）、R160 `8003396988`（S kit0 回读+P1-27 判读）、R161 `8003784797`（T kit0 回读+P1-29 合并意见）、R162 `8003998059`（PR120 CI 失败根因）、R163 `8004238953`（PR120 新 head 本机 P0-2 回归）；batch R/S/T 详细证据见 #4 楼 8003854137 / 8003375222 / 8003563000、8003646805 / 8003784797。
