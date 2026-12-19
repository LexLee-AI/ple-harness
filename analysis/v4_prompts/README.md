# v4 rubric-layer prompt drafts

Companion to `../V4_RUBRIC_LAYER.md` (M1 ledger + direct answers, M2 blind completeness auditor).
These are verbatim drafts for `serve.py`; placeholders in `{}`.

| file | stage | placeholders |
|---|---|---|
| `extract_ledger.txt` | M1a — one call on the first user turn → `ledger.json` (A1..An) | `{instruction}` |
| `direct_answers_contract.md` | M1b — appended once to the first user message after the ledger exists | — |
| `completeness_auditor.txt` | M2 — fresh context (instruction + deliverable text only) → JSON audit | `{instruction}`, `{deliverable_text}` |
| `audit_fix.txt` | patch prompt after a failed audit round (≤ 2 rounds) | `{round}`, `{defects}`, `{likely_failed}` |
| `ledger_reconcile.txt` | optional after audit #0: map auditor ids → ledger ids, append NEW as A{n+1}.. | `{instruction}`, `{ledger_json}`, `{auditor_requirements_json}`, `{next_id}` |

Code-side checks that must accompany these prompts (see §3.3 / §4.4 of the spec):
`source_quote` / `source` must be a verbatim substring of the instruction; `quote` must be a
verbatim substring of the deliverable text; `missing` is recomputed from `status`; defects ≤ 8;
`AUDIT_ROUNDS = 2`.