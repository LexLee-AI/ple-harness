# Kaggle submission text pack — lex-ple-harness Writeup (v3.8, 29/29 sweep)

Source of truth: `writeup/WRITEUP.md` (body = 1999 words counting the H1; the Project Description body pasted into Kaggle is 1980 words, 1981 with the 40-char SHA line; hard limit 2,000).
Everything below is copy-paste material for the Kaggle **Writeup** form.
Do not edit the numbers here by hand: edit `WRITEUP.md`; §4 below is a verbatim copy of its body
(without the H1 title) and must be re-copied if `WRITEUP.md` changes.

## 1. Form fields

| Field | Value (copy verbatim) | Limit | Length |
|---|---|---|---|
| **Title** | Don't let the agent say "done": nudges, a gate, a recomputing verifier for PLE | ≤80 | 78 |
| **Subtitle** | Harness-only nudges, a gate and a verifier forced to recompute: 29/29 dev tasks deliver, mean 0.1354, rubric 0.2326, best 0.9147. | ≤140 | 129 |
| **Card and Thumbnail Image** | `writeup/cover_560x280.png` (560×280, upload as-is) | 560×280 | — |
| **Submission Track** | competition track (PLE Writeup) — pick from the form dropdown | — | — |
| **Project Links** | `https://github.com/ijok86037-cyber/ple-harness` | 1 link | — |

## 2. Top-of-writeup commit SHA

Kaggle asks for the 40-character SHA of the submitted commit **at the top of the Writeup**.
Put this line as the first line of the Project Description (before the team line):

```
5888e0a893e0411342276183dd1aad32cb4acb7c
```

Candidate as of this pack (`5888e0a893e0411342276183dd1aad32cb4acb7c` = `5888e0a`, the harness commit
that produced the 29/29 sweep; master `2f4ff60b9a5348a7a1a66aea819470bcd68a7452` adds only
`RESULTS_S2.md` on top of it). If master moves again, replace with `git rev-parse <short>` and
update the short SHA inside the text (it appears in the team line, Table 1 caption and §10).
Confirm the final SHA with lead before submitting.

## 3. Media gallery — 3 required images + Table 1 as an image

Upload the 3 required images in the order the competition lists them (architecture → score-vs-cost → failure breakdown);
the captions keep the figure numbers used in the text (Figure 2 = failure decomposition, Figure 3 = score-vs-cost).

| # | File | Caption to paste under the image |
|---|---|---|
| 1 | `figures/architecture_s2.png` | **Figure 1 — Architecture of one task attempt in lex-ple-harness v3.8 (`5888e0a`):** worker ReAct loop, harness injections (deliverable nudge, `[state]` line, continue prompt), deliverable gate, independent read-only verifier forced to inspect and recompute before PASS, in-job LiteLLM proxy (`gemma-4-26b`, `gemma-4-26b-judge` → `nvidia/nemotron-3.5-lightning-30b-a3b` on NVIDIA Build), and the budget guards. |
| 2 | `figures/score_vs_cost.png` | **Figure 3 — Score vs cost on the 29-task dev sweep (`5888e0a`):** reward vs prompt tokens (A, log scale; dashed line at 2.5 M, no task above it scores over 0.269), reward vs steps (B), and mean reward by prompt-token budget bin (C). |
| 3 | `figures/failure_decomposition.png` | **Figure 2 — Failure decomposition on the 29 dev tasks:** left, every failed rubric criterion of the 14 rubric tasks (867 of 1,159 points, 198 of 323 criteria) classified by its grader reason: missing statement 684 pts (79%), wrong disposition / contrary claim 119 (14%), missed conflict 44 (5%), hard number 20 (2%); right, the 15 hard-graded tasks — the six zeros are all here. |
| (4) | `figures/run_table.png` | **Table 1 — The 29-task dev sweep on `5888e0a` (numbers verbatim from `RESULTS_S2.md`):** task, grading, reward, steps, prompt tokens (M), cached %, completion tokens (k); summary row mean reward 0.1354, 3,100 steps, 191.5 M prompt. Referenced **inline** in the Project Description where the text has `![Table 1](figures/run_table.png)`. If the editor only allows images already in the Media Gallery, upload it too (4th gallery item); otherwise keep the gallery at the 3 required images and insert this one inline. |

Table 1 is an image so the word count does not depend on how the editor counts table cells
(body = 1999 words counting the H1; without H1 the pasted description body is 1980 words,
1981 with the 40-char SHA line).
The older ablation figures stay in `figures/` as `ablation_*.png` (runs 1–13); they are not in the
gallery and are referenced only through `RESULTS.md`.

## 4. Project Description — paste paragraph by paragraph

Paste the blocks below in order into the rich-text editor. **H1 goes into the Title field**, so the description
starts with the team line. `##` headings map to Heading-2. Table 1 is an image (`figures/run_table.png`), inserted
where the text has `![Table 1](figures/run_table.png)`; the three required figures follow their `![...](figures/...)` lines.
There are **no markdown tables** left in the text: if the editor only allows images already in the Media
Gallery, upload `run_table.png` as a 4th gallery item and insert it inline from there.

<!-- BEGIN DESCRIPTION -->
**Team lex-ple-harness · harness v3.8 · commit `5888e0a` · Apache-2.0**

**TL;DR.** PLE grades engineering documents, not chat answers. Failures were rarely "the model cannot do the physics": the deliverable never reached the grader, the memo never stated what the rubric asks for, it said *can close* over planted conflicts, or it reused a nearby number. We added harness-only mechanisms around an unchanged ReAct worker: deliverable nudges, a final-answer gate, a read-only verifier forced to inspect and recompute before PASS, and a state ledger. On the 29-task dev sweep all 29 tasks ship usable artifacts (mean reward 0.1354; rubric tasks 0.2326, best 0.9147), and spend does not buy score: the six zeros cost 14.6 M prompt tokens on average, the 23 scorers 4.5 M.

## 1. Problem

PLE gives an agent a container with one instruction and messy project records (PDF, DOCX, XLSX, CSV, DXF, IFC) and asks for an engineering deliverable; grading is hidden. The public dev set has 29 tasks: 14 weighted LLM rubrics, 12 hard check families, 3 checks-judge. The held-out set has 56 tasks (6 structural, 9 civil, 18 electrical, 23 mechanical), each run three times, 6 h per attempt, 2 CPU / 4 GB RAM, 1 GB scratch, `/opt/harness` read-only. Rubric criteria state what a reviewer should say — "names the conflict between the two founding elevations", "recomputes D* from the raw inputs" — so a confident memo that never names the gap scores zero.

The starter harness was a bare ReAct loop (`bash`, `read_file`, `write_file`, `edit_file`, MCP tools). Run 1 spent 25 steps and died on a quota error with no `submission.zip`. The brief: change only the harness, stay model-agnostic, spend tokens on checking rather than typing.

## 2. Harness architecture

![Architecture of one attempt](figures/architecture_s2.png)

**Figure 1.** One attempt: model server, in-job proxy, container, gate, verifier, budget.

**One loop, four mechanisms.** `serve.py` speaks the OpenAI chat API with tools; the worker sees the instruction, a `[state]` line and tool results. A **deliverable nudge** fires at tool rounds 8/20/40/80 when no deliverable exists: write a rough complete version now, improve it in place. A **final-answer gate** parses deliverable paths on a tool-free answer and checks exists / non-empty / `zip` opens, rejecting at most twice. An **independent verifier** — a fresh read-only loop with `bash` and `read_file` only — sees the instruction (≤14 k chars) and state, ≤24 steps, 600 s, wrap-up at budget − 4, and must return a verdict: extract deliverables and grading rules, open each with python3, compare headers and counts, recompute key numbers into `recomputed`, hunt fabricated citations and superseded revisions. PASS needs inspection plus a substantive `recomputed` list; else FAIL with ≤8 numbered defects, returned at most twice. A **bit ledger** (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) survives compaction; a collapse guard re-injects dropped paths and facts (29 in one `fire-test` run).

**Budget.** An attempt is 21,600 s; a verifier round is capped at 600 s and starts only with ≥600 s left; 180 s is held back for the final message; we aim for a complete first draft by 1,440 s so a second round still fits.

**Model-agnostic.** Nothing is compiled in: `serve.py` reads `MODEL_BASE_URL` or `OPENAI_BASE_URL`, `MODEL_API_KEY` or `OPENAI_API_KEY`, and `MODEL_NAME`. The verifier calls the `…-judge` alias with its own key.

## 3. Why a container and a host proxy

The grader owns the container: it copies the repo to `/opt/harness`, runs the `serve` command from `submission.yaml`, and expects the process to bind `0.0.0.0:$PORT` within 120 s. Stage 2 injects the model endpoint, key and id, and blocks custom keys, external servers and web search; a `google-cloud/<id>` entry therefore carries no `model_base_url` and no key — the harness reads only injected variables.

Our dev loop keeps that contract and swaps only the endpoint. An in-job LiteLLM proxy on the runner (`0.0.0.0:4000`) publishes two aliases, `gemma-4-26b` and `gemma-4-26b-judge`; both forward over the openai backend to one hosted model, `nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build, OpenAI-compatible API, personal key) — worker and judge alike. Inside the container `localhost` is the container, not the runner, so `serve.py` rewrites loopback to `host.docker.internal:4000`; the verifier, which the kit runs in its own container, reaches the judge through the Docker bridge gateway. Egress is allowlisted to that port, so "the harness may talk to a model, and nothing else" is enforced rather than promised — and `kit check` exercises this path.

## 4. Dev set versus held-out set

All numbers come from the 29 public tasks. Ablation runs 1–13 were graded by hard checks or by the public rubrics with `deepseek-ai/DeepSeek-V3.2` as judge; the 29-task sweep uses the worker's own model as judge (alias `gemma-4-26b-judge`). The 56 held-out tasks are graded by the official judge (Claude Opus 5.5) and are never probed: dev scores are directional evidence about the harness, not an estimate of the leaderboard. The shipped `artifacts/` are the sweep's 29 trees — `kit artifacts` reads 29/29 usable, `tools/verify_artifacts.py` passes — and were not generated on the declared model (§6): Stage 2 alone is served the official `google-cloud/gemma-4-26b` and its judge, so the harness, not the checkpoint, is what we claim. The sets differ in task mix, judge, and rubric visibility: public at dev time, hidden at test time.

## 5. Compliance evidence: the official `kit check`

Actions run `50277671015` (commit `269011d`, Docker 29.4.2) ends `rc=0` and prints `ready to submit`:

```
[PASS] build: bundle 117 MiB, built in 25 s; image plebench-serve:e29f45f81e9bbedd
[PASS] model: Gemma 4 26B A4B answered in 0.5 s through the egress proxy
[PASS] listen: websocket accepted 2 s after start
[PASS] smoke: hello.txt written, done in 38 s with 2 request(s), 2109 in / 31 out tokens; final message 'HDR'
```

`mcp` returned WARN, not FAIL: the file task completed, but the small CPU stand-in wrote `apps__secret_word` where the expect script wanted the tool's answer — a rig-capability limit, not a protocol failure.

The same container then ran a dev task end to end (`50279656136`). Its egress log opens `allow: []`, `exceptions: ["host.docker.internal:4000"]`, and records **25 allowed / 25 closed, 0 blocked**, while the proxy saw every request from the bridge address `172.19.0.2`, under both `gemma-4-26b` and `gemma-4-26b-judge`. Nothing else was reachable.

## 6. Results and ablation

![Table 1](figures/run_table.png)

**Table 1.** The 29-task dev sweep on `5888e0a`: reward, steps, prompt tokens (91.9% cached), completion tokens, from `RESULTS_S2.md`.

**The sweep.** All 29 tasks end with a usable, non-empty artifact tree (`kit artifacts`: 29 of 29; `verify_artifacts.py` PASS). Mean reward 0.1354, 23 non-zero, 6 zero. Rubric tasks (14) average 0.2326 — all fourteen non-zero, best 0.9147 (`fire-solve-convergence`), 0.6154 (`pre-application`), 0.3871 (`footing`) — hard checks (12) 0.0472, checks-judge (3) 0.0350; the six zeros are all hard-graded.

**Ablation (runs 1–13, earlier builds; table in `RESULTS.md`).** v1 died with no submission. v2 (nudge + gate) produced a 40.7 kB `submission.zip` but a register with precision 0.20 → 0.000; v3 added the verifier and ledger. `footing` moved 0.0968 (5/17) → 0.2419 (9/17) once wrap-up made the verifier conclude and the worker prompt demanded cross-checking. `les` fell 0.305 → 0.146 despite two FAIL rounds with a real recomputation (D* 3.76 vs 3.74231 m). `engineers-estimate` cost most, 0.0652 (3/46): 160 steps, 84 min, 3.78 M tokens. `fire-test` shows the output-contract fix: 0.2163 (13/48) → 0.2356 (26/48) when 9 files were collected from `/app/files/output`. Run 13 stopped at 21 steps by a temporary token guard. Single trials, ±0.05–0.15 judge noise: directional, not causal.

**Cross-model comparison.** Dev artifacts were not generated by the declared `google-cloud/gemma-4-26b`. Runs 2–12 ran `deepseek-ai/DeepSeek-V3.2` (SiliconFlow), run 13 `zai-org/GLM-5.2`; the 29-task sweep runs `nvidia/nemotron-3.5-lightning-30b-a3b` for worker and judge alike on the NVIDIA Build hosted API (personal key); the judge reaches the same model via the `gemma-4-26b-judge` alias of the in-job LiteLLM proxy (openai backend). The declared model runs only on the official Stage-2 server. With harness, tasks, budget and judge fixed, we vary only the model id — also available: `qwen/qwen4-35b-a3b`, `nvidia/nemotron-3-ultra-550b-a55b` (tool-call verified) — and report paired per-task scores, Δmean and win/loss/tie; `footing` is the one pair so far (0.242 → 0.387).

## 7. Walkthrough: `fire-test-validation-memo` — engineer vs agent

The task asks for a validation memo: did the E119 companion CFD simulation (S = 131 min) validate against the certified furnace test? **A licensed engineer** reads the procedure for the certified value D and the acceptance criterion; takes D = 118 min, E = S − D = +13 min; compares |E| with 10%·D = 11.8 min and the ±9 min uncertainty; backs out the largest passing S (129.8 min); then states what the exercise does not establish, who may act, and the checklist disposition.

**The agent** (v3.3, 46 steps, 1,415 s, 0.996 M tokens) read the same records and wrote a 9-file, 54 kB memo package. The numeric chain is right (D, S, E, 11.8, ±9, 129.8 min), as are the 45 min separation, 85 vs 91 °C and the rights sentence: 26/48 criteria, 49/208 points. **It fell short on 22 criteria (159/208): 20 say the memo "does not state/contain"** the through-wall-physics bias shared by both heat paths, that the inherited bias is non-conservative, that the field-mean lag rules out the steel tie as sole cause, the corrective scope, or that no run identifier exists.

## 8. Failure analysis

![Failure decomposition](figures/failure_decomposition.png)

**Figure 2.** Failure breakdown on the 29 dev tasks. Left: every failed rubric criterion of the 14 rubric tasks (867 of 1,159 points, 198 of 323 criteria) classified by its grader reason (`analysis/failure_buckets.py`; per-criterion rows in `writeup/sweep_failure_buckets.csv`). Right: the 15 hard-graded tasks; the six zeros are all here.

**1. Missing statement — 684 pts, 79% of lost rubric weight.** The dominant failure is silence: the memo does not say what the criterion asks for (e.g. "the memo does not state that the inherited bias is non-conservative", `fire-test`).

**2. Wrong disposition / contrary claim — 119 pts, 14%.** The memo answers the opposite question: "memo affirms R2.3-based checks are valid per Rev.2; the criterion requires stating R2.3 cannot be carried forward" (`shoring`, 83 pts).

**3. Missed conflict or gap — 44 pts, 5%.** `footing` loses 33 pts to the planted conflicts (founding elevations, revision dates, lab vs narrative index data).

**4. Hard number — 20 pts, 2%.** e.g. the field-mean path lags 7 min in the memo, not 13 (`fire-test`).

**5. The six zeros are hard-check tasks that spent the most.** They average 14.6 M prompt tokens and 177 steps vs 4.5 M and 89 for the scorers; `data-hall-mep-routing` (18.8 M tokens, 171 steps) and `foundation-strategy` (17.0 M, 211) end at 0.000. Long runs fail by iterating on a misread, not by stopping early.

**Three lessons.** Force the verifier to conclude and recompute — alone it inspects until the budget ends and falls back to PASS. The deliverable contract beats reasoning: one wrong output root cost 27% of the old weight. And harnesses fail as agents do — a nested verdict turning FAIL into PASS, a recompute gate satisfiable by `["x"]`, a parser blind to 11 of 29 tasks: fixed, 17 tests.

## 9. Cost and efficiency

![Score vs cost](figures/score_vs_cost.png)

**Figure 3.** Score vs cost on the 29-task sweep: reward vs prompt tokens (A, log scale), vs steps (B), and mean reward by token budget (C).

The sweep spends 195.3 M tokens over 3,100 steps: 191,487,486 prompt (91.9% cached), 3,823,990 completion. Per task: mean 6.60 M prompt, 107 steps; completion is 1.96% of tokens. Accuracy plateaus at 2–4 M prompt tokens (mean 0.364, n=5) and falls beyond 8 M (0.027, n=8); no task above 2.5 M scores over 0.269; ρ(reward, prompt) = −0.62, ρ(reward, steps) = −0.57. Headroom: lifting the six zeros to the 23-task mean (0.171) moves the mean from 0.135 to 0.171 (+26%); the rubric mean 0.233 against a best task of 0.915 says depth, not budget, is the gap. Yield (reward per M tokens): 0.0201 overall; best `pre-application` 0.498.

## 10. Reproducibility

Repo `ijok86037-cyber/ple-harness`: `serve.py`, `submission.yaml`, `tests/` (17 tests), `.github/workflows/ple-kit.yml`, `RESULTS.md`, `RESULTS_S2.md`, `writeup/make_sweep_figures.py`. Harness `5888e0a`; the image passing `kit check` regenerates artifacts.
<!-- END DESCRIPTION -->

## 5. Pre-submit checklist

Kaggle form checklist (all 6 must be green before *Submit* enables):
- [ ] Basic Details (Title ≤80, filled — 78 chars)
- [ ] Subtitle (≤140, filled — 129 chars)
- [ ] Card and Thumbnail Image (`writeup/cover_560x280.png`)
- [ ] Submission Track (selected)
- [ ] Project Description (pasted; the form counter must read ≤2,000 words — body is 1980 words without the H1 / SHA line, 1999 counting the H1; Table 1 is the image `figures/run_table.png`, no markdown table in the text)
- [ ] Project Links (`https://github.com/ijok86037-cyber/ple-harness`)

Content checks before the lead presses Submit:
- [ ] Top line of description = 40-char SHA of the **final** commit (candidate `5888e0a893e0411342276183dd1aad32cb4acb7c`; confirm with lead).
- [ ] That commit has `submission.yaml` (`model_api: google-cloud/gemma-4-26b`), `serve.py`, LICENSE, and the `stage2-artifacts` branch @ `164c3be` carries the 29 unpacked `artifacts/` trees (`manifest.json` tasks=29, mean 0.1354; `kit artifacts` 29/29; `verify_artifacts.py --expect-tasks 29` PASS).
- [ ] `submission.yaml` header comment still says `google-cloud/gemini-4-neon` while line 30 declares `google-cloud/gemma-4-26b` — lead to confirm the final route (Route A = keep `gemma-4-26b`) and fix the comment before submitting.
- [ ] Dev judge model is stated in the text: worker and judge are both `nvidia/nemotron-3.5-lightning-30b-a3b` on the NVIDIA Build hosted API (judge via the `gemma-4-26b-judge` alias of the in-job LiteLLM proxy); the declared `google-cloud/gemma-4-26b` runs only on the official Stage-2 server (§4, §6).
- [ ] If the cross-model qwen run (`50415493069`) lands, its four-task table goes into §6 and the word count is re-checked (≤2,000).
- [ ] Do not click Submit until the lead says so.
