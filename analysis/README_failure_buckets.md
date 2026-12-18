# Failure buckets, automatically (29-task ready)

`analysis/failure_buckets.py` turns any run tree into the per-criterion failure
breakdown that Figure 3 and rubric item 1 ("insight & failure analysis") need.
It replaces the hand-classified `analysis/criteria_breakdown.csv`, which only
covered five single-task runs.

    python3 analysis/failure_buckets.py ../solar4 ../glm52 \
        --out analysis/out --md analysis/out/report.md --figure analysis/out/fig3.png

Inputs: one or more directories containing `**/jobs/<dev|test>/<task>/verifier/grade.json`
(a downloaded `ple-logs-<run_id>` tree, or `ple/runs/...` straight from a local run).
Outputs: `failure_buckets.csv`, `failure_buckets_summary.json`, optional Markdown
table and a stacked-bar figure.

## Classes

Same taxonomy as `analysis/dev_failure_analysis.md`, so earlier text stays valid:

| class | meaning | auto rule |
|---|---|---|
| a | hard-number / input-selection error | numeric mismatch in the judge reason, no omission verb |
| b | missed planted conflict or missing-information gap | omission verb **and** the criterion is about a conflict/gap |
| c | missing required statement (procedural/clause/scope) | omission verb and a procedural criterion, else generic |
| d | wrong disposition / over-claimed conclusion | disposition wording in the criterion, reason not an omission |
| e | verifier-induced or uncaptured | fires when the task produced **zero** deliverable files |
| f | judge noise | reason text says the criterion is met while scoring it 0 |

Every row carries the id of the rule that fired (`rule` column), so any
classification can be inspected or overruled. Manual overrides go in
`analysis/overrides.csv` with `run,task,index,class` (this is how class `e`
"verifier pushed a wrong fix" is recorded — it needs the run log, which the
grade file does not carry).

## Notes

- `deliverable_files == 0` makes every failed criterion class `e`; that is the
  honest reading of a run that wrote nothing (`footing-settlement-verification`
  in run 50241293502 scores 0.000 that way).
- Checks-style tasks carry no rubric list, so they appear with `criteria: 0`;
  their failure mode lives in the check families, not here.
- Smoke test on the two downloaded runs: solar-supplemental-review 4/22
  criteria, 7/77 weight, class c 60 / d 10 — consistent with the hand table.
## The 29-task sweep table

`analysis/dev29_table.py` reads any number of shard trees and writes one row per
dev task — score, criteria/points, steps, tokens in/cached/out, requests, wall
time, verifier time, deliverable files:

    python3 analysis/dev29_table.py ../runs/B0_* ../runs/B1_* ... \
        --out analysis/dev29 --md analysis/dev29/report.md --figure analysis/dev29/bars.png

It dedupes by `finished_at` (a retry supersedes an earlier attempt), reports
`tasks seen / 29`, and classifies tasks from the published dev table (14 rubric,
12 checks, 3 checks-judge), so a rubric task that produced no grades still reads
as rubric rather than checks.

## Paired cross-model check

    python3 analysis/cross_model.py A/dev29_tasks.csv B/dev29_tasks.csv \
        --labels "gemma-4-26b" "gpt-oss-20b" --out analysis/xmodel --md ... --figure ...

Intersects the two sweeps, prints mean delta and win/loss/ties, excludes
unpaired tasks from the delta, and draws the paired dot plot. This is the
evidence rubric item 3 needs: same harness, same tasks, only the weights differ.

## Merging 5 shards (repo copy of the runbook's `/tmp/ple_merge.sh`)

    python3 analysis/merge_shards.py <run_id> --out /tmp/ple-merged --verify

Lists `ple-artifacts-<run_id>-s*`, downloads each with `gh run download`,
unions the task directories, and unions `manifest.json`'s `tasks` map (a naive
`cp -r` lets the last shard win and drops the other shards' entries). Prints
coverage `n/29`, the missing ids and any task two shards both wrote. It never
pushes: review, then run `kit artifacts` / `tools/verify_artifacts.py`.

## After a 5-shard sweep lands: one command

`analysis/after_sweep_buckets.py` is the whole pipeline from a run id to the
filled six-bucket table (template: `analysis/FAILURE_BUCKETS_TEMPLATE.md`):

    python3 analysis/after_sweep_buckets.py --run-id 50301704972 --label nemotron-lightning-30b \
        --extra-dir <ple-logs-50300299707 tree> --dev-set <kit>/eval/dev_set.yaml \
        --out analysis/out/nemotron-30b

- Downloads **every** artifact named `ple-logs-<run_id>` by artifact id: a
  5-shard matrix uploads five artifacts sharing that one name (verified on run
  `50300299707`, which has five), so `gh run download -n` refuses; this does not.
- Runs `failure_buckets.py --first-wins` over the shard trees first, then the
  `--extra-dir` trees (so the single-task smoke run only fills a task the sweep
  did not grade).
- Prints coverage `n/29` + missing ids, and writes `failure_buckets.{csv,json,md,png}`,
  `six_bucket_table.md` (class x weight x share x criteria x tasks) and
  `coverage.json`.
- `--skip-download --extra-dir TREE` runs it offline on a tree already on disk.

Landing test (smoke run `50300299707`, 1 task): footing 0.387, 10/17 criteria,
24/62 weight, failed weight b 33 (86.8%) / c 5 (13.2%), zero-deliverable 0.
