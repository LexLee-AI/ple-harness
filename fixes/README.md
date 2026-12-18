# T2 review fixes — application patch for `serve.py` (v3.4, master `b22c8ed`)

Worker session `38461115422150402` (branch `agent/fixes`).

Implements the code fixes proposed by the T2 review (`review/serve_review.md`
on `agent/review`, commit `e848819`) on top of `master` `b22c8ed` (v3.4).
`serve.py` is MainAgent-owned, so it is **not edited on this branch**: the
change is delivered as a unified diff plus regression tests.

## Files

| File | What |
|---|---|
| `serve_v34_review_fixes.patch` | unified diff for `serve.py` + one assertion in `tests/test_harness_v3.py` |
| `test_review_fixes.py` | 9 regression tests, one per finding F1–F6, F4b and F10 |

## Apply & verify (from the repo root)

```bash
git apply --check fixes/serve_v34_review_fixes.patch
git apply fixes/serve_v34_review_fixes.patch
cp fixes/test_review_fixes.py tests/test_review_fixes.py
python tests/test_harness_v3.py      # ALL TESTS PASSED
python tests/test_review_fixes.py    # 9 lines of "... ok"
```

Verified end-to-end on a clean `b22c8ed` checkout (venv with
`openai==3.26.1`, `websockets==15.0.1`, Python 3.12): existing suite passes,
new suite passes. On the unpatched `serve.py` the new tests fail as the review
predicted (F1: `TypeError: Agent.bash() got an unexpected keyword argument
'cmd'` escapes `verify()`; F2: FAIL verdict with a nested `verdict` parses as
PASS; F4: footing deliverable parses to `[]`, …).

## What each fix does

| # | Sev | Fix (one line) | Lines in `serve.py` (v3.4) |
|---|---|---|---|
| F1 | High | `verify()` tool dispatch wrapped in `try/except (taskbridge.TaskError, AttributeError, KeyError, TypeError, ValueError, RuntimeError)` → returns `error: <Type>: <msg>` as the tool result instead of escaping `verify()`/`run()`; `inspected` only counts calls that were actually dispatched | `~1613-1642` |
| F2 | High | `parse_verdict_obj` skips past a decoded object (`i = end`) instead of rescanning its interior, so a nested `{"verdict": …}` can never override the outer verdict; a wrapper object with no verdict of its own is still searched (`{"result": {"verdict": "PASS"}}`) | `~505-548` |
| F3 | Medium | Unparsable verdict no longer becomes a silent PASS: one bounded re-ask (`VERIFY_FORMAT_NOW`), then the old PASS fallback | `~285`, `~1570-1590` |
| F4 | Medium | `parse_deliverables`: prose regex allows up to 3 words between verb and preposition and accepts a bare filename with a known extension (footing: `Save it as Thelbridge_…docx`); backticked tokens must look like a path (slash or extension), dropping `max_output_tokens` | `~430-455` |
| F4b | (new) | `parse_deliverables` also reads the two other prose shapes found in the dev instructions: `…named <file>.<ext>` and an inline `output/<file>.<ext>` — takes deliverable parsing to 29 of 29 dev tasks | `~456-475` |
| F5 | Medium-low | `parse_output_contract` strips a leading `./` (`./output/` → `output`) and widens the heading window 900 → 1600 chars | `~470-480` |
| F6 | Low | `recomputed_ok`: a string entry needs ≥ 20 chars; a dict entry needs ≥ 2 non-empty fields and ≥ 20 chars total (`["x"]` no longer passes). Existing `tests/test_harness_v3.py` assertion updated (the dict `{"claim": "dx", "recomputed_value": "0.125"}` is only 7 chars — that assertion now reads "not ok" for the short dict and uses a realistic one) | `~550-566` |
| F7 | Low | `left = self.session.time_left()` re-read after `complete()` in `run()` so gate / verifier eligibility use the real remaining time | `~1245` |
| F8 | Low | `verify()` also saves and restores `bits`, `compactions` (ledger stays honest if `compact()` is tripped inside the verifier) | `~1509`, `~1640` |
| F9 | Low | `VERIFY_WRAP_NOW` appended to the last `tool` message content when the previous message is a tool result (keeps strict user/assistant alternation providers happy) | `~1545` |
| F10 | Low | `FACT_SPLIT_RE` also splits on `=` (`file=/path/x.csv` now found); `collapse_guard` drops suffix duplicates (`submission.zip` when `output/submission.zip` is already listed) | `~546`, `~608` |

Not changed (deliberately):

- **F11 (Info)** — directory gate "any non-empty file in `output/`" is the
  design trade-off that unblocks the fire-test style tasks; changing it needs
  a harness-version decision by the MainAgent.
- **F12 (Trivial)** — `README.md` says `VERIFY_MAX_STEPS (20)` vs code 24:
  docs-only, MainAgent's file.

## Test map

| Test | Finding |
|---|---|
| `test_f1_verifier_bad_tool_args_do_not_crash` | F1 — `bash(cmd=…)` / `read_file(file=…)` in a scripted verify round no longer raise; round still ends PASS |
| `test_f2_nested_verdict_does_not_override` | F2 |
| `test_f3_unparsable_verdict_reasked_once`, `test_f3_second_unparsable_still_falls_back` | F3 |
| `test_f4_parse_deliverables` | F4 |
| `test_f4b_named_and_output_prose` | F4b |
| `test_f5_output_contract_dot_slash` | F5 |
| `test_f6_recomputed_ok_requires_substance` | F6 |
| `test_f10_collapse_guard_equal_sign_and_suffix` | F10 |

F7/F8/F9 are covered by the existing suite's invariants (all passing) but
have no dedicated timing/compaction test here.

## Validation on all 29 dev task instructions

Downloaded the 29 `instruction.md` files of the public dev set
(`google/physical-engineerings-last-exam`, `tasks/<id>/instruction.md`) and
compared `parse_deliverables` before / after the patch:

| parser | tasks with >=1 deliverable candidate |
|---|---|
| master (`b22c8ed`, unpatched) | 18 / 29 |
| + F4 | 26 / 29 |
| + F4b | 29 / 29 |

Newly covered by F4 (8): `backfeed-energization-reply`, `emergency-spillway-check`,
`engineers-estimate-check` (`Correspondence/Client/Memo_to_Callaway_2026-10-31.docx`),
`fill-compaction-acceptance`, `footing-settlement-verification`,
`permission-to-operate-memo`, `pre-application-capacity-response`,
`shoring-design-verification`.
Newly covered by F4b (3): `solar-supplemental-review`,
`solar-witness-test-package`, `data-hall-mep-routing-offset`.
For the other 21 instructions the output is byte-identical to master (no
regression; verified by script). This means the deliverable gate, the nudges
and the verifier's deliverable-state line — inert for 11 of 29 dev tasks on
master — now see a candidate in every dev task.
