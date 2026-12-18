# Kaggle Writeup — submission runbook (verified on the live form, 2026-12-18)

State when verified: the browser on this computer is logged in to Kaggle as **ij OK**
(the earlier note "not logged in" is stale — the user logged in at ~13:05 CST).
Competition page: *"You haven't created a writeup yet"*; deadline **Jan 6, 2027 7:59 AM GMT+8**
(= Jan 5, 2027 23:59 UTC). A `New Writeup` form was opened and cancelled without saving.

## The live `New Writeup` form (Competition → Writeups → **New Writeup**)

| field | limit / note |
|---|---|
| **Title** (required to save) | 0 / 80 |
| Writeup URL | auto (`kaggle.com/competitions/physical-engineerings-last-exam/writeups/…`), Edit link |
| **Subtitle** | 0 / 140 |
| **Card and Thumbnail Image** | "Dimensions for the image (560 x 280)" → upload `assist/cover_560x280.png` (Edit image → upload) |
| Submission Track | auto-selected: *Main Track* |
| **Media gallery** | "Add videos or photos" — upload the 3 required figures (videos must be YouTube) |
| **Project Description** | rich text editor with a live word counter; insert the 3 figures in place; ≤ 2,000 words total |
| **Attachments → Project links** | "Add a link" → `https://github.com/ijok86037-cyber/ple-harness` |
| Files | optional (max 100 MB) — not needed |
| DOI opt-in | optional |
| **Submission checklist** | 6 items: Basic Details · Subtitle · Card and Thumbnail Image · Submission Track · Project Description · Project Links → *Submit* enables only when all six are complete |
| Buttons | Cancel / Save Draft / Submit |

*"You can un-submit, edit, and re-submit until the deadline; un-submitted drafts are not judged."*

## Hard requirements (copied from the competition page)

1. **One Kaggle Writeup, ≤ 2,000 words**, covering all 5 Stage 1 rubric criteria.
2. A **Media gallery cover image** (the 560×280 card is the thumbnail slot) and
   **3 figures**: (1) architecture diagram, (2) score-vs-cost plot, (3) failure
   breakdown on the 29 dev tasks.
3. **GitHub repo URL** under Project Links and the **40-char commit SHA**
   (`git rev-parse HEAD`) **at the top of the Writeup**.
4. That commit must include: `submission.yaml` (`model_api` = one of the 11
   `google-cloud/<id>` models), `serve.py` (or `harness.py`), an Apache-2.0 or MIT
   `LICENSE` (repo has Apache-2.0), and the **unpacked `artifacts/`** produced by
   `uv run python eval/run.py`; and must pass `uv run python -m kit check` and
   `uv run python -m kit artifacts`.
5. State the **judge model** used for dev scores. (Local dev may use any open-weight
   or personal API model; switching `model_api` to `google-cloud/<id>` before the
   commit does not disqualify; organisers re-score artifacts with the official judge.)

## The 11 official `google-cloud/<id>` model ids (exact strings from the page)

| model_api | model | family |
|---|---|---|
| `google-cloud/gemini-4-carbon` | Gemini 4 Carbon (added post-launch) | Gemini |
| `google-cloud/gemini-4-neon` | Gemini 4 Neon (added post-launch) | Gemini |
| `google-cloud/gemini-4-hydrogen` | Gemini 4 Hydrogen (added post-launch) | Gemini |
| `google-cloud/gemini-4-argon` | Gemini 4 Argon | Gemini |
| `google-cloud/gemini-3.8-flash` | Gemini 3.8 Flash | Gemini |
| `google-cloud/gemini-3.1-pro-preview` | Gemini 3.1 Pro (Preview) | Gemini |
| `google-cloud/gemma-4-26b` | Gemma 4 26B A4B | Gemma (open-weight) |
| `google-cloud/claude-opus-5-5` | Claude Opus 5.5 | Claude |
| `google-cloud/gpt-oss-120b` | gpt-oss 120B | open-weight |
| `google-cloud/glm-5.2` | GLM 5.2 | GLM (open-weight) |
| `google-cloud/llama-4-maverick` | Llama 4 Maverick 17B 128E | Llama (open-weight) |

(One sentence above the table still says "8 official models" — the table itself and the
"11 sponsored models" note are the current list.)

## Pre-submit checklist (run top to bottom)

- [ ] `git rev-parse HEAD` (40 hex) is the exact commit; paste it as the **first line** of the Writeup
- [ ] repo root: `submission.yaml`, `serve.py`, `taskbridge.py`, `LICENSE`, `artifacts/manifest.json` exist
- [ ] `submission.yaml`: `model_api: google-cloud/<id>` (one of the 11); `name: lex-ple-harness`
- [ ] `artifacts/` committed, `kit artifacts` clean (or only the documented harness-change warning)
- [ ] description word count ≤ 2000 (editor shows the counter)
- [ ] Media gallery: cover (560×280) + architecture + score-vs-cost + failure breakdown
- [ ] Project Links: `https://github.com/ijok86037-cyber/ple-harness`
- [ ] title ≤ 80, subtitle ≤ 140
- [ ] Save Draft → Submit → Writeups page shows the entry as **Submitted** (not Draft)
- [ ] after submit: the competition page banner no longer says "You haven't created a writeup yet"

## Suggested title / subtitle (check lengths before pasting)

- Title (≤ 80): `Don't let the agent say "done": a deliverable gate and a recomputing verifier for PLE`
- Subtitle (≤ 140): `Harness-only changes around an unchanged ReAct worker lift PLE dev scores from 0 to 0.10-0.30`