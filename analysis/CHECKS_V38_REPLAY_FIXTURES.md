# v3.8 提交回放样例（供 fixes 写 fixture 单测 / worker 复核用）

- 回放根目录（本 VM 共享可读）：
  `/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/`
- 所有 job 路径格式：`<xId>/ple/runs/<run>/attempt1/jobs/dev/<task>__<id>/`
- 下面只列 **batch A 6 个 checks 题** 的 v3.8 失败 fixture（对应 `analysis/CHECKS_60_GAP_ANALYSIS.md` §2 / §4 P0）。

## 1. `data-center-site-model`

- 空提交 job：`17269206826/ple/runs/lex-ple-harness-20261218-191123/attempt1/jobs/dev/data-center-site-model__cKLep3K/`
  - `deliverables/capture.json`（99 B，`files={}`）+ `deliverables/final_message.md`
  - 期望 defect：`C_IFC_NO_FILE` / `C_IFC_NO_BUILDING`
- 有文件但单位失败 job：`17278981950/ple/runs/lex-ple-harness-20261218-215811/attempt1/jobs/dev/data-center-site-model__6bhUDHA/`
  - `deliverables/files/app/files/frontier__DCBim__p6_002/submission/model.ifc`（8495 B）
  - 关键行：
    - 第 8 行：`#1=IFCPROJECT('dcbim_p6_002',$,'dcbim_p6_002',$,$,$,$,);` → 只有 8 个参数，缺第 9 个 `UnitsInContext` 指向 `#5`
    - 第 9 行：`#2=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);`（存在但未挂到 IfcProject）
    - 第 10 行：`#3=IFCSIUNIT(*,.AREAUNIT.,$.SQUARE_METRE.);` → `$` 与 `.SQUARE_METRE.` 之间缺逗号
    - 第 11 行：`#4=IFCSIUNIT(*,.VOLUMEUNIT.,$.CUBIC_METRE.);` → 同上
    - 第 12 行：`#5=IFCUNITASSIGNMENT((#3,#4,#2));`
  - 期望 defect：`C_IFC_UNIT_LINK`（IfcProject 缺 UnitsInContext）或 `C_IFC_UNIT_SYNTAX`（IFCSIUNIT 粘连 token）。
  - 注意：模型有 7 个 `IFCBUILDING`（第 65–71 行），所以 **只查 `IFCBUILDING(` 不存在/≥2 无法抓到此 job**；必须查单位链接/语法。

## 2. `data-hall-mep-routing`

- schema 失败 job：`17257633152/ple/runs/lex-ple-harness-20261218-132957/attempt1/jobs/dev/data-hall-mep-routing__CbwpdWa/`
  - `deliverables/files/app/files/dc_model__hall_seed000_d000__mep_routing/output/solution.py`（21,174 B）
  - `verifier/artifacts.json`：`gate_0.passed=false`，204 EXPRESS violations；首条 `With attribute ObjectPlacement?: <entity IfcObjectPlacement> Value: #1796=IfcAxis2Placement3D(...) Not valid`。
  - 期望 defect：`C_IFC_SCHEMA`（count=204，first 含 `IfcAxis2Placement3D`/`IfcObjectPlacement`）。
- 无输出 job：`17268957110/ple/runs/lex-ple-harness-20261218-191354/attempt1/jobs/dev/data-hall-mep-routing__ZHHJxid/`
  - `deliverables/files/app/files/dc_model__hall_seed000_d000__mep_routing/output/solution.py`（14,712 B）
  - `verifier/metrics.json`：`exec_status=ERR_NO_OUTPUT`，`reason="script wrote no file at the output path"`。
  - 期望 defect：`C_IFC_NO_OUTPUT`（probe 执行时 argv 指定的输出路径不存在）。

## 3. `data-hall-mep-routing-offset`

- job：`17251745492/ple/runs/lex-ple-harness-20261218-150502/attempt1/jobs/dev/data-hall-mep-routing-offset__bA7N5mx/`
  - `deliverables/files/app/files/dc_model__hall_seed005_d100__mep_routing/output/solution.py`（13,344 B）
  - `verifier/artifacts.json`：`gate_0` `passed=false, status=ERR_VALIDATE, reason='672 schema/EXPRESS violations, first: Attribute not optional'`；`errors` 前 20 条混合 `Attribute not optional` 与 `Entity IfcElement is abstract`。
  - 期望 defect：`C_IFC_SCHEMA`（count=672，aggregate 含 `Attribute not optional` 与 `Entity IfcElement is abstract`）。

## 4. `foundation-strategy`

- job：`17254188420/ple/runs/lex-ple-harness-20261218-151450/attempt1/jobs/dev/foundation-strategy__wotaALH/`
- `verifier/submission/submission.zip`（46,520 B；与 `deliverables/files/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip` 同内容）
  - 顶层成员：`foundation_geometry.json`（26,830 B）、`ground_improvement_plan.json`（1,224 B）、`foundation_schedule.xlsx`、`foundation_feasibility_matrix.md`、`constraint_register.xlsx`、`design_basis.md`（以及 `filesystem/.../output/` 下副本）。
- `foundation_geometry.json` 结构：
  - `pads` 是 object（如 `PAD_P1`），每个 pad 的 `pads[pad].foundations` 是 object（如 `F1`）。
  - foundation 键实测：`B`, `L`, `th`, `bd`, `bs`, `ft`, ... 数值为 105/105/48 等；
  - **grader note**：`missing or non-numeric B_in / L_in / thickness_in on one or more foundations`；`parseable_rate=0.0`，32/32 family 全 0。
- 期望 defect：`C_MISSING_JSON_KEY`（foundation 缺 `B_in`/`L_in`/`thickness_in`，发现别名 `B/L/th`），且 `design_basis.md` fenced JSON 检查可一并回放。

## 5. `heat-rejection-life-cycle-cost`

- job：`17278981950/ple/runs/lex-ple-harness-20261218-215811/attempt1/jobs/dev/heat-rejection-life-cycle-cost__mUd4Jjr/`
- `deliverables/files/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip`（69,267 B）
  - 成员：`CT_SCHEDULE_{CUP,ANNEX,LAB}.dxf`、`CT_CALC_{CUP,ANNEX,LAB}.xlsx`、`constraint_register.csv`、`design_basis.md`。
- DXF 关键行（三个文件一致）：
  - `CT_SCHEDULE_ANNEX.dxf:2122: CT-1 MODEL CTX-250`
  - `CT_SCHEDULE_ANNEX.dxf:2452: CT-2 MODEL CTX-250`
  - `CT_SCHEDULE_CUP.dxf:2122/2452`、`CT_SCHEDULE_LAB.dxf:2122/2452` 同样。
- `CT_CALC_*.xlsx` 的 sheet 名：`DesignPoint, OffDesign, WaterBalance, Energy, LifeCycleCost`（未见 catalogue 模型名；所以"submitted catalogue"应来自任务数据室的塔样本/允许模型列表，需 M5 在可拿到数据室/允许列表的上下文比对，或至少先报 `T_REF` 待确认）。
- 期望 defect：`T_REF: MODEL 'CTX-250' not in catalogue`（若允许列表不可得，先发 `C_UNVERIFIED_REF`/warning，不要静默通过）；M4 CSV register 应报 9 个 missing hard rows。

## 6. `wind-diaphragm-shear`

- job：`17251431662/ple/runs/lex-ple-harness-20261218-162012/attempt1/jobs/dev/wind-diaphragm-shear__bdgnJeQ/`
- `deliverables/files/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip`（68,415 B）
  - 成员：`lateral_schedule.xlsx`、`diaphragm_plan.dxf`、`constraint_register.xlsx`、`calculations.pdf`、`design_basis.md`。
- `verifier/client_metrics.json` 关键值：`installed_cost=Infinity`（`cost_parts.deck=Infinity`，chord/embed/tiedown=0）；`max_deflection_in=146038.09`；`max_unit_shear_plf=358.29`；7/7 scenarios `p=0.0`；每场景 35 family fail；register 38 行（matched 18、wrong 20、precision 0.4737<0.60 → voided）。
- 期望 defect：`T_NONFINITE`（deck cost Infinity）+ `T_RANGE`（deflection 越界）；M4 应报 precision 0.474 < 0.60 / voided（回放时核对 M4 计算口径）。

## 7. 回放使用方式（给 fixes）

1. 把这些绝对路径当只读 fixture（不要修改 sweep_logs）。
2. 单测可直接 `zipfile.ZipFile(...).read('foundation_geometry.json')` / `read('CT_SCHEDULE_ANNEX.dxf')` / 从 IFC 文本读取，不必把二进制提交进仓库；如需小型 fixture，可截取：
   - data-center：`model.ifc` 第 8–12 行 + 65–71 行；
   - heat：DXF 第 2122/2452 行；
   - foundation：`foundation_geometry.json` 中任一 pad/foundation 节点（含 `B/L/th` 键）；
   - wind：从 `lateral_schedule.xlsx` 读出对应 cost 表的 Infinity/异常数值（或直接用 `client_metrics.json` 断言阈值函数）。
3. 期望结果以本文各条 `期望 defect` 为准；回放必须证明「修复前 0 defect → 修复后命中具体 code」。