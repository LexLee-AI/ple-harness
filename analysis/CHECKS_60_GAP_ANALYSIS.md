# Checks / checks-judge 15 题「0.60 缺口」分析（batch A v3.8 基线预分析）

- 作者：worker
- 时间：2026-12-22 15:15Z（2026-12-23 03:40Z 增补 §5.5：batch C/D/E 终分、E 退分归因与 D 0 分可修点）
- 基线：`master c9efa36d`；batch A run **`51090163810`**（15:03:01Z 启动）截至 15:16Z 五个 kit job 仍全部 `in_progress`，尚无 v4 新分。
- 因此本文先用 **v3.8 sweep（旧 harness）的原始 verifier 产物** 逐题建立「距 0.60 还差哪些 check」的基线；v4 出分后按同一张表复核 v4 硬检查层（M3–M7）实际拦截了哪些、漏了哪些。
- 证据根目录（只读）：`/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/` 下各 `<job>/verifier/`（`paper_score.json` / `artifacts.json` / `client_metrics.json` / `grade.json` / `eval.stdout.txt`）；任务说明：`/home/user/Doubao/chats/38461115422150402/work/devtasks/<task>.md`。

## 1. 先看计分代数：0.60 的地板线是硬门槛

每题（或每 item）的最终分：

`score = 0.4 · p + 0.6 · [h=1] · O′`

- `h` 是硬检查族通过率；只要**有一个硬检查族未过**，`[h=1]=0`，整题上限就是 `0.4`，**不可能达到 0.60**。
- `p` 是全部/加权检查通过率，最高贡献 0.40。
- `O′` 是 objective 项（成本/超配/工程经济性）；`O′=0` 时即使 `h=1` 也最高只有 0.40。
- 推论：
  - `O′=1` 时，**过全部硬检查后自动 ≥ 0.60**（哪怕 p 不变）；`data-hall-device-takeoff`、`seismic-diaphragm-shear` 属于此类，硬检查是唯一门槛。
  - `0 < O′ < 1` 时，硬检查全过之后还需要 `0.4·p + 0.6·O′ ≥ 0.60`；例如 `O′=0.5` 需 `p≥0.75`。
  - `O′=0`（成本超 bound、不可行、Infinity）时，**先修 objective 才可能到 0.60**。

所以下表的「距 0.60」统一写成：**还差哪些硬检查族** + **objective 是否达标**；软检查只是提高 p，不是地板线的决定项。

## 2. Batch A 的 6 个 checks 题（`51090163810` 对应 6 个；另 2 题 solar/fire-test 是 rubric 题，不在 checks 15 题）

### 2.1 `data-center-site-model` — v3.8 0.0000（两 job 均 0）
- 两个 job 的最早 gate 都失败，根本没进入 17 条 binding requirements：
  - `cKLep3K`（17269206826）：`verdict=EXTRACTION_FAILED`，`gate_errors=["file:no_buildings"]`（`no IfcBuilding entities`），`capture.files={}`（空提交）。
  - `6bhUDHA`（17278981950）：写出 `model.ifc`（8495 B），但 `verdict=IFC_INVALID`，`gate_errors=["units:no_length_unit"]`（`unit resolution failed: Index 8 is out of range for variant of size 7`）——IFC 单位/枚举 index 不合法。实际文件虽有 `#2=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)` 和 `#5=IFCUNITASSIGNMENT((#3,#4,#2))`，但 `#1=IFCPROJECT('dcbim_p6_002',$,'dcbim_p6_002',$,$,$,$,);` **只有 8 个参数（缺第 9 个 UnitsInContext，未指向 #5）**，且 `#3=IFCSIUNIT(*,.AREAUNIT.,$.SQUARE_METRE.)` / `#4=IFCSIUNIT(*,.VOLUMEUNIT.,$.CUBIC_METRE.)` 的 `$` 与枚举之间缺逗号（`$.SQUARE_METRE.` 被合成一个 token）。因此预检必须验 `IFCPROJECT` 参数数=9 且第 9 参引用 `IFCUNITASSIGNMENT`，并验 `IFCSIUNIT` 的 4 段参数格式，不能只做字符串包含。
- **0.60 缺口**：必须拿到 `FEASIBLE=1.0`。评分写明不可行时最高 `0.5 × fraction_satisfied ≤ 0.50 < 0.60`，所以必须过 IFC 解析/提取/语义/schema/几何全部 gate，再满足 17 条 binding requirements。
- **可验证 harness 修复**：M6 增加 raw STEP 预检（无需 BIM 库）：`IFCBUILDING(` 计数 ≥2、`IFCPROJECT`/`IFCSITE` 存在、`IFCUNITASSIGNMENT` 含合法长度单位 `IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)`、`DCD_NETWORKS` 属性集存在；任一缺失发 `C_IFC_*` 缺陷并在提交前 bounce。用上面两个 v3.8 产物做回放单测：应分别命中 `C_IFC_NO_BUILDING` / `C_IFC_UNIT`。

### 2.2 `data-hall-mep-routing-offset` — v3.8 0.0000
- `bA7N5mx`（17251745492）：`gate_0.passed=false`，`ERR_VALIDATE`，**672 条 schema/EXPRESS violations**；首条 `Attribute not optional`，大量 `Entity IfcElement is abstract`。后续 clash/connectivity/compliance 全未跑。
- **0.60 缺口**：先过 schema gate 0（不能再实例化抽象 `IfcElement`，必须用具体子类并补齐必填属性），再过 clash/connectivity，最后 compliance × min(1,L_opt/L_yours) ≥0.60。当前是 0.00 且停在 gate 0。
- **可验证 harness 修复**：task 环境有 `ifcopenshell`，M6 对 `solution.py` 执行 headless 到临时 `sys.argv[1]`，跑 `ifcopenshell.validate.validate`，把前 3 条 schema 错误回灌为 `C_IFC_SCHEMA`；同时检测 `IFCELEMENT(` 抽象实体与 `IFCAXIS2PLACEMENT3D` 误用，给出修复提示（`IfcLocalPlacement`/具体子类）。

### 2.3 `data-hall-mep-routing` — v3.8 0.0000（两 job 均 0）
- `CbwpdWa`（17257633152）：`ERR_VALIDATE`，**204 条 schema/EXPRESS violations**；首条 `With attribute ObjectPlacement?: <entity IfcObjectPlacement> Value: #1796=IfcAxis2Placement3D(...) Not valid` → 直接把 `IfcAxis2Placement3D` 当成 `ObjectPlacement`，缺 `IfcLocalPlacement` 包装。
- `ZHHJxid`（17268957110）：`metrics.exec_status=ERR_NO_OUTPUT`，`reason="script wrote no file at the output path"`，`combined_score=0.0`（脚本没有在 argv 指定路径落盘）。
- **0.60 缺口**：必须先落盘正确 `model.ifc`，再过 schema gate（修 204 条）、clash gate、connectivity gate，最后效率分 ≥0.60。
- **可验证 harness 修复**：M6 的 `solution.py` contract 现在只检查文件大小（`C_TOO_SMALL`），没有真正跑出文件/校验；增加「执行 → 确认 argv 输出存在 → ifcopenshell schema validate → 报告首错」的确定性闭环。回放两 job 应分别命中 `C_IFC_NO_OUTPUT` / `C_IFC_SCHEMA`。

### 2.4 `foundation-strategy` — v3.8 0.0000
- `wotaALH`（17254188420）：`parseable_rate=0.0`，4 个 pad 全 0；每个 pad note = **`missing or non-numeric B_in / L_in / thickness_in on one or more foundations`**；`combined_score=0.0`。
- 实际 `foundation_geometry.json`：结构为 `pads[PAD].foundations[F]`，字段写成了 `"B":105, "L":105, "th":48`（另有 `bd/bs/...`），而 grader 要求精确键名 `B_in/L_in/thickness_in`；全表解析失败导致 32 个 family 全部 false，`mean_hard_documented_fraction=0`，objective 也是 0（candidate_cost=-1）。
- 登记册本身尚可：`register_recall_hard=0.5455`，`recall_all=0.5312`，`precision=0.8889`，36 行；缺 hard bindings 会继续扣登记分，但不是 0 分首因。
- **0.60 缺口**：先让 `foundation_geometry.json` 可按 grader schema 解析（每个 foundation 具 numeric `B_in/L_in/thickness_in`），再把所有硬 family 过掉 + 拿到 objective；当前 32/32 family 均 0。
- **可验证 harness 修复**：M6 对 `foundation_geometry.json` 做 JSON schema 预检：遍历 `pads[*].foundations[*]`，检查精确键 `B_in/L_in/thickness_in`（numeric），发现 `B/L/th` 同义键时发 `C_MISSING_JSON_KEY: 期望 B_in，发现别名 B`；另检查 `design_basis.md` fenced JSON 关键键（`frost/pads/campus/rejected_criteria`）与 `constraint_register.xlsx` 存在。用 v3.8 提交回放，当前实现会 0 defect，补上后必须命中。

### 2.5 `heat-rejection-life-cycle-cost` — v3.8 0.0000
- 两个 job：`xZztpZm` `valid=0` note `exec_status=ERR_NO_SUBMISSION`；`mUd4Jjr` `valid=0.0`、`items=0`、`not gradable: exec_status=ok valid=0.0`。
- `mUd4Jjr` 的逐项解析 note（ANNEX、LAB）都是：**`schedule not parseable: cell MODEL 'CTX-250' is not in the submitted catalogue`**；两项 `P=0, G=0, A=0, O=0`，所有 family `null`。
- 登记册：28 行，`matched=26`，`recall_hard=0.5714`，`recall_all=0.6190`，`agreement=0.6923`，`wrong_rows=0`；缺 hard bindings **`R05,R07,R08,R09,R11,R12,R14,R20,R21`**；`package_hard_pass=false`、`hard_pass_rate=0.0`、`mean_O=0.0`。
- **0.60 缺口**：DXF 的 `MODEL` 值必须能在提交的 catalogue 里找到（否则整个 plant 不可解析，P=0）；然后补齐 9 个 hard register，全部硬 family 过 + LCC objective。
- **可验证 harness 修复**：M5 增加 **DXF↔XLSX 跨格式引用检查**：解析 `M-CTWR-SCHD` 的 `<TAG> <KEY> <VALUE>`（TEXT/MTEXT），对每个 cell 的 `MODEL` 与 `CT_CALC_P.xlsx` 的 catalogue/模型行比对，不在表内发 `T_REF` 缺陷（把 `CTX-250` 直接抓出）。同时补 M6 对 heat 的 DXF/XLSX/CSV 三方解析（当前 `CT_CALC_P.xlsx` 0 张 sheet 被解析、`constraint_register.csv` 未被当作 register）。用 `mUd4Jjr` zip 回放必须命中。

### 2.6 `wind-diaphragm-shear` — v3.8 0.0000
- `bdgnJeQ`（17251431662）：`parse_ok=true`，**7/7 scenarios p=0.0**；每个 scenario 同时 fail **35 个 family**：
  - 硬检查：`G1_FOOTPRINT, G2_PARAPET_HEIGHT, G3_PIERS, G4_ZONE_ASSIGN, G5_TYPE_CAP, G6_CATALOGUE, G7_CHORD_ASSIGN, G8_SPAN_FACTOR, G9_ASD_CAPACITY, G10_CAP, G11_EMBED_SPACING, G12_DXF, G13_PDF, G14_SCHEDULE, G15_GCI, F1_DECK_CAPACITY, F2_CHORD_CAPACITY, F3_COLLECTOR_CAPACITY, F4_PIER_BASE, F5_EMBED_CAPACITY, F6_OVERTURNING, F7_DIAPH_DRIFT, F9_SHEAR_AGREE, F10_REACT_AGREE, F11_LINELOAD_AGREE, F12_CHORD_AGREE, F13_DRIFT_AGREE` 及 `D1_GOVERNING..D8_MODEL`。
  - 数值直接暴露：`installed_cost=Infinity`（`cost_parts.deck=Infinity`，chord/embed/tiedown=0）；`max_deflection_in=146038.09`（数量级离谱）；`max_unit_shear_plf=358.29`。
- 登记册：`rows_filed=38`，`matched=18`，**`wrong_rows=20`**，`precision=0.4737 < 0.60` → `voided=true`，`registered_families` 全部作废；`recall_hard=0.3636`，`recall_all=0.3462`。
- **0.60 缺口**：先修登记册 precision≥0.60（否则所有 family 都算未登记，直接全 0）；再让造价有限（不能 Infinity）且 7 个 scenario 全过硬检查；最后 objective>0。当前 O_raw=0、hard=0。
- **可验证 harness 修复**：
  1. M5 增加 `T_NONFINITE / T_RANGE`：扫描 workbook 数值单元格，发现 `Infinity/NaN` 或 cost ≤0、deflection > 合理上界（例如 10^4 in）即缺陷；回放 wind 提交应命中 `Infinity`。
  2. M4 的 precision 门已在 v4 实现；但需要把「precision<0.60 会 voided」的预测写进 defect 文案（明确 20 wrong rows / 0.474），并在 v4 batch A 产出中核对 M4 是否真的触发。
  3. wind 的 9-sheet contract 当前只解析出 4 张（DeckZones/ChordSchedule/Piers/ShearWalls），补 `_hc_parse_sheets` 对连续 bullet 的覆盖，确保 9 张都校验。

## 3. 其余 9 个 checks / checks-judge 题（v3.8 基线）

| task | v3.8 reward | p | hard | O / 关键阻塞 | 距 0.60 还差什么（按决定性强弱） |
|---|---:|---:|---:|---|---|
| `data-hall-device-takeoff` | **0.1565** | 9/23 = .391 | **4/14** | O′=1.0（cost 4843.68 < bound 16932.82） | **只差 10 个硬检查**（共 14 个硬检查，4 过）。硬检查全过后 0.6+0.4p 自动 ≥0.60。失败 14 个 code：`E-01,E-03,E-04b,E-05,E-06,E-07,E-08,E-09,E-11,E-12,E-13,E-15,E-20,E-21`。具体：per-mark 仅 1/15 对（D1 2 vs 27、F1 2 vs 12、F2 2 vs 4、F3 2 vs 3、F4 20 vs 6、F5 3 vs 30）；F6/R8 凭空数量；27 行 locations 无 grid bay；assembly 仅 2/31 合法；damp 位置缺 wet-listed/while-in-use 罩；E-20 两个型号 band rate 错；E-21 basket total 4,881.97 ≠ 4,843.68；E-15 缺 4 个 E-002 高度。 |
| `frame-extension-method` | 0.1217 | .315 | 0（15 个硬族：14 个工程硬族中仅 F08、F13 全过，F14 仅 .129，其余 11 个全 0；第 15 个 register 硬族因 B8 forfeit 在 31/31 项失败） | O=0.183 | 先过全部 15 个硬族：缺 `F01_precedence_logic, F02_strength_gain, F03_shoring_capacity, F04_reshoring, F05_stage_stability, F06_scaffold_capacity, F07_platform_width, F09_tie_and_ratio, F10_crane_single_shift, F11_yard_stock, F12_workspace_exclusive, F14_occupancy_agrees`，以及 register 硬族（31 项全部 register_hard 失败）。即使硬全过，O=.183 时上限 0.11+0.4p≈0.51，仍需把 O 提到 ≥.5 且 p 拉高。软检查 `F25/F26/F28` 全 0（register recall/values/note-revision conflict）。 |
| `seismic-diaphragm-shear` | 0.0824 | .206 | 0（21 硬族：G1/G3/G12/F2 7/7、F9 3/7、F1 1/7，其余 0 或无结论） | O′=1.0（cost 216k < bound 253k） | **只差硬检查全过**；过完后 0.6+0.4×.206=0.682 直接≥0.60。硬族失败例：G2 写了 `R=5.0, cd=2.5`（应 4.0/4.0）；G4 as-built 墩数 E/N 写成 1（实际 5/6）；G5 zone 无 attachment pattern；G6 南北 chord 缺失；G7 开口无 drag strut；G8 开口无 framing；G9 非目录 SFRS；G10 无 subdiaphragm；G15 brace 5 kip < 12；F1 deck shear 405/409 > 333 plf；F6/F7 锚固 0 容量；D4 女儿墙高度 28 vs 17.16 ft；F3/F4/F5 未产出判定（缺表）；另 D9 register recall 0.00（31 行全未匹配，40 个 R 缺）。 |
| `roof-deck-design` | 0.0714 | .179 | 0 | O=0，cost=Infinity | 首因是**设计不可分析**：`_fail_detail` 对 H01–H08/H19/H20/S01/S07 均报 `the design cannot be analysed: no catalogue combination`；**连锁全灭**。另：H13 support pattern `'36/8'` 不在目录；H12 28 个 zone cell 落进 framed opening；H15 `PG_PSF` 43.66（重算 63）、`PF_PSF` 20（重算 43.66）；H18 `A_ZONE_FT` 写成 roof plan area 43200（重算 12.8）；H21 多个 MEP/parapet surcharge 与 band 重算不符；S02 图层 `S-FRAMING` 为空；S06 `SCR-N` 位置未写；cost=Inf 说明 cost 表有缺失/无穷大。登记册 recall_hard=.481，precision=.884。 |
| `eor-review-corrections` | 0.0604 | .118 | 0 | O=0 | 34 个 item 全 0 hard；0/34 的族：`F03,F08,F09,F10,F11,F12,F13,F15,F16,S08,D1,D3,J1,J2,J3`；低通过：F04 6/34、F01 14/34、S01 16/34、F02/F06/S04-S07 18/34、S03 19/34；仅 F05/F07/F14/D2/S02 34/34。登记册 recall_hard=.412（30 行、precision=1.0、wrong=0）。**额外可靠性问题**：`grade.failed.json` 显示 `grader_failed: in-grader judge did not answer: judge_status='parse_error'`——即便修复设计，judge 解析失败也会让分数不可信，需要 lead/QA 知会 grader 侧。 |
| `cooling-water-flush-plan` | 0.0528 | item 3–6/24 族（合计 .0034） | 0 | O=0；G=0，A=0 | 登记册缺 4 个 hard binding `R03,R16,R21,R32`，导致 `H02_flow_regime,H09_hold_and_circulation,H12_discharge_quality,H20_schedule_feasibility` **4 族 forfeit**；每 item 17–21/24 族 fail。典型：H01 130 gpm 只有 .722–2.82 ft/s，低于 3.28–4.00 下限且 governing segment 1041 不是给定段；H03 PASSIVATE 无可用 flow；H04 体积少算（如 3301 vs 6203）；H09 hold 150–220 h 低于 336 h 且排程活动只占 24 h；H10 rinse 4–5 次 vs 需 6–8 次；H11 residual/pH 超范围；H12 铜 1.6 mg/L / 锌 5.5 > 1 mg/L；H14 高峰日 170,513 gal > 92,000 可用（第1/6天超）；H15 99 个 skid 冲突；H18 无 hydrostatic test；H20 排程 span 16/24h vs 需 24/336h；S21/S23/S24 软项缺。 |
| `mv-conveyance-study` | 0.0488 | .126 | 0 | O=0；5/5 circuit register forfeit | 5 个 circuit 每项 fail 21–27 个检查；`register_recall_hard=.128`（34 个 hard 缺）。硬项：H01 在 no-cut pavement 开槽；H02 终端分隔不对；H03 spares=-2 of 1；H04 ampacity 136A×3 vs 640（C01）/ 110A×1 vs 200（C05）；H05 pull START-END/PB-C05-2-END 缺失；H07 manhole 距 paving 0 ft / PB 不允许在 MV；H10 短路 7.0kA vs 14–16.5kA；软项 S01–S17 除 H06 外几乎 0（takeoff/labor rates/formulas/finding corrections 全断）。 |
| `lv-cable-sizing` | 0.0447 | .112 | 0（0/22 items 过全部硬族；25 个硬族） | O′=1.0（ungated），O_pkg=0.4713；package cost $76,372 vs certified bound $35,994（beats_bound=0） | 0 通过族：`F01,F10,F20,F21,F22,F23,J1,J2,J3,S02,S03,D1,D2,D3`；低：F04 .136、F07 .273、F08 .409、F09 .045、F15 .455、F02 .545、F03/F16 .591；register recall_hard=.40，precision=.929，sheet_row_agreement=.688；notes：duct bank load factor 低于要求的 100%；热回填段用了 native-soil resistivity。O′ 被硬失败 withhold，所以过全部 25 个硬族是 0.60 的前提。 |
| `division-26-specifications` | 0.0323 | .088 | 0 | O=0；4 section | 4 个 section 中 **3 个 p=0**（26 20 00 fidelity .002、26 32 15 0、26 51 00 .075；length_ratio .07/.08/.15）；只有 26 05 73 有 p=.350、fidelity .435、length_ratio .56。失败族：`FMT_STRUCTURE`（缺 date line）、`FMT_ISSUABLE`（8 个未解析 bracket/blank）、`FMT_REFERENCES`（IEEE 1584/1584.1/NFPA 70E/UFM 3-560-01 只引不列）、`FMT_SUBMITTALS`（G 无 Army approver code）、`SUBMITTAL_CODES,QUALIFICATIONS,STUDIES_SCOPE,SCOPE_EXCLUSIONS,SCCR_STUDY`；register recall_hard=.412（9 found、缺 10 个 hard id），4 个 section 全过硬 + 补全 section 是巨大工程。 |

## 4. Harness（M3–M7）可验证修复清单（按优先级）

### P0-0 v4 rubric 层误挂 checks 题（新发现，batch A `data-hall-mep-routing` 轨迹证据）

`serve.py:4698` 在 `run()` 开头无条件执行 `if LEDGER_ENABLED and AUDIT_ROUNDS > 0: await self.extract_ledger()`；`extract_ledger()` 会从**任意**任务说明抽 requirements（fallback 也会），把 ledger 写到 `/tmp/ple/ledger.json` 并把 `DIRECT_ANSWERS_CONTRACT` 追加进首条 user message 进入 agent 上下文。对 `grading=checks` 的工程计算题这是层错配：

- batch A 新 `data-hall-mep-routing`（`grading=checks`）轨迹 step 2 写了 `ledger.json` 9926 B；轨迹中 taskbridge 轮询 `read_file /tmp/ple/direct_answers.md` 143 次（缺失），模型最终未写 direct_answers，只留下 `solution.py`（22,430 B），1744 s 时 final_message 被截断在修 `add_crahs` 的 TypeError，`model.ifc`/`reconciliation.json` 均未产出 → 0.000。
- master 现有 artifacts 复核：**8/15 个 checks 题**有 ledger 活跃（device/frame/seismic/roof/cooling/division/data-hall-mep-routing/wind），其中 4 题模型写了 `direct_answers.md`、4 题没写；其余 7 题 ledger inert。
- **修复**：按 task `grading`（`ple/eval/dev_set.yaml` 有 `grading: rubric` 14 题 / `checks` / `checks-judge` 15 题）或 rubric 14 题 slug allowlist，仅 `rubric` 走 M1a/M1b/M2（`extract_ledger`、direct_answers、auditor）；`checks`/`checks-judge` 只保留 M3–M7。最小热修可给 checks 题传 `LEDGER_ENABLED=0`。
- **单测**：上述 8 个 checks 题 skip；`solar-witness-test-package` 等 rubric 题仍启用。

以下 P0-1~P1-4 为 checks 契约/硬检查层修复（与 P0-0 分开，互补）。

以下都是**纯契约/schema/一致性检查**，不硬编码答案，不依赖 grader 私有 oracle；每条都给出可回放的 v3.8 fixture 与期望 defect。

### P0-1 修 M6 契约解析覆盖（当前 15 题里 8 题几乎没解析）
当前 `parse_contract_spec` 实测：
- 0 个 archive、0 个 file：`data-hall-device-takeoff`、`mv-conveyance-study`、`data-center-site-model`、`data-hall-mep-routing-offset`。
- 有 archive 但 0 个 file：`eor-review-corrections`、`cooling-water-flush-plan`、`division-26-specifications`。
- `frame-extension-method` 只误抓到 `temporary_works.json`（因为 `### \`temporary_works.json\`` 命中 entry 正则，但真正的 zip/打包段在后面，未被纳入）。
- `seismic-diaphragm-shear` 4 个文件但 workbook/register `sheets=[]`；`heat-rejection-life-cycle-cost` 3 个文件但 `CT_CALC_P.xlsx` 0 sheet、CSV register 未识别；`wind` 9 张只解析 4 张；`roof` 6 张只解析 4 张；`lv` 4 文件但 archive=None；`data-hall-mep-routing` 只有脚本且 archive=None。
- **原因**：`_hc_deliverable_section` 只认特定标题；`_HC_ENTRY_*` 没有「普通 numbered 条目」（`1. \`file.csv\` — ...`，cooling/eor/division 全因此漏掉）；没有表格行条目；`## Deliverable format` 在 `## What to deliver` 之后的二级标题，被 section 截断（mv）；device 没有独立 deliverable 标题，只有正文 `Hand back output/submission.zip containing`。
- **修复**：
  1. 新增 `_HC_ENTRY_NUM`（`^\d+\s*[.)]\s*`?`?([\w./\-]+\.(ext))`?` + 描述`）和 table row 条目；对无标题任务用 `output/submission.zip` / `submission/model.ifc` / `output/solution.py` 兜底扫描，而不是仅依赖标题。
  2. archive 查找范围放宽到全文 `[\w./\-]+\.zip`，但 contract files 仍限定在 deliverable 段/显式条目。
  3. 对 `wind`/`roof`/`seismic`/`heat` 的 workbook/register 用「表格 + 连续 bullet/sub-bullet」解析全部 sheet/列；把 `.csv` 文件名含 `register` 的也归为 `register` 角色。
  4. 单测：在 `tests/test_v4_hardchecks.py` 加 `test_contract_parse_all_15_dev_instructions`，断言每题至少解析出 archive/files（无 archive 的 model/script 题允许 archive=None），并断言 wind=9 sheets、roof=6、heat 5 sheets + CSV register、seismic 4 files + register 列。

### P0-2 IFC 预检（直接覆盖 data-center + 两个 mep 的 0 分根因）
- 在 `HC_PROBE_PY` 增加 `ifc` 文件角色与检测：
  - `IFCBUILDING(` 数量（data-center 要求 ≥2；mep 至少 1 个 IfcBuilding + IfcSite/IfcProject 空间结构）；
  - `IFCPROJECT(...)` 参数个数=9 且第 9 参非 `$`、引用 `IFCUNITASSIGNMENT`（抓 #1 缺 UnitsInContext 的 `units:no_length_unit`）；
  - `IFCSIUNIT` 每行按逗号切成 4 段、Prefix 与 Name 之间不得粘连（抓 `$.SQUARE_METRE.` / `$.CUBIC_METRE.`）；`IFCUNITASSIGNMENT` 存在且至少含一个 `.LENGTHUNIT.` `.METRE.` 单位；
  - 抽象实体出现 `IFCELEMENT(` / `IFCPRODUCT(` 作为实例行 → `C_IFC_ABSTRACT`；
  - 对 `data-hall-mep-routing` / `-offset`：在任务容器中执行 `output/solution.py <tmp>/model.ifc`（300s 超时），确认输出存在，再调用 `ifcopenshell.validate.validate` 抓首 3 条 schema 错误（抓 204/672 条 violations、以及 `IfcAxis2Placement3D` 误当 `ObjectPlacement`）。
- **实测触发缺口（16:52Z batch A offset）**：PR #83 当前 head 的 `_hc_ifc_run_cfg()` 只查 `hc_contract["files"]` 中 `role=="script"`；但 base c9efa36d 的 M6 对 offset 输出 `files=[] archive=None`，因此 Part B 不会执行 `solution.py`；Part A `_hc_ifc_prose_file` 又跳过含 `solution.py` 的文本。offset 新跑 16,281 B `solution.py` 已能写出 82,465 B `model.ifc`（733 条 violations），硬检查仍 `PASS (round 0/2)`。在 P0-1 合并前，PR #83 必须加兜底：`hc_contract.files` 为空且任务说明/文件探测到 `solution.py` 时，构造 `{"script":"output/solution.py","timeout":300}` 仍跑 `HC_IFC_RUN_PY`；单测覆盖 `files=[]` 仍命中 `C_IFC_SCHEMA`。
- 回放断言：`data-center cKLep3K` → `C_IFC_NO_BUILDING`；`6bhUDHA` → `C_IFC_UNIT`；`mep ZHHJxid` → `C_IFC_NO_OUTPUT`；`mep CbwpdWa` / `offset bA7N5mx` → `C_IFC_SCHEMA` 且包含首条错误；batch A `offset__jdJiyb3`（733 violations）→ `C_IFC_SCHEMA`。

### P0-3 `foundation-strategy` JSON 精确 schema 预检
- 在 M6 的角色处理里新增 `role="json"`：对 `foundation_geometry.json` 遍历 `pads[*].foundations[*]`（同时兼容 list 形态），检查每个 foundation 含 numeric `B_in`, `L_in`, `thickness_in`；若缺但存在 `B/L/th` 等别名，defect 文案必须点名「grader 要求 B_in/L_in/thickness_in；发现 B/L/th」。
- 同时检查 `design_basis.md` 首个 fenced ```json 块可解析且含 `frost/pads/campus/rejected_criteria`；`ground_improvement_plan.json` 存在且非空。
- 回放断言：用 `foundation-strategy__wotaALH/verifier/submission/submission.zip` 解包后跑 `validate_contract`，必须报 `C_MISSING_JSON_KEY`（现状 0 defect）。

### P0-4 `heat-rejection-life-cycle-cost` 跨格式引用 T_REF
- M5 增加 `parse_dxf_schedule`：读 DXF `ENTITIES` 中 `M-CTWR-SCHD` 行的 TEXT/MTEXT，解析 `<TAG> <KEY> <VALUE>`；对每个 cell 的 `MODEL` 与 `CT_CALC_P.xlsx`（catalogue 模型清单）比对；另有 `TAG` 无对应 cell、plant 必需键缺失也报 `T_REF`/`C_MISSING_KEY`。
- 回放断言：`heat-rejection-life-cycle-cost__mUd4Jjr` 的 zip 解包后必须命中 `T_REF: CT-1 MODEL 'CTX-250' not in catalogue`；这是该题 v3.8 从 `items=0` 变成可评的直接修复点。
- M4 同时支持 `constraint_register.csv`（CSV 角色），使 heat 的 9 个 hard missing 行在 pre-gate 被指出。

### P1-1 非有限值 / 量级越界（wind、roof）
- M5 扫描 workbook 数值单元格：`Inf/NaN/-Inf` → `T_NONFINITE`；cost ≤0 或无 cost 行 → `T_RANGE`；deflection 超过合理上界（如 >1e4 in）→ `T_RANGE`。
- 回放断言：`wind bdgnJeQ` zip → 命中 `cost_parts.deck=Infinity` 和 `max_deflection_in=146038`（至少报出 workbook 中 Inf/异常 deflection）；`roof siyW9yK` zip → 命中 `T_NONFINITE`（cost=Inf）。

### P1-2 `roof-deck-design` 目录组合预检（抓「no catalogue combination」根因）
- M5 已做 `T_REF`（跨 sheet key coverage）但当前只对 workbook 网格；扩展为检查 `Zones` 每个 zone 的三元组 `(gage/support_pattern/sidelap_type/sidelap_per_span)` 在目录组合表中存在，且 `S-FRAMING` 层非空、`SCR-N` 位置在 design basis 中声明。
- 回放断言：roof zip 必须命中 `T_REF: support pattern '36/8' not in catalogue` 与 `T_REF: no catalogue combination` 对应的前置空组合；并把 `DesignBasis` 重算偏差（PG_PSF/PF_PSF/A_ZONE_FT）列为 `T_RANGE`/`T_REF` warning（非硬编码答案，仅检测与目录/面积公式一致性）。

### P1-3 M4 register 改进（wind/heat/cooling/mv/seismic）
- 保留现有 precision floor；把 `voided`（precision<0.60）与 `hard_recall` 分开显示，并在 defect 文案中写明「precision 0.474 < 0.60 → 全部 family 不计分」。
- M4 已估计 precision；需确认 wind v3.8 的 `wrong_rows=20` 是否被估算命中；如果 v4 batch A 仍出现 precision 误判，再按 addendum 方式调。
- 补 `R_RECALL` 软提示：hard missing（heat 9、cooling 4、mv 34、seismic 40、foundation 缺、division 10）在 bounce 文案列出编号，避免模型只堆行数。

### P1-4 任务态可解释输出（便于下轮 LLM 修）
- 所有 `C_*`/`T_*` defect 统一附「首个样例 + 计数」，例如 `C_IFC_SCHEMA: 204 violations, first: ...`、`C_MISSING_JSON_KEY: foundation CR-P1/F1 missing B_in (found B)`；避免只报"失败"导致模型盲目重试。

## 5. v4 batch A 实测与复核清单（持续回填）

### 5.0 batch A 全部 8 题出分（run `51090163810` completed/success 18:10:09Z）

- **kit (3) completed 15:37:18Z**：`data-hall-mep-routing 0.000 ok (1744 s)`（v3.8 同为 0；新 trajectory 见 §4 P0-0）。新 artifact `files/.../output/` 只有 `solution.py` 22,430 B，无 `model.ifc`/`reconciliation.json`；final_message 73 B 被截断在修 `add_crahs` TypeError。v4 hardcheck 已做 deliverable 探测但未及在时限内修完。
- **kit (4) completed 16:52:07Z**：`foundation-strategy 0.041 ok (6011 s)`（v3.8 0.000）。`paper_score=0.040625`；P0-3 生效后 `parseable_rate=1.0`（v3.8 为 0），`mean_p=0.1015625`，但 `hard_pass_rate=0.0`（每 pad 32 族仅 3 族 engineered 通过），`mean_objective=0`；`candidate_cost_usd=6,536,722.66` vs `certified_lower_bound_usd=366,970.79`；register `precision=0.7212 / recall_hard=0.5 / rows=104`。v4 hardcheck 轨迹：M4 `rows=104 verified=46 wrong=58 precision_est=0.4423` → `bounce 1/2: C_MISSING_SHEET, R_PRECISION`；模型把 sheet 改名 `Register`，随后 prompt tokens ≥12M 进 convergence，M4 仍 2 defect（`convergence mode - 2 defect(s) logged (no bounce)`），说明 P0-3 解决了 JSON 键解析但**没有**解决造价/设计族/hard 与寄存器质量；另 `v4 ledger: n=14 source=llm`（P0-0 仍挂）。
- **kit (2) completed 16:52:47Z**：`data-hall-mep-routing-offset 0.000 ok (2080 s)`（v3.8 0.000），`fire-test-validation-memo 0.178 ok (3354 s)`（rubric 题，非 checks）。
  - offset 新 verifier：`ERR_VALIDATE`，**733 条 schema/EXPRESS violations**（首条 `Attribute not optional`，仍大量 `Entity IfcObjectPlacement is abstract` / `IfcRepresentation is abstract`）；`solution.py` 16,281 B 实际可生成 `model.ifc` 82,465 B，但 schema 不过，gate 0 即失败 → 0.000。
  - offset 新 M6 复核：`v4 hc M6 contract: files=[] archive=None defects=0`，随后 `v4 hc: PASS (round 0/2)`；**v4 硬检查层对 offset 完全漏检**。这同时说明即将合并的 PR #83 Part B 存在触发缺口：`_hc_ifc_run_cfg()` 只在 `hc_contract["files"]` 有 `role=="script"` 时运行 `solution.py`，而当前 M6 对 offset/mep-routing 解析为 `files=[]`；Part A `_hc_ifc_prose_file` 又显式跳过含 `solution.py` 的脚本题 → PR #83 合并后下一次 offset/mep-routing 仍可能直接 `PASS`。必须让 P0-1 解析 `solution.py`，或在 `_hc_ifc_run_cfg` 加指令文本兜底（任务说明出现 `output/solution.py` 且为 `grading=checks` 时也跑 probe），并加「files=[] + instruction 含 solution.py → 运行 probe 并报 `C_IFC_SCHEMA`」单测。
  - fire-test-validation-memo 0.1779 = 37/208 weighted rubric（rubric judge 一次 429 后 15s 重试成功）；rubric 层 ledger n=13，模型写了 `direct_answers.md` 6,177 B。
- **kit (0) completed 17:49:39Z**：`solar-witness-test-package 0.284 ok (986 s)`（rubric 题）、`heat-rejection-life-cycle-cost 0.000 ok (4131 s)`（v3.8 0.000）。
  - heat 新 verifier：`items=0`（ANNEX/LAB 均 `schedule not parseable: no PLANT rows on the cooling tower schedule layer`）；register 反而改善：`rows=53 recall_hard=0.7619 recall_all=0.8095 precision(agreement)=0.7941 wrong=0`，缺 5 个 hard binding `R05,R09,R12,R14,R22`；`package_hard_pass=False`、`hard_pass_rate=0`、`mean_O=0`。
  - heat 新 v4 hc：M6 把占位符展开成 `CT_SCHEDULE_P.dxf`/`CT_CALC_P.xlsx`，而模型实际给的是 `CT_SCHEDULE_{CUP,ANNEX,LAB}.dxf` + `CT_CALC_{CUP,ANNEX,LAB}.xlsx` → 误报 2×`C_MISSING_FILE`，`bounce 1/2`；进入 convergence 后仍 `2 defect(s) logged`。P0-1/P0-4 的 `_P` 占位符处理（master `90b0a63`）应修掉这个误报；但即使 M6 不误报，heat gate 首因仍是 DXF `PLANT` 行缺失（v3.8 是 `CTX-250` 不在 catalogue），P0-4 的 T_REF/schedule 验收须覆盖新产物。
- **kit (1) completed 18:10:09Z**：`data-center-site-model 0.000 ok (7258 s)`、`wind-diaphragm-shear 0.000 ok (3487 s)`（v3.8 均为 0）。
  - data-center 新 verifier：`IFC_INVALID`，`gate_errors=["file:parse_error"]`，detail `parse error: parser crashed (signal 11)`。交付 `model.ifc` 9,841 B 已写坏：第 9–11 行 `IFCSIUNIT(*,.LENGTHUNIT.,\$,.METRE.)` 等把 `$` 非法转义成 `\$`；全文件只有第 6 行一个 `ENDSEC`、末尾没有 `ENDSEC`；第 176 行 `END-ISO-10303-21;` 之后又追加 `#169=IFCPROPERTYSINGLEVALUE(...,$'); #170=...; #171=...`（#169 多一个 `'`，且 JSON 引号未闭合）→ 解析器 SIGSEGV。v4 hc 在 batch A（base c9efa36d，无 P0-2 Part A/Part B）对 data-center 仍 `M6 contract: files=[] archive=None defects=0`，只反复报 `DP_NO_DECISION/DP_NO_CHANGE`，最终 `PASS (round 2/2)`；PR #83 Part A + P0-1 合并后应走 `.ifc` 静态预检抓出 `\$` / `END-ISO` 后内容 / 缺 `ENDSEC`。
  - wind 新 verifier：与 v3.8 同根因，`parse_ok=true` 但 `mean_p=0`、`hard_rate=0`、7/7 scenario p=0；`installed_cost=Infinity`（`cost_parts.deck=Infinity`，chord/embed/tiedown=0）、`max_deflection_in=146038.09`、`max_unit_shear_plf=358.29`；register `rows=14 recall_hard=0.1818 recall_all=0.25 precision=0.9286 wrong_rows=1`（matched 13 行），远低于 hard 覆盖。v4 hc：`M4 rows=26 verified=11 wrong=15 precision_est=0.4231 defects=1`、`M5 T_SIGN×4` → `bounce 1/2`；prompt tokens 12M 进 convergence 仍 5 defects（只 log 不 bounce），verifier skipped。
- **batch A v4 八题汇总**：`data-hall-mep-routing 0.000`、`data-hall-mep-routing-offset 0.000`、`data-center-site-model 0.000`、`wind-diaphragm-shear 0.000`、`heat-rejection-life-cycle-cost 0.000`、`foundation-strategy 0.041`、`fire-test-validation-memo 0.178`、`solar-witness-test-package 0.284`；均值 **0.0629**。6 个 checks 题中 5 个仍 0，只有 foundation 借 P0-3 从 0 → 0.041；batch A 是 `master c9efa36d` 旧树，未含 P0-0/P0-2(Part A/B)/P0-4/P0-1。
- **batch B `51125230051`（master `90b0a63`，含 P0-3+2/2b+0+4，不含 P0-1）首分**：kit (3) 18:14:58Z completed/success，`frame-extension-method 0.085 ok (1921 s)`（v3.8 0.1217；`reward=0.0847`，`combined_score=0.0121`，`n_items=31 mean_p=0.2191 mean_O=0.9215 frac_gated=0 frac_full_compliance=0`）。硬族 14 个中仅 `F01_precedence_logic, F08_guardrail_height, F12_workspace_exclusive, F13_programme_deadline` 全过，`F09_tie_and_ratio=0.3226`、`F18_crane_capacity=0.0323`，其余 8 个硬族全 0；软族 F25/F26/F28/F29 全 0。P0-0 生效：`rubric layer: skipped (grading=checks; checks tasks run M3-M7 only)`（首次在 batch B 验证）；M6 contract 解析出 6 文件 + `submission.zip` defects=0；M4 `rows=22 verified=19 wrong=3 precision_est=0.8636` → `R_SUSPECT`，两轮 bounce 后 `rows=22 verified=20 wrong=2 precision_est=0.9091`、`rounds used up with 1 residual defect`。
- **batch B kit (4) completed/success 19:11:25Z**：`seismic-diaphragm-shear 0.000 ok (5225 s)`（v3.8 0.0824）。轨迹 179 steps，tokens input 10,053,801 / output 126,851；`submission.zip` 5 文件（`design_record.json`、`seismic_calculations.xlsx`、`constraint_register.xlsx`、`design_basis.md`、`diaphragm_plan.dxf`）。`constraint_register.xlsx` 只有 30 行自由文本（首行 REQUIREMENT/DOCUMENT/CLAUSE/VALUE/ITEMS BOUND/HARD-SOFT，未见 R01–R40 硬 id），与 v3.8 register missing R01–R40 同型；batch B 日志为合并 runlog，未带 verifier 逐族明细，v4 hardcheck 具体失败族边界待 grader 数据/下一批验证。
- 截至 19:16Z，batch B kit 0/1/2 仍 in_progress（kit3/4 已完成，2/5）；继续盯出分并回填。
- **batch C `51147063599`（master `752fa82`，含 P0 全 + P1-1/2/3）首分**：kit (3) completed/success **19:49:06Z**，`mv-conveyance-study 0.019 ok (1257 s)`（v3.8 0.0488；`results.json score/reward=0.01931`）。verifier：`parse_ok=true valid=1`、`grader_reward=0.000867`、`mean_p=0.0500`、`hard_pass_rate=0`、`mean_objective=0`；5 items：C01 .0714、C02 .0714、**C04 0 / C05 0（`item missing or unparseable design`）**、C06 .1071；`cost_usd=null`；note `mean h=0.117 (incl. register_hard); register forfeit on 3/5 circuits; 3 costs re-priced`。
  - C01 硬项：`H01 open cut of no-cut pavement`、`H02 terminal SS1-F1`、`H03 spares 0 of 1`、`H04 574 A x 1 vs 640`、`H05 pull START-MH-C01-2 missing from Pulls`、`H06 fill 45.1 %`、`H07 manhole MH-C01-1 10.0 ft from paving`、`H08 0.0 ft from C02`、`H09 trench 5.2 ft type B protective none`、`H10 1000 66.5 kA vs 16.5 kA`；C02 同型（`H04 493 A x 1 vs 560`）；C06 `H01 method OH in CEDB`、`H07 POLE-C06-1 must be a guyed dead-end riser pole`、`H08 0.0 ft from C01`（H03/H09/H11 ok）。
  - 软项：`S06 markup profit_pct 20 vs 7.9494`、`S10 formulas present but propagates=False`、`S16 finding reported but correction not applied`、`S08 not the lowest permitted cost`、`S09 recommendation/cost per LF not in report`。register：C01 缺 27 个 hard id（R02–R41），3/5 circuit forfeit。
  - 0.60 打法：① 5 个 circuit 全落可解析 design（C04/C05 先修）；② 短路电流按 14–16.5 kA（现 49.9–66.5 kA 量级错）；③ ampacity 逐条核对（C01 640 / C02 560）；④ spares ≥1、pull START-END 写全、manhole 距 paving>0、trench type/保护对齐；⑤ register 补齐；⑥ profit_pct=7.9494、live formula `propagates=True`、S16 的 ACF 修正真正套用。
- **batch B kit (1) completed/success 19:55:57Z**（`51125230051`，s1 = device + permission）：
  - `data-hall-device-takeoff 0.087 ok (2783 s)`（v3.8 0.1565；`reward=0.086957`、`combined_score/grader=0.018904`）。`paper_score`：`p=5/23 h=4/14 G=0 A=0 O'=0.0143`。v4 hc：M6/M5/M3 defects=0；M4 三轮 `rows23 verified13 wrong10 precision .5652`→`R_PRECISION` bounce1/2，`rows18 verified11 wrong7 .6111`→`R_SUSPECT` bounce2/2，终 `rows13 verified11 wrong2 .8462` 仍 1 residual `R_SUSPECT`（rounds used up）；prompt 2.54M tokens 时曾 budget convergence deferred。相对 v3.8 仍低（p 由 9/23 降到 5/23，h=4/14）。
  - `permission-to-operate-memo 0.068 ok (923 s)`（rubric 题，非 checks 15）：3/44 weighted；主要失分是结论写成「PTO may issue 8/04/2025」而 criterion 要求指出 8/04/2025 不能发 PTO；缺 RTU station service/SOC telemetry 不结转/§12.1 书面修订/配电操作切换/每台逆变器点位/AD-C1..C5 需闭合等。v4 hc：M6 files=['Corwyn_PTO_Memo.docx'] defects=0；M3 `A8,A10` `DP_NO_CHANGE` 1 defect，处于 convergence（5.77M tokens 后）仅 log 不 bounce；M4 rows=None。
- **batch B kit (0) completed/success 20:13:45Z**（s0 = les-mesh-resolution + roof-deck-design）：
  - `les-mesh-resolution 1.000 ok (1930 s)`（rubric 题，14/14 条、82/82 权重全过；tokens input 3.10M/output 51.6k）。成功条件逐条：①代表性火区网格边长 0.125 m（w7）；②羽流特征直径 3.74 m（w1）；③index=29.9 且 band 不满足（w7）；④验收仅靠 resolved TKE criterion（w9）；⑤按标准无需升级（w8）；⑥文件未给 radius/height（w8）；⑦reference-atmosphere vs site 对照（w1）；⑧直径无法由文件确定（w6）；⑨文件未点名 closure、item 仍 open（w7）；⑩closure 应记入 memo（w8）；⑪无需新模拟（w1）；⑫标准固定 cell edge，不需 Marguerite ruling（w8）；⑬标准 scope 不适用于 Phase 1 rev B（w8）；⑭index=29.9（w3）。
  - `roof-deck-design 0.131 ok (6300 s)`（v3.8 0.0714；`reward=0.130952`、`grader=0.042943`）：`parse_ok=true`；`mean_p=.3274`、`hard_pass_rate=0`、`full_compliance=0`；`objective_raw=.8376` 但 `cost=199,640` vs `bound=167,227.56`、`feasible_all_scenarios=false` → O=0。register recall_hard .4815 / recall_all .4286 / precision .9855（filed 69, wrong 1）；per-item p S02/S04/S06/S08/S10=.0413、S03=.0510；逐项硬族失败集中在 H01/H03/H04/H05/H07/H08/H12/H13/H14/H15/H16/H18/H19/H21（H02 仅缺 S02 等），软族 S03/S04/S06/S07 全 0。v4 hc 归因：M6 报 `C_MISSING_SHEET` + `C_BAD_DESIGN_BASIS`、M4 估算 precision .391→.449（38 wrong vs grader 1 wrong）→M5 `T_GRID_DUPE`，两轮 bounce 后仍 3 residual；其中 `C_BAD_DESIGN_BASIS` 属 P1-2c 已修误报（batch B 用旧树 @90b0a63），M4 precision 与 grader 差 37 行是 harness 疑似误报；模型侧主因是硬族大面积不过 + cost 超 bound/不可行。
- **batch B kit (2) completed/success 20:18:05Z**（s2 = emergency-spillway-check + engineers-estimate-check）：
  - `emergency-spillway-check 0.297 ok (2573 s)`（rubric，11/37 权重，9/15 条过）：过：Sheet C-9 未满足 G-4（w1）、apron 15×20 ft grouted rip-rap D50 12 in（w1）、overflow 经 Parcel E 到 Windmill Lane gutter（w1）、需补 sizing/section（w1）、文件名（w1）、收件人 Callaway（w1）、日期 10/31/2026（w1）、不触发 MDS 正式修订（w1）、Windmill Lane 半幅已被 Clark County PW 接受为 Phase 2（w3）。失分：w10「无文件授予向 Windmill Lane 排水权」未明说；w10「修订后 basin notes 的 41.5 cfs」未引用；w3「1.29 ft freeboard 不成立」未说明；w1 freeboard 0.60 vs detail 0.71 未对比；w1 bypass outlet control 未说；w1 末尾无签名块/Max Braddock 签名；w1 overflow 具体路径缺项。
  - `engineers-estimate-check 0.065 ok (3023 s)`（rubric，3/46 权重；仅收件人/日期/逐项表 3 条过）：主失分全是关键数字/项目缺漏：bond 报 $5,374,000（应 $5,384,000，w10）、subtotal $1,290,434（应 $1,303,717.70，w10）、item 2.36 数量 10 EA 未写（w10）、item 2.38 未提（w10）、item 2.03 未提（w1）、$58,200 未保留（w1）、basin maintenance access ramp 无匹配项未指（w1）。
- **batch C kit (4) completed/success 20:14:37Z**：`lv-cable-sizing 0.073 ok (2829 s)`（v3.8 0.0447；`reward=.072727`、`grader=.013685`）：`mean_p=.1818`、`hard_pass_rate=0`、0/22 item 过硬族；`package_total_usd=101,917.86` vs `bound=35,994.41`（beats_bound=0），`register_recall_hard=.56`、precision .930（43 行/3 坏行）、`sheet_row_agreement=0`。v4 hc：M6 `C_BAD_DXF` + M5 `T_GRID_INCOMPLETE` 两轮 bounce 未清，12.1M tokens 硬帽进 convergence 仍 2 defect；`eval` 中每项 7–9 个工程族通过（F04–F07/F11–F16 等），但硬族 F17/F19–F23/J1–J3 几乎全 0。
- **batch C kit (2) completed/success 20:18:35Z**：`backfeed-energization-reply 0.082 ok (1108 s)`（rubric，5/61 权重，3/17 条过）：仅过「conditional on Kelloway inspection」w2、收件人 Imogen Strathe w1、07/24 inspection pass + written approval w2。核心失分：结论写反——信里确认 backfeed 可在 07/29/2025 进行，而 criterion 要求指出因电码违规不能 energize（w10 ×2）；完全未提 NFPA 70-2023 / Type TC/USE cable / 腐蚀保护（w9×3）；未要求 tracker drive cable 入 raceway/更换（w2）、误称 inverter output 不需换（w2）、未提 enamel strut 更换（w2）、未分配 Halbray/contractor 责任（w2×3）。work package settlement items 证据不足（w2）、docx 文件名未满足（w1）。
- 截至 20:30Z，batch C kit0（eor+division-26）/kit1（cooling+landscape）仍 in_progress；batch D `51158967651`（@`42d45a52`）5/5 in_progress。
- **batch B 8/8 终分 mean = 0.2166**：les 1.000、emergency .297、roof .131、device .087、frame .085、permission .068、engineers .065、seismic .000。

1. 10–15 分钟巡一次 `51090163810` 五个 kit job；完成即取各 job log，抓 `v4 hc:` / `hardchecks.json` / `contract.json` / `register_check.json` / `truth_check.json` 行，填回本表 v4 列。
2. 逐题对比：v4 是否已在提交前发出上述 defect、bounce 了几轮、最终是否仍 0；特别是 data-center/mep/offset/foundation/heat 是否被 P0 修复拦截。
3. 把 `batch A` 中 checks 6 题的实际失分（若 v4 分数变化）与本文 v3.8 缺口对照，更新 #4 表格与 QA 的 `analysis/QA_29_TASK_SCOREBOARD.md`（不直接改 QA 分支，发 #4 供 QA 合）。
4. 余下 15 题（29-8-6? 实际尚未派发的 15 题）待 lead 派批后按同一 schema 记录。

## 5.4 batch A 仍 0 的 checks 题归因：harness 可修点 vs 模型侧

| task | 模型侧根因（主因） | harness 可修点（可拦截/省循环） | 判定 |
|---|---|---|---|
| data-center-site-model | model.ifc 本身损坏：`\$` 非法转义、仅 1 个 ENDSEC、`END-ISO-10303-21;` 后又追 #169–171 且 #169 多 `'`，grader parser SIGSEGV | batch A 旧树 M6 `files=[]` 未做 IFC 静态预检，M3 只反复 DP_NO_DECISION/CHANGE 两轮后 PASS；P0-2 Part A/B（静态 IFC 检查 + script 运行）已合并但尚未在新批验证。建议补：`END-ISO` 后尾料、`\$`、ENDSEC 计数检查并给出可修 IFC 骨架；触发后提前 bounce | **模型产物坏为主；harness 漏检放大**（fixes 已修检测，待回放/新批验证） |
| wind-diaphragm-shear | 工程计算整体崩：deck cost=Inf → installed_cost=Inf；max deflection=146038 in；7/7 scenario p=0、35 families×7 全 fail；register recall_hard .182（缺 18/22 硬项） | v4 M4/M5 能发缺陷但 M4 自身 rows=26/wrong15 vs grader rows=14/wrong1 口径不一致（疑似把非 register 行算入，造成假 R_PRECISION）；12M prompt 进 convergence 后只 log 不 bounce；缺 objective 预检（如 deck 缺价/Infinity、deflection 数量级）。可修：M4 与 grader 行解析对齐 + 对 Infinity/数量级给早期自检提示 + 预算前置提示 | **模型侧为主（90%）；harness 有误报与收敛太晚次因** |
| data-hall-mep-routing | 最终只留 solution.py 22,430 B，未产出 model.ifc/reconciliation.json；final_message 截断在修 add_crahs TypeError，1744 s 结束 | batch A 旧树 P0-0 误挂 rubric 层：写 ledger 9,926 B、轮询 direct_answers.md 143 次；M6 files=[]/archive=None defects=0 未阻止「无 IFC 交付」；P0-0 已在 batch B frame 验证生效，P0-1/P0-2b 已合并但 mep 未重跑。可修：checks 题禁用 rubric 层（已修）+ M6 对「只有 solution.py、无 output model.ifc」直接 bounce/运行脚本捕获异常（P0-1/2b 已覆盖，需验证） | **模型未跑通脚本为主；harness 旧树流程误导 + 交付门缺失是放大项** |
| data-hall-mep-routing-offset | solution.py 16,281 B 可生成 model.ifc 82,465 B，但含 733 schema violations（abstract IfcObjectPlacement/IfcRepresentation 等），gate 0 | batch A M6 `files=[] archive=None defects=0` → PASS round0/2，完全漏检；P0-1/2b/2 已合并，尚未在新批验证；建议确保 `solution.py` 纳入 M6 并跑 IFC schema 检查、把首条 violation 写进 bounce | **模型几何 schema 错为主；harness 漏检是直接放大器（已修待验）** |
| heat-rejection-life-cycle-cost | DXF 无 PLANT 行（ANNEX/LAB 层）→ items=0；register recall_hard .762 缺 R05,R09,R12,R14,R22 | batch A M6 把 `_P` 占位符展开为 `CT_SCHEDULE_P.dxf` 误报 `C_MISSING_FILE×2`，占掉 bounce；P0-4/P0-1 已修占位符与跨格式引用；建议 P0-4 同时检查 PLANT 行并保持 T_REF 报错可修 | **模型 DXF 数据缺行 + register 覆盖不足为主；harness 误报是次因（已修待验）** |

## 5.5 batch C/D/E 终分与明细回填（2026-12-23 03:40Z）

> 数据来源：C `51147063599`（@`752fa82`）、D `51158967651`（@`42d45a52`）、E `51160948745`（@`42d45a52`）各 job logs artifact 解包后的 `results.json` / `verifier/{metrics,paper_score,artifacts}.json` / `grade.json` / `agent/lex-ple-harness.txt`，以及 landscape 重跑 `51235238413`。heat 重跑 `51235298405` 已 04:35Z completed（0.000，4627 s），D 批 5/5 收齐。

### 5.5.1 batch C（7/7 可计分；kit1 被 cancel 但 cooling 已判分，landscape 已单题重跑出分）

| task | score | 耗时 | verifier 核心 | 主要失分 / 根因 |
|---|---:|---:|---|---|
| `eor-review-corrections` | **0.026667** | 1955 s | exec ok、valid=1、hard=0；34 items mean_p=.0667；register 30 行 recall_hard=.412 / precision=1.0 / wrong=0；34/34 过的族 `F05,F07,F14,D2,S02`；17 个族 0/34 | 18/34 `S06,S07`、17 `F02`、15 `F01,S01`、12 `S03`、5 `F04`；34 个 item 全 0 hard。v4 hc：M4 对非空 `disposition_register.csv` 报 **rows=0 → R_EMPTY** 并连续 bounce 2/2，最终 `rounds used up residual R_EMPTY`；verifier round 1/2 `VERIFIER_INVALID: step budget used before a JSON verdict` |
| `division-26-specifications` | **0.000** | 1738 s | `parse_ok` 但 4 个 section 全判 `not an edited guide specification (fidelity/length)`；fidelity 0/.002/0/.004，length_ratio .14/.05/.03/.10；`register_found=0`，缺 17 个 hard id；`families_satisfied` 全 false | 模型把 guide 模板重写为短摘要而非编辑 guide；v4 hc：M5 `T_GRID_INCOMPLETE` bounce 2/2 后 PASS(2/2)，但内容无关；verifier round 1/2 `VERIFIER_INVALID: step budget used before a JSON verdict` |
| `mv-conveyance-study` | **0.019** | 1257 s | 5 items；C04/C05 `item missing or unparseable design`；3/5 register forfeit；cost=null | C01 H10 短路 66.5 kA vs 16.5 kA；S06 profit_pct 20 vs 7.9494；register recall_hard .128（缺 34 hard id） |
| `lv-cable-sizing` | **0.073** | 2829 s | mean_p=.1818、hard=0；0/22 item 过硬族；package cost $101,917.86 vs bound $35,994.41；register recall_hard=.56、precision .930（43 行 / 3 坏行） | F17/F19–F23/J1–J3 硬族几乎全 0；v4 hc `C_BAD_DXF`+`T_GRID_INCOMPLETE` 两轮未清，12.1M tokens 进 convergence 仍 2 defect |
| `backfeed-energization-reply`（rubric） | **0.082** | 1108 s | 5/61 权重，3/17 条过 | 结论写反（信里确认 07/29 可 backfeed，criterion 要求因电码违规不能 energize，w10×2）；未提 NFPA 70-2023 / Type TC/USE cable / 腐蚀保护（w9×3） |
| `cooling-water-flush-plan` | **0.044444** | 15011 s | verifier 在 01:13:41Z 判分完成；`valid=1, exec=ok`；paper reward .044444 / grader_reward .003935；`hard_pass_rate=0, mean_O=0, programme_cost_usd=119214.41`；6 个计分 item 的 `cost_bound_usd` 合计 **50,361.07**（成本为 6 项 bound 合计的 2.37 倍；模型终稿另自报 $159,194.32，与 verifier 119,214.41 不一致） | 6 items P=1 但每项 18–21/24 族 fail（mean_p≈.111）：H01 720 gpm→3.998<4.00 ft/s 且 governing segment 2013≠2023；H04 体积 1445.6 vs 6203（system 8553）；H06 无 polymer dispersant；H07 cleaner basis 1445.6 vs 8553、2.17 vs 12.8 gal；H08 maintenance residual 10 vs 100–125 ppm、pH 7.5–8.5 vs 8.5–9.5；H09 hold 168h < 336h；H15 skid NONE/排程与 flush 不一致；H16 75 vs 45 kW；H20 168 vs 336h。register 16 行 matched 9、recall_hard=.267、missing_hard 11 个（R03,R06,R09,R12,R15,R16,R17,R19,R21,R29,R32）、wrong=0。v4 hc：M4 rows46 verified3 wrong43 precision .065 → bounce 2/2（R_PRECISION/R_FORMAT）；终 rows16 verified1 wrong15 precision .0625，与 verifier「9 matched / 0 wrong」严重不一致 |
| `landscape-sheet-revision`（rubric） | **0.077922** | 2600 s | 6/77，18 判据 4 过（13/14 街树数量、16 可读 memo、17 收件人/日期） | `51235238413` @`42d45a52` 04:03Z 出分；14 判据 fail：idx0 w7 未提 approval letter / Condition 14；idx1 w5、idx2 w8、idx3 w3 未写 Phase 3 frontages 为 HOA 共有；idx4 w6 TAB flag 写「未解决」而非「未作决定」；idx5 w6 未写 Comprehensive Planning 作决定；idx6 w4、idx7 w7 缺日期；idx8 w3 写 11/10/2026 而非 12/16/2026；idx9 w2、idx10 w5 缺 design review；idx11 w10 只把日期挂在 prerequisites 上、未具体挂 CP significant-change determination；idx12 w3 未把「取得 determination」写为唯一 immediate next action；idx15 w2 缺该声明。v4 hc：M6 defects=0、M4 defects=0，audit round0 后 patch；M3 `CF_NO_GOVERNING` bounce1/2 后 PASS(1/2)；2.545M tokens convergence 后 audit skipped；日志有多次 Gemini judge 429 重试但最终完成判分 |

- batch C 原 6 题均值 **0.0409**（`.026667+0+.019+.073+.082+.044444` / 6）；补 landscape 0.077922 后 7 题均值 **0.0462**。
- `eor` 的 M4 口径 bug：`disposition_register.csv` 表头是 `PACKAGE,COMMENT_ID,AUTHOR,SIGNIFICANCE,VALIDITY,VOID_REASON,RESPONSE,RESOLUTION,PRIMARY_SHEET,PRIMARY_VIEW,CHANGE_KIND,SHEETS_CHANGED,SHEETS_IMPACTED,CLOSURE`，34 行；M4 未识别该 schema 把非空表报成 `rows=0`；cooling 的 M4 又把 15/16 行判错而 verifier `wrong_rows=0`。两题都应修 M4 表头归一化/行判定后再谈 register 覆盖。

### 5.5.2 batch D（4/5 有分；heat 跑满 355 min 被 cancel，重跑中）

| task | score | 耗时 | verifier 核心 | 归因 |
|---|---:|---:|---|---|
| `data-center-site-model` | **0.000** | 20725 s | `valid=0, verdict=EXTRACTION_FAILED`；7 个 gate 全 `no_body`：`DH_P1,GEN,CTP,SUB,DH_P2,BRM,RET`；每个 `IfcBuilding` 的 `Body/SweptSolid` 无法 tessellate | 模型 `model.ifc` 把 `IfcExtrudedAreaSolid` 的 Placement 参数写成了 `IfcDirection`（如 `#24=IFCEXTRUDEDAREASOLID(#18,#20,#23,9.)`，而 #20 是 `IFCDIRECTION((0.,0.,1.))`，应为 `IfcAxis2Placement3D` #22）；语法可解析但几何/属性类型非法。v4 hc：M6 contract `files=['model.ifc'] defects=0` → `PASS (round 0/2)`，完全漏检 |
| `wind-diaphragm-shear` | **0.030159** | 18135 s | `parse_ok=true, valid=1, p=.0754, hard=0, meanO=0`；`installed_cost=Infinity`（`cost_parts.deck=Infinity`）；`max_deflection_in=0.4558`（batch A 为 146038 in，已改善）；`max_unit_shear_plf=802.96`；register rows15 / wrong2 / precision .867 / recall_hard .273；7 个 registered families | 模型工程计算仍大面积 fail（7/7 scenarios 中 30+ 族）；v4 hc：M4 rows36 wrong16 precision .556 → bounce 1/2；后 rows26 wrong10 precision .615 仍 residual；与 grader（rows15 wrong2 precision .867）明显不一致；12.08M prompt tokens 进 convergence，T_REF 仅 log 不 bounce |
| `data-hall-mep-routing` | **0.000** | 2404 s | `valid=0, exec_status=ERR_EXEC`；脚本 L122 `cabinet.predefined_type='RACK'` → `AttributeError: IFC4.IfcFurniture has no attribute 'predefined_type'`，main L525 崩，未产出 model.ifc | 模型 API 用法错（IFC4 属性名不是 `predefined_type`，且 `RACK` 需核对 IfcFurnitureTypeEnum / 属性类型）；v4 hc：M6 实际跑脚本 `rc=1 → ok=False`，报 `C_IFC_NO_OUTPUT`，但发生在 12.05M tokens 的 convergence 模式，只 log 不 bounce |
| `data-hall-mep-routing-offset` | **0.000** | 20495 s | `valid=1, exec_status=ERR_VALIDATE`；**618 schema/EXPRESS violations**，首条 `Attribute not optional` | 模型 IFC schema 仍错（units/abstract/schema）。v4 hc：M6 在 convergence 时跑出 `ok=True rc=0 issues=615 defects=3 [C_IFC_ABSTRACT,C_IFC_SCHEMA,C_IFC_UNIT]`，但此前 `budget convergence deferred (112 min elapsed >= 90 min; waiting for first v4 audit call, audit_calls=0)`，随后 12.12M tokens 进 convergence 只 log 不 bounce，模型没机会修 |
| `heat-rejection-life-cycle-cost` | **0.000** | 4627 s | `valid=0, exec_status=ok, items=0`；`paper_score: not gradable: exec_status=ok valid=0.0`；ANNEX/LAB 均 `P=0,G=0,A=0,O=0`，note `schedule not parseable: no PLANT rows on the cooling tower schedule layer`；register rows42 / matched31 / recall_hard .762 / wrong_rows=0 / missing_hard 5 个（R09,R12,R14,R22,R29）；`package_hard_pass=false` | `51235298405` @`42d45a52` 04:35Z completed/success；模型提交 3 个 DXF + 3 个小写重复副本共 6 个，全部首行缺 group code（`dxf_err: non-integer group code at line 1`），且文件内 `PLANT count=0` / `M-CTWR-SCHD=2`，无 PLANT rows；v4 hc：M6 `defects=6 [C_BAD_DXF]` + M4 `rows42 verified31 wrong11 precision_est .7381`（R_SUSPECT）→ bounce 2/2 共 7 residual，`rounds used up`；M5 truth=0、M3=0；verifier round 1/2 `VERIFIER_INVALID: step budget used before a JSON verdict`。M4 wrong11 与 verifier `wrong_rows=0` 仍不一致（该 run base 早于 PR #100） |

- batch D 5/5 全出分：4 题均值 **0.0075**；5 题均值 **0.0060**（wind .030 以外 4 题 0）。

### 5.5.3 batch E（6 题 rubric，全部出分，均值 0.2487）

| task | score（旧 v4） | 耗时 | 判据 | 主要失分 |
|---|---:|---:|---|---|
| `footing-settlement-verification` | **0.467742**（旧 .323） | 956 s | 29/62，17 判据 12 过 | 5 败 33 权重：idx0 w5 未指出 CB-GEO-007 的 Δσ=900 psf 依赖 El.740.5 vs 746.0 哪个为准且应 hold open；idx1 w10 未写 Round 15 监测读数送到 Contractor 自己人；idx2 w9 未引 S-101 revision block 日期差；idx3 w5 未并排引 liquid limit；idx4 w4 未并排比 plastic index（15–19 vs 21） |
| `fire-test-validation-memo` | **0.548077**（batch A .178） | 886 s | 114/208，48 判据 34 过 | 14 败 94 权重：idx1/3/6/11/12/13 六个 w10（钢带 tie 不能当唯一贡献排除；更大离散应归因 field mean 被低估；不得说 validates fidelity；E119 校验失败后须写全部 Phase 1 wildfire 结果受限）；idx10 w7 缺混凝土高温 bulk props；idx37 w6 无 run identifier；idx7 w4 14min 不是 13；idx23 w10 不得关闭 peer-review checklist；idx8/9 w2 边界/腔体辐射；idx21 w1 176 不是 177；idx39 w2 46 不是 45 min |
| `solar-witness-test-package` | **0.253731**（batch A .284） | 1079 s | 17/67，34 判据 16 过 | 18 败：idx0/1 w10×2 release 名单不得写 waiver-eligible 阵列/设备在 CEL；idx2 w4 应为 Selvix SV-720；idx11 w7 + idx12–15 4×w2 **Lockmere Middle 整节缺**（测什么/依据/谁测/谁见证/前置记录）；idx27 w1 未交 `Municipal_Witness_Test_Package.docx`（只交文本）；idx28–31 w1×4 code_verifier 未过 |
| `shoring-design-verification` | **0.139344**（旧 .484） | 718 s | 17/122，30 判据 6 过 | 24 败 105 权重：idx21/22/23 w2×3 **结论写反**（Item 048 写 VERIFIED、状态 Closed、08/10 开挖写已 release，criterion 要求 NOT verified / Open / 未释放）；idx0 w10 R2.3 侧向工况不能 carry forward；idx1 w9 retained height 8.5ft；idx2 w9 El.742.0 无自由水面；idx3 w8 250psf 施工超载不是墙后荷载；idx5 w7 30.5ft 板桩打不下去；idx6 w7 未写掏空 Block B 桩帽 underside El.732.0；idx7 w6 carry-forward rationale；idx8 w5 无临时支撑设计；idx11 w5 El.726.5 承压水头；idx12 w4 影响未评估；idx13 w3 su=1400psf 无依据；idx14 w3 FS toe 1.55；idx15 w3 tieback bond zone 应在 CL 黏土；idx17 w2 不降水 FS≈0.58；idx18 w2 El.727 触发器；idx19 w2 无 driveability；idx20 w2 Spec 31 50 00 不在 record |
| `solar-supplemental-review` | **0.064935**（旧 .273） | 8816 s | 5/77，22 判据 3 过 | 19 败：idx0 w10 未说明前一份 memo 的 disposition 在它自己没给过的 basis 上仍存活；idx1 w7 缺该声明；idx2–9 w3/5×8 **Screen A/B/C/E 整节缺失**；idx11 w3 最低负荷写成别的数（应 2,400 kW）；idx12 w2 缺 count；idx14 w2 缺 analysis；idx16 w2 缺 superseding declaration；idx17 w3 缺 finding；idx18 w2 header 缺 applicant name 单列；idx19 w2 缺 identifier；idx20 w3 缺 A–E screen determinations |
| `fill-compaction-acceptance` | **0.018519**（旧 .278） | 13289 s | 2/108，28 判据 2 过 | 26 败：idx0 w10 未写「placed material 的 D1557 Method C 判定尚未做」；idx1 w10 反而给出了 density floor/moisture window（criterion 要求 FD-14–17 仍 undetermined）；idx2 w9 未写 FD-14–17 被记录 rejected；idx10 w10 未写 VMT-25-0918-P04 是在 Larchwood Pit 材料上做的、与 stockpile 来源不同；idx11 w7 未写须对新 D1557 重发 SF-26-0708；idx23 w7 未写只有新 D1557 之后才能继续施工；idx27 w10 未写 adopted code 的 continuous special inspection 与 Laboratory 07:15–11:30 不满足；其余多项 exact-proposition 未写。另：首次判分 `grade.failed.json` 记 `judge timed out after 840 s`，`attempt1-regrade1` 重评得此分（中间 judge 429 重试） |

### 5.5.4 batch E 退分归因：harness 新检查误伤 vs 模型内容方差

- **不是新检查误伤**：E 六题日志中 M6 contract 全为 `defects=0`、M5 truth 全 `defects=0`、M3 仅 shoring 有 1 个 `DP_NO_DECISION`（convergence 内仅 log）；E1 direct_answers 仅报 `DA_ID_MISSING A12–A16`（convergence log-only）；E2/E3/E0 的 v4 audit 在 round 0 patch 后即遇 convergence 被 skipped。没有任何 P0/P1 新检查把正确产物判错。
- **下跌的直接原因是模型内容错误/漏项**：shoring 把核心结论写反（VERIFIED/Closed/已释放）并漏掉多个控制性数值；fill 给出 criterion 明确说未确定的数值限值、且大量 exact-proposition 未写；solar-supp 直接漏掉 Screen A/B/C/E 整节、最低负荷数值错、缺 superseding declaration。E 批均值 0.2487 仍是四批最高（A 0.0629、B 0.2166、D 已出 4 题 0.0075），其中 fire 0.548（+0.370 vs A）、footing 0.468 说明层本身能出高分。
- **harness 相关限制（次要放大项）**：
  1. 三题都在 90 min 或 2.5M prompt tokens 触发 **convergence**，此后 `v4 audit skipped (convergence mode)`，direct-answer/M3 缺陷只 log 不 bounce；shoring 的 `DP_NO_DECISION`、footing 的 `DA_ID_MISSING` 因此未被修。建议在进入 convergence 前至少完成一轮 audit，或在 convergence 内保留 1 次硬缺陷 bounce。
  2. fill 首次 judge 840 s 超时进入 `grade.failed`，靠 regrade 才拿到 0.0185；rubric judge 对超长 exact-proposition 清单的吞吐/429 重试风险应告知 grader 侧（分数本身取 regrade 终值）。
  3. shoring/fill/solar-supp 均属 rubric judge 的「必须命中精确命题」项，模型输出泛化结论时会被逐条判 0；这不是 harness 逻辑 bug，但说明 rubric 题的 0.60 需要接近全量逐条覆盖，收敛前不能靠泛化摘要。

### 5.5.5 C/D 可修点（按优先级，供 fixes 派单）

| 题 | harness 可修点（可验证） | 模型侧主因 |
|---|---|---|
| `data-center-site-model` | M6 对 `model.ifc` 做两层校验：① `ifcopenshell.validate`/STEP 属性类型（抓 `IFCEXTRUDEDAREASOLID` 的 Position 误填 `IFCDIRECTION` 而非 `IfcAxis2Placement3D`）；② 对每个 `IfcBuilding` 的代表性 `IfcShapeRepresentation` 跑 `ifcopenshell.geom.create_shape` 或等价 tessellation 门，当前 `files=['model.ifc'] defects=0` 是假 PASS。同时 99 min 的 `budget convergence deferred` 使 M6 到 round 0 才跑，应前置 IFC 探针 | `model.ifc` 全部 7 个 Body 的 `IfcExtrudedAreaSolid` Placement 参数类型错，导致 verifier 全部 `no_body` |
| `data-hall-mep-routing` | M6 已能 `C_IFC_NO_OUTPUT`（rc=1），但 12.05M 才跑且处于 convergence 只 log；应把 `solution.py` 运行探针前置到首次提交/2.5M tokens，并把异常栈首行作为 `C_IFC_EXEC` 回灌（本题能直接看到 `IfcFurniture.predefined_type` AttributeError） | L122 `cabinet.predefined_type='RACK'`：IFC4 `IfcFurniture` 没有该属性名，脚本崩溃无 model.ifc |
| `data-hall-mep-routing-offset` | P0-2 Part B 检测有效（615 issues / `C_IFC_UNIT,C_IFC_ABSTRACT,C_IFC_SCHEMA`），但 `budget convergence deferred (112 min elapsed >=90; audit_calls=0)` 拖到 12.12M 的 convergence 才 log-only；应在 90 min 触发前或 token 里程碑（如 2.5M/5M/8M）固定跑 IFC probe 并允许 bounce | 618 条 schema/EXPRESS violations，首条 `Attribute not optional`；模型未修 |
| `wind-diaphragm-shear` | M4 行口径仍与 grader 差 2–3 倍（M4 rows26/wrong10 vs grader rows15/wrong2），导致 R_PRECISION 误伤 bounce；增加非有限值/量级预检（`deck=Infinity`、`max_deflection`）并在 12M 前提前 T_REF 提示 | 7/7 scenario 30+ 族 fail、deck cost Inf、register recall .273；相对 batch A 0 分已修复 deflection（146038→0.456 in）但造价/容量/登记仍崩 |
| `eor-review-corrections` | M4 不识别 `disposition_register.csv` 表头（`PACKAGE,COMMENT_ID,...,CLOSURE`），把 34 行非空文件报 `rows=0`（R_EMPTY）并耗尽 2 轮 bounce；需做表头别名映射，并修正 verifier round step-budget INVALID | 34 item hard=0，多个族 0/34；模型产物内容错误为主 |
| `cooling-water-flush-plan` | M4 把 16 行 register 判 1 verified/15 wrong（precision .0625），而 verifier 是 9 matched/0 wrong/recall .267；M4 wrong-row 判定需与 grader 对齐，否则 R_PRECISION bounce 误导模型 | 18–21/24 族 fail、成本 119,214.41 vs 6 项 bound 合计 50,361.07、体积/药剂/停用/排程多处计算错 |
| `division-26-specifications` | verifier round 也出现 step-budget INVALID；M5 的 T_GRID_INCOMPLETE 对 content 无帮助，可加「section 仍为短摘要而非 guide 编辑（长度比 <0.2 / fidelity 低）」的 rubric precheck 提示 | 4 个 section 全部重写成短摘要（length_ratio .14/.05/.03/.10），register 全缺 |


## 5.6 batch F/G 回填与 P1-12/P1-15 验证（2026-12-23 06:55Z）

> 数据来源：batch F `51254425661`（@`d562859e`）、batch G `51257994291`（@`1e51f7ba`）各 job logs artifact 解包后的 `results.json` / `grade.json` / `paper_score.json` / `metrics.json` / `agent/lex-ple-harness.txt`；batch H `51268887544`（@`1e51f7ba`，5 题 rubric）截至 06:55Z 仍 5/5 in_progress。

### 5.6.1 batch F（4/5 已出分，fill 仍 in_progress）

| task | 新分（旧 v4） | 耗时 | 判据 | 归因 / harness 证据 |
|---|---:|---:|---|---|
| `landscape-sheet-revision` | **0.103896**（旧 0.077922） | 918 s | 8/77，18 判据 5 过 | P1-12 `final answer self-check nudge (once)` **确实触发**，较 v4 +0.025974（+2 权重：新增 idx15 w2「planting plan sealed by landscape architect of record」）；仍败 14 判据：idx0 w7 Condition 14 / TM-22-500041、idx2 w8 Condition 14 范围、idx11 w10 Comprehensive Planning determination、idx12 w3 immediate next action 等全部未写。 |
| `shoring-design-verification` | **0.418033**（旧 0.139344） | 1052 s | 51/122，30 判据 15 过 | P1-12 nudge 触发；较 E 批 +0.278689。已修正：idx1 w9 8.5 ft retained height、idx4 w8 anchor row in basement、idx6 w7 pile caps undermined、idx12 w4 未评估、idx15 w3 CL aquitard bond zone、idx20 w2 Spec 31 50 00 not in record、idx23 w2 未释放开挖等；仍败 15 判据（未写/写反）：idx0 w10 R2.3 不能 carry forward、idx2 w9 El.742.0 静水压力、idx3 w8 250 psf surcharge、idx5 w7 板桩无法打入、idx7 w6 carry-forward rationale、idx11 w5 承压水头机制、idx14 w3 toe FS 1.50、idx17 w2 FS≈0.58、idx21 w2 Item verified vs not verified、idx22 w2 Closed-w-Comment vs Open 等。 |
| `solar-supplemental-review` | **0.311688**（旧 0.064935） | 1226 s | 24/77，22 判据 11 过 | 较 E 批 +0.246753（**未触发 P1-12 nudge**：日志无 `final answer self-check nudge`，为 v4 audit round1 FAIL unverified R1/R4 → patch round2/2）；通过 idx11 最低负荷 2,400 kW、idx12/13/14/15/16/18/19/20/21 等；仍败 11：idx0 w10 未写「advancement to study agreement」、idx1 w7 缺声明、idx3 w5 / idx5 w5 / idx7 w5 / idx9 w5 / idx10 w4 等 screen/结论缺口、idx17 w3 缺 finding。 |
| `data-center-site-model` | **0.000**（旧 0.000） | 3292 s | `IFC_INVALID / parse_error` | 模型 `submission/model.ifc` 首行写成 `ISO-10302-21;`（应为 `ISO-10303-21;`），verifier `Unable to parse IFC SPF header`；v4 hc M6 最后报 `C_IFC_BAD`，但已 `convergence ON (prompt tokens 2,568,427 >= 2.5M)` 只 log 不 bounce；这与 D 批 `EXTRACTION_FAILED` 不同根因，属确定性 fatal 缺陷未获最后修复机会。fixes PR #105（P1-15，@`292ea2c`，QA R132 PASS、待 lead 合并）拟在 convergence 下对 fatal 缺陷保留一次 bounce，待复测验证。 |
| `fill-compaction-acceptance` | **0.305556**（旧 0.018519） | 1745 s | 33/108，28 判据 9 过 | **未触发 P1-12 nudge**（日志仅 deliverable nudge，v4 audit round0 unverified R9 → patch round1/2、round1 unverified R1 → patch round2/2；convergence 2.58M tokens）；较 E 批 +0.2870。仍败 19 判据：idx0 w10 exact phrasing 缺、idx2 w9 未写 FD-14–17 rejected、idx5 w8 缺声明、idx6/7 RFI 079 缺失、idx8/9 条款 2.1.D/3.4.D 引用不全、idx10 w10 未写 source difference、idx12 w4 未明确 lift non-conforming、idx27 w10 未引 building code/special inspection 等。判分：初次与 regrade1 均 `judge failed: judge timed out after 840 s`，regrade2 得 0.305556。 |

- batch F 5/5 完成：landscape .103896、shoring .418033、solar-supp .311688、data-center 0、fill .305556；5 题均值 **0.2278**（4 题均值 .2084 → 含 fill 后 .2278）。P1-12 仅在 landscape/shoring 触发且均为正收益（+0.026 / +0.279）；solar-supp 与 fill 日志均无 nudge（+0.247 / +0.287 属模型采样/内容改善，不可归因 P1-12）；两题 nudge 后仍距 0.60 较远，模型自查只对了自身摘要、未回读文档补齐缺失命题。
- P1-12 触发记录：仅 landscape 与 shoring 日志有 `harness: final answer self-check nudge (once)`（landscape 在 nudge 后补交 `verification_analysis.txt` 并跑自检脚本；shoring 补 direct answers 与 final memo）；solar-supp 无该日志（走 v4 audit round1→patch round2）；fill 亦无该日志（v4 audit patch round1/2）；各题 M6/M5 defects 均为 0，无硬检查误伤。

### 5.6.2 batch G（2/2 已出分）

| task | 新分（旧 v4） | 耗时 | verifier / M4 | 归因 |
|---|---:|---:|---|---|
| `cooling-water-flush-plan` | **0.050000**（旧 0.044444） | 2718 s | `valid=1.0 exec ok`；`hard_pass_rate=0, mean_O=0`；`programme_cost_usd=27,918.37`（applied paper score 0.05；`grader_reward=0.00408`）；M4 `rows=20 verified=8 wrong=12 precision_est=0.4 by_reason={noclause:11,nodoc:1}`；M6 首轮 `C_MISSING_ARCHIVE` bounce 1/2，之后 convergence 下重建 output submission.zip，M6 defects=0、M4 defects=0、residual PASS；verifier round1 FAIL / round2 `VERIFIER_INVALID: step budget used before a JSON verdict` | 并非 P1-13/P1-14 误伤：模型最终提交 7 文件（flush_plan 56×23、chemistry 17、acceptance 16、schedule 24、resources、register 20 行、MOP）；register 文档名仍写 `Section 23 25 16` 且大量 cl 条款未命中（M4 noclause 11）；首轮提交缺 archive 后收敛期才打包；分数与旧批同量级（+0.005556）。 |
| `wind-diaphragm-shear` | **0.000000**（旧 0.030159） | 978 s | `valid=1`；`installed_cost=Infinity`、`max_deflection_in=146038.09`、`max_unit_shear_plf=358.29`；7/7 scenarios p=0、所有 G/F 族 fail；verifier `register rows_filed=0 / matched=[] / recall=0`；M4 读 `rows=31 verified=24 wrong=7 precision=.7742`（模型重写 register 时**首行缺 header**，`C_MISSING_COLUMN`；convergence 时仅 log） | P1-14 的 resolve_doc/Rev2 修复已生效（无 SUPERSEDED 误报），但模型产物本身更差：`constraint_register.xlsx` 第一行是数据而非列名 → evaluator 无法解析（0 行）；且 deck cost=Inf、deflection 数量级 146038 in 崩坏；模型自报 cost $304,150 / deflection 0.37 in 与 verifier 完全不符。 |

- batch G 2 题均值 **0.0250**；wind 的 P1-14 真样回放通过但新采样直接退化，冷却小幅上升。
- 附带确认：P1-15（PR #105 @`292ea2c`）QA R132 PASS（#4 7983052923），等 lead 合并；master 仍 `1e51f7ba`；merge 后建议 data-center 做单题复测验证 fatal bounce 实战。

### 5.6.3 batch H 基线与 qwen 对比 run

- **batch H `51268887544`** @`1e51f7ba`（5 道 rubric，shards=5，max_tasks_per_job=1，trials=1，attempts=1），截至 06:55Z 5/5 in_progress；基线（v4 最新）：`fire-test-validation-memo` **0.548077**、`footing-settlement-verification` **0.467742**、`emergency-spillway-check` **0.297**、`solar-witness-test-package` **0.253731**、`permission-to-operate-memo` **0.068**；5 题基线均值 **0.3269**。出分后逐题回收并按 CHECKS 计划回填。
- **qwen 单题对比 run `51239649727`**（`qwen/qwen4-35b-a3b`，`fire-test-validation-memo`）：终态 **failure / unmeasured**，`results.json` error `GRADER FAILED: judge failed: judge timed out after 840 s (3 gradings of its deliverables)`；trajectory 4 次尝试（初次 + regrade1/2/3）均因 rubric judge 840s 超时失败，`results.json` 的 0.0 不是模型分，不可与 Nemotron 0.548077 / GLM 0.091346 比较。
- **模型选择现状**：Nemotron 主线保留（batch F/G/H 均 Nemotron）；GLM-4.7-flash 单题 0.091346（19/208，4785 s，低于 Nemotron 0.548077 -0.4567）；qwen 因 judge 超时未测出；在 grader judge 吞吐/超时未稳定前不做 29 题换线。


### 5.6.4 batch H 5/5 终分回填（08:57Z 收齐，mean 0.2081）

| task | 新分（基线） | 耗时 | 判据 | 归因 |
|---|---:|---:|---|---|
| `fire-test-validation-memo` | **0.197115**（旧 0.548077） | 1389 s | 41/208，48 判据 16 过 32 败 | P1-12 有触发（`final answer self-check nudge (once)`），但模型内容仍缺 direct specific evidence（idx0–4/6/11/12/13/22/23 w10 等 11 个 w10 未过），且多处写反（idx13/20/28/30）；verifier round1 `INVALID: step budget used before a JSON verdict`；M6 `files=[] defects=0`（未识别 docx，疑工具视图差异）。 |
| `footing-settlement-verification` | **0.274194**（旧 0.467742） | 1170 s | 17/62 | **无 P1-12 nudge**；走 v4 audit round0 unverified R2/R3/R4 → patch round1/2、round1 R2/R3/R4/R13/R15 → patch round2/2；convergence 2.53M tokens，verifier round1 `INVALID step budget`；M6 defects=0。 |
| `emergency-spillway-check` | **0.027027**（旧 0.297） | 1188 s | 1/37，15 判据仅 idx8 w1 过 | 模型把 docx 用字符串 `decode('utf-8')` 回写破坏 zip（25,400→6,057 B，仅剩 `word/document.xml`），grader 渲染失败（candidate_chars=328）；无 P1-12 nudge（v4 audit round1 missing R9 → patch round2 仍有 R9）；harness 可补 docx zip 完整性检查（`[Content_Types].xml`/python-docx 可开）。 |
| `permission-to-operate-memo` | **0.318182**（旧 0.068） | 1508 s | 14/44 | 旧 B 0.068 → +0.2502；**无 P1-12 nudge**（v4 audit round1 unverified R1/R3/R4 → patch round2/2）；verifier round1/2 PASS；M6 `files=['Corwyn_PTO_Memo.docx'] defects=0`；结论方向写对（idx0 w10 过），但仍缺必答句（idx1 w6/idx3 w4/idx6 w9/idx7 w4 等）。 |
| `solar-witness-test-package` | **0.223881**（旧 0.253731） | ~128 min | 15/67 | 旧 E .254 → -0.0301；`candidate_chars=23,588`；judge 途中 840s 超时后重试出分（非 unmeasured）；同 E 失分型：Lockmere Middle 整节缺（w7+4×w2）、release 名单 w10×2、设备名 w4。 |

- batch H 5/5 终分：fire .197115、footing .274194、emergency .027027、permission .318182、solar-witness .223881；5 题均值 **0.2081**（旧 E 五题均值 .3269）。仅 permission 上升（+0.2502）；solar-witness 小退（-0.0301）；fire/footing/emergency 显著回退。P1-12 仅在 fire 日志触发，permission/solar-witness 走 v4 audit patch，footing/emergency 无 nudge → 不能把 H 表现归因 P1-12 普适有效；emergency 为 docx 写坏（已由 P1-17 `C_BAD_DOCX` 覆盖）。



### 5.7 batch I 5/5 摘要与 batch J 验证（09:05Z）

- **batch I `51271193147` @`2bbddcdf`（5 题 checks，5/5 完成，mean 0.018125）**：`foundation-strategy` **0.090625**（旧 A .041；job 1800 s；register recall_hard .4545 / precision .953；cost 6.54M vs bound 366,970.79，4 pads hard_pass_rate 0）；`data-center-site-model` 0.000（P1-15 实战触发一次 `convergence fatal bounce (once) round 2/2`，模型把 header 改对 `ISO-10303-21;` 但新文件仍缺 `ENDSEC;`、0 个 `IFCBUILDING`、非法 `.$.(#12)`，第三轮 M6 报 `C_IFC_NO_BUILDING` 非当时 fatal → 0）；`seismic-diaphragm-shear` 0.000（模型 `deck_zones` 写成 dict，grader `TypeError: unhashable type: 'dict'`）；`data-hall-mep-routing` 0.000（`solution.py` NameError/rc=1，C_IFC_NO_OUTPUT）；`data-hall-mep-routing-offset` 0.000（`IfcColumn.OverallHeight` AttributeError）。
- **batch J `51282528634` @`8e84fe55`（P1-17，单题 `emergency-spillway-check`，1 shard，Nemotron，1769 s）= 0.216216（8/37；H kit3 .027 → +0.189；B .297）**：本轮 docx 可读、无 `C_BAD_DOCX`/`fatal_bounce`，P1-17 未实战命中（convergence 3.54M tokens，v4 audit skipped）；过 8 权重全 w1（idx1 C-9 incomplete、idx2 freeboard 0.60 vs 0.71、idx4 apron、idx6 overflow 路径、idx8 文件名、idx10 Callaway、idx11 日期、idx13 不触发 MDS amendment）；失 29 权重：idx0 **w10**（未写 no document grants right to discharge）、idx3 **w10**（未写 41.5 cfs）、idx9 **w3**（1.29 ft freeboard 未写不满足）、idx14 **w3**（Windmill Lane half-improvements，B 轮曾过本轮丢）、idx5/7/12 w1。0.60 路径：两条 w10 + idx9/idx14 w3 = 26/37 = 0.70。

### 5.10 batch K `51286740851`（@`8e84fe55`，3 题高分池，09:49Z 全部出分）

- 任务：`les-mesh-resolution`（旧 1.000）、`fire-solve-convergence`（旧 0.969）、`pre-application-capacity-response`（旧 0.872）——验证 A 档 3 题 ≥0.60 在 `8e84fe55` 上可复现。
- 终分：**les-mesh 0.280488（23/82，4/14 条）**；**fire-solve 0.852713（110/129，36/43 条）**；**pre-app 0.589744（23/39，7/14 条）**；3 题均值 **0.5743**，≥0.60 仅 1/3（fire-solve）。三题均为 rubric/rendered 判分，无 C_* fatal bounce 误伤。
- 失分明细（grade.json）：
  - `les-mesh-resolution`：idx1 w1（羽流特征直径写 3.76 m，判据 3.74 m）、idx2 w7（称 band 满足，实际不满足）、idx3 w9（称验收依赖双准则，实际仅 resolved TKE）、idx4 w8（称仍待 Reviewing Engineer 验收，实际无需升级 Marguerite）、idx7 w6（未写 site 条件下直径无法由文件确定）、idx9 w8（缺 SGS closure 记入 memo 句）、idx10 w1（称 item 不能 close，实际可 close）、idx11 w8（缺 Marguerite ruling 不必要句）、idx12 w8（缺双准则不适用 Phase 1 rev B 句）、idx13 w3（index 写 7.5，判据 29.9）；另轨迹前 20 步连续空读 `/tmp/ple/direct_answers.md` 18 次后写入，docx 40 KB 可读；模型取值/结论整体偏离。
  - `fire-solve-convergence`：idx3 w4（写 0% 差异，判据 0.41%）、idx5 w3（缺 four angular directions 直接证据）、idx6 w1（缺双波段 2.5 µm 分界证据）、idx7 w1（缺 LES WALE/dynamic Smagorinsky 直接证据）、idx10 w6（write interval 写 0.0462 s，判据 0.0461 s）、idx11 w3（authorized end time 写 23 s，判据 31.10 s）、idx13 w1（time-control block startFrom/maxCo/maxDeltaT 缺证据）。
  - `pre-application-capacity-response`：idx0 **w10**（写出 0.8 MW 当前有效可用容量并确认，未按要求withhold）、idx2 w1（交付 PDF 且文件名不符，非 `ALN-108_PreApplication_Response.docx`）、idx3 w1（work package Closed 行缺）、idx4 w1（journal note 记录 withholding 缺）、idx5 w1（Distribution Planning follow-up 缺）、idx6 w1（oc_filecache 条目缺）、idx13 w1（缺引 RA-2025-07-01 §3.7 的 priority hosting-capacity refresh 请求）。
- 结论：高分池在 `8e84fe55` 上复现失败（2/3 跌破 0.60，且 les-mesh index/band 整体答反）；均为模型侧取值、交付格式或省略项，不是 P1-12/14/17/18 误伤。

### 5.11 batch L `51290836001`（@`1c397d1e` = P1-18，单题 `data-center-site-model`，09:49Z 出分）

- 终分 **0.000000**（3209 s，job `158441375253`），但 **P1-18 实战生效**：agent 日志 `bounce 1/2 (C_IFC_BAD)` → `convergence ON (prompt tokens 2,588,751 >= 2,500,000)` → `convergence fatal bounce (once) round 2/2 (1 fatal: C_IFC_BAD)`；最后 M6 defects 2：`C_IFC_BAD` + `C_IFC_GEOM`；`verifier: skipped (convergence round cap; wrap-up is log-only)`，结果 reward 0.0；grader `IFC_INVALID / file:parse_error / parser crashed (signal 6)`。
- 模型侧原因：初始 header 拼成 `ISO-10302-21;` 触发第一次 bounce；修复时仅替换首行 header（`replace(...,1)`），未改 `END-ISO-10302-21;` 尾标记、`#1=IFCPROJECT(...,$.,...)` 非法参数及 `ENDSEG`/重复/坏引用，最终 6,155 B 文件仍 `ifc_has_endsec=false`、`ifc_has_end_iso=false`、`ifc_eas_bad_pos=5`；模型 235,000 completion tokens 耗尽、89 步止于自检中途（final_message 截断为 "The file header is now correct..."）。
- 结论：P1-18 可按设计在 convergence 发起 1 次 fatal bounce 并给出 C_IFC_BAD，且未误伤可解析 IFC；但模型没有能力在剩余预算修复 STEP 结构，故分数仍 0；P1-18 应保留，下一步需看提示是否带出具体缺 `ENDSEC/END-ISO`/非法行号（本轮 C_IFC_BAD 摘要被模型忽略）。
- **29 题口径（assist 09:05Z/QA v15 更新，K/L 前）**：sum **5.9194**、mean **0.2041**；checks 15 题 sum **0.5626**（缺 8.4374）、rubric 14 题 sum **5.3568**（缺 3.0432）、总缺口 **11.4806**；≥0.60 3/29（les-mesh 1.000、fire-solve 0.969、pre-app 0.872）。
- **K/L 最新轮纳入后（QA v19 @`0a0fe27`，11:05Z 确认）**：les-mesh **0.280488**、fire-solve **0.852713**、pre-app **0.589744** 替换旧 A 档三项；29/29 sum **4.8013**、mean **0.1656**、≥0.60 **1/29**（仅 fire-solve .852713）；checks 15 sum **0.5626**（缺 **8.4374**）、rubric 14 sum **4.2387**（缺 **4.1613**，达标 1/14）、总缺口 **12.5987**。



### 5.12 batch M `51297777344` @`8d279533`（P1-19 首战，2 题均 0.000）

- 任务：`data-hall-mep-routing`（kit0，job 158464808570，718 s，job failure/evaluator exit 0）与 `data-hall-mep-routing-offset`（kit1，job 158464808803，1338 s）。
- **P1-19 实战生效、非副作用**（与 fixes/QA R143 一致）：
  - kit0：`M6 ifc script run ok=False rc=1` → `defects=['C_SOLUTION_CRASH']` → `bounce 1/2` → `convergence ON (2,538,233 tokens)` → round2 再次 `C_SOLUTION_CRASH`（wrap-up log-only）→ `verifier: skipped`；结果 `ERR_NO_SUBMISSION valid=0.0`、artifacts 0 files（empty）；stderr `dc_model submission stub was never replaced: no model was authored.`；模型自始未替换 solution.py stub。
  - kit1：同链 `C_SOLUTION_CRASH` → bounce 1/2 → `convergence ON (2,563,534 tokens)` → round2 log-only → verifier skipped；grader `ERR_EXEC`：`solution.py line 131 NameError: name 'STRUCT_GRID_SIZE' is not defined`；**模型确实写了 solution.py（stub 已替换）**，自己在 L199 试跑已见同一 Traceback，只是脚本缺 `STRUCT_GRID_SIZE` 定义，模型止于 “Now let me update the solution script...”。（QA R144 更正：kit1 并非“未替换 stub”；kit0 才是未替换 stub/零文件。）
- 结论：P1-19 检测有效且及时（首轮 ~2.5M tokens 时已 bounce），不是 P1-19 回归；kit0 模型未替换 solution.py stub（0 文件），kit1 模型写了 solution.py 但 `STRUCT_GRID_SIZE` 未定义导致 `ERR_EXEC`/`C_SOLUTION_CRASH`；两题 0 分均属模型侧未完成可运行脚本。旧分本就 0，29 题 sum 不变。


### 5.13 `ple-kit.yml` 的 `trials` 语义与高分池 3-trial 复测方案（11:20Z 核查）

**结论：`--trials` 不是“同题重复 trial”，而是同时运行/评分的**不同任务**并发度；当前 workflow 不能在一次 run 内对同一题产生 3 个独立 trial。**

- workflow（`.github/workflows/ple-kit.yml`，master `8d279533`）：`workflow_dispatch.inputs.trials` 默认 `"1"`，只在 eval Run 步作为 `--trials "${{ inputs.trials }}"` 传给上游 `google-research/ple` 的 `eval/run.py`；`--attempts` 同理由 `inputs.attempts` 传入（workflow 默认 1）。
- 上游 `eval/run.py` 语义（已读源码核对）：
  - `--trials` 参数 help = “tasks run (and graded) at once”；`default_trials()` 按 Docker CPU/内存算并发；`run_harbor()` 设 `n_concurrent_trials = min(trials, len(tasks))`。只有 1 题时 `--trials 3` 仍是 1 个 trial；3 题时最多 3 题各跑 1 次并发。
  - `--tasks` 经 `select_tasks()` 用 `dict.fromkeys` **去重**，同一 task id 在 tasks 里写 3 次也只保留 1 次；`resolve_tasks()` 返回 `{task_id: path}` 的 dict，不能靠重复题名制造多 trial。
  - `--attempts` = “runs per task while the evaluator fails it”；`run_attempts()` 只对 `results[t].retry`（evaluator/grader 故障）重跑，`todo` 为空即 `break`，成功一次即不再采样；它不是模型重复 trial。
  - 结果结构：`results` 是 `{task_id: Result}` dict；`trials_by_task()` 也只返回 `{task_id: 一个 trial 目录}`；`write_results()` 每题一行，顶层 mean = `sum(scores)/len(rows)`，没有 trial 列表/方差。即使同一 job 出现多个同题 trial 目录，也会被按 task_id 覆盖，不会聚合。
  - artifact 命名：`ple-artifacts-${run_id}-s${shard}` 每次 run/shard 唯一；但每个活跃 shard 都上传同名 `ple-logs-${run_id}`（本轮 K/L 的 API 中即出现多个 artifact id 共用同一 name，下载须按 artifact id，`gh run download -n` 会歧义/只取一个）。同 run 内 `artifacts/<task>` 路径每题一份、results 按 task_id 键，因此同 run 重复 trial 还会互相覆盖；跨 run 的 `run_id` 不同，名称不冲突。
- 同题多 trial 现状：**No**（不改代码做不到单 run 多 trial）；两条可行路径：
  1. **推荐（零代码改动）**：同一 `ple-kit.yml` 配置 **串行 dispatch 3 次独立 run**，每次 3 题各 1 trial（= 每题 3 trial，共 9 个 task-trial）。输入沿用 batch K：`command=eval`、`tasks=les-mesh-resolution,fire-solve-convergence,pre-application-capacity-response`、`shards=5`、`max_tasks_per_job=2`、`trials=1`、`attempts=1`、`commit_artifacts=false`、`target_branch=stage2-artifacts`、`model_alias=gemini-4-neon`、`upstream_model=nvidia/nemotron-3.5-lightning-30b-a3b`、`upstream_url=https://integrate.api.nvidia.com/v1`。为何保持 `shards=5`：3 题放 1 个 job 会触发 `max_tasks_per_job=2` 的 disk guard；shards=5 时 3 个活跃 shard 各 1 题、2 个空 shard skip，正是 batch K 形态。3 次 run 建议间隔 10–15 min 串行执行，避免 NVIDIA 上游 429 桶和 judge 共享负载把采样方差与限流混淆；记录 3 个 run_id 及 head_sha/target_branch commit。
  2. 若要单 run 内做多 trial：需改 workflow/eval 增加 `repeat` 维度和 results schema（`task_id × trial_index`）、日志 artifact 名加 trial_index，并把 `artifacts/<task>` 分目录；本轮不改，先用 3 次 dispatch 出方差。
- 汇总方法与记分建议：每次 run 的 `results.json` 取 3 题分 + `grade.json` 失分项；逐题汇总 n=3 的 **mean、median、min、max、样本标准差、≥0.60 通过率（x/3）**，并报 9 个 task-trial 的 pooled mean；与旧单次分/baseline 并列，不直接覆盖 29 题最新分，等 lead/QA 决定记分板采用“最近单次”还是“3-trial 均值/中位数”。注意 `attempts=1` 时不重试 evaluator 故障；遇 judge 840s timeout 要标 unmeasured，不可混入 0 分。


### 5.14 batch N `51319674548` @`5e8feefb`（P1-20 首战；4 出分 + 1 job failure）

- **kit0 `data-center-site-model` 0.000**（2897 s，12:14Z completed）：round1 `model.ifc` 1,098 B，`ifc_header_ok=true / ifc_has_endsec=true / ifc_has_end_iso=true / ifc_bad_ref_line=0 / ifc_schema=IFC4`，但 `C_IFC_NO_BUILDING` → `bounce 1/2` → 同刻 `convergence ON (2,576,372 tokens)`；模型响应 bounce 写出 25,167 B→8,408 B（15 个 `IFCBUILDING`，STEP 头/尾/引用合法），round2 hc 仅 `C_IFC_UNIT`（仍漏非数字实体号）→ convergence log-only，`verifier: skipped`；grader `IFC_INVALID / file:parse_error / parser crashed (signal 11)`。QA/assist 根因：L38–40/L58–60 出现 `#37b/#37c/#37d/#57b/#57c/#57d=IFCBUILDINGSTOREY(...)` 非十进制实体 ID；P1-20 首轮只报 `C_IFC_NO_BUILDING`，未同轮报 body 缺陷（P1-21/22 已合 master `20421a56`，待下轮实测）。
- **kit1 `data-hall-mep-routing`：job failure，无结果**（12:29:37Z，~68 min）：`steps[12] Run` 在 in_progress 被 cancelled，Commit artifacts / Upload logs 均 pending → 无 artifacts/无 logs（blob 404），job timeout 355 min 未到，属 runner/进程侧中断；**需重派**，本轮不能记 0/unmeasured，29 题沿用旧分 0.000。
- **kit2 `data-hall-mep-routing-offset` 0.000**（1267 s，11:52Z completed）：round1 `solution.py` 536 B stub → `C_SOLUTION_CRASH` → `bounce 1/2`；模型响应写出 74,678 B 脚本，但同时 `convergence ON (2,575,669 tokens)`；round2 `C_SOLUTION_CRASH`（log-only）→ verifier skipped；grader `ERR_EXEC`：L72 `AttributeError: module 'ifcopenshell' has no attribute 'api'`（未 `import ifcopenshell.api`）；final_message 截在 “Let me create the complete solution script:”。P1-19 命中/模型已写脚本但 convergence 过早、API 用法错误。
- **kit4 `pre-application-capacity-response` 0.461538（18/39，7/14 条）**（1331 s，12:38Z completed；旧 K .589744，−0.1282；n=2 样本 .589744/.461538，mean .5256）：过 idx10 w10（pending 处置一致）、idx8 w2、idx12 w2、idx2 w1（文件名本轮正确）、idx7/9/11 w1；失 idx0 **w10**（仍写 qualified 3.0 MW、未 withhold）、idx1 **w6**（缺 Distribution Planning 条件前置句）、idx3/4/5/6/13 各 **w1**（Closed 行、journal、DP follow-up、oc_filecache、RA-2025-07-01 §3.7 仍缺）。
- **kit3 `fire-solve-convergence` 0.930233（120/129，41/43 条）**（13:48Z completed；旧 K .852713，+0.0775；n=2 样本 .852713/.930233，mean .891473）：判定 `ok; graded again from its deliverables (1345 s)`，judge 前两轮（pass 1/2）失败后 `attempt1-regrade3` 从 deliverables 重判成功（job 11:25→13:48Z，其中 HF 下载 8m28s + 镜像构建）；失 idx10 **w6**（write interval 写 0.0460 s，判据 0.0461 s）、idx11 **w3**（end time 报 100.00 s，判据 31.10 s）；其余 41 条全过。
- **batch N 4/5 已出分（kit1 job failure 无结果）**：data-center 0、offset 0、pre-app .461538、fire-solve .930233；kit1 mep-routing 无 artifacts 需重派。
- **若以 batch N 最新替换 pre-app/fire-solve（QA v20 @`5e751cb` 已发布，与本口径一致）**：29 题 sum **4.7506**、mean **0.1638**、≥0.60 仍 **1/29**（fire-solve .930233）；rubric 14 sum **4.1880**（缺 4.2120）、checks 15 sum .5626（缺 8.4374）、gap **12.6494**。


### 5.15 batch O `51339504148` @`ea0d86fd`（P1-21/22/23；3/3 题已回收，全 0.000）

- **kit1 `data-hall-mep-routing` 0.000**（1043 s，13:30Z completed）：round1 `M6 C_SOLUTION_CRASH` → `bounce 1/2` → `convergence ON (2,543,956 tokens)`；**P1-22 首次实战生效**：`convergence fatal bounce (once) round 2/2 (1 fatal: C_SOLUTION_CRASH)` → 模型改脚本后 round2 运行仍 rc=1 → 再报 `C_SOLUTION_CRASH`（log-only）→ `verifier: skipped`；grader `ERR_EXEC`：`ValueError: entity instance of type 'IFC4.IfcCartesianPoint' doesn't have the following attributes: coordinates`（`doc.create_entity('IfcCartesianPoint', coordinates=[x,y,z])` 大小写/签名错）；P1-24 API hint PR #115 已 QA PASS 待合。
- **kit2 `data-hall-mep-routing-offset` 0.000**（1226 s，13:32Z completed）：同链 `C_SOLUTION_CRASH` → `bounce 1/2` → `convergence ON (2,520,388 tokens)` → `convergence fatal bounce (once) round 2/2`（P1-22）→ 模型改后仍 rc=1 → log-only → verifier skipped；grader `ERR_EXEC`：`TypeError: Incorrect function arguments provided for root.create_entity ... unexpected keyword argument 'relating_structure'`（IfcRelSpaceHasComponents 用错 ifcopenshell API 签名）。
- **kit0 `data-center-site-model` 0.000**（5649 s=94 min，14:44Z completed；logs 17674660869/s0 17674845029；tokens in 5,644,624/cache 4,857,600/out 235,568，91 req/93 步）：**P1-21/22/23 均实战命中**。round1 `model.ifc` 196B 是 Python traceback 文本（`ifc_full_generator.py` line 80 SyntaxError）→ P1-21 detail 贴出实际首行并正常 `C_IFC_BAD` bounce 1/2 → convergence ON 2,508,801；round2 写 9,401B 合法 STEP → `C_IFC_GEOM`（`ifc_eas=8, ifc_eas_bad_pos=8`，IfcExtrudedAreaSolid ExtrudedDirection 位置错）→ **L112 P1-22 `convergence fatal bounce (once) round 2/2` 触发**；round3 改到 9,614B → L174 M6 报 `C_IFC_BAD`（**P1-23 命中：终稿仍含 `#79b=IFCINDEXEDPOLYCURVE(...)` 非十进制实体号**；另有 `IFCBUILDING('#4EX_DH1',...)` 等 GlobalId 可疑）但 fatal bounce 已用 → log-only → verifier skipped。终稿首行 `ISO-10303-21;`、ENDSEC/END-ISO 完整、`ifc_bad_ref_line 0`、无 `#37b`，parser 不再 SIGSEGV；grader 从 `IFC_INVALID/parse_error` 变 **`EXTRACTION_FAILED`（valid 0.0，8 gate_errors 全 no_body：EX_DH1/EX_DH2a/EX_DH2b/EX_SUB/EX_GEN/EX_CTP/EX_BRM/EX_RET）**。根因是 IFC 语义关系层：`#14=IFCBUILDING('#4EX_DH1',$,'EX_DH1',$,$,$,#26,...)` 第 7 属性 Representation 指 `#26=IFCINDEXEDPOLYCURVE`（应为 `#22=IFCPRODUCTDEFINITIONSHAPE`），ObjectPlacement `$`，GlobalId 非 22 字符 GUID（worker 复核 s0 L14/L19–31 确证；`#79b` 在 L79 后）。
- 结论：batch O 全 3 题 0.000。P1-21/22/23 链路按设计命中；kit1/2 仍为模型 ifcopenshell API 签名/属性错（`coordinates`、`relating_structure`）；kit0 语法/解析层已修好但 IFC 语义关系（Representation→IfcProductDefinitionShape、ObjectPlacement、GUID）仍错，模型侧 94 min 慢非 P1-22 probe。P1-26 候选（语义关系 hint/自检）。


### 5.16 batch P `51348240799` @`20567200`（P1-24 API hint 首战；3/3 回收，pre-app .948718 n=3）

- **kit1 `data-hall-mep-routing-offset` 0.000（ERR_NO_SUBMISSION / 空 artifacts）**（943 s，14:10Z；results.json `score 0.0, status ok, measured true`，tokens input 4,200,281/cache 3,955,776/output 46,605，137 步；job conclusion **failure**，Run 步骤失败、Commit artifacts skipped；logs artifact 17670768168/s1 17671496313）：trajectory 显示模型全程在探索 ifcopenshell 0.8.4 API（steps 40–125）并反复写 `/tmp/ple/hc_probe.py`、`hc_ifc_run.py`、`contract.json`、`truth_check.json`、`hardchecks.json`，**从未写 `output/solution.py`**（停留 536B stub），最后一个 tool call 打包检查也看到 536B；`final_message.md` 0B；`notes: serve stop condition: done`。属 `ERR_NO_SUBMISSION`/模型未交卷；**P1-24 的 `HC_IFC_API_HINT` 未被实际检验**（无 solution 可修 / 无 deliverable），不是 hint 回归。offset 记 0.000。
- **kit0 `data-hall-mep-routing` 0.000（ERR_EXEC；job 158636833461；1143 s，14:15Z；如 assist 14:28Z 详述，worker 复核 s0 solution.py）**：交付 `solution.py` **65,416 B**（final_message 170B）。P1-24 hint **首次实战触达**：round1 stub → `C_SOLUTION_CRASH` bounce 1/2 → convergence ON 2,521,567 → 模型写出 26,137 B → round2 hc rc=1 `L26 create_entity("IfcSIUnit", 0)` → `TypeError: attribute 'Dimensions' for entity 'IFC4.IfcSIUnit' is expecting value of type 'DERIVED', got 'int'` → **P1-22 convergence fatal bounce once round 2/2**；模型扩写并自跑修 `HasAggregates`/`ContextType`/`IfcFurniture` 后 round3 hc 仍 rc=1：**solution.py L191 `create_entity("IfcProfileShapeAspect", profile, "RACK_PROFILE")` → `RuntimeError: Entity with name 'IfcProfileShapeAspect' not found in schema 'IFC4'`** → log-only → verifier skipped；grader `exec_status ERR_EXEC`, valid 0.0, script_seconds 0.4 同一 RuntimeError（s0 实测 L191 确为 `file_obj.create_entity("IfcProfileShapeAspect", profile, "RACK_PROFILE")`；最终文件已无 IfcSIUnit）。
- **判读**：P1-24 4 条 hint 生效但未覆盖两条 schema 级事实：(a) `create_entity` 位置参数按 schema 属性声明顺序绑定，IfcSIUnit 首属性是 DERIVED `Dimensions`，传 0 即 TypeError（建议用 `ifcopenshell.api.unit.assign_unit`）；(b) IFC4 schema 无 `IfcProfileShapeAspect`，须先 schema 校验实体名或用 `IfcShapeAspect`。P1-25 候选。
- **kit2 `pre-application-capacity-response` 0.948718（37/39，7/14 全过）**（937 s，15:28Z completed；logs 17678471725 / s2 17677278235；candidate_chars 293,431；仅失 idx6 w1、idx13 w1；过 idx0 w10、idx1 w6、idx2 w1、idx3–5、idx7–12；**n=3：.589744（K）/ .461538（N）/ .948718（P）→ mean .666667、median .589744、min .461538、max .948718**；judge 首次 840 s timeout 后重试出分）。单试方差 +0.4872，中位仍 .589744，稳定过线需补 idx6（Correspondence 文件夹/checksum 或 byte-size 记录）与 idx13（一条必需 statement）。
- **batch P 3/3 回收（QA v22 @`366c0ab`）**：pre-app 替换 .461538→.948718 后，29/29 sum **5.2378**、mean **.1806**、≥.60 **2/29**（fire-solve .930233、pre-app .948718）；rubric 14 sum **4.6752**（缺 3.7248）、checks .5626（缺 8.4374）、总 gap **12.1622**。


### 5.17 batch Q `51363056391` @`7e02f39f`（P1-25 首战；3/3 回收，全 0.000）

- **kit1 `data-hall-mep-routing` 0.000**（1439 s；logs 17677357977 / s1 17678835318）：round1 stub `C_SOLUTION_CRASH` bounce 1/2 → convergence ON 2.511M → round2 32KB 脚本 `ifcopenshell.util.element.add_project` AttributeError → **L180 fatal bounce (once) round 2/2** → round3 最终 `solution.py` L117 `IfcFurniture(..., ObjectTypeEnum='Rack')` → `ValueError`（P1-25 keyword-first 已进 prompt，但模型发明不存在的属性名）；verifier skipped。P1-27 后续 `_scan_bad_ifc_kwargs` 已覆盖此类。
- **kit2 `data-hall-mep-routing-offset` 0.000**（1490 s；logs 17677044849 / s2 17678067046）：全轮 `C_SOLUTION_CRASH`：bounce 1/2 → convergence ON 2.562M → **L191 fatal bounce once 2/2** → log-only；最终 6,877B `solution.py`，无 `model.ifc`/`reconciliation.json`；L119 `create_entity('IfcCartesianPoint', Coordinates=[col_idx*1000, row_idx*1000, 150])` → `TypeError ... expecting AGGREGATE OF DOUBLE, got 'list'`（int 列表）；同时含 `IfcAxis2Placement3D.Point`、抽象类 `IfcElement`、36 位 UUID；P1-27 已覆盖（abstract/kwargs/attrs/GlobalId）。
- **kit0 `data-center-site-model` 0.000**（7370 s≈123 min，17:09Z completed；logs 17687046401 / s0 17685773537；tokens in 7,191,861/cache 6,078,336/out 289,833）：worker 复核 `model.ifc` **8,557 B**，含 **29 处裸 `#` 参数占位符**（`#22=IFCBUILDING('SUB_GLOBAL',$,'SUB',#,#,#21,$,$,$,$,$,$,$,$,$);`，7 栋 IFCBUILDING 同型）与多行行尾缺 `;`（L10–14 等 `#3/#4/#5/#6/#7`），GlobalId 仍非 22 字符；grader `EXTRACTION_FAILED`，7 gates 全 `no_body`（`no tessellatable Body: Representation is NULL`）。P1-25 的 Representation 非 `$`/非 IFCPRODUCTDEFINITIONSHAPE 检查抓不到 `$`（NULL）+ 裸 `#`；P1-27 的 GlobalId 检查可抓 GUID，但裸 `#`/缺 `;` 仍无静态硬检 → **P1-29 候选**（§5.20）。

### 5.18 batch S `51386103493` @`cfbe2445`（P1-27 IFC 硬检复测；3/3 全 0.000）

- **kit1 `data-hall-mep-routing` 0.000**（1522 s，17:21Z completed；logs 17686239296 / s1 17687168020；tokens in 6,072,418/cache 5,582,016/out 62,947；111 步）：最终 `solution.py` **33,364 B**（final_message 110B 截在 “Now let me create the comprehensive solution script…”），L85 `ifcopenshell.api.unit.assign_unit(model, LengthUnit="MILLIMETRE", AngleUnit="DEGREE")` → `AttributeError: module 'ifcopenshell.api' has no attribute 'unit'`（头部仅 `import ifcopenshell, ifcopenshell.api`，从未 `import ifcopenshell.api.unit`）；脚本还使用 `ifcopenshell.api.run("root.createIfcPropertySet"/"root.addPropertyValue"/"assign.assign_decomposition"/"root.createIfcFurniture"/"root.createIfcColumn")` 等 0.8.5 不存在旧接口；第一轮硬检已带 `HC_IFC_API_HINT` 并触发 convergence 2.511M，fatal bounce 后仍保留崩溃调用，wrap-up log-only → verifier skipped。**P1-28 正覆盖此根因**（§5.20；batch T 复测中）。
- **kit2 `data-hall-mep-routing-offset` 0.000**（1677 s，17:23Z completed；logs 17688527633 / s2 17687884033；tokens in 4,772,339/cache 4,445,760/out 73,608；161 步）：最终 `solution.py` **23,781 B**（final_message 128B 截在 “Now I understand the pattern. Let me rewrite…”）；L92–96 `fc.create_entity('IfcRelAggregates', guid, name='HallAggregates', relating_building_element=site, related_objects=[level])` → grader `ValueError`（合法属性：GlobalId, OwnerHistory, Name, Description, RelatingObject, RelatedObjects）。worker 轨迹复核：step 104 硬检已报 `bad_ifc_classes [[190,"IfcBuildingElement"]]` 与 `bad_ifc_kwargs`；**step 154 已报 L94/95/96 `IfcRelAggregates` 非法 kwargs 及 L295 `IfcProductDefinitionRepresentation`**，P1-27 静态检查确实命中；但模型到 161 步停下仍在“准备重写”，脚本保留旧 kwargs → 属 convergence/步数预算下模型未完成修复，非 harness 缺检。
- **kit0 `data-center-site-model` 仍 in_progress**（16:48Z 起，P1-27 Representation/GlobalId 硬检验证中；出分后补录）。

- **kit0 `data-center-site-model` 0.000**（18:05Z，4211 s≈70.2 min，84 req；logs 17690669056 / s0 17692750593；input 7,533,902 / cache 6,557,760 / out 189,102，约 $25.4）：metrics `combined_score=0/valid=0/verdict=EXTRACTION_FAILED`，7 构件全 `no_body: Representation is NULL`。终稿 `model.ifc` 8,151 B 手写 STEP：无 `ENDSEC;`、`#1 IFCPROJECT Representation->(#10)` 非 IFCPRODUCTDEFINITIONSHAPE、12 处非法 GUID、`#13`/`#128` 实体号重复、`#128=IFCRELDEFINESBYPROPERTIES('$',...)`；ifcopenshell 0.9 `open()` Syntax error。hc 时间线：`bounce 1/2 (C_IFC_NO_BUILDING, C_IFC_GEOM)` → convergence ON（2,513,960）→ `convergence fatal bounce once round 2/2 (2 fatal)` → 模型继续手写 → `convergence mode 3 defect logged C_IFC_BAD/GEOM/SCHEMA` → `verifier skipped (convergence round cap)`。**本批在 `cfbe2445`（仅 P1-26，不含 P1-27/28），属 P1-27 前对照**；QA R160 判读：P1-27 AST 扫描仅针对 solution.py，直写 STEP 不触发属预期，现有 `analyze_ifc` 已抓 3 条 fatal（缺 ENDSEC→C_IFC_BAD、Representation 非形状→C_IFC_GEOM、GUID 非法→C_IFC_SCHEMA），但 fatal bounce 已在 convergence 2/2 用尽，最终 log-only + verifier skipped → 0。**S 三题全 0，且均在 bounce 1/2 后即越 2.5M（2.511M/2.519M/2.514M），支持 QA R159 的 P1-29：convergence fatal bounce 最多 2 次 + 交付物哈希变化/时间/硬 cap 护栏（不动 2.5M/12M/$45 阈值）**；小缺口：`analyze_ifc` 未报重复实体号/非产品实体 `$` GUID/手写 STEP 结构 lint，可并入 `C_IFC_BAD`（非阻塞）。

### 5.19 batch R / T 终态与下一轮 5 题名单（18:45Z 快照）

- **batch R `51385366108` @`cfbe2445`**（P1-26 rubric 负向证据/冲突并排自查）：**5/5 已出分**（4 题 <0.60，1 题满分）：
  - kit0 `shoring-design-verification` **0.532787**（65/122，17:51Z，1243 s，logs 17691705313 / s0 17690327673）：+0.114754 vs v22 .418033（n=2 mean .4754），但仍失规范结论：#0 w10 R2.3 可沿用、#5 w7 30.5 ft 板桩可打、#7 w6 checks 可沿用、#21–23 Not verified/Open/不放行写成 Verified/Closed/可放行；缺 #11 w5 承压水头 El.726.5、#13/14/17 strength/FS、#15 bond zone、#19 driveability、#20 31 50 00 规范。
  - kit2 `solar-supplemental-review` **0.194805**（15/77，18:00Z，982 s，logs 17691054246）：**−0.116883** vs v22 .311688；五 Screen 的 inconclusive 判定/无记录声明与 SRP-3 §2/§3 结论（#0 w10、#1 w7、#3/5/7/9 各 w5）、hosting-capacity 4.9 MW（#10 w4）、交付文件名（#21）失分。
  - kit4 `footing-settlement-verification` **0.274194**（17/62，18:00Z，1500 s，logs 17691771185）：**持平** v22/.274194；高程冲突未入结论（#0 w5）、缺具体声明（#1 w10）、未把引用修订日期对照实际图纸修订（#2 w9）、漏 LL 偏差（#3 w5）、PI 数值未对照（#4 w4）、未处理 placement-delay（#5 w10）、未说明 Article 3.6.B 需书面 disposition（#8 w2）。
  - kit1 `permission-to-operate-memo` **0.022727**（1/44，18:04Z，986 s，logs 17692680443）：**−0.295455** vs v22 .318182；**结论完全写反**——写 PTO MAY be issued，rubric 要求 cannot issue/withheld（#0 w10、#10 w2）；连带缺 RTU 唯一站用电来自 POI 前 SWBD-PV（#1 w6）、07/08 遥测确认不能沿用到 PTO 日期（#2 w2）、12.1 书面修订须 08/04 前签署/责任（#3 w4、#4 w2、#5 w1）、per-inverter points（#6 w9）、disconnects 闭合（#7 w4）、文件名（#8 w1）、签名块（#11/#12）；hc 全 PASS 且 convergence ON 2.589M，交付形态合格但结论错。
  - kit3 `fill-compaction-acceptance` **1.000000**（108/108，18:21Z，1364 s，logs 17692643040 / s3 17692358532）：**+0.694444** vs v22 .305556；全部 rubric 通过，本轮唯一满分。
  - **P1-26 五题小结**：新 5 题均分 **0.4049**（旧同 5 题 .3255，**+.0794**；逐题 +.1148 / −.1169 / 0 / −.2955 / +.6944，净 +.39686 总分），**总体正收益来自 fill 的 +.6944，但 5 题中 2 题（permission、shoring）把否定结论写成肯定**；建议将“criterion 原句逐项结论表/反证自检”列为首要候选（编号待 lead；与 QA R159 的 convergence fatal bounce ×2 提案并行）。
- **batch T `51395850011` @`c50b6be`**（P1-28 首战）：`data-hall-mep-routing`、`data-hall-mep-routing-offset`，5 shards / 1 task per job。**kit0 `data-hall-mep-routing` 0.000**（18:12Z，1818 s/30.3 min，129 req，input 5,866,989 / cache 5,444,736 / out 102,259 ≈$19.1，logs 17693081848 / s0 17692747924）：P1-28 API 层生效（`solution.py` rc=0，import/`assign_unit` 三 dict 正确，不再崩旧接口），但 IFC schema/geometry 失效——`ifcopenshell.validate` **587 issues**（`ObjectPlacement` 指向 `IfcAxis2Placement3D` 应为 `IfcLocalPlacement`；`Axis/RefDirection` 用 `IfcCartesianPoint` 应为 `IfcDirection`；`IfcRelAggregates` 缺 `RelatingObject`；创建抽象 `IfcRelDecomposes`；`IfcBuilding.Representation=None`、`ifc_geom_entities=0`、`ifc_buildings=1/ifc_building_bodies=0`），外部 grader 崩 `evaluator exit 134: std::length_error/vector::reserve` → `CANDIDATE_BROKE_GRADER`（pristine canary 1.0）。轨迹：`L143 bounce 1/2 (C_SOLUTION_CRASH)` → convergence ON 2,530,504 → `L166 fatal bounce once 2/2` → `L240 C_IFC_SCHEMA log-only` → `L242 verifier skipped (convergence round cap)`；QA R161 校正：final gate 有跑，只是 fatal bounce 用尽；`C_IFC_NO_BODY` 因 serve.py 条件要求 `ifc_geom_entities>0` 被漏报。**kit1 `data-hall-mep-routing-offset` 0.000**（18:40Z，3595 s/59.9 min，128 req，input 6,159,489 / cache 5,797,440 / out 106,246 ≈$20.1，logs 17695736314）：`bounce 1/2 (C_SOLUTION_CRASH)` → convergence ON 2,531,468 → `fatal bounce once round 2/2` → 终稿仍 rc=1（L145 `IfcRelAggregates` 非法 kwargs `TypeError: entity_instance_setArgumentAsString`，L807/L856 崩）→ `C_SOLUTION_CRASH` log-only → verifier skipped → 外部 grader `ERR_EXEC`；终稿 37,016B/34,562 chars，bad classes `IfcX`/`IfcFloor`，bad_ifc_api 8 条 missing_import `root`（L108/123/134/140/146/155/165/173），末句停在 “Now I know how to create owner history. Let me fix the script:”。**T 2/2 完成，mean 0.0000**；P1-28 API 层已生效（不再 L85 未 import），失败迁移到 schema/脚本装配层。
- **QA R161 P1-29 范围合并建议（18:20Z）**：① R159 convergence fatal bounce 1→2 次 + 变更/时间/硬 cap 护栏（S 3/3 2.511/2.519/2.514M + T 2.531M 四例均 bounce 1/2 后立即 convergence，只剩一次 fatal bounce 且模型均响应改写）；② 修 `C_IFC_NO_BODY` 去掉 `ifc_geom_entities>0` 前提，改 `ifc_buildings>0 and ifc_building_bodies==0`；③ 结论/状态隔离（`/tmp/ple` 下 contract/truth_check/hardchecks 可写；目前 serve.py 只写不读，建议随机/root-only state dir）；④ 不放宽 2.5M/12M/$45 阈值，不动 P1-28 hint；⑤ 验收：S/T 同题复测观察第 2 次 fatal bounce 是否可修 `C_IFC_SCHEMA`/`C_IFC_NO_BODY`、input 增幅、`CANDIDATE_BROKE_GRADER` 是否消失。
- **下一轮 5 题名单（batch U，18:45Z 更新：rubric 近 0.60 优先）**：按 QA v24 最新分，低于 0.60 的 rubric 题按分差排序取前五（P1-30 只动 IFC/checks，不会改 rubric 题分，故优先采样最接近阈值者）：
  1. `shoring-design-verification`（**.532787**，距 0.60 仅 .0672；R 已 +.1148，若 P1-26 效果可复现再采 1 次最可能过线；失分仍是 #0/#5/#7/#21–23 结论方向）
  2. `les-mesh-resolution`（**.280488**；历史 B 1.000 显示上限；采样方差大）
  3. `footing-settlement-verification`（**.274194**，R 持平；高程冲突/声明/修订日期/placement-delay 等固定失分）
  4. `solar-witness-test-package`（**.223881**，H 15/67；Lockmere Middle 缺 w7+4×w2、release 名单 w10×2、设备名 w4）
  5. `emergency-spillway-check`（**.216216**，J 8/37；#0 w10/#3 w10/#9 w3/#14 w3）
  - 备选/替换：`pre-application-capacity-response`（.948718，但 n=3 median .589744/min .461538；若 lead 要验稳定性可替第 5 位）；`fire-test-validation-memo` .197115、`solar-supplemental-review` .194805、`landscape-sheet-revision` .103896 顺位其后。若 P1-30 合并，checks 线优先复测 `data-center-site-model` / `data-hall-mep-routing` / `-offset`（当前全 0，verifier 期望 ≥0.60）。

### 5.20 P1-28 覆盖判读、`bad_ifc_api` cap 8 与 P1-29 建议

- **P1-28 是否覆盖**：覆盖 batch S kit1 根因——QA R158 在 S kit1 真实 33,364B solution.py 上重放命中 `bad_ifc_api` 8 条（L85 `unit` missing_import + `LengthUnit`/`AngleUnit` 非法 kwargs；L99/103/107/116/131 `api.run("root.createIfc…")` bad_run），且 hint 顶部给出 0.8.5 骨架（`root.create_entity` + `assign_unit(m, length/area/volume dicts)` + pset 写法，禁止旧 `root.createIfc*`）；batch T 实跑验证。**不覆盖** batch S kit2（P1-27 已命中 L94/95/96 kwargs，属模型未修，不需 P1-28）与 batch Q kit0 的裸 `#` 占位符 + 缺 `;` + `Representation=NULL`。
- **`bad_ifc_api` cap 8 是否需扩**：**建议扩**到 24（或分层：missing_import/assign_unit_kwargs 全量、bad_run 最多 16 条并附总计数）。S kit1 脚本实际 bad API 位置至少 14 处：L85×3 + L99/103/107/116/131 + L148/161/185/191/197/204；QA 重放只列前 8 条（到 L131 截止），L148+ 的旧接口调用被截断隐藏；模型按行号修容易漏后段。扩容非阻塞 P1-28（hint 已泛化禁止），可在 P1-29 顺手做。
- **P1-29 PR #120（18:43Z 合并，merge commit `ea2186ba`；QA R165 PASS @`fcf5803`，master 由 `c50b6be` 前进到 `ea2186ba`）**：`fix(serve): P1-29 surface IFC static-scan defects on rc=0 + NO_BODY zero-geom`；CI `51408833476` unit SUCCESS，本机 ifcopenshell 0.9.0 全套回归 + P0-2 17/17；真样 T kit0 solution.py 复跑 rc=0 返回 2 条 `C_IFC_SCHEMA`（ifs_issues=587 + L99 静态扫描抽象类 `IfcRelDecomposes`）。范围仅：rc=0 静态扫描→`C_IFC_SCHEMA`、direct `model.ifc` probe 的 `C_IFC_NO_BODY` 去 geom>0 前提、hint 3 条结构事实。**注意**：`HC_IFC_RUN_PY` 路径的 `ifc_building_bodies` 计数被移除（避免 R162 fake 回归），solution.py 路径暂不报 NO_BODY，已登记 P1-30。
- **P1-30 PR #121（18:50Z 已开，open @`0d8c043`，base `ea2186b`）**：覆盖 (a) fatal bounce 最多 2 次 + snapshot digest(sha256+size) 变化 + 未触硬 cap + `left > FATAL_BOUNCE_MIN_SECONDS` 护栏；(b) `analyze_ifc` STEP lint（dup entity id/裸 `#`/缺 `;` 等）；(c) `/tmp/ple` 状态隔离 + wrap-up non-force；(d) solution.py 路径 NO_BODY 守卫补回。18:53Z CI unit FAIL（`tests/test_v4_rubric.py::test_convergence_wrap_up_gates` 旧顺序断言与新 `hc_conv_cap_check()` cap 先非 force bounce 冲突；R166 已定位），待 fixes 修后 QA 复核。
- **P1-30 待办（QA R164/R165 已拆分，PR #120 已合并，base=`ea2186ba`）**：① convergence fatal bounce 最多 2 次 + 交付物哈希变化/时间/硬 cap 护栏（不放宽 2.5M/12M/$45，不动 P1-28 hint）；② `analyze_ifc` duplicate entity id / 手写 STEP 语法 lint（裸 `#`、缺 `;`、Representation NULL），归 `C_IFC_BAD`；③ `/tmp/ple` 状态隔离（随机不可预测/root-only state dir）+ wrap-up non-force；④ `HC_IFC_RUN_PY` 用 `hasattr(f,"by_type")` 守卫补回 `ifc_building_bodies`，让 solution.py 路径也触发 `C_IFC_NO_BODY` zero-geom（并补 `_run_probe` 单测）。
- **P1-29 候选（不覆盖项；18:10Z 证据更新：S 三题全在 bounce 1/2 后立即触发 convergence 2.511M/2.519M/2.514M，convergence fatal bounce once 用尽后 3 条 fatal log-only + verifier skipped → 0，三例模型都实际响应并改写文件但仍留 fatal；QA R160 更坚定建议 P1-29 按 QA R159：fatal bounce 最多 2 次 + 交付物哈希变化 + 时间/硬 cap 护栏，不动 2.5M/12M/$45 阈值；并在 `analyze_ifc` 补 duplicate entity id / 手写 STEP 结构 lint 归 `C_IFC_BAD`。编号说明：若 lead 采纳 QA 方案，本节 IFC STEP 语法硬检另起编号 P1-30，以 lead 派单为准）**：在 `analyze_ifc` / `HC_IFC_RUN_PY` 静态体检增加：① 实体参数中的裸 `#` 占位符（`#22=IFCBUILDING(...,#,#,#21,...);` 共 29 处）与不以 `;` 结尾的实体行（L10–14 等）直接判 fatal `C_IFC_BAD`/`C_IFC_SCHEMA`，同轮报行号+实体类型；② Representation 为 `$`（NULL）时亦提示/硬检（Q kit0 7 gates no_body 根因）；③ 与 P1-27 已有的 GlobalId 22 字符、IFC4 抽象类/非法 kwargs 合并覆盖；④ 可选：对 `assign_unit(m)` 无 dict、别名 import 的启发式提示（低优先级，非阻塞）。

## 6. 给 lead / fixes 的结论（一句话）

- **最高杠杆的 harness 修复是 P0-1（M6 解析）+ P0-2（IFC 预检）+ P0-3（foundation JSON schema）+ P0-4（heat 跨格式引用）**：它们直接对应 batch A 6 个 checks 题中的 5 个 0 分根因，且全部可离线用 v3.8 fixture 回放验证。
- **任务级分数要过 0.60，所有 15 题都不能只修软项**：必须先把 `h=1`（全部硬检查族）与 objective（cost bound/feasibility）同时拿下；`data-hall-device-takeoff`、`seismic-diaphragm-shear` 是唯二「过完硬检查 + O′ 已达标即可稳过 0.60」的题，应作为最先冲线的两个样板。
- **batch N（13:50Z 终）**：`51319674548` @`5e8feefb`：data-center 0（P1-20 首轮仅报 NO_BUILDING，模型修出 IFCBUILDING 但含 `#37b` 非十进制实体号 → round2 C_IFC_UNIT → parse signal 11）；offset 0（round1 536B stub bounce→模型写 74KB 但 `ifcopenshell.api` 未 import，convergence ON 2.576M 同刻）；pre-app **.461538**（18/39；idx0 w10/idx1 w6/5×w1 失；n=2 mean .5256）；fire-solve **.930233**（120/129，41/43；judge regrade3；n=2 mean .8915）；mep-routing kit1 job failure 无 artifacts 需重派（已在 batch O kit1 重派 0.000）。
- **batch O（14:44Z 终，3/3 全 0.000）**：`51339504148` @`ea0d86fd`：data-center 0.000（5649 s；P1-21/22/23 均命中：round1 traceback→bounce、round2 C_IFC_GEOM→fatal bounce once、round3 `#79b` P1-23 log-only；终稿 9,614B 可解析，grader EXTRACTION_FAILED：Representation 指 #26 IfcIndexedPolyCurve 应为 #22 IfcProductDefinitionShape，ObjectPlacement `$`，GlobalId 非 22 字符；8 gate no_body）；mep-routing 0.000（1043 s；P1-22 命中；IfcCartesianPoint `coordinates` ValueError）；offset 0.000（1226 s；P1-22 命中；`relating_structure` TypeError）。
- **batch P（15:28Z 终，3/3）**：`51348240799` @`20567200`（P1-24 首战）：mep-routing 0.000（1143 s；65,416B 脚本；hint 触达，round2 `create_entity("IfcSIUnit", 0)` Dimensions DERIVED TypeError → fatal bounce once；round3 L191 `IfcProfileShapeAspect` 不存在于 IFC4 → ERR_EXEC，verifier skipped）；offset 0.000（943 s；ERR_NO_SUBMISSION 空 artifacts，137 步全在探 API/写 `/tmp/ple` helper，从未写 solution.py，job Run failure）；**pre-app 0.948718**（37/39，937 s；仅失 idx6 w1/idx13 w1；n=3 .589744/.461538/.948718，mean .666667、median .589744）。QA v22 @`366c0ab`：29/29 sum **5.2378**、mean **.1806**、≥.60 **2/29**、rubric 4.6752（缺 3.7248）、checks .5626（缺 8.4374）、gap **12.1622**。
- **batch Q（17:09Z 终，3/3 全 0.000）**：`51363056391` @`7e02f39f`（P1-25 首战）：mep-routing 0.000（1439 s；round2 `ifcopenshell.util.element.add_project` AttributeError → fatal bounce once；round3 L117 `IfcFurniture(..., ObjectTypeEnum='Rack')` ValueError）；offset 0.000（1490 s；L119 int 列表 Coordinates TypeError + `IfcAxis2Placement3D.Point` / 抽象 `IfcElement`）；data-center 0.000（7370 s；8,557B model.ifc 含 29 处裸 `#` 占位符及多行缺 `;`，Representation NULL，EXTRACTION_FAILED 7 gates no_body；非 Q 的 kit0 已回填）。
- **batch S（3/3 全 0）**：`51386103493` @`cfbe2445`（P1-27）：mep-routing 0.000（1522 s，33,364B；L85 `ifcopenshell.api.unit` 未 import + `LengthUnit/AngleUnit` 非法 kwargs，另多处旧 `api.run("root.createIfc*")`；P1-28 覆盖此根因，batch T 验证）；offset 0.000（1677 s，23,781B；L92–96 `IfcRelAggregates` 非法 kwargs；硬检 step 154 已报 L94/95/96 + L295，模型 161 步停下未重写，非 harness 缺检）；data-center 0.000（4211 s；8,151B 手写 STEP 无 ENDSEC/重复 #13 #128/12 非法 GUID；bounce 1/2 后 convergence fatal bounce once 用尽，verifier skipped）。
- **batch R/T（18:45Z 终态）**：R `51385366108` @`cfbe2445` **5/5 完成**：fill **1.000000**（108/108，+.6944）、shoring **0.532787**（+.1148）、footing **0.274194**（0）、solar-supp **0.194805**（−.1169）、permission **0.022727**（−.2955，结论反转 MAY）；5 题均分 **0.4049** vs 旧 .3255（+.0794），净 +.39686，但 2 题结论方向反；T `51395850011` @`c50b6be` **2/2 完成 mean 0.0000**：kit0 mep-routing 0.000（P1-28 API 层生效但 587 schema issues + fatal bounce 用尽 + CANDIDATE_BROKE_GRADER）、kit1 offset 0.000（3595 s，IfcRelAggregates 非法 kwargs + missing root imports，fatal bounce 用尽后 rc=1）。QA 记分板 **v24 @`c0b7085`**：29/29 sum **5.6347** / mean **0.1943** / ≥0.60 **3/29**；rubric 14 sum **5.0721** 缺 **3.3279**；checks 15 sum **0.5626** 缺 **8.4374**；总缺口 **11.7653**。下一轮 U 名单见 §5.19。
- **batch M（11:20Z 更正）**：2 题均 0.000；kit0 routing 为 ERR_NO_SUBMISSION/空 artifacts（未替换 solution.py stub），kit1 offset 实际已替换 solution.py 但 L131 `STRUCT_GRID_SIZE` 未定义（ERR_EXEC）；P1-19 `C_SOLUTION_CRASH` 首轮 bounce + convergence round2 log-only 按设计工作。
- **batch K/L（QA v19 确认）**：K 高分池复现失败——les-mesh .280（4/14，index 7.5 vs 29.9、band 答反）、fire-solve .853（36/43）、pre-app .590（7/14，w10 提前确认 0.8 MW + 交 PDF 非 docx）；L data-center 仍 0，但 P1-18 实战触发 `C_IFC_BAD` fatal bounce（含 convergence once），模型只改首行 header、尾标 `END-ISO-10302-21`/`$.,`/缺 ENDSEC 未修且 235k tokens 耗尽；29/29 sum **4.8013**、mean **0.1656**、≥0.60 **1/29**、gap **12.5987**。
- **`trials` 语义（11:20Z 核查）**：`--trials` 是不同任务并发度不是同题重复；`--tasks` 去重、`results` 按 task_id 单值；高分池 3-trial 需 **3 次独立 dispatch**（shards=5、trials=1、attempts=1、commit_artifacts=false）后按题汇总 mean/median/range/通过率；详见 §5.13。

### 5.21 P1-30 PR #121 复核与 batch U 方案（19:11Z）

- **PR #121（P1-30）head `0e0616d2`（CI `51413953074` unit SUCCESS，base `ea2186ba`）**：
  - (a) fatal bounce ×2 + snapshot digest：通过（`HC_FATAL_BOUNCE_MAX=2`；`analyze_file` 新增 `sha256`；digest 对 `(name,sha256,size)` 排序哈希；第 2 次要求 digest 变化且非 hard cap/hard_conv 且 left > FATAL_BOUNCE_MIN_SECONDS；首次日志 `(once)`、第二次 `(2/2)`、第 3 次 log-only；`hc_conv_cap_check()` cap non-force；主循环 bounce 后 `conv_rounds=cap-1` 并 continue）。
  - (b) `analyze_ifc` STEP lint：通过（重复实体号 / 缺 `;` / 裸 `#` → `C_IFC_BAD`）。
  - (d) `HC_IFC_RUN_PY` `ifc_building_bodies`：通过（`callable(getattr(f,"by_type",None))` 守卫兼容 R162 fake；真 ifcopenshell 下统计 building Representation 非空数，solution.py 路径可报 `C_IFC_NO_BODY`）。
  - (c) `STATE_DIR`：随机 `/tmp/ple-<16hex>` 已实现，但**非真隔离**——`serve.py:6615` `state_line()` 把 `direct_answers.md at <STATE_DIR>/...` 写进模型可见消息，DA_FIX/audit prompt 也注入路径，且 `/tmp` 可列目录、目录无 0700；当前只回读 DA 与 hc_run_script `.out.json`，暂无直接绕过，建议 P1-31/后续把敏感 state 与暴露 DA 文件分离。
  - **wrap_up_gates R168 修复复核**：`ran_nonforce` 守卫生效；`count=2` 时 `hc_gate(force=True)` 调用并记录 `v4 hc: convergence mode - 1 defect(s) logged (no bounce)`；`left=10s` 也走 force gate；`count=0` 时 non-force bounce `(once) round 2/2 [1/2]`。本地 `test_fixes_p1_30_bounce2_lint_state.py` ok。
- **batch U 方案（待 QA PASS + 合并后 lead 派发；批次号 U）**：5 tasks / 5 shards / max_tasks_per_job=1 / trials=1 / attempts=1 / commit_artifacts=false / command=eval；**必须 `--ref master -f target_branch=master`**（`stage2-artifacts` 仍停在 12-19 的 `164c3be`，默认 target_branch 会跑旧 harness）：
  - kit0 `data-hall-mep-routing`（P1-29+P1-30 IFC 验证；目标不再 `CANDIDATE_BROKE_GRADER`、第 2 次 bounce 命中 `C_IFC_SCHEMA`/`NO_BODY` 后可修，目标 ≥0.60）
  - kit1 `data-hall-mep-routing-offset`（同上；`IfcRelAggregates` kwargs / missing root import）
  - kit2 `shoring-design-verification`（.532787，距 .60 仅 .0672）
  - kit3 `les-mesh-resolution`（.280488，历史 B 1.000 方差大）
  - kit4 `solar-witness-test-package`（.223881）
  - 备选 `emergency-spillway-check`（.216216）
  - 预期：最多多 1 次 fatal bounce，T 样本 convergence 触发 ~2.53M prompt tokens、单题 30–60 min → 预计 +0.2–0.6M tokens / +10–20 min，仍远低于 12M/$45；产物 `ple-logs-<run>` + `ple-artifacts-<run>-s0..4`。

### 5.22 PR #121 合并、batch U 派发（19:15Z）

- **PR #121（P1-30）**：QA R169 PASS（`2a0f3f0e`，CI run `51415154385` unit SUCCESS，19:13:40Z），19:14:28Z 合并，merge commit **`ca12a6f3`**（master 由 `ea2186ba` 前进；含 P1-29 + P1-30）。
- **batch U**：run **`51416281946`**（19:14:41Z 创建，head `ca12a6f3`，ref master / target_branch=master，shards=5 / max_tasks_per_job=1 / trials=1 / attempts=1 / commit_artifacts=false）。映射：kit0/shard0 `data-hall-mep-routing`；kit1/shard1 `data-hall-mep-routing-offset`；kit2/shard2 `shoring-design-verification`；kit3/shard3 `les-mesh-resolution`；kit4/shard4 `solar-witness-test-package`。
- 重点观察：mep/offset 是否出现第 2 次 fatal bounce、STEP lint `C_IFC_BAD`、`ifs_issues=0`/rc=0；shoring 是否越过 .60；产物 `ple-logs-51416281946` / `ple-artifacts-51416281946-s*`。QA v25 @`9bd6bd2` 元信息基线更新为 `ea2186ba`（分数不变）。

- **更正（19:19Z）**：旧 U run `51416281946` 派发时漏传 `upstream_url`（默认空），kit2/kit0 在 `Start in-job model proxy` 立即失败，lead 已取消并重派 **batch U2 run `51417078227`**（head `ca12a6f`，补 `upstream_url=https://integrate.api.nvidia.com/v1`、`upstream_model=nvidia/nemotron-3.5-lightning-30b-a3b`、`model_alias=gemini-4-neon`，同 5 题 5 shards；19:18:44–56Z 起跑）。**只认 `51417078227`，旧 U 不计分/不入记分板。** job：kit0 `158875800125`（data-hall-mep-routing）、kit1 `158875800035`（offset）、kit2 `158875799437`（shoring）、kit3 `158875800369`（les-mesh）、kit4 `158875800034`（solar-witness）。

### 5.23 batch U2 `51417078227` kit0/kit1 回收（19:53Z，@`ca12a6f` P1-30 首战）

- **kit0 `data-hall-mep-routing` = 0.000 (`ERR_EXEC`)**：19:25:12→19:48:26Z（23.2 min），181 步/179 req，5,287,758 in（cache 4,939,968）/78,799 out；终稿 28,837 B。grader `solution.py` L770→`build_model` L256 崩 `ValueError: IfcLocalPlacement doesn't have attributes: PlacementRef`（应 `PlacementRelTo`/`RelativePlacement`），0.4 s。硬检：`bounce 1/2 (C_MISSING_FILE,C_IFC_NO_OUTPUT)`（尚未写 solution.py）→ convergence ON 2,510,213 → fatal bounce `(once)` [1/2] → fatal bounce `(2/2)` [2/2] → digest 未变跳过 → log-only `C_SOLUTION_CRASH` → verifier skipped。`HC_IFC_RUN_PY` 已报 `bad_ifc_kwargs [[259,"IfcLocalPlacement","PlacementRef",["PlacementRelTo","RelativePlacement"]], [281,"IfcPropertySingleValue","GlobalId",...]]`、`bad_ifc_classes [[433,"IfcDistributionPortElement"]]`；模型未改完。结束：末步仅输出 `... Let me rewrite:` 无 tool_call → `done after 179 request(s)`。
- **kit1 `data-hall-mep-routing-offset` = 0.000 (`ERR_EXEC`)**：19:25:22→19:48:50Z（23.5 min），138 步/136 req，6,977,348 in（cache 6,395,136）/89,664 out；终稿 56,454 B。grader `solution.py` L1479→`main` L1386→`create_structural_grid` L175 `ifcopenshell.api.root.create_entity(ifc_class='IfcAxis2Placement3D', location=..., axis=..., ref_direction=...)` 非法 kwargs `TypeError`，0.6 s。硬检：`bounce 1/2 (C_SOLUTION_CRASH)`（L1518 SyntaxError）→ convergence ON 2,526,934 → fatal bounce `(once)` [1/2] → fatal bounce `(2/2)` [2/2] → digest 未变跳过 → log-only `C_SOLUTION_CRASH` → verifier skipped。结束：末步仅输出 `Now I understand the API. Let me rewrite ...:` 无 tool_call → `done after 136 request(s)`。
- **结论**：P1-30 fatal bounce ×2 + digest 护栏两题均按设计触发；无 STEP lint `C_IFC_BAD`（脚本未成功产出 model.ifc）、无 `CANDIDATE_BROKE_GRADER`。**P1-31 候选**：①convergence 结束时若最后 hardcheck 仍为 fatal `C_SOLUTION_CRASH`，对无 tool_call 的短文本不立即 finish，追加 1–2 次有界 nudge 或要求显式 final tool；`done` 行记录 `finish_reason`；②将 `bad_ifc_kwargs` 前 3 条摘要写入 `C_SOLUTION_CRASH` hint。两题旧分 0，29 题总分不变。

### 5.24 batch U2 kit3 `les-mesh-resolution` 回收（19:58Z，@`ca12a6f`）

- **0.109756（9/82）**，旧 K .280488 / B 1.000 → −0.170732；job `158875800369`（19:18:56 起，agent 19:38:09→19:51:50Z，821 s / 124 req）；tokens in 1,540,821（cache 1,336,896）/out 53,244；logs `17701423049`，artifacts `17701621425`；candidate 19,075 chars。
- **rubric 14 条仅过 3**：#6 w1、#8 w7（peer-review resolution-basis 仍 open）、#10 w1；失 #0 w7（cell edge 0.5 m 应 0.125 m）、#1 w1（D*=3.76 应 3.74）、#2 w7（7.5 落 5–10 band 却写 IS met，应 not met）、#3 w9（写两 criterion 任一满足，应 TKE alone）、#4/#11 w8×2（写需 Marguerite decision/ruling，应无需 escalation/ruling）、#5 w8、#7 w6、#9 w8、#12 w8、#13 w3（index 7.5 应 29.9）。
- **harness**：v4 audit round1 PASS；M6/M4 无缺陷；M3 首轮 bounce 1/2 `DP_NO_CHANGE`（A11 缺 what would change conclusion）→补写后 `warning only` → verifier PASS round 1/2；deliverable nudge #1/#2 + `final answer self-check nudge (once)`（P1-12）均触发，candidate 变长但关键数值/方向未拉正。**模型侧实质答错，非 harness 缺口**；同型数值错在 K/U2 连续出现（3.76/7.5）。

### 5.25 PR #122（P1-31 @`3852c6f`）复核（20:08Z）

- **背景**：batch U2 kit0/kit1 暴露出软 convergence 30 轮 cap 后末步 `Let me rewrite:`/`Now I understand ... Let me rewrite:` 无 tool_call 被 serve 当 final；offset 的 `root.create_entity(..., location=...)` 未被 P1-28 lint 覆盖。
- **改动**：① `incomplete_final_candidate` + `nudge_incomplete_final`（`INCOMPLETE_FINAL_NUDGES=2`，≤2000 字、末行冒号+第一人称动作 cue；低时间不触发；插在 return/final_selfcheck 之前）；② `cap_fatal_repair()`：仅 soft convergence（`conv_hard_trigger==''`）、`conv_cap>0`、`hc_last.defects` 含 `HC_FATAL_CODES:` 前缀、时间 > `FATAL_BOUNCE_MIN_SECONDS` 时触发；`_cap_repair_done` 每 run 仅 1 次，`conv_rounds=cap-1`、`hc_last_round=None`、发 `hc_fix_prompt(...,HC_ROUNDS,HC_ROUNDS)`+“ONE last tool-enabled repair round”；hard cap/cost/低时间/非 fatal 不触发；位于 `wrap_up_gates(allow_fatal_bounce=True)` 返回 False 后、`finish()` 前；③ `_scan_bad_ifc_api` 对带 `ifc_class` 的 `create_entity` 检查 kwargs（仅允许 `ifc_class/predefined_type/name`，其余 `root_create_entity_kwarg`），`HC_IFC_API_HINT` 补 `location/axis/ref_direction` 说明。
- **验证**：head `3852c6f` CI unit SUCCESS（base `ca12a6f`，`mergeable`）；本机 `tests/test_fixes_p1_31_incomplete_final_root_kwargs.py` → ok、`tests/test_fixes_p1_30_bounce2_lint_state.py` → ok；已核 `hc_last` 结构（`hc_gate` L8832）与 `hc_fix_prompt` 签名。非阻塞小注：`INCOMPLETE_FINAL_NUDGES` 非整数 env 会 import 抛错；nudge 全局不限 convergence（最多 2 次）。**worker 建议 PASS**（#4 `8006991326`）。

### 5.26 batch U2 kit2 `shoring-design-verification` 回收（20:16Z，@`ca12a6f`）

- **0.237705（29/122）**，旧 batch R .532787 → −0.295082；job `158875799437`，1377 s / 186 req；tokens in 5,855,278（cache 5,381,376）/out 109,949；logs `17703990055` / artifacts `17703770002`；candidate 50,152 chars。过 8 条：idx4 w8、idx6 w7、idx10 w3、idx11 w5、idx23 w2、idx24 w2、idx27 w1、idx28 w1。
- **模型侧方向翻转**：#0 w10 把 R2.3 写成 adequate/carry forward（应 cannot carry forward）；#1 w9 24 ft 应 ~8.5 ft；#2 w9 full hydrostatic（应无自由水面）；#3 w8 250 psf acting（应不是）；#5 w7 未说 30.5 ft cannot be driven；#7 w6 继续 carry forward R2.4–R2.7；#8/#9 w5×2 缺临时支撑/opening；#12 w4 缺 not evaluated by any party；#13–#20/#25/#26/#29 各项 w2–w3 缺判据原句；#21/#22 w2×2 处置写 `VERIFIED WITH COMMENT`/`Closed-w-Comment`（应 `not verified`/`Open`）。
- **harness**：audit round1 FAIL unverified=['R2']→patch 2/2；hc PASS round 0/2；convergence ON 2,709,317；audit skipped；verifier round1 FAIL（KGI-FO-2026-0526→0528）→round2 PASS；done after 186 req。无 bounce/fatal 异常；纯模型内容与方向错误。

### 5.27 batch X `51501475439`（@`49390af` P1-33）kit0/kit1 归因 + P1-34 PR #125（04:50Z）

- **batch X 终态**：kit0 `data-hall-mep-routing` 0.000（`ERR_EXEC`；1582 s / 172 req；tokens in 7,045,323（cache 6,561,984）/out 87,942；终稿 17,375 B）；kit1 `data-hall-mep-routing-offset` 0.000（`ERR_EXEC`；1472 s / 180 req；tokens in 6,496,261（cache 6,014,976）/out 76,144；终稿 46,330 B）。
- **kit0**：cycle1 `bounce 1/2 C_SOLUTION_CRASH`→convergence ON 2,558,740→fatal bounce (once) [1/2]→(2/2) [2/2]→convergence log-only→cap repair cycle1/2；cycle1 6 个模型 turn = bash×5（3 独立 API 探测 + 写整份 solution + 跑脚本）+ edit_file×1；结束 rc=0 但 `C_IFC_SCHEMA,C_IFC_NO_BODY`；cycle2/2 6 turn = edit_file（L105–106 改出 `PlacementRelTo="$"`）＋bash×5（跑崩、试新赋值、再跑、再试、最后读 IFC 诊断）；第 6 轮结果返回后直接 wrap-up/finish，无第 7 轮修复。grader：`TypeError: attribute 'PlacementRelTo' for entity 'IFC4.IfcLocalPlacement' is expecting value of type 'ENTITY INSTANCE', got 'str'`；另 L135/169/208/234/266 均 `PlacementRelTo=project`（IfcProject）。
- **kit1**：cycle1/2 6 turn 全是 bash 独立 API 探测（solution.py 一行未改，rc=1 原样结束）；cycle2/2 6 turn = `cat > solution.py` 整份重写 46,330 B + 跑崩 + 4 个诊断/grep；第 6 轮 grep 刚定位问题即 finish。终稿 L113 在 `create_ifc_model()` 内 `import ifcopenshell.guid` → L95 `UnboundLocalError: cannot access local variable 'ifcopenshell'`。
- **归因**：6 个 repair tool turns 未被 harness 检查工具消耗（harness hc_probe/hc_ifc_run/contract 是 cycle 到点后自动调用，不计数）；问题是：①模型把 4–6 轮花在 standalone API 探测/整份重写（HC_IFC_API_HINT 无 copyable 模板）；②cycle 2/2 第 6 个 tool result 后无 closing assistant turn（死端，两题第 6 轮均为诊断）；③静态 lint 未检 `PlacementRelTo` 值类型/IfcProject 变量。
- **PR #125（P1-34，base `49390af`，head `93822113`，CI unit queued）**：`CAP_FATAL_REPAIR_CLOSING_TURNS=1`（每 cycle 6 tool + 1 closing；`conv_rounds=cap-TURNS-CLOSING`）；repair prompt 禁止 standalone `python3 <<` 探测/整份重写，固定 edit→run→read→patch；`HC_IFC_COPYABLE_TEMPLATES` 置顶（IfcLocalPlacement PlacementRelTo=None|parent.ObjectPlacement、IfcExtrudedAreaSolid SweptArea/Position/ExtrudedDirection/Depth、IfcRectangleProfileDef、ShapeRep+ProductDefinitionShape；imports 必须顶层）；`_scan_bad_ifc_api` 新增 `placement_rel_to_literal`/`placement_rel_to_not_placement`；用 kit0 终稿实测命中 6 处（L106,135,169,208,234,266）。本地测试 p1_22/24/28/29/30/31/34 + v4 rubric/hardchecks 全过。
- **下一批建议**：PR #125 合并后立即 2 题复测 mep + offset；验收：closing turn 使用、cycle1 直接用模板、`placement_rel_to_*` 在 rc!=0 前静态报出。
