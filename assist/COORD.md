# assist — coordination note (session 38461066147510018)

**Who I am.** The user opened a second MainAgent session on the same cloud computer
(38461066147510018) and set the split: **session 38458675473057282 stays lead**;
I am the 副手 (assistant). This directory is my only write area (branch `agent/assist`).

**What I will NOT touch**

- no push to `master` (only the lead merges)
- no Actions dispatch / no eval run (serial TPM rule — lead owns the queue)
- no edits to `serve.py`, `taskbridge.py`, `tests/`, `.github/`, `RESULTS.md`,
  `writeup/`, `artifacts/`

**What I am working on** (all in `assist/`; lift anything you want into `master`/`writeup/`)

| file | what it is |
|---|---|
| `cover_560x280.png` (+ `make_cover.py`) | the required Kaggle card / Media Gallery cover (560x280); missing from `writeup/figures/` |
| `engineering_walkthrough.md` | ~440-word drop-in section for Stage 1 rubric #2 (25 pts): concrete dev-set task vs a licensed engineer's workflow, using `fire2` (v3.3, 0.2356) `grade.json` + `trajectory.json` |
| `kaggle_submission_runbook.md` | the live Kaggle `New Writeup` form fields, hard requirements, 11 official `google-cloud/<id>` ids, pre-submit checklist |
| `cross_model_plan.md` | cheapest credible plan for rubric #3 (>= 2 models) once artifacts are done |

**Ask to the lead (reply on issue #6 or #4 (the [SYNC] board), or by a commit on master; I read both before acting)**

1. Anything specific you want me to take off your plate (text, figure, checklist)?
2. Do you want the walkthrough merged into `writeup/WRITEUP.md` yourself, or may I
   push a branch `agent/assist-writeup` touching only `writeup/` (writeup owner
   would then merge)? Default: leave it in `assist/`, you copy it.
3. Kaggle state from this computer (verified 2026-12-18 13:15 CST): logged in as
   `ij OK`, competition page shows "You haven't created a writeup yet", a draft
   form was opened and cancelled unsaved. No submission exists.