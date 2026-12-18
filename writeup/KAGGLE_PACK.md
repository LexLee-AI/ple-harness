# Kaggle submission text pack — lex-ple-harness Writeup (v3.6)

Source of truth: `writeup/WRITEUP.md` (body = 1950 words counting the H1 and headings conservatively; the Project Description body pasted into Kaggle is 1931 words, 1932 with the 40-char SHA line; hard limit 2,000).
Everything below is copy-paste material for the Kaggle **New Writeup** form.
Do not edit the numbers here by hand: edit `WRITEUP.md`; §4 below is a verbatim copy of its body
(without the H1 title and the HTML comment) and must be re-copied if `WRITEUP.md` changes.

## 1. Form fields

| Field | Value (copy verbatim) | Limit | Length |
|---|---|---|---|
| **Title** | Don't let the agent say "done": nudges, a gate, a recomputing verifier for PLE | ≤80 | 78 |
| **Subtitle** | Harness-only nudges, a gate and a verifier forced to recompute: PLE rubric dev scores 0 → 0.097–0.305; every loss classified. | ≤140 | 125 |
| **Card and Thumbnail Image** | `writeup/cover_560x280.png` (560×280, upload as-is) | 560×280 | — |
| **Submission Track** | competition track (PLE Writeup) — pick from the form dropdown | — | — |
| **Project Links** | `https://github.com/ijok86037-cyber/ple-harness` | 1 link | — |

## 2. Top-of-writeup commit SHA

Kaggle asks for the 40-character SHA of the submitted commit **at the top of the Writeup**.
Put this line as the first line of the Project Description (before the team line):

```
TODO: 40-char SHA of the FINAL submission commit (after the last artifacts run)
```

Candidate as of this pack: `e18045c7854804bde446276cf9bfe76570197b3c` (= `e18045c`, v3.6).
If master moves (new RESULTS.md row or a further fix), replace with `git rev-parse <short>` and
update the short SHA inside the text (it appears in the team line and in §8).

## 3. Media gallery — 3 required images + Table 1 as an image

Upload the 3 required images in the order the competition lists them (architecture → score-vs-cost → failure breakdown);
the captions keep the figure numbers used in the text (Figure 2 = failure decomposition, Figure 3 = score-vs-cost).

| # | File | Caption to paste under the image |
|---|---|---|
| 1 | `figures/architecture.png` | **Figure 1 — Architecture of one task attempt in lex-ple-harness v3.6:** worker ReAct loop, harness injections (deliverable nudge, `[state]` line, continue prompt), deliverable gate, independent read-only verifier forced to inspect and recompute before PASS, and the 11-step version ladder v1 → v3.6 (v3.6 = `google-cloud/glm-5.2` via in-job LiteLLM proxy). |
| 2 | `figures/score_vs_cost.png` | **Figure 3 — Score vs cost across the 9 logged runs with token records:** score vs billed tokens (A), score vs wall-clock (B), and token composition per run (C; cached input is 87–95% of input tokens). |
| 3 | `figures/failure_decomposition.png` | **Figure 2 — Failure decomposition across the 7 rubric-graded dev runs:** 103 of 168 criteria failed and 595 of 750 weight points were lost, split per run (A) and by cause (B): missing statement 271 pts (41 criteria), uncaptured deliverable 163 (35), missed planted conflict 86 (12), hard number / input selection 39 (7), wrong disposition 33 (7), judge noise 3 (1). |
| (4) | `figures/run_table.png` | **Table 1 — Dev runs of record (numbers verbatim from `RESULTS.md`):** 10 runs, 9 columns (#, harness, task, grading, score, criteria/weight, steps, total tokens, wall s). Referenced **inline** in the Project Description where the text has `![Table 1](figures/run_table.png)` (after the §2 v3.3–v3.6 paragraph). If the editor only allows images that were uploaded to the gallery, upload it too (4th gallery item); otherwise keep the gallery at the 3 required images and insert this one inline. |

Table 1 is an image so the word count does not depend on how the editor counts table cells
(body = 1950 words under both the whitespace count and the table-expanded count, counting the H1;
without H1 the pasted description body is 1931 words, 1932 with the 40-char SHA line).

## 4. Project Description — paste paragraph by paragraph

Paste the blocks below in order into the rich-text editor. **H1 goes into the Title field**, so the description
starts with the team line. `##` headings map to Heading-2. Table 1 is an image (`figures/run_table.png`), inserted
where the text has `![Table 1](figures/run_table.png)`; the three required figures follow their `![...](figures/...)` lines.
There are **no markdown tables** left in the text: if the editor only allows images already in the Media
Gallery, upload `run_table.png` as a 4th gallery item and insert it inline from there.

<!-- BEGIN DESCRIPTION -->
**Team lex-ple-harness · final harness v3.6 (`e18045c`) · Kaggle Writeup**

**TL;DR.** PLE grades engineering documents, not chat answers. Failures were rarely "the model cannot do the physics": the worker ran out of steps with no deliverable, wrote it where the grader does not look, said *can close* over planted conflicts, or reused a nearby number. We added four harness-only mechanisms around an unchanged ReAct worker — deliverable nudges, a final-answer gate, an independent read-only verifier forced to inspect and recompute before PASS, and an out-of-context state ledger — resolved the output contract against the session workdir (v3.3), turned rate limits into a wait (v3.4), fixed ten defects an independent review found in the harness (v3.5), and declared `google-cloud/glm-5.2` as the submission model, served in-job from SiliconFlow's `zai-org/GLM-5.2` (v3.6). Rubric dev runs moved from 0 to 0.097–0.305; once the memo reached the grader, `fire-test` scored 26/48 criteria (0.236). The largest remaining loss is no longer plumbing.

## 1. Problem

PLE gives an agent a container with an instruction and messy records (PDF, DOCX, XLSX, CSV, DXF, IFC) and asks for an engineering deliverable; grading is hidden. One dev task (`wind-diaphragm-shear`) uses 36 hard check families (22 hard; register precision below 0.60 voids the register); the others use a weighted LLM rubric (`portable_weighted_rubric_equivalent`) whose criteria state what a reviewer should say — "names the conflict between the two founding elevations", "recomputes D* from the raw inputs".

The starter harness was a bare ReAct loop (`bash`, `read_file`, `write_file`, `edit_file`, MCP tools). Run 1 spent 25 steps then died on a quota error with no `submission.zip`. Brief: change only the harness, stay model-agnostic, make the worker spend tokens on checking. Runs 1–10 used `ple-kit.yml` on GitHub Actions (`host_mode=false`, `trials=1`, `attempts=1`): SiliconFlow `deepseek-ai/DeepSeek-V3.2` as worker and judge, except run 1 (Bailian `deepseek-v4-pro`). The submission-model run sets `google-cloud/glm-5.2` with `host_mode=true` + in-job proxy (GLM-5.2 worker; judge `deepseek-ai/DeepSeek-V3.2`). `submission.yaml` declares `google-cloud/glm-5.2`.

## 2. Design

![Architecture of one attempt, v3.6](figures/architecture.png)

**Figure 1.** One attempt: worker loop, injections, gate, verifier, version ladder.

**Deliverable nudge.** At tool rounds 8/20/40/80, if no deliverable exists, a reminder is appended to the newest tool result: write a rough complete version now, improve it in place (fired at rounds 8 and 20 in `fire-test` v3.3).

**Deliverable gate.** On a final answer without a tool call, the gate checks parsed deliverable paths: exists, non-empty, `zip` opens; else reject (max twice).

**Independent verifier.** With ≥600 s left, a fresh read-only loop (`bash`, `read_file` only) sees the instruction (≤14 k chars) and state; ≤24 steps, 600 s, wrap-up at budget − 4 (v3.2.1). Checklist: extract every deliverable, schema and grading rule; open each deliverable with python3 and compare headers, sheets, counts, values; recompute key numbers from raw inputs into a `recomputed` list; hunt fabricated citations and superseded revisions. PASS needs inspection and a substantive `recomputed` list; "when in doubt, FAIL" with ≤8 issues; FAIL returns numbered defects to the worker (≤2 rounds).

**State outside the context.** A bit ledger (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) is echoed as `[state]`; when compaction replaces old turns with notes, a collapse guard re-injects dropped paths and facts (29 in `fire-test` v3.2, 9 in `engineers-estimate`). Worker prompt: compute with code; write deliverables early where asked; copy source numbers exactly (digits, unit, file, page); review tasks must cross-check documents, name every conflict, never write "can close" with one unresolved.

**v3.3–v3.6.** v3.3 resolves a relative `output/` against the session workdir (e.g. `/app/files/output`) and counts a directory holding a non-empty file. v3.4 turns a 429 into a wait ladder (5, 15, 30, 60, 120 s, then every 120 s while time remains) instead of a crash. v3.5 applies an independent code review (12 findings, 2 High): ten fixed plus 9 regression tests (17/17 pass). Both High findings were harness failures of the kind the harness hunts: a verifier tool call with a wrong argument name raised `TypeError` out of `verify()` and killed the run (F1); a nested `{"verdict": "PASS"}` inside a FAIL's notes overrode the outer verdict (F2). F3 stopped unparsable verdicts becoming a silent PASS; F4/F4b took deliverable parsing from 18/29 to 29/29 dev tasks; F6 made the recompute gate require substance. v3.6 switches `submission.yaml` to `google-cloud/glm-5.2` and starts an in-job LiteLLM proxy serving `glm-5.2` from SiliconFlow `zai-org/GLM-5.2`; the dev judge is SiliconFlow `deepseek-ai/DeepSeek-V3.2`.

![Table 1](figures/run_table.png)


**Table 1.** Dev runs of record, verbatim from `RESULTS.md` (run IDs there). Total tokens = input + output, verifier rounds included. A further dispatch (`solar3`, v3.2.2) crashed on the TPM limit at request 4 (0.000), concurrent with run 10.

## 3. Results and ablation

**Getting a deliverable (v1 → v3, `wind-diaphragm-shear`, checks-graded).** v1 died with no submission. v2 (nudge + gate) produced a 40.7 kB `submission.zip`, 9 sheets, a 77-row register mostly wrong: 0.000. v3 added the verifier and ledger, but register precision 0.20 voided the register → 0.000. No checks run scored above zero.

**Rubric tasks (runs 4–10).** All seven scored above zero. `footing` moved most: 0.0968 (5/17, 6/62) → 0.2419 (9/17, 15/62): the wrap-up prompt made the verifier conclude, the worker prompt demanded cross-checking; its PASS was earned (`inspected=20, python=True, recomputed=True`), and the memo flipped from "VERIFIED AS SATISFACTORY" to "cannot be closed / must remain OPEN". `les` fell (0.305 → 0.146): two FAIL rounds with real recomputation (D* 3.76 vs 3.74231 m; site shift 4.9% vs 2.4%), yet dx stayed 0.5 m. `engineers-estimate` (v3.2.2) cost most and scored least, 0.0652 (3/46): 160 steps, 84 min, 3.78 M tokens; its verifier spent two FAIL rounds on a 0.33 CY float nit and a subtotal it had doubled (2,553,868 vs 1,276,934). `fire-test` shows the output-contract fix: 0.2163 (13/48) with the memo outside the candidate set → 0.2356 (26/48, 49/208) with 9 files collected from `/app/files/output` (54,053 chars). It is also unverified: the worker crashed on a 429 at step 46, after deliverables, before the verifier; v3.4 turns that crash into a wait. Single trials, ±0.05–0.15 judge noise, two changes at once: directional, not causal.

## 4. Walkthrough: `fire-test-validation-memo` — engineer vs agent

The task asks for a validation memo: did the E119 companion CFD simulation (S = 131 min) validate against the certified furnace test? **A licensed engineer** reads the validation procedure for the certified value D and the acceptance criterion; takes D = 118 min, E = S − D = +13 min; compares |E| with 10%·D = 11.8 min and the ±9 min uncertainty; backs out the largest passing S (129.8 min); then states what the exercise does not establish, who may act on the rating, and the checklist disposition.

**The agent** (v3.3, 46 steps, 1,415 s, 0.996 M tokens) read the same records and wrote a 9-file, 54 kB memo package. The numeric chain is right (D, S, E, 11.8, ±9, 129.8 min), as are the 45 min separation, 85 vs 91 °C and the rights sentence ("Only Ironwood (certifying PE) is entitled to act on the rating"): 26/48 criteria, 49/208 points. **It fell short on 22 criteria (159/208): 20 say the memo "does not state/contain"** the through-wall-physics bias shared by both heat paths (10 pts), that the inherited bias is non-conservative, that the field-mean lag rules out the steel tie as sole cause, the corrective scope, that model fidelity remains unestablished, or that no run identifier exists. It answered what was asked and stopped; what separated pass from fail was reading the procedure's definition of the criterion and stating the limits of the evidence.

## 5. Failure analysis

![Failure decomposition](figures/failure_decomposition.png)

**Figure 2.** All 103 failed criteria across the seven rubric runs (103 of 168; 595 of 750 weight points lost); weights from each task's rubric JSON; classification in `writeup/make_figures.py`.

**1. Deliverable not captured — 163 pts, 27%, 35 criteria (`fire-test` v3.2 only).** The memo was written under `/app/output`; the grader's candidate is the world-diffed `output/` tree, so the judge saw only `FINAL_MESSAGE.md` (2,181 chars). v3.3 fixed the contract: run 10 delivered 9 files.

**2. Missing statement — 271 pts, 46%, 41 criteria.** Criteria reward stating what the record does not support. `fire-test` v3.3 loses 155 here — 20 of 22 failed criteria say the memo "does not state/contain" the required statement (e.g. through-wall bias shared by both heat paths, 10 pts). `engineers-estimate` adds 23: items 2.36, 2.38, 2.03, 2.30 and the basin access ramp absent.

**3. Missed planted conflict — 86 pts, 14%, 12 criteria (both `footing` runs).** Both missed all six: founding elevations 740.5 vs 746.0 ft; Round 15 readings routed to the contractor's staff; S-101 Rev.2 dated 09/12/2025 vs issued 12/12/2025; liquid limit 40–41 vs 34–39; plasticity index 21 vs 15–19; the Level-3 hold point.

**4. Wrong disposition or conclusion — 33 pts, 6%, 7 criteria.** "ITEM STATUS: CAN CLOSE" (`les`, both); "0.9 in, within the 1.0 in tolerance" and "no consolidation analysis needed" (`footing` v3.2); "NO MATCH" where the rubric expects a parameter-by-parameter match (`fire-test` v3.3).

**5. Hard number / input selection — 39 pts, 7%, 7 criteria.** dx = 0.5 m background cell instead of the 0.125 m fire-region edge (index 7.5 vs 29.9, `les`, both); D* 3.76 vs 3.74231 m; `engineers-estimate` bond $5,360,000 vs $5,384,000 and Section 2 subtotal $1,280,102.75 vs $1,303,717.70.

**6. Judge noise — 3 pts, 1 criterion.** One `footing` reason ends "This criterion is met." yet scores 0.

## 6. Insights

1. **Force the verifier to conclude and recompute.** Left alone it inspects until the budget ends and falls back to PASS; the wrap-up prompt plus a non-empty `recomputed` rule made the same model catch real arithmetic errors.
2. **The deliverable contract beats reasoning.** 27% of lost weight (163 of 595 points) was one wrong output root; resolved against the workdir, 9 files landed and 35 criteria became answerable.
3. **Workers default to agreeable conclusions.** Both `footing` runs returned "satisfactory" or "open" while missing 6/6 conflicts; the v3.2.2 prompt improved the disposition, not the discovery rate.
4. **Harnesses fail the way agents fail — audit your own parser.** The review found a nested verdict that turns FAIL into PASS, a recompute gate satisfiable by `["x"]`, a deliverable parser blind to 11 of 29 tasks.
5. **Scope.** Seven rubric runs, three checks runs, one model family, one trial per cell; judge noise (±0.05–0.15) exceeds several ablations; dev judge model `deepseek-ai/DeepSeek-V3.2` (SiliconFlow).

## 7. Cost and efficiency

![Score vs cost](figures/score_vs_cost.png)

**Figure 3.** Score vs billed tokens and wall-clock (A, B), token composition per run (C). From `RESULTS.md`; tokens include verifier rounds.

A rubric run costs 0.79–3.78 M billed tokens and 17–84 minutes. Spend does not buy score: the priciest run (`engineers-estimate`, 3.78 M tokens) scored 0.065; the cheapest (`footing` v3.2, 0.79 M) 0.097; `les` v3.1 (1.18 M) scored highest, 0.305. On `footing`, +42% tokens bought +0.145 (one trial, not causal). Cached input is 87–95% of input tokens; output is 19.5 k–69 k tokens, 1.7–3.8% of the total. Tokens are the honest cost axis (API prices are not in the repo). Yield is best for `les` v3.1 (0.26 per million tokens), worst for `engineers-estimate` (0.017).

## 8. Reproducibility and next steps

The repo `ijok86037-cyber/ple-harness` holds `serve.py`, `submission.yaml`, `tests/` (17 tests), `.github/workflows/ple-kit.yml`, `RESULTS.md`, `fixes/`, `analysis/`, `writeup/make_figures.py` (figures, classification). Final harness: commit `e18045c` (v3.6).

Next, by expected value: (1) require a conflict register in review tasks and have the verifier search the record for contradictions (prompts alone gave 0/6); (2) have the verifier test the memo against the statements a reviewer would demand — the largest bucket (46%) is missing statements, 20 of 22 in `fire-test` are "does not state"; (3) score the checks task with the verifier on and fix the register-precision collapse; (4) run ≥3 trials per configuration, since judge noise exceeds several ablations; (5) log verifier tokens separately.
<!-- END DESCRIPTION -->

## 5. Pre-submit checklist

Kaggle form checklist (all 6 must be green before *Submit* enables):
- [ ] Basic Details (Title ≤80, filled)
- [ ] Subtitle (≤140, filled)
- [ ] Card and Thumbnail Image (`writeup/cover_560x280.png`)
- [ ] Submission Track (selected)
- [ ] Project Description (pasted; the form counter must read ≤2,000 words — our description body is 1931 words, 1932 with the 1 SHA line, 1950 counting the H1 conservatively; Table 1 is the image `figures/run_table.png`, no markdown table left in the text)
- [ ] Project Links (`https://github.com/ijok86037-cyber/ple-harness`)

Content checks before the lead presses Submit:
- [ ] Top line of description = 40-char SHA of the **final** commit (not `e18045c` blindly — confirm with lead).
- [ ] That commit has `submission.yaml` (`model_api: google-cloud/glm-5.2`), `serve.py`, LICENSE, unpacked `artifacts/`
      produced by `uv run python eval/run.py`, and passes `uv run python -m kit check` + `kit artifacts`.
- [ ] Dev judge model is stated in the text: SiliconFlow `deepseek-ai/DeepSeek-V3.2` (§2 last paragraph, §6 item 5).
- [ ] If `solar4` / glm-5.2 smoke results are added, RESULTS.md row and the §3/§7 sentence match.
- [ ] HTML comment at the end of WRITEUP.md (合并说明) is **not** pasted (this pack already strips it).
- [ ] Do not click Submit until the lead says so.
