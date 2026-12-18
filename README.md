# lex-ple-harness

Entry for the **Physical-Engineering's Last Exam (PLE)** agent-harness competition.

- `serve.py`, `taskbridge.py` — the WebSocket harness server (starter: `minimal` sample, Apache-2.0).
- `submission.yaml` — entry manifest.
- `tests/test_harness_v3.py` — unit + scripted-loop tests for the harness additions.
- `.github/workflows/` — CI that runs `uv run python -m kit check` and the dev-set evaluation inside GitHub Actions (Docker-enabled runners).
- `artifacts/` — dev-set outputs produced by `eval/run.py` (committed on submission).

Licensed under the Apache License 2.0 (see `LICENSE`).

## What this harness adds over the minimal sample

| Layer | Mechanism | Env knob (default) |
|---|---|---|
| Deliverable gate | A final answer is rejected until a usable deliverable exists (zip opens, non-empty); feedback includes the container-side state. | `DELIVERABLE_GATE_ATTEMPTS` (2) |
| Output contract | When the instruction has a "Where to put your answer" section naming a relative `output/` directory, the harness resolves it against the session workdir (`/app/files/output`, not `/app/output`), adds it to the deliverable paths, treats a directory holding at least one non-empty file as usable, and the gate message names the absolute path. The worker prompt spells out that relative paths are relative to the workspace. | always on |
| Deliverable nudge | At tool rounds 8/20/40/80, if no deliverable exists yet, a short reminder is appended to the newest tool result. | `DELIVERABLE_NUDGE_AT` (`8,20,40,80`) |
| Verifier self-check | Before a final answer is accepted, an independent read-only verifier (tools: `bash`, `read_file` only) inspects the task and deliverable and returns `{"verdict": "PASS", "checked": [...], "recomputed": [...]}` or `{"verdict": "FAIL", "issues": [...]}`. FAIL is fed back as a numbered defect list and the worker keeps going; up to 2 rounds. A PASS with no inspection command is re-asked once (`VERIFY_INSPECT_FIRST`), and a PASS with no independently recomputed number is re-asked once (`VERIFY_NO_RECOMPUTE`): the verifier must redo the key arithmetic from the raw inputs with python3 and list each recomputation. | `VERIFY_ROUNDS` (2), `VERIFY_MAX_STEPS` (20), `VERIFY_MIN_SECONDS` (600), `VERIFY_BUDGET_SEC` (600), `VERIFY_REQUIRE_RECOMPUTE` (1) |
| Collapse guard | When compaction replaces old turns with model-written notes, file paths/deliverables from the removed turns that the notes dropped are re-injected as a deterministic `[collapse guard]` block — the summary cannot silently lose the external record. | always on |
| Bit ledger | External state bits (`deliverable`, `verified`, `compacted`, `gate_rejected`, `nudged`) kept outside the token context and echoed as `[state]` in harness-injected messages, so progress survives compaction. | always on |

The verifier self-check and the time-share pattern are adapted from the official
`plan-verify` sample; the collapse guard and bit ledger borrow the "external
state register" idea from our BitRule/BitFlow work (bits + rules, no token
footprint).

## Tests

```
uv venv .venv && uv pip install -p .venv/bin/python -r requirements.txt
.venv/bin/python tests/test_harness_v3.py
```

The scripted-loop test drives `Agent.run()` end to end with a fake model:
gate rejects a premature final answer, the verifier FAILs the first deliverable
and PASSes the second, and the deliverable ends up on disk.