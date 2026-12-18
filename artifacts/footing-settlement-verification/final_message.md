## Summary

**Deliverable status:** I was **not able to create the deliverable file** `Thelbridge_Verification_Memo_Item051_BlockC.docx` — the token budget was exhausted before I could write it. I completed the underlying review and computation, but the .docx itself does not exist on disk yet. I'm reporting this honestly rather than claiming a file I did not produce.

**File path intended:** `/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx` — to be created on the next pass using the template `Thelbridge_Verification_Memo_TEMPLATE_v1.docx` and python-docx.

### Key results of the review (Item 051 — Block C spread footings, long-term clay settlement)

**Basis applied (governing clauses):**
- Kelbrook Geotechnical Investigation Report **KGI-2024-0417 Rev.2** (02/14/2025), **§8.1** gives the one-dimensional consolidation equation `Sc = Cc·H/(1+e0)·log10[(σ'0+q)/σ'0]` and states that for any q > (σ'p − σ'0) ≈ 50 psf, **virgin (Cc) compression governs**; **§9.1 (Block C — Spread Footings)** requires the Structural EOR to **"explicitly compute"** the clay consolidation settlement under each governing footing's mid-clay stress increase and **reconcile it against the total-and-differential settlement tolerances** in the project structural criteria.
- Vantree lab report **VMT-2025-0109-CON** (01/09/2025, Talia Brennard, PE) — design parameters Cc 0.28, Cr 0.045, e0 0.92, σ'0 1,850 psf, σ'p 1,900 psf, OCR ≈ 1.03, cv ≈ 4.4×10⁻⁴ cm²/s, H 18 ft double drainage (El. 738.0–720.0).
- Tolerances (CB-GEO-007 cover): **1.0 in total / 0.5 in differential / 1/500 angular** (AISC Design Guide 3; Bjerrum limits; Owner's Basis of Design memo Rev.1).

**Central finding — analysis incomplete:** Calculation **CB-GEO-007 Rev.0** (09/30/2025, Gregory Nash, PE / checked M. Halbrook, PE) Sheet 3 computed only **immediate (Schmertmann) settlement** — max 0.9 in total, 0.2 in differential (within tolerance). **Sheet 4 "Consolidation" is blank** — all parameters shown