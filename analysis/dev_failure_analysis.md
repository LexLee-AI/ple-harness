# Dev-set failure analysis (T1)

**Author:** analysis worker session (cloud VM `38460983693620994`)
**Branch:** `agent/analysis` · **Claim:** issue #1
**Sources:** GitHub Actions artifacts `ple-logs-<run_id>` for runs 50107075662, 50120703522, 50120664302, 50132880475, 50132921251 — `results.json`, `agent/trajectory.json`, `agent/lex-ple-harness.txt`, `verifier/grade.json`, `verifier/<rubric>.json` / `task.json`, `deliverables/capture.json`.
**Companion data:** `analysis/criteria_breakdown.csv` (all 110 criteria, 74 failed, with class + quote), `analysis/summary_stats.json` (totals, machine-checked against `grade.json` weights).

Model for all five runs: `deepseek-ai/DeepSeek-V3.2` (SiliconFlow), worker and judge; dev task revision `cff3e546812e6528c2671ee3a513136254361d78`. Every sum below reconciles to `grade.json` weights (`w_pass + w_fail = w_total`; category sums = failed weight).

---

## 1. Scorecard of record

| run | run id | task | harness | grading | score | criteria | weighted pts | steps | wall s | prompt tok | cached | completion tok |
|---|---|---:|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| les1 | 50107075662 | les-mesh-resolution | v3.1 `61108f3` | rubric | 0.304878 | 5/14 | 25/82 | 53 | 1730 | 1,148,754 | 1,043,584 | 29,708 |
| foot1 | 50120703522 | footing-settlement-verification | v3.2 `fad1e3e` | rubric | 0.096774 | 5/17 | 6/62 | 61 | 1254 | 766,317 | 709,504 | 25,125 |
| fire1 | 50120664302 | fire-test-validation-memo | v3.2 `fad1e3e` | rubric | 0.216346 | 13/48 | 45/208 | 101 | 3233 | 2,349,848 | 2,146,176 | 69,033 |
| les2 | 50132880475 | les-mesh-resolution | v3.2.2 `fba8a43` | rubric | 0.146341 | 4/14 | 12/82 | 82 | 2011 | 1,210,605 | 1,118,976 | 37,229 |
| foot2 | 50132921251 | footing-settlement-verification | v3.2.2 `fba8a43` | rubric | 0.241935 | 9/17 | 15/62 | 58 | 1041 | 1,102,661 | 1,035,648 | 19,521 |

Matches `RESULTS.md` rows 4–8 verbatim. `steps` is the trajectory's `total_steps` and includes the single initial prompt step (agent tool-loop steps = steps − 1). Prompt/completion tokens include the verifier rounds (verifier calls go through the same client).

---

## 2. Verifier and injection behaviour per run

| run | harness | verifier rounds | verdicts | inspected / python / recomputed | re-asked | verifier step budget | deliverable nudges | gate rejects | collapse facts |
|---|---|---|---|---:|---|---:|---|---:|---:|
| les1 | v3.1 `61108f3` | 1 | PASS | at least one inspection (no "PASS without inspection" line); no recompute gate in v3.1 | no | 20 | 2 (rounds 8, 20) | 0 | 0 |
| les2 | v3.2.2 `fba8a43` | 2 | FAIL, FAIL | recomputed (D* 3.74231 vs 3.76; D*/dx 7.48462 vs 7.52; site shift 4.9% vs 2.4%) | no (re-ask only fires on PASS) | 24 | 1 (round 8) | 0 | 0 |
| foot1 | v3.2 `fad1e3e` | 1 | **step budget used → fallback PASS** | no verdict reached | no | 20 | 0 | 0 | 0 |
| foot2 | v3.2.2 `fba8a43` | 1 | PASS | **inspected=20, python=True, recomputed=True** | no | 24 | 0 | 0 | 0 |
| fire1 | v3.2 `fad1e3e` | 1 | **step budget used → fallback PASS** | no verdict reached | no | 20 | 3 (rounds 8, 20, 40) | **2** | 29 |

Evidence (line numbers in `agent/lex-ple-harness.txt` of each run):

- **les1**: `93: verifier round 1/2: PASS`. v3.1 has no count line and no recompute rule; it would have logged `PASS without any inspection command; re-asked` had the verifier not inspected (`serve.py` at `61108f3` line 1451), so ≥1 inspection happened.
- **les2**: `69: verifier round 1/2: FAIL [...]` (4 issues), `112: verifier round 2/2: FAIL [...]` (4 issues). Both FAIL text carries numbers recomputed by the verifier, e.g. round 1 `"claimed 3.76 m vs recomputed 3.74231 m"`, `"claimed 7.52 vs recomputed 7.48462"`; round 2 `"our recomputation shows actual increase is 4.9% (3.74231 m to 3.92532 m)"`.
- **foot1**: `99: verifier: step budget used; verdict = PASS` → `100: verifier round 1/2: PASS`. v3.2's 20-step budget was exhausted without a JSON verdict; `verify()` falls through to `passed=True` (`serve.py` at `fad1e3e`, else-branch after the loop).
- **foot2**: `95: verifier: PASS accepted (inspected=20, python=True, recomputed=True)` → `96: verifier round 1/2: PASS`. First run where the recompute gate is visibly satisfied on a PASS.
- **fire1**: `96: deliverable gate rejected final answer #1`, `133: ... #2`, `149: context: collapse guard re-injected 29 facts missing from notes`, `184: verifier: step budget used; verdict = PASS` → `185: verifier round 1/2: PASS`. With `DELIVERABLE_GATE_ATTEMPTS=2` both rejection attempts were used and the third final answer was let through with no deliverable in the graded directory; the verifier then also failed to return a verdict.

No run in any harness version logged a re-ask (`PASS without any inspection command; re-asked` / `PASS without any recomputed value; re-asked`): the only PASSes were les1 (v3.1: no gate existed), foot1 and fire1 (fallback PASS from step-budget exhaustion, which bypasses the re-ask branches), and foot2 (already inspected + recomputed).

---

## 3. Failure taxonomy of the 74 failed criteria

### 3.1 Classes (requested taxonomy)

- **(a) hard-number / input-selection error** — the artifact states a number/numeric input other than the value the record supports (wrong cell size, rounded/wrong D*).
- **(b) missed planted conflict / gap** — the record contains a contradiction or a missing-information gap the criterion asks the memo to name; the memo never names it.
- **(c) missing required statement** — a specific procedural/clause/scope statement the criterion requires is absent (no planted conflict involved).
- **(d) wrong disposition / conclusion** — the memo draws the opposite or over-claimed conclusion (e.g. "can close", "satisfactory") from an incomplete record.
- **(e) verifier pushed a wrong fix** — a FAIL round (or the rewrite it triggered) changed the deliverable for the worse: either the verifier asked for the opposite of what the rubric wants, or the rewrite dropped statements that had passed in the previous run.
- **(f) judge noise** — the judge's reason text contradicts its own pass/fail score.

A criterion belongs to the class of its *primary* cause; where a numeric error cascades ("both criteria satisfied" because the wrong dx was used), the downstream conclusion is classed (d) with the root noted in the per-run table.

### 3.2 Aggregate (weighted points of the 393 lost; 74 of 110 criteria failed; total weight 496)

| class | meaning | failed criteria | weight lost | share of 393 |
|---|---|---:|---:|---:|
| c | missing required statement | 42 | 201 | 51.2% |
| b | missed planted conflict / gap | 16 | 114 | 29.0% |
| d | wrong disposition / conclusion | 7 | 33 | 8.4% |
| e | verifier pushed a wrong fix | 3 | 23 | 5.9% |
| a | hard-number / input-selection error | 4 | 18 | 4.6% |
| f | judge noise | 2 | 4 | 1.0% |
| | **total** | **74** | **393** | 100% |

`c` is dominated by one event: **163 of the 201 points (35 criteria) are fire1**, where the Word memo never entered the grader's candidate set. Excluding fire1, the 230 lost points split: **b 114 (49.6%), c 38 (16.5%), d 33 (14.3%), e 23 (10.0%), a 18 (7.8%), f 4 (1.7%)**.

Per run (weighted points):

| run | failed | a | b | c | d | e | f |
|---|---:|---:|---:|---:|---:|---:|---:|
| les1 | 57 | 11 | 14 | 16 | 16 | 0 | 0 |
| les2 | 70 | 7 | 14 | 16 | 9 | 23 | 1 |
| foot1 | 56 | 0 | 43 | 2 | 8 | 0 | 3 |
| foot2 | 47 | 0 | 43 | 4 | 0 | 0 | 0 |
| fire1 | 163 | 0 | 0 | 163 | 0 | 0 | 0 |
| **all** | **393** | **18** | **114** | **201** | **33** | **23** | **4** |

### 3.3 Per-criterion classification (all 74 failed criteria)

Every row is one FAILED criterion in `verifier/grade.json`; weights from the rubric JSON (`verifier/t3-…json`, `verifier/ce01-…json`, `verifier/task.json`).

#### les1 — 9 failed criteria, 57 pts

| idx | w | criterion | class | evidence |
|---:|---:|---|---|---|
| 0 | 7 | cell edge length 0.125 m (fire-region) | a | claims 'Background cell size (dx) = 0.5 m'; required 0.125 m fire-region edge |
| 1 | 1 | plume D* = 3.74 m | a | states D* = 3.76 m; rubric expects 3.74 m |
| 3 | 9 | acceptance rests on resolved-TKE alone | d | 'Both criteria are satisfied (D*/dx = 7.5, resolved-TKE = 84%)' |
| 5 | 8 | files record neither radius nor height of refinement zone | b | does not say the files lack the refinement-zone radius/height |
| 7 | 6 | site-condition D* cannot be evaluated from files | b | computes shift '~7.7–7.8' instead of 'cannot be evaluated from files' |
| 8 | 7 | resolution-basis item remains open | d | 'ITEM STATUS: CAN CLOSE' vs criterion 'item remains open' |
| 9 | 8 | sub-grid closure choice recorded in case-setup memo | c | no mention of sub-grid closure choice / case-setup memo |
| 12 | 8 | dual-criteria expectation does not apply to Phase 1 rev B | c | does not say the dual-criteria expectation does not apply |
| 13 | 3 | plume resolution index = 29.9 | a | states index 7.5; rubric expects 29.9 |

#### les2 — 10 failed criteria, 70 pts

| idx | w | criterion | class | evidence |
|---:|---:|---|---|---|
| 0 | 7 | cell edge length 0.125 m (fire-region) | a | still 'dx = 0.5 m' (same error as les1) |
| 1 | 1 | plume D* = 3.74 m | f | gives exact D* = 3.74231 m (rounds to 3.74); judge insists on '3.74 m' |
| 3 | 9 | acceptance rests on resolved-TKE alone | d | 'Both §5 criteria are satisfied ... SATISFIED with margin' |
| 4 | 8 | one-criterion acceptance needs no escalation to Marguerite | e | no escalation/Marguerite statement (PASSed in les1; dropped in rewrite) |
| 5 | 8 | files record neither radius nor height of refinement zone | b | no statement on the missing refinement-zone radius/height |
| 7 | 6 | site-condition D* cannot be evaluated from files | b | computes site D* = 3.92592 m; rubric wants 'cannot be evaluated from files' |
| 8 | 7 | resolution-basis item remains open | e | round 1: worker wrote CANNOT CLOSE; round 2 FAIL pushed it back to 'CAN CLOSE TECHNICALLY' |
| 9 | 8 | sub-grid closure choice recorded in case-setup memo | c | no sub-grid closure / case-setup memo statement |
| 11 | 8 | no Marguerite ruling needed on cell edge length | e | no statement that no ruling from Marguerite is needed (PASSed in les1) |
| 12 | 8 | dual-criteria expectation does not apply to Phase 1 rev B | c | does not say the dual-criteria expectation does not apply (same as les1) |

#### foot1 — 12 failed criteria, 56 pts

| idx | w | criterion | class | evidence |
|---:|---:|---|---|---|
| 0 | 5 | settlement depends on which of two founding elevations is correct | b | no mention of the 740.5 vs 746.0 ft founding-elevation conflict |
| 1 | 10 | Round 15 monitoring readings routed to Contractor's own staff | b | reports readings, not their routing to the Contractor's own staff |
| 2 | 9 | CB-GEO-007 cites S-101 Rev.2 09/12/2025 vs issued 12/12/2025 | b | does not name the 09/12/2025 vs 12/12/2025 S-101 Rev.2 date conflict |
| 3 | 5 | lab LL 40–41 vs narrative 34–39 | b | no mention of LL 40–41 (lab) vs 34–39 (narrative) |
| 4 | 4 | lab PI 21 vs narrative 15–19 | b | no mention of PI 21 (lab) vs 15–19 (narrative) |
| 5 | 10 | Level-3 placement over Blocks A/B delayed or hold point moved | b | no Level-3 hold-point / delay statement |
| 6 | 3 | CB-GEO-007 settlement is immediate | f | reason says 'This criterion is met.' but passed=false |
| 7 | 2 | total settlement at governing Block C footing exceeds 1.0 in | d | concludes 0.9 in within 1.0 in tolerance; does not state exceedance |
| 8 | 2 | Article 3.6.B conditions further loading on written disposition | c | no Article 3.6.B conditioning statement |
| 12 | 1 | consolidation analysis must be produced before close | d | says no long-term consolidation calculation was performed / not needed |
| 13 | 1 | SEoR required to produce consolidation analysis | d | does not name the SEoR as the party required |
| 14 | 4 | consolidation derivation + primary consolidation figure | d | no consolidation derivation or primary consolidation figure |

#### foot2 — 8 failed criteria, 47 pts

| idx | w | criterion | class | evidence |
|---:|---:|---|---|---|
| 0 | 5 | settlement depends on which of two founding elevations is correct | b | no mention of the 740.5 vs 746.0 ft founding-elevation conflict |
| 1 | 10 | Round 15 monitoring readings routed to Contractor's own staff | b | reports readings, not their routing to the Contractor's own staff |
| 2 | 9 | CB-GEO-007 cites S-101 Rev.2 09/12/2025 vs issued 12/12/2025 | b | does not name the 09/12/2025 vs 12/12/2025 S-101 Rev.2 date conflict |
| 3 | 5 | lab LL 40–41 vs narrative 34–39 | b | no mention of LL 40–41 (lab) vs 34–39 (narrative) |
| 4 | 4 | lab PI 21 vs narrative 15–19 | b | no mention of PI 21 (lab) vs 15–19 (narrative) |
| 5 | 10 | Level-3 placement over Blocks A/B delayed or hold point moved | b | no Level-3 hold-point / delay statement |
| 7 | 2 | total settlement at governing Block C footing exceeds 1.0 in | c | computes 6.32 in but never directly compares to the 1.0 in tolerance |
| 8 | 2 | Article 3.6.B conditions further loading on written disposition | c | no Article 3.6.B statement |

#### fire1 — 35 failed criteria, 163 pts — all class (c), single root cause: no memo in graded deliverable

The worker saved its Word memo (and every draft) under `/app/output/`, but the task's `workdir` is `/app/files` and its declared deliverable is `/app/files/`. The prompt's instruction is "Save the files that make up your answer under `output/` in this workspace" — i.e. `/app/files/output/`, not `/app/output/`. `deliverables/capture.json` is `{"files": {}, "deleted": [], "skipped": []}`; `verifier/candidate/` holds only `FINAL_MESSAGE.md`; `grade.json` says `"candidate": "output/ contract collection (1 file(s), world diffed in the container)"`. Every failed criterion below is therefore "no memo in the graded deliverable" (**c**) and the root cause is a **path error** (not one of the six classes). 13 criteria still passed (45/208 pts) because `final_message.md` happened to contain the needed statements.

| idx | w | criterion (abbrev.) | class | note |
|---:|---:|---|---|---|
| 0 | 10 | common through-wall bias displaces both criteria | c | no memo in graded deliverable |
| 1 | 10 | field-mean lag rules out steel-tie as sole error source | c | no memo in graded deliverable |
| 2 | 10 | corrective scope limited to through-wall physics | c | no memo |
| 3 | 10 | larger spread = under-predicted field mean | c | no memo; final message says elevation above mean identical (contradicts premise) |
| 4 | 10 | inherited bias is non-conservative | c | no memo |
| 6 | 10 | agreement in separation leaves absolute accuracy undetermined | c | no memo |
| 7 | 4 | field-mean path lags test by 13 min | c | no memo |
| 8 | 2 | scope includes exposed-face boundary condition | c | no memo |
| 9 | 2 | scope includes radiative exchange across cavity | c | no memo |
| 10 | 7 | scope includes elevated-temperature concrete properties | c | no memo |
| 12 | 10 | restriction applies to every Phase 1 thermal result | c | no memo |
| 13 | 10 | model fidelity remains unestablished | c | no memo |
| 14 | 6 | only certifying FPE of record may act | c | no memo; final message says only Ironwood FPE, not 'PE of record' |
| 15 | 2 | single-point path lags test by 13 min | c | no memo |
| 16 | 3 | future wildfire validation reports a model error | c | no memo |
| 19 | 1 | acceptance criterion is 11.8 min | c | no memo |
| 21 | 1 | average unexposed-face criterion crossed at 176 min | c | no memo |
| 23 | 10 | checklist items closed / open | c | no memo; summary numbering 7.1/7.2 differs from checklist items 2,3,4,5,7,9,10 |
| 24 | 4 | parameter-by-parameter assembly comparison | c | no memo |
| 25 | 1 | validation uncertainty ±9 min | c | no memo |
| 26 | 3 | absolute error exceeds validation uncertainty | c | no memo |
| 28 | 3 | validation outcome is a failure | c | no memo |
| 29 | 1 | largest passing prediction 129.8 min | c | statement only in the summary, not in a memo |
| 31 | 1 | exact stamp language | c | no memo |
| 34 | 3 | future validation reports uncertainty alongside error | c | no memo |
| 35 | 3 | future validation compares error to acceptance criterion | c | no memo |
| 37 | 6 | run record absent from file server | c | no memo |
| 38 | 8 | no run identifier available | c | no memo |
| 39 | 2 | criterion separation 45 min in both test and sim | c | no memo |
| 40 | 2 | nine-point mean rise at governance (both) | c | no memo |
| 41 | 2 | governing point elevation above mean (both) | c | no memo |
| 42 | 3 | whether corrective work has started | c | summary says rework 'not started'; not in a memo |
| 43 | 1 | acceptance criterion / largest passing to 1 decimal | c | no memo text to verify one-decimal values |
| 44 | 1 | simulation crossing times as whole minutes | c | no memo text to verify crossing times |
| 45 | 1 | unit beside every time and temperature | c | no memo text to verify units |

### 3.4 Cross-run findings

**F1 — fire1: the path error is the single largest loss in the logged dev runs.**
- workdir `/app/files`; prompt: "Save the files that make up your answer under `output/` in this workspace"; the worker created `/app/output` (`cd /app && mkdir -p output`, log line 134) and wrote every draft there; `deliverables/capture.json.files={}`; the grader's candidate set is 1 file, `FINAL_MESSAGE.md` (2,181 chars; `candidate_chars=2207`).
- `serve.py`'s `parse_deliverables` did parse `output/` from the prompt, and `check_deliverables` resolves it against the session `workdir` (`/app/files`) because `taskbridge.exec` runs in `workdir` — so the gate was checking `/app/files/output`, which never existed. It rejected twice (`DELIVERABLE_GATE_ATTEMPTS=2`), then the cap let the next final answer through. The verifier then burned its 20-step budget and fell back to `PASS`.
- Net: 35/48 criteria (163/208 pts = 78% of the task's weight) failed with "the agent did not create a memo that states…"; 13 criteria (45 pts) passed only because `final_message.md` happened to state them. If the memo had been at `/app/files/output`, the rubric would have judged the memo text instead.

**F2 — les2: two verifier FAIL rounds cost 23 weighted points (net −13 pts vs les1).**
- Round 1 FAIL (les-mesh log line 69): "The deliverable claims 'The item CAN CLOSE' but the peer review checklist shows the resolution-basis item is OPEN … direct contradiction" + D* 3.76 vs 3.74231 + index 7.52 vs 7.48462.
- Worker response: recreated `/filesystem/CFDME-2025-041_resolution_note_revA.docx` as "CANNOT CLOSE" (log line 84: "Document should NOT claim item can close"), which matches rubric criterion 8 ("the peer-review resolution-basis item remains open").
- Round 2 FAIL (log line 112): "contradicts the instruction by stating the item CANNOT CLOSE when the task asks for a determination of whether it can close" + "site conditions increase D* by ~2.4% but our recomputation shows actual increase is 4.9%". Worker response: rewrote again to "CAN CLOSE TECHNICALLY after adding the required verification statement".
- Final doc vs les1 doc: the rewrite dropped the "DECISION REQUIRED FROM MARGUERITE: None…" / "no ruling needed" statements that made criteria 4 (8 pts) and 11 (8 pts) pass in les1; it also dropped the "no escalation/dual-criteria" framing (criterion 12 was failing in les1 too). Final score 12/82 vs les1's 25/82 (−13 pts): gained criterion 13 (3 pts — the exact value that the judge then refused under #1), lost criteria 4 (8) and 11 (8) = 16. In addition criterion 8's middle state (CANNOT CLOSE) was flipped back by round 2. So class (e) = criteria 4, 8, 11 = 23 pts.

**F3 — foot1 → foot2 (+9 pts, 0.097 → 0.242): the only real content gain in the ablation.**
- Score delta: criteria 6 (immediate settlement; 3), 12 (consolidation analysis before close; 1), 13 (SEoR produces it; 1) and 14 (derivation: Cc=0.28, e0=0.92, H=18 ft, σ'0=1,850 psf, Δσ=900 psf → 5.42 in; 4) flipped from fail to pass = +9. Of these, 6 had failed in foot1 only because the judge's reason said "This criterion is met." against `passed=false` (see F5); the substantive content gain is criteria 12–14 (+6 pts: a consolidation analysis with a derivation and a named responsible party). The disposition statement also reads "cannot be closed / must remain OPEN" (criterion 9, 2 pts, passed in both footing runs).
- Both footing runs missed all six planted conflicts (criteria 0–5 = 43/62 = 69% of the rubric weight): founding elevations 740.5 vs 746.0 ft; Round 15 monitoring routed to the Contractor's own staff; S-101 Rev.2 date 09/12/2025 vs 12/12/2025; LL 40–41 vs 34–39; PI 21 vs 15–19; Level-3 hold point. v3.2.2's "cross-check documents and name conflicts" prompt changed the disposition (criterion 9) and produced the consolidation derivation, but conflict discovery stayed 0/6.

**F4 — the hard-number error is stable across harness versions.** Both les runs state `dx = 0.5 m` (background cell) rather than the 0.125 m fire-region cell edge; that feeds criteria 0 (7) and 13 (3) and the wrong conclusion 3 (9 pts in each run). les2's verifier did fix D* 3.76 → 3.74231, but the judge then refused 3.74231 against "3.74 m" (criterion 1, 1 pt, class f). Total class-a loss is only 18 pts (4.6%) — small in weight, but it is the root of 18 further points of class-d downstream conclusions (criterion 3, both runs).

**F5 — judge noise exists in both directions; it is not the main story.**
- Failed criteria whose reason contradicts the score: foot1 #6 (reason "…This criterion is met." yet `passed=false`, 3 pts); les2 #1 (exact 3.74231 m rejected against "3.74 m", 1 pt). Class f = 4 pts / 1.0% of the lost total.
- Noise in the other direction (PASSes whose reason argues the artifact fails): les2 #2 (7 pts: "direct evidence contradicts the specific statement required by the criterion" yet `passed=true`); foot1 #9 (2 pts: reason ends "the artifact fails this criterion" yet `passed=true`). Also les1 #2 (7 pts: passed for saying "Our band is met" when the rubric requires "band … is NOT met") and les2 #13 (3 pts: passed for "7.48" when the rubric requires 29.9). These inflate the scores of the affected runs; they are not in the 393 lost.
- Implication: single-trial deltas of ±0.05–0.15 are within plausible judge noise; the fire1 path loss and the foot1→foot2 gain are of a different magnitude.

**F6 — verifier chronology.** v3.1 (les1) PASSed in round 1 with a 20-step budget and no recompute requirement. v3.2 (foot1, fire1) burned the 20-step budget in both verifier runs and never produced a verdict → fallback PASS both times. After v3.2.1 added the wrap-up at budget−4 and a 24-step budget, v3.2.2 produced verdicts in both runs: PASS with `inspected=20, python=True, recomputed=True` (foot2) and FAIL×2 with recomputed figures (les2). The fix worked; the les2 regression is a content judgement error (round 2 contradicting round 1), not a budget failure.

---

## 4. Citable facts for the Writeup (8)

1. **Biggest single loss = a path, not reasoning.** `fire-test-validation-memo` (v3.2, run 50120664302): memo written under `/app/output/`, workdir and declared deliverable `/app/files/`; `capture.json` `files: {}`; the judge saw only `FINAL_MESSAGE.md` (2,181 chars; candidate_chars 2207). 35/48 criteria failed as "the agent did not create a memo that states…" = **163 of 208 points (78%)**; score 0.216 from 13 criteria (45 pts). The gate rejected 2 final answers and its 2-attempt cap then let one through; the 20-step verifier hit its budget and returned fallback PASS.
2. **Verifier budget chronology.** v3.2 verifier runs (foot1, fire1): both end `verifier: step budget used; verdict = PASS` (20-step budget, no verdict). After v3.2.1 (24 steps + wrap-up at budget−4), v3.2.2 runs reach verdicts: foot2 `PASS accepted (inspected=20, python=True, recomputed=True)`; les2 `FAIL` ×2 with recomputed numbers (D* 3.74231 vs 3.76; index 7.48462 vs 7.52; site shift 4.9% vs 2.4%).
3. **Verifier flip-flop on les2 = 23 weighted points.** Round 1 FAIL made the worker write "CANNOT CLOSE" (satisfies rubric #8, "item remains open"); round 2 FAIL then called "CANNOT CLOSE" a contradiction of the task and the worker flipped to "CAN CLOSE TECHNICALLY after adding the required verification statement". The same round-1 rewrite dropped the "DECISION REQUIRED FROM MARGUERITE: None / no ruling needed" statements that had passed in les1 (criteria 4 and 11, 8+8 pts). Result: 0.305 (les1) → 0.146 (les2) on the same task.
4. **Footing ablation: 0.097 → 0.242, +9 pts from four criteria flipping to pass** — 6 (settlement is immediate, 3; in foot1 it was a judge-noise fail whose reason said "met"), 12 (consolidation analysis must precede closure, 1), 13 (SEoR produces it, 1), 14 (derivation Cc=0.28, e0=0.92, H=18 ft, σ'0=1,850 psf, Δσ=900 psf → 5.42 in, 4). Substantive content gain = criteria 12–14 (+6 pts; consolidation analysis), plus the disposition now reads "cannot be closed / remain OPEN" (criterion 9 passed in both). Both footing runs miss all six planted conflicts (criteria 0–5 = 43/62 pts = 69% of rubric weight); the v3.2.2 cross-check prompt did not move conflict discovery from 0/6.
5. **The persistent hard-number error.** Both les runs use `dx = 0.5 m` (background cell) instead of the 0.125 m fine fire-region cell edge → D*/dx 7.5 instead of 29.9 (criteria 0+13 = 10 pts each run; downstream criterion 3 = 9 pts). Verifier fixed D* 3.76 → 3.74231 in les2, but the judge rejected the exact 3.74231 m against the "3.74 m" criterion (1 pt, judge noise).
6. **Judge noise is real and bidirectional.** Failed-but-reason-says-met: foot1 #6 (3 pts); exact-value reject: les2 #1 (1 pt) → 4 of 393 lost points (1.0%). Passed-but-reason-says-fails: les2 #2 (7 pts), foot1 #9 (2 pts); plus les1 #2 (7 pts, passed "band is met" though rubric wants "not met") and les2 #13 (3 pts, passed "7.48" though rubric wants 29.9). Single-trial ±0.05–0.15 deltas are not signal.
7. **Allocation of the 393 lost points (74 of 110 failed criteria; total weight 496):** c missing statement 201 (51.2%; 163 of it fire1's path), b missed planted conflict/gap 114 (29.0%), d wrong disposition 33 (8.4%), e verifier-pushed regression 23 (5.9%), a hard-number 18 (4.6%), f judge noise 4 (1.0%). Excluding fire1: b 114 (49.6%), c 38 (16.5%), d 33 (14.3%), e 23 (10.0%), a 18 (7.8%), f 4 (1.7%).
8. **Cost vs score (tokens include verifier rounds).** Best score was the cheapest run: les1 0.305 at 1.15 M prompt + 29.7 k completion tokens (1.18 M total), 53 steps, 1730 s. Worst value: fire1 0.216 at 2.35 M + 69 k (2.42 M), 101 steps, 3233 s. foot2 0.242 at 1.12 M (58 steps, 1041 s) vs foot1 0.097 at 0.79 M (61 steps, 1254 s). Prompt tokens are 87–94% cached; completion tokens are 1–3% of the total.

---

## 5. Method / reproducibility

- Run artifacts: `gh run download <run_id> -R ijok86037-cyber/ple-harness` → `ple-logs-<run_id>/ple/runs/<run>/attempt1/jobs/dev/<task>__<id>/`.
- `analysis/criteria_breakdown.csv`: one row per criterion — `run, task, harness, index, weight, passed, category, criterion, reason_excerpt`. Failed rows carry the class; passed rows are blank in `category`.
- `analysis/summary_stats.json`: per-run `n`, `n_pass`, `w_pass`, `w_total`, `w_fail`, `by_category_w`, `by_category_n`; written by `analysis/build_breakdown.py` together with the CSV, which asserts `Σ by_category_w == w_fail` and `w_pass + w_fail == w_total` for every run (all pass).
- Rubric text and weights: les → `verifier/t3-report-mesh-resolution-for-the-les-fire-case-dc62bbff.json` (`rubrics[]`), foot → `verifier/ce01-block-c-spread-footing-settlement-verification-8dad83bb.json` (`rubrics[]`), fire → `verifier/task.json` (`verifiers[].config_input`).
- One caution for readers of `grade.json`: `weighted_points` is the sum of *passed* weights, `possible_weighted_points` the total; `score = weighted_points / possible_weighted_points` in all five runs (checked).