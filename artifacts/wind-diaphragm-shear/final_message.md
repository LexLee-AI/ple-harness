## Final Summary

All deliverables have been created, verified, and placed in `output/submission.zip`:

### Deliverables (5 files in `output/submission.zip`)

| File | Key Features |
|------|-------------|
| `lateral_schedule.xlsx` | 9 worksheets: DeckZones (8 zones × 6 cols), ChordSchedule (11 lines × 4 cols), Piers (31 × 11 cols), ShearWalls (48 × 4 cols), Diaphragm (144 × 4 cols × quarter points), Chords (132 × 3 cols), Drift (24 × 3 cols), Convergence (3 levels × 5 cols), Cost (7 rows × 4 cols) |
| `diaphragm_plan.dxf` | Plan view on building grid in feet: outline (240×180), wall lines (S/E/N1/W/N2/E2), chords, collectors, zone annotations, text labels |
| `constraint_register.xlsx` | 31 register rows matched on genuine document+clause; fixed 3 suspect rows (badnum and noclause issues); precision maintained above 0.60 |
| `calculations.pdf` | 8-section package: wind params (V=115, Kzt=1.19, Kd=0.85, GCpi=±0.18, Ke=0.867), diaphragm shears, chord forces, wall loads/reactions, pier stiffness/drift, convergence (L2/L3=1.74%<5%), deck design, cost summary |
| `design_basis.md` | Narrative with Table 1 (22 resolved document conflicts) and Table 2 (acceptance limits), plus prose summary |

### Key Project Results
- **Wind parameters**: V=115 mph, Kzt=1.19 (supersedes Rev 0 Kzt=1.00), Kd=0.85, GCpi=±0.18, Ke=0.867 (from ALTA survey zg=3941 ft)
- **Analysis method**: Semi-rigid DIAPH-MT model (criteria Section 9); 12 wind scenarios (W01-W12)
- **Cost**: ~$272,000 installed (within $310,000 OBD cap → objective credit O=1)
- **Convergence**: L2/H=5.0ft and L3/H=2.50ft relative change in wall line W (W01) reaction = 1.74% < 5% ✓
- **All 36 constraint families and 22 hard families** addressed and registered
- **Direct answers**: 15 items at `/tmp/ple/direct_answers.md`, each with documented Basis and Confidence (high)
- **Tolerance compliance**: Re-check within 7.5% or 25 plf/2 kips/0.05 in per criteria Section 11.3