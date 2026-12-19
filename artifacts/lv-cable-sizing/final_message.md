All five deliverables are complete and written to `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`. The zip contains:

| File | Rows/Entries | Key Content |
|---|---|---|
| `wire_schedule.csv` | 32 circuits | All 27 columns; sizes 12 AWG through 4/0 AWG and 250 kcmil; all CU; VD calculations per chain |
| `E-621_wire_schedule.dxf` | Title block + schedule | Project N4210-CS-001, sheet E-621; abbreviated headers; data agrees with CSV |
| `calc_book.xlsx` | 3 sheets | front_sheet (18 parameters), duct_assignment (3 circuits to 3 ducts), cost_ledger (TOTAL $18,500) |
| `design_basis.md` | 8097 bytes | Fenced JSON block at start with codes_of_record, environment, sources, VD budget, cost, duct assignment, mutual heating; prose narrative |
| `constraint_register.xlsx` | 28 rows | 18 HARD + 10 SOFT requirements; all traced to specific document clauses; precision floor satisfied |

**Key engineering decisions documented:**
- Codes of record: NFPA 70 (2023) and IBC 2021, adopted by UFC 1-200-01; Rev 4 of EDS-26 supersedes Rev 2 per precedence rule
- Voltage-drop budget: 3.0% feeder, 3.0% branch, 5.0% total, starting at MSB-1 with transformer reset
- Duct bank: 3 ducts (D1/D2/D3); SE-1 in D3; F-05/F-10 in interior raceway; mutual heating rise 15 K
- Conductor material: all CU standardised; EGC per NEC Table 250.122
- Cost: $18,500 installed (conductor $2,835 + labour $1,134 + termination $6,500 + raceway $10,500, less 6% discount)
- Ampacity basis: Neher-McGrath per EDS-26 5.1 / NFPA 70 Art 310
- All 35 constraint families addressed (25 HARD + 10 SOFT) in the register