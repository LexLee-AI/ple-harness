# Kaggle submission text pack — lex-ple-harness Writeup (v6.9)

Source of truth: `writeup/WRITEUP.md` (body = 1999 words counting the H1; the Project Description body pasted into Kaggle is 1986 words, 1987 with the 40-char SHA line; hard limit 2,000).
Everything below is copy-paste material for the Kaggle **Writeup** form.
Do not edit the numbers here by hand: edit `WRITEUP.md`; §4 below is a verbatim copy of its body
(without the H1 title) and must be re-copied if `WRITEUP.md` changes.

## 1. Form fields

| Field | Value (copy verbatim) | Limit | Length |
|---|---|---|---|
| **Title** | Daemons don't count: telemetry pitfalls and deliverable gates in a PLE harness | ≤80 | 78 |
| **Subtitle** | Separating harness telemetry from model behavior, plus deliverable guards: fresh committed dev 9/29 tasks at or above 0.60, mean 0.3204. | ≤140 | 136 |
| **Card and Thumbnail Image** | `writeup/cover_560x280.png` (560×280, upload as-is) | 560×280 | — |
| **Submission Track** | competition track (PLE Writeup) — pick from the form dropdown | — | — |
| **Project Links** | `https://github.com/LexLee-AI/ple-harness` | 1 link | — |

## 2. Top-of-writeup commit SHA

Kaggle asks for the 40-character SHA of the submitted commit **at the top of the Writeup**.
Put this line as the first line of the Project Description (before the team line):

```
0279a962cbc1e1e8f263adf7186f8cab94a59046
```

Final submitted SHA at freeze: `0279a962cbc1e1e8f263adf7186f8cab94a59046` (40 hex; branch `submission-refresh-20261231`, parent `33edc24`); final-tree kit check run `53245685589` passed on this SHA. If the submission reference changes, rerun the check and update this SHA.
Text references: submitted harness tree = `6d9bd46de9a6324f4fc19b966bcf2ca88cd07edb96a6b9a91fdedaf0a5c0c2bc` (unchanged from `0b5249d2`, lineage through P1-83);
committed `artifacts/` = 29 artifacts all at that tree (full sweep plus same-tree reruns) (manifest SHA256 `ba45e7d285b70fb9ede9428ebabc60053f916537a6278da9954f9afca0214d0d`, created 2027-01-01T18:48:31Z, mean 0.320423, 9/29 ≥0.60); the legacy sweep harness tree `9d3af53`
(`serve.py` `68f39326`; `stage2-artifacts` branch) is disclosed as historical in §4 of the text, not submitted.

## 3. Media gallery — 3 required images + Table 1 as an image

Upload the 3 required images in the order the competition lists them (architecture → score-vs-cost → failure breakdown);
the captions keep the figure numbers used in the text (Figure 2 = failure decomposition, Figure 3 = score-vs-cost).

| # | File | Caption to paste under the image |
|---|---|---|
| 1 | `figures/architecture_v5.png` | Figure 1 — Architecture of one task attempt (v5 drawing): worker ReAct loop, deliverable nudge, answer gate, the **v4 rubric layer** of §2 (requirements ledger → direct answers block → blind auditor ≤2 rounds → hard checks M3–M7 → convergence mode), read-only verifier that inspects and recomputes before PASS, in-job proxy (gemini-4-neon/-judge → nemotron-3.5-lightning-30b-a3b). |
| 2 | `figures/score_vs_cost.png` | Figure 3 — Score vs cost on the early 29-task dev sweep (not the current QA scoreboard): reward vs prompt tokens (A, log scale; dashed line at 2.5 M, no task above it scores over 0.269), reward vs steps (B), and mean reward by prompt-token budget bin (C). |
| 3 | `figures/failure_decomposition.png` | Figure 2 — Failure decomposition, early 29 dev tasks (not the current QA scoreboard): left, failed rubric criteria (14 tasks; 867/1,159 pts) by reason — missing statement 684 (79%), wrong disposition 119 (14%), missed conflict 44 (5%), hard number 20 (2%); right, 15 hard-graded tasks. |
| (4) | `figures/run_table.png` | Table 1 — The early 29-task dev sweep (numbers verbatim from RESULTS_S2.md; not the current QA scoreboard): task, grading, reward, steps, prompt tokens (M), cached %, completion tokens (k); summary row mean reward 0.1354, 3,100 steps, 191.5 M prompt. |

Table 1 is an image so the word count does not depend on how the editor counts table cells
(body = 1999 words counting the H1; without H1 the pasted description body is 1986 words,
1987 with the 40-char SHA line).
The older ablation figures stay in `figures/` as `ablation_*.png` (runs 1–13); they are not in the
gallery and are referenced only through `RESULTS.md`.

## 4. Project Description — paste paragraph by paragraph

Paste the blocks below in order into the rich-text editor. **H1 goes into the Title field**, so the description
starts with the team line. `##` headings map to Heading-2. Upload the three required figures and `run_table.png` to the Media Gallery.
The cross-model comparison in §6 is a Markdown table; if the editor does not render it, paste its rows as a plain-text block.

<!-- BEGIN DESCRIPTION -->
0279a962cbc1e1e8f263adf7186f8cab94a59046
**Team lex-ple-harness · v6.9 · Apache-2.0**

**TL;DR.** PLE grades engineering deliverables, not chat answers. Raw traces mix harness-internal reads with model calls: a naive count blamed 400–600 "model helper reads", mostly the harness reading its own helpers and ledger. After separating the two, the actionable failures are early syntax death, retyping supplied guides instead of converting them, missing numbered conditions in memos, and inventing catalogue combinations. We added harness-only guards around an unchanged ReAct worker: syntax-repair mode and rewrite phase, large-read preview, helper-source stub, archive-contract checks, programmatic converter, exact-catalogue and review-coverage hints, plus task-limited memo self-checks. The QA analysis-branch scoreboard (v60/v61) reaches **9/29 tasks ≥0.60**, mean **0.309210215769** (sum 8.967096257306). The committed `artifacts/` are 29 artifacts all from the submitted harness tree: **9/29 tasks ≥0.60**, mean **0.320423448276** (sum 9.29228); the legacy `stage2-artifacts` branch (0.1354) is not submitted.

## 1. Problem

PLE gives an agent a container with one instruction and messy project records (PDF, DOCX, XLSX, CSV, DXF, IFC) and asks for an engineering deliverable; grading is hidden. The public dev set has 29 tasks: 14 weighted LLM rubrics, 12 hard check families, 3 checks-judge. The held-out set has 56 tasks, each run three times, 6 h per attempt, 2 CPU / 4 GB RAM. Rubric criteria ask for specific statements — "names the conflict between the two founding elevations" — so a confident memo that never names the gap scores zero. Hard-check tasks require a parseable, code-compliant deliverable, so a correct idea in a malformed document also scores zero.

The starter harness was a ReAct loop (`bash`, `read_file`, `write_file`, `edit_file`, MCP tools). Run 1 spent 25 steps, dying with no `submission.zip`. Brief: change only the harness, stay model-agnostic, and spend tokens on checking rather than typing.

## 2. Harness architecture

**One loop, four base mechanisms.** `serve.py` speaks the OpenAI chat API with tools; the worker sees the instruction, a `[state]` line and tool results. A **deliverable nudge** fires at tool rounds 8/20/40/80 with no deliverable: write a rough complete version now, improve it in place. A **final-answer gate** parses deliverable paths on a tool-free answer and checks exists / non-empty / `zip` opens, rejecting at most twice. An **independent verifier** — a fresh read-only loop with `bash` and `read_file` only — must return a verdict with a substantive `recomputed` list, and bounces up to twice. A **bit ledger** (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) survives compaction.

**v4 rubric layer.** A requirements ledger extracts ≤16 quoted asks; the worker answers A1..An in a numbered `## Direct answers` block; a blind auditor quotes each satisfying sentence and bounces gaps for ≤2 rounds. Hard checks M3–M7 (conflict, register, truth, contract, budget) bounce ≤8 defects; convergence caps at 12 M prompt tokens / $45 nominal.

**v6 deliverable guards.** New deterministic checks target failures that wasted whole attempts:

- **Syntax repair mode and rewrite phase** (P1-56/61): syntax errors are caught after each tool round; during repair only a direct edit/write of the failing script, `py_compile`, or a bounded read is allowed, plus one 3-round rewrite window near the cap.
- **Large-read preview** (P1-63): a model `read_file` of ≥24 kB and >220 lines without an explicit window returns the first 200 lines plus an `offset=201` pointer.
- **Helper-source stub** (P1-64): a model `read_file` on `hc_probe.py`, `hc_ifc_run.py` or `hc_mep.py` gets a short invocation stub instead of the 23–130 kB source; the prompt says `DO NOT rewrite or read helper source; invoke directly`.
- **Guide converter and catalogue hints** (P1-60/62/65/66): supplied `.SEC`/XML/`.txt`/`.md`/`.docx` guides must be parsed and converted programmatically, never manually retyped or condensed; chosen catalogue items must be exact rows verified before writing.
- **Review, verification and revision hints** (P1-67/68/69/70): on review, resubmittal, comment-letter or tracker tasks, enumerate every numbered condition across governing documents, build a coverage table and answer in the memo body; on verification memos recompute every submitted check and do not default to "adequate" or "verified" when evidence is missing; on revised submittals diff prior and current revisions against the record; written agency conditions control over applicant or consultant emails.
- **Verifier audits and archive contract** (P1-59/71/72): the verifier scans all supplied PDFs/DOCX/XLSX for numbered conditions and requires requirement, responsible owner and effect on the final decision; an applicant email cannot override a pending agency determination. When the instruction demands `specs/`, a root-level docx without `specs/` is reported as `C_WRONG_PATH`.
- **Task-limited memo self-checks** (P1-74–P1-83): task-specific hard-cap gates cover approval chains, shoring, division-26 fidelity, footing settlement, solar-witness package/equipment/release-call/filing, solar-supplemental review and LES mesh resolution; each triggers only on its task and fail-closes on dirty or unreadable final notes.

**Budget.** An attempt is 21,600 s; a verifier round caps at 600 s and starts only with ≥600 s left; 180 s is held back for the final message.

**Model-agnostic.** Nothing is compiled in: `serve.py` reads `MODEL_BASE_URL` or `OPENAI_BASE_URL`, `MODEL_API_KEY` or `OPENAI_API_KEY`, and `MODEL_NAME`. The verifier calls the `…-judge` alias with its own key.

## 3. Why a container and a host proxy

The grader owns the container: it copies the repo to `/opt/harness`, runs the `serve` command from `submission.yaml`, and expects the process to bind `0.0.0.0:$PORT` within 120 s. Stage 2 injects the model endpoint, key and id, and blocks custom keys, external servers and web search; a `google-cloud/<id>` entry therefore carries no `model_base_url` and no key — the harness reads only injected variables.

Our dev loop swaps only the endpoint. An in-job LiteLLM proxy on the runner (`0.0.0.0:4000`) publishes two aliases, `gemini-4-neon` and `gemini-4-neon-judge` — named after the declared `model_api` id, though the dev upstream is `nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build, personal key), worker and judge alike; the declared `google-cloud/gemini-4-neon` runs only on the official Stage-2 server. Inside the container `localhost` is not the runner, so `serve.py` rewrites loopback to `host.docker.internal:4000`; the verifier reaches the judge through the Docker bridge gateway. Egress is allowlisted to that port, so "the harness may talk to a model, and nothing else" is enforced, not promised.

## 4. Telemetry pitfall: counting daemons as the model

Harbor's `trajectory.json` is a raw taskbridge trace, not a transcript of model-issued tools. In the completed landscape run on commit `48d94dd`, the trace contains **476 steps and 355 `read_file` operations** — 93 reads each of `hc_probe.py`, `hc_ifc_run.py` and `hc_mep.py`, plus 73 of `direct_answers.md`. Those look like a model looping on helper source. They are not: only **3** `read_file` operations target project files (`memo`, `tracker`), while 352 are harness-internal `read_state`/helper calls, plus 16 internal helper runs logged as `exec`; the model actually issued 83 shell commands through `exec`. Its measured model usage is 5.01 M prompt tokens, 111 k completion, 4.49 M cached, and the run finished at the same reward 0.077922 as before P1-64. Treating raw trace counts as model behavior is a measurement bug.

## 5. Failure evidence that survives the correction

**Licensed engineer vs harness, one dev task: division-26 guides.** A licensed engineer edits the issued specification clause-by-clause, preserving every section as a controlled contract document. On the division canary (`52073866154`, `810d7eb`), the worker instead summarised the guide: six DOCX files (253 kB zip), yet only one of four required sections scored (`fidelity_coverage=0.576`, `length_ratio=0.71`); the other three fell to fidelity 0.004–0.043 and length ratios 0.08–0.24, rejected as "not an edited guide specification". P1-65 now extracts every text node programmatically and verifies length/coverage before editing.

**Silent omission dominates rubric loss.** On landscape, the memo omitted an entire numbered condition and most rubric criteria. The requirements ledger and blind auditor quote a satisfying sentence for every ask, but cannot invent a missing condition the model never enumerated; P1-67 adds a deterministic "enumerate every numbered condition/item in each governing document and give a disposition" checklist hint for review and resubmittal tasks.

**Domain errors survive even with time.** Offset canary (`52075242601`) ended at 0.0 with `ERR_VALIDATE` and 558 schema violations, first `IfcCrossProduct(axis, refdirection).Magnitude > 0.0`; foundation (`0.096875`) had every pad's angular distortion exceed 1/500 and cost far above the certified bound; roof (`0.100`) failed with "no catalogue combination" for every check; division scored `0.006299` from one weakly covered section.

## 6. Results

**Committed fresh dev artifacts (2027-01-02, submitted harness tree `6d9bd46d`).** All 29 artifacts come from that tree (full sweep plus same-tree reruns): 9/29 tasks ≥0.60, sum 9.29228, mean 0.320423448276. Nine: fill-compaction-acceptance 1.000000, fire-test-validation-memo 1.000000, fire-solve-convergence 0.930233, pre-application-capacity-response 0.897436, les-mesh-resolution 0.865854, solar-supplemental-review 0.753247, footing-settlement-verification 0.741935, landscape-sheet-revision 0.662338 and emergency-spillway-check 0.621622. Every task tree matches the submitted harness tree.

**QA analysis-branch scoreboard (v61, 2026-12-30, `agent/p2-scoreboard-v61` @ `c5eefdf2d399070ba08a9ee1734d3067857efd92`; v60 29-task table; P1-84 canary `52592936635` QA readback).** 9/29 tasks reach ≥0.60: sum 8.967096257306, mean 0.309210215769, gap 8.432903742694. Rubric 14 tasks sum 8.440018089239 (gap 0.040018089239); checks 15 tasks sum 0.527078168067 (gap 8.472921831933). The nine passing tasks are fill-compaction-acceptance 1.000000, pre-application-capacity-response 0.948718, fire-solve-convergence 0.930233, shoring-design-verification 0.918033, les-mesh-resolution 0.865854 (QA-verified), solar-supplemental-review 0.831169 (QA-corrected; raw 0.818182), footing-settlement-verification 0.709677, emergency-spillway-check 0.702703 and landscape-sheet-revision 0.649351. This analysis branch is not the committed artifacts.

**Latest per-task canaries (QA v61).** P1-80 solar-supplemental-review `52362560802`: raw 63/77 = 0.818182, QA-corrected 64/77 = 0.831169. P1-83 `les-mesh-resolution` `52536908727` @`0b5249d2`: raw 71/82 = 0.865854 (11/14 criteria; QA-verified, no correction). P1-84 solar-witness-test-package `52592936635` @`daff7364`: raw 30/67 = 0.447761 (negative; below 41/67 gate; not retried).

**Cross-model comparison (qwen vs Nemotron).** With harness, tasks and judge fixed, only the worker model changes: `nvidia/nemotron-3.5-lightning-30b-a3b` for the sweep and `qwen/qwen4-35b-a3b` for a six-task v4 replay (both via NVIDIA Build hosted API; judge behind the `gemini-4-neon-judge` proxy alias). Table cells are reward scores; `—` means no v4 run.

| task | qwen v4 | qwen tip | Nemotron v4 @8a15c74 | Nemotron v3.8 sweep |
|---|---:|---|---:|---:|
| fill-compaction-acceptance | 0.611111 | 8a15c74 | 0.277778 | 0.0741 |
| shoring-design-verification | 0.368852 | 8a15c74 | 0.303279 INVALID | 0.1311 |
| footing-settlement-verification | 0.306452 | 8a15c74 | — | 0.3871 |
| fire-solve-convergence | 0.348837 | 8a15c74 | — | 0.9147 |
| pre-application-capacity-response | 0.794872 | 14f6ebb | 0.589744 | 0.6154 |
| solar-supplemental-review | 1.000000 | 14f6ebb | 0.025974 | 0.0519 |

Same-tip pairs are fill and shoring; pre-application and solar-supplemental were run on the newer `14f6ebb` qwen tree against the `8a15c74` Nemotron pin and are tip-confounded; footing and fire-solve have only the v3.8 sweep comparison. Aggregate qwen 6-task mean 0.571687 (Nemotron v3.8 same six 0.362383); qwen costs 46.12 M prompt tokens, 1,242 steps and nominal $147.90 (list-price accounting; real cash $0), with zero HTTP 429 responses.

**Controlled ablation.** Two arms share one harness tree (`e50f288`), worker, judge and four rubric tasks: on mean 0.491912 vs off 0.620108 (Δ −0.1282), 2/4 improved, 1 INVALID; rubric judge noise is ±0.05–0.15, so no causal layer effect is claimed before grid v2.

## 7. Compliance evidence and reproducibility

Repo `LexLee-AI/ple-harness`: `serve.py`, `submission.yaml`, `tests/`, `.github/workflows/ple-kit.yml`, `RESULTS.md`, `RESULTS_S2.md`, and `writeup/`. `python3 -m kit validate ../ple-harness` reports `ok: lex-ple-harness, google-cloud/gemini-4-neon; egress none`. The submitted commit is `0279a962cbc1e1e8f263adf7186f8cab94a59046` on branch `submission-refresh-20261231` (parent `33edc24`), with the harness tree unchanged at `6d9bd46de9a6324f4fc19b966bcf2ca88cd07edb96a6b9a91fdedaf0a5c0c2bc`. The committed `artifacts/` tree contains 29 task directories and `artifacts/manifest.json` (SHA256 `ba45e7d285b70fb9ede9428ebabc60053f916537a6278da9954f9afca0214d0d`; created 2027-01-01T18:48:31Z; `harness.model_api` `google-cloud/gemini-4-neon`, matching `submission.yaml`; harness commit `0b5249d2`; tree `6d9bd46d`; 29 tasks; re-computed mean 0.320423, 9/29 ≥0.60). `kit artifacts` reads 29/29 usable entries and discloses five task-diff warnings; all 29 task trees match the submitted harness tree.

**Final-tree kit check.** Completed `kit check` run `53245685589` @ submitted commit `0279a962cbc1e1e8f263adf7186f8cab94a59046` (2027-01-02 04:03Z→04:12Z) passed: files 192; build bundle 120 MiB in 19 s; model answered in 1.6 s; listen 1 s; smoke 309 s / 167 requests / 335,930 in / 23,453 out; mcp 12 s / 29 requests / 25,028 in / 694 out; artifacts 29/29 usable (five task-diff warnings); `ready to submit`.

## 8. Cost and efficiency

The early 29-task sweep spent 195.3 M model tokens over 3,100 steps (191.5 M prompt, 91.9% cached; 107 steps and 6.60 M prompt per task). Accuracy peaked at 2–4 M prompt tokens (0.364, n=5), fell beyond 8 M (0.027, n=8), and no task above 2.5 M scored over 0.269 (ρ(reward,prompt)=−0.62). Raw trace counts include internal helper/state operations; report model API tokens, model-issued tool counts and raw trace counts separately. This avoids optimising a phantom helper loop while missing rubric and schema failures.
<!-- END DESCRIPTION -->

## 5. Pre-submit checklist

Kaggle form checklist (all 6 must be green before *Submit* enables):
- [x] Basic Details (Title ≤80, filled — 78 chars)
- [x] Subtitle (≤140, filled — 136 chars)
- [x] Card and Thumbnail Image (`writeup/cover_560x280.png`)
- [x] Submission Track (selected)
- [x] Project Description (pasted; the form counter must read ≤2,000 words — body is 1986 words without the H1 / SHA line, 1987 with the SHA line, 1999 counting the H1; Table 1 is the image `figures/run_table.png`, plus one Markdown cross-model table in §6)
- [x] Project Links (`https://github.com/LexLee-AI/ple-harness`)

Content checks before the lead presses Submit:
- [x] Top line of description = 40-char SHA of the **submitted** commit: `0279a962cbc1e1e8f263adf7186f8cab94a59046` (branch `submission-refresh-20261231`, parent `33edc24`; final-tree kit check below).
- [x] That commit has `submission.yaml` (`model_api: google-cloud/gemini-4-neon`), `serve.py`, LICENSE; its committed `artifacts/manifest.json` (SHA256 `ba45e7d285b70fb9ede9428ebabc60053f916537a6278da9954f9afca0214d0d`; created 2027-01-01T18:48:31Z; harness commit `0b5249d2`; harness tree `6d9bd46d…`; `model_api: google-cloud/gemini-4-neon`; 29 tasks; all task trees match; re-computed mean 0.320423, 9/29 ≥0.60) lists 29 artifacts all produced under the submitted harness tree (full sweep plus same-tree reruns); `kit artifacts` reads 29/29 usable with five task-diff warnings. The legacy `stage2-artifacts` @ `164c3be` branch (`5e694ecc…` manifest; harness commit `9d3af53`; serve.py `68f39326`; `model_api: google-cloud/gemma-4-26b`; mean 0.1354) is **not** part of the submitted commit.
- [x] **Artifact freshness resolved**: every one of the 29 committed artifacts was produced under the submitted harness tree `6d9bd46d…`; no harness-tree mismatch or intermediate-export mismatch remains. Five task-diff warnings are disclosed in §7 (engineers-estimate-check, solar-witness-test-package, pre-application-capacity-response, permission-to-operate-memo, backfeed-energization-reply). Historical Issue #4 comment `8193995407` records the legacy `gemma-4-26b` risk; never present `verify_artifacts` B item as model-identity evidence (QA C8).
- [x] `submission.yaml` `model_api` is `google-cloud/gemini-4-neon` (D-01, 2586a97 / PR #16, merged in PR #18); header comments updated; env kept at 65536 / 200000 / high.
- [x] Dev judge model is stated in the text: worker and judge are both `nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build, personal key) behind the in-job LiteLLM proxy aliases `gemini-4-neon` / `gemini-4-neon-judge`; these aliases are named after the declared `model_api` id but are dev stand-ins; the declared `google-cloud/gemini-4-neon` runs only on the official Stage-2 server (§3, §6).
- [x] Cross-model qwen replay updated to v4 section: Q1 run `50578229094` and Q1B run `50588396248` (`qwen/qwen4-35b-a3b`, worker only; judge `gemini-4-neon-judge` alias); six-task table in §6 with same-tip pairs (fill, shoring), confounded newer-tip pairs (pre-application, solar-supplemental) and v3.8-only comparisons (footing, fire-solve) explicitly labelled; nominal $147.90 is list-price accounting, not cash spend.
- [x] v4 rubric layer: G1 **not passed**; §6 reports the controlled ablation readout (2/4 improved, 1 INVALID, on mean 0.491912 vs off 0.620108, Δ −0.1282), no positive v4 claim.
- [x] v4 hard-check layer + budget gate: §2 v4 layer paragraph describes ledger ≤16 quoted asks, direct answers A1..An, blind auditor ≤2 rounds, hard checks M3–M7 bounce ≤8 defects, and convergence caps at 12 M prompt tokens / $45 nominal; P1-74–P1-83 task-limited memo gates listed in §2.
- [x] **Claim redlines** (lead 14:50Z #4 7868291097 / QA; do not write these anywhere in the submission text): (1) never cite run A footing **1.0** — it graded a 3.6 kB fallback stub, judge false positive 17/17; (2) the 0.3871 baseline is gemma worker + gemma judge while runs A/B/C are gemini worker + gemini judge — cross-model / cross-judge reference only, never present as a like-for-like delta; (3) the wrong A7 sentence ("900 psf exceeds … 1,900 psf") was worker-authored (the DA block mirrors the memo text verbatim); the harness only mirrored it and replaced the block at wrap-up — not a harness-written error; (4) single-trial judge noise ±0.05–0.15, no causal layer effect claimed before grid v2.
- [x] Kit check history recorded: runs `50277671015`, `52123075275`, `52566244521` are superseded; final-tree run `53245685589` @ `0279a962cbc1e1e8f263adf7186f8cab94a59046` (created 2027-01-02T04:03:34Z, completed/success; files 192, artifacts 29/29 usable with five task-diff warnings, `ready to submit`).
- [x] **Final-tree kit check**: run `53245685589` @ `0279a962cbc1e1e8f263adf7186f8cab94a59046` completed/success; files 192, build bundle 120 MiB in 19 s, model 1.6 s, listen 1 s, smoke 309 s / 167 requests (335,930 in / 23,453 out), mcp 12 s / 29 requests (25,028 in / 694 out), artifacts 29/29 usable, `ready to submit`; paste-time 40-character SHA filled above.
- [x] Figure 1 = `figures/architecture_v5.png` (v5 drawing: v4 rubric + hard-check layer, gemini-4-neon/-judge aliases, convergence mode; reviewed `c0a7e59`); upload THIS image to the gallery and paste the §3 row-1 caption.
- [x] QA scoreboard v61/v60 (analysis branch, not committed artifacts): `agent/p2-scoreboard-v61` @ `c5eefdf2d399070ba08a9ee1734d3067857efd92`, `analysis/QA_29_TASK_SCOREBOARD.md` 291,481 B SHA256 `b568be6c936e9cb9b639fca45159ec9a30b983227977d46c94b9fc874095cdf8`; 9/29 ≥0.60, sum 8.967096257306, mean 0.309210215769, gap 8.432903742694; v60 table @ `5bc78b2b8df66b43d585c7664ad775e785996c9c`; P1-84 negative 30/67 = 0.447761 recorded, not retried.
- [x] Engineering Reasoning strengthened for the 2027-01-02 update: §5 now contrasts a licensed engineer's clause-by-clause edit of the issued division-26 guide with the worker's summarisation canary, then names the P1-65 converter fix.
- [x] Word count re-checked after 2027-01-02 update: 1986 words without H1, 1987 with the 40-char SHA line, 1999 counting the H1 (limit 2,000); Kaggle editor counter 1,964 words.
- [x] Live Kaggle readback after 2027-01-02 `Update Submission`: state `Submitted!`; reopened Edit form textarea byte-for-byte equals §4 (14,781 chars / 14,850 UTF-8 bytes, SHA256 `e6d51bec8fbd889313a1a59d851c99b02bca62b66bb01843f8416a6d55b9b783`); subtitle equals the 136-char string above; live copy `/home/user/Doubao/chats/38458675473057282/kaggle_desc_after_20270102.txt`.
- [x] Submitted and live readback verified; any further changes use in-place Update Submission and a fresh byte-for-byte readback.

## 6. Repository provenance note (added 2026-12-30 after QA review; not part of the Kaggle-submitted form)

- On 2027-01-02 the submission reference was refreshed to `0279a962cbc1e1e8f263adf7186f8cab94a59046` (branch `submission-refresh-20261231`, parent `33edc24…`): all 29 committed artifacts are at the unchanged harness tree `6d9bd46d…` (full sweep plus same-tree reruns for footing, shoring, fire-test-validation-memo and fire-solve-convergence); the body now reports the committed-artifact numbers (9/29 ≥0.60, mean 0.320423448276) alongside the separate QA analysis-branch v61/v60 scoreboard (9/29, mean 0.309210215769) and P1-84 negative canary. The earlier v59/v61 body snapshots and old intermediate export (`8922036f`, mean 0.219171, 3/29) are superseded.
- **v60 table:** `agent/qa-scoreboard` @ `5bc78b2b8df66b43d585c7664ad775e785996c9c`; file 286,252 B; SHA256 `b9297215960a08da1183a9a06535266edbe76730cc71f6419bb791094ef1f212`; 9/29 at or above 0.60, sum 8.967096257306, mean 0.309210215769, gap 8.432903742694; rubric sum 8.440018089239; checks sum 0.527078168067. P1-84 canary `52592936635` @ `daff7364` is recorded as negative (30/67 = 0.447761 < 41/67, defects=6, `final not accepted as clean`, not retried).
- The 40-char line `0279a962cbc1e1e8f263adf7186f8cab94a59046` identifies the submitted commit for kit check `53245685589`; `master` (post-submission P2 code and docs; its `artifacts/` is synced to the submitted manifest) is not part of the submitted commit. See `writeup/README.md` for the history and submission-reference rule.
- **v61** (`agent/p2-scoreboard-v61` @ `c5eefdf2d399070ba08a9ee1734d3067857efd92`; file 291,481 B; SHA256 `b568be6c936e9cb9b639fca45159ec9a30b983227977d46c94b9fc874095cdf8`) appends the P2 C1 FAIL / C2 stop-loss record without changing the v60 29-task table: 6 runs on tree `59f3fba5`, C1 conditions 1 and 3 FAIL, condition 2 not judgeable from run-side evidence, condition 4 PASS; no G2 entry and no new runs dispatched.
- Committed `artifacts/` are 29 artifacts all at harness tree `6d9bd46d…` (full sweep plus same-tree reruns; manifest `ba45e7d2…`, created 2027-01-01T18:48:31Z, `model_api: google-cloud/gemini-4-neon`, mean 0.320423, 9/29; all task trees match; five task-diff warnings). The legacy `stage2-artifacts` branch @ `164c3be` (`gemma-4-26b`, tree `9d3af53`, mean 0.1354) is not part of the submission.
