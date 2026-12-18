# Don't let the agent say "done": nudges, a deliverable gate and a recomputing verifier for Physical-Engineering's Last Exam

**Team lex-ple-harness · final harness v3.5 (`d7d8d71`) · Kaggle Writeup**

**TL;DR.** PLE grades engineering documents, not chat answers. Failures were rarely "the model cannot do the physics": the worker ran out of steps with no deliverable, wrote it where the grader does not look, said *can close* over planted conflicts, or reused a nearby number. We added four harness-only mechanisms around an unchanged ReAct worker — deliverable nudges, a final-answer gate, an independent read-only verifier that must inspect and recompute before PASS, and an out-of-context state ledger — resolved the output contract against the session workdir (v3.3), turned rate limits into a wait (v3.4), and fixed ten defects an independent review found in the harness (v3.5). Rubric dev runs moved from 0 to 0.097–0.305; once the memo reached the grader, `fire-test` scored 26/48 criteria (0.236). The largest remaining loss is no longer plumbing: statements the memo should make and does not.

## 1. Problem

PLE gives an agent a container with an instruction and messy records (PDF, DOCX, XLSX, CSV, DXF, IFC) and asks for an engineering deliverable; grading is hidden. One dev task (`wind-diaphragm-shear`) uses 36 hard check families (22 hard; register precision below 0.60 voids the register); the others use a weighted LLM rubric (`portable_weighted_rubric_equivalent`) whose criteria state what a reviewer should say — "names the conflict between the two founding elevations", "recomputes D* from the raw inputs".

The starter harness was a bare ReAct loop (`bash`, `read_file`, `write_file`, `edit_file`, task MCP tools). Run 1 (deepseek-v4-pro) spent 25 steps then died on a quota error with no `submission.zip`. Brief: change only the harness, stay model-agnostic, make the worker spend tokens on checking. All dev runs used `ple-kit.yml` on GitHub Actions (`host_mode=false`, `trials=1`, `attempts=1`); worker and judge are SiliconFlow `deepseek-ai/DeepSeek-V3.2` except run 1. `submission.yaml` declares a `google-cloud/<id>` model for the final submission.

## 2. Design

![Architecture of one task attempt in lex-ple-harness v3.5](figures/architecture.png)

**Figure 1.** One attempt: worker loop, injections, gate, verifier, version ladder.

**Deliverable nudge.** At tool rounds 8/20/40/80, if no deliverable exists, a reminder is appended to the newest tool result: write a rough complete version now, improve it in place (fired at rounds 8 and 20 in `fire-test` v3.3).

**Deliverable gate and output contract.** On a final answer without a tool call, the gate checks parsed deliverable paths: exists, non-empty, `zip` opens; otherwise the answer is rejected (max twice). v3.3 added the grader's contract: a relative `output/` resolves against the session workdir (e.g. `/app/files/output`, not `/app/output`), and a directory counts when it holds a non-empty file.

**Independent verifier.** With ≥600 s left, a fresh read-only loop (`bash`, `read_file` only) sees the instruction (≤14 k chars) and state; ≤24 steps, 600 s, with a wrap-up prompt at budget − 4 since v3.2.1. Its prompt is a grading-contract checklist: extract every deliverable, schema and grading rule; open each deliverable with python3 and compare headers, sheets, counts, values; recompute every key number from the raw inputs digit by digit into a `recomputed` list; hunt fabricated citations and superseded revisions. PASS requires inspection and a substantive `recomputed` list; "when in doubt, FAIL" with ≤8 issues; a FAIL returns a numbered defect list to the worker (≤2 rounds).

**State outside the context.** A bit ledger (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) is echoed as `[state]`; when compaction replaces old turns with notes, a collapse guard re-injects dropped paths and facts (29 in `fire-test` v3.2, 9 in `engineers-estimate`). The worker prompt adds: compute with code; write every deliverable early where the task asks; copy source numbers exactly (digits, unit, file and page); review tasks must cross-check documents, name every conflict, and never write "can close" with one unresolved.

**v3.4–v3.5.** v3.4 turns a 429 rate limit into a wait ladder (5, 15, 30, 60, 120 s, then every 120 s while task time remains) instead of a crash. v3.5 applies an independent code review of v3.3 — 12 ranked findings (2 High, 3 Medium, 5 Low, 1 Info, 1 trivial), ten fixed with 9 new regression tests (17/17 pass). Both High findings were harness failures of the kind the harness hunts: a verifier tool call with a wrong argument name raised `TypeError` out of `verify()` and killed the run (F1); a nested `{"verdict": "PASS"}` inside a FAIL's notes overrode the outer verdict (F2). F3 stopped unparsable verdicts becoming a silent PASS; F4/F4b took deliverable parsing from 18/29 to 29/29 dev tasks (`footing` had parsed to `[]`, leaving its gate, nudge and verifier state inert); F6 made the recompute gate require substance; F5, F7–F10 fixed `./output/`, stale time-left, state restore and collapse-guard noise.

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
|9|v3.2.2 `fba8a43`|eng-estimate|rubric|0.0652|3/10 · 3/46|160|3,777,889|5065|
|10|v3.3 `635316c`|fire-test|rubric|0.2356|26/48 · 49/208|46|995,663|1415|

**Table 1.** Dev runs of record, verbatim from `RESULTS.md` (run IDs listed there). Total tokens = input + output, verifier rounds included. A further dispatch (`solar3`, v3.2.2) crashed on the TPM limit at request 4 (0.000) when run concurrently with run 10.

## 3. Results and ablation

**Getting a deliverable (v1 → v3, `wind-diaphragm-shear`, checks-graded).** v1 died with no submission. v2 (nudge + gate) produced a 40.7 kB `submission.zip`, 9 sheets, a 77-row register mostly wrong: 0.000. v3 added the verifier and ledger, but register precision 0.20 voided the register → 0.000. No checks run scored above zero; this task is process evidence only.

**Rubric tasks (runs 4–10).** All seven scored above zero. `footing` moved most: 0.0968 (5/17, 6/62) → 0.2419 (9/17, 15/62) — the wrap-up prompt made the verifier conclude, the worker prompt demanded cross-checking; its PASS was earned (`inspected=20, python=True, recomputed=True`), and the memo flipped from "VERIFIED AS SATISFACTORY" to "cannot be closed / must remain OPEN". `les` fell (0.305 → 0.146): two FAIL rounds with real recomputation (D* 3.76 vs 3.74231 m; site shift 4.9% vs 2.4%), yet dx stayed 0.5 m. `engineers-estimate` (v3.2.2) cost most and scored least, 0.0652 (3/46): 160 steps, 84 min, 3.78 M tokens; its verifier spent two FAIL rounds on a 0.33 CY float nit and a subtotal it had itself doubled (2,553,868 vs 1,276,934). The output-contract fix shows in `fire-test`: 0.2163 (13/48) with the memo outside the candidate set → 0.2356 (26/48, 49/208) with 9 files collected from `/app/files/output` (54,053 chars). That run also shows the harness is not verification: the worker crashed on a 429 at step 46, after deliverables, before the verifier — 0.2356 is an unverified score; v3.4 turns that crash into a wait. Single trials, ±0.05–0.15 judge noise, two changes at once: directional, not causal.

## 4. Failure analysis

![Dev-set failure decomposition: weighted rubric points lost per run and per cause](figures/failure_decomposition.png)

**Figure 2.** All 103 failed criteria across the seven rubric runs (103 of 168; 595 of 750 weight points lost); weights from each task's rubric JSON; classification in `writeup/make_figures.py`.

**1. Deliverable not captured — 163 points, 27%, 35 criteria (all `fire-test` v3.2).** The memo was written under `/app/output`; the grader's candidate is the world-diffed `output/` tree (`agent produced no output/ directory`), so the judge saw only `FINAL_MESSAGE.md` (2,181 chars). v3.3 fixed the contract; in run 10 all 9 files arrived and this class vanished.

**2. Missing statement — 271 points, 46%, 41 criteria.** Criteria reward stating what the record does not support: "the files lack the fire-source refinement zone radius and height". `fire-test` v3.3 loses 155 points here — 20 of its 22 failed criteria say the memo "does not state" or "does not contain" the required statement (through-wall bias shared by both heat paths, 10 pts; inherited bias non-conservative; checklist items 2, 3, 4, 5, 7, 9, 10 open). `engineers-estimate` adds 23: items 2.36 (10 EA), 2.38 ($15,083.70), 2.03, 2.30 and the basin access ramp are absent.

**3. Missed planted conflict — 86 points, 14%, 12 criteria (both `footing` runs).** Both missed all six: founding elevations 740.5 vs 746.0 ft; Round 15 readings routed to the contractor's staff; S-101 Rev.2 cited 09/12/2025 vs issued 12/12/2025; liquid limit 40–41 vs 34–39; plasticity index 21 vs 15–19; the Level-3 hold point. "Must remain OPEN" changed the disposition, not the discovery rate.

**4. Wrong disposition or conclusion — 33 points, 6%, 7 criteria.** "ITEM STATUS: CAN CLOSE" (`les`, both runs); "0.9 in, within the 1.0 in tolerance" and "no consolidation analysis is needed" (`footing` v3.2); `fire-test` v3.3 answers "NO MATCH" where the rubric expects a parameter-by-parameter match to the certified assembly.

**5. Hard-number or input-selection error — 39 points, 7%, 7 criteria.** dx = 0.5 m background cell instead of the 0.125 m fire-region edge → index 7.5 vs 29.9 (`les`, both runs); D* 3.76 vs 3.74231 m; in `engineers-estimate` the bond $5,360,000 vs $5,384,000 and Section 2 subtotal $1,280,102.75 vs $1,303,717.70 (20 points).

**6. Judge noise — 3 points, 1 criterion.** One `footing` reason ends "This criterion is met." yet scores 0; elsewhere near-identical statements scored PASS once and FAIL once.

## 5. Insights

1. **Force the verifier to conclude and recompute.** Left alone it inspects until the budget ends and falls back to PASS; the wrap-up prompt plus a non-empty `recomputed` rule made the same model catch real arithmetic errors.
2. **The deliverable contract beats reasoning.** 41% of lost weight in the 5-run view was one wrong output root; resolved against the workdir, 9 files landed and 35 criteria became answerable — a gate checking only "some parsed path exists" cannot catch that.
3. **Workers default to agreeable conclusions.** Both `footing` runs returned "satisfactory" or "open" while missing 6/6 conflicts; the v3.2.2 prompt improved the disposition, not the discovery rate.
4. **Harnesses fail the way agents fail — audit your own parser.** The review found a nested verdict that turns FAIL into PASS, a recompute gate satisfiable by `["x"]`, a deliverable parser blind to 11 of 29 tasks. Ten of 12 findings are fixed; the directory-gate trade-off (F11) is left open.
5. **Judge noise caps single-trial claims.** With ±0.05–0.15 noise and one model as worker and judge, deltas below ~0.1 are not signal.
6. **Scope.** Seven rubric runs, three checks runs, one model family, one trial per cell; the checks task never scored above zero; dev judge model `deepseek-ai/DeepSeek-V3.2` (SiliconFlow).

## 6. Cost and efficiency

![Score vs cost across the nine runs with token records](figures/score_vs_cost.png)

**Figure 3.** Score vs billed tokens and wall-clock (A, B), token composition per run (C). From `RESULTS.md`; tokens include verifier rounds.

A rubric run costs 0.79–3.78 M billed tokens and 17–84 minutes. Spend does not buy score: the priciest run (`engineers-estimate` v3.2.2, 3.78 M tokens, 160 steps, 84 min) scored 0.065; the cheapest (`footing` v3.2, 0.79 M) 0.097; `les` v3.1 (1.18 M, 29 min) scored highest, 0.305. On `footing`, v3.2.2 spent 1.12 M against 0.79 M (+42%) for +0.145 — fair if real, which one trial cannot establish. Cached input is 87–95% of input tokens; output is 19.5 k–69 k tokens, 1.7–3.8% of the total. Compaction at 48 k bounds context growth; ledger and collapse guard preserve progress. Tokens, the billed unit, are the honest cost axis (API price is not in the repo). Yield is best for `les` v3.1 (0.26 per million tokens), worst for `engineers-estimate` (0.017).

## 7. Reproducibility and next steps

The repo `ijok86037-cyber/ple-harness` holds `serve.py`, `submission.yaml`, `tests/` (17 tests), `.github/workflows/ple-kit.yml`, `RESULTS.md`, `fixes/`, `analysis/` and `writeup/make_figures.py` (regenerates the figures and holds the failure classification). Final harness: commit `d7d8d71` (v3.5).

Next, by expected value: (1) require a conflict register in review tasks and have the verifier search the record for contradictions (prompts alone gave 0/6); (2) have the verifier test the memo against the statements a reviewer would demand — the largest bucket (46%) is missing statements, 20 of 22 in `fire-test` are "does not state"; (3) score the checks task with the verifier on and fix the register-precision collapse; (4) run ≥3 trials per configuration, since judge noise exceeds several ablations; (5) log verifier tokens separately.

---

<!-- 合并说明（不属于正文，交付 writeup/ 前删除本段）：本稿是把 writeup/WRITEUP.md 刷新到 v3.5 + runs 9/10 的草稿，配套 make_figures.py 与三张图在 assist/writeup_v35/。合并前请：① 在文首第一行放最终提交 commit 的 40 位 SHA；② 确认该 commit 的 submission.yaml 的 model_api 是 11 个 google-cloud/<id> 之一，且 kit check / artifacts 通过；③ solar4（v3.4, run 50228665200）出分后按 RESULTS.md 追加第 11 行并在 §3/§6 补一句；④ 若 submission.yaml 的模型不是 glm-5.2，改 §1 末句。 -->