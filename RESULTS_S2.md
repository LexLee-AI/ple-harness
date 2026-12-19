# Stage-2 dev sweep — all 29 public tasks on the Stage-2 harness

Harness: the `stage2-artifacts` branch checkout every sweep run used (tree
`9d3af53`, serve.py blob `68f39326`, v3.8 without the four post-sweep serve.py
commits). Master `5888e0a` later adds +130/−11 lines to serve.py (MCP contract,
deliverable fallback, reasoning-only cut-off, 400-DEGRADED retry); `kit
artifacts` on master therefore warns that the harness changed after these
artifacts were made. Worker and judge: both
`nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA Build hosted API, OpenAI-compatible,
personal key), reached through the in-job LiteLLM proxy aliases `gemma-4-26b` and
`gemma-4-26b-judge`. `trials=1`, `attempts=1`, `shards=1`, `commit_artifacts=false`;
6 h (21,600 s) budget per task. Tokens are `trajectory.json` `final_metrics`
(prompt / cached-input / completion, verifier rounds included); steps are model
calls recorded in the same file.

The 29 trees were assembled from 18 downloaded batch artifacts (multi-run merge,
`tools/merge_shards.py --expect 29`), pushed to branch `stage2-artifacts` as commit
`164c3be` (manifest `created` 2026-12-18T23:58:29Z, one harness tree
`0b139397284c…`, `dirty: false`). Acceptance: `kit artifacts` → *29 of 29 dev tasks*
*usable*; `tools/verify_artifacts.py --expect-tasks 29` → `VERDICT: PASS`.

## Summary

- **29/29** usable artifact trees; mean reward **0.1354**, **23** non-zero, **6** at 0.000.
- By grading: rubric (14 tasks) mean **0.2326**, all 14 non-zero, max 0.915; checks (12) mean 0.0472, 7 non-zero; checks-judge (3) mean 0.0350, 2 non-zero.
- By domain: mechanical 0.2054 (7 tasks), electrical 0.1484 (9), civil 0.1045 (9), structural 0.0535 (4).
- Six zeros: data-center-site-model, data-hall-mep-routing-offset, data-hall-mep-routing, foundation-strategy, heat-rejection-life-cycle-cost, wind-diaphragm-shear.

## Per-task table

| task | domain | grading | reward | steps | prompt tok | cached tok | completion tok |
|---|---|---|---|---|---|---|---|
| `fire-solve-convergence` | Mechanical | rubric | 0.9147 | 50 | 2,382,285 | 2,202,816 | 53,449 |
| `pre-application-capacity-response` | Electrical | rubric | 0.6154 | 52 | 1,198,264 | 1,015,872 | 36,964 |
| `footing-settlement-verification` | Civil | rubric | 0.3871 | 69 | 2,027,225 | 1,755,072 | 52,024 |
| `solar-witness-test-package` | Electrical | rubric | 0.2687 | 131 | 5,657,328 | 5,222,976 | 57,868 |
| `les-mesh-resolution` | Mechanical | rubric | 0.2683 | 101 | 2,463,126 | 2,221,824 | 51,869 |
| `fire-test-validation-memo` | Mechanical | rubric | 0.2019 | 66 | 2,165,038 | 1,962,048 | 89,703 |
| `data-hall-device-takeoff` | Electrical | checks | 0.1565 | 109 | 5,817,050 | 5,453,184 | 115,397 |
| `emergency-spillway-check` | Civil | rubric | 0.1351 | 54 | 1,807,544 | 1,548,096 | 54,998 |
| `shoring-design-verification` | Civil | rubric | 0.1311 | 32 | 485,603 | 386,496 | 19,154 |
| `frame-extension-method` | Civil | checks | 0.1217 | 123 | 9,761,040 | 9,155,520 | 110,262 |
| `seismic-diaphragm-shear` | Structural | checks | 0.0824 | 94 | 5,244,400 | 4,908,288 | 115,085 |
| `fill-compaction-acceptance` | Civil | rubric | 0.0741 | 44 | 672,600 | 578,688 | 41,545 |
| `roof-deck-design` | Structural | checks | 0.0714 | 114 | 6,195,233 | 5,862,912 | 116,293 |
| `permission-to-operate-memo` | Electrical | rubric | 0.0682 | 113 | 5,265,470 | 4,891,392 | 65,931 |
| `engineers-estimate-check` | Civil | rubric | 0.0652 | 36 | 1,429,971 | 1,199,616 | 100,489 |
| `eor-review-corrections` | Structural | checks-judge | 0.0604 | 101 | 7,941,720 | 7,465,920 | 153,223 |
| `cooling-water-flush-plan` | Mechanical | checks | 0.0528 | 99 | 6,449,026 | 5,446,848 | 183,757 |
| `solar-supplemental-review` | Electrical | rubric | 0.0519 | 65 | 667,869 | 547,008 | 39,012 |
| `backfeed-energization-reply` | Electrical | rubric | 0.0492 | 93 | 2,843,398 | 2,663,232 | 43,412 |
| `mv-conveyance-study` | Electrical | checks | 0.0488 | 170 | 12,796,817 | 11,115,456 | 438,194 |
| `lv-cable-sizing` | Electrical | checks-judge | 0.0447 | 173 | 12,538,784 | 10,874,688 | 248,687 |
| `division-26-specifications` | Electrical | checks | 0.0323 | 95 | 6,331,935 | 5,780,544 | 113,127 |
| `landscape-sheet-revision` | Civil | rubric | 0.0260 | 56 | 1,605,706 | 1,438,272 | 42,019 |
| `data-center-site-model` | Civil | checks | 0.0000 | 203 | 17,283,227 | 16,437,696 | 538,437 |
| `data-hall-mep-routing-offset` | Mechanical | checks | 0.0000 | 194 | 16,763,923 | 16,249,728 | 117,084 |
| `data-hall-mep-routing` | Mechanical | checks | 0.0000 | 171 | 18,833,925 | 17,937,216 | 82,131 |
| `foundation-strategy` | Civil | checks-judge | 0.0000 | 211 | 17,008,527 | 15,174,720 | 325,239 |
| `heat-rejection-life-cycle-cost` | Mechanical | checks | 0.0000 | 168 | 11,435,717 | 10,300,224 | 274,585 |
| `wind-diaphragm-shear` | Structural | checks | 0.0000 | 113 | 6,414,735 | 6,126,912 | 144,052 |
| **total / mean** | | | **mean 0.1354** | **3,100** | **191,487,486** | **175,923,264** | **3,823,990** |

## Cost and efficiency

- **Totals**: 191,487,486 prompt tokens (91.9% cached, 175,923,264), 3,823,990 completion tokens, 3,100 steps → 195.3 M tokens for 29 tasks.
- **Per task**: mean 6.60 M prompt (median 5.66 M, range 0.49–18.83 M), mean 107 steps (32–211), completion 19.2 k–538.4 k (mean 131.9 k); cached share of prompt 79.6–96.9% per task.
- **Spend did not buy score**: the six 0.000 tasks averaged 14.62 M prompt tokens and 177 steps; the 23 scoring tasks averaged 4.51 M and 89. Spearman ρ(reward, prompt tokens) = −0.623; ρ(reward, steps) = −0.565.
- **Yield** (reward per M prompt+completion tokens): overall 0.0201; best `pre-application-capacity-response` 0.498, `fire-solve-convergence` 0.376, `shoring-design-verification` 0.260; lowest non-zero `lv-cable-sizing` 0.003, `mv-conveyance-study` 0.004, `division-26-specifications` 0.005.
- All 29 completion tokens stay under 0.54 M; completion is 0.24–3.4% of prompt+completion (overall 1.96%).

## Notes

- `kit artifacts` on master warns `the harness changed after these artifacts were made`: every sweep run checked out `target_branch=stage2-artifacts` (the workflow default), whose harness files are tree `9d3af53`; master's later serve.py commits (cb31bbb, f6659ce, 5888e0a) post-date the sweep and are not exercised by it.
- The sweep supersedes the 13 single-task ablation runs in `RESULTS.md` (older harness versions, SiliconFlow models); see `writeup/WRITEUP.md` §6/§9.
- `data-center-site-model` and `heat-rejection-life-cycle-cost` scored 0.000 but delivered a non-empty file each (`model.ifc` 8,495 B; `submission.zip` 69,267 B); they are usable artifacts, not empty runs.
- Two earlier empty attempts were dropped before the merge (no files / harness error) and re-run in later batches.
- `RESULTS.md` stays the ablation log for harness versions v1–v3.6.
