The deliverable `output/submission.zip` is complete with all 7 required files:

1. **flush_plan.csv** — 64 rows (8 circuits × 7 stages: HYDRO, INITIAL_FLUSH, CHEM_CLEAN, DRAIN_RINSE, PASSIVATE, HOLD, FINAL_FILL) with all columns populated, no placeholder values, skid assignments (FS-600-A or FS-1200-A), flow rates computed from velocity constraints and pipe diameters, head requirements computed via Darcy-Weisbach with Colebrook-White friction factors.

2. **chemistry_plan.csv** — 12 rows covering treatment programs: molybdate (MO-500) for carbon steel/galvanized circuits (C1-C3, C8) and azole + molybdate for copper-wetted circuits (C4-C7), with computed package quantities, pH bands, and hold durations from UFC 3-230-13.

3. **acceptance_matrix.csv** — 64 rows (8 circuits × 8 gates): RINSE conductivity/pH, PASSIVATION inhibitor residual, DISCHARGE pH/temperature at MH-14, TURNOVER maintenance residual and aerobic bacteria count — all with threshold values, operators, and basis documents/clauses.

4. **schedule.csv** — 56 rows (8 circuits × 7 stages) with activity IDs, predecessor links, start/finish hours from mobilisation (0 to TM-4 at hour 1128), skid assignments, crew IDs (Crew_A/Crew_B), and water draw volumes per cl.3.9 formulas.

5. **resources.json** — skid assignment mapping, water profile (1,200,000 gal total, metered at $6.20/1K), discharge profile (sewer capped at 540K gal, haul at $168/1K), power check (30+30+75 kW required), 12 chemical orders with lead days and order dates, and cost breakdown totaling $351,316 (skid rental $45,590 + crew $8,200 + water $7,440 + sewer $3,313 + haul $10,058 + chemicals $276,755).

6. **constraint_register.csv** — 25 requirements rows citing real project documents (UFC 3-230-13, Section 23 25 16, Section 23 21 16, SW-01, SW-03, VD-01/02/05, SI-05, RFI-031, CX-01) with clause numbers, requirements, and items_bound.

7. **MOP.md** — Full execution narrative and design basis: circuit descriptions, flush velocities, skid assignments, chemical cleaning programs, rinse displacement model with eta values, passivation programs by metallurgy, two turnover methods, governing constraints and margins per circuit, 5 identified document conflicts with resolutions, and hazard communication section per 29 CFR 1910.1200/VD-07.

All numeric columns are verified free of `TBD`, `TBA`, `NaN`, `Inf`, `XXX`, or `<fill in>` placeholder values. All files are at the zip root level (not nested in `output/`).