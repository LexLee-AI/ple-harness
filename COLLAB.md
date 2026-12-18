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
| Harness v3.2.2 (`fba8a43`) | done: gate + nudge + verifier (recompute-required) + collapse guard + bit ledger |
| Dev runs | v3.2.2: les 0.146, footing 0.242; v3.1: les 0.305; v3.2: footing 0.097, fire-test 0.216 (see RESULTS.md) |
| Writeup (`writeup/`) | to do (`agent/writeup`) |
| Run analysis (`analysis/`) | to do (`agent/analysis`) |
| `artifacts/` | blocked on `google-cloud/<id>` model access |