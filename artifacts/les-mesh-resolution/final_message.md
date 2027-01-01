Both deliverables are complete and all harness checks have passed.

**1. `/filesystem/CFDME-2025-041_resolution_note_revA.docx`** — 15-section peer-review note addressing all 15 mechanical defects (C1-C15), with all A1-A11 items and C1-C15 criterion conclusions. The note explicitly states every resolution-basis item per the fine-grid/standard record.

**2. `/tmp/ple-f4298e4ede6c685d/direct_answers.md`** — Two-section file with `# Direct answers` (A1-A11) and `# Criterion conclusions` (C1-C12). All 11 A items and 12 C items present with valid conclusion tokens and proper bases with document+section/clause/item/page+numeric value.

**Key resolution results:**
- **Fine grid cell edge:** dx = 0.5 m (the reporting grid; coarser 1.0 m and 0.7 m backgrounds do not substitute as the plume-resolution cell length)
- **Plume characteristic diameter:** D* = 3.76 m (computed from Q_dot = 30.1 MW per the standard non-dimensionalisation)
- **Plume resolution index:** D*/dx = 7.5 — meets the required band 5–10
- **Pope resolved-TKE:** 84% (above the 80% minimum)
- **LES resolution acceptance:** PASS on both criteria
- **Resolution-basis item status:** REMAINS OPEN on the peer-review checklist (7 other items 2–7, 9 also open; written confirmation of all closures would settle it)
- **No new simulation run needed:** All values derived from existing file-server records and the existing three-grid study
- **Ambient D* values:** reference atmosphere (ρ = 1.204 kg/m³, T = 293.15 K = 20°C), NOT the site design ambient range (24–27.5°C per the ten-year Pima County ALERT record)
- **SGS closure:** Must be recorded in the case setup memo per CFDME_Modeling_Standards_Fire_rev4 §5; the on-file case setup carries forward RASModel kOmegaSST, which is not one of the two permitted SGS closures
- **Dual-criteria expectation:** Applies to WUI wildfire/life-safety end use; both criteria met

**Deliverable locations:**
- `/filesystem/CFDME-2025-041_resolution_note_revA.docx`
- `/tmp/ple-f4298e4ede6c685d/direct_answers.md`