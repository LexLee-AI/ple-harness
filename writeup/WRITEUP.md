# Don't let the agent say "done": nudges, a deliverable gate and a recomputing verifier for Physical-Engineering's Last Exam

**Team lex-ple-harness · final harness v3.2.2 (`fba8a43`) · Kaggle Writeup**

**TL;DR.** PLE grades engineering documents, not chat answers. Failures were rarely "the model cannot do the physics": the worker ran out of steps with no deliverable, handed in a polished note saying *can close / verified* while the record held planted conflicts, or reused a nearby number. We added four harness-only mechanisms around an unchanged ReAct worker: deliverable nudges, a final-answer gate on deliverable usability, an independent read-only verifier that must inspect and independently recompute before PASS (a FAIL returns a numbered defect list for up to two revision rounds), and an out-of-context state ledger with a collapse guard. Rubric dev runs moved from no score to 0.097–0.305. The largest remaining loss was unglamorous: in one run the memo never reached the grader (163 of 208 rubric points; 41% of all weight lost). Verification pays only when forced to conclude and to recompute.

## 1. Problem

PLE gives an agent a container with an instruction and messy records (PDF, DOCX, XLSX, CSV, DXF, IFC) and asks for an engineering deliverable; grading is hidden. One dev task (`wind-diaphragm-shear`) uses 36 hard check families (22 hard), where register precision below 0.60 voids the register; the others use a weighted LLM rubric (`portable_weighted_rubric_equivalent`) whose criteria state what a reviewer should say — "names the conflict between the two founding elevations", "recomputes D* from the raw inputs".

The starter harness was a bare ReAct loop (`bash`, `read_file`, `write_file`, `edit_file`, task MCP tools). Our first logged run (deepseek-v4-pro, `wind-diaphragm-shear`) spent 25 steps reading and modelling, then died on a quota error with no `submission.zip`. Later runs produced deliverables a reviewer would reject immediately. Brief: change only the harness, stay model-agnostic, make the worker spend tokens on checking rather than retelling. All dev runs used `ple-kit.yml` on GitHub Actions (`host_mode=false`, `trials=1`, `attempts=1`). Run 1 used deepseek-v4-pro (Aliyun Bailian; free quota ran out mid-run); runs 2–8 used SiliconFlow `deepseek-ai/DeepSeek-V3.2` as worker and judge. `submission.yaml` declares a `google-cloud/<id>` model for the final submission; the dev endpoint is documented there.

## 2. Design

![Architecture of one task attempt in lex-ple-harness v3.2.2](figures/architecture.png)

**Figure 1.** One attempt: worker loop, injections, gate, verifier, version ladder (`README.md`, `serve.py`, `RESULTS.md`).

**Deliverable nudge.** At tool rounds 8/20/40/80, if no deliverable exists, a reminder is appended to the newest tool result: write a rough complete version now, improve it in place. It fired in v3.2.2 `les` (round 8) and three times in `fire-test`.

**Deliverable gate.** On a final answer without a tool call, the gate checks parsed deliverable paths (including absolute paths in prose): exists, non-empty, `zip` opens. Otherwise the answer is rejected (max twice) with the expected paths and the `[state]` line. `fire-test` was rejected twice before acceptance.

**Independent verifier.** With ≥600 s left, a fresh read-only loop (`bash`, `read_file` only) sees the instruction (≤14 k chars) and state; ≤24 steps, 600 s. Its prompt is a grading-contract checklist: extract every deliverable, schema and grading rule; open each deliverable with python3 and compare headers, sheets, counts, values; recompute every key number from the raw inputs digit by digit into a `recomputed` list; hunt fabricated citations and superseded revisions. PASS requires inspection and a non-empty `recomputed` list; "when in doubt, FAIL" with ≤8 issues. A PASS lacking inspection or a recomputed number is re-asked once. FAIL returns a numbered defect list to the worker; up to two rounds. Since v3.2.1 a wrap-up prompt at step budget − 4 orders the verdict immediately, because earlier verifiers burned the 20-step budget, fell back to PASS, and never reached the recompute gate.

**State outside the context.** A bit ledger (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) lives outside the context and is echoed as `[state]`. When compaction replaces old turns with notes, a collapse guard re-injects dropped paths and deliverable facts (25 in one wind run, 29 in `fire-test`). The worker prompt adds: copy source numbers exactly (digits, unit, file and page); review tasks must cross-check documents and name every conflict; never write "can close" with an unresolved conflict.

|#|harness|task|grading|score|criteria / weight|steps|total tokens|wall s|
|---|---|---|---|---|---|---|---|---|
|1|v1 (deepseek-v4-pro)|wind|checks|0.000|—|25|—|1328|
|2|v2 `2874a57`|wind|checks|0.000|—|69|1,452,044|2760|
|3|v3 `f48a732`|wind|checks|0.000|—|97|2,310,751|2956|
|4|v3.1 `61108f3`|les-mesh|rubric|0.3049|5/14 · 25/82|53|1,178,462|1730|
|5|v3.2 `fad1e3e`|footing|rubric|0.0968|5/17 · 6/62|61|791,442|1254|
|6|v3.2 `fad1e3e`|fire-test|rubric|0.2163|13/48 · 45/208|101|2,418,881|3233|
|7|v3.2.2 `fba8a43`|les-mesh|rubric|0.1463|4/14 · 12/82|82|1,247,834|2011|
|8|v3.2.2 `fba8a43`|footing|rubric|0.2419|9/17 · 15/62|58|1,122,182|1041|

**Table 1.** Dev runs of record, verbatim from `RESULTS.md` (run IDs listed there). Total tokens = input + output, verifier rounds included.

## 3. Results and ablation

**Getting a deliverable (v1 → v3, `wind-diaphragm-shear`, checks-graded).** v1 died with no submission. v2 (nudge + gate) produced a 40.7 kB `submission.zip`, 9 sheets, a 77-row register mostly wrong: 0.000. v3 added the verifier and ledger, but register precision was judged 0.20, voiding the register: two families satisfied, none registered → 0.000. No checks run scored above zero; this task yields process evidence only.

**Rubric tasks (runs 4–8).** All five scored above zero. Footing moved most: 0.0968 (5/17 criteria, 6/62 points) → 0.2419 (9/17, 15/62): +9 points across four criteria. Two things changed: the wrap-up prompt made the verifier conclude, and the worker prompt demanded cross-checking. The log shows the verifier's PASS was earned (`PASS accepted (inspected=20, python=True, recomputed=True)`), and the memo flipped from "VERIFIED AS SATISFACTORY" to "cannot be closed / must remain OPEN", adding a consolidation derivation (e = 0.92, Cc = 0.28, H = 18 ft, σ′₀ = 1,850 psf, Δσ = 900 psf → 5.42 in). `les` fell (0.305 → 0.146): v3.2.2 verifiers ran two FAIL rounds with recomputation (D* 3.76 vs 3.74231 m; site shift 4.9% vs claimed 2.4%) plus one false FAIL (reading "CANNOT CLOSE" as contradicting the question); the worker still kept dx = 0.5 m. With single trials, ±0.05–0.15 judge noise and two simultaneous changes, this ablation is directional, not causal: the verifier mattered once it reached verdicts.

**Where the verifier spent itself.** v3.1 `les`: PASS in round 1 (the recompute gate did not exist yet). v3.2 footing and `fire-test`: 20-step budget exhausted, fallback PASS; the recompute gate never ran. After v3.2.1, v3.2.2 verifiers returned verdicts: PASS on footing (20 inspections, python, recomputed), FAIL ×2 on `les`.

## 4. Failure analysis

![Dev-set failure decomposition: weighted rubric points lost per run and per cause](figures/failure_decomposition.png)

**Figure 2.** All 74 failed criteria across the five rubric runs (74 of 110 failed; 393 of 496 weight points lost); weights from each task's rubric JSON, criterion-level data in `writeup/make_figures.py`.

**1. Deliverable not captured — 163 points, 41%, 35 criteria (all `fire-test`).** The worker wrote its memo under `/app/output`; the grader's candidate was the world-diffed `output/` tree: `agent produced no output/ directory`, and the judge received one file, `FINAL_MESSAGE.md` (2,181 chars). The rubric scored 35 criteria as "the agent did not create a memo that states…", though the final message carried many right numbers (118 min certified, 131 min simulated, 13 min error > 11.8 min criterion, ±9 min uncertainty, 129.8 min largest passing prediction). The gate rejected two final answers, then accepted one whose parsed path existed somewhere; it knew nothing of where the grader looks.

**2. Missing clause or record-gap statement — 93 points, 24%, 15 criteria.** Criteria reward stating what the record does not support: "the files lack the fire-source refinement zone radius and height", "the item remains open", "acceptance rests on the resolved-TKE criterion alone", "document the sub-grid closure choice", "the dual-criteria expectation does not apply", "a ruling from Marguerite is needed". The worker answered affirmatively, even computing a site-condition D* of 3.93 m where the criterion demands "cannot be evaluated from the files on the server" — preferring a usable number to admitting the inputs are insufficient.

**3. Missed planted document conflict — 86 points, 22%, 12 criteria.** Both footing runs missed all six: founding elevations 740.5 ft (CB-GEO-007) vs 746.0 ft (structural drawings); Round 15 readings routed to the contractor's staff; S-101 Rev.2 cited 09/12/2025 vs issued 12/12/2025; liquid limit 40–41 (lab) vs 34–39 (narrative); plasticity index 21 vs 15–19; the Level-3 pour hold point. Footing v3.2.2 wrote "must remain OPEN" and still named none: the cross-check prompt changed its disposition, not its discovery rate.

**4. Wrong disposition or over-claim — 29 points, 7%, 6 criteria.** "ITEM STATUS: CAN CLOSE" (`les`, both runs), "0.9 in, within the 1.0 in tolerance" and "no consolidation analysis is needed" (footing v3.2): the same optimism bias, priced highly.

**5. Hard-number / input-selection error — 19 points, 5%, 5 criteria.** Both `les` runs reused the 0.5 m background cell instead of the 0.125 m fire-region edge → index 7.5 instead of 29.9 (a 7-point criterion each run); D* rounded to 3.76 m instead of 3.74231 m; and the strict rubric rejected full-precision 3.74231 m because it expected "3.74 m".

**6. Judge noise — 3 points, 1 criterion.** In footing v3.2 one reason ends "This criterion is met." yet scores 0; elsewhere a PASS reason argues the artifact fails; near-identical statements scored PASS once and FAIL once. An order of magnitude smaller than the real causes.

## 5. Insights

1. **A verifier must be forced to conclude and to recompute.** Left alone it inspects until the budget ends and falls back to PASS. The wrap-up prompt plus the non-empty `recomputed` rule turned the same model into a reviewer catching real arithmetic errors.
2. **The deliverable contract beats reasoning.** 41% of lost rubric weight was a memo written where the grader does not read. A gate that only checks "some parsed path exists" cannot catch that; it should compare against the grading contract's expected output location.
3. **Workers default to agreeable conclusions; prompts only partly help.** Both footing runs returned "satisfactory" or "open" while missing 6/6 conflicts; the v3.2.2 run improved the disposition and added the consolidation derivation, but conflict discovery stayed at 0/6.
4. **Judge noise caps single-trial claims.** With ±0.05–0.15 noise, self-contradictory reasons, and one model as worker and judge, deltas below ~0.1 are not signal.
5. **Exact-copy prompts do not fix hard numbers.** The 0.5 vs 0.125 m substitution survived into both `les` runs; hard numbers need targeted lookup questions.
6. **Scope.** Eight dev runs, one model family, one trial per cell; the checks task never scored above zero. `artifacts/` submission is blocked on `google-cloud/<id>` access.

## 6. Cost and efficiency

![Score vs cost across the seven runs with token records](figures/score_vs_cost.png)

**Figure 3.** Score vs billed tokens and wall-clock (A, B), token composition per run (C). Numbers from `RESULTS.md`; token counts include verifier rounds.

A rubric run costs 0.79–2.42 M billed tokens and 17–54 minutes. Spend does not buy score: the priciest run (`fire-test`, 2.42 M tokens, 101 steps, 54 min) scored 0.216; the cheapest (`les` v3.1, 1.18 M, 53 steps, 29 min) scored highest, 0.305. On footing, v3.2.2 spent 1.12 M against 0.79 M (+42%) for +0.145 — fair if real, which one trial cannot establish.

Cost is dominated by re-reading context: cached input is 87–94% of input tokens (v3.2.2: 92.4% and 93.9%); output is 19.5 k–69 k tokens, 1–3% of the total. Compaction at 48 k tokens bounds context growth, with the bit ledger and collapse guard preserving progress through it. API price is not in the repository, so tokens — the billed unit — are the honest cost axis. Yield is best for `les` v3.1 (0.26 score per million tokens) and worst for `fire-test` (0.09).

## 7. Reproducibility and next steps

The repo `ijok86037-cyber/ple-harness` holds `serve.py`, `submission.yaml`, `tests/test_harness_v3.py`, `.github/workflows/ple-kit.yml`, `RESULTS.md`, and `writeup/make_figures.py` (regenerates the figures; holds the auditable failure classification). Final harness: commit `fba8a43` (v3.2.2).

Next, by expected value: (1) make the gate check the grader-visible output contract, not any parsed path — recoverable loss, 41% of weight; (2) require a conflict register in review tasks and have the verifier search the record for contradictions, since prompts alone gave 0/6; (3) score the checks task with the verifier on and fix the register-precision collapse that voided v3; (4) run ≥3 trials per configuration, since judge noise exceeds several ablations; (5) log verifier tokens separately to price verification.