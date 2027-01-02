# lex-ple-harness

Entry for the **Google – Agent Harness on Physical-Engineering's Last Exam (PLE)** competition: a model-agnostic engineering-agent harness with deterministic deliverable guards, a read-only verifier, rubric accounting, and an optional (default-off) CFEC evidence/budget layer.

- **Declared model:** `google-cloud/gemini-4-neon` (see `submission.yaml`; Stage 2 injects the endpoint, key and model id).
- **Kaggle writeup:** `Daemons don't count: telemetry pitfalls and deliverable gates in a PLE harness` (v6.9), submitted as `new-writeup-1797570832692`; text and provenance are in `writeup/`.
- **Submitted reference commit:** `0279a962cbc1e1e8f263adf7186f8cab94a59046` on branch `submission-refresh-20261231` (parent `33edc24`; harness tree `6d9bd46d…` unchanged). Its full `kit check` run `53245685589` passed on 2027-01-02 (`ready to submit`). `master` has advanced since (post-submission P2 code and documentation); its `artifacts/` tree is synced to this submitted commit, and the writeup's 40-character line remains this checked commit. See `writeup/README.md` for the submission-reference rule and history.
- **License:** Apache-2.0 (`LICENSE`).

## Repository layout

| Path | Purpose |
|---|---|
| `serve.py`, `taskbridge.py` | WebSocket harness server and taskbridge transport. Speaks the OpenAI chat API; runs the worker, deliverable gate, verifier and context compaction. |
| `submission.yaml` | Entry manifest: model, install/serve commands and model settings. |
| `artifacts/` | Committed dev-set artifact tree synced to submission commit `0279a96…` (`artifacts/manifest.json` + 29 task directories), read by `kit artifacts`. |
| `writeup/` | Kaggle writeup text, figure sources, `KAGGLE_PACK.md` and submission provenance. |
| `RESULTS.md`, `RESULTS_S2.md` | Dev-set ablation log and Stage-2 preparation notes. |
| `tests/` | Offline unit, scripted-loop, environment-contract and end-to-end smoke tests. |
| `.github/workflows/ple-kit.yml` | GitHub Actions: `validate`, `test`, `artifacts` offline; `check` / `eval` with an in-job LiteLLM proxy (secrets `LOCAL_MODEL_KEY` / `NVIDIA_KEY`). |
| `P2_GATE_PROTOCOL.md`, `cfec*.py`, `tools/cfec_structure_scan.py` | P2 CFEC/evidence/budget gating work. **Default off** (`CFEC_ENABLED=0`, `CFEC_EVIDENCE_ENABLED=0`, `CFEC_BUDGET_ENABLED=0`); the submitted runtime behaves as the v6.9 harness unless those flags are explicitly enabled. |

## What the harness adds over the starter sample

| Layer | Mechanism |
|---|---|
| Deliverable gate | Rejects a final answer until a usable deliverable exists (non-empty file or directory); feedback names the container-side state and absolute path. |
| Output contract | Resolves a relative `output/` against the session workdir (`/app/files/output`, not `/app/output`) and lists all deliverable paths. |
| Deliverable nudge | Reminds the worker at tool rounds 8/20/40/80 if no deliverable exists yet. |
| Independent verifier | Read-only `bash`/`read_file` verifier returns `PASS`/`FAIL` with checked items and independent numeric recomputations; `FAIL` is fed back as a numbered defect list (up to 2 rounds). PASS without inspection or recomputation is re-asked once. |
| Collapse guard + bit ledger | Compaction re-injects dropped deliverable paths and preserves external state bits (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`). |
| v6 deliverable guards | Syntax-repair mode/rewrite phase, large-read preview, helper-source stub, guide converter and catalogue hints, review/verification/revision coverage hints, archive-contract checks and task-limited memo self-checks. |
| Budget/time | 21,600 s attempt budget; verifier cap 600 s and minimum 600 s remaining; 180 s reserved for finalization. |

The harness reads only evaluator-injected variables: `MODEL_NAME`, `MODEL_BASE_URL` / `OPENAI_BASE_URL`, `MODEL_API_KEY` / `OPENAI_API_KEY`. Nothing model- or key-specific is hard-coded. Stage 2 blocks custom keys, external model servers and web search.

## Results (dev set, 29 tasks)

- **Committed fresh dev artifacts (manifest created 2027-01-01T18:48:31Z; submitted tree `6d9bd46d…`):** 29 tasks all at the submitted harness tree (full sweep plus same-tree reruns); **9/29 tasks ≥ 0.60**, sum `9.29228`, mean `0.320423448276` (manifest SHA256 `ba45e7d2…`, created 2027-01-01T18:48:31Z, 29/29 task trees matching). The nine passing tasks are `fill-compaction-acceptance 1.000000`, `fire-test-validation-memo 1.000000`, `fire-solve-convergence 0.930233`, `pre-application-capacity-response 0.897436`, `les-mesh-resolution 0.865854`, `solar-supplemental-review 0.753247`, `footing-settlement-verification 0.741935`, `landscape-sheet-revision 0.662338`, `emergency-spillway-check 0.621622`.
- **QA analysis-branch scoreboard v60/v61 (separate from committed artifacts):** 9/29 tasks ≥ 0.60, sum `8.967096257306`, mean `0.309210215769`, gap `8.432903742694` (rubric 14 tasks sum `8.440018089239`; checks 15 tasks sum `0.527078168067`). Source: analysis branches `agent/qa-scoreboard` @ `5bc78b2` and `agent/p2-scoreboard-v61` @ `c5eefdf` (`analysis/QA_29_TASK_SCOREBOARD.md` on those branches).
- **Kaggle writeup body (updated 2027-01-02):** reports the committed-artifact numbers (9/29 ≥ 0.60, mean `0.320423448276`), the new kit check `53245685589` on `0279a96…`, and the separate v61/v60 analysis scoreboard; also discloses the P1-84 negative canary and states the legacy `stage2-artifacts` branch is not submitted.
- **P1-84 negative result:** `solar-witness-test-package` canary `52592936635` @ `daff7364` scored 30/67 = 0.447761, below its 41/67 gate; recorded as negative, not retried.
- **P2 C1 canaries:** 6 runs on frozen tree `59f3fba5` returned **C1 FAIL** (condition 1 grader execution and condition 3 prompt budget failed; condition 2 not judgeable from run-side evidence; condition 4 passed) → **C2 stop-loss**, no new runs dispatched, no G2 entry. Details are recorded in `P2_GATE_PROTOCOL.md` and on analysis branch `agent/p2-scoreboard-v61` (`analysis/QA_29_TASK_SCOREBOARD.md`).
- **Artifact freshness resolved:** the submitted commit `0279a96…` carries 29 artifacts all at its harness tree (full sweep plus same-tree reruns) (`kit artifacts`: 29/29 usable; five task-diff warnings: `engineers-estimate-check`, `solar-witness-test-package`, `pre-application-capacity-response`, `permission-to-operate-memo`, `backfeed-energization-reply`); `master`'s `artifacts/` is synced to the same manifest (`ba45e7d2…`, mean 0.320423), so the public repo matches these numbers. The old intermediate export (`8922036f`, mean 0.219171) is superseded; legacy `stage2-artifacts` @ `164c3be` (`gemma-4-26b`, mean 0.1354) is not part of the submission. Details in writeup §7 and `writeup/KAGGLE_PACK.md`.

## Validate and test locally

```bash
# Kit validation (from a PLE kit checkout with its .venv)
.venv/bin/python -m kit validate /path/to/ple-harness
.venv/bin/python -m kit artifacts /path/to/ple-harness

# Offline tests (plain Python; pytest markers are compatible with pytest as well)
python3 -m pytest tests/test_harness_v3.py tests/test_review_fixes.py tests/test_stage2_env.py -q
python3 -m pytest tests -q   # full offline suite (690 tests on master)
python3 tests/stage2_smoke.py

# Writeup gate (word budget, SHA line, body/PACK sync, claims lint)
python3 tools/writeup_gate.py --root .
```

The `artifacts/` tree passes `kit artifacts` as 29/29 usable with five known task-diff warnings (`engineers-estimate-check`, `solar-witness-test-package`, `pre-application-capacity-response`, `permission-to-operate-memo`, `backfeed-energization-reply`). Full `kit check` requires Docker and is run through the GitHub Actions `ple-kit` workflow. `tools/verify_artifacts.py` compares `manifest.harness.tree` with HEAD, so on `master` its F check is expected to differ (master has post-submission P2 code while `artifacts/` is the submitted run's tree); run it at the submitted commit `0279a96…` for the full A–F pass.

## Stage 2 evaluation contract

Stage 2 injects every model setting and blocks custom keys, external model servers and web search. `serve.py` reads only what the evaluator injects:

| Variable | Value |
|---|---|
| `MODEL_NAME` | model id, e.g. `gemini-4-neon` for `google-cloud/gemini-4-neon` |
| `MODEL_BASE_URL` / `OPENAI_BASE_URL` | evaluator gateway URL (`.../v1`); `MODEL_BASE_URL` wins, `OPENAI_BASE_URL` is the fallback |
| `MODEL_API_KEY` / `OPENAI_API_KEY` | entry key (same value in both); `MODEL_API_KEY` wins, `OPENAI_API_KEY` is the fallback |

`serve.py` binds `0.0.0.0:$PORT` through `taskbridge.py`, writes nothing inside `/opt/harness` (read-only in the serve container), and installs only `openai` + `websockets` from `requirements.txt`.

`submission.yaml` declares `google-cloud/gemini-4-neon` with `MAX_OUTPUT_TOKENS=65536`, `COMPACT_AT_TOKENS=200000`, `REASONING_EFFORT=high`: Gemini 4's maximum output is 65,536 tokens with thinking counted inside, and `high` is its effective maximum thinking level.

## License

Apache License 2.0 — see [LICENSE](LICENSE).
