# v4 rubric layer — implementation notes (`agent/v4-serve`)

Branch `agent/v4-serve`, cut from master `c1f776c`. Implements the §5 hooks of
`analysis/V4_RUBRIC_LAYER.md` (authored on `agent/v4-rubric-layer` @ `544fd51`)
with the lead's six rulings of 2026-12-19 05:35Z. Harness-only: prompts and
control flow live in `serve.py`; no new dependency (stdlib `zipfile`, `html`,
`io`, `pathlib`, `subprocess`, `time` only).

## What changed

| file | change |
|---|---|
| `serve.py` | +~1680 lines: v4 constants block (after `BIT_NUDGED = 16`), pure helpers + prompts before `class Agent`, Agent hooks (`state_path` … `v4_gate`), `state_line()` ledger suffix, tool-round DA cache refresh, deliverable-nudge DA reminder, ledger extraction at the start of `run()`, `v4_gate()` right after the deliverable gate and before the v3.8 verifier |
| `tests/test_v4_rubric.py` | new: §9's 8 groups + `aux_complete` over real HTTP |
| `tests/v4_smoke.py` | new: offline E2E — stub gateway (SSE worker/verifier + JSON aux) + `stage2_smoke.run_evaluator` WebSocket evaluator, v4 layer ON |
| `tests/test_harness_v3.py` | sets `LEDGER_ENABLED=0` (pins the v3.8 baseline) |
| `tests/stage2_smoke.py`, `tests/test_reasoning_reply.py` | set `LEDGER_ENABLED=0` (Stage-2 wire-contract smoke keeps its fixed 4-call script); `stage2_smoke` also sets `PLE_STATE_DIR` inside the smoke workdir |

## Lead rulings → where they are implemented

1. **Audit before the v3.8 verifier.** `run()`: `self.bits |= BIT_DELIVERABLE`
   → `await self.v4_gate()` → (bounce → `continue`) → existing verifier block.
   The verifier block is untouched.
2. **A failed `direct_answers_check` bounces with the `DA_*` defects and costs
   no auditor call.** `v4_gate()` step 1: `direct_answers_check()` →
   `audit_round += 1` → `da_fix_prompt(da_defects)` (numbered list) appended as
   a user message, returns `"bounce"`. The auditor is only called once the DA
   check passes (or once the shared round budget is exhausted).
3. **In-memo `## Direct answers` block only for a text memo, natural wording,
   no ledger/harness words.** `insert_memo_block()` (called when DA passes,
   before the audit): `.md`/`.txt` via `md_block_insert()` (right after the
   first heading; a short first line is taken as the title), `.docx` via
   `docx_block_insert()` (after the first Heading/Title paragraph, or the first
   paragraph; a bold `Direct answers` paragraph + one paragraph per line).
   Content is the verbatim `A<k>: … | Basis: … | Confidence: …` lines from
   `direct_answers.md`. `_looks_like_memo()` keeps strict-format `.txt`
   deliverables (short files without a heading or memo-like name) untouched;
   archives (`submission.zip`) and every other deliverable are never modified.
4. **`LEDGER_MAX_ITEMS=24`, `AUDIT_ROUNDS=2`, stop on audit pass; reconcile on
   by default, ≤ 8 new items, `source_quote` filtered by instruction
   substring.** `reconcile_ledger()` → `reconcile_ledger_obj()` (max 8 new,
   ≤ 24 total; missing quote falls back to the auditor requirement's `source`;
   still not a normalised instruction substring → dropped).
5. **Auditor alias = judge alias if configured, else worker alias.**
   `audit_model()` = `MODEL_JUDGE` (or `AUDITOR_MODEL`) or `MODEL`; calls go
   through the same evaluator gateway client. The evaluator's grader variables
   (`JUDGE_MODEL` / `JUDGE_BASE_URL` / `JUDGE_API_KEY`, which kit passes inside
   `local.env` to the serve container too) are deliberately NOT read — they
   name the task grader, not a harness alias.
6. **State files only in `/tmp/ple/`.** `STATE_DIR` (env `PLE_STATE_DIR`,
   default `/tmp/ple`) in the **task container**: `ledger.json`,
   `direct_answers.md` are read/written through the taskbridge session
   (`read_file`/`write_file`), never into a deliverable folder and never listed
   as a deliverable. `list_deliverable_files()` skips the state dir.
   The auditor's `deliverable_text` = memo text first, then
   `=== direct_answers.md ===`, then the other extractable files
   (`deliverable_text(paths, cap, direct_answers, reader)`).

## Layout of the new code (serve.py)

* Constants: `LEDGER_ENABLED`, `LEDGER_MAX_ITEMS`, `AUDIT_ROUNDS`,
  `AUDIT_TEXT_CHARS`, `AUDIT_MIN_SECONDS`, `AUDIT_BUDGET_SEC`,
  `LEDGER_BUDGET_SEC`, `LEDGER_MAX_TOKENS`, `AUDIT_MAX_TOKENS`,
  `LEDGER_INSTRUCTION_CHARS`, `LEDGER_RECONCILE_ENABLED`,
  `LEDGER_RECONCILE_MAX_NEW`, `AUDIT_MAX_DEFECTS`, `AUDIT_MAX_REQUIREMENTS`,
  `AUDIT_MAX_FILES`, `STATE_DIR`, `BIT_LEDGER=32`, `BIT_AUDITED=64`.
* Pure functions (no network): `parse_ledger`, `fallback_ledger`,
  `parse_direct_answers`, `direct_answers_check`, `deliverable_text`,
  `extract_text` (`.md/.txt/.csv/.json/.py/…` direct, `.docx`/`.xlsx` via
  `zipfile`, `.pdf` via `pdftotext` if present), `validate_audit`,
  `format_audit_defects`, `format_da_defects`, `reconcile_ledger_obj`,
  `md_block_insert`, `docx_block_insert`, `audit_model`, prompt builders.
* Prompts: embedded verbatim from `analysis/v4_prompts/*` with two lead-ruling
  edits — the contract names `/tmp/ple/direct_answers.md` (not "next to the
  deliverable", not "listed in the final answer"; the memo block is refreshed
  from that file by the harness), and the fix prompt points at that file.
* Agent hooks: `state_path`/`read_state`/`write_state`, `read_da_text`,
  `refresh_da_state` (cached by file content), `_next_unanswered` (state line),
  `aux_complete` (one no-tools T=0 call, `max_tokens`→`max_completion_tokens`
  fallback, temperature-drop fallback, wall-clock `wait_for`), `report_aux`
  (usage reported under the model alias), `extract_ledger` (one retry, then
  code fallback; writes `ledger.json`, sets `BIT_LEDGER`, appends the contract
  once to the first user message), `list_deliverable_files` (one python3
  snippet in the container: size/mtime, newest first, skips hidden dirs, the
  state dir and files > 4 MB), `memo_target`, `collect_audit_text`,
  `insert_memo_block`, `run_audit`, `reconcile_ledger`, `da_fix_prompt`,
  `audit_fix_prompt`, `v4_gate`, `save_ledger_state`, `audit_log_event`.

## Round controller (state machine)

`audit_round` = patch prompts used (shared by DA and audit bounces, 0..2);
`audit_last_round` = the `audit_round` value the last audit ran at.

1. ledger extracted once at the start of `run()` (before the first worker call);
2. on a tool-free final answer that passes the deliverable gate, `v4_gate()`:
   * `time_left <= AUDIT_MIN_SECONDS` → skip (v3.8 verifier only);
   * DA check fails and `audit_round < 2` → `audit_round += 1`, DA fix prompt,
     `bounce` (no auditor call);
   * DA passes → insert the in-memo block → `run_audit()` (fresh 2-message
     array, no tools/ledger/history, T=0, max 2400);
   * audit pass (and ≥ 1 grounded requirement) → `audit_pass=True`,
     `BIT_AUDITED`, stop;
   * audit fail and `audit_round < 2` → `audit_round += 1`, reconcile (≤ 8 new
     items), `audit_fix_prompt` (numbered defects + likely failures), `bounce`;
   * audit fail at `audit_round == 2` → final: no patch, residual ids stored in
     `ledger.json` `state.audits`, continue to the v3.8 verifier;
   * after the final audit the gate does not run again at the same round
     (`audit_last_round == audit_round`), so a verifier FAIL loop goes straight
     to the verifier.
3. `state_line()` appends `; [ledger] n=N (A1..AN); direct answers REQUIRED
   (direct_answers.md at /tmp/ple/direct_answers.md + memo top). Next
   unanswered: …`; the DA cache is refreshed after every tool round.

## Kill switches

* `LEDGER_ENABLED=0` **or** `AUDIT_ROUNDS=0` → the entire layer is inert:
  no ledger call, no contract appended, no state-line suffix, nothing written,
  `run()` behaves exactly like v3.8 (proved by `tests/test_harness_v3.py` and
  `tests/stage2_smoke.py`, which set `LEDGER_ENABLED=0`).
* `AUDIT_MIN_SECONDS` / `AUDIT_BUDGET_SEC` bound the extra time; every audit
  call is one request; validation is deterministic (`validate_audit`).
* `LEDGER_RECONCILE_ENABLED=0` turns the reconcile call off.

## Tests (offline; venv with `requirements.txt`)

```
/tmp/v4venv/bin/python tests/test_v4_rubric.py   # all 8 groups + aux HTTP test
/tmp/v4venv/bin/python tests/v4_smoke.py         # E2E stub gateway + WS evaluator
/tmp/v4venv/bin/python tests/stage2_smoke.py     # Stage-2 contract (v4 off)
/tmp/v4venv/bin/python tests/test_harness_v3.py  # v3.8 baseline (v4 off)
… test_review_fixes / test_mcp_prompt / test_reasoning_reply / test_stage2_env
  / test_llama_compat / test_merge_shards
```

All ten scripts pass on the branch. `kit validate` (no Docker) passes:
`ok: lex-ple-harness, google-cloud/gemma-4-26b (Gemma 4 26B A4B); egress none`.
A full `kit check` needs Docker / a live upstream: dispatch `ple-kit.yml`
`command=check`, `target_branch=agent/v4-serve`.

## Known limits / notes for review

* The audit text is capped at `AUDIT_TEXT_CHARS=80000` and reads at most 24
  files, newest first (the memo — newest `.md`/`.docx`/memo-like `.txt` — first).
  Files > 4 MB and binary formats other than
  docx/xlsx/pdf are shown as `(binary, not shown)`.
* `docx_block_insert` matches `<w:p …>…</w:p>` non-greedily; a paragraph that
  contains a text-box paragraph could be split early (rare; the zip is rewritten
  with all other entries untouched).
* If the deliverable instruction names no path parseable by
  `parse_deliverables`/`parse_output_contract`, `list_deliverable_files()` is
  never reached (no deliverable gate branch) → audit skipped, ledger only.
* The auditor's `answered` quote must be ≥ 20 normalised chars and a verbatim
  substring of the audit text (markdown-insensitive); otherwise the requirement
  becomes `unverified` and counts as a defect.
* An auditor reply with zero grounded requirements is treated as "audit
  unavailable" (skip), not as a pass.

## Addendum 2026-12-19: run D 50496556187 (wind-diaphragm-shear, W2/W1)

* **Ledger quote grounding is markdown-insensitive and ellipsis-aware.**
  In run D, `extract_ledger` produced valid JSON twice (`finish=stop`) yet
  `parse_ledger` dropped all items (`ledger_unverified:1..6`), so the ledger
  fell back to `source=code` (12 items) and every checks task loses the
  required `source=llm`. The task instruction is markdown-heavy (104
  backticks, 32 `**`, 18 em-dashes in wind); the model quoted the words but
  dropped the formatting, and `_fold_text`-only substring matching failed.
  New `_quote_grounded(quote, norm_inst, norm_inst_md)`: (1) `exact` folded
  substring; (2) `md` — `_norm_md` (strip `* _ \``) substring, min 8 chars;
  (3) `ellipsis` — `...`/`…` split into >=2 fragments (each >=4 chars, each
  md-folded) found in order. `_ground_ledger_item` additionally retries the
  first six words of the item's own `text` (same alias `parse_audit` allows)
  and stores it as `source_quote`. Used by `parse_ledger` and
  `reconcile_ledger_obj` (`reconcile_drop:unverified` in data-hall).
  `EXTRACT_LEDGER_SYSTEM` rule 5 now names backticks/asterisks/underscores and
  forbids paraphrasing and "...". New `ledger_retry_note(notes)` picks the
  retry message from the real failure (`ledger_unverified*` -> "valid JSON
  but source_quote not found verbatim ... CHARACTER-FOR-CHARACTER"; the old
  fixed "could not be parsed as the JSON object" misdiagnosed the failure).
* **Convergence round cap runs the v4 gate (Phase A log-only) before
  `finish()`.** New `Agent.wrap_up_gates()` is called at the
  `HC_CONVERGE_MAX_ROUNDS` exit: `v4_gate()` in convergence mode performs the
  free DA check and logs `v4 direct answers: ok|FAIL … (convergence mode; log
  only, no patch)` + `v4 audit: skipped (convergence mode)`; then
  `hc_gate(force=True)` logs (never bounces); then the verifier is logged as
  skipped unless `HC_WRAPUP_VERIFY=1`. data-hall-mep-routing had ended at the
  cap with zero v4/hc/verifier lines.
* Tests: `tests/test_v4_rubric.py` adds group 7h
  (`test_ledger_grounding_markdown_and_retry`) and group 7i
  (`test_convergence_wrap_up_gates`).
* **`LEDGER_MAX_TOKENS` default 6000 -> 8000** (env-overridable). In data-hall
  the first extractor reply hit the 6000-token cap (`finish=length`,
  completion=6000, len=23677); the truncated JSON made `parse_json_object`
  latch onto the first balanced inner item object and `parse_ledger` report
  `ledger_no_items`, so the retry ran (aux#2 `finish=stop`, completion=3581,
  n=7 `source=llm`). 8000 lets one reply finish instead of paying a retry.
  `tests/test_v4_aux_fix.py` asserts the new default.