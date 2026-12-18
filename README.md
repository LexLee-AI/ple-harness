# lex-ple-harness

Entry for the **Physical-Engineering's Last Exam (PLE)** agent-harness competition.

- `serve.py`, `taskbridge.py` — the WebSocket harness server (starter: `minimal` sample, Apache-2.0).
- `submission.yaml` — entry manifest.
- `tests/test_harness_v3.py`, `tests/test_review_fixes.py`, `tests/test_stage2_env.py`, `tests/stage2_smoke.py` — offline tests (unit, scripted loop, env contract + startup, end-to-end smoke against a fake gateway and a fake evaluator).
- `.github/workflows/ple-kit.yml` — GitHub Actions: offline `kit validate` / `kit artifacts` / unit tests by default; online `kit check` / `eval` only through the kit's own `google-cloud` proxy contract (repository secrets `MODEL_PROXY_URL` + `MODEL_PROXY_KEY`, plus `JUDGE_BASE_URL` / `JUDGE_MODEL` / `JUDGE_API_KEY` for `eval`). No third-party model endpoint and no in-job proxy is configured.
- `artifacts/` — dev-set outputs produced by `eval/run.py` (committed on submission).

Licensed under the Apache License 2.0 (see `LICENSE`).

## Stage 2 evaluation contract

Stage 2 injects every model setting and blocks custom keys, external model servers and web search. `serve.py` reads only what the evaluator injects (docs/models.md, "What your server receives"):

| Variable | Value |
|---|---|
| `MODEL_NAME` | model id, e.g. `gemini-4-neon` for `google-cloud/gemini-4-neon` |
| `MODEL_BASE_URL` / `OPENAI_BASE_URL` | the evaluator gateway URL (`.../v1`); `MODEL_BASE_URL` wins, `OPENAI_BASE_URL` is the fallback |
| `MODEL_API_KEY` / `OPENAI_API_KEY` | the entry's key (same value in both); `MODEL_API_KEY` wins, `OPENAI_API_KEY` is the fallback |

No endpoint, key or key file is hard-coded; `MODEL_API` (the `model_api` string) is not used by the harness. `serve.py` binds `0.0.0.0:$PORT` through `taskbridge.py` (measured ~1.5 s here), writes nothing inside `/opt/harness` (read-only in the serve container), and installs only `openai` + `websockets` from `requirements.txt`.

`submission.yaml` declares `google-cloud/gemini-4-neon` and sets `MAX_OUTPUT_TOKENS=65536`, `COMPACT_AT_TOKENS=200000`, `REASONING_EFFORT=high` for it: Gemini 4's maximum output is 65,536 tokens with thinking counted inside them, so the default 32,000 cap can be eaten by thinking, and `high` is Gemini 4's effective maximum thinking level (the gateway default; `max` maps to `high`). The model was chosen from the public leaderboard of the 56 hidden test tasks (ple-bench.com, 2026-12-18): gemini-4-neon 0.507, claude-opus-5-5 0.483, gemini-4-carbon 0.468, gemini-4-argon 0.406, gemini-4-hydrogen 0.401, gemini-3.8-flash 0.275.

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
.venv/bin/python tests/test_review_fixes.py
.venv/bin/python tests/test_stage2_env.py      # env contract + 0.0.0.0:$PORT startup
.venv/bin/python tests/stage2_smoke.py         # fake gateway + fake evaluator, end to end
```

The scripted-loop test drives `Agent.run()` end to end with a fake model:
gate rejects a premature final answer, the verifier FAILs the first deliverable
and PASSes the second, and the deliverable ends up on disk.

`stage2_smoke.py` starts `serve.py` with only evaluator-style variables
(`MODEL_NAME`, `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `PORT` + the submission env
values), connects a fake evaluator over WebSocket, and plays a scripted model
through a local SSE gateway: `write_file` → final answer → gate → verifier
inspection → PASS verdict → `done`. Nothing leaves 127.0.0.1.