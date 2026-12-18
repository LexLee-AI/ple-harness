# Don't let the agent say "done": nudges, a deliverable gate and a recomputing verifier for Physical-Engineering's Last Exam

**Team lex-ple-harness · harness v3.8 · commit `269011d` · Apache-2.0**

**TL;DR.** PLE grades engineering documents, not chat answers. Failures were rarely "the model cannot do the physics": the worker ran out of steps with no deliverable, wrote it where the grader does not look, said *can close* over planted conflicts, or reused a nearby number. We added harness-only mechanisms around an unchanged ReAct worker — deliverable nudges, a final-answer gate, an independent read-only verifier forced to inspect and recompute before PASS, and an out-of-context state ledger — then fixed the output contract, turned rate limits into waits, and repaired ten review defects. Dev rubric scores moved from 0 to 0.097–0.305; the best memo reached 26/48 criteria.

## 1. Problem

PLE gives an agent a container with one instruction and messy project records (PDF, DOCX, XLSX, CSV, DXF, IFC) and asks for an engineering deliverable; grading is hidden. The public dev set has 29 tasks: 14 weighted LLM rubrics, 12 hard check families, 3 checks-judge. The held-out set has 56 tasks (6 structural, 9 civil, 18 electrical, 23 mechanical), each run three times, 6 h per attempt, 2 CPU / 4 GB RAM, 1 GB scratch, `/opt/harness` read-only. Rubric criteria state what a reviewer should say — "names the conflict between the two founding elevations", "recomputes D* from the raw inputs" — so a confident memo that never names the gap scores zero.

The starter harness was a bare ReAct loop (`bash`, `read_file`, `write_file`, `edit_file`, MCP tools). Run 1 spent 25 steps and died on a quota error with no `submission.zip`. The brief: change only the harness, stay model-agnostic, spend tokens on checking rather than typing.

## 2. Harness architecture

![Architecture of one attempt](figures/architecture_s2.png)

**Figure 1.** One attempt: model server, in-job proxy, container, gate, verifier, budget.

**One loop, four mechanisms.** `serve.py` speaks the OpenAI chat API with tools; the worker sees the instruction, a `[state]` line and tool results. A **deliverable nudge** fires at tool rounds 8/20/40/80 when no deliverable exists: write a rough complete version now, improve it in place. A **final-answer gate** parses deliverable paths on a tool-free answer and checks exists / non-empty / `zip` opens, rejecting at most twice. An **independent verifier** — a fresh read-only loop with `bash` and `read_file` only — sees the instruction (≤14 k chars) and state, ≤24 steps, 600 s, wrap-up at budget − 4, and must return a verdict: extract deliverables and grading rules, open each with python3, compare headers and counts, recompute key numbers into `recomputed`, hunt fabricated citations and superseded revisions. PASS needs inspection plus a substantive `recomputed` list; else FAIL with ≤8 numbered defects, returned at most twice. A **bit ledger** (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) survives compaction; a collapse guard re-injects dropped paths and facts (29 in one `fire-test` run).

**Budget.** An attempt is 21,600 s; a verifier round is capped at 600 s and starts only with ≥600 s left; 180 s is held back for the final message; we aim for a complete first draft by 1,440 s so a second round still fits. Every call is clipped to `deadline − reserve`.

**Model-agnostic.** Nothing is compiled in: `serve.py` reads `MODEL_BASE_URL` or `OPENAI_BASE_URL`, `MODEL_API_KEY` or `OPENAI_API_KEY`, and `MODEL_NAME`. The verifier calls the `…-judge` alias with its own key.

## 3. Why a container and a host proxy

The grader owns the container: it copies the repo to `/opt/harness`, runs the `serve` command from `submission.yaml`, and expects the process to bind `0.0.0.0:$PORT` within 120 s. Stage 2 injects the model endpoint, key and id, and blocks custom keys, external servers and web search; a `google-cloud/<id>` entry therefore carries no `model_base_url` and no key — the harness reads only injected variables.

Our dev loop keeps that contract and swaps only the endpoint. An in-job LiteLLM proxy on the runner (`0.0.0.0:4000`) publishes two aliases, `gemma-4-26b` and `gemma-4-26b-judge`; both forward over the openai backend to one hosted model, `nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build, OpenAI-compatible API, personal key) — worker and judge alike. Inside the container `localhost` is the container, not the runner, so `serve.py` rewrites loopback to `host.docker.internal:4000`; the verifier, which the kit runs in its own container, reaches the judge through the Docker bridge gateway. Egress is allowlisted to that port, so "the harness may talk to a model, and nothing else" is enforced rather than promised — and `kit check` exercises this path.

## 4. Dev set versus held-out set

All numbers come from the 29 public tasks, graded by hard checks or by the public rubrics with `deepseek-ai/DeepSeek-V3.2` as judge (runs 1–13). In the 29-task sweep the judge is the worker's own model (alias `gemma-4-26b-judge`). The 56 held-out tasks are graded by the official judge (Claude Opus 5.5) and are never probed: dev scores are directional evidence about the harness, not an estimate of the leaderboard. The shipped `artifacts/` were not generated on the declared model (§6); Stage 2 alone is served the official `google-cloud/gemma-4-26b` and its judge, so the harness, not the checkpoint, is what we claim. The sets differ in task mix, judge, and rubric visibility: public at dev time, hidden at test time.

## 5. Compliance evidence: the official `kit check`

Actions run `50277671015` (commit `269011d`, Docker 29.4.2) ends `rc=0` and prints `ready to submit`:

```
[PASS] build: bundle 117 MiB, built in 25 s; image plebench-serve:e29f45f81e9bbedd
[PASS] model: Gemma 4 26B A4B answered in 0.5 s through the egress proxy
[PASS] listen: websocket accepted 2 s after start
[PASS] smoke: hello.txt written, done in 38 s with 2 request(s), 2109 in / 31 out tokens; final message 'HDR'
```

`mcp` returned WARN, not FAIL: the file task completed, but the small CPU stand-in wrote `apps__secret_word` where the expect script wanted the tool's answer — a rig-capability limit, not a protocol failure; a stronger checkpoint is the fix.

The same container then ran a dev task end to end (`50279656136`). Its egress log opens `allow: []`, `exceptions: ["host.docker.internal:4000"]`, and records **25 allowed / 25 closed, 0 blocked** — all to that host:port, 655,145 B up, 841,985 B down — while the proxy saw every request from the bridge address `172.19.0.2`, under both `gemma-4-26b` and `gemma-4-26b-judge`. Nothing else was reachable.

## 6. Results and ablation

![Table 1](figures/run_table.png)

**Table 1.** Dev runs of record, verbatim from `RESULTS.md`; tokens = input + output, verifier rounds included.

**Getting a deliverable (v1 → v3, checks-graded).** v1 died with no submission. v2 (nudge + gate) produced a 40.7 kB `submission.zip`, 9 sheets and a 77-row register mostly wrong: 0.000. v3 added the verifier and ledger, but register precision 0.20 voided the register → 0.000. No checks run scored above zero.

**Rubric tasks (runs 4–13).** `footing` moved most: 0.0968 (5/17) → 0.2419 (9/17) once the wrap-up prompt made the verifier conclude and the worker prompt demanded cross-checking; its PASS was earned (`inspected=20, recomputed=True`) and the memo flipped from "VERIFIED AS SATISFACTORY" to "cannot be closed / must remain OPEN". `les` fell 0.305 → 0.146: two FAIL rounds with real recomputation (D* 3.76 vs 3.74231 m) yet dx stayed 0.5 m. `engineers-estimate` cost most and scored least, 0.0652 (3/46): 160 steps, 84 min, 3.78 M tokens, two FAIL rounds on a 0.33 CY float nit and a subtotal the verifier had doubled. `fire-test` shows the output-contract fix: 0.2163 (13/48) with the memo outside the candidate set → 0.2356 (26/48) with 9 files from `/app/files/output`. Run 13 was stopped at 21 steps by a temporary token guard before any deliverable (0.000): a guard failure, not a model result. Single trials, ±0.05–0.15 judge noise, two changes at once: directional, not causal.

**Cross-model comparison.** Dev artifacts were not generated by the declared `google-cloud/gemma-4-26b`. Runs 2–12 ran `deepseek-ai/DeepSeek-V3.2` (SiliconFlow), run 13 `zai-org/GLM-5.2`; the 29-task sweep runs `nvidia/nemotron-3.5-lightning-30b-a3b` for worker and judge alike on the NVIDIA Build hosted API (personal key); the judge reaches the same model via the `gemma-4-26b-judge` alias of the in-job LiteLLM proxy (openai backend). The declared model runs only on the official Stage-2 server. With harness, tasks, budget and judge fixed, we vary only the model id — also available: `qwen/qwen4-35b-a3b`, `nvidia/nemotron-3-ultra-550b-a55b` (tool-call verified) — and report paired per-task scores, Δmean and win/loss/tie; `footing` is the one pair so far (0.242 → 0.387).

## 7. Walkthrough: `fire-test-validation-memo` — engineer vs agent

The task asks for a validation memo: did the E119 companion CFD simulation (S = 131 min) validate against the certified furnace test? **A licensed engineer** reads the procedure for the certified value D and the acceptance criterion; takes D = 118 min, E = S − D = +13 min; compares |E| with 10%·D = 11.8 min and the ±9 min uncertainty; backs out the largest passing S (129.8 min); then states what the exercise does not establish, who may act, and the checklist disposition.

**The agent** (v3.3, 46 steps, 1,415 s, 0.996 M tokens) read the same records and wrote a 9-file, 54 kB memo package. The numeric chain is right (D, S, E, 11.8, ±9, 129.8 min), as are the 45 min separation, 85 vs 91 °C and the rights sentence: 26/48 criteria, 49/208 points. **It fell short on 22 criteria (159/208): 20 say the memo "does not state/contain"** the through-wall-physics bias shared by both heat paths, that the inherited bias is non-conservative, that the field-mean lag rules out the steel tie as sole cause, the corrective scope, or that no run identifier exists.

## 8. Failure analysis

![Failure decomposition](figures/failure_decomposition.png)

**Figure 2.** All 103 failed criteria across the seven rubric runs (103 of 168; 595 of 750 points lost), classified in `writeup/make_figures.py`.

**1. Deliverable not captured — 163 pts, 27%, 35 criteria (`fire-test` v3.2).** The memo went to `/app/output`; the grader reads the world-diffed `output/` tree, so the judge saw only `FINAL_MESSAGE.md`. v3.3 fixed it: run 10 delivered 9 files.

**2. Missing statement — 271 pts, 46%, 41 criteria.** Criteria reward stating what the record does not support; `fire-test` v3.3 loses 155 here, `engineers-estimate` adds 23.

**3. Missed planted conflict — 86 pts, 14%, 12 criteria (both `footing` runs).** Both missed all six: founding elevations 740.5 vs 746.0 ft; Round 15 readings routed to the contractor's staff; S-101 Rev.2 dated 09/12/2025 vs issued 12/12/2025; liquid limit 40–41 vs 34–39; plasticity index 21 vs 15–19; the Level-3 hold point.

**4. Wrong disposition — 33 pts, 6%, 7 criteria.** "ITEM STATUS: CAN CLOSE" (`les`); "0.9 in, within the 1.0 in tolerance" (`footing` v3.2); "NO MATCH" for a parameter-by-parameter match (`fire-test` v3.3).

**5. Hard number / input selection — 39 pts, 7%, 7 criteria.** dx = 0.5 m background cell instead of the 0.125 m fire-region edge (index 7.5 vs 29.9); D* 3.76 vs 3.74231 m; bond $5,360,000 vs $5,384,000.

**6. Judge noise — 3 pts, 0.4%, 2 criteria.** Two reasons say the criterion is met while scoring it 0; reported, not deleted.

**Three lessons.** Force the verifier to conclude and recompute — alone it inspects until the budget ends and falls back to PASS. The deliverable contract beats reasoning: 27% of lost weight was one wrong output root. And harnesses fail as agents do — a nested verdict turning FAIL into PASS, a recompute gate satisfiable by `["x"]`, a parser blind to 11 of 29 tasks: fixed, 17 tests.

## 9. Cost and efficiency

![Score vs cost](figures/score_vs_cost.png)

**Figure 3.** Score vs billed tokens and wall-clock (A, B), token composition per run (C). From `RESULTS.md`; tokens include verifier rounds.

A rubric run costs 0.79–3.78 M tokens and 17–84 minutes. Spend does not buy score: the priciest (`engineers-estimate`, 3.78 M) scored 0.065, the cheapest (`footing` v3.2, 0.79 M) 0.097, and `les` v3.1 (1.18 M) 0.305. Cached input is 87–95% of input; output is 19.5 k–69 k tokens (1.7–3.8% of total). Tokens are the cost axis; API prices are not in the repo. Yield per M tokens: best `les` v3.1 0.26, worst `engineers-estimate` 0.017.

## 10. Reproducibility

Repo `ijok86037-cyber/ple-harness`: `serve.py`, `submission.yaml`, `tests/` (17 tests), `.github/workflows/ple-kit.yml`, `RESULTS.md`, `writeup/make_figures.py`. Harness `269011d`; the image passing `kit check` regenerates artifacts.