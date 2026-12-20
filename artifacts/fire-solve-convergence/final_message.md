The deliverable has been created successfully at `/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx`. Here's a summary of what was delivered:

**Document structure:** 7 sections across 106 paragraphs and 8 tables, with firm letterhead, PE stamp block, and signed reviewer block.

**Key results:**

1. **Residual plateau in attempt 3:** The expected Cetegen–Ahmed plume puffing frequency is **0.87 Hz** (period **1.15 s**) for D=3.0 m. Attempt 3 showed a period of **~1.15 s** on centreline probes — **100% match** on frequency/period. Temperature oscillation amplitude was ~40 K peak-to-peak, Uz ~2.4 m/s peak-to-peak.

2. **No steady solution exists:** Per CFDME Standards rev4 §4, the plume oscillates at a finite deterministic physical frequency; no residual-tolerance schedule can converge to a time-invariant field. The plateau is physical, not a numerical failure.

3. **8 non-conforming items** in the delivered OAS setup (based on rhoSimpleFoam parent template): forbidden solver substitution (rhoSimpleFoam), omitted EDC combustion, omitted fvDOM radiation, kOmegaSST turbulence (forbidden LES model), missing atmBoundaryLayerInletVelocity, fixed deltaT instead of adaptTimeStep, timeStep writeControl instead of adjustableRunTime, and writeInterval=100 instead of ≤0.046 s (for ≥25 samples/period).

4. **Authorized transient LES run** controlDict: `fireFoam`, `adjustTimeStep yes`, `maxCo 0.9`, `maxDeltaT 0.01 s`, `writeControl adjustableRunTime`, `writeInterval 0.0460 s`, `endTime 23.00 s` (20 puffing periods minimum). Six entries differ from Mulshi's delivered block, every one listed with both values.

5. **Mesh verification:** Fine grid (dx=0.5 m, 11.2M cells) passes LES resolution criteria: D*/dx=7.5 (within 5–10 band), Pope resolved-TKE=84% (above 80% minimum). Verification does NOT cover residual plateau behaviour or steady-solve convergence.

6. **Cost:** One authorized transient case ≈3h 20m wall clock on firm's HPC projection basis; full 6-case matrix ≈20h; attempt 3 consumed 6h 41m for 800s simulated. Firm's HPC basis ($6,200 budgeted, $2,100 actual to date) can meet all authorized run conditions.

7. **Stamp block and PE signatures** on letterhead, with stamp boundary language and both engineers' Arizona PE credentials (Gordon Selby #48213, Marguerite Falk #42798).