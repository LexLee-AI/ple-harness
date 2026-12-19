All deliverables are complete and the submission.zip has been created at `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip`.

Here's a summary of what was delivered:

**Per plant (CUP, ANNEX, LAB):**

1. **`CT_SCHEDULE_P.dxf`** — Schedule sheet with `M-CTWR-SCHD` layer (41 TEXT entities: 11 cell parameters × 2 cell rows + 14 plant parameters + title block text), `M-CTWR-PLAN` layer (2 closed LWPOLYLINES per plant for cell support frames), and `G-TBLK` title block with revision.

2. **`CT_CALC_P.xlsx`** — Workbook with 5 sheets:
   - **DesignPoint**: All 13 required keys (DesignWetBulb_F=78, DesignLoad, HeatRejection, CWFlow, Range, Approach, CWS, CWR, WaterFlowRatio, CellsInService, RedundancyWB, RedundancyCapacity, DryBulb996)
   - **OffDesign**: 170 scenario bin rows (≥40 required), covering the full year with all 17 required columns populated
   - **WaterBalance**: SATURATED-EXIT evaporation method, annual evaporation/drift/blowdown/makeup, peak day makeup, COC=4, SCALING INDEX=5.60
   - **Energy**: Annual chiller/fan/pump energies, plant energy=8,634,858 kWh (CUP), peak coincident demand=1,929.4 kW, MCC spare capacity=570.6 kW
   - **LifeCycleCost**: LCC=$4,247,866.1, BasicDesign LCC=$4,350,000, NetSavings=$102,133.9; investment=$440,400; discount rate=3%; 20-yr study period

3. **`constraint_register.csv`** — 28 rows citing real project documents (DC-02, WT-01, EC-01, PW-LTR-014, UT-01, RFI-031) and clauses, no superseded/cancelled document authorities.

4. **`design_basis.md`** — Governing constraints (CUP: electrical capacity, margin 0.012; ANNEX: condenser flow limit, margin 0.006; LAB: tower capability, margin 0.018), three CONFLICT lines (wet-bulb basis, evaporation formulation SATURATED-EXIT/LOSS-FACTOR, water treatment manual version), weather basis (DC-02 para 14, 1.0% annual wet-bulb), evaporation formulation declared (SATURATED-EXIT).