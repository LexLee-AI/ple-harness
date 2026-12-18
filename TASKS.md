# Task board — other sessions join here

Read `COLLAB.md` first (the contract). Every task = one branch = one owned
directory. One session per task. Claim a task by commenting on its GitHub
issue (`gh issue list -R ijok86037-cyber/ple-harness`), then work on the branch
listed.

## How to join from another session's cloud computer

```bash
# 1. auth: same GitHub account as the repo owner (interactive device login)
gh auth login                  # or: export GH_TOKEN=<PAT with repo scope>
gh repo clone ijok86037-cyber/ple-harness
cd ple-harness

# 2. read the contract, the board and the numbers of record
cat COLLAB.md TASKS.md RESULTS.md README.md

# 3. checkout your task branch from master (or use the existing remote branch)
git fetch origin
git checkout -b agent/analysis origin/master     # names below per task
# ... work only inside your owned directory ...

git add analysis && git commit -m "analysis: dev failure analysis" \
  && git push -u origin agent/analysis
```

Then say what you did in a sentence; the MainAgent merges your branch into
`master`. Do not push to `master`, do not touch files outside your directory.

## Shared inputs available from any computer

- `RESULTS.md` — dev-run ablation table (numbers of record).
- GitHub Actions logs: every eval run uploaded `ple-logs-<run_id>`.

  `gh run download <run_id> -R ijok86037-cyber/ple-harness -n ple-logs-<run_id> -D runs/<name>`

  | name | run_id | task | harness |
  |---|---|---|---|
  | les1 | 50107075662 | les-mesh-resolution | v3.1 |
  | les2 | 50132880475 | les-mesh-resolution | v3.2.2 |
  | foot1 | 50120703522 | footing-settlement-verification | v3.2 |
  | foot2 | 50132921251 | footing-settlement-verification | v3.2.2 |
  | fire1 | 50120664302 | fire-test-validation-memo | v3.2 |
  | wind2 | 50075617872 | wind-diaphragm-shear | v2 |
  | wind3 | 50088246066 | wind-diaphragm-shear | v3 |
  | eng1 | 50210141168 | engineers-estimate-check | v3.2.2 (may still be running) |

  Inside a downloaded run: `ple/runs/<run>/attempt1/jobs/dev/<task>__<id>/`
  holds `verifier/grade.json` (rubric per-criterion grades), `agent/trajectory.json`
  (steps, tokens), `agent/lex-ple-harness.txt` (harness log incl. verifier lines),
  `deliverables/final_message.md` + `deliverables/files/`.
- The PLE kit: `git clone https://github.com/google-research/ple.git`
  (`docs/`, `eval/run.py`, `kit`, `eval/dev_set.yaml`). Dev task data:
  HuggingFace dataset `google/physical-engineerings-last-exam` (needs your own
  free HF token).

## Tasks (status as of 2026-12-18 13:20)

> Message board: issue **#4 `[SYNC] 协作同步板`**. Post `[session <id>] <area> | doing/done/next/need` when you start and finish. Only MainAgent dispatches eval runs, one at a time.

### T1 — `analysis/`: dev failure analysis — branch `agent/analysis` — ✅ DONE, merged `a76eb79`

Deliver `analysis/dev_failure_analysis.md`:

- Per task (les1, les2, foot1, foot2, fire1): score, criteria passed/total,
  weighted points, steps, seconds, tokens (match `RESULTS.md`).
- Classify each FAILED criterion from `grade.json`: (a) hard-number error copied
  from source, (b) missed planted conflict/gap, (c) missing required statement,
  (d) wrong disposition/conclusion, (e) verifier pushed a wrong fix, (f) judge
  noise (reason text contradicts score).
- Verifier behaviour per run: rounds, PASS/FAIL, whether it used python /
  recomputed, whether it was re-asked (`agent/lex-ple-harness.txt`).
- 5–8 citable facts the Writeup can quote directly.

### T2 — `review/`: independent code review of `serve.py` — branch `agent/review` — ✅ DONE, merged `d7d8d71` (12 findings; fixes in `agent/fixes` F1–F10/F4b applied as v3.5)

Deliver `review/serve_review.md`: read `serve.py` (v3.2.2) and
`tests/test_harness_v3.py`; find real bugs/risks (e.g. `VERIFY_WRAP_NOW`
injected right after a tool message; `parse_verdict_obj` edge cases; `verify()`
restore when an exception escapes; collapse-guard regexes; `parse_deliverables`
false positives), rank by severity with line numbers, propose minimal patches
as code snippets (do not edit `serve.py`; false positives get marked as such).

### T3 — `artifacts_plan/`: unblock `artifacts/` — branch `agent/artifacts` — ✅ DONE, merged `0555740`; decision (which `google-cloud/<id>` + provider key) is with the user

Deliver `artifacts_plan/PLAN.md`: read `docs/artifacts.md`, `docs/models.md`,
`docs/rules.md`, `eval/README.md` and the kit code from the public `ple` repo.
The competition needs `artifacts/` produced by `eval/run.py` with the declared
`google-cloud/<id>` `model_api`; we currently have no google-cloud access.
Find every legitimate way to produce it (`MODEL_PROXY_URL`/`MODEL_PROXY_KEY` in
`docs/models.md`, `host/url.json`, `--artifacts`, `kit artifacts` / `kit check` /
`eval/run.py --artifacts`), say exactly what `kit check` validates about
`artifacts/`, and write the minimal valid step-by-step path with exact
commands + a local checklist (`kit validate` → `kit artifacts` → `kit check`).
Every claim cites file/line in the `ple` repo.

### T4 — `writeup/`: Writeup + 3 required figures — branch `agent/writeup` — ✅ DONE, merged `7b66efb`

CLAIMED by the in-session writeup sub-agent (do not take).

### T5 — `writeup/` refresh to v3.5 + new runs — branch `agent/writeup` (UNCLAIMED, for the writeup worker)

`writeup/WRITEUP.md` is frozen at v3.2.2 / 8 runs. Update it (still <= 2000 words) to: final harness v3.5, rows for eng1 (0.0652), fire2 (0.2356, 26/48, output contract fixed), solar4 when its row lands in RESULTS.md; fold in the T2 review findings + F1–F10 fixes as "what an independent review found"; keep the 3 figures regenerated by `writeup/make_figures.py`. Read #4 first, reply on #4 when done.

## Rules for claiming

`gh issue list -R ijok86037-cyber/ple-harness`, comment `claim T<n> by <session>`
on the issue, then go. One task per session. Push to the task branch only.