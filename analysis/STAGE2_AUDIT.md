# Stage 2 readiness audit — W line (read-only)

- **Date:** 2026-12-21 (UTC), baseline `origin/master` = `27333cccfd79a903e070fbe637a6587b3d4ed389` (the Stage 1 candidate tree C).
- **Scope:** static/read-only audit of the submitted harness (`serve.py`, `taskbridge.py`, `submission.yaml`, `requirements.txt`), the official ple kit/eval documents in `ple/`, and existing dev-run artifacts. No change to master; this document lives on branch `agent/stage2-audit` for review only.
- **Spec used:** 56 hidden tasks x 3 trials, 6 h (21,600 s) per task, task container 2 CPU / 4 GB, official judge Claude Opus 5.5.
- **Method note:** code references are line numbers at `serve.py@27333cc` (worktree `/tmp/stage2_audit_wt`, HEAD `27333cc`). Local measurements were made on the audit VM (Linux, Python 3.12.11, `uv`; **no Docker daemon**), so they are indicative for the install/import steps only, not a cgroup-limited Docker run. All run/score numbers below point to a run id, a repository file, or a named kit output.

## 0. Verdict

| Area | Verdict | What is solid | Residual risk |
|---|---|---|---|
| 1. Budget / timeout | **PASS with caveats** | 6 h limit is injected end-to-end and enforced with a 180 s finish margin; hard caps 12M prompt tokens / $45 nominal cost never defer; cost cap wraps up immediately; all observed dev runs finish well inside 6 h. | **P1:** M7 soft budget (2.5M prompt / 90 min) is deferred until a *parsable* v4 audit call; if the audit call fails (as in canary `50664203039`), only the 12M/$45 hard caps remain. **P1:** verifier is fail-open on time/step/API/no-JSON. No global step cap (by design). |
| 2. Resources (2 CPU / 4 GB) | **LIKELY FEASIBLE; peak not directly measured under a 4 GB Docker cgroup** | Install is tiny (two wheels, 15 packages), bundle 120 MiB built in 23 s; baseline serve import ~39 MiB; dev deliverables are KiB-scale; official default task container is `(2 CPU, 4096 MiB)`; official builder limit is 8 CPU / 16 GiB. | No direct `--cpus=2 --memory=4g` Docker measurement in this VM; full builder base build and hidden-task world images are evaluator-side and unmeasured. See §2 for the spec nuance (serve+egress has a separate 2 CPU / 4.25 GB overhead in the official dev README). |
| 3. Judge / `model_api` path | **PASS** | `serve.py` reads only the evaluator-injected `MODEL_*` / `OPENAI_*` variables, uses `google-cloud/gemini-4-neon`, and never references the dev LiteLLM proxy, `LOCAL_MODEL_KEY`, `NVIDIA_KEY`, or a `-judge` alias. `audit_model()` falls back to the declared `MODEL`. | **P1/P2:** `aux_complete` sends a LiteLLM-only `extra_body.allowed_openai_params` escape hatch and `reasoning_effort:"none"`; a 400 whose wording matches the fallback is stripped, otherwise the v4 audit silently skips. Official gateway compatibility is unverified here. |
| 4. Failure surface top-3 | **3 low-risk issue proposals opened** | Rubric losses are dominated by missing required statements (78.9% of lost weight); hard-graded tasks (checks 0.0472, checks-judge 0.0350) have all six zeros; zero-score tasks burn far more tokens than scoring tasks. | Proposals #74 (output-contract preflight), #75 (document-diff conflict/gap checklist), #76 (M7 soft-budget fallback when audit fails) are issue-only, no master changes. |

**P0 blockers:** none found in this read-only audit. The three P1 items above should be fixed or explicitly accepted before Stage 2; details and evidence are in §1–§3 and the risk register in §5.

---

## 1. Budget and timeout

### 1.1 The 6 h clock and its end-to-end path

| Link | Evidence | Behaviour |
|---|---|---|
| Official constant | `ple/kit/spec.py:32` — `AGENT_TIMEOUT_SEC = 6 * 3600` | 21,600 s per task. |
| Dev/eval injection | `ple/eval/run.py:1355-1368` sets `[agent].timeout_sec` in each staged `task.toml` and checks it equals `spec.AGENT_TIMEOUT_SEC` | The local evaluator gives every task the same 6 h limit. |
| Harbor agent | `ple/kit/harbor_agent.py:640-656, 683` reads the task limit and passes `agent_timeout_sec` to the relay; `ple/kit/protocol.py:173-178` puts it in the `task` frame's `limits.agent_timeout_sec` (rounded up to whole seconds) | The harness receives the limit in the initial protocol frame, not by guessing from the prompt. |
| Harness session | `taskbridge.py:83-112` (`Session.__init__`, `time_left()`) | `self.deadline = time.monotonic() + budget` when `agent_timeout_sec` is a positive number; `time_left()` returns remaining seconds, or `None` if no budget was injected. |
| Main loop check | `serve.py@27333cc` L4678-4680 | Before each model turn: `left = session.time_left()`; if `left < finish_margin`, call `finish("Time is almost up.")`. |
| Finish margin | `serve.py` L206 (`FINISH_MARGIN_SEC = 180`), L4612-4619 | `finish_margin = 180` (or `left/4` when the remaining time is shorter). 180 s is held back for the final summary. |
| Summary call | `serve.py` L6712-6753, `taskbridge.py:1404-1423` | `finish()` appends a "stop working now" prompt, calls `complete(tool_choice="none", reserve=...)`; `reserve = left - max(5, time_share(left, 30))`, so the summary call gets `max(5, left - min(30, left*0.25))` seconds (at least 5 s; up to 30 s is held back after it). On `CutOff` / `OpenAIError` / `OutOfTime` it falls back to `session.final_message`, then `ensure_deliverable(text)` writes/keeps a deliverable. |
| Streaming cut-off | `serve.py` L7140-7225 (`stream`, `CutOff`) and L6856-6932 (`complete`) | Stream reads are bounded by `left - reserve`; `complete` turns remaining time exhaustion into `OutOfTime`; a 429 or `UPSTREAM_DEGRADED` keeps backing off by `RATE_LIMIT_WAIT_SEC=120` until the deadline/budget (L208-216, L6913-6928). |
| External enforcement | `ple/eval/README.md:135` ("Harnesses stop at the 6-hour per-task time limit") and the grading table ("Your harness ended (`done`, `error`, `AgentTimeoutError`, `NonZeroAgentExitCodeError`) → Measured: whatever deliverables are in the container are graded") | Even if Harbor has to stop the process at 6 h, the task is still graded from the files already in the container. |

**Conclusion for the clock:** Stage 2 injects 21,600 s; `serve.py` does not run unbounded if the injection is present. The 180 s finish margin plus `finish()` fallback means a slow final summary call should not lose the task: the summary is best-effort and existing deliverables remain on disk. If `agent_timeout_sec` were omitted, `Session.deadline` would be `None` and only the external 6 h kill (and the 12M/$45 caps, if enabled) would bound the run — the evaluator does inject it per `kit/harbor_agent.py:683`.

### 1.2 Internal limits and constants (all defaults are active at `27333cc`; `submission.yaml` only sets three env keys)

| Mechanism | Lines | Value at default | Notes |
|---|---:|---:|---|
| Global main-loop step cap | L109, L4518, L4867 | **none** | `TOKEN_BUDGET` defaults to `0` (off). `MAX_TOOLS=128` (L96) is the maximum number of tool *schemas* per request, not tool rounds. `tool_rounds` is a counter only. `DELIVERABLE_NUDGE_AT=(8,20,40,80)` only nudges (L100-106). |
| Verifier | L159-172 | `VERIFY_ROUNDS=2`, `VERIFY_MAX_STEPS=24`, `VERIFY_MIN_SECONDS=600`, `VERIFY_BUDGET_SEC=600`, `VERIFY_REQUIRE_RECOMPUTE=1` | One verifier round is a read-only tool loop with `bash`/`read_file`, max 24 steps and 600 s; only runs while there is >600 s left. |
| Ledger / audit aux calls | L184-196 | `LEDGER_ENABLED=1`, `LEDGER_MAX_ITEMS=16`, `AUDIT_ROUNDS=2`, `AUDIT_TEXT_CHARS=80000`, `AUDIT_MIN_SECONDS=420`, `AUDIT_BUDGET_SEC=180`, `LEDGER_BUDGET_SEC=120`, `AUX_MAX_RETRIES=3`, waits `(10,30,30)` | Aux calls go through `aux_complete()` (L5207-5347), which clamps the timeout to `left - finish_margin` and fails open on audit error. `audit_calls` increments only after a parsed, validated audit reply (L5824). |
| Soft budget (M7) | L2730-2731, L2745-2754, L2755, L6224-6251 | 90 min or 2,500,000 prompt tokens; convergence cap 30 tool rounds | Soft trigger is **deferred** while `audit_calls == 0` and `audit_pass` is false (`HC_BUDGET_DEFER_AUDIT=1`). Once convergence starts, `wrap_up_gates()` runs and `finish()` ends the task after at most 30 tool rounds. |
| Hard caps (M7) | L2706-2708, L2739-2762, L6183-6205 | `HC_HARD_PROMPT_TOKENS=12,000,000`; `HC_HARD_COST_USD=45`; cost = `cum_prompt/1e6*3 + cum_completion/1e6*15` USD; prompt-cap convergence ≤10 extra rounds; cost-cap convergence 0 extra rounds | Hard caps are never deferred. Prompt hard cap leaves up to 10 extra tool rounds (source comment: worst case ~14.7M prompt); cost hard cap wraps up immediately with `conv_cap=0`. The cost formula values cached prompt tokens at the full $3/M, so it is conservative versus any cached-input discount. |
| Hard-check gates | L2708-2721 | `HC_MIN_SECONDS=240`, `HC_ROUNDS=2`, `HC_PROBE_TIMEOUT=120`, `HC_CORPUS_TIMEOUT=180`, `HC_SCRIPT_TIMEOUT=240`, `HC_DOC_MAX_BYTES=6 MiB`, `HC_DOC_MAX_FILES=400`, `HC_REGISTER_PRECISION_FLOOR=0.60` | `hc_gate()` (L6307-6461) skips when `left <= 240 s`; wrap-up at convergence calls `wrap_up_gates()` (L6651-6711), where verifier is skipped because `HC_WRAPUP_VERIFY=0` (L2715). |
| Legacy total token cap | L107-109 | `TOKEN_BUDGET=0` | No global token budget; the v4 soft/hard caps are the active token/cost controls. |

**No global step limit is intentional:** the main loop is bounded by the 6 h clock, the M7 prompt/cost caps (when `HARDCHECK_ENABLED=1` and `HC_ROUNDS>0`, both default on), the verifier's 24-step × 2-round budget, and convergence rounds. `MAX_TOOLS=128` and `VERIFY_MAX_STEPS=24` should not be read as main-loop step limits.

### 1.3 Observed durations, steps, and nominal cost

- **Canary run `50664203039`** (data-hall-device-takeoff, on-arm branch, 2026-12-20): `results.json` reports `seconds: 4352` (72.5 min), tokens `input 2,780,718`, `cache 2,044,878`, `output 104,979`; the run finished normally, far below 6 h.
- **Earlier v4 dev runs** (reported in issue #4): on-arm solar `50648405911` ~90 min; on-arm shoring `50668738350` ~60.8 min; off-arm fill `50684730229` ~36.5 min; off-arm shoring `50725254456` ~50.4 min. The longest observed dev run is ~90 min, i.e. ~25% of the 6 h clock.
- **16 current v4 artifacts** (`artifacts/*/trajectory.json`, manifest created `2026-12-21T04:38:55Z`, model_api `google-cloud/gemini-4-neon`): steps **132–314** (mean 228.4), prompt tokens **2.58M–13.71M** (mean 8.78M). The largest are `shoring-design-verification` (13,714,612 prompt, 237 steps, nominal $43.35) and `fire-solve-convergence` (13,125,131 prompt, 275 steps, nominal $41.87). This shows the prompt hard cap + 10 convergence rounds can carry a run to ~13.7M prompt tokens while remaining just below the $45 nominal cap.
- **29-task Stage-2 sweep** (`RESULTS_S2.md`): 3,100 steps over 29 tasks (mean 107, range 32–211), prompt mean 6.60M (range 0.49–18.83M), completion mean 131.9k. The sweep was run with the older harness/model, but it is the broadest evidence that individual tasks can be long. Six zero-score tasks averaged **14.62M prompt tokens / 177 steps** versus **4.51M / 89** for the 23 scoring tasks; `Spearman rho(reward, prompt tokens) = -0.623`, `rho(reward, steps) = -0.565`.

**Can a task finish within 6 h?** On all observed dev runs, yes (max ~90 min). Hidden tasks are unobserved; if a hidden task is much harder or the gateway is slow, the internal clock finishes at 6 h minus 180 s, the external Harbor limit stops at 6 h, and existing deliverables are graded. The code does not let a run pass 6 h when the evaluator injects `agent_timeout_sec`.

### 1.4 Budget risks

**P1 — M7 soft budget is silently deferred when the v4 audit fails.**
- Code: `hc_budget_deferred_reason()` (L6224-6251) suppresses the soft 2.5M / 90-min trigger while `HC_BUDGET_DEFER_AUDIT=1` and `not (audit_calls >= 1 or audit_pass)`. `audit_calls += 1` happens only at L5824, *after* `run_audit()` returns a parsed/validated audit object (L5818-5824). If `run_audit()` fails every time (e.g. 180 s timeout), `audit_calls` stays 0 forever, so the soft trigger is permanently deferred; only the 12M prompt / $45 hard caps remain.
- Concrete evidence from canary `50664203039` (`agent/lex-ple-harness.txt`):
  - line 241: `v4 hc: budget convergence deferred (prompt tokens 2532374 >= 2500000; waiting for first v4 audit call, audit_calls=0)`
  - line 251: `v4 audit: call failed ()`
  - line 263: `v4 hc: PASS (round 0/2)`
  In that task the worker offered a final answer soon after crossing 2.5M, so the run ended at 4,352 s; the log nevertheless proves the deferral path and the failed audit. A task that keeps working instead of finalizing would keep the soft brake off until 12M / $45.
- This is not a P0 because hard caps still bound cost and prompt usage, and the external 6 h limit bounds wall time. It is a P1 because it defeats the intended 2.5M / 90-min safety net and worsens the Pareto cost axis. Proposal: issue **#76**.

**P1 — verifier is fail-open.**
- `verify()` (L6463-6649) treats each of the following as `PASS`: time budget used (L6531-6537), model call exception (L6542-6552), no JSON verdict after one re-ask (L6560-6573), or 24-step budget used (L6642-6645). Dev evidence in `analysis/dev_failure_analysis.md` §3.4 F6: foot1 and fire1 hit `verifier: step budget used; verdict = PASS`; les2 showed two FAIL rounds could also push a rewrite in a worse direction (23 weighted pts). The verifier is a self-check, not the official grader, but a fail-open PASS means a weak deliverable can reach the official judge without the intended fix.
- At convergence wrap-up, `HC_WRAPUP_VERIFY=0` also skips the verifier on purpose (`serve.py` L2712-2715, L6651-6711); the rationale is that a verifier verdict could no longer be acted on after finish. This is intentional, not a bug, but it means late-convergence deliverables get no verifier fix chance.

**P2 — no global step cap.** `tool_rounds` is only a counter; `TOKEN_BUDGET=0`. This is acceptable because 6 h + 12M/$45 + convergence caps bound the loop, but any proposal to lower token cost must use those caps, not a nonexistent step cap.

---

## 2. Resources: 2 CPU / 4 GB feasibility

### 2.1 What the official kit actually specifies (important spec nuance)

- `ple/eval/README.md:120-121`: "Each task container uses **2 to 4 CPUs and 4 to 12 GB of memory, plus 2 CPUs and 4.25 GB for its serve and egress containers**."
- `ple/eval/run.py:2149-2172`: `task_resources()` defaults a task container to **`(cpus=2, memory_mb=4096)`** when `task.toml` is unset or invalid; `SERVE_CPUS` / `SERVE_BYTES` (L178-183) account for the separate serve + egress overhead when computing trial concurrency.
- `ple/kit/build.py:79, 304-321`: the **builder container** limit is **8 CPUs, 16 GiB RAM**, 4,096 pids, 8 GiB file size; `BUILD_TIMEOUT_SEC=1800` (30 min, L54).

So the brief's "2 CPU / 4 GB" matches the **minimum/default task container**, not the whole trial if the official dev README is used: the serve+egress containers get a separate 2 CPU / 4.25 GB in that setup. If Stage 2 instead places the serve process itself under a 2 CPU / 4 GB cgroup, the measurements below suggest it still fits, but that narrower cgroup was not directly tested here (no Docker daemon on the audit VM). The builder is not limited to 2 CPU / 4 GB in the kit; it gets 8 CPU / 16 GiB.

### 2.2 Build: bundle 120 MiB, install tiny; "120 MiB" is the bundle, not the image size

From `kit check` run **`50737947487`** (kit(0), commit candidate `agent/f-wave1-final@07c9493`; log verified from GitHub Actions):
- `[PASS] files: 95 files`
- `[PASS] build: bundle 120 MiB, built in 23 s; image plebench-serve:49ec501acc708086`
- `[PASS] model: ... answered in 0.9 s through the egress proxy`
- `[PASS] smoke: hello.txt written, done in 110 s with 64 request(s), 91646 in / 5925 out tokens`
- `[PASS] mcp: mcp.txt written, done in 13 s with 14 request(s), 10387 in / 807 out tokens`

Facts and caveats:
- **Bundle, not image:** the log's "120 MiB" is the `bundle.tar.gz` archive produced by the kit builder (`ple/kit/build.py` `bundle = work / "bundle.tar.gz"` and log line `--- bundle ... MiB`), not a Docker image size. The serve image is the builder image plus that bundle; its size is not logged. `artifacts/` is excluded from the bundle by `artifacts.bundle_excluded` (the 95-file count equals 149 repository files minus 54 artifact files at the audit tree; `artifacts/` is 20 MiB / 54 files). The working tree outside `artifacts/` is ~7.1 MiB; the bundle's 120 MiB includes repository history retained by the kit builder (`_stage_git`, `ple/kit/build.py:884`).
- **Build time vs limit:** 23 s measured on the CI runner (4 CPU / 16 GB per the team's dev runner note) against the 30-min `BUILD_TIMEOUT_SEC`; if 2 CPU roughly doubles the CPU-bound part, it is still far below 30 min.
- **Install content:** `submission.yaml` runs `uv venv --python 3.12 /opt/harness/venv && uv pip install --python /opt/harness/venv/bin/python -r {src}/requirements.txt`; `requirements.txt` has only `openai==3.26.1` and `websockets==15.0.1` (15 resolved packages). No compilation-heavy ML stack.
- **Local audit-VM measurement** (not Docker, Python 3.12.11, `uv`; child max RSS via `resource.getrusage(RUSAGE_CHILDREN).ru_maxrss`):

| Step | Wall | Child max RSS | Output size |
|---|---:|---:|---:|
| `uv venv /tmp/venv_measure --python 3.12` | 0.13 s | 9,216 KiB (~9 MiB) | — |
| `uv pip install --python ... -r requirements.txt` | 2.12 s | 68,972 KiB (~67 MiB) | venv 26 MiB after install, 15 packages |
| `import serve` (with deps, `PYTHONPATH=/tmp/stage2_audit_wt`) | 0.61 s | 39,532 KiB (~39 MiB) | baseline process RSS |

These are indicative for the entry's install/import, not a measurement of the full Docker builder image (Debian + apt build-essential + Node 22 + `uv` + Python). The official builder container has 8 CPU / 16 GiB and the base builder image is built/cached by the kit (`builder_image()`), so the entry install is not the memory peak risk.

### 2.3 Runtime: memory, context, and task outputs

- **Context controls:** `submission.yaml` sets `MAX_OUTPUT_TOKENS=65536`, `COMPACT_AT_TOKENS=200000`, `REASONING_EFFORT=high`; `serve.py` clips tool results to `TOOL_RESULT_CHARS=30_000` (L92), keeps `KEEP_RECENT_RESULTS=12` (L97), caps direct MCP schema text at `DIRECT_MCP_CHARS=40_000` (L94), and compacts when `prompt_tokens > compact_at()` (L4865-4866). The live conversation is therefore bounded by the compaction threshold, not by total cumulative tokens. State files are small JSON written under `PLE_STATE_DIR=/tmp/ple` (`serve.py` L203; ledger/contract/hardchecks files) with `LEDGER_MAX_ITEMS=16`, `HC_MAX_DEFECTS=8`, `HC_REGISTER_ROW_CAP=150`.
- **Observed dev artifacts:** `artifacts/` at `27333cc` is 20 MiB across 54 files / 16 tasks; per-task `trajectory.json` is ~0.50–2.55 MiB and non-trajectory files total ~0.99 MiB across all 16. In `writeup/sweep_failure_buckets.json`, rubric deliverable sizes are 0.013–0.044 MiB on 14 tasks. `RESULTS_S2.md` notes two zero-score hard tasks still delivered small files (`model.ifc` 8,495 B; `submission.zip` 69,267 B). These are far from a 4 GB limit.
- **Protocol file limits:** `MAX_WRITE_BYTES=10_000_000` per write (`ple/kit/protocol.py:40`), `MAX_OUTPUT_BYTES=100_000` per exec output (`ple/kit/protocol.py:37`), `EXEC_TIMEOUT_SEC=600` (`ple/kit/protocol.py:36`; `serve.py` L7398 uses `exec_timeout_sec or 600`), and the builder's 8 GiB file-size RLIMIT (`ple/kit/build.py:81`). The harness writes deliverables in small pieces; no dev artifact approaches these caps.
- **CPU:** the harness itself is one asyncio Python process; CPU cost is dominated by model latency and occasional task-side Python scripts (`hc_probe.py`, `hc_corpus.py`, etc.). CI smoke did 64 requests in 110 s and MCP 14 requests in 13 s on the dev runner; 2 CPU should be sufficient for the harness process. The official README warns that *grading* verifiers on contended CPUs score lower; that is evaluator-side, not harness CPU.

**Assessment:** build feasibility under 2 CPU / 4 GB is **high** (tiny install, 23 s / 120 MiB bundle, 30-min limit); runtime feasibility is **plausible** (39 MiB import baseline, bounded context, KiB-scale dev deliverables), but **no true 2 CPU / 4 GB Docker cgroup run was performed in this audit VM**. Before Stage 2, a bounded smoke such as `docker run --cpus=2 --memory=4g ...` over one dev task (or one representative long task) would convert this from "likely" to measured. If a 4 GB cgroup were shared between task and serve, monitoring peak RSS during that smoke is the right check; if the official separate serve+egress 4.25 GB applies as the README says, there is comfortable headroom.

---

## 3. Judge / `model_api` path

### 3.1 Official Stage 2 contract vs what `serve.py` reads

`ple/docs/models.md` ("What your server receives") for `model_api: google-cloud/<id>`:

| Variable injected by evaluator | Value for our entry | Read by `serve.py`? |
|---|---|---|
| `MODEL_API` | `google-cloud/gemini-4-neon` as written | Not needed at runtime (metadata). |
| `MODEL_NAME` | `gemini-4-neon` | Yes: `MODEL = _first_env("MODEL_NAME")` (L71). |
| `MODEL_BASE_URL`, `MODEL_API_KEY` | Gateway URL (`.../v1`) and the entry's key | Yes: L72-73 and client L283-288. |
| `OPENAI_BASE_URL`, `OPENAI_API_KEY` | Same values as `MODEL_BASE_URL` / `MODEL_API_KEY` | Yes: fallback names in L72-73; the OpenAI SDK would also read them. |
| `ANTHROPIC_*` / `GOOGLE_GEMINI_*` | Claude / Gemini models only | Not used (the harness calls OpenAI-compatible Chat Completions; Gemini 4 Neon supports Chat Completions per the models table). |
| `MODEL_JUDGE`, `AUDITOR_MODEL` | **Not in the official `models.md` injection table** | Optional harness-only aliases: `audit_model()` returns `_first_env("MODEL_JUDGE", "AUDITOR_MODEL") or MODEL` (L2443-2451). With Stage 2's injection, this resolves to `gemini-4-neon`. |
| `JUDGE_MODEL`, `JUDGE_BASE_URL`, `JUDGE_API_KEY` | Grader-side variables (official verifier container), not for harness calls | **Deliberately not read**; the `audit_model()` docstring explicitly says so (L2448-2450). This is correct: `models.md` says the evaluator key works only for the declared model and requests for other models get **403**. |

Code path facts:
- Top of `serve.py` L69-73: `MODEL = _first_env("MODEL_NAME")`; `MODEL_BASE_URL = _first_env("MODEL_BASE_URL", "OPENAI_BASE_URL")`; `MODEL_API_KEY = _first_env("MODEL_API_KEY", "OPENAI_API_KEY")`.
- Client L283-288: `openai.AsyncOpenAI(base_url=MODEL_BASE_URL or None, api_key=MODEL_API_KEY or "none", max_retries=0, timeout=900)`. No model host or key is hard-coded.
- `submission.yaml`: `model_api: google-cloud/gemini-4-neon`; no `model_base_url`, no secrets; `env` only `MAX_OUTPUT_TOKENS: "65536"`, `COMPACT_AT_TOKENS: "200000"`, `REASONING_EFFORT: "high"`.
- `MAX_EFFORT_MODELS=("claude","glm","gpt-6","deepseek-v4")` (L77); `gemini-4-neon` defaults to `high` (also set in `submission.yaml`); `RESPONSES_MODELS=("gpt-6",)` (L84), so Gemini uses Chat Completions; `CACHE_MARK = "claude" in MODEL.lower()` (L90) is false for Gemini (Gemini caches prefixes automatically per `docs/models.md`).
- `audit_model()` L2443-2451 returns `MODEL_JUDGE` / `AUDITOR_MODEL` if set, otherwise `MODEL`. It does **not** append `-judge` and does not read `JUDGE_*` grader variables. All auxiliary calls (`extract_ledger`, `run_audit`, `reconcile_ledger`, and the main loop) use the same global `client` and the same declared gateway; `aux_complete()` L5225-5226 uses `client` directly.
- The string `-judge` exists only in the local kit (`ple/eval/run.py:120, 518-520`) for the local proxy and in comments in `submission.yaml:16-18` / `serve.py:5239-5248`; there is **no functional `-judge` alias in serve.py**. A `grep` for `NVIDIA|LOCAL_MODEL_KEY|NVIDIA_KEY|litellm|LiteLLM|localhost|127.0.0.1|host.docker.internal|:4000|-judge|JUDGE_MODEL|JUDGE_BASE|JUDGE_API|AUDITOR_MODEL|MODEL_JUDGE` over `serve.py`, `taskbridge.py`, `submission.yaml` yields only comments (the NVIDIA NIM comment at L212/L6898, the LiteLLM fallback comment at L5239-5248, the audit docstring at L2446-2448, and the `submission.yaml` dev-loop comment) plus `taskbridge.py:704-707, 737` (the local loopback WebSocket listener used to talk to the evaluator relay — not a model endpoint). No key file is read.
- Official judge: `eval/README.md` ("How grading works") and `docs/models.md` say `rubric` / `checks-judge` tasks are judged in a dedicated verifier container by the official judge (Claude Opus 5.5 on the leaderboard); the harness never sees the grader. The v4 audit/ledger calls in `serve.py` are **harness self-calls** to the declared worker model, not the official judge; with no `MODEL_JUDGE`/`AUDITOR_MODEL` in Stage 2 they call `gemini-4-neon` and count as normal harness token usage.

### 3.2 Model call compatibility risks

1. **P1/P2 — `aux_complete()` sends LiteLLM-specific request shape.** `serve.py` L5235-5250 sends `temperature: 0`, `max_tokens`, `reasoning_effort: "none"`, and `extra_body: {"allowed_openai_params": ["reasoning_effort"]}`. The comment says the dev in-job LiteLLM proxy drops `reasoning_effort` unless this escape hatch is present, and "direct endpoints that reject the extra key answer 400 naming it and the fallback below drops it while keeping reasoning_effort." The fallback (L5266-5285) catches `openai.BadRequestError` and drops:
   - `extra_body` if the error message contains `allowed_openai_params` and `extra_body` is still in `kw`;
   - `reasoning_effort` and `extra_body` if the error contains `reasoning`;
   - `max_tokens` → `max_completion_tokens` if the error contains `max_tokens`;
   - `temperature` if the error contains `temperature`.
   If the official Gemini gateway rejects the unknown top-level `allowed_openai_params` with wording that does not match, or rejects `reasoning_effort: "none"` with generic wording, `run_audit()` catches the exception (L5631-5633), logs `v4 audit: call failed (...)`, and returns `None`; `v4_gate()` then logs `v4 audit: skipped (no parsable reply)` and continues (L5820-5823) — fail-open, so the task still runs, but the v4 rubric layer is silently inert for that task. In the canary, the audit failed with empty exception text (`v4 audit: call failed ()`) after the 180 s `AUDIT_BUDGET_SEC` budget, which is consistent with a timeout; the same failure mode is possible if Gemini's default thinking after dropping `reasoning_effort` takes too long.
2. **P2 — `MODEL_JUDGE` / `AUDITOR_MODEL` must stay unset in Stage 2.** `models.md` does not inject them, and an evaluator key is valid only for the declared model. If any outer environment exported `MODEL_JUDGE` or `AUDITOR_MODEL` to another model id, `audit_model()` would send that undeclared name and receive 403. `submission.yaml` does not set them (and cannot set model variables; they are reserved by the spec), so under the documented Stage 2 injection this is safe; keep it that way.
3. **P2 — official judge vs harness self-audit.** Do not expect the harness's v4 audit to use Claude Opus 5.5. It uses `gemini-4-neon` (the declared model) in Stage 2. The only Claude Opus 5.5 calls are the official grader inside the verifier container, which the harness cannot see or prompt. This matches `docs/models.md` "Call only the model you declared".

---

## 4. Failure surface top-3 (29-task sweep evidence)

Baseline facts from `RESULTS_S2.md` and `writeup/sweep_failure_buckets.json`:
- 29/29 usable dev artifacts; mean reward **0.1354**, 23 non-zero, **6 zero**.
- By grader: rubric 14 tasks mean **0.2326** (all non-zero, max 0.915); `checks` 12 tasks mean **0.0472** (7 non-zero); `checks-judge` 3 tasks mean **0.0350** (2 non-zero). **All six zeros are hard-graded** (`data-center-site-model`, `data-hall-mep-routing-offset`, `data-hall-mep-routing`, `foundation-strategy`, `heat-rejection-life-cycle-cost`, `wind-diaphragm-shear`).
- Rubric lost weight (`sweep_failure_buckets.json`): total weight **1159**, lost **867**; class `c` missing required statement **684 (78.89%)**, class `d` wrong disposition **119 (13.73%)**, class `b` missed planted conflict/gap **44 (5.07%)**, class `a` hard number **20 (2.31%)**.
- Token/steps: six zeros averaged **14.62M prompt / 177 steps** vs **4.51M / 89** for scoring tasks; `rho(reward, prompt) = -0.623`, `rho(reward, steps) = -0.565`. (`RESULTS_S2.md` "Cost and efficiency".)

Three generalizable, low-risk issue proposals (opened for lead triage; no code changes in this PR):

### Proposal 1 — Deterministic output-contract preflight (issue **#74**)
- **Evidence:** fire1 dev run `50120664302` wrote its memo under `/app/output/` while workdir was `/app/files`; deliverables capture was empty and only `FINAL_MESSAGE.md` reached the grader, losing **35/48 criteria / 163 of 208 weighted pts (78%)** (`analysis/dev_failure_analysis.md` §3.4 F1). At scale, all six zeros are hard-graded and checks mean only 0.0472; 15/29 dev tasks are hard-graded (12 `checks` + 3 `checks-judge`).
- **Proposal:** at task start and at every deliverable nudge/write boundary, resolve every declared deliverable relative to `session.workdir` and require exists + non-empty + extension match + opens with the matching stdlib reader (zip/docx/xlsx/csv); log absolute/resolved path. Reuse `parse_contract_spec` and current M6 semantics; keep `hc_gate` as final enforcement. No task-specific strings; env-gated.
- **Why low-risk:** deterministic, read-only validation; changes only when the worker is warned, not the grader or final gate.

### Proposal 2 — Deterministic document-diff conflict/gap checklist pre-pass (issue **#75**)
- **Evidence:** missing required statement is 78.89% of lost rubric weight in the 29-task sweep (684/867); in the older footing runs, all six planted conflicts were missed (43/62 = 69% of rubric weight) and excluding fire1 path loss, missed conflict/gap was 114/230 lost points (49.6%) (`analysis/dev_failure_analysis.md` §3.4 F3). Rubric tasks are 14/29 of dev and currently score 0.2326; they matter for the Stage 2 mean.
- **Proposal:** before drafting, run a read-only cross-document diff over readable task docs (reuse `walk_docs`): extract `(value, unit, date, source, location)` rows, flag table-vs-narrative numeric/date mismatches and expected-but-absent fields, and feed a capped candidate checklist (with quotes/citations) into the ledger. Candidate-only, never a gate; empty extraction → current behaviour; env flag.
- **Why low-risk:** no change to M3–M7 gates or grading; false positives are bounded by a cap and only inform the worker; can be A/B'd before default-on.

### Proposal 3 — M7 soft-budget fallback when v4 audit fails + progress-based convergence (issue **#76**)
- **Evidence:** §1.4 canary `50664203039` lines 241/251/263: 2.53M tokens triggered "budget convergence deferred ... audit_calls=0", then audit failed, soft cap never fired. Zero-score tasks spend 14.62M/177 vs 4.51M/89; 16 v4 artifacts reach 13.71M prompt and $43.35 nominal (shoring), above the 12M prompt cap only because prompt-cap convergence allows 10 extra rounds.
- **Proposal:** count audit attempts before the aux call (or mark a failed v4_gate attempt) so a failed audit satisfies/expires the deferral; optionally add a bounded no-progress trigger (N rounds with no changed/new deliverable and no new ledger item) entering existing convergence. Hard caps/wrap-up order unchanged; env-gated A/B on two zero hard tasks + two rubric tasks.
- **Why low-risk:** only affects when convergence starts; preserves fail-open semantics; can be turned off if token savings cost score.

---

## 5. Risk register

| ID | Severity | Risk | Evidence | Suggested action |
|---|---|---|---|---|
| R1 | **P1** | M7 soft budget (2.5M / 90 min) never starts if v4 audit fails, leaving only 12M / $45 hard caps | `serve.py` L2745-2754, L5824, L6224-6251; canary `50664203039` log lines 241/251/263 | Issue #76: count failed audit attempts or expire deferral; A/B before default-on |
| R2 | **P1** | Verifier fail-open on time/step/API/no-JSON returns PASS; skipped at convergence cap (`HC_WRAPUP_VERIFY=0`) | `serve.py` L6531-6552, L6560-6573, L6642-6645, L2715; dev foot1/fire1 fallback PASS (`analysis/dev_failure_analysis.md` §3.4 F6) | Accept as intentional fail-open or reduce timeouts/re-ask budget; measure verifier PASS quality on Stage 2-like gateway |
| R3 | **P1/P2** | Aux requests send LiteLLM-only `extra_body.allowed_openai_params` and `reasoning_effort:"none"`; if official Gemini gateway rejects without matching error text, v4 audit silently skips; if `none` is dropped, default high thinking may exceed 180 s audit budget | `serve.py` L5235-5285, L5631-5633, L5818-5823; canary `v4 audit: call failed ()` | First Stage 2-like smoke: check logs for `v4 audit: call failed` / `v4 aux`; consider Gemini-safe effort mapping or slightly larger/environment-adjustable `AUDIT_BUDGET_SEC` |
| R4 | **P1** | No direct `--cpus=2 --memory=4g` Docker measurement; official spec nuance (task 2–4 CPU/4–12 GB plus separate serve+egress 2 CPU/4.25 GB; builder 8 CPU/16 GiB; brief says 2 CPU/4 GB) | `ple/eval/README.md:120-121`, `ple/eval/run.py:2149-2172`, `ple/kit/build.py:79,304-321`; local install 67 MiB RSS / import 39 MiB; CI bundle 120 MiB / 23 s | Run one bounded 2 CPU/4 GB cgroup smoke on a representative long task; verify peak RSS; no code change expected |
| R5 | **P2** | No global main-loop step cap (`TOKEN_BUDGET=0`; `MAX_TOOLS=128` is schema cap; verifier steps 24 is verifier-only) | `serve.py` L96, L109, L4518, L4867 | Accept: bounded by 6 h + 12M/$45 + 30/10 convergence rounds; do not describe MAX_TOOLS as a step cap |
| R6 | **P2** | `MODEL_JUDGE` / `AUDITOR_MODEL` if externally set to an undeclared model → 403 because evaluator key is single-model | `docs/models.md` (key valid only for declared model); `serve.py` L2443-2451 | Keep both unset in Stage 2; `submission.yaml` does not set them |
| R7 | **P2** | `submission.yaml` comments mention dev NVIDIA/LiteLLM aliases; auditor/reader may mistake them for runtime dependencies | `submission.yaml:16-18`; no functional references in `serve.py`/`taskbridge.py` | Optional P3 comment cleanup only; no runtime change |

---

## 6. Sources / reproduction pointers

- Code baseline: `/tmp/stage2_audit_wt` = `origin/master@27333cc`; `serve.py` line numbers above are at that commit.
- Official kit docs: `ple/docs/models.md`, `ple/eval/README.md`, `ple/eval/run.py` (`AGENT_TIMEOUT_SEC` usage, `task_resources`), `ple/kit/spec.py`, `ple/kit/harbor_agent.py`, `ple/kit/protocol.py`, `ple/kit/build.py`.
- Runs cited: `50737947487` (kit check terminal output), `50664203039` (canary; artifact `ple-logs-50664203039`), 16 v4 artifacts under `artifacts/*/trajectory.json` at `27333cc`; historical dev durations and 29-task sweep numbers from `RESULTS_S2.md` / `writeup/sweep_failure_buckets.json` / `analysis/dev_failure_analysis.md` as quoted.
- Issue proposals: #74 (output-contract preflight), #75 (document-diff checklist), #76 (soft-budget fallback). All are issue-only; this audit PR does not modify harness code.