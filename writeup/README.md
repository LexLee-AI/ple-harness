# Submission reference and repository state (updated 2027-01-01)

## Submission reference

- **Submitted reference SHA:** `bda7ccd1c6de5765d95e730a5758e766cc6c457f` on branch `submission-refresh-20261231` (parent `4b967cd1f769ad4b12832bfc9e414cd6aad15e5e`); harness tree unchanged at `6d9bd46de9a6324f4fc19b966bcf2ca88cd07edb96a6b9a91fdedaf0a5c0c2bc`.
- This is the tree referenced by the Kaggle writeup `new-writeup-1797570832692` (v6.9; first line of Project Description is this 40-char SHA). On 2027-01-01 the body was updated to the fresh committed-artifact numbers (7/29 ≥0.60, mean 0.269695689655), the new kit-check evidence, and the fresh-artifacts provenance. The QA analysis-branch v61/v60 scoreboard (9/29, mean 0.309210215769) remains in the body explicitly as separate analysis evidence, not as committed artifacts.
- **Kit check on the submitted tree:** run `53122355381` (`ple-kit`, workflow_dispatch), head `bda7ccd1c6de5765d95e730a5758e766cc6c457f`, created 2027-01-01T09:57:00Z, `completed/success`; all five `kit` jobs succeeded. Result: `ready to submit`; files 192; bundle 120 MiB in 29 s; model answered 0.9 s; listen 1 s; smoke 397 s / 40 requests / 168,264 in / 28,788 out; mcp 55 s / 29 requests / 25,459 in / 939 out; `[WARN] artifacts: 29 of 29 dev tasks usable` with five task-diff warnings: `engineers-estimate-check`, `solar-witness-test-package`, `pre-application-capacity-response`, `permission-to-operate-memo`, `backfeed-energization-reply`.

The submitted tree is **not** the current development head. Any reproduction or reference for the submitted entry should use `bda7ccd1...` and kit check `53122355381`; do not rewrite the submitted SHA when `master` advances.

## Master has advanced beyond the submitted SHA

- **Current `master`:** `bfaae65b639f7b21867b11a1d992738ac7a10a96` (docs-only writeup correction). Earlier master history includes the P2 CFEC/evidence/budget machinery (`98c9ea96`, `1634da8b`, `129a8e5c`, `ddbe92ab`, `59f3fba5`; CFEC switches default off) and `daff7364` (P1-84 final gate, negative canary, not in the submitted tree). None of these master commits is part of the submitted branch or claimed as re-checked by kit run `53122355381`.
- History of the submission line:
  1. `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8` — v6.9 harness tree `6d9bd46d…` (lineage through P1-83).
  2. `bda7ccd1c6de5765d95e730a5758e766cc6c457f` — current submitted commit; refreshes all 29 `artifacts/` under the unchanged harness tree, restores kit `.gitattributes`/`.gitignore`, and updates writeup/evidence docs.

## Score snapshots

- **Committed fresh dev artifacts (2027-01-01, submitted tree `6d9bd46d…`):** 29 tasks all at the submitted tree; 7/29 at or above 0.60: `fill-compaction-acceptance 1.000000`, `pre-application-capacity-response 0.897436`, `les-mesh-resolution 0.865854`, `solar-supplemental-review 0.753247`, `landscape-sheet-revision 0.662338`, `fire-solve-convergence 0.658915`, `emergency-spillway-check 0.621622`. Sum `7.821175`, mean `0.2696956896551724`. Every task tree equals the submitted harness tree.
- **QA analysis-branch scoreboard — v61:** branch `agent/p2-scoreboard-v61` @ `c5eefdf2d399070ba08a9ee1734d3067857efd92`; `analysis/QA_29_TASK_SCOREBOARD.md`, 291,481 B, SHA256 `b568be6c936e9cb9b639fca45159ec9a30b983227977d46c94b9fc874095cdf8`. Reports 9/29 at or above 0.60, sum `8.967096257306`, mean `0.309210215769`, gap `8.432903742694`; rubric 14 tasks sum `8.440018089239`; checks 15 tasks sum `0.527078168067`; appends P2 C1 FAIL / C2 stop-loss. v60 is `agent/qa-scoreboard` @ `5bc78b2b8df66b43d585c7664ad775e785996c9c`, 286,252 B, SHA256 `b9297215960a08da1183a9a06535266edbe76730cc71f6419bb791094ef1f212`. This is an analysis branch, not the committed artifacts.
- **P1-84 negative result (not a pass):** `solar-witness-test-package` canary `52592936635` @ `daff7364` — 30/67 = `0.447761` < 41/67, not retried, not counted as reaching 0.60.
- **P2 C1 canaries (FAIL / C2 stop-loss, 2026-12-30):** 6 runs on frozen tree `59f3fba5` completed; C1 verdict **FAIL** (condition 1 MEP grader failure; condition 3 ON prompt mean 7,265,610.67/task > 3.0M; condition 2 not judgeable from run-side evidence; condition 4 PASS). No G2 entry and no new runs dispatched.

## Artifacts status (RESOLVED)

- `artifacts/manifest.json`: SHA256 `47a29a3f655ed7387b541ec1034ac495381b11f180237a4957a121b7526c917e`; bytes 123,088; format 1; `created` `2027-01-01T09:28:37Z`; `dev_set` `85ad6d96fbf76ee64d9fb6339b3bf342b07128a2ebadc0a10f008c95dac01a48`; `harness.model_api` `google-cloud/gemini-4-neon` (matches `submission.yaml`); `harness.commit` `0b5249d2…`; `harness.tree` `6d9bd46d…`; 29 tasks, every task `tree` = `6d9bd46d…`; 327 MiB.
- `kit artifacts` reads 29/29 usable entries with five task-diff warnings (`engineers-estimate-check`, `solar-witness-test-package`, `pre-application-capacity-response`, `permission-to-operate-memo`, `backfeed-energization-reply`); no harness-tree mismatch warning.
- The previous intermediate export (`harness.commit 8922036f`; manifest SHA256 `4bf9cb9a5a9276eecd27e0414430057fb7e86635e201b4c35952ee4c30cdac68`; mean `0.219171`, 3/29) is superseded. Legacy `stage2-artifacts` @ `164c3be` (`gemma-4-26b`, tree `9d3af53`, mean `0.1354`) is not part of the submission.

## Kaggle submission evidence

- Entry: `https://www.kaggle.com/competitions/physical-engineerings-last-exam/writeups/new-writeup-1797570832692` (updated in place, not recreated).
- Title: `Daemons don't count: telemetry pitfalls and deliverable gates in a PLE harness` (78 chars). Subtitle: `Separating harness telemetry from model behavior, plus deliverable guards: fresh committed dev 7/29 tasks at or above 0.60, mean 0.2697.` (136 chars).
- Project Description first line: `bda7ccd1c6de5765d95e730a5758e766cc6c457f`; Project Link: `https://github.com/LexLee-AI/ple-harness`.
- Body target: `writeup/WRITEUP.md` body-minus-H1 + SHA line == `writeup/KAGGLE_PACK.md` §4. After `Update Submission` on 2027-01-01, the edit form was reopened and the live textarea read back byte-for-byte equal to `KAGGLE_PACK.md` §4: 14,649 characters (14,718 UTF-8 bytes), SHA256 `203e9cb8f5b7d3cfbf38a174df56aef03507f91edfcf669dab9ea5ac3d905848`; Kaggle word counter 1,960 words; live copy saved at `/home/user/Doubao/chats/38458675473057282/kaggle_desc_after_20270101.txt`. Subtitle readback matches the 136-character string above. State: `Submitted!`.

## Document gates

- 2027-01-01 update target: `python3 tools/writeup_gate.py --root .` → PASS (body 1998 / desc 1985 / desc+SHA 1986; W2 PACK §4 == WRITEUP body-H1; W3 SHA line `bda7ccd1…`; W4 claims lint PASS); `python3 tests/test_writeup_gate.py -q` → 15/15 PASSED.
- Earlier 2026-12-31 gate run: body 1978 / desc 1965 / desc+SHA 1966; superseded.
