# 29 dev tasks — usable 最小交付清单（Stage 2）

由 `eval/dev_set.yaml`（`5cf736f`）逐项生成；「最小 usable 交付」按 `kit/artifacts.py:2075-2094` 的 `review_task()` 判定为准。

- `final_message: Y`（rubric，14 题）：`final_message.md` 非空即 `OK`（usable）；**要拿分**还需要 `files/` 里有真实交付物。
- `final_message: N`（checks 12 题 + checks-judge 3 题，共 15 题）：只有 `final_message.md` 会判 `EMPTY: nothing this task's grader reads` → 0 分；**必须至少 1 个非空文件**落在 `files/<container path>`。
- 所有 `files/<...>` 路径均由 `eval/run.py` 导出器写（禁止手造/手改）；`files/` 后是容器内绝对路径去掉开头的 `/`。
- 状态列：`master` = `2e1fb7a` 上的现状；`history` = 2026-12-17 dev runs（r1–r13，RESULTS.md）里该题是否有过交付文件。

| # | task id | grading | final_message | 最小 usable 交付（落在 artifacts/<task>/ 下） | master 现状 | 历史（runs） |
|---|---|---|---|---|---|---|
| 1 | `data-hall-mep-routing` | checks | N | `files/app/files/dc_model__hall_seed000_d000__mep_routing/output/solution.py` | missing→0 | 未跑过 |
| 2 | `fire-test-validation-memo` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | r6: 0 files (final_message only), 0.216; r10: 9 files (54,053 chars), 0.236 |
| 3 | `data-hall-mep-routing-offset` | checks | N | `files/app/files/dc_model__hall_seed005_d100__mep_routing/output/solution.py` | missing→0 | 未跑过 |
| 4 | `eor-review-corrections` | checks-judge | N | `files/filesystem/dc_structural__eor_revision__blind/output/submission.zip`（或另一备选路径） | missing→0 | 未跑过 |
| 5 | `foundation-strategy` | checks-judge | N | `files/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip`（或另一备选路径） | missing→0 | 未跑过 |
| 6 | `landscape-sheet-revision` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 7 | `data-center-site-model` | checks | N | `files/app/files/frontier__DCBim__p6_002/submission/model.ifc` | missing→0 | 未跑过 |
| 8 | `engineers-estimate-check` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | r9: 160 steps 5065s, 0.065 (deliverables not downloaded locally) |
| 9 | `footing-settlement-verification` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | OK (0 files) | r5: 1 file (docx 40,357B), 0.097; r8: 2 files (docx 41,059B + py), 0.242; r13: 0 files, 0.000 (in master) |
| 10 | `solar-supplemental-review` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | r11: 0 files (429 at req 4), 0.000; r12: 3 files 0.3 MiB, 0.091 |
| 11 | `solar-witness-test-package` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 12 | `frame-extension-method` | checks | N | `files/filesystem/field_eng__constructability_4d__blind/output/submission.zip`（或另一备选路径） | missing→0 | 未跑过 |
| 13 | `fire-solve-convergence` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 14 | `les-mesh-resolution` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | r4: 8 files (docx 39,583B), 0.305; r7: 2 files (docx 38,269B), 0.146 |
| 15 | `mv-conveyance-study` | checks | N | `files/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` | missing→0 | 未跑过 |
| 16 | `data-hall-device-takeoff` | checks | N | `files/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip` | missing→0 | 未跑过 |
| 17 | `division-26-specifications` | checks | N | `files/filesystem/final_batch4__electrical_task8_electrical_specs__blind/output/submission.zip` | missing→0 | 未跑过 |
| 18 | `heat-rejection-life-cycle-cost` | checks | N | `files/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip` | missing→0 | 未跑过 |
| 19 | `cooling-water-flush-plan` | checks | N | `files/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` | missing→0 | 未跑过 |
| 20 | `wind-diaphragm-shear` | checks | N | `files/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip` | missing→0 | r1 crash; r2: 1 file submission.zip 40,707B, 0.000; r3: 1 file submission.zip 41,386B, 0.000 |
| 21 | `seismic-diaphragm-shear` | checks | N | `files/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip` | missing→0 | 未跑过 |
| 22 | `roof-deck-design` | checks | N | `files/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip` | missing→0 | 未跑过 |
| 23 | `fill-compaction-acceptance` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 24 | `shoring-design-verification` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 25 | `emergency-spillway-check` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 26 | `pre-application-capacity-response` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 27 | `permission-to-operate-memo` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 28 | `backfeed-energization-reply` | rubric | Y | 非空 `final_message.md`（拿分需 `files/` 交付物） | missing→0 | 未跑过 |
| 29 | `lv-cable-sizing` | checks-judge | N | `files/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`（或另一备选路径） | missing→0 | 未跑过 |

## 分组小计

- **rubric（14，usable = 非空 final_message.md）**: fire-test-validation-memo, landscape-sheet-revision, engineers-estimate-check, footing-settlement-verification, solar-supplemental-review, solar-witness-test-package, fire-solve-convergence, les-mesh-resolution, fill-compaction-acceptance, shoring-design-verification, emergency-spillway-check, pre-application-capacity-response, permission-to-operate-memo, backfeed-energization-reply
- **checks + checks-judge 需要文件（15，usable = ≥1 个非空交付文件）**:
  - `solution.py` ×2: data-hall-mep-routing, data-hall-mep-routing-offset
  - `model.ifc` ×1: data-center-site-model
  - `submission.zip` ×12: eor-review-corrections, foundation-strategy, frame-extension-method, mv-conveyance-study, data-hall-device-takeoff, division-26-specifications, heat-rejection-life-cycle-cost, cooling-water-flush-plan, wind-diaphragm-shear, seismic-diaphragm-shear, roof-deck-design, lv-cable-sizing

