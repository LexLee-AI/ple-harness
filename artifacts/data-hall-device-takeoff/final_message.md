**Final Submission Summary**

**Delivery path:** `/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip`

**5 deliverable files contained:**

| File | Rows/Content | Key results |
|---|---|---|
| `takeoff.csv` | 15 device types | 120 devices total across R1–R8 (receptacles), F1–F6 (fire alarm), D1 (duct detector) |
| `locations.csv` | 120 rows, 51 (sheet,type) pairs | Per-type totals match: R1=32, R2=12, R3=22, R4=8, R5=5, R6=3, R7=2, R8=2, F1=6, F2=4, F3=4, F4=12, F5=4, F6=2, D1=2 |
| `bom.csv` | 28 rows (18 attribution + 10 purchase) | Basket total: $2,917.38; 10 catalogue items purchased with 5% spare + carton rounding |
| `register.csv` | 23 clauses (E-01 through E-22 + E-04b) | All hard clauses satisfied (E-01 exact quantities, E-04 unlisted symbols, E-05 match lines, E-06 keyed notes, E-07 addendum, E-08 enlarged plans, E-11 condition, E-12 assembly, E-13 damp, E-14 firestop, E-18 spare stock, E-19 cartons, E-20 price bands, E-21 extended price check) |
| `basis.md` | 66 lines | Conventions C1–C9 with clause references; ADD-02 governance; condition split (DRY-STUD 53, DAMP 5, CEILING 12, ACCESS-FLOOR 6, EMERGENCY 3); assemblies per condition with permitting clauses; spare-stock/carton method; basket total methodology |

**Key counting conventions applied:** C1 (count once), C2 (legend-only definitions), C3 (unlisted symbols = zero quantity, unresolved in basis), C4 (legend with no instances = zero), C5 (keyed notes = devices provided), C6 (latest issue governs; ADD-02 postdates 2026-07-24 revision), C7 (enlarged plan devices counted from enlarged plan only), C8 (condition from A-102 wall construction, fire rating, damp designation + E-002 mounting), C9 (per-type-mark counts split by condition)

**Pricing method:** Price list band structure (1–24: $1.09–$3.98; 25–99: discounted rates; 100+: lowest rates); 5% owner spare stock added; purchase quantities rounded up to whole cartons; unit prices based on required quantity bands before spare/p carton rounding per clause E-20.