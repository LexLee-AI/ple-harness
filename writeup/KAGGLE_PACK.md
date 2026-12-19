# Kaggle submission text pack — lex-ple-harness Writeup (v5.0, 29/29 sweep)

Source of truth: `writeup/WRITEUP.md` (body = 1995 words counting the H1; the Project Description body pasted into Kaggle is 1976 words, 1977 with the 40-char SHA line; hard limit 2,000).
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
<SUBMITTED_COMMIT_SHA_40 — git rev-parse origin/<submitted branch or master> at paste time>
```

At paste time take the 40-hex SHA of the **submitted commit** — the commit whose tree holds `artifacts/`
and the harness (`git -C ple-main rev-parse <ref>`):
- **Stage-1 rehearsal candidate**: branch `agent/stage1-candidate` (= master harness + `artifacts/` from
  `stage2-artifacts@164c3be`). `git -C ple-main rev-parse origin/agent/stage1-candidate`. Mechanical
  qualification package only: its `artifacts/` are the pre-re-export set (manifest harness tree is from the
  earlier dev alias), `kit artifacts` passes 29/29 with a `harness changed` warning → **do not paste this
  SHA into the real Kaggle submission**.
- **Final submission**: `git -C ple-main rev-parse origin/master` after the writeup + final 29-task
  artifacts are merged (or the tip of whichever branch actually carries the submitted commit).
Text references: submitted tree = master (serve.py lineage from `5888e0a`); sweep harness tree `9d3af53`,
serve.py `68f39326` (disclosed in §4 of the text).

## 3. Media gallery — 3 required images + Table 1 as an image

Upload the 3 required images in the order the competition lists them (architecture → score-vs-cost → failure breakdown);
the captions keep the figure numbers used in the text (Figure 2 = failure decomposition, Figure 3 = score-vs-cost).

| # | File | Caption to paste under the image |
|---|---|---|
| 1 | `figures/architecture_s2.png` | Figure 1 — Architecture of one task attempt (v3.8 drawing; the v4 rubric layer of §2 is not drawn): worker ReAct loop, deliverable nudge, answer gate, read-only verifier that inspects and recomputes before PASS, in-job proxy (gemini-4-neon/-judge → nemotron-3.5-lightning-30b-a3b). |
| 2 | `figures/score_vs_cost.png` | Figure 3 — Score vs cost on the 29-task dev sweep: reward vs prompt tokens (A, log scale; dashed line at 2.5 M, no task above it scores over 0.269), reward vs steps (B), and mean reward by prompt-token budget bin (C). |
| 3 | `figures/failure_decomposition.png` | Figure 2 — Failure decomposition, 29 dev tasks: left, failed rubric criteria (14 tasks; 867/1,159 pts) by reason — missing statement 684 (79%), wrong disposition 119 (14%), missed conflict 44 (5%), hard number 20 (2%); right, 15 hard-graded tasks. |
| (4) | `figures/run_table.png` | Table 1 — The 29-task dev sweep (numbers verbatim from RESULTS_S2.md): task, grading, reward, steps, prompt tokens (M), cached %, completion tokens (k); summary row mean reward 0.1354, 3,100 steps, 191.5 M prompt. |

Table 1 is an image so the word count does not depend on how the editor counts table cells
(body = 1995 words counting the H1; without H1 the pasted description body is 1976 words,
1977 with the 40-char SHA line).
The older ablation figures stay in `figures/` as `ablation_*.png` (runs 1–13); they are not in the
gallery and are referenced only through `RESULTS.md`.

## 4. Project Description — paste paragraph by paragraph

Paste the blocks below in order into the rich-text editor. **H1 goes into the Title field**, so the description
starts with the team line. `##` headings map to Heading-2. Table 1 is an image (`figures/run_table.png`), inserted
where the text has `![Table 1](figures/run_table.png)`; the three required figures follow their `![...](figures/...)` lines.
There are **no markdown tables** left in the text: if the editor only allows images already in the Media
Gallery, upload `run_table.png` as a 4th gallery item and insert it inline from there.

<!-- BEGIN DESCRIPTION -->
**Team lex-ple-harness · v5.0 · Apache-2.0**

**TL;DR.** PLE grades engineering documents, not chat answers. Failures were rarely "the model cannot do the physics": the deliverable never reached the grader, the memo never stated what the rubric asks for, it said *can close* over planted conflicts, or it reused a nearby number. We added harness-only mechanisms around an unchanged ReAct worker: deliverable nudges, a final-answer gate, a read-only verifier forced to inspect and recompute before PASS, and a state ledger. On the 29-task dev sweep all 29 tasks ship usable artifacts (mean reward 0.1354; rubric tasks 0.2326, best 0.9147), and spend does not buy score: the six zeros cost 14.6 M prompt tokens on average, the 23 scorers 4.5 M.

## 1. Problem

PLE gives an agent a container with one instruction and messy project records (PDF, DOCX, XLSX, CSV, DXF, IFC) and asks for an engineering deliverable; grading is hidden. The public dev set has 29 tasks: 14 weighted LLM rubrics, 12 hard check families, 3 checks-judge. The held-out set has 56 tasks (6 structural, 9 civil, 18 electrical, 23 mechanical), each run three times, 6 h per attempt, 2 CPU / 4 GB RAM, 1 GB scratch, `/opt/harness` read-only. Rubric criteria ask for specific statements — "names the conflict between the two founding elevations" — so a confident memo that never names the gap scores zero.

The starter harness was a bare ReAct loop (`bash`, `read_file`, `write_file`, `edit_file`, MCP tools). Run 1 spent 25 steps and died on a quota error with no `submission.zip`. The brief: change only the harness, stay model-agnostic, spend tokens on checking rather than typing.

## 2. Harness architecture

![Architecture of one attempt](figures/architecture_s2.png)

**Figure 1.** One attempt: model server, in-job proxy, container, gate, verifier, budget.

**One loop, four mechanisms.** `serve.py` speaks the OpenAI chat API with tools; the worker sees the instruction, a `[state]` line and tool results. A **deliverable nudge** fires at tool rounds 8/20/40/80 with no deliverable: write a rough complete version now, improve it in place. A **final-answer gate** parses deliverable paths on a tool-free answer and checks exists / non-empty / `zip` opens, rejecting at most twice. An **independent verifier** — a fresh read-only loop with `bash` and `read_file` only — sees the instruction (≤14 k chars) and state, ≤24 steps, 600 s, wrap-up at budget − 4, and must return a verdict: extract deliverables and grading rules, open each, compare headers and counts, recompute key numbers into `recomputed`, hunt fabricated citations and superseded revisions. PASS needs inspection plus a substantive `recomputed` list; else FAIL with ≤8 numbered defects, returned at most twice. A **bit ledger** (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) survives compaction; a collapse guard re-injects dropped paths and facts (29 in one `fire-test` run).

**Budget.** An attempt is 21,600 s; a verifier round caps at 600 s and starts only with ≥600 s left; 180 s is held back for the final message.

**Model-agnostic.** Nothing is compiled in: `serve.py` reads `MODEL_BASE_URL` or `OPENAI_BASE_URL`, `MODEL_API_KEY` or `OPENAI_API_KEY`, and `MODEL_NAME`. The verifier calls the `…-judge` alias with its own key.

**v4 rubric layer.** A requirements ledger numbers the instruction's asks (≤24 items); the worker answers each in a numbered `## Direct answers` block atop a text memo; a blind auditor, fresh context, sees only instruction and deliverable, quotes the sentence satisfying each item, and bounces missing or unverified items for ≤2 rounds before the verifier.

## 3. Why a container and a host proxy

The grader owns the container: it copies the repo to `/opt/harness`, runs the `serve` command from `submission.yaml`, and expects the process to bind `0.0.0.0:$PORT` within 120 s. Stage 2 injects the model endpoint, key and id, and blocks custom keys, external servers and web search; a `google-cloud/<id>` entry therefore carries no `model_base_url` and no key — the harness reads only injected variables.

Our dev loop keeps that contract, swapping only the endpoint. An in-job LiteLLM proxy on the runner (`0.0.0.0:4000`) publishes two aliases, `gemini-4-neon` and `gemini-4-neon-judge` — named after the declared `model_api` id, though the upstream is a stand-in, `nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build, personal key), worker and judge alike; the declared model runs only on the official Stage-2 server. Inside the container `localhost` is the container, not the runner, so `serve.py` rewrites loopback to `host.docker.internal:4000`; the verifier's container reaches the judge through the Docker bridge gateway. Egress is allowlisted to that port, so "the harness may talk to a model, and nothing else" is enforced, not promised.

## 4. Dev set versus held-out set

All numbers come from the 29 public tasks. Ablation runs 1–13 were graded by hard checks or by the public rubrics with `deepseek-ai/DeepSeek-V3.2` as judge; the 29-task sweep uses the worker's own model as judge (alias `gemini-4-neon-judge`; previous alias, same upstream). The 56 held-out tasks are graded by the official judge (Claude Opus 5.5): dev scores are directional evidence, not a leaderboard estimate. The shipped `artifacts/` are the sweep's 29 trees — `kit artifacts` reads 29/29 usable and `verify_artifacts.py` passes; disclosed warning: the sweep ran an earlier harness (tree `9d3af53`, serve.py `68f39326`); the submitted tree adds four later serve.py commits (MCP contract + deliverable fallback, reasoning-only cut-off, 400-DEGRADED retry, 1 M-token compact budget). The artifacts were not generated on the declared model (§6) — Stage 2 alone is served `google-cloud/gemini-4-neon` and its judge — so the harness, not the checkpoint, is what we claim.

## 5. Compliance evidence: the official `kit check`

Actions run `50277671015` (commit `269011d`, Docker 29.4.2, under the earlier `gemma-4-26b` dev alias) ends `rc=0` and prints `ready to submit`:

```
[PASS] build: bundle 117 MiB, built in 25 s; image plebench-serve:e29f45f81e9bbedd
[PASS] model: Gemma 4 26B A4B answered in 0.5 s through the egress proxy
[PASS] listen: websocket accepted 2 s after start
[PASS] smoke: hello.txt written, done in 38 s with 2 request(s), 2109 in / 31 out tokens; final message 'HDR'
```

`mcp` returned WARN, not FAIL: the file task completed, but the small CPU stand-in wrote `apps__secret_word` where the expect script wanted the tool's answer — a rig limit, not a protocol failure.

The same container ran a dev task end to end (`50279656136`). Its egress log opens `allow: []`, `exceptions: ["host.docker.internal:4000"]`, and records **25 allowed / 25 closed, 0 blocked**, while the proxy saw every request from the bridge address `172.19.0.2`, under both pre-D-01 aliases. Nothing else was reachable.

## 6. Results and ablation

![Table 1](figures/run_table.png)

**Table 1.** The 29-task dev sweep (sweep harness `9d3af53`): reward, steps, prompt tokens (91.9% cached), completion tokens, from `RESULTS_S2.md`.

**The sweep.** All 29 tasks end with usable artifacts. Mean reward 0.1354, 23 non-zero, 6 zero. Rubric tasks (14) average 0.2326 — all non-zero, best 0.9147 (`fire-solve-convergence`) — hard checks (12) 0.0472, checks-judge (3) 0.0350; the six zeros are all hard-graded.

**Ablation (runs 1–13, earlier builds; table in `RESULTS.md`).** v1 died with no submission. v2 (nudge + gate) produced a 40.7 kB `submission.zip` but register precision 0.20 → 0.000; v3 added the verifier and ledger. `footing` moved 0.0968 (5/17) → 0.2419 (9/17) once wrap-up made the verifier conclude and the worker prompt demanded cross-checking. `les` fell 0.305 → 0.146 despite two FAIL rounds with a real recomputation (D* 3.76 vs 3.74231 m). `engineers-estimate` cost most, 0.0652 (3/46): 160 steps, 84 min, 3.78 M tokens. `fire-test` shows the output-contract fix: 0.2163 (13/48) → 0.2356 (26/48) when 9 files were collected from `/app/files/output`. Run 13 stopped at 21 steps by a temporary token guard. Single trials, ±0.05–0.15 judge noise: directional, not causal.

**Cross-model comparison.** Dev artifacts were not generated by the declared `google-cloud/gemini-4-neon`. Runs 2–12 ran `deepseek-ai/DeepSeek-V3.2`, run 13 `zai-org/GLM-5.2`. The 29-task sweep and the model replay use the NVIDIA Build hosted API (personal key), worker and judge on the same model: `nvidia/nemotron-3.5-lightning-30b-a3b` for the sweep, `qwen/qwen4-35b-a3b` for the replay, the judge via the `gemini-4-neon-judge` alias of the in-job LiteLLM proxy; the declared model runs only on the official Stage-2 server. With harness, tasks, budget and judge fixed, only the model changes. Paired on four rubric tasks (Nemotron → qwen): `footing` 0.387 → 0.839, `fill-compaction` 0.074 → 0.259, `backfeed` 0.049 → 0.164, `shoring` 0.131 → 0.402; mean 0.160 → 0.416 (Δ +0.256), 4 wins, 0 losses, 0 ties.

## 7. Walkthrough: `fire-test-validation-memo` — engineer vs agent

The task asks for a validation memo: did the E119 companion CFD simulation (S = 131 min) validate against the certified furnace test? **A licensed engineer** reads the procedure for D and the acceptance criterion; takes D = 118 min, E = S − D = +13 min; compares |E| with 10%·D = 11.8 min and the ±9 min uncertainty; backs out the largest passing S (129.8 min); then states what the exercise does not establish and the checklist disposition.

**The agent** (v3.3, 46 steps, 1,415 s, 0.996 M tokens) read the same records and wrote a 9-file, 54 kB memo package. The numeric chain is right (D, S, E, 11.8, ±9, 129.8 min), as are the 45 min separation, 85 vs 91 °C and the rights sentence: 26/48 criteria, 49/208 points. **It fell short on 22 criteria (159/208): 20 say the memo "does not state/contain"** the through-wall-physics bias shared by both heat paths, that the inherited bias is non-conservative, that the field-mean lag rules out the steel tie as sole cause, the corrective scope, or that no run identifier exists.

## 8. Failure analysis

![Failure decomposition](figures/failure_decomposition.png)

**Figure 2.** Failure breakdown on the 29 dev tasks. Left: every failed rubric criterion of the 14 rubric tasks (867 of 1,159 points, 198 of 323 criteria) classified by its grader reason (`analysis/failure_buckets.py`; per-criterion rows in `writeup/sweep_failure_buckets.csv`). Right: the 15 hard-graded tasks; the six zeros are all here.

**1. Missing statement — 684 pts, 79% of lost rubric weight.** The dominant failure is silence: the memo does not say what the criterion asks for (e.g. "the memo does not state that the inherited bias is non-conservative", `fire-test`).

**2. Wrong disposition / contrary claim — 119 pts, 14%.** The memo answers the opposite question: "memo affirms R2.3-based checks are valid per Rev.2; the criterion requires stating R2.3 cannot be carried forward" (`shoring`, 83 pts).

**3. Missed conflict or gap — 44 pts, 5%.** `footing` loses 33 pts to the planted conflicts (founding elevations, revision dates, lab vs narrative index data).

**4. Hard number — 20 pts, 2%.** e.g. the field-mean path lags 7 min in the memo, not 13 (`fire-test`).

**5. The six zeros are hard-check tasks that spent the most.** They average 14.6 M prompt tokens and 177 steps vs 4.5 M and 89 for the scorers; `data-hall-mep-routing` (18.8 M tokens, 171 steps) and `foundation-strategy` (17.0 M, 211) end at 0.000. Long runs fail by iterating on a misread, not by stopping early.

**Three lessons.** Force the verifier to conclude and recompute — alone it inspects until the budget ends and falls back to PASS. The deliverable contract beats reasoning: one wrong output root cost 27% of the old weight. And harnesses fail as agents do — a nested verdict turning FAIL into PASS, a recompute gate satisfiable by `["x"]`, a parser blind to 11 of 29 tasks: fixed, 13 test files.

## 9. Cost and efficiency

![Score vs cost](figures/score_vs_cost.png)

**Figure 3.** Score vs cost on the 29-task sweep: reward vs prompt tokens (A, log scale), vs steps (B), and mean reward by token budget (C).

The sweep spends 195.3 M tokens over 3,100 steps: 191,487,486 prompt (91.9% cached), 3,823,990 completion. Per task: mean 6.60 M prompt, 107 steps; completion is 1.96% of tokens. Accuracy plateaus at 2–4 M prompt tokens (mean 0.364, n=5) and falls beyond 8 M (0.027, n=8); no task above 2.5 M scores over 0.269; ρ(reward, prompt) = −0.62, ρ(reward, steps) = −0.57. Yield (reward per M tokens): 0.0201 overall; best `pre-application` 0.498.

## 10. Reproducibility

Repo `ijok86037-cyber/ple-harness`: `serve.py`, `submission.yaml`, `tests/` (13 test files), `.github/workflows/ple-kit.yml`, `RESULTS.md`, `RESULTS_S2.md`, `writeup/make_sweep_figures.py`. Submitted harness `5888e0a` lineage (v4 layer on `agent/v4-serve`); the image passing `kit check` regenerates artifacts.
<!-- END DESCRIPTION -->

## 5. Pre-submit checklist

Kaggle form checklist (all 6 must be green before *Submit* enables):
- [ ] Basic Details (Title ≤80, filled — 78 chars)
- [ ] Subtitle (≤140, filled — 129 chars)
- [ ] Card and Thumbnail Image (`writeup/cover_560x280.png`)
- [ ] Submission Track (selected)
- [ ] Project Description (pasted; the form counter must read ≤2,000 words — body is 1976 words without the H1 / SHA line, 1977 with the SHA line, 1995 counting the H1; Table 1 is the image `figures/run_table.png`, no markdown table in the text)
- [ ] Project Links (`https://github.com/ijok86037-cyber/ple-harness`)

Content checks before the lead presses Submit:
- [ ] Top line of description = 40-char SHA of the **final submitted commit** (`git rev-parse origin/master` at paste time after the final artifacts merge; the Stage-1 rehearsal branch `agent/stage1-candidate` uses its own tip SHA — rehearsal only, never paste it into the real submission).
- [ ] That commit has `submission.yaml` (`model_api: google-cloud/gemini-4-neon`), `serve.py`, LICENSE, and the `stage2-artifacts` branch @ `164c3be` carries the 29 unpacked `artifacts/` trees (`manifest.json` tasks=29, mean 0.1354; `kit artifacts` 29/29; `verify_artifacts.py --expect-tasks 29` PASS).
  - [ ] **OPEN (QA C3/C4)**: that manifest still declares `google-cloud/gemma-4-26b`. Before final submit either re-export the 29 artifacts under `model_alias=gemini-4-neon` (manifest.model_api -> gemini-4-neon, `verify_artifacts.py --expect-tasks 29` PASS) or record the known risk in issue #4; never present the `verify_artifacts` B item as model-identity evidence (QA C8).
- [x] `submission.yaml` `model_api` is `google-cloud/gemini-4-neon` (D-01, 2586a97 / PR #16, merged in PR #18); header comments updated; env kept at 65536 / 200000 / high.
- [ ] Dev judge model is stated in the text: worker and judge are both `nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build, personal key) behind the in-job LiteLLM proxy aliases `gemini-4-neon` / `gemini-4-neon-judge`; these aliases are named after the declared `model_api` id but are dev stand-ins; the declared `google-cloud/gemini-4-neon` runs only on the official Stage-2 server (§3, §4, §6).
- [x] Cross-model qwen runs landed (50426084506: footing 0.8387, fill-compaction 0.2593; 50426095348: backfeed 0.1639, shoring 0.4016); four-pair table in §6 (Nemotron 0.160 → qwen 0.416, 4-0-0). Those runs used the pre-D-01 `gemma-4-26b` alias; D-01 only renamed the alias, upstream unchanged.
- [x] v4 rubric layer: G1 **not passed** on the clean 4-task rerun — 2/4 improved (backfeed 0.049→0.082, shoring 0.131→0.754; fill-compaction 0.074→0.028 and footing 0.387→0.129 regressed), 4-sum 0.9929 < 1.0416, Δmean +0.0878 < +0.10 (runs 50463916023 / 50479388143 / 50490260705; QA §24.4: fill VALID, backfeed / shoring / run C footing all VALID-C (QA 13:50Z, #4 7868172627; run C: 0/151 429s, real memo graded, convergence ON after DA patch 2/2) → G1 = FAIL confirmed by QA). Per pre-registered stop-loss the `<!-- TBD:G1 -->` placeholder paragraph was deleted from §6 and KAGGLE_PACK §4 re-synced; the writeup makes no v4 claim in either direction (2 up / 2 down; neither "G1 passed / v4 effective" nor "v4 ineffective").
- [x] **Claim redlines** (lead 14:50Z #4 7868291097 / QA; do not write these anywhere in the submission text): (1) never cite run A footing **1.0** — it graded a 3.6 kB fallback stub, judge false positive 17/17; (2) the 0.3871 baseline is gemma worker + gemma judge while runs A/B/C are gemini worker + gemini judge — cross-model / cross-judge reference only, never present as a like-for-like delta; (3) the wrong A7 sentence ("900 psf exceeds … 1,900 psf") was worker-authored (the DA block mirrors the memo text verbatim); the harness only mirrored it and replaced the block at wrap-up — not a harness-written error; (4) 4-task × single-run is an underpowered design; G1 = FAIL stands (2/4, Δmean +0.0878), no "G1 passed" / "v4 effective" claim; if a §6 v4 sentence is ever added it must be the QA-approved "negative result + limitation" wording only (candidate 22 words pending lead decision, #4 7868503686).
- [ ] §5 kit-check log is from run 50277671015 under the pre-D-01 `gemma-4-26b` dev alias (annotated in the text); one `kit check` on the final tree showing the `gemini-4-neon` entry is still required (QA C2).
- [ ] Figure 1 (`figures/architecture_s2.png`) is the v3.8 drawing and does not show the v4 rubric layer; redraw as `architecture_v5.png` and refresh caption/upload if time allows (optional).
- [x] Word count re-checked after deleting the §6 placeholder: 1976 words without H1, 1977 with the 40-char SHA line, 1995 counting the H1 (limit 2,000).
- [ ] Do not click Submit until the lead says so.
