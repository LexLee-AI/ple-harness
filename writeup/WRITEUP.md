# Daemons don't count: telemetry pitfalls and deliverable gates in a PLE harness

**Team lex-ple-harness · v6.9 · Apache-2.0**

**TL;DR.** PLE grades engineering deliverables, not chat answers. Raw taskbridge traces mix harness-internal state reads with model tool calls: a naive count blamed 400–600 "model helper reads" that were mostly the harness reading its own helpers and ledger. After separating the two, the actionable failures are early syntax death, retyping supplied guides instead of converting them, missing numbered conditions in memos, and inventing catalogue combinations. We added harness-only guards around an unchanged ReAct worker: syntax-repair mode and rewrite phase, large-read preview, helper-source stub, archive-contract checks, programmatic converter, exact-catalogue and review-coverage hints, plus task-limited memo self-checks. The latest QA dev scoreboard (v60/v61) reaches **9/29 tasks ≥0.60**, mean **0.309210215769** (sum 8.967096257306). The committed `artifacts/` are an older intermediate export (mean 0.219171, 3/29 ≥0.60); the legacy `stage2-artifacts` branch (0.1354) is not submitted.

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

**Manual retyping destroys guide fidelity.** On the division canary (`52073866154`, `810d7eb`), the worker wrote six DOCX files (253 kB zip), but only one of four required sections was scored: `fidelity_coverage=0.576`, `length_ratio=0.71`; the other three had fidelity 0.004–0.043 and length ratios 0.08–0.24, all rejected as "not an edited guide specification". The model had summarised the guide instead of converting it. P1-65 requires an extraction script over every text node and a length/coverage verification before editing.

**Silent omission dominates rubric loss.** On landscape, the memo omitted an entire numbered condition and most rubric criteria. The requirements ledger and blind auditor quote a satisfying sentence for every ask, but cannot invent a missing condition the model never enumerated; P1-67 adds a deterministic "enumerate every numbered condition/item in each governing document and give a disposition" checklist hint for review and resubmittal tasks.

**Domain errors survive even with time.** Offset canary (`52075242601`) ended at 0.0 with `ERR_VALIDATE` and 558 schema violations, first `IfcCrossProduct(axis, refdirection).Magnitude > 0.0`; foundation (`0.096875`) had every pad's angular distortion exceed 1/500 and cost far above the certified bound; roof (`0.100`) failed with "no catalogue combination" for every check; division scored `0.006299` from one weakly covered section.

## 6. Results

**Latest QA dev scoreboard (v61, 2026-12-30, `agent/p2-scoreboard-v61` @ `c5eefdf2d399070ba08a9ee1734d3067857efd92`; v60 29-task table; P1-84 canary `52592936635` QA readback).** 9/29 tasks reach ≥0.60: sum 8.967096257306, mean 0.309210215769, gap 8.432903742694. Rubric 14 tasks sum 8.440018089239 (gap 0.040018089239); checks 15 tasks sum 0.527078168067 (gap 8.472921831933). The nine passing tasks are fill-compaction-acceptance 1.000000, pre-application-capacity-response 0.948718, fire-solve-convergence 0.930233, shoring-design-verification 0.918033, les-mesh-resolution 0.865854 (QA-verified), solar-supplemental-review 0.831169 (QA-corrected; raw 0.818182), footing-settlement-verification 0.709677, emergency-spillway-check 0.702703 and landscape-sheet-revision 0.649351. The legacy 29-task sweep (`9d3af53`) scored mean 0.1354; committed artifacts are an earlier intermediate export (`8922036f`; mean 0.219171, 3/29).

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

Repo `LexLee-AI/ple-harness`: `serve.py`, `submission.yaml`, `tests/`, `.github/workflows/ple-kit.yml`, `RESULTS.md`, `RESULTS_S2.md`, and `writeup/`. `python3 -m kit validate ../ple-harness` reports `ok: lex-ple-harness, google-cloud/gemini-4-neon; egress none`. The committed `artifacts/` tree contains 29 task directories and `artifacts/manifest.json` (SHA256 `4bf9cb9a5a9276eecd27e0414430057fb7e86635e201b4c35952ee4c30cdac68`; format 1; created 2026-12-21T04:38:55Z; `dev_set` `85ad6d96fbf76ee64d9fb6339b3bf342b07128a2ebadc0a10f008c95dac01a48`; `harness.model_api` `google-cloud/gemini-4-neon`, matching `submission.yaml`; harness commit `8922036f`; tree `b14528be1952667cf73623ce70efda21c85d75364658587dc79f4cd01776c16a`; 29 tasks; re-computed mean 0.219171, 3/29 ≥0.60). `kit artifacts` reads 29/29 usable entries; warnings disclose four task-diff warnings (solar-witness-test-package, pre-application-capacity-response, permission-to-operate-memo, backfeed-energization-reply). These artifacts are an intermediate export produced before the submitted harness `0b5249d2`; the legacy `stage2-artifacts` branch @`164c3be` (manifest `gemma-4-26b`; tree `9d3af53`; mean 0.1354) is not part of this submission.

**Final-tree kit check.** Completed `kit check` run `52566244521` @ submitted commit `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8` (2026-12-29 16:41:01Z→16:51:20Z) passed: `submission.yaml` lex-ple-harness google-cloud/gemini-4-neon egress none; files 192; build bundle 120 MiB in 23 s; model answered in 1.2 s; listen 1 s; smoke 267 s / 178 requests / 256,537 in / 12,729 out; mcp 55 s / 29 requests / 25,382 in / 1,282 out; artifacts 29/29 usable (the same four known task-diff warnings); `ready to submit`. The paste-time 40-char SHA line is `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8`; the committed-artifact/harness mismatch remains open in `KAGGLE_PACK.md`.

## 8. Cost and efficiency

The early 29-task sweep spent 195.3 M model tokens over 3,100 steps (191.5 M prompt, 91.9% cached; 107 steps and 6.60 M prompt per task). Accuracy peaked at 2–4 M prompt tokens (0.364, n=5), fell beyond 8 M (0.027, n=8), and no task above 2.5 M scored over 0.269 (ρ(reward,prompt)=−0.62). Raw trace counts include internal helper/state operations; report model API tokens, model-issued tool counts and raw trace counts separately. This avoids optimising a phantom helper loop while missing rubric and schema failures.

---

<!-- EDITORIAL NOTES (not part of the Kaggle-submitted body or word count) -->

**Repository provenance note added 2026-12-30 after QA review; updated 2026-12-31 (outside the submitted body).**

- This v6.9 text was first submitted to Kaggle at ~2026-12-30 01:50 GMT+8 with the **v59** snapshot. On 2026-12-31 a first edit changed only "final master" → "submitted commit"; a second edit (2026-12-31) corrected the body to the **v61/v60** scoreboard (9/29, mean 0.309210215769), added the P1-84 negative canary, and replaced the contradictory `stage2-artifacts`/0.1354/`gemma-4-26b` description with the committed `artifacts/` facts (intermediate export `8922036f`, mean 0.219171, 3/29; legacy `stage2-artifacts` branch explicitly not submitted). No submitted commit SHA, code, data or artifacts changed.
- **v60** (`agent/qa-scoreboard` @ `5bc78b2b8df66b43d585c7664ad775e785996c9c`, 286,252 B, SHA256 `b9297215960a08da1183a9a06535266edbe76730cc71f6419bb791094ef1f212`) remains the latest 29-task table: 9/29 at or above 0.60, sum 8.967096257306, mean 0.309210215769, gap 8.432903742694; rubric 14 tasks sum 8.440018089239; checks 15 tasks sum 0.527078168067. It records the P1-84 `solar-witness-test-package` canary `52592936635` @ `daff7364` as a negative result: 30/67 = 0.44776119402985076 < 41/67, 19 passed / 15 failed, defects=6, `final not accepted as clean`, no silent `accepted_summary`; it is not counted as passing and was not retried.
- **v61 is the current authoritative scoreboard**: `agent/p2-scoreboard-v61` @ `c5eefdf2d399070ba08a9ee1734d3067857efd92`, `analysis/QA_29_TASK_SCOREBOARD.md` 291,481 B, SHA256 `b568be6c936e9cb9b639fca45159ec9a30b983227977d46c94b9fc874095cdf8`. It appends the P2 C1 FAIL / C2 stop-loss record (6 runs on tree `59f3fba5`; conditions 1 and 3 FAIL, condition 2 not judgeable from run-side evidence, condition 4 PASS; no G2 entry, no new runs dispatched) without changing the v60 29-task table.
- The 40-char line `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8` is the frozen submitted tree for kit check `52566244521` (completed/success; artifact `ple-logs-52566244521`, id `18163363409`). The pre-cleanup `master` was `59f3fba51ee9690e9e0cbb2af02cb643d5ced3a9` (P2 gate machinery; CFEC default off); this docs-only cleanup changes only README/writeup text, the submission reference remains `0b5249d2`, and `writeup/README.md` records the history.
