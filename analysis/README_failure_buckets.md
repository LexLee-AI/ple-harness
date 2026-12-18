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