# Daemons don't count: telemetry pitfalls and deliverable gates in a PLE harness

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

**Latest QA dev scoreboard (v48).** 4/29 tasks reach ≥0.60, mean 0.2105627, sum 6.1063173 (gap 11.294); this is the current four-task count, not a claim that PLE is finished. The prior 29-task sweep (`9d3af53`) shipped usable artifacts for all 29 tasks with mean 0.1354 (rubric 0.2326, hard checks 0.0472, checks-judge 0.0350).

**Latest completed canaries.** On the `48d94dd` batch (P1-64/65), landscape repeated 0.077922 (5.01 M prompt), roof-deck scored 0.107143, LV-cable 0.029610, foundation 0.000000 and division-26 0.000000 (all four guide specs rejected; 16,381 s). A data-center canary on `fd29b21` ended 0.000000 after 16,621 s (EXTRACTION_FAILED: no IfcBuilding; turn limit while repairing). P1-67 and P1-70 landscape canaries both stayed at 0.077922 (6/77) and never opened the Conditions of Approval PDF. The P1-71 landscape canary then scored **0.142857 (11/77)**: the audit forced the worker to add the Comprehensive Planning determination and sealed-planting-plan items (5 points), though Condition 14 remained under-covered. The P1-72 landscape canary on `0ac84d5` then scored **0.233766 (18/77)**, adding the application-window and next-available-ETAB items while losing one earlier 3-point item (net +7). Roof-deck (`4a21844`) fell to 0.057143 and MEP on the same line to 0.000000. The offset canary (`52086127193`) ended 0.0 with `ERR_EXEC` (`make_direction()` missing `rz`, 1,305 steps). Both P1-68 and P1-69 shoring canaries were unmeasured grader timeouts (judge timed out after 840 s, three gradings), not capability zeros; the final eor shard was likewise an unmeasured grader failure (2,958 s).

**Controlled ablation.** Two arms share one harness tree (`e50f288`), worker, judge and four rubric tasks: on mean 0.491912 vs off 0.620108 (Δ −0.1282), 2/4 improved, 1 INVALID; rubric judge noise is ±0.05–0.15, so no causal layer effect is claimed before grid v2.

## 7. Compliance evidence and reproducibility

Repo `LexLee-AI/ple-harness`: `serve.py`, `submission.yaml`, `tests/`, `.github/workflows/ple-kit.yml`, `RESULTS.md`, `RESULTS_S2.md`, and `writeup/`. `python3 -m kit validate ../ple-harness` reports `ok: lex-ple-harness, google-cloud/gemini-4-neon; egress none`; `kit artifacts` reads 29/29 usable tree entries (warnings disclose files differing from the export on four tasks). The shipped `artifacts/` remain the earlier sweep's trees (tree `9d3af53`, serve.py `68f39326`); the submitted tree adds the later guard lineage through `0ac84d5` (P1-72), so the artifacts are transparently older than the harness and are not claimed as reproduced by it. The earlier container `kit check` (`50277671015`) passed build/model/listen/smoke with the official allowlist; current checks run via the workflow. The harness stays model-agnostic and uses only injected endpoint/key/id variables.

## 8. Cost and efficiency

The 29-task sweep spent 195.3 M model tokens over 3,100 steps (191.5 M prompt, 91.9% cached; 107 steps and 6.60 M prompt per task). Accuracy peaked at 2–4 M prompt tokens (0.364, n=5), fell beyond 8 M (0.027, n=8), and no task above 2.5 M scored over 0.269 (ρ(reward,prompt)=−0.62). Raw step counts include internal helper/state operations and must not be used as model-effort proxies; report model API tokens, model-issued tool counts and raw trace counts separately. The corrected accounting is itself a harness result: it prevents optimising a phantom helper loop while missing the real rubric and schema failures.