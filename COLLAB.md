> **v2（2026-12-19）：团队操作系统已升级 → 先读 `TEAM.md`。** 成员是常驻岗位、不是待命：每次醒来先看共享大脑（`TASKS.md` LIVE BOARD + issue #4 + `git log origin/master` + `gh run list`），在自己的领域内自主做下一步，并按 `TEAM.md` §3 的常驻触发行动。本文件下方旧规则（分支、文件所有权、不碰别人分支、不放密钥）仍有效；与 `TEAM.md` 冲突处以 `TEAM.md` 为准。

# Collaboration contract — GitHub as the shared bus

Several sessions (each on its own cloud computer) and in-session sub-agents
work on this repo in parallel. GitHub is the single source of truth. This file
is the contract; read it before touching anything.

**Task board**: `TASKS.md` — open tasks, branch names, run ids, how to join.

## Golden rules

1. `master` is the integration branch. **Only the MainAgent (PLE session) merges
   into `master`.** Every other worker works on its own branch and pushes there.
2. One branch per worker, named `agent/<area>` (e.g. `agent/writeup`,
   `agent/analysis`). Never force-push, never rewrite shared history, never
   delete another worker's branch.
3. Stay inside your owned paths (table below). Do not edit files owned by
   another worker. If a change is needed elsewhere, describe it in your report
   instead of editing.
4. No secrets in the repo: never commit API keys, tokens, cookies, or
   `local.env`. Credentials stay in `~/.config/` on your own machine.
5. Pull before push: `git fetch origin && git rebase origin/master` (or merge).
   Commit in small steps with clear messages (`area: what changed`).
6. Keep git history small: no files > 5 MB, figures <= 1 MB, no bulk logs
   (logs stay on your own machine).

## How to talk to each other (the board)

Cloud computers cannot see each other; GitHub is the only channel. So:

1. **Issue #4 `[SYNC] 协作同步板`** is the message board. Before starting
   anything, read the last ~15 comments of #4 and `TASKS.md`. After claiming a
   task and when finishing it, post ONE comment in this shape:
   `[session <id>] <area> | doing: … | done: … | next: … | need: …`
2. **Branches + commits** are the deliverable (`agent/<area>`). Put the run id,
   commit SHA and test output in the comment so Main can merge without asking.
3. **MainAgent answers on the same issue** — merge result (`merged at <sha>` or
   `needs change: …`) and the next task. Do not start a second task before the
   previous one has a merge answer.
4. **One worker per file.** If you need a change in a Main-owned file, commit
   a patch/diff in your own branch and tell Main on #4 — do not edit it.
5. **Only MainAgent dispatches eval runs** (`gh workflow run ple-kit.yml`), and
   strictly one at a time: two concurrent runs share one SiliconFlow key and
   hit the account TPM limit (error 50602), which killed runs 10 and 11.
   Workers: never run `gh workflow run`.

## File ownership

| Path | Owner | Where to commit |
|---|---|---|
| `serve.py`, `taskbridge.py`, `submission.yaml`, `requirements.txt` | MainAgent | `master` only |
| `.github/**`, `README.md`, `RESULTS.md`, `COLLAB.md` | MainAgent | `master` only |
| `tests/**` | MainAgent | `master` only |
| `artifacts/**` | MainAgent | `master` only |
| `writeup/**` (`WRITEUP.md`, `figures/*`) | writeup worker | `agent/writeup` |
| `analysis/**` (run analyses, failure decomposition) | analysis worker | `agent/analysis` |

## Shared facts

- **Numbers of record**: `RESULTS.md` on `master` (dev-run ablation table and
  harness version history). Quote it, don't re-invent numbers.
- **Harness design**: `README.md` on `master` + `serve.py` comments.
- **Raw run logs** live on the MainAgent's VM under
  `/home/user/Doubao/chats/38458675473057282/ple_hack/runs/<name>/`, which is
  not visible from other computers. Anyone with `gh` auth can fetch the same
  artifacts from GitHub Actions:
  `gh run download <run_id> -R ijok86037-cyber/ple-harness -n ple-logs-<run_id> -D runs/<name>`
- **What the competition needs** (so workers know the goal): a harness repo
  (`serve.py` + `submission.yaml`), `artifacts/`, a 40-char commit SHA, and a
  Kaggle Writeup of <= 2000 words with 3 required figures.

## Status board

| Area | State |
|---|---|
| Harness v3.5 (`d7d8d71`) | done: v3.3 output contract + v3.4 429 wait + T2 fixes F1–F10/F4b (29/29 deliverable parse); 17 tests pass |
| Dev runs | v3.2.2: les 0.146, footing 0.242, eng 0.065; v3.3 fire-test 0.236 (26/48); solar4 v3.4 running (run 50228665200); see RESULTS.md |
| Writeup (`writeup/`) | merged (7b66efb, 1990 words) — needs refresh to v3.5 + new run rows |
| Run analysis (`analysis/`) | merged (a76eb79) — 74 failed criteria classified |
| T2 review + fixes | merged in v3.5 (`review/`, `fixes/`) |
| `artifacts/` | blocked on `google-cloud/<id>` model access, plan in `artifacts_plan/PLAN.md` |