# Stage 2 release evidence — frozen D (83bb225e) / FINAL writeup c3 (9ad5319)

_Archival snapshot · 2026-12-21 15:50Z · read-only evidence, no harness/code changes._
_Owner: worker (W line). This file records what is frozen, which mechanical gates were run, and where each number comes from._

## 1. Frozen identity

| Item | Commit / branch | Evidence |
|---|---|---|
| Submission master **D** | `83bb225e3e655c2368267de5ca9c16b3ae969843` | `git rev-parse origin/master` (2026-12-21 15:44Z local fetch) |
| D parents | `db1cae87fc926fb27ef2397f9fd6280f70545925` (C′) + `a8cda4e` (PR #79 artifacts) | `git log -3`; PR #79 `mergeCommit.oid = 83bb225e…`, mergedAt `2026-12-21T11:44:06Z` |
| FINAL writeup branch | `agent/f-wave1-final-c3` @ `9ad53196f3b896aceebd52b4838cc4a4d2786174` | `git show -s 9ad53196`; parent = D |
| FINAL writeup diff | 1 file, `writeup/KAGGLE_PACK.md` 3 insertions / 2 deletions | `git diff --stat 83bb225e 9ad53196` |
| D vs C′ diff | 42 files, 42,762 insertions, all under `artifacts/` | `git diff --stat db1cae87 83bb225e` |
| PR #79 | MERGED, base `master`, head `agent/f-wave1-artifacts29` | GitHub PR #79 (`mergeCommit 83bb225e…`) |
| Kaggle writeup | `new-writeup-1797570832692` (id 133785), `Submitted!`, top SHA = D, v5.0, Apache-2.0 | lead #4 comment `7910969016`; assist independent text check `7911106580` |

**KAGGLE_PACK SHA lines (c3):** §2 L24 and §4 description first line L58 both equal
`83bb225e3e655c2368267de5ca9c16b3ae969843`; placeholder removed; note at L27 names D.

## 2. Mechanical gates (all free GitHub Actions / offline; cash $0)

| Gate | Run / command | Result | Key output |
|---|---|---|---|
| writeup_gate W1–W4 (c3) | local `python3 tools/writeup_gate.py` on `9ad53196` at 15:49Z | **PASS rc=0** | W1 body(w/ H1)=1986, desc=1967, desc+SHA=1968, limit=2000; W2 pack sync OK; W3 top SHA = D, placeholder removed; W4 claims_lint rc=0 PASS |
| ci-unit on PR #79 head | run `50792716230` (`a8cda4e1`) | **success** | workflow `ci-unit` |
| ci-unit on D | run `50793219029` (`83bb225e`) | **success** | workflow `ci-unit` |
| ci-unit on c3 | run `50793344916` (`9ad53196`) | **success** | workflow `ci-unit` |
| ple-kit check (c3) | run `50793534917` (`9ad53196`, 11:45:59Z→11:52:45Z) | **success** (5/5 shard success per lead `7911185655`) | `[PASS] submission.yaml: lex-ple-harness: google-cloud/gemini-4-neon, egress none`; `[PASS] files: 96 files`; `[PASS] build: bundle 120 MiB, built in 26 s; image plebench-serve:090d361b8f95e656`; `[PASS] model: Gemini 4 Neon answered in 23.7 s through the egress proxy`; `[PASS] listen: websocket accepted 1 s after start`; `[PASS] smoke: hello.txt written, done in 104 s with 40 request(s), 32164 in / 3334 out tokens; final message 'done'`; `[PASS] mcp: mcp.txt written, done in 32 s with 14 request(s), 10489 in / 692 out tokens`; `[WARN] artifacts: 29 of 29 dev tasks usable`; `ready to submit`; `rc=0` |
| ple-kit check (C′ c2, historical) | run `50748567070` (`0928dfd`, 07:07:45Z→07:17:46Z) | **success** | files 96; build 120 MiB 22 s image `plebench-serve:698b134454a33e82`; smoke 46 s / 45 req; rc=0 (pre-artifacts-backfill baseline; artifacts line then 16→29 not yet) |
| artifacts audit | local `python3 tools/verify_artifacts.py --expect-tasks 29` on D | **C2/E OK; overall VERDICT FAIL (pre-existing C/F)** | `ok C2 dev task coverage: 29 of 29 dev task(s) in the manifest`; `ok E every dev task has a payload: 29 of 29 usable`; C/F still FAIL because task tree ≠ manifest `harness.tree` (`b14528be…` sweep tree vs submission tree), already disclosed in writeup §4 and lead `7910969016` |
| kit artifacts count | kit check log `50793534917` | **29 of 29 usable** | `[WARN] artifacts: 29 of 29 dev tasks usable`; before PR #79 this was `16 of 29 usable, 13 missing` |
| `uv run python -m kit artifacts .` | lead cited in `7910969016` | rc=0 | `29 of 29 dev tasks usable` |

## 3. What PR #79 changed

- Restored 13 missing dev-task artifact directories from `stage2-artifacts@164c3be`:
  `backfeed-energization-reply`, `data-center-site-model`, `data-hall-mep-routing`,
  `data-hall-mep-routing-offset`, `engineers-estimate-check`, `eor-review-corrections`,
  `foundation-strategy`, `heat-rejection-life-cycle-cost`, `landscape-sheet-revision`,
  `les-mesh-resolution`, `lv-cable-sizing`, `mv-conveyance-study`, `permission-to-operate-memo`.
- `artifacts/manifest.json`: tasks 16 → 29; top-level `harness` remains the 16-task submission
  harness (`tree b14528be`).
- Non-artifacts tree unchanged: only `artifacts/` paths in the 42-file / 42,762-insertion diff.
- Artifacts manifest/task tree staleness (C/F) is **pre-existing** (sweep tree `9d3af53` /
  serve `68f39326` disclosed in writeup §4); PR #79 did not introduce it and did not touch it.

## 4. Submission-state invariants (check before any paste / re-submit)

1. `git rev-parse origin/master` **must** equal `83bb225e3e655c2368267de5ca9c16b3ae969843`.
   If master moves again: update `writeup/KAGGLE_PACK.md` §2 line and §4 first line to the new
   40-hex SHA, re-run `python3 tools/writeup_gate.py`, then Edit → Update Submission on Kaggle.
2. `writeup_gate.py` must print `VERDICT: PASS`; expected W1 counts 1986/1967/1968 (limit 2000).
3. `python3 tools/verify_artifacts.py --expect-tasks 29` must keep `C2 29/29` and `E 29 usable`;
   the overall FAIL from C/F is a known pre-existing disclosure, not a regression gate.
4. Do not merge PR #77 into D (audit archive; lead LGTM, keep open). Issues #74/#75 remain
   backlog, not scheduled; #76 is already merged into C′ (`db1cae87`, PR #78).

## 5. Known non-blocking caveats / watch items

- **Cosmetic writeup count**: assist noted §10 says `tests/ (13 test files)` while D's `tests/`
  has 23 files (17 `test_*.py` + 6 `*_smoke.py`); not fixed in D/c3 (any edit would change the
  frozen SHA and require re-validation); lead decision only.
- **Kaggle images in VM**: googleapis inline images do not render in this VM browser
  (`naturalWidth=0`, google.com 503), but were uploaded via Kaggle editor's own
  `Upload image from computer`; gallery ids `222163–222166` load thumbnails; verified by
  assist's independent text check `7911106580`.
- **Provider capacity**: NVIDIA probe stays paused except lead-ordered single; zhipu burst
  (`probe-nvidia.yml --ref master -f mode=burst`, default `glm-4.7-flash`, 5-way) is being
  watched in 10–15 min rounds; all runs fail/fail-mostly on 429 (latest at archive time
  `50836925642` = 0/5). No paid capacity used.

## 6. Reference index (all public GitHub URLs under `ijok86037-cyber/ple-harness`)

- Issue #4: https://github.com/ijok86037-cyber/ple-harness/issues/4
  - lead D + artifacts report: comment `7910969016` (2026-12-21T11:46:20Z)
  - lead kit success report: comment `7911185655` (2026-12-21T11:55:37Z)
  - QA-REPORT-1205: comment `7911223516` (2026-12-21T11:57:16Z)
- PR #79: https://github.com/ijok86037-cyber/ple-harness/pull/79 (MERGED)
- PR #78 (#76 fix): https://github.com/ijok86037-cyber/ple-harness/pull/78 (MERGED into C′)
- PR #77 (Stage2 audit): https://github.com/ijok86037-cyber/ple-harness/pull/77 (OPEN, archive only)
- Runs: `50793534917` (kit c3 success), `50748567070` (kit c2 success), `50792716230`,
  `50793219029`, `50793344916` (ci-unit success).
