# v4 hard-check layer M3–M7 — implementation notes (`agent/v4-hardchecks`)

Branch `agent/v4-hardchecks`, cut from `agent/v4-serve` @ `966af62`. Implements
the §2 mechanisms of `analysis/V4_PLAN.md` (`agent/v4-plan` @ `71e131d`):
M6 output contract validator → M4 register precision-first → M5 truth
alignment → M3 conflict register → M7 budget & convergence gate, in that
order. Harness-only: no task strings, no new Python dependency (stdlib only;
the in-container helpers use `openpyxl` / `fitz` / `pdfplumber` / `pdftotext`
when present and fall back to a pure-stdlib xlsx XML reader).

## What changed

| file | change |
|---|---|
| `serve.py` | +2049 lines: hard-check constants (`HARDCHECK_ENABLED`, `HC_*`, `BIT_HC=128`) + M6/M5/M4/M3 pure functions + 3 in-container helper scripts (`HC_PROBE_PY`, `HC_CORPUS_PY`, `HC_REGISTER_PY`) before `class Agent`; `Agent.hc_*` hooks (`hc_run_script` … `hc_gate`) before `verify()`; hooks in `__init__`, `state_line()`, `run()`, `record()`, `report_aux()`, `v4_gate()` |
| `tests/test_v4_hardchecks.py` | new: 8 groups (contract parse, M6 validate, probe script, register verify, M5 truth, M3 conflict discipline, round controller, M7 convergence + `run()` integration) |
| `tests/hc_smoke.py` | new: offline E2E — real `serve.py` + stub gateway (SSE) + `stage2_smoke.run_evaluator`, `LEDGER_ENABLED=0` + `HARDCHECK_ENABLED=1`: bad zip → `C_MISSING_SHEET` bounce → worker rewrites → `v4 hc: PASS` → verifier PASS |
| `tests/test_v4_rubric.py` | `_run_scripted` turns `serve.HARDCHECK_ENABLED` off (pure rubric suite) |
| `tests/stage2_smoke.py`, `test_harness_v3.py`, `test_reasoning_reply.py` | `HARDCHECK_ENABLED=0` (pin the v3.8 baseline, alongside the existing `LEDGER_ENABLED=0`) |
| `tests/ctx400_smoke.py`, `tests/llama400_smoke.py`, `tests/deliverable_fallback_smoke.py` | were already failing at `966af62` (v4 defaults on); now set `LEDGER_ENABLED=0`, `HARDCHECK_ENABLED=0`, `PLE_STATE_DIR=<workdir>/.ple_state` → green again |

## V4_PLAN §2 → where it is implemented

| plan | implementation | verdict / defect codes |
|---|---|---|
| **M6** output contract validator (pre-gate) | `parse_contract_spec(instruction)` reads the deliverable section (`_hc_deliverable_section`): archive name, per-file role (workbook / register / drawing / pdf / memo / script), sheet names + normalized columns (`_hc_parse_sheets`, `_hc_extract_columns`), "one row per …" rule (`_hc_row_rule`), sheet count ("nine worksheets"), script runtime (`run headless in 300 s`), `sys.argv[1]` + default output, `pkg==ver` deps. `validate_contract(spec, snap)` runs in the container snapshot. | `C_MISSING_ARCHIVE`, `C_BAD_ARCHIVE`, `C_MISSING_FILE`, `C_BAD_FILE`, `C_EMPTY_FILE`, `C_SHEET_COUNT`, `C_MISSING_SHEET`, `C_MISSING_COLUMN`, `C_EMPTY_SHEET`, `C_BAD_PDF`, `C_BAD_DXF`, `C_EMPTY_MEMO`, `C_TOO_SMALL` |
| **M4** register precision-first (hard-check) | `HC_REGISTER_PY` reads `constraint_register.xlsx` from the archive (or loose), walks the project corpus (pdf/docx/xlsx/md/txt/csv/json/dxf/ifc…, skip `output/`, `templates/`, hidden dirs, state dir), flags superseded docs (path or head text), resolves each row's `document` (filename / doc id inside text / token coverage), normalizes the `clause` like the wind grader (`_norm_clause`), checks the clause occurs in the doc, checks every number in `value`/`requirement` is within ±2 % of a number printed in that doc (also ×100, ÷100). `_hc_register_defects(out, floor)` is the gate. Floor = the instruction's own "precision … below X" (wind: 0.60), else `HC_REGISTER_PRECISION_FLOOR=0.60`. | `R_EMPTY`, `R_PRECISION` (est. precision < floor → whole-table-void warning), `R_SUSPECT` (wrong ≥ max(2, 10 %)), `R_FORMAT` (>3 clauses / >8 numbers), `R_UNREADABLE` |
| **M5** truth alignment | `validate_truth(spec, snap, ctx)` on the probe snapshot: placeholder density (`T_PLACEHOLDER` ≥30 %), scenario count vs "twelve wind scenarios" (`T_SCEN_COUNT`), cartesian "one row per A per B …" grid from the rule's columns (`_hc_rule_columns`: exact header → exact synonym → prefix/suffix; `T_GRID_INCOMPLETE` / `T_GRID_DUPE`), magnitudes sign (`T_SIGN`, skipped for delta/offset/elev/slope/dx/dy/…), `*_frac` ∈ [0,1] (`T_FRAC`), cross-sheet key coverage against the catalogue sheet with `n_rows == n_distinct` (`T_REF`), id grounding against the corpus (`T_STALE_IDS` only when a key col's values appear only in superseded docs: `sup>0 and gov==0`). `ctx.magnitudes` from "as **magnitudes**", `id_stats` from `HC_CORPUS_PY`. | `T_PLACEHOLDER`, `T_SCEN_COUNT`, `T_GRID_INCOMPLETE`, `T_GRID_DUPE`, `T_SIGN`, `T_FRAC`, `T_REF`, `T_STALE_IDS` |
| **M3** conflict register & disposition discipline | `conflict_discipline_check(text, ledger_items)`: for every ledger item with `kind=="conflict"`: both values + governing source word (`CF_NO_GOVERNING` / `CF_NO_CONFLICT`); `kind=="disposition"`: verdict (`DP_NO_DECISION`), clause basis (`DP_NO_BASIS`), "what would change this conclusion" (`DP_NO_CHANGE`). Text = `collect_audit_text()` (memo + `direct_answers.md`), fallback `session.final_message`. `M3_CONTRACT` is the generic sentence for prompts. Fires only when the ledger has conflict/disposition items. | `CF_NO_GOVERNING`, `CF_NO_CONFLICT`, `DP_NO_DECISION`, `DP_NO_BASIS`, `DP_NO_CHANGE` |
| **M7** budget & convergence gate | `hc_budget_reason()` = 90 min elapsed (`agent_timeout_sec` − `time_left()`, `HC_BUDGET_MINUTES=90`) or `cum_prompt_tokens ≥ 2.5M` (`HC_BUDGET_PROMPT_TOKENS`) or `verify_fails ≥ 2` (two verifier FAILs). `enter_convergence()` appends `HC_CONVERGE_NOTICE` once ("stop new analysis; patch existing deliverables only"), `v4_gate()` skips the auditor in convergence mode, tool rounds count `conv_rounds` and finish at `HC_CONVERGE_MAX_ROUNDS=30`. `record()` / `report_aux()` accumulate `cum_prompt_tokens` / `cum_completion_tokens`. | `v4 hc: convergence ON (reason)` in the session log; `[conv] ON` in `state_line()` |

Round controller (`hc_gate()`): runs after `v4_gate()` and before the v3.8
verifier (`run()`: `bits |= BIT_DELIVERABLE` → `v4_gate()` → `hc_gate()` →
verifier). Checks are always run in the order **M6 → M4 → M5 → M3** and the
defects concatenated (≤ `HC_MAX_DEFECTS=8`); an exception in any stage is
logged and never blocks the others. `0 defects` → `hc_pass = True`,
`bits |= BIT_HC`, `v4 hc: PASS`. With defects and `hc_round < HC_ROUNDS`:
`hc_round += 1`, append `hc_fix_prompt(defects, round, total)` (numbered
`[harness hard-check] round r/N …`) + `state_line()` as a user message, return
`"bounce"`. After `HC_ROUNDS` bounces the next gate call logs the residual
defects and returns `"pass"` (verifier takes over). The probe is re-run on
every gate call (fresh snapshot after a bounce); the corpus scan is cached.

## State files (in `STATE_DIR` = `PLE_STATE_DIR`, default `/tmp/ple`; never deliverables)

`hc_probe.py`, `hc_corpus.py`, `hc_register.py` (helper scripts, rewritten
each call), `hc_probe.py.out.json`, `hc_register.py.out.json`,
`contract.json` (parsed contract + M6 defects), `register_check.json` (M4
verdict: rows / verified / wrong / precision_est / by_reason / suspects),
`truth_check.json` (M5 defects + ctx), `hc_corpus.json` (docs flags +
id_stats), `hardchecks.json` (round, pass, convergence, conv_rounds,
verify_fails, cum tokens, last defects/codes, event log).

## Kill switches

* `HARDCHECK_ENABLED=0` or `HC_ROUNDS=0` → layer inert (no probe, no bounce,
  no convergence; `state_line()` unchanged). Independent of
  `LEDGER_ENABLED` / `AUDIT_ROUNDS`: `LEDGER_ENABLED=0 HARDCHECK_ENABLED=1`
  runs hard checks without the rubric layer (the `hc_smoke.py` configuration).
* Tunables: `HC_ROUNDS=2`, `HC_MIN_SECONDS=240` (skip when less time left),
  `HC_BUDGET_MINUTES=90`, `HC_BUDGET_PROMPT_TOKENS=2500000`,
  `HC_CONVERGE_MAX_ROUNDS=30`, `HC_REGISTER_PRECISION_FLOOR=0.60`,
  `HC_PROBE_TIMEOUT=120`, `HC_CORPUS_TIMEOUT=180`, `HC_SCRIPT_TIMEOUT=240`,
  `HC_DOC_MAX_FILES=400`, `HC_DOC_MAX_BYTES=6 MiB`.

## Contract-parser coverage on the 29 dev instructions

Reads a contract for 10 tasks: `wind-diaphragm-shear` (5 files, 9-sheet
workbook), `roof-deck-design` (4 files, 6-sheet workbook, 4-column register),
`seismic-diaphragm-shear` (4 files), `foundation-strategy` (6 files),
`heat-rejection-life-cycle-cost` (3 files), `lv-cable-sizing` (4 files),
`data-hall-mep-routing` (`solution.py`: 300 s, `sys.argv[1]`, default
`output/model.ifc`, `ifcopenshell==0.8.4`); `cooling-water-flush-plan`,
`division-26-specifications`, `eor-review-corrections` yield the archive name
only. The other 19 (rubric-style memos, no deliverable heading) yield an empty
contract → M6/M5 are skipped for them, M3 still applies via the ledger.

Dry run against the real Stage-2 wind artifact
(`stage2_dl/merged_all/wind-diaphragm-shear/.../submission.zip`): M6 clean
(all 5 files, 9 sheets, headers); M5 `T_REF` only — `Chords` covers 4 of the
8 `chord_id` values (CH05–CH08 missing from the 48 rows; expected 96); M4
correctly refuses the 93-row register when no corpus is present (all `nodoc`
→ precision 0).

## Tests

```
cd ple-harness
python tests/test_v4_hardchecks.py     # 8 groups, all pass
python tests/hc_smoke.py               # hc_smoke: OK (6 model calls)
python tests/test_v4_rubric.py         # all v4 rubric tests passed
python tests/v4_smoke.py               # v4_smoke: OK
python tests/test_harness_v3.py …      # ALL TESTS PASSED
python tests/stage2_smoke.py           # OK
python tests/ctx400_smoke.py / deliverable_fallback_smoke.py / llama400_smoke.py  # OK
```
`kit validate` on the repo: `ok … google-cloud/gemma-4-26b` (no manifest change).

## Known limits

* M4/M5 are deterministic approximations of the task graders; they are
  precision-first on purpose (a bounce asks the worker to trim unverifiable
  register rows or fill missing grid cells; it never edits files itself).
* `T_STALE_IDS` only fires when a key column's values appear **only** in
  superseded documents; when the corpus has no document text at all the
  corpus scan returns zero counts and no stale-id defect is raised.
* The register verifier resolves `document` by file name / doc id in text /
  token coverage; a register row that cites a sub-document not present as a
  file can be reported `nodoc` (conservative: row is listed as suspect).
* The M5 grid check needs the "one row per …" rule to name columns found in
  the sheet headers; sheets without such a rule (or with a rule naming no
  header) are not grid-checked.

## Addendum 2026-12-19: run D 50496556187 (wind-diaphragm-shear) fixes

Diagnosis of `M4 precision_est=0.2778` vs grader `precision=0.8095`
(20 of 26 "wrong" rows were false charges):

* **`resolve_doc` tiered scoring + revision penalty + superseded tie-break.**
  The old score let a fuzzy token match (`7/8 tokens` -> `87+70=157`) beat an
  exact file-key containment (`60+len(k)` -> `105`), so citing
  `EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev2` resolved to
  `..._Rev0_SUPERSEDED.pdf` (Rev2 = 105 < Rev0 7/8 tokens = 157). Exact key
  match is now `1000+len(k)`, alnum containment `500+len(nc)`, token overlap
  unchanged (<=~200). A citation that names a revision (`rev 2`, `Rev2`,
  `revision_2`) zeroes candidates whose filename revision differs. Equal
  scores prefer the non-superseded document. `docs[]` now carries `"rev"`
  (from `doc_flags`, whose rev regex now accepts `_` after the digit:
  `rev0_superseded` -> `0`).
* **`doc_flags` text status is sentence-scoped.** A bare `superseded` in the
  first 1800 chars flagged live documents: TS-2026-02 ("That value is
  superseded."), the AHJ letter ("4. Superseded correspondence / This letter
  supersedes …") and T-204 (a transmittal listing old issues) were all
  `superseded=True` and every register row citing them was charged wrong.
  The text rule now recognises only explicit status statements: "this
  document/revision/... is|was|has been superseded|obsolete|void|cancelled",
  "superseded|obsolete by revision|rev.|drawing|document|issue|the 20xx",
  "status: superseded|...", and `not for construction|do not use|record only`.
  Path rules (archive/…, *_SUPERSEDED*) are unchanged.
* Residual (kept deliberately): `numbers_in` does not strip thousands
  separators ("$310,000" -> 310, 0 -> `badnum`); the task grader's own
  `_numbers` behaves the same way ("a number contradicts"), so the harness is
  not loosened there. In wind's run D the remaining 5 wrong rows after the
  fix are 4 real grader-wrong rows (13, 21, 22, 35) plus row 14 (`badnum`
  vs grader neutral); expected `precision_est` ~0.86 >= floor 0.60.
* **W1 (`hc_gate(force=...)`, convergence never bounces, `wrap_up_gates`).**
  `hc_gate` takes `force=False` (ignores `hc_pass` / same-round skip, used at
  the convergence round cap). Under `convergence` a defect list is logged
  (`v4 hc: convergence mode - N defect(s) logged (no bounce): <codes>`,
  `hc_log` event `convergence_logged`), never bounced. New
  `Agent.wrap_up_gates()` runs before `finish()` at the
  `HC_CONVERGE_MAX_ROUNDS` exit: deliverable bit, `v4_gate()` (convergence
  mode: deterministic DA check logged, audit skipped), `hc_gate(force=True)`,
  and (only if env `HC_WRAPUP_VERIFY=1`, default off) a log-only verifier;
  otherwise it logs `verifier: skipped (convergence round cap; wrap-up is
  log-only)`. This closes the 0-v4-line run of data-hall-mep-routing.
* Tests: `tests/test_v4_hardchecks.py` group 4b
  (`register_resolution_rev_and_doc_flags`) + group 8 part_c still passes.
## Addendum 2026-12-20 (lead 16:42Z): hard caps turn convergence on, never deferred

* New env constants next to `HC_BUDGET_PROMPT_TOKENS`:
  `HC_HARD_PROMPT_TOKENS` (default `12_000_000`) and `HC_HARD_COST_USD`
  (default `45`; estimated cost = `cum_prompt/1e6*3 + cum_completion/1e6*15`
  USD).  Either set to `0` disables that branch.
* `Agent._hc_hard_cap_reason()` checks prompt tokens then cost and returns
  `hard cap prompt tokens N >= M` / `hard cap cost $X >= $45`.
  `_hc_budget_raw_reason()` checks it first (before the soft 2.5M prompt and
  elapsed-minutes triggers) and `hc_budget_deferred_reason()` returns `''`
  whenever a hard cap fires - so the first-audit deferral
  (`HC_BUDGET_DEFER_AUDIT`) never holds a hard cap back.
* `hc_budget_reason()` therefore returns the hard-cap reason even with
  `audit_calls == 0`; `enter_convergence()` logs
  `v4 hc: convergence ON (hard cap prompt tokens ...)` /
  `v4 hc: convergence ON (hard cap cost $... >= $45)` and no
  `budget convergence deferred` line is emitted.
* Tests: `tests/test_v4_hardchecks.py` group 8b `hard_cap_convergence`
  (defaults, prompt branch at exactly 12M, cost branch at exactly $45.00
  and just below, prompt precedence, formula, full scripted run logging
  `convergence ON (hard cap prompt tokens ...)` and hardchecks.json log).
