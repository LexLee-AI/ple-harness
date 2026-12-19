# v4 harness — plan to lift the 29-task dev mean from 0.1354 to ≥ 0.30

Status: proposal (lead, 2026-12-19 04:40Z). Baseline: v3.8 sweep, 29 tasks, nemotron-3.5-lightning-30b-a3b
worker+judge, 1 trial, 6 h budget (`RESULTS_S2.md`). All changes below are harness-only: `serve.py`
prompts/loops, no task-specific strings, no compiled-in model.

## 0. Pre-registered pass criteria (same 29 tasks, same judge, same budget)

| bucket | v3.8 | v4 target |
|---|---|---|
| overall mean | 0.1354 | **≥ 0.30** |
| rubric (14) | 0.2326 | ≥ 0.45 |
| checks (12) | 0.0472 | ≥ 0.15 |
| checks-judge (3) | 0.0350 | ≥ 0.10 |
| zeros | 6 | ≤ 1 |

Single trial, judge noise ±0.05–0.15: report paired per-task deltas against v3.8; a mechanism
that does not move its target bucket is reverted.

## 1. Where the points are lost (evidence)

1. **Rubric tasks** — 867 of 1,159 points lost over 14 tasks (`analysis/failure_buckets.csv`):
   684 pts (79%) "memo does not state" what the criterion asks; 119 pts (14%) wrong disposition /
   contrary claim; 44 pts (5%) missed conflict; 20 pts (2%) wrong number.
2. **Hard-check tasks** — grader re-run locally on the sweep's `wind-diaphragm-shear`
   `submission.zip`: `parse_ok=True`, `mean_p=0.0` (0 of 36 families engineered).
   `score = 0.40 p² + 0.40 G·O + 0.20 A·O`, `p = engineered/36`, `G` = all HARD families
   engineered, `A` = all engineered, `O = clip(bound/installed_cost)`.
   Failure causes: zone ids Z01–Z06 submitted vs truth Z11–Z32 (12 zones — as-built 2026 model and
   roof scan supersede the 2024 drawings); 27 piers submitted vs 73 reference segments;
   `constraint_register.xlsx` precision 0.47 < floor → registration voided → p = 0, all bonuses 0.
3. **Spend does not buy score** — the six zeros average 14.62 M prompt tokens / 177 steps; the 23
   scorers 4.51 M / 89. No task above 2.5 M prompt scores over 0.269; ρ(reward, prompt) = −0.62.

## 2. Mechanisms

### M1 — Requirements ledger + numbered direct-answers block (rubric layer)
- One extraction step on first user turn → `ledger.json`: `{id, kind, text, source_quote}` with
  `kind ∈ {question, conflict, number, disposition, deliverable, scope, caveat}`. Every explicit
  ask of the instruction ("what must you deliver", "state X", "resolve Y", "which governs").
- Deliverable contract: a `## Direct answers` block with one numbered line per ledger item:
  `A1: <answer sentence>; basis: <record/clause>; confidence: high|med|low`.
- The block is a *floor*, not a replacement: existing memo sections stay.

### M2 — Completeness auditor (fresh context, after each draft)
- Inputs: instruction (≤ 14 k chars) + deliverable text only. No trajectory, no ledger.
- Output JSON: per ledger item an **exact quote** from the deliverable that states it, else
  `MISSING`; plus up to 5 "likely rubric criteria this deliverable would fail".
- Any MISSING or weakly-supported item → FAIL list (≤ 8 numbered defects) → worker patches and
  re-audits; at most 2 rounds, same budget pool as the verifier.

### M3 — Conflict register & disposition discipline (rubric layer)
- Every pair of contradictory records (two elevations, two dates, superseded revision, lab vs
  narrative) must be stated: both values, which document governs (revision/date/as-built rule),
  the resolution, and the effect on the answer.
- Every recommendation states one of approve / reject / conditional, the clause it rests on, and
  "what would change this conclusion".

### M4 — Register precision-first (hard-check layer)
- `constraint_register.xlsx`: only rows whose `clause` + `requirement` + `value` can be quoted
  verbatim from a governing document. A wrong row costs more than a missing row (precision floor
  voids the whole register → p = 0).
- Before gate: recompute precision estimate = (rows with verbatim clause hit) / (rows filed);
  drop unverifiable rows; keep `items` binding the exact deliverable rows.

### M5 — Truth alignment: governing document + quantity self-check (hard-check layer)
- Detect as-built / latest-revision documents (date, "as-built", "supersedes", scan/model vs
  drawing) and derive geometry/quantities from the governing one.
- Quantity self-check against the deliverable's own tables: zone count and ids follow the governing
  model; pier segments = panel segments not panels; scenarios × stations rows complete; units,
  magnitudes, rounding per instruction. Mismatch → gate FAIL.

### M6 — Output contract validator (pre-gate)
- Parse the instruction for exact filenames, sheet names, column headers, units, sign conventions,
  rounding; build `validate_deliverable.py` and run it inside the container before the gate.
  Missing sheet/column or wrong row count → FAIL with the diff.

### M7 — Budget and convergence gate
- Hard gates: a complete gate-passing deliverable by 90 min (or 2.5 M prompt tokens); after that
  "convergence mode": no new analysis, only ledger-driven patching.
- Two verifier FAILs → forced convergence (no further exploration rounds).

## 3. Measurement and ablation

- Full 29-task sweep for v4; per-mechanism ablation on the 4 paired rubric tasks (footing,
  fill-compaction, backfeed, shoring) + 2 hard-check zeros (wind-diaphragm-shear,
  data-hall-mep-routing) first, then full sweep.
- Log for each run: reward, steps, prompt/cached/completion tokens, ledger size, auditor
  MISSING count before/after patch, register precision.

## 4. Cross-model note

Paired qwen replay on the four rubric tasks (v3.8 harness, same judge): Nemotron 0.160 → qwen
0.416 (4 wins, 0 losses, 0 ties; footing 0.387→0.839, fill-compaction 0.074→0.259, backfeed
0.049→0.164, shoring 0.131→0.402). v4 must hold this ordering.