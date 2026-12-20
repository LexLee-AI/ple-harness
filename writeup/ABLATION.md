# Ablation ledger v1 — what was actually ablated, and what was not

**Status:** v1, 2026-12-20 09:2xZ, owner **worker** (Wave 1 W line).
**Scope:** dev-set evidence for the PLE harness: the required ladder **base → +nudge/gate → +verifier → +ledger → +v4 rubric → +hardcheck**, plus every existing non-controlled number that is often cited next to it.
**Rule of this file:** a number appears only with a run id and a source file/comment/line. A non-controlled pair is **never** presented as a causal ablation delta. Missing cells are written `— (no controlled run)`; they are not estimated.

**Cost wording (project red line):** every `$` below is **notional list-price accounting** at `gemini-4-neon` list rates (`$3/M` prompt, `$15/M` completion); actual cash outlay is **$0** (free NVIDIA key, GitHub Actions public-repo free tier, Kaggle free compute). Do not write "spent/paid".

## 0. Source key

| key | source | what it fixes in the record |
|---|---|---|
| **R1** | `RESULTS.md` on master (tables rows 1–13, harness version history, Key observations 1–8) | single-task runs 1–13, commits, worker/judge models, scores, token/step counts; judge-noise statement (`±0.05–0.15`, same criterion PASS/FAIL near-identical) |
| **R2** | `RESULTS_S2.md` + `writeup/sweep29.json` on master | 29-task v3.8 sweep: tree `9d3af53`, serve.py blob `68f39326`, nemotron worker+judge, 1 trial; mean **0.1354**, rubric 14 **0.2326**, checks 12 **0.0472**, checks-judge 3 **0.0350** |
| **B1** | v4 pilot bundles (manifests + trajectories + logs): runs `50513721538`, `50524217392`, `50524227707`, `50524237675`, `50578222679`; manifests commit `8a15c74`, tree `691cc4635a8acace…`; worker+judge nemotron; QA comments #4 `7881732421`, `7882447933` | v4 pilot 10-task per-task rewards/statuses/tokens; Q-007 log evidence |
| **B2** | Q1 / Q1B bundles: `50578229094` (commit `8a15c74`, bundle `tasks`: 4), `50588396248` (commit `14f6ebb`, tree `00768d2d…`, 2 tasks); QA #4 `7884009123`, `7882447933`; assist VM `runs/v4/compare29_partial.md`; #4 `7882461448` (Q-008 correction) | qwen replay 6 tasks, statuses, nominal costs, Q-008 corrected mean |
| **G1** | assist VM `runs/v4/g1_evidence_summary.md`, `KAGGLE_PACK.md:173`, `TASKS.md:25`, QA #4 `7868172627`, lead #4 `7868130239`; runs `50463916023`, `50479388143`, `50490260705` | G1 pre-registered 4-task gate; baseline vs v4 scores |
| **D** | assist VM `runs/v4/hc_evidence.md`, QA #4 `7870116737`, lead #4 `7870137306`; run `50496556187` | run D: INVALID/voided; do not cite its scores as evidence |
| **Q7** | `QUALITY.md` §3 Q-007 + #4 `7881732421`, `7882447933`; pre-application log `50578222679` L130; fire-solve `50578229094` | M6 `files=[] archive=None` empty-pass defect |

**Noise rule:** rubric/LLM-judge cells are single-trial unless stated otherwise; use the recorded judge-noise scale `±0.05–0.15` (`R1` Key observation 4) when asking whether a delta is distinguishable from noise. `checks` rows are deterministic hard-check scores, but `n=1` still cannot separate task variance from mechanism effect. Nothing in this file has multi-trial variance (`n_trials=1` everywhere).

---

## 1. The required controlled ladder: **0 of 6 rungs are controlled**

A **controlled** rung means: one pinned harness tree, same worker and judge, same task set, same grading protocol, `n_trials ≥ 2` (or at least an explicitly pre-registered `n=1` multi-task set), and **only one layer toggled**. No such A/B pair exists in the repository as of 2026-12-20 09:2xZ. The honest controlled table is therefore:

| required rung | what is supposed to change (only this layer) | controlled runs (same tree, same judge, one toggle) | n (tasks × trials) | controlled score A → B | Δ_controlled | closest observation (all **不可比**, see §2) |
|---|---|---|---:|---|---|---|
| **base** (bare ReAct) | starter loop, no nudge/gate/verifier/ledger/v4 | — none | 0 | — | — | run #1 wind `0.000` (died with no submission) — `R1` row 1 |
| **+ nudge / gate** | deliverable reminders at tool rounds 8/20/40/80 + final-answer gate | — none (no `v1 × v2` same-model multi-task pair) | 0 | — | — | xref §2.1 row 1: wind `0.000 → 0.000`, but worker model also changed (`Bailian deepseek-v4-pro → SiliconFlow DeepSeek-V3.2`) → two co-vars |
| **+ verifier** | read-only verifier loop, recompute gate, wrap-up, collapse guard | — none | 0 | — | — | xref §2.1 rows 2–5: all single-task cross-version; v3 adds **verifier + collapse guard + bit ledger together** (`f48a732`, `R1` version history) |
| **+ ledger** | (a) v3 bit ledger; (b) v4 answer ledger + Direct answers + audit | — none; **bundled, not separately ablated** | 0 | — | — | (a) same commit as verifier `f48a732` (`R1`); (b) bundled with v4 rubric/hardcheck in every v4 run (`B1`, `B2`, `G1`) |
| **+ v4 rubric** | requirements ledger ≤24, numbered `## Direct answers`, blind auditor (≤2 bounce rounds) | — none (v4 runs also carry hardcheck layer; baseline is a different tree) | 0 | — | — | G1 4-task cross-tree: `0.160375 → 0.248219`, Δ `+0.087844`, 2/4 improved, **gate FAIL** (`G1`; **不可比**); pilot 10-task cross-tree raw `0.12679 → 0.13650` (`B1`; **不可比**) |
| **+ hardcheck** | deterministic M6/M4/M5/M3/M7 + convergence/hard cap | — none; bundled with rubric layer; run D was voided INVALID | 0 | — | — | no valid isolated number; run D `0.011111 / 0.000` both **INVALID / 作废** (`D`) — cannot be cited as an effect |

**Conclusion for Standard 1:** the repository currently supports **single-task cross-version anecdotes** and **two cross-tree observational datasets** (G1, pilot), **not** a same-tree same-judge layer-by-layer ablation. The writeup must not claim controlled causal deltas for nudge/gate, verifier, ledger, rubric, or hardcheck. A minimal dispatchable design to fill this table is in §4.

---

## 2. Non-controlled evidence (single list, explicitly **不可比**)

### 2.1 Single-task cross-version runs (`RESULTS.md` rows 1–13; all `n=1`)

All runs are GitHub Actions `ple-kit.yml`, `trials=1`, `attempts=1`; worker `deepseek-ai/DeepSeek-V3.2` and judge `deepseek-ai/DeepSeek-V3.2` except where noted (`R1` header). Single-task deltas below are **不可比** for multi-task ablation claims: task variance is unestimated, most rows bundle several commits, and rubric judge noise is `±0.05–0.15` (`R1` Key obs. 4).

| contrast (bundled changes) | task | run A → run B | commit A → B | score A → B | Δ | n | controls / noise | comparability |
|---|---|---|---|---|---:|---:|---|---|
| v1 → v2 (nudge + gate + time-left echo **and model change**) | `wind-diaphragm-shear` (checks) | `50038804500 → 50075617872` | — → `2874a57` | `0.000 → 0.000` (25 → 69 steps; v2 produced `submission.zip` 40,707 B / 9 sheets, register precision 0.20 → voided) | 0.000 | 1×1 | checks deterministic, but worker changed (`Bailian deepseek-v4-pro → SiliconFlow DeepSeek-V3.2`) + task single → **two co-vars** | **不可比** |
| v2 → v3 (verifier + collapse guard + bit ledger) | `wind-diaphragm-shear` (checks) | `50075617872 → 50088246066` | `2874a57 → f48a732` | `0.000 → 0.000` (69 → 97 steps; register precision 0.20 → voided; 2/36 families) | 0.000 | 1×1 | same worker/judge per `R1`; checks deterministic; single task + 3 mechanisms bundled | **不可比** |
| v3.1 → v3.2.2 (v3.2 recompute + v3.2.1 wrap-up/24-step + v3.2.2 worker prompt) | `les-mesh-resolution` (rubric) | `50107075662 → 50132880475` | `61108f3 → fba8a43` | `0.304878 → 0.146341` (5/14 → 4/14) | −0.158537 | 1×1 | rubric judge, single trial, noise `±0.05–0.15`; run #7 verifier FAIL×2 with recompute (`D* 3.76 vs 3.74231`, site 4.9% vs 2.4%) | **不可比** |
| v3.2 → v3.2.2 (same bundle as above) | `footing-settlement-verification` (rubric) | `50120703522 → 50132921251` | `fad1e3e → fba8a43` | `0.096774 → 0.241935` (5/17 → 9/17) | +0.145161 | 1×1 | rubric judge, single trial, noise; #5 verifier burned 20 steps → fallback PASS; #8 PASS with `recomputed=True` | **不可比** |
| v3.2 → v3.3 (v3.2.1/2.2 + output contract) | `fire-test-validation-memo` (rubric) | `50120664302 → 50224144294` | `fad1e3e → 635316c` | `0.216346 → 0.235577` (13/48 → 26/48) | +0.019231 | 1×1 | rubric judge, single trial, noise > Δ; #10 crashed on 429 at step 46 after 9 files were collected (54,053 chars) | **不可比** |
| v3.2.2+disk → v3.4 (429 wait ladder) | `solar-supplemental-review` (rubric) | `50222525839 → 50228665200` | `fba8a43 → b22c8ed` | `0.000000 → 0.090909` (0 files → 4/22 criteria, 3 files) | +0.090909 | 1×1 | rubric judge, single trial, noise; #11 crashed at request 4 on 429 TPM, #12 waited 75 steps | **不可比** |
| v3.6 + dev guard (budget stopped before deliverable) | `footing-settlement-verification` (rubric) | `50241293502` (only run) | `e18045c` | `0.000` (0 files, 21 steps, `TOKEN_BUDGET=420000`) | — | 1 | worker GLM-5.2 (first `google-cloud` host-mode), judge DeepSeek-V3.2; **not a score contrast** | failure, see §3 #6 |

Rows not shown (e.g. run #9 `engineers-estimate-check` `50210141168` = `0.065217` (3/10), 160 steps; run #3 `50088246066` etc.) are in `RESULTS.md` row-by-row with the same single-trial caveat; no pair exists for them.

### 2.2 Cross-tree multi-task observations (same worker+judge, different harness tree — **不可比**)

#### 2.2a G1 pre-registered 4-task rerun (`G1`; baseline tree `9d3af53`, v4 runs at `502c34f` / `0c37143` / `97114e6`)

- **Design:** 4 pre-registered rubric tasks, `n=4 tasks × 1 trial`, same nemotron worker+judge upstream as the v3.8 sweep; baseline is the 29-task sweep's same 4 tasks (`R2`). Gate declared before the run (`G1`): ≥3/4 improved **and** Δmean ≥ `+0.10`.
- **Result:** baseline mean **0.160375** → v4 mean **0.248219**, Δmean **+0.087844** (< +0.10), improved **2/4** (< 3/4) → **G1 FAIL** (lead #4 `7868130239`, QA #4 `7868172627`; recorded in `KAGGLE_PACK.md:173`).
- **Why 不可比 for per-layer ablation:** different harness tree (so not same-tree), single trial, rubric noise `±0.05–0.15`, and the v4 tree bundles rubric+hardcheck mechanisms; it cannot isolate `+v4 rubric` or `+hardcheck`.

| task | grading | v3.8 baseline (`R2`) | v4 (`G1`) | Δ | v4 run / validity |
|---|---|---:|---:|---:|---|
| `backfeed-energization-reply` | rubric | 0.049180 | 0.081967 | +0.032787 | `50479388143` · VALID-C |
| `shoring-design-verification` | rubric | 0.131148 | 0.754098 | +0.622950 | `50479388143` · VALID-C |
| `fill-compaction-acceptance` | rubric | 0.074074 | 0.027778 | −0.046296 | `50463916023` · VALID |
| `footing-settlement-verification` | rubric | 0.387097 | 0.129032 | −0.258065 | `50490260705` (run C, real memo) · VALID-C |
| **mean (n=4)** | | **0.160375** | **0.248219** | **+0.087844** | **2/4 improved; gate FAIL** |

Note on run A: its footing row `1.0 INVALID` graded a 3,657 B fallback stub (`G1`), so it is not used; run C is the valid footing retest.

#### 2.2b v4 pilot 10-task matched against v3.8 sweep (`B1` vs `R2`; tree `8a15c74` vs `9d3af53`)

- **Design:** 10 tasks that have both a v4 pilot result (runs `B1`) and a v3.8 sweep result (`R2`); same nemotron worker+judge; `n=10 tasks × 1 trial`; `shards=1`, ≤2 tasks/job reruns for shard1 after the ENOSPC incident (§3 #10); pre-application run separately `50578222679`.
- **Why 不可比:** different harness tree, single trial, rubric noise `±0.05–0.15`, and **4/10 tasks are INVALID** (QA `B1`). The v4 tree bundles rubric+hardcheck+convergence; no layer is isolated.

| task | grading | v3.8 r (`R2`) | v4 r (`B1` manifest) | Δ | v4 validity | v4 run |
|---|---|---:|---:|---:|---|---|
| `pre-application-capacity-response` | rubric | 0.6154 | 0.589744 | −0.025656 | VALID-FULL | `50578222679` |
| `fill-compaction-acceptance` | rubric | 0.0741 | 0.277778 | +0.203678 | VALID-FULL | `50513721538` |
| `solar-supplemental-review` | rubric | 0.0519 | 0.025974 | −0.025926 | VALID-FULL | `50524227707` |
| `roof-deck-design` | checks | 0.0714 | 0.157143 | +0.085743 | VALID-C | `50513721538` |
| `wind-diaphragm-shear` | checks | 0.0000 | 0.011111 | +0.011111 | VALID-C | `50524217392` |
| `seismic-diaphragm-shear` | checks | 0.0824 | 0.000000 | −0.082400 | VALID-C | `50524227707` |
| `shoring-design-verification` | rubric | 0.1311 | 0.303279 | +0.172179 | **INVALID** (`ledger source=code`) | `50513721538` |
| `cooling-water-flush-plan` | checks | 0.0528 | 0.000000 | −0.052800 | **INVALID** | `50513721538` |
| `data-hall-device-takeoff` | checks | 0.1565 | 0.000000 | −0.156500 | **INVALID** | `50524237675` |
| `division-26-specifications` | checks | 0.0323 | 0.000000 | −0.032300 | **INVALID** | `50524237675` |
| **mean (n=10, manifest raw)** | | **0.126790** | **0.136503** | **+0.009713** | 3 VALID-FULL · 3 VALID-C · 4 INVALID | |

- Raw manifest mean **0.1365** includes the INVALID shoring reward `0.303279`; under the QA Q-008 convention **INVALID=0** (`#4 7882461448`) the same 10 tasks give **0.106175** (Δ vs matched baseline **−0.020615**). Effective valid-6 mean is **0.176958**. Both are reported so readers do not mix the two conventions; neither is a controlled causal estimate.
- Outcome count (raw): 4 improved (fill, roof, shoring[INVALID], wind), 6 worse; `n=1` per task; do not cite “v4 improved the pilot” or “v4 hurt” from this table.

### 2.3 Cross-model replay — **model comparison, not an ablation** (`B2`)

Keep this separate from the harness ladder: worker changed (nemotron → qwen), judge alias `gemini-4-neon`; harness/tasks fixed only within a run.

| comparison | task set | worker | score A → B | Δ | n | source |
|---|---|---|---:|---:|---:|---|
| v3.8 sweep → v4 qwen replay (different tree **and** different worker: **不可比**) | same 6 rubric tasks: fire-solve, pre-app, footing, shoring, fill, solar | nemotron → qwen | 0.362383 → 0.571687 | +0.209304 | 6×1 | `B2` `compare29_partial.md`; #4 `7882046373`, `7882402979` |
| same v4 pin 8a15c74, qwen vs nemotron (same tip, different worker; **model comparison**) | 4 overlap tasks: pre-app, fill, shoring, solar | qwen vs nemotron | 0.223374 (nem, INVALID=0) → 0.693709 (qwen) | +0.470335 | 4×1 | `B2`; #4 `7882447933`, `7882461448` (Q-008: earlier 0.299194/`+0.3945` wrongly counted INVALID shoring; corrected) |

Q1/Q1B per-task details useful only as provenance: qwen `50578229094` fire-solve `0.348837` VALID-C, fill `0.611111` VALID-FULL, footing `0.306452` VALID-FULL, shoring `0.368852` VALID-FULL; `50588396248` pre-app `0.794872` VALID-FULL, solar `1.000000` VALID-FULL (`B2`; QA #4 `7884009123`). Nominal cost of those 6 qwen tasks = **$147.90** list-price (`B2`; cash `$0`); pilot 10 nominal = **$214.69** list-price (`B1` manifests tokens × list rates; cash `$0`). Cost is tracked for the Pareto axis but is not used as a causal ablation delta.

---

## 3. Failure attempts (single list; do not fold into positive evidence)

| # | failed attempt | what happened (observed, not opinion) | evidence | status / lesson |
|---:|---|---|---|---|
| 1 | Verifier degenerated to PASS | v3.1/v3.2 verifier burned all 20 steps with no verdict → fallback PASS; recompute gate never fired; footing `0.096774`, fire-test `0.216346` | `R1` runs `50120703522` (#5), `50120664302` (#6); Key obs. 1 | fixed by v3.2.1 wrap-up + 24-step budget + v3.2.2 review prompt |
| 2 | `recomputed_ok` satisfiable by `["x"]` | `recomputed_ok({"verdict":"PASS","recomputed":["x"]})` returned True | `R1` v3.5 row; `tests/test_review_fixes.py` (F6) | fixed: only substantive recompute objects/text accepted; regression test exists |
| 3 | Deliverable parser blind to 11/29 dev instructions | `parse_deliverables` covered 18/29 paths; wrong output root lost files | `R1` v3.5 row; run #10 `50224144294` collected 9 files / 54,053 chars after v3.3 | fixed v3.3/v3.5; run #10 criteria 13/48 → 26/48 (`0.216346 → 0.235577`) but single-task, 429 at step 46 |
| 4 | G1 rubric-expansion gate FAIL | 4 tasks: 2/4 improved, mean `0.160375 → 0.248219`, Δ `+0.087844 < +0.10`; per-task: backfeed +0.032787, shoring +0.622950, fill −0.046296, footing −0.258065 | `G1`; lead #4 `7868130239`; QA #4 `7868172627`; `KAGGLE_PACK.md:173` | pre-registered stop-loss → stopped rubric expansion; `<!-- TBD:G1 -->` deleted; no v4 effectiveness claim |
| 5 | Two evals on one SiliconFlow key → 429 starvation | fire-test #10 crashed at step 46 (after files), solar #11 crashed at request 4 (0 files) | `R1` runs `50224144294` (#10), `50222525839` (#11); Key obs. 5 | never run concurrent evals on same key; v3.4 wait ladder + later free NVIDIA key serial dispatch; red line: 429 → stop/report, no paid fallback |
| 6 | Dev token guard killed run before deliverable | run #13 GLM-5.2 stopped at step 21 by `TOKEN_BUDGET=420000`, 0 files, score `0.000` | `R1` run `50241293502` (#13); Key obs. 8 | budget must leave room for finish + deliverable; v4 convergence never defers before deliverable (PR #44 / tree `8a15c74`) |
| 7 | Hard cap only converged, did not stop | run D data-hall after `convergence ON` burned 30 more rounds: terminal prompt 20,263,478, nominal `$63.16`; wind terminal 17,639,867, nominal `$57.11`; both QA **INVALID** | `D`; `50496556187` logs; QA #4 `7870116737`; lead #4 `7870137306` | **run D 作废，不引用分数**; PR #52 added convergence round cap (merged `14f6ebb`) |
| 8 | Run D hardcheck proof invalid | wind `v4 ledger: n=12 source=code` (requires `source=llm`), residual hc defects; data-hall had no `v4 hc` lines after 30-round cutoff (`source=llm` but missing gate) | `D`; QA #4 `7870116737` | both INVALID → no hardcheck effect claim; re-tip after fixes; do not use `0.005556` run score |
| 9 | Run A graded a fallback stub | `50463916023` footing scored `1.0` **INVALID**: 3,657 B stub graded, 3× `GRADER_FAILED`; real memo absent | `G1`; QA #4 `7868172627`; `TASKS.md:25` | fixture/gate bug fixed before run C; footing retested `0.129032` VALID-C |
| 10 | 5 tasks/job filled runner disk | pilot `50513721538` shard1 `kit(1)` ENOSPC after 88.7 min, 5 tasks, 0 uploads; shard0 succeeded; same-tree reruns `50524217392`/`50524227707`/`50524237675` + preapp `50578222679` | lead #4 `7872544432`/`7880103884`; PR #49 disk guard (`max_tasks_per_job=2`, 30 s sampler, safe prune); `B1` | rule: ≤2 tasks/job; guard logs `disk_guard.log`; shard1 reruns are source of pilot tasks |
| 11 | M6 contract empty pass (Q-007) | pre-app `50578222679` log L130 `v4 hc M6 contract: files=[] archive=None`; fire-solve `50578229094` same; M6/M4 skipped defects=0 | `Q7`; `QUALITY.md` Q-007; #4 `7881732421`, `7882447933` | fixed by PR #58 merged `6c84168` 09:23Z: single instruction-named `.docx/.md/.csv` fallback; tests group 1b |
| 12 | Prompt hard cap overshot during convergence | fire-solve `50578229094` L357 `convergence ON (hard cap prompt tokens 12002910 >= 12000000)`; terminal prompt 13,125,131 (13.13M), VALID-C `0.348837`, nominal `$41.87` | `B2` `50578229094` accept JSON; QA #4 `7882447933` | first hard-cap→convergence observation; PR #52 `HC_HARD_CONVERGE_MAX_ROUNDS` default 10 / cost-cap 0; new tip `14f6ebb` not yet exercised by this task |
| 13 | INVALID result counted in cross-model mean (reporting) | 4-task nem v4 raw `0.299194` (includes INVALID shoring `0.303279`) vs qwen `0.693709` gave wrong Δ `+0.3945`; corrected INVALID=0 nem `0.223374`, Δ `+0.4703` | #4 `7882447933` (Q-008), `7882461448`; `compare29_partial.md` | Q-008 CLOSED; always state `INVALID=0` and baseline/tree on every mean; keep raw value alongside if shown |

---

## 4. What a real controlled ablation needs (proposal only; no numbers)

No run has been dispatched for this grid in v1. If lead/QA allocate free-resource runs, the smallest meaningful controlled grid is:

1. **Pin** one harness tree and one worker+judge endpoint (same model, same judge alias); `trials ≥ 3` per cell to estimate trial/judge noise, or pre-register `n=4 tasks × 1 trial` with paired deltas and report INVALID separately.
2. **Task set:** fixed before dispatch, at least 4 tasks spanning rubric and checks (e.g. the G1 4 rubric tasks + `wind-diaphragm-shear` checks + one checks-judge task), never re-shard per rung in a way that changes task allocation.
3. **Toggles available on `agent/v4-serve@6c84168`** (line-refs checked): `DELIVERABLE_NUDGE_AT` (`serve.py:103-106`; `""` → empty tuple, nudge off), `DELIVERABLE_GATE_ATTEMPTS` (`serve.py:113`; `"0"` = gate off), `VERIFY_ROUNDS` (`serve.py:159`; `"0"` = verifier off), `VERIFY_MAX_STEPS` (`serve.py:161`), `LEDGER_ENABLED` (`serve.py:184`; `"0"` = ledger layer off), `AUDIT_ROUNDS` (`serve.py:186`; `"0"` = audit off), `HARDCHECK_ENABLED` (`serve.py:2706`; `"0"` = off), `HC_ROUNDS` (`serve.py:2707`; `"0"` = layer off), `TOKEN_BUDGET` (`serve.py:109`). These are injected into the serve container through `submission.yaml` top-level `env:` (`kit/spec.py` validates → `kit/check.py:866` updates runtime env → `eval/run.py` private env file → `kit/harbor_agent.py:466-469` → `kit/stack.py:963-964` docker `--env-file`). **Correction (was wrong above):** nudge and gate do have clean off-switches (`DELIVERABLE_NUDGE_AT=""`, `DELIVERABLE_GATE_ATTEMPTS="0"`). The historical v3 verifier+ledger were introduced in one commit (`f48a732`), so a historical commit-level `+verifier` vs `+ledger` split is still not possible; on the current head the layers can be toggled separately, which supports a **current-head toggle ablation**, not a reconstruction of the historical commit ladder. A two-arm current-head grid v2 is posted to #4 for lead approval.
4. **Grid (suggested):** 6 rungs × 4 tasks × 3 trials = 72 attempts (nominal, free resources only), or first a 2-task × 3-trial × 4-rung pilot (24 attempts) to measure variance. Use `shards=ceil(n/2)` with ≤2 tasks/job (PR #49 guard) and pre-register gates before dispatch.
5. **Log fields per cell:** run id, tree/commit, model+judge, task, trial, reward, VALID-FULL/C/INVALID, steps, prompt/completion tokens, nominal `$`, convergence/round-cap, hc defects, 429/retry counts; write raw bundle paths and a machine-readable table into `writeup/` rather than hand-copying numbers.
6. **Reporting:** show controlled Δ per rung with n, trial SD, wins/losses, INVALID count, nominal cost; keep all §2 non-controlled tables in this separate appendix, never mixed into the controlled table.

---

## 5. One-line honest summary

- **Controlled same-tree/same-judge ablations in repo:** **0**; all six required rungs are `— (no controlled run)`.
- **Best single-task cross-version evidence:** v3.2→v3.2.2 footing `+0.145` (`n=1`, noise `±0.05–0.15`, bundled), les `−0.159`, fire-test `+0.019`, solar `+0.091`, wind v2/v3 `0→0` (`R1`).
- **Cross-tree v4 observations:** G1 4-task `0.160375→0.248219` Δ `+0.0878` (2/4, gate FAIL); pilot 10-task raw `0.12679→0.13650` Δ `+0.0097` (`4/10 INVALID`; INVALID=0 `0.10618`, Δ `−0.0206`) — both **不可比** for per-layer causal claims.
- **Do not cite:** run D `0.005556`/`0.011111` (voided INVALID), run A footing `1.0` INVALID stub, any INVALID score in a mean without `INVALID=0` label, or any `$` as cash spent.