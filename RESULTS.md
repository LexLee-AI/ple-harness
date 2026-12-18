# Dev-set evaluation runs (ablation log)

All runs: GitHub Actions `ple-kit.yml`, `trials=1`, `attempts=1`; `host_mode=false` except run 13.
Models on runs 1-12: SiliconFlow `deepseek-ai/DeepSeek-V3.2` as both worker and
judge (run 1: Bailian `deepseek-v4-pro`). Run 13 is the first submission-model
run: `host_mode=true` + in-job LiteLLM proxy (GLM-5.2 worker from SiliconFlow
`zai-org/GLM-5.2`, judge still `deepseek-ai/DeepSeek-V3.2`); it was stopped at 21
steps by a temporary `TOKEN_BUDGET=420000` dev guard before writing any
deliverable (0 files, score 0), and its exported `artifacts/` (`dev artifacts`
commit 951bb6c) is the `artifacts/` now in the repository.

| # | run | harness | task | grading | score | criteria | steps | s | in tok | cached | out tok | notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 50038804500 | v1 (bailian v4-pro) | wind-diaphragm-shear | checks | 0.000 | — | 25 | 1328 | — | — | — | NonZeroAgentExitCodeError, no submission.zip |
| 2 | 50075617872 | v2 `2874a57` | wind-diaphragm-shear | checks | 0.000 | — | 69 | 2760 | 1,396,454 | 1,219,968 | 55,590 | submission.zip 40,707 B, 9 sheets, register 77 rows mostly wrong |
| 3 | 50088246066 | v3 `f48a732` | wind-diaphragm-shear | checks | 0.000 | — | 97 | 2956 | 2,252,442 | 2,038,784 | 58,309 | register precision 0.20 -> voided; only 2/36 families satisfied, not registered; cost inf -> O=0 |
| 4 | 50107075662 | v3.1 `61108f3` | les-mesh-resolution | rubric | 0.304878 | 5/14 | 53 | 1730 | 1,148,754 | 1,043,584 | 29,708 | verifier round 1/2 PASS (no inspect gate needed) |
| 5 | 50120703522 | v3.2 `fad1e3e` | footing-settlement-verification | rubric | 0.096774 | 5/17 | 61 | 1254 | 766,317 | 709,504 | 25,125 | verifier burned 20 steps, no verdict -> fallback PASS; v3.2 recompute gate never fired |
| 6 | 50120664302 | v3.2 `fad1e3e` | fire-test-validation-memo | rubric | 0.216346 | 13/48 | 101 | 3233 | 2,349,848 | 2,146,176 | 69,033 | verifier burned 20 steps, no verdict -> fallback PASS |
| 7 | 50132880475 | v3.2.2 `fba8a43` | les-mesh-resolution | rubric | 0.146341 | 4/14 | 82 | 2011 | 1,210,605 | 1,118,976 | 37,229 | verifier FAIL x2 with real recomputes (D* 3.76 vs 3.74231, site 4.9% vs 2.4%); worker still dx=0.5 m |
| 8 | 50132921251 | v3.2.2 `fba8a43` | footing-settlement-verification | rubric | 0.241935 | 9/17 | 58 | 1041 | 1,102,661 | 1,035,648 | 19,521 | verifier PASS accepted (inspected=20, python=True, recomputed=True); worker now "cannot close / remain OPEN" + consolidation derivation |
| 9 | 50210141168 | v3.2.2 `fba8a43` | engineers-estimate-check | rubric | 0.065217 | 3/10 | 160 | 5065 | 3,708,593 | 3,416,448 | 69,296 | verifier FAIL x2 (float nit 10,325.33 CY; a wrong subtotal accusation); worker bond $5,360,000 vs $5,384,000, subtotal $1,280,102.75 vs $1,303,717.70 |
| 10 | 50224144294 | v3.3 `635316c` | fire-test-validation-memo | rubric | 0.235577 | 26/48 (49/208) | 46 | 1415 | 976,332 | 925,696 | 19,331 | output-contract fix confirmed: 9 files collected from /app/files/output (candidate 54,053 chars); worker crashed on SiliconFlow 429 TPM limit at step 46 (after deliverables existed, before verifier); concurrent with solar3 |
| 11 | 50222525839 | v3.2.2 `fba8a43`+disk | solar-supplemental-review | rubric | 0.000 | — | 4 | 252 | 10,943 | 5,120 | 161 | crashed on 429 TPM limit at request 4 (concurrent with fire2) — disk fix worked, no disk error; 0 deliverables |
| 12 | 50228665200 | v3.4 `b22c8ed` | solar-supplemental-review | rubric | 0.090909 | 4/22 (7/77) | 75 | 1590 | 1,157,239 | 1,087,616 | 25,462 | v3.4 429 ladder worked (no crash); 3 files 0.3 MiB; commit_artifacts skipped |
| 13 | 50241293502 | v3.6 `e18045c` + dev guard | footing-settlement-verification | rubric | 0.000 | — | 21 | 444 | 496,519 | 338,496 | 31,906 | first `google-cloud/glm-5.2` run (host_mode=true in-job proxy; GLM-5.2 worker, DeepSeek-V3.2 judge); stopped by TOKEN_BUDGET=420000 before writing the deliverable (0 files); exported artifacts -> dev artifacts commit 951bb6c |

## Harness version history

| version | commit | what changed |
|---|---|---|
| v1 | — | minimal sample: bare ReAct loop, no gate/verifier |
| v2 | `2874a57` | deliverable nudge + gate, time-left echo |
| v3 | `f48a732` | verifier self-check (bash/read_file only), collapse guard, bit ledger |
| v3.1 | `61108f3` | ruthless verifier prompt (grading-contract checklist, evidence-only PASS), PASS-without-inspection re-ask, verifier 20 steps / 600 s, anti-fabrication worker prompt, prose-path deliverable parsing |
| v3.2 | `fad1e3e` | PASS must carry `recomputed` list (independent numeric recomputation); PASS-without-recompute re-ask; verifier must recompute numbers from raw inputs digit by digit |
| v3.2.1 | `fb252b8` | verifier wrap-up prompt at step budget-4, 24-step budget, batching hint |
| v3.2.2 | `fba8a43` | worker prompt: copy source numbers exactly (file+page); review/verification tasks must cross-check documents and name conflicts |
| v3.3 | `635316c` | output contract: resolve relative `output/` against session workdir (e.g. /app/files/output, not /app/output); directory deliverables count when they hold a non-empty file; gate names the absolute path; worker prompt notes relative paths are relative to workdir |
| v3.4 | `b22c8ed` | 429 rate-limit ladder: after (5,15,30,60,120) s the retry keeps backing off every RATE_LIMIT_WAIT_SEC=120 s while task time remains (was: crash the run); other errors still fail |
| v3.5 | `d7d8d71` | apply T2 review fixes F1–F10 + F4b: verifier tool-dispatch errors no longer crash the round; nested verdict can't override; unparsable verdict re-asked once; `parse_deliverables` reads 29/29 dev instructions (was 18/29); `recomputed_ok` requires substance; `./output/` contract; fresh time_left after complete(); verifier saves/restores bits; wrap-now as tool msg; FACT_SPLIT on `=` + suffix dedupe |
| v3.6 | `e18045c` | submission.yaml -> `google-cloud/glm-5.2` (no model_base_url); ple-kit.yml starts an in-job LiteLLM proxy (0.0.0.0:4000, random key) serving `glm-5.2` from SiliconFlow `zai-org/GLM-5.2` when host_mode=true; dev judge (DeepSeek-V3.2) always written; Commit artifacts now `git pull --rebase origin master` before push. `kit validate` -> ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2) |

## Key observations

1. **Verifier self-check only works when it actually returns a verdict.** v3.1/v3.2
   spent the whole 20-step budget inspecting and fell back to PASS. v3.2.1's
   wrap-up prompt fixed this: v3.2.2 runs reach a verdict with real recomputations
   and real FAILs.
2. **Numeric drill-down matters.** On `les-mesh-resolution` the verifier independently
   recomputed D* = 3.74231 m and site-condition shift 4.9% and FAILed the worker's
   3.76 m / 2.4%; on `footing-settlement-verification` the worker after FAIL feedback
   switched from "VERIFIED AS SATISFACTORY" to "cannot be closed / remain OPEN" and
   added the consolidation derivation (+0.145 score).
3. **Hard-number errors remain the main loss.** The worker keeps using the
   background cell size 0.5 m instead of the 0.125 m fire-region edge (index 29.9)
   and keeps missing planted document conflicts (revision dates, lab vs narrative
   index data, two founding elevations, transmittal routing).
4. **Rubric judge noise is non-trivial** (same criterion scored PASS in one run and
   FAIL in another for near-identical statements; one criterion's reason says
   "met" but scores False). Single-run deltas of ±0.05-0.15 should not be read as
   signal.

5. **Never run two evals at once on the same SiliconFlow key.** SiliconFlow
   enforces an account TPM limit (error 50602 "TPM limit reached"). solar3 (run
   11) and fire2 (run 10) ran concurrently and starved each other: solar died
   after 4 requests, fire2 after 44 (right after writing its deliverables, so
   it was still graded 0.236). v3.4 keeps waiting on 429 instead of crashing,
   but the real fix is serial dispatch. SiliconFlow 429s also hit the rubric
   judge (`judge call failed ... 429 ... TPM limit reached` in grade.log), so
   the judge competes with a running worker for the same quota.
6. **The output contract fix (v3.3) works.** fire2 collected 9 deliverables
   from `/app/files/output` (candidate "output/ contract collection (9 file(s),
   world diffed in the container)", 54,053 chars); criteria passed went 13/48
   -> 26/48. The remaining failures are the 10-pt "hidden conflict" items
   (displacement common to both criteria, lag on field-mean path, corrective
   scope limits, non-conservative inherited bias, Phase 1 restrictions, peer
   review checklist) — content depth, not path errors.

7. **The v3.4 wait ladder turns a TPM crash into a completed run.** solar3 (run 11)
   died at request 4 on the 429 TPM limit; the same task with v3.4 (run 12)
   waited out the 429s and reached 75 steps, scoring 0.0909 (4/22 criteria,
   7/77 weight) with 3 deliverables (0.3 MiB). It is still a rubric-low task
   (score 0.09) and its run had `commit_artifacts=false`, so it added no
   `artifacts/`.

8. **The first `google-cloud/glm-5.2` run (13) was cut short by a dev spend guard.**
   With the SiliconFlow coupon down to ~¥1.9, run 13 carried a temporary
   `TOKEN_BUDGET=420000` (+ earlier deliverable nudges, verifier off) set in the
   `submission.yaml` env block. GLM-5.2 reasons on every call (completion tokens
   include `reasoning_tokens`) and cost ¥2.83 for 528k billed tokens (496,519 in /
   338,496 cached / 31,906 out): the guard fired at step 21 while the worker was
   still reading the record, before it wrote the docx. `finish()` returned an
   honest "deliverable not created" summary; the run was still graded (0.000,
   measured) and its exported `artifacts/` (final_message.md only, 0 files) was
   pushed by `commit_artifacts=true` as commit 951bb6c. Lesson: a token budget
   must leave room for the finish call and for the deliverable to exist first;
   GLM-5.2's reasoning tokens make per-step output cost the dominant term.
