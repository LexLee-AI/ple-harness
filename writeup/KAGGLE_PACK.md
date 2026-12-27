# Kaggle submission text pack — lex-ple-harness Writeup (v6.7)

Source of truth: `writeup/WRITEUP.md` (body = 1991 words counting the H1; the Project Description body pasted into Kaggle is 1978 words, 1979 with the 40-char SHA line; hard limit 2,000).
Everything below is copy-paste material for the Kaggle **Writeup** form.
Do not edit the numbers here by hand: edit `WRITEUP.md`; §4 below is a verbatim copy of its body
(without the H1 title) and must be re-copied if `WRITEUP.md` changes.

## 1. Form fields

| Field | Value (copy verbatim) | Limit | Length |
|---|---|---|---|
| **Title** | Daemons don't count: telemetry pitfalls and deliverable gates in a PLE harness | ≤80 | 78 |
| **Subtitle** | Separating harness telemetry from model behavior, plus syntax, guide-conversion and catalogue guards: QA dev 4/29 ≥0.60, mean 0.2106. | ≤140 | 133 |
| **Card and Thumbnail Image** | `writeup/cover_560x280.png` (560×280, upload as-is) | 560×280 | — |
| **Submission Track** | competition track (PLE Writeup) — pick from the form dropdown | — | — |
| **Project Links** | `https://github.com/LexLee-AI/ple-harness` | 1 link | — |

## 2. Top-of-writeup commit SHA

Kaggle asks for the 40-character SHA of the submitted commit **at the top of the Writeup**.
Put this line as the first line of the Project Description (before the team line):

```
<FINAL_MASTER_SHA_40 — git -C ple-main rev-parse origin/master at paste time>
```

At paste time take `git -C ple-main rev-parse origin/master` (40 hex) after the writeup PR is merged.
Text references: submitted tree = master (serve.py lineage from `5888e0a`); sweep harness tree `9d3af53`,
serve.py `68f39326` (disclosed in §4 of the text).

## 3. Media gallery — 3 required images + Table 1 as an image

Upload the 3 required images in the order the competition lists them (architecture → score-vs-cost → failure breakdown);
the captions keep the figure numbers used in the text (Figure 2 = failure decomposition, Figure 3 = score-vs-cost).

| # | File | Caption to paste under the image |
|---|---|---|
| 1 | `figures/architecture_v5.png` | Figure 1 — Architecture of one task attempt (v5 drawing): worker ReAct loop, deliverable nudge, answer gate, the **v4 rubric layer** of §2 (requirements ledger → direct answers block → blind auditor ≤2 rounds → hard checks M3–M7 → convergence mode), read-only verifier that inspects and recomputes before PASS, in-job proxy (gemini-4-neon/-judge → nemotron-3.5-lightning-30b-a3b). |
| 2 | `figures/score_vs_cost.png` | Figure 3 — Score vs cost on the 29-task dev sweep: reward vs prompt tokens (A, log scale; dashed line at 2.5 M, no task above it scores over 0.269), reward vs steps (B), and mean reward by prompt-token budget bin (C). |
| 3 | `figures/failure_decomposition.png` | Figure 2 — Failure decomposition, 29 dev tasks: left, failed rubric criteria (14 tasks; 867/1,159 pts) by reason — missing statement 684 (79%), wrong disposition 119 (14%), missed conflict 44 (5%), hard number 20 (2%); right, 15 hard-graded tasks. |
| (4) | `figures/run_table.png` | Table 1 — The 29-task dev sweep (numbers verbatim from RESULTS_S2.md): task, grading, reward, steps, prompt tokens (M), cached %, completion tokens (k); summary row mean reward 0.1354, 3,100 steps, 191.5 M prompt. |

Table 1 is an image so the word count does not depend on how the editor counts table cells
(body = 1991 words counting the H1; without H1 the pasted description body is 1978 words,
1979 with the 40-char SHA line).
The older ablation figures stay in `figures/` as `ablation_*.png` (runs 1–13); they are not in the
gallery and are referenced only through `RESULTS.md`.

## 4. Project Description — paste paragraph by paragraph

Paste the blocks below in order into the rich-text editor. **H1 goes into the Title field**, so the description
starts with the team line. `##` headings map to Heading-2. Table 1 is an image (`figures/run_table.png`), inserted
where the text has `![Table 1](figures/run_table.png)`; the three required figures follow their `![...](figures/...)` lines.
There are **no markdown tables** left in the text: if the editor only allows images already in the Media
Gallery, upload `run_table.png` as a 4th gallery item and insert it inline from there.

<!-- BEGIN DESCRIPTION -->
**Team lex-ple-harness · v6.7 · Apache-2.0**

**TL;DR.** PLE grades engineering deliverables, not chat answers. We first misread our own telemetry: raw taskbridge traces mix harness-internal state reads with model tool calls, so a naive count blamed 400–600 "model helper reads" that were mostly the harness reading its own helpers and ledger files. After separating the two, the actionable failures are different: early syntax death, retyping supplied guides instead of converting them, missing numbered conditions in memos, and inventing product combinations absent from the catalogue. We added harness-only guards around an unchanged ReAct worker: syntax-repair mode and rewrite phase, a large-read preview, a helper-source stub for model-visible reads, archive-contract checks, programmatic converter, exact-catalogue, and review-coverage hints. The latest QA dev scoreboard reaches **4/29 tasks ≥0.60**, mean **0.2106** (sum 6.106), up from the earlier full sweep's 0.1354; the shipped `artifacts/` are still that earlier sweep and are disclosed as such.

## 1. Problem

PLE gives an agent a container with one instruction and messy project records (PDF, DOCX, XLSX, CSV, DXF, IFC) and asks for an engineering deliverable; grading is hidden. The public dev set has 29 tasks: 14 weighted LLM rubrics, 12 hard check families, 3 checks-judge. The held-out set has 56 tasks, each run three times, 6 h per attempt, 2 CPU / 4 GB RAM. Rubric criteria ask for specific statements — "names the conflict between the two founding elevations" — so a confident memo that never names the gap scores zero. Hard-check tasks require a parseable, code-compliant deliverable, so a correct idea in a malformed document also scores zero.

The starter harness was a bare ReAct loop (`bash`, `read_file`, `write_file`, `edit_file`, MCP tools). Run 1 spent 25 steps and died with no `submission.zip`. Our brief: change only the harness, stay model-agnostic, and spend tokens on checking rather than typing.

## 2. Harness architecture

**One loop, four base mechanisms.** `serve.py` speaks the OpenAI chat API with tools; the worker sees the instruction, a `[state]` line and tool results. A **deliverable nudge** fires at tool rounds 8/20/40/80 with no deliverable: write a rough complete version now, improve it in place. A **final-answer gate** parses deliverable paths on a tool-free answer and checks exists / non-empty / `zip` opens, rejecting at most twice. An **independent verifier** — a fresh read-only loop with `bash` and `read_file` only — sees the instruction and state, must return a verdict with a substantive `recomputed` list, and bounces up to twice. A **bit ledger** (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) survives compaction.

**v4 rubric layer.** A requirements ledger extracts ≤16 quoted asks; the worker answers A1..An in a numbered `## Direct answers` block; a fresh-context blind auditor quotes each satisfying sentence and bounces gaps for ≤2 rounds. Hard checks M3–M7 (conflict, register, truth, contract, budget) bounce ≤8 defects; convergence caps at 12 M prompt tokens / $45 nominal.

**v6 deliverable guards.** New deterministic checks target failures that wasted whole attempts:

- **Syntax repair mode and rewrite phase** (P1-56/61): syntax errors are caught after each tool round; during repair only a direct edit/write of the exact failing script, `py_compile`, or a bounded read of that script is allowed, and one 3-round rewrite window is granted near the cap.
- **Large-read preview** (P1-63): a model `read_file` of ≥24 kB and >220 lines without an explicit window returns the first 200 lines plus an `offset=201` pointer instead of the whole file.
- **Helper-source stub** (P1-64): if the model calls `read_file` on `hc_probe.py`, `hc_ifc_run.py` or `hc_mep.py` in the run state directory, it gets a short invocation stub instead of the 23–130 kB source; the prompt says `DO NOT rewrite or read helper source; invoke directly`.
- **Guide converter hint** (P1-60/62/65): supplied `.SEC`/XML/`.txt`/`.md`/`.docx` guides must be parsed and converted programmatically, never manually retyped or condensed.
- **Catalogue selection hint** (P1-66): every chosen member, gage, fastener or model must be an exact catalogue row, checked by a scripted lookup before writing.
- **Review coverage hint** (P1-67): on review, resubmittal, comment-letter, condition or tracker tasks, the worker is told to enumerate every numbered condition/item across all governing documents, build a coverage table, and answer in the memo body itself rather than only in a working file.
- **Verification verdict hint** (P1-68): on design-verification memos, the worker is told to recompute every submitted check against the record, state what can and cannot be carried forward, trace consequences to the release decision, and not default to "adequate" or "verified" when evidence is missing.
- **Revision-change audit hint** (P1-69): when a submittal has a numbered or supplemented revision, the worker must diff the prior and current revisions, test every changed value against the underlying record (a designer claim is not proof), recompute affected checks, and flag new dewatering, uplift, heave, permanent-work or temporary-support risks.
- **Agency-condition primacy hint** (P1-70): on approval-letter, permit, development-standards or resubmittal tasks, written agency conditions control over applicant or consultant emails; a required agency determination stays pending until issued in writing.
- **Verifier review-coverage audit** (P1-71): on review/resubmittal/approval tasks the independent verifier must scan all supplied PDFs/DOCX/XLSX for numbered conditions, check that each appears with a disposition in the deliverable, and fail if an applicant email overrides a pending agency determination.
- **Condition completeness audit** (P1-72): the independent verifier requires each numbered condition to state the requirement, responsible owner and effect on the final decision.
- **Archive contract check** (P1-59): when the instruction demands `specs/`, a root-level docx without `specs/` is reported as `C_WRONG_PATH`.

**Budget.** An attempt is 21,600 s; a verifier round caps at 600 s and starts only with ≥600 s left; 180 s is held back for the final message.

**Model-agnostic.** Nothing is compiled in: `serve.py` reads `MODEL_BASE_URL` or `OPENAI_BASE_URL`, `MODEL_API_KEY` or `OPENAI_API_KEY`, and `MODEL_NAME`. The verifier calls the `…-judge` alias with its own key.

## 3. Why a container and a host proxy

The grader owns the container: it copies the repo to `/opt/harness`, runs the `serve` command from `submission.yaml`, and expects the process to bind `0.0.0.0:$PORT` within 120 s. Stage 2 injects the model endpoint, key and id, and blocks custom keys, external servers and web search; a `google-cloud/<id>` entry therefore carries no `model_base_url` and no key — the harness reads only injected variables.

Our dev loop keeps that contract, swapping only the endpoint. An in-job LiteLLM proxy on the runner (`0.0.0.0:4000`) publishes two aliases, `gemini-4-neon` and `gemini-4-neon-judge` — named after the declared `model_api` id, though the dev upstream is `nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build, personal key), worker and judge alike; the declared `google-cloud/gemini-4-neon` runs only on the official Stage-2 server. Inside the container `localhost` is the container, not the runner, so `serve.py` rewrites loopback to `host.docker.internal:4000`; the verifier's container reaches the judge through the Docker bridge gateway. Egress is allowlisted to that port, so "the harness may talk to a model, and nothing else" is enforced, not promised.

## 4. Telemetry pitfall: counting daemons as the model

Harbor's `trajectory.json` is a raw taskbridge trace, not a transcript of model-issued tools. In the completed landscape run on commit `48d94dd`, the trace contains **476 steps and 355 `read_file` operations** — 93 reads each of `hc_probe.py`, `hc_ifc_run.py` and `hc_mep.py`, plus 73 of `direct_answers.md`. Those look like a model looping on helper source. They are not: only **3** `read_file` operations target project files (`memo`, `tracker`), while 352 are harness-internal `read_state`/helper calls, plus 16 internal helper runs logged as `exec`; the model actually issued 83 shell commands through `exec`. Its measured model usage is 5.01 M prompt tokens, 111 k completion, 4.49 M cached, and the run finished at the same reward 0.077922 as before P1-64. Treating raw trace counts as model behavior is a measurement bug.

## 5. Failure evidence that survives the correction

**Manual retyping destroys guide fidelity.** On the division canary (`52073866154`, `810d7eb`), the worker wrote six DOCX files (253 kB zip), but only one of four required sections was scored: `fidelity_coverage=0.576`, `length_ratio=0.71`; the other three had fidelity 0.004–0.043 and length ratios 0.08–0.24, all rejected as "not an edited guide specification". The model had summarised the guide instead of converting it. P1-65 requires an extraction script over every text node and a length/coverage verification before editing.

**Silent omission dominates rubric loss.** On landscape, the memo omitted an entire numbered condition and most rubric criteria; the raw session count says nothing about that. The requirements ledger and blind auditor exist to quote a satisfying sentence for every ask, but they cannot invent a missing condition the model never enumerated; P1-67 now adds a deterministic "enumerate every numbered condition/item in each governing document and give a disposition" checklist hint for review and resubmittal tasks.

**Domain errors survive even with time.** Offset canary (`52075242601`) ended at 0.0 with `ERR_VALIDATE` and 558 schema violations, first `IfcCrossProduct(axis, refdirection).Magnitude > 0.0`; foundation (`0.096875`) had every pad's angular distortion exceed 1/500 and cost far above the certified bound; roof (`0.100`) failed with "no catalogue combination" for every check; division scored `0.006299` from one weakly covered section. P1-66 targets the catalogue row error; P1-64 covers model-visible helper reads as defense in depth.

## 6. Results

**Latest QA dev scoreboard (v48, 2026-12-28, `agent/qa-scoreboard` @ `72f1608`; errata `7752c16`).** 4/29 tasks reach ≥0.60, mean 0.210562665446, sum 6.106317297937 (gap 11.293682702063); this is the current four-task count, not a claim that PLE is finished. The prior 29-task sweep (`9d3af53`) shipped usable artifacts for all 29 tasks with mean 0.1354 (rubric 0.2326, hard checks 0.0472, checks-judge 0.0350).

**Latest completed canaries (QA v48).** On the `48d94dd` batch, landscape repeated 0.077922 (5.01 M prompt), foundation 0.000000 and division-26 0.000000 (four guide specs rejected; 16,381 s). A data-center canary on `fd29b21` ended 0.000000 (EXTRACTION_FAILED: no IfcBuilding; 16,621 s). P1-67/P1-70 landscape stayed 0.077922 (6/77) and never opened the Conditions of Approval PDF. P1-71 landscape scored **0.142857 (11/77)**: the audit added the Comprehensive Planning determination and sealed-planting-plan items (5 points), though Condition 14 remained under-covered. P1-72 landscape (`52139212062` @`0ac84d55`) scored **0.233766 (18/77)**: added idx7+8 for 10 points (application window closed 10/28/2026; next available ETAB 12/16/2026), lost idx12 for 3 points, net +7 vs P1-71 11/77; Condition 14 is still missing. v48 carries roof-deck 0.057143, MEP 0.000000, LV-cable 0.029610, and retains shoring 0.590164 (72/122; needs 74/122 for ≥0.60) because both shoring canaries (`52092985257`/`52109645060`) were unmeasured grader timeouts (judge timed out after 840 s), not capability zeros. The offset canary (`52086127193`) ended 0.0 with `ERR_EXEC` (`make_direction()` missing `rz`, 1,305 steps); the final eor shard was also an unmeasured grader failure (2,958 s).

**Controlled ablation.** Two arms share one harness tree (`e50f288`), worker, judge and four rubric tasks: on mean 0.491912 vs off 0.620108 (Δ −0.1282), 2/4 improved, 1 INVALID; rubric judge noise is ±0.05–0.15, so no causal layer effect is claimed before grid v2.

## 7. Compliance evidence and reproducibility

Repo `LexLee-AI/ple-harness`: `serve.py`, `submission.yaml`, `tests/`, `.github/workflows/ple-kit.yml`, `RESULTS.md`, `RESULTS_S2.md`, and `writeup/`. `python3 -m kit validate ../ple-harness` reports `ok: lex-ple-harness, google-cloud/gemini-4-neon; egress none`; `kit artifacts` reads 29/29 usable tree entries (warnings disclose files differing from the export on four tasks). The shipped `artifacts/` remain the earlier sweep's trees (tree `9d3af53`, serve.py `68f39326`); the submitted tree adds the later guard lineage through `0ac84d55` (P1-72), so the artifacts are transparently older than the harness and are not claimed as reproduced by it. The earlier container `kit check` (`50277671015`) passed build/model/listen/smoke with the official allowlist; current checks run via the workflow. The harness stays model-agnostic and uses only injected endpoint/key/id variables.

## 8. Cost and efficiency

The 29-task sweep spent 195.3 M model tokens over 3,100 steps (191.5 M prompt, 91.9% cached; 107 steps and 6.60 M prompt per task). Accuracy peaked at 2–4 M prompt tokens (0.364, n=5), fell beyond 8 M (0.027, n=8), and no task above 2.5 M scored over 0.269 (ρ(reward,prompt)=−0.62). Raw step counts include internal helper/state operations and must not be used as model-effort proxies; report model API tokens, model-issued tool counts and raw trace counts separately. The corrected accounting is itself a harness result: it prevents optimising a phantom helper loop while missing the real rubric and schema failures.
<!-- END DESCRIPTION -->

## 5. Pre-submit checklist

Kaggle form checklist (all 6 must be green before *Submit* enables):
- [ ] Basic Details (Title ≤80, filled — 78 chars)
- [ ] Subtitle (≤140, filled — 133 chars)
- [ ] Card and Thumbnail Image (`writeup/cover_560x280.png`)
- [ ] Submission Track (selected)
- [ ] Project Description (pasted; the form counter must read ≤2,000 words — body is 1961 words without the H1 / SHA line, 1962 with the SHA line, 1974 counting the H1; Table 1 is the image `figures/run_table.png`, no markdown table in the text)
- [ ] Project Links (`https://github.com/LexLee-AI/ple-harness`)

Content checks before the lead presses Submit:
- [ ] Top line of description = 40-char SHA of the **final** master commit (take `git rev-parse origin/master` at paste time).
- [ ] That commit has `submission.yaml` (`model_api: google-cloud/gemini-4-neon`), `serve.py`, LICENSE, and the `stage2-artifacts` branch @ `164c3be` carries the 29 unpacked `artifacts/` trees (`manifest.json` tasks=29, mean 0.1354; `kit artifacts` 29/29; `verify_artifacts.py --expect-tasks 29` PASS).
  - [ ] **OPEN (QA C3/C4)**: that manifest still declares `google-cloud/gemma-4-26b`. Before final submit either re-export the 29 artifacts under `model_alias=gemini-4-neon` (manifest.model_api -> gemini-4-neon, `verify_artifacts.py --expect-tasks 29` PASS) or record the known risk in issue #4; never present the `verify_artifacts` B item as model-identity evidence (QA C8).
- [x] `submission.yaml` `model_api` is `google-cloud/gemini-4-neon` (D-01, 2586a97 / PR #16, merged in PR #18); header comments updated; env kept at 65536 / 200000 / high.
- [ ] Dev judge model is stated in the text: worker and judge are both `nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build, personal key) behind the in-job LiteLLM proxy aliases `gemini-4-neon` / `gemini-4-neon-judge`; these aliases are named after the declared `model_api` id but are dev stand-ins; the declared `google-cloud/gemini-4-neon` runs only on the official Stage-2 server (§3, §4, §6).
- [x] Cross-model qwen runs landed (50426084506: footing 0.8387, fill-compaction 0.2593; 50426095348: backfeed 0.1639, shoring 0.4016); four-pair table in §6 (Nemotron 0.160 → qwen 0.416, 4-0-0). Those runs used the pre-D-01 `gemma-4-26b` alias; D-01 only renamed the alias, upstream unchanged.
- [x] v4 rubric layer: G1 **not passed** on the clean 4-task rerun — 2/4 improved (backfeed 0.049→0.082, shoring 0.131→0.754; fill-compaction 0.074→0.028 and footing 0.387→0.129 regressed), 4-sum 0.9929 < 1.0416, Δmean +0.0878 < +0.10 (runs 50463916023 / 50479388143 / 50490260705; QA §24.4: fill VALID, backfeed / shoring / run C footing all VALID-C (QA 13:50Z, #4 7868172627; run C: 0/151 429s, real memo graded, convergence ON after DA patch 2/2) → G1 = FAIL confirmed by QA). Per pre-registered stop-loss the `<!-- TBD:G1 -->` placeholder paragraph was deleted from §6 and KAGGLE_PACK §4 re-synced; the writeup makes no v4 claim in either direction (2 up / 2 down; neither "G1 passed / v4 effective" nor "v4 ineffective").
- [x] v4 hard-check layer + budget gate: §2 v4 layer paragraph now describes ledger ≤16 quoted asks, direct answers A1..An, blind auditor ≤2 rounds, hard checks M3–M7 bounce ≤8 defects, and convergence caps at 12 M prompt tokens / $45 nominal (serve.py defaults; PR #44 → agent/v4-serve 8a15c74). The "Budget." sentence (21,600 s attempt / 600 s verifier round / 180 s holdback) is unchanged by #44.
- [x] **Claim redlines** (lead 14:50Z #4 7868291097 / QA; do not write these anywhere in the submission text): (1) never cite run A footing **1.0** — it graded a 3.6 kB fallback stub, judge false positive 17/17; (2) the 0.3871 baseline is gemma worker + gemma judge while runs A/B/C are gemini worker + gemini judge — cross-model / cross-judge reference only, never present as a like-for-like delta; (3) the wrong A7 sentence ("900 psf exceeds … 1,900 psf") was worker-authored (the DA block mirrors the memo text verbatim); the harness only mirrored it and replaced the block at wrap-up — not a harness-written error; (4) 4-task × single-run is an underpowered design; G1 = FAIL stands (2/4, Δmean +0.0878), no "G1 passed" / "v4 effective" claim; §6 now reports the controlled grid v2 NO-SIGNAL readout (2/4 improved, 1 INVALID; lead 05:03Z directive); no positive v4 claim.
- [ ] §5 kit-check log is from run 50277671015 under the pre-D-01 `gemma-4-26b` dev alias (annotated in the text); one `kit check` on the final tree showing the `gemini-4-neon` entry is still required (QA C2).
- [x] Figure 1 = `figures/architecture_v5.png` (v5 drawing: v4 rubric + hard-check layer, gemini-4-neon/-judge aliases, convergence mode; reviewed `c0a7e59`); upload THIS image to the gallery and paste the §3 row-1 caption.
- [x] Word count re-checked after v6.7 sync: 1978 words without H1, 1979 with the 40-char SHA line, 1991 counting the H1 (limit 2,000).
- [ ] Do not click Submit until the lead says so.
