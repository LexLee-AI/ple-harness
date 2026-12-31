# Submission reference and repository state (updated 2026-12-31)

## Submission reference

- **Submitted reference SHA:** `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8`
- This is the frozen tree referenced by the Kaggle writeup `new-writeup-1797570832692` (v6.9, submitted/updated 2026-12-30 ~01:50 GMT+8; first line of Project Description is this 40-char SHA).
- **Kit check on the submitted tree:** run `52566244521` (`ple-kit`, workflow_dispatch), head `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8`, created 2026-12-29T16:41:01Z → updated 2026-12-29T16:51:20Z, `completed/success`; all five `kit` jobs succeeded. Result: `ready to submit`; files 192; bundle 120 MiB; model answered 1.2 s; listen 1 s; smoke 267 s / 178 requests; mcp 55 s / 29 requests; `[WARN] artifacts: 29 of 29 dev tasks usable` (WARN, not PASS; four known task-diff warnings: solar-witness-test-package, pre-application-capacity-response, permission-to-operate-memo, backfeed-energization-reply). Artifact `ple-logs-52566244521`, artifact id `18163363409`.

The submitted tree is **not** the current development head. Any reproduction or reference for the submitted entry should use `0b5249d2...` and kit check `52566244521`; do not rewrite the submitted SHA when `master` advances.

## Master has advanced beyond the submitted SHA

- **Pre-cleanup `master` (base of this docs-only PR #203, 2026-12-31):** `59f3fba51ee9690e9e0cbb2af02cb643d5ced3a9`, tree `83ca8f6393962ee41bb61d208ec4cdc9312a61b8`, `docs(p2-04): protocol v1.3 register P2-05/06/07/08 IFC, parseable, provenance and ledger rules (#202)`; `P2_GATE_PROTOCOL.md` is 22,628 B, SHA256 `72e83ad58b154a057e122ccf2668f0f864b5d798ab76eb8664f3208d9f9a1ecf`. This cleanup PR adds only README/writeup documentation; no code, data or artifacts change. PR #203 was merged into `master` as `1329c691b52cc4ee3e8e95201081d0a7f2fe5496`.
- History since the submitted tree (selected commits):
  1. `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8` — submitted v6.9 tree and kit check `52566244521`.
  2. `daff7364cf945a662907c8d4246b81fb612671ba` — PR #189 merged P1-84 final-gate code (`serve.py`, `tests/test_fixes_p1_84_solar_witness_final_gate.py`); P1-84 canary was a **negative result** and is not in the submitted `0b5249d2` tree.
  3. `73992b1bdb952d411ee843016461e99c4f3e5798` — PR #188 docs-only v6.9 snapshot/provenance merge (three `writeup/` files), followed by PR #190 (v6.9 cover + this README).
  4. P2 gate machinery landed in a sequence of PRs: `98c9ea96` (#198), `1634da8b` (#199), `129a8e5c` (#200), `ddbe92ab` (#201), `59f3fba5` (#202). These add CFEC evidence/budget gating and the P2 protocol; CFEC switches default to **off** (`CFEC_ENABLED=0`, `CFEC_EVIDENCE_ENABLED=0`, `CFEC_BUDGET_ENABLED=0`), so the default runtime keeps the v6.9 behavior. The later `master` commits are **not** claimed as re-checked by kit run `52566244521`; that run belongs only to `0b5249d2`.

## Score snapshots (submitted v6.9 vs current authority)

- **Submitted v6.9 body:** uses the **QA scoreboard v59 snapshot** — 9/29 tasks at or above 0.60, sum `8.817842525963`, mean `0.304063535378`, gap `8.582157474037`; rubric 14 tasks sum `8.290764357896`; checks 15 tasks sum `0.527078168067`. This is the frozen Kaggle text (submitted 2026-12-30 ~01:50 GMT+8; only the non-numeric wording "final master" → "submitted commit" in §7 is updated on 2026-12-31, with word count unchanged).
- **Current authoritative QA scoreboard — v61:** branch `agent/p2-scoreboard-v61` @ `c5eefdf2d399070ba08a9ee1734d3067857efd92`; `analysis/QA_29_TASK_SCOREBOARD.md`, 291,481 B, SHA256 `b568be6c936e9cb9b639fca45159ec9a30b983227977d46c94b9fc874095cdf8`. It appends the P2 C1 FAIL / C2 stop-loss record; the 29-task v60 table and statistics are unchanged: 9/29 at or above 0.60, sum `8.967096257306`, mean `0.309210215769`, gap `8.432903742694`; rubric 14 tasks sum `8.440018089239`; checks 15 tasks sum `0.527078168067`. v60 itself is `agent/qa-scoreboard` @ `5bc78b2b8df66b43d585c7664ad775e785996c9c`, 286,252 B, SHA256 `b9297215960a08da1183a9a06535266edbe76730cc71f6419bb791094ef1f212`.
- **P1-84 negative result (recorded in v60, not a pass):** `solar-witness-test-package` canary `52592936635` @ `daff7364` — 30/67 = `0.44776119402985076` < 41/67, 19 passed / 15 failed, final selfcheck defects=6, `final not accepted as clean`, no silent `accepted_summary`; not retried, not counted as reaching 0.60. Issue #4 comment `8201193154`; QA readback SHA256 `d5d88cbf3d82377214093aa39cf2bb08ac890b9916a010ad2f40e17d89f2e482`.
- **P2 C1 canaries (FAIL / C2 stop-loss, 2026-12-30):** 6 runs (`52721844033`, `52722436350`, `52722448071`, `52722460022`, `52722471565`, `52722482769`) on frozen tree `59f3fba5` were all `completed/success`; C1 verdict **FAIL** (condition 1: MEP ON host grader `ok=False`/`rc=1`, missing `output/model.ifc`; condition 3: ON prompt mean 7,265,610.67/task > 3.0M; condition 2 not judgeable from run-side evidence; condition 4 PASS). No G2 entry, no new runs dispatched, no retry of the same tree; details in `analysis/QA_29_TASK_SCOREBOARD.md` v61, `P2_GATE_PROTOCOL.md` and Issue #4 comment `8220473583`.

## Cover

- Repository `writeup/cover_560x280.png` was the stale pre-v6.9 cover (SHA256 `66219accd8fae32021f827b42f55abe2ab15779644c43f648dc32e89894501d0`).
- PR #190 replaced it with the cover already uploaded to the submitted Kaggle v6.9 writeup: PNG, 560×280, 8-bit RGB, 62,435 B, SHA256 `addf89cfcd3aa6ede304887a04641b36d8e9bd92bf71b1ccb10ec91f1e8393e4`.

## Artifacts and Stage-2 model-identity risk (OPEN / UNRESOLVED)

- Master `artifacts/manifest.json` (intermediate export): SHA256 `4bf9cb9a5a9276eecd27e0414430057fb7e86635e201b4c35952ee4c30cdac68`; 29 entries; harness model_api `google-cloud/gemini-4-neon`; re-computed mean `0.219171`, 3/29.
- Shipped Stage-2 artifacts `stage2-artifacts` @ `164c3be`: manifest declares `google-cloud/gemma-4-26b`; tree `9d3af53`; serve.py `68f39326`; mean `0.1354`; `kit artifacts` 29/29 usable with four known task-diff warnings. This tree is **not** evidence of the declared `google-cloud/gemini-4-neon` model identity; the risk is recorded as **OPEN/UNRESOLVED** in Issue #4 comment `8193995407` and in the v6.9 writeup §7.
- No re-export was performed before the 2026-12-31 submission update. Any future re-export with `model_alias=gemini-4-neon` requires a new approved run/round after C2 remediation; `verify_artifacts` item B and the old `gemma-4-26b` tree are not model-identity evidence.

## Kaggle submission evidence

- Entry: `https://www.kaggle.com/competitions/physical-engineerings-last-exam/writeups/new-writeup-1797570832692` (ID `new-writeup-1797570832692`, updated in place, not recreated).
- State verified `Submitted!` at 2026-12-30 ~11:05 GMT+8 and re-saved via Update Submission on 2026-12-31; deadline Jan 6, 2027 07:59 GMT+8.
- Title: `Daemons don't count: telemetry pitfalls and deliverable gates in a PLE harness` (78 chars). Subtitle stored by Kaggle: `Separating harness telemetry from model behavior, plus deliverable guards: QA dev 9/29 tasks at or above 0.60, mean 0.3041 (v59).` (Kaggle stores `≥` as `=`; ASCII equivalent used).
- Project Description first line: `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8`; Project Link: `https://github.com/LexLee-AI/ple-harness`; gallery images: 4 (`228242`, `228243`, `228244`, `228245`) plus cover (`imgCount=5`).
- Lead evidence: `/home/user/Doubao/chats/38458675473057282/Kaggle_v69_update_main_20261230.md`; screenshot `/tmp/gcu-72f76cd5-1c81-4f04-8686-2e983dc85789.png`. Assist evidence: `/home/user/Doubao/chats/38461066147510018/stage1_evidence_memo_52566244521_20261230.md` (9,150 B, SHA256 `3d4773548e9872ee4ad8ce53daa606433197c1d0626f2b73916d6dfdfc9f6b65`).
- The Kaggle body is the frozen v6.9 text except for the 2026-12-31 non-numeric wording fix in §7 (`final master` → `submitted commit`). On 2026-12-31 the live Kaggle form body was read back and compared byte-for-byte with `writeup/KAGGLE_PACK.md` §4 and `writeup/WRITEUP.md` body-minus-H1: exact match, 14,711 characters, SHA256 `51f4e6fe8cfebbcdfb81b014dbfaf3bd2050bcb68e2b9ee193b639b94b57db81`; Kaggle word counter 1,960 words.

## Document gates

- Baseline PR #188 head: `9f91a2955c930b34de9b50be03ad7748742ad4ea`; `python3 tools/writeup_gate.py --root .` → `VERDICT: PASS` (body w/H1 = 1995; desc = 1982; desc+SHA = 1983; limit 2000); `python3 tests/test_writeup_gate.py -q` → 15/15 PASSED.
- 2026-12-31 final docs update: `python3 tools/writeup_gate.py --root .` → `VERDICT: PASS` (W1 body 1995 / desc 1982 / desc+SHA 1983; W2 PACK §4 == WRITEUP body-H1; W3 SHA line `0b5249d2…`; W4 claims lint PASS); `python3 tests/test_writeup_gate.py -q` → PASSED. The edits update wording only and preserve all numeric results; no code, data or artifacts change.
- QA review memo (PR #188/#190): `/home/user/Doubao/chats/38461066311196674/QA_PR188_PR190_review_20261230.md`, 8,248 B, SHA256 `eebd4915826d6eab8b77330edb9a980fa42654e9d692a8a430bd4727c3b66ec9`.
