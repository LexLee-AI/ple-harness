# Submission reference and repository state (Stage 1, 2026-12-30)

## Submission reference

- **Submitted reference SHA:** `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8`
- This is the frozen tree referenced by the Kaggle writeup `new-writeup-1797570832692` (v6.9, submitted/updated 2026-12-30 ~01:50 GMT+8; first line of Project Description is this 40-char SHA).
- **Kit check on the submitted tree:** run `52566244521` (`ple-kit`, workflow_dispatch), head `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8`, created 2026-12-29T16:41:01Z → updated 2026-12-29T16:51:20Z, `completed/success`; all five `kit` jobs succeeded. Result: `ready to submit`; files 192; bundle 120 MiB; model answered 1.2 s; listen 1 s; smoke 267 s / 178 requests; mcp 55 s / 29 requests; `[WARN] artifacts: 29 of 29 dev tasks usable` (WARN, not PASS; four known task-diff warnings: solar-witness-test-package, pre-application-capacity-response, permission-to-operate-memo, backfeed-energization-reply). Artifact `ple-logs-52566244521`, artifact id `18163363409`.

The submitted tree is **not** the current development head. Any Stage 1 reproduction or reference should use `0b5249d2...` and kit check `52566244521`; do not rewrite the submitted SHA when `master` advances.

## Master has advanced beyond the submitted SHA

- **Master at the time this file was written:** `73992b1bdb952d411ee843016461e99c4f3e5798` (squash merge of PR #188: writeup v6.9 snapshot + v59/v60 provenance; docs-only).
- History since the submitted tree:
  1. `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8` — submitted v6.9 tree and kit check `52566244521`.
  2. `daff7364cf945a662907c8d4246b81fb612671ba` — PR #189 merged P1-84 final-gate code (`serve.py`, `tests/test_fixes_p1_84_solar_witness_final_gate.py`); P1-84 canary was a **negative result** and is not in the submitted `0b5249d2` tree.
  3. `73992b1bdb952d411ee843016461e99c4f3e5798` — PR #188 docs-only v6.9 snapshot/provenance merge (three `writeup/` files).
- This README is added by PR #190 together with the v6.9 cover file; merging PR #190 advances `master` by one further docs-only commit (cover + this README), with no code/data changes. For the exact current head, run `git rev-parse origin/master`; the fixed submission reference above does not change.
- The later `master` commits are **not** claimed as re-checked by kit run `52566244521`; kit check `52566244521` belongs to `0b5249d2`.

## Score snapshots (submitted v6.9 vs current authority)

- **Submitted v6.9 body:** uses the **QA scoreboard v59 snapshot** — 9/29 tasks at or above 0.60, sum `8.817842525963`, mean `0.304063535378`, gap `8.582157474037`; rubric 14 tasks sum `8.290764357896`; checks 15 tasks sum `0.527078168067`. This is the frozen Kaggle text (submitted 2026-12-30 ~01:50 GMT+8; not edited during this repo sync).
- **Current authoritative QA scoreboard — v60:** `agent/qa-scoreboard` @ `5bc78b2b8df66b43d585c7664ad775e785996c9c`; `analysis/QA_29_TASK_SCOREBOARD.md`, 286,252 B, SHA256 `b9297215960a08da1183a9a06535266edbe76730cc71f6419bb791094ef1f212`; 9/29 at or above 0.60, sum `8.967096257306`, mean `0.309210215769`, gap `8.432903742694`; rubric 14 tasks sum `8.440018089239`; checks 15 tasks sum `0.527078168067`.
- **P1-84 negative result (recorded in v60, not a pass):** `solar-witness-test-package` canary `52592936635` @ `daff7364` — 30/67 = `0.44776119402985076` < 41/67, 19 passed / 15 failed, final selfcheck defects=6, `final not accepted as clean`, no silent `accepted_summary`; not retried, not counted as reaching 0.60. Issue #4 comment `8201193154`; QA readback SHA256 `d5d88cbf3d82377214093aa39cf2bb08ac890b9916a010ad2f40e17d89f2e482`.

## Cover

- Repository `writeup/cover_560x280.png` was the stale pre-v6.9 cover (SHA256 `66219accd8fae32021f827b42f55abe2ab15779644c43f648dc32e89894501d0`).
- PR #190 replaces it with the cover already uploaded to the submitted Kaggle v6.9 writeup: PNG, 560×280, 8-bit RGB, 62,435 B, SHA256 `addf89cfcd3aa6ede304887a04641b36d8e9bd92bf71b1ccb10ec91f1e8393e4`. No text/code/data changes.

## Artifacts and Stage-2 model-identity risk (OPEN / UNRESOLVED)

- Master `artifacts/manifest.json` (intermediate export): SHA256 `4bf9cb9a5a9276eecd27e0414430057fb7e86635e201b4c35952ee4c30cdac68`; 29 entries; harness model_api `google-cloud/gemini-4-neon`; re-computed mean `0.219171`, 3/29.
- Shipped Stage-2 artifacts `stage2-artifacts` @ `164c3be`: manifest declares `google-cloud/gemma-4-26b`; tree `9d3af53`; serve.py `68f39326`; mean `0.1354`; `kit artifacts` 29/29 usable with four known task-diff warnings. This tree is **not** evidence of the declared `google-cloud/gemini-4-neon` model identity; the risk is recorded as **OPEN/UNRESOLVED** in Issue #4 comment `8193995407` and in the v6.9 writeup.
- P2 plan (Issue #4 comment `8208053101`) selects real re-export with `model_alias=gemini-4-neon` after the P2 G2 gate passes, replaces the old tree with matching artifacts, and does not treat `verify_artifacts` item B or the old `gemma-4-26b` tree as model-identity evidence.

## Kaggle submission evidence

- Entry: `https://www.kaggle.com/competitions/physical-engineerings-last-exam/writeups/new-writeup-1797570832692` (ID `new-writeup-1797570832692`, updated in place, not recreated).
- State verified `Submitted!` at 2026-12-30 ~11:05 GMT+8 (lead and assist independent readback); deadline Jan 6, 2027 07:59 GMT+8.
- Title: `Daemons don't count: telemetry pitfalls and deliverable gates in a PLE harness` (78 chars). Subtitle stored by Kaggle: `Separating harness telemetry from model behavior, plus deliverable guards: QA dev 9/29 tasks at or above 0.60, mean 0.3041 (v59).` (Kaggle stores `≥` as `=`; ASCII equivalent used).
- Project Description first line: `0b5249d2bafdb5a7269575ac3efc9cfeb472cfd8`; Project Link: `https://github.com/LexLee-AI/ple-harness`; gallery images: 4 (`228242`, `228243`, `228244`, `228245`) plus cover (`imgCount=5`).
- Lead evidence: `/home/user/Doubao/chats/38458675473057282/Kaggle_v69_update_main_20261230.md`; screenshot `/tmp/gcu-72f76cd5-1c81-4f04-8686-2e983dc85789.png`. Assist evidence: `/home/user/Doubao/chats/38461066147510018/stage1_evidence_memo_52566244521_20261230.md` (9,150 B, SHA256 `3d4773548e9872ee4ad8ce53daa606433197c1d0626f2b73916d6dfdfc9f6b65`).
- Stage 1 freeze rule: the submitted Kaggle body is not edited before the deadline without main-coordinator approval.

## Document gates

- PR #188 head before merge: `9f91a2955c930b34de9b50be03ad7748742ad4ea`; local `python3 tools/writeup_gate.py --root .` → `VERDICT: PASS` (body w/H1 = 1995; desc = 1982; desc+SHA = 1983; limit 2000); `python3 tests/test_writeup_gate.py -q` → 15/15 PASSED; CI run `52668792657` success. Post-merge `master` diff vs `daff7364` is exactly the three writeup files; P1-84 `serve.py` and test file remain present.
- QA review memo: `/home/user/Doubao/chats/38461066311196674/QA_PR188_PR190_review_20261230.md`, 8,248 B, SHA256 `eebd4915826d6eab8b77330edb9a980fa42654e9d692a8a430bd4727c3b66ec9` (PR #188 and PR #190 PASS).