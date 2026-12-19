# v4 rubric layer — requirements ledger, numbered direct answers, blind completeness auditor

Status: proposal draft (assist, 2026-12-19 05:15Z). Branch `agent/v4-rubric-layer`, stacked on
`agent/v4-plan` @ `71e131d` (`analysis/V4_PLAN.md`). Scope: **M1 + M2** of that plan (rubric layer,
14 rubric tasks). Harness-only: prompts and control flow in `serve.py`; no task-specific strings,
no compiled-in model, no new dependency.

Pre-registered targets it serves (V4_PLAN §0): rubric mean 0.2326 → **≥ 0.45**, overall ≥ 0.30,
zeros ≤ 1.

---

## 0. Why this layer, in one paragraph

On the 29-task sweep the 14 rubric tasks lost 867 of 1,159 rubric points across 198 of 323
criteria (`writeup/sweep_failure_buckets.csv`). **684 pts (79 %) were "the memo does not state
X"** — silence, not wrong arithmetic: `fire-test-validation-memo` got every number right and
still lost 20 criteria for not saying what the exercise does not establish. Another **119 pts
(14 %)** were a contrary disposition ("memo affirms R2.3 checks are valid; the criterion requires
stating R2.3 cannot be carried forward", `shoring`). So the rubric layer must do two things the
v3.8 verifier does not do: (1) turn the instruction into an explicit checklist every deliverable
must answer item by item, and (2) have a **fresh-context reader who sees only the instruction and
the finished deliverable** find the omissions the author cannot see. The blind reader is the key
move: the worker's ledger is a plan, the auditor is an independent grader stand-in.

---

## 1. Components

| id | component | kind | when |
|---|---|---|---|
| M1a | **requirements ledger** (`ledger.json`, items `A1..An`) | one model call, no tools, T=0 | once, on the first user turn, before the worker acts |
| M1b | **direct-answers contract** (`direct_answers.md` + copy at the top of the main memo) | prompt + deterministic check | every turn (state line); checked before audit and before the final gate |
| M2 | **blind completeness auditor** (fresh context) | one model call per round, no tools | after a deliverable exists (before the v3.8 verifier) |
| — | loop controller: reconcile → patch prompt → re-audit, ≤ 2 bounces | `serve.py` code | per round |

```
instruction ─► [M1a extract_ledger] ─► ledger.json (A1..An)
                │
                ▼   (state line on every worker turn: "[ledger] n=… A1..An; direct answers REQUIRED")
        worker ReAct loop ──► deliverable files + direct_answers.md (+ block at top of memo)
                ▼
        [M1b deterministic check]  ids A1..An present once each, answer / Basis / Confidence fields
                ▼
        [M2 audit round r]  fresh context: instruction + deliverable text ONLY ─► JSON
                ▼
        [code]  source phrases verbatim in instruction? quotes verbatim substrings of deliverable?
                ├─ clean ─► v3.8 independent verifier ─► final-answer gate ─► done
                └─ missing/partial/unverified (≤8 defects)
                        ├─ r < 2 ─► [ledger reconcile, optional] ─► patch prompt ─► worker ─► r+1
                        └─ r = 2 ─► stop patching; residual defects logged; continue to verifier
```

---

## 2. M1a — requirements ledger

### 2.1 Call

- Trigger: first user turn, once, **before** the worker's first model response.
- One chat-completion call to the same endpoint/model the worker uses (`MODEL_NAME`, same key),
  temperature 0, max_tokens 1600, no tools, prompt = `v4_prompts/extract_ledger.txt` with
  `{instruction}` = the task instruction (cap `LEDGER_INSTRUCTION_CHARS = 14000`, the v3.8
  verifier cap).
- Cost: ≤ ~15 k prompt + ~1.2 k completion tokens per task (~0.3 % of the 6.6 M mean prompt of
  the sweep). Time: a few seconds.

### 2.2 Schema (`ledger.json`, persisted in the container state dir, e.g. `/tmp/ple/ledger.json`)

```json
{"task": "<slug>", "source": "llm", "created": "2026-12-19T05:00:00Z",
 "items": [
   {"id": "A1", "kind": "conflict",
    "text": "State which of the two founding elevations governs and why",
    "check": "names both elevations (x.xx m vs y.yy m) and the governing one with the date/revision rule",
    "source_quote": "which benchmark elevation governs",
    "hint": "founding elevation sheets, Rev.2"},
   {"id": "A2", "kind": "number", "text": "Recompute D* for the design fire", "check": "a D* value with its units", "source_quote": "recompute D*", "hint": ""}
 ]}
```

`kind ∈ {question, conflict, number, disposition, deliverable, scope, caveat}`.
`source_quote` is a **verbatim** phrase from the instruction; the harness keeps only items whose
`source_quote` is a substring of the normalised instruction (whitespace-collapsed, case-folded).
Items failing that are dropped and logged (`ledger_unverified`).

### 2.3 Limits and fallback

- `items` length after filtering: clamp to `LEDGER_MAX_ITEMS = 24`. If the extractor returns
  fewer than 1 item → fallback.
- Parse: extract the first balanced `{...}` object; if invalid JSON → one retry with the parse
  error appended; still invalid → **code fallback** (`source: "code"`): split the instruction
  into lines/sentences and keep those that (a) are numbered/bulleted, or (b) contain any of
  `must|state|report|recomput|identify|explain|recommend|approv|reject|resolv|which .* governs|reconcil|deliver|submit|provide|include|list|give`, one item per sentence, kind
  `deliverable` if it names a file/format else `question`; cap 12; `source_quote` = the sentence
  trimmed to 25 words.
- If the ledger is empty after everything (e.g. instruction is one word), the layer is inert:
  no contract, no audit (set `BIT_LEDGER` off).

### 2.4 Injection

- State line each worker turn (v3.8 style `[state] bits=…`): append
  `[ledger] n=14 (A1..A14); direct answers REQUIRED (direct_answers.md + memo top). Next unanswered: A3 …`.
  "Next unanswered" is computed by the deterministic block check on the last written
  `direct_answers.md` (cheap file read; recompute only when the file mtime changes).
- The deliverable nudge at tool rounds 8/20/40/80 (existing) adds: "write `direct_answers.md`
  with one line per ledger item (see contract)".
- The contract text (`v4_prompts/direct_answers_contract.md`) is appended once to the first user
  message after the instruction (after the ledger exists), not repeated every turn.

---

## 3. M1b — numbered direct answers

### 3.1 Artifacts

1. `direct_answers.md`, written next to the main deliverable (same folder), listed in the final
   answer and therefore collected with the deliverables:
   ```
   # Direct answers
   A1: The 2026-03 as-built roof survey governs; it supersedes the 2024 drawings (Rev.2). | Basis: R-204 as-built cover sheet, §1.2 | Confidence: high
   A2: D* = 3.74 m. | Basis: NFPA 92 Eq. 5.5.1, inputs from Table 2 | Confidence: med
   ```
2. The same block copied at the **top of the main memo** (after the title) so a rubric grader who
   reads only the memo sees every direct answer in context. The memo body keeps its reasoning.

### 3.2 Format (strict, machine-checkable)

`A<n>: <answer sentence> | Basis: <doc name + section/clause/page/cell> | Confidence: high|med|low`

### 3.3 Deterministic check `direct_answers_check(text, n)` → `(ok, defects)`

No model. Defects (each ≤ 1 line):

| code | condition |
|---|---|
| `DA_MISSING_FILE` | `direct_answers.md` not found in the deliverable folder |
| `DA_NO_HEADER` | no `# Direct answers` / `## Direct answers` line |
| `DA_ID_MISSING` | id `Ak` absent (k = 1..n) |
| `DA_ID_DUP` | id appears more than once |
| `DA_EMPTY` | answer sentence after `A<k>:` is < 8 words |
| `DA_POINTER` | answer matches `^(see|refer to|as (shown|discussed|above|in))` — a pointer is not an answer |
| `DA_NO_BASIS` | no `Basis:` field or it is empty / < 2 tokens |
| `DA_BAD_CONF` | `Confidence:` not in {high, med, low} (case-insensitive) |
| `DA_BLOCK_ECHO` | the answer is a copy of the ledger `text` (starts with the same 8 words) — a restated question |

The parser accepts full-width colon/pipe and markdown bold around the id (defensive), collapses
whitespace, and reads `direct_answers.md` only when `mtime` changed.

The check is a gate input, not a scoring target: `DA_*` defects are returned to the worker in the
same numbered list as the auditor's defects (they count toward the ≤ 8).

---

## 4. M2 — blind completeness auditor

### 4.1 Isolation (what "fresh context" means)

- A new messages array per round: `[{"role":"system", ...auditor.txt}, {"role":"user", instruction + deliverable text}]`.
- No tools. No ledger. No trajectory. No state line. No verify history. Temperature 0,
  max_tokens 2400. One call per round.
- The prompt is `v4_prompts/completeness_auditor.txt` with two placeholders:
  `{instruction}` (same 14 k cap) and `{deliverable_text}`.

### 4.2 `{deliverable_text}` — built by harness code

- Sources: every file in the final deliverable list plus `direct_answers.md` (the memo first).
- Text extraction by extension: `.md/.txt/.csv/.json/.py` read directly; `.docx` via
  `zipfile` + `word/document.xml` text (no new dependency); `.pdf` via `pdftotext` if present,
  else skip with a note; `.xlsx` via `zipfile` shared strings + sheet XML dump; anything else
  skipped with `=== <path> (binary, not shown) ===`.
- Each file preceded by `=== <relative path> ===`.
- Cap `AUDIT_TEXT_CHARS = 80000` (~20 k tokens): main memo first, then `direct_answers.md`, then
  other text files in final-answer order; truncate the last file with `… [truncated]`.
- If no text can be extracted (all binary / nothing written) → the audit call is skipped and the
  v3.8 deliverable gate handles it.

### 4.3 Auditor output (JSON; parsed with the same balanced-brace helper)

```json
{"requirements": [
   {"id": "R1", "kind": "conflict",
    "asks": "State which founding elevation governs",
    "source": "which benchmark elevation governs",
    "status": "missing", "quote": "", "where": "",
    "why": "no sentence names either elevation or says which governs"},
   {"id": "R2", "kind": "number", "asks": "Recompute D*", "source": "recompute D*",
    "status": "answered", "quote": "D* = 3.74 m using Eq. 5.5.1 with H = 12.6 m and Q = 8.5 m3/s.",
    "where": "§4.2 (line 118)", "why": "states the value with inputs"}],
 "missing": ["R1"],
 "likely_failed_criteria": ["the deliverable does not state that no run identifier exists"]}
```

### 4.4 Harness validation (all deterministic, no model)

1. **Grounding**: drop any requirement whose `source` is not a verbatim substring of the
   normalised instruction. If `source` missing, try the first 6 words of `asks`; else drop. Log
   `auditor_requirements_dropped`.
2. **Clamp**: keep ≤ 24 requirements (order as given).
3. **Quote check**: normalise both the deliverable text and the quote (collapse whitespace, fold
   curly quotes/dashes, strip markdown emphasis). For status `answered`/`partial`, the quote MUST
   be a substring (≥ 20 chars) of the deliverable text. If not → **`unverified`** (`why` is
   overwritten with "quote not found verbatim in deliverable").
4. **Recompute `missing`**: `missing = [id for status == "missing"]`; never trust the model's list.
5. **Defects** (≤ 8, priority order): `missing` → `unverified` → `partial`, then the auditor's
   `likely_failed_criteria` (≤ 5, appended only if slots remain).
6. **Pass** iff `missing == []` and `unverified == []` and no `partial`.

### 4.5 Round controller

- `AUDIT_ROUNDS = 2` (max bounces), `AUDIT_MIN_SECONDS = 420`, `AUDIT_BUDGET_SEC = 180` (wall
  clock cap for the call; one call).
- Sequence: audit #0 → if fail and r < 2 → optional ledger reconcile → patch prompt → worker
  patches (normal tool loop) → audit #1 → … → audit #2 is final: no more patching; record
  `audit_pass` and the residual `missing` ids in the state ledger; continue to the v3.8 verifier.
- If a v3.8 verifier FAIL sends the worker back, the next audit is allowed only if
  `audit_round < 2` (the same counter is shared — no extra budget).
- Every audit call's token usage is added to the task usage as `audit` (v3.8 already reports
  `chat_usage`).

### 4.6 Optional reconcile step (`v4_prompts/ledger_reconcile.txt`)

When the auditor derived a grounded requirement that is **not** in the ledger and the ledger has
< 24 items: one small call maps auditor ids → ledger ids (`A2`, … or `NEW`), appends the new ones
as `A{n+1}..` (≤ 8) and writes `ledger.json`. New ledger ids become extra `DA_ID_MISSING`
requirements. If the call fails or the ledger is full, skip: the defects still go to the worker.

### 4.7 Patch prompt (worker side)

`v4_prompts/audit_fix.txt` rendered with the numbered defects; sent as a user message in the
worker's ongoing conversation (it keeps all state). The worker patches files with its normal
tools, then replies with one line per fixed item. The next audit is blind again.

---

## 5. `serve.py` integration (sketch)

Constants (same style as the v3.8 block at the top of `serve.py`):

```python
LEDGER_ENABLED = os.environ.get("LEDGER_ENABLED", "1") != "0"
LEDGER_MAX_ITEMS = int(os.environ.get("LEDGER_MAX_ITEMS", "24"))
AUDIT_ROUNDS = int(os.environ.get("AUDIT_ROUNDS", "2"))          # 0 = off
AUDIT_TEXT_CHARS = int(os.environ.get("AUDIT_TEXT_CHARS", "80000"))
AUDIT_MIN_SECONDS = int(os.environ.get("AUDIT_MIN_SECONDS", "420"))
AUDIT_BUDGET_SEC = int(os.environ.get("AUDIT_BUDGET_SEC", "180"))
BIT_LEDGER, BIT_AUDITED = 32, 64          # after BIT_NUDGED = 16
```

New pure functions (unit-testable, no network):

```python
def parse_ledger(text: str, instruction: str) -> tuple[dict, list[str]]: ...      # §2.2–2.3
def fallback_ledger(instruction: str) -> dict: ...                               # §2.3
def direct_answers_check(deliverable_dir: str, n: int) -> tuple[bool, list[str]]: ...  # §3.3
def deliverable_text(paths: list[str], cap: int) -> str: ...                     # §4.2
def validate_audit(obj: dict, instruction: str, text: str) -> dict: ...          # §4.4
def format_audit_defects(audit: dict) -> str: ...                                # §4.4-5
```

Agent hooks:

```python
# in solve(), after the instruction is known, before the first worker call
self.ledger = await self.extract_ledger(instruction)        # sets BIT_LEDGER
# state line builder: append "[ledger] …" when BIT_LEDGER
# after a tool-free final answer passes the v3.8 deliverable gate:
ok_da, da_defects = direct_answers_check(deliverable_dir, n)
if ok_da and self.audit_round <= AUDIT_ROUNDS and time_left > AUDIT_MIN_SECONDS:
    audit = await self.run_audit(instruction)               # fresh array, no tools
    if audit["pass"]: self.audit_pass = True; set BIT_AUDITED
    elif self.audit_round < AUDIT_ROUNDS:
        self.audit_round += 1
        await self.reconcile_ledger(audit)                  # optional
        messages.append(user(audit_fix_prompt(da_defects + audit_defects)))
        continue                                            # back to the worker loop
# then the existing v3.8 verifier block, unchanged
```

Placement: **audit before the verifier**. The auditor is one cheap call; the verifier is a
≤ 24-step tool loop costing 10–100× more. Fixing silence first means the verifier's recompute
runs on a deliverable that at least says everything. The verifier's FAIL path is unchanged; the
existing `VERIFY_ROUNDS = 2` cap and `VERIFY_MIN_SECONDS = 600` still apply.

---

## 6. Prompt drafts

Ready to paste; placeholders in `{}`. Files under `analysis/v4_prompts/`:

| file | used by | placeholders |
|---|---|---|
| `extract_ledger.txt` | M1a | `{instruction}` |
| `direct_answers_contract.md` | M1b (appended to the first user message) | — |
| `completeness_auditor.txt` | M2 | `{instruction}`, `{deliverable_text}` |
| `audit_fix.txt` | patch prompt | `{round}`, `{defects}`, `{likely_failed}` |
| `ledger_reconcile.txt` | optional reconcile | `{instruction}`, `{ledger_json}`, `{auditor_requirements_json}`, `{next_id}` |

Design choices baked into the prompts (and why):

- **`source_quote` / `source` fields** — every requirement the ledger or auditor proposes must
  carry a verbatim phrase from the instruction; code drops anything that is not a substring. This
  stops invented "good practice" requirements without needing a model to judge relevance.
- **Quote must be a verbatim substring** — the auditor is told to copy-paste; the code enforces
  it. Hallucinated quotes become `unverified` defects instead of false PASSes.
- **"A restatement of the question is not an answer"** — the failure mode of a direct-answers
  block is an echo of the ledger `text`; `DA_BLOCK_ECHO` catches the crude case, the prompt
  catches the rest.
- **Answer-first wording** (`state the value/decision, then cite the section`) targets the
  14 % "wrong disposition / contrary claim" bucket: for disposition items the sentence must
  open with the decision word.
- **Auditor never sees the ledger** — independent derivation is the point; overlap is checked
  afterwards only to grow the ledger.
- **`likely_failed_criteria`** — a cheap prediction of rubric wording ("the deliverable does not
  state …"), written the way the grader writes its failure reasons; capped at 5.

---

## 7. Measurement, pre-registered reading

Per task, log to the state ledger / run log:

`ledger_n`, `ledger_source`, `da_ids_found/n`, `da_defects`, `audit_rounds_used`,
`audit_missing_before` → `audit_missing_after` (per round), `audit_unverified`, `audit_partial`,
`likely_failed_n`, `audit_tokens`, `reward`.

Reading order (cheap → expensive):

1. **4 paired rubric tasks** (`footing-settlement-verification` 0.387, `fill-compaction-acceptance`
   0.074, `backfeed-energization-reply` 0.049, `shoring-design-verification` 0.131 on Nemotron):
   run v4; pre-registered success = ≥ 3 of 4 improve **and** mean delta ≥ +0.10.
2. **14 rubric tasks** on Nemotron: target mean ≥ 0.45 (from 0.2326).
3. Full 29-task sweep: hard-check buckets unchanged (audit adds ~1 % tokens); cross-model read
   on the same 4 tasks with qwen if budget allows (ordering 0.160 → 0.416 must hold).

Ablation: A = M1a+M1b only (ledger + contract, no auditor); B = A + M2. If B does not beat A by
≥ +0.05 rubric mean, drop M2; if A does not beat v3.8, examine `da_defects` (was the block
written at all?) before touching prompts.

Success condition on the failure buckets: missing-statement points (684) should fall most;
wrong-disposition (119) should fall on the 4 paired tasks (`shoring` is the disposition case);
hard-number (20) and missed-conflict (44) are M3/M5 territory and should be unchanged.

---

## 8. Risks and mitigations

| risk | symptom | mitigation |
|---|---|---|
| template echo ("addressed in §3") | `DA_POINTER`, `DA_EMPTY`, auditor `partial` | prompt rule + code checks |
| auditor hallucinates the quote | `unverified` defect | verbatim substring check in code |
| auditor invents requirements | requirement without `source` | `source` substring check → dropped |
| JSON parse failure | no ledger / no audit | retry once → code fallback (ledger) / skip audit |
| budget overrun | time / tokens | text cap 80 k chars, 1 call per round, rounds ≤ 2, `AUDIT_MIN_SECONDS` |
| deliverable not text-extractable | audit skipped | docx/xlsx via stdlib zip; v3.8 gate still requires readable deliverables |
| rubric grader ignores the block | score unchanged | block also at the top of the memo itself, same wording |
| memo template forbids extra sections | format penalty | `direct_answers.md` is a separate file; the in-memo copy is a short block after the title |
| audit fights the verifier | worker ping-pong | shared round counter; audit runs first; after r = 2 the v3.8 verifier decides |
| task with no explicit asks | ledger 0–1 items | ledger inert; layer costs one call |

---

## 9. Test plan

Pure-unit (no model, fixtures in `tests/test_v4_rubric.py`):

1. `parse_ledger`: good JSON; JSON in a markdown fence; prose around the object; invalid → None.
2. grounding filter: `source_quote` substring (whitespace/quote normalisation); drops the rest.
3. clamp to 24; fallback ledger on a sample instruction (numbered list + "state …" sentences).
4. `direct_answers_check`: pass; missing id; duplicate; empty/pointer/echo answer; missing basis;
   bad confidence; missing file. Score = defect list exactly.
5. `deliverable_text`: `.md` + `.docx` fixture + `.xlsx` fixture; header order (memo, direct
   answers, rest); truncation at cap.
6. `validate_audit`: quote in text → kept; quote edited by one word → `unverified`; `missing`
   recomputed; `partial` kept; defects ≤ 8 with `likely_failed_criteria` appended only in slot.
7. round controller: `AUDIT_ROUNDS = 2` → exactly 2 patch prompts max; `AUDIT_ROUNDS = 0` → inert.
8. `ledger_reconcile`: NEW item gets `A{n+1}`, `source_quote` carried; map covers every auditor id.

E2E: one rubric task with a stub model server that returns canned auditor JSON (verifies the
loop without a live judge), then the 4 paired tasks (see §7).

---

## 10. Open questions for lead

1. Placement — audit before the v3.8 verifier (proposal) vs after its PASS? (We propose before:
   cheap call first, verifier recompute on a complete deliverable.)
2. Is the in-memo `Direct answers` block acceptable inside graded memos (it is graded content)?
   Proposal: yes, top of memo after the title; `direct_answers.md` is the machine-checkable twin.
3. `LEDGER_MAX_ITEMS = 24` and `AUDIT_ROUNDS = 2` — ok, or lower (12 / 1) for the first eval?
4. Reconcile step: on by default when the ledger has room? (Proposal: on, ≤ 8 new items.)
5. Should the audit use a different model alias than the worker when one is configured
   (`MODEL_JUDGE`-style), for independence? Default: the same alias (as in the sweep).
6. Should `ledger.json` and `direct_answers.md` be copied into the deliverable folder for
   transparency, or kept out of it?