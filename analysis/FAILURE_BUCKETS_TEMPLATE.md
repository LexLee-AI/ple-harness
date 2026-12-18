# Six-bucket decomposition — fill-in template (run `50301704972`, label `nemotron-lightning-30b`)

State: **template ready, sweep still in flight** (5 shards, `in_progress`).
When the run lands, run the two commands below; the script writes every number
this template asks for. Do not hand-copy from memory.

## 1. Run

```bash
cd <ple-harness checkout on agent/assist-analysis>
python3 analysis/after_sweep_buckets.py \
    --run-id 50301704972 --label nemotron-lightning-30b \
    --extra-dir <downloaded ple-logs-50300299707 tree> \
    --dev-set <ple kit>/eval/dev_set.yaml \
    --out analysis/out/nemotron-30b
```

* `--run-id` downloads **all** artifacts named `ple-logs-50301704972` by
  artifact id (a 5-shard matrix uploads five artifacts with the same name;
  `gh run download -n` refuses that, so the script does not use it).
* `--extra-dir` is the footing smoke run `50300299707` (`footing` =
  0.387 with the same upstream); `--first-wins` keeps the sweep's copy if the
  sweep also ran `footing`.
* Outputs: `failure_buckets.csv`, `failure_buckets_summary.json`,
  `failure_buckets.md`, `failure_buckets.png`, `six_bucket_table.md`,
  `coverage.json`.

## 2. Already landed (smoke run `50300299707`, upstream `nemotron-3.5-lightning-30b-a3b`)

One graded task, `footing-settlement-verification`: score **0.387**, 10/17
criteria, 24/62 weight; failed weight 38 = **b 33 (86.8%) + c 5 (13.2%)**,
zero-deliverable 0. Same taxonomy as Figure 2. (Not part of the 29-task table
until the merge; do not quote it as a sweep result.)

## 3. Six-bucket table to fill (after the sweep)

Replace each `{{…}}` from `six_bucket_table.md`; keep one decimal.

| # | bucket | failed weight | share | failed criteria | tasks (n) | top task | one-line example | rule ids seen |
|---|---|---:|---:|---:|---:|---|---|---|
| 1 | **a** — hard number / input selection | {{a_w}} | {{a_pct}}% | {{a_n}} | {{a_tasks}} | {{a_top}} | {{a_ex}} | {{a_rules}} |
| 2 | **b** — missed planted conflict / gap | {{b_w}} | {{b_pct}}% | {{b_n}} | {{b_tasks}} | {{b_top}} | {{b_ex}} | {{b_rules}} |
| 3 | **c** — missing required statement | {{c_w}} | {{c_pct}}% | {{c_n}} | {{c_tasks}} | {{c_top}} | {{c_ex}} | {{c_rules}} |
| 4 | **d** — wrong disposition | {{d_w}} | {{d_pct}}% | {{d_n}} | {{d_tasks}} | {{d_top}} | {{d_ex}} | {{d_rules}} |
| 5 | **e** — verifier-induced / not captured | {{e_w}} | {{e_pct}}% | {{e_n}} | {{e_tasks}} | {{e_top}} | {{e_ex}} | {{e_rules}} |
| 6 | **f** — judge noise | {{f_w}} | {{f_pct}}% | {{f_n}} | {{f_tasks}} | {{f_top}} | {{f_ex}} | {{f_rules}} |

Header numbers to quote with the table:

* graded tasks **{{n_tasks}}/29**; missing: {{missing}}
* criteria {{criteria}}; passed weight {{w_pass}}/{{w_total}}; mean score {{mean_score}}
* zero-deliverable tasks (auto class **e**) {{zero_deliv}}

## 4. Checks before quoting (do not skip)

1. Open `failure_buckets.csv`; every failed criterion has `category` + `rule`.
   Sample the `rule` ids in the table (`{{a_rules}}` …) — a rule id tells you
   which auto rule fired; `ov-manual` means `analysis/overrides.csv` decided.
2. Class **e** is automatic only when the task wrote zero deliverable files.
   "Verifier pushed a wrong fix / rewrite dropped a passing statement" needs a
   manual row `run,task,index,class` = `…,e` in `analysis/overrides.csv`
   (read the verifier log; the grade file does not carry it), then re-run.
3. Class **f** (judge noise) is only the reasons that say the criterion is met
   while scoring 0. Report them, do not delete them.
4. Checks-graded tasks have `criteria: 0` — their failures live in check
   families and never appear in this table.

## 5. Where the numbers go in `writeup/WRITEUP.md`

| writeup §8 paragraph | bucket | what changes |
|---|---|---|
| 1. Deliverable not captured | e (zero files) | keep the `fire-test` v3.2 example, add sweep count if any |
| 2. Missing statement | c | weight / share / criteria from row 3 |
| 3. Missed planted conflict | b | weight / share; swap examples for the sweep's worst task |
| 4. Wrong disposition | d | row 4 |
| 5. Hard number / input selection | a | row 1 |
| 6. Judge noise | f | row 6 (should stay ~0.4%) |

`Figure 2` (`figures/failure_decomposition.png`) is the hand-classified 7-run
version; `failure_buckets.png` is the auto-classified sweep version. If both
appear, caption the second as "auto-classified, rule ids in `failure_buckets.csv`".
Budget line: keep total Writeup words <= 2000 (count with
`python3 -c "print(len(open('writeup/WRITEUP.md').read().split()))"`).

## 6. Fill log

| date | run | tasks graded | mean | a | b | c | d | e | f | who |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-18 | 50300299707 (smoke, footing only) | 1/29 | 0.387 | 0 | 86.8% | 13.2% | 0 | 0 | 0 | assist |
| {{date}} | 50301704972 | {{n}}/29 | {{mean}} | {{a}} | {{b}} | {{c}} | {{d}} | {{e}} | {{f}} | {{who}} |