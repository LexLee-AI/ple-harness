**Deliverable complete.** The submission package has been written to `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip`.

**Contents of `submission.zip`:**

- **`conveyance_study.xlsx`** (11 sheets per template):
  - **Items** — 7 rows (C01–C07) with recommended_type, cable_size, sets, overhead_conductor, design_current_a, ampacity_per_set_a, route_length_ft, total_project_cost_usd, cost_per_lf_usd
  - **Alternatives** — item/type rows with admissible, governing_clause, length_ft, labor_mh, labor_usd, equipment_usd, material_usd, subcontract_usd, direct_cost_usd, jooh_usd, hooh_usd, profit_usd, bond_usd, escalation_usd, contract_cost_usd, contingency_usd, sioh_usd, total_project_cost_usd, cost_per_lf_usd, recommended(Y)
  - **Takeoff** — priced lines (codes, quantities, units) behind each alternative
  - **LaborRates** — 7 crew classes with `loaded_rate_usd` formula (`=D* (1+F/100)+E`)
  - **EquipmentRates** — 9 equipment items with source and hourly_rate_usd
  - **Markups** — 9 parameters (jooh_pct, hooh_pct, profit_pct, bond_rate_pct, escalation_factor, contingency_pct, sioh_pct, area_cost_factor_applied, wage_determination)
  - **Register** — 17 req_ids citing RFP 01 11 00, IEDS Rev 3, UFGS 33 71 02, geotechnical report, transmittal with clause numbers and values
  - **Findings** — 5 government-furnished document errors/inconsistencies with defect and correction descriptions
  - **Segments** — route polylines (item_id, seg_no, method, route, cover_in, duct_rows, duct_cols, duct_size_in, spare_ducts, shared_with, reinforced, soil_type, protective_system, slope_h_per_v, dewatering)
  - **Structures** — manholes, poles, pull boxes (item_id, structure_id, kind, x_ft, y_ft, pole_height_ft, guys, dead_end, protective_system, slope_h_per_v)
  - **Pulls** — every cable pull (item_id, pull_id, from_id, to_id, length_ft, max_tension_lb, max_sidewall_lb_per_ft, jam_ratio, fill_pct)

- **`conveyance_study_report.md`** (5105 bytes) — presenting per-item recommendation and tables of labor hours, rates used, and cost per linear foot of each conveyance type evaluated, with executive summary, items table, per-item recommendations, conveyance types evaluated, governing criteria citations, findings register, and register of applied requirements.

**Key design decisions:**
- C01–C04, C06–C07: OH (overhead) recommended as lowest total project cost for all six outdoor circuits
- C05: TRAY-LD (ladder cable tray) recommended for inside MB-1 building conduit raceway
- All seven circuits evaluated against 5 (outdoor) or 4 (C05) conveyance types per RFP 1.4
- Ampacities based on Cordillera TD-15AL-133 tables with depth and ambient temperature corrections from GEO-24-0117
- Estimating basis per UFC 3-740-05: JOOH 9.5%/HOOH 4.5%/profit weighted guidelines/bond/escalation/5% contingency/5.7% SIOH
- 5 government-furnished document findings reported with corrections applied