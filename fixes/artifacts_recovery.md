# Offline recovery of `artifacts/` for 5 dev tasks (worker session 38461115422150402)

## What

`artifacts/` on branch `agent/artifacts-recover` holds 5 dev-task artifact
folders recovered from runs whose exported artifacts were discarded by the
runner (`commit_artifacts=false` on every dispatch so far). No API spend.

| task | source run | harness commit | recorded reward | files |
|---|---|---|---|---|
| wind-diaphragm-shear | `lex-ple-harness-20261217-152756` (50088246066) | `f48a732` (v3) | 0.0 | 1 |
| les-mesh-resolution | `lex-ple-harness-20261217-165747` (50107075662) | `61108f3` (v3.1) | 0.304878 | 6 |
| footing-settlement-verification | `lex-ple-harness-20261217-190500` (50132921251) | `fba8a43` (v3.2.2) | 0.241935 | 2 |
| solar-supplemental-review | `lex-ple-harness-20261218-041447` (50222525839) | `a0c7348` (v3.2.2+disk) | 0.0 | 0 |
| fire-test-validation-memo | `lex-ple-harness-20261218-042453` (50224144294) | `635316c` (v3.3) | 0.235577 | 8 |

Where duplicates existed the best-scoring run's folder was kept
(fire2 > fire1; foot2 > foot1; les1 > les2). `eng1` could not be rebuilt
because its capture lists a hidden-dir file
(`app/tools/.apps_data/.../config.json`) that the GitHub log-upload glob did
not include; `sf1`/`run1_deepseek` have no capture. `solar3` is a real
zero-deliverable run (0 files, empty final message): the review still counts
it *usable*; it will grade 0.

## How (official code only, no hand edits of task content)

1. Downloaded `ple-logs-<run id>` for each run (`gh run download ... -n ple-logs-<id>`).
   The logs contain every trial's `deliverables/` (`capture.json`, `files/`,
   `final_message.md`) and `agent/trajectory.json`.
2. Rebuilt the run's `export.json` the way `eval/run.py` writes it
   (`export.save_record` with rows from `results.json`, harness provenance
   `export.provenance(<worktree at that run's commit>, name, model_api)` and
   `artifacts.dev_set_digest`).
3. `export.run_artifacts(run_dir)` -> the run's `artifacts/` folder from the
   official `export.task_folder` / `export.export_run` code path.
4. `python -m kit artifacts <entry> --from <run dir>` (`export.import_run`)
   merged the five task folders into `artifacts/` in chronological order.

`python -m kit artifacts <entry>` now reports `5 of 29 dev tasks usable`;
`python -m kit validate <entry>` -> ok. Expected warning: "the harness changed
after these artifacts were made" (per-task `tree` records each run's commit;
top-level `harness` is the last import, v3.3 `635316c`).

## Notes for MainAgent before merging

- `artifacts/**` is MainAgent-owned per COLLAB.md: merge this branch, don't
  cherry-pick the manifest piecemeal. A later `eval/run.py` run with
  `-f commit_artifacts=true` replaces folder-by-folder on top of this
  (only the tasks it measures), so these 5 stay unless re-measured.
- Recovered artifacts must never be edited by hand afterwards.
- Recovery script: worker VM only (`work/recover/recover_all.py`), not
  committed.
