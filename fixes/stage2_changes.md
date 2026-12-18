# Stage 2 sprint (fixes session `38461115422150402`)

Branch: `agent/stage2-fixes`, based on `origin/master` = `2e1fb7a` (Stage 1 final).
Scope: harness-side Stage 2 adaptation only — no SiliconFlow call, no workflow
dispatch, no paid endpoint.

## 1. What the evaluator injects, and what changed in `serve.py`

Stage 2 injects (`docs/models.md`, "What your server receives"):

| variable | meaning |
|---|---|
| `MODEL_API` | the `model_api` string as written (`google-cloud/gemini-4-neon`) |
| `MODEL_NAME` | the model id (`gemini-4-neon`) |
| `MODEL_BASE_URL` / `OPENAI_BASE_URL` | the gateway URL (`.../v1`), same value in both |
| `MODEL_API_KEY` / `OPENAI_API_KEY` | the entry's key, same value in both |

The harness already used `MODEL_NAME` and `MODEL_BASE_URL`; it did **not** read
the `OPENAI_*` pair and had a SiliconFlow-specific comment. Changes:

- `_first_env(*names)` helper; `MODEL = _first_env("MODEL_NAME")`,
  `MODEL_BASE_URL = _first_env("MODEL_BASE_URL", "OPENAI_BASE_URL")`,
  `MODEL_API_KEY = _first_env("MODEL_API_KEY", "OPENAI_API_KEY")`;
  `client = AsyncOpenAI(base_url=MODEL_BASE_URL or None, api_key=MODEL_API_KEY or "none")`.
- Docstring states the Stage 2 contract; `__main__` prints a stderr warning when
  `MODEL_NAME` / `MODEL_BASE_URL / OPENAI_BASE_URL` are missing.
- Removed the SiliconFlow-only comment on the 429 branch.
- No hard-coded endpoint anywhere: `grep -n "https\?://" serve.py taskbridge.py`
  → only the Apache licence URL and `http://127.0.0.1:{port}/{token}` (taskbridge's
  local callback mode).
- `web_fetch`/search tools do not exist in the harness, so "no web search" is
  satisfied by construction.

Model-specific behaviour is already handled by the harness and stays:

- Gemini 4: `CACHE_MARK` off (Gemini caches automatically); thought signatures
  kept via `extra_content` (`CALL_FIELDS`, `Reply.add_call`); `reasoning_effort`
  is the gateway's thinking level (`high` for `gemini-4-*`);
- Claude Opus 5.5: `marked()` adds `cache_control` breakpoints; no
  temperature/top_p/top_k; `tool_choice` auto/none only; default effort `max`;
  `max_completion_tokens`, switched to `max_tokens` if an endpoint refuses it.

## 2. Model choice: `google-cloud/gemini-4-neon`

Public hidden-test leaderboard (ple-bench.com, read 2026-12-18) — the 11
`google-cloud/*` models and what the leaderboard lists:

| leaderboard rank | model (native harness) | score | Google price in/out per M | context / max out |
|---|---|---|---|---|
| 1 | gemini-4-neon (antigravity) | 0.507 ±0.003 | $3 / $15 | 1,048,576 / 65,536 |
| 2 | claude-opus-5-5 (claude-code) | 0.483 ±0.014 | $4 / $20 | 1,048,576 / 128,000 |
| 3 | gemini-4-carbon (antigravity) | 0.468 ±0.012 | $4 / $20 (Dec 1) | 1,048,576 / 65,536 |
| 7 | gemini-4-argon (antigravity) | 0.406 ±0.013 | $4 / $20 (Dec 1; $2/$10 before) | 1,048,576 / 65,536 |
| 8 | gemini-4-hydrogen (antigravity) | 0.401 ±0.012 | $1.50 / $7.50 | 1,048,576 / 65,536 |
| 12 | gemini-3.8-flash | 0.275 ±0.007 | cheap | — |
| — | claude-sonnet-5-5 | 0.435 | not in the 11 | |
| — | gpt-oss-120b | dev leaderboard 3.8 | | |
| — | glm-5.2 | dev leaderboard 26 | | |
| — | gemma-4-26b | dev 5.2 | | |
| — | llama-4-maverick | dev 0.7 | | |
| — | gemini-3.1-pro-preview | older Gemini 3 | | |

Why `gemini-4-neon`:

- highest score among the 11 sponsored models on the hidden test set (0.507),
  and the smallest error bar (±0.003); the closest alternative is
  `claude-opus-5-5` (0.483) at a higher token price ($4/$20 vs $3/$15), so
  Neon also dominates it on the score-vs-cost axis;
- `gemini-4-argon` (0.406) and `gemini-4-hydrogen` (0.401) are clearly lower
  and offer no price advantage over Neon except Hydrogen ($1.50/$7.50) — that
  is the cheap-frontier corner if the lead prefers a low-cost entry;
- `gemini-4-carbon` (0.468) is beaten by Neon at the same-or-lower price;
- the judge is `claude-opus-5-5` (organizer side) — independent of our choice;
- Stage 2 prize rule: top 3 mean scores on the performance-cost Pareto frontier
  (threshold 0.138) — maximizing mean score is the primary lever; Neon is the
  best expected score.

Caveat: leaderboard numbers are each model's native harness; our harness is a
custom loop. Gemini 4 held up across harnesses in the paper (Argon 40.2–43.2
across four non-native harnesses vs 41.7 native), and Claude Opus 5.5 was
49.9% in OpenHands vs 50.6% in Claude Code → both models are robust; Neon's
lead is small, so if the lead wants the Claude route, changing `model_api` to
`google-cloud/claude-opus-5-5` needs no code change (effort default `max`,
cache marks turn on automatically). `REASONING_EFFORT`, `MAX_OUTPUT_TOKENS`
would then better be `max` / `32000` (docs recommendation; 128k possible).

### `submission.yaml` env for gemini-4-neon

| var | value | why |
|---|---|---|
| `MAX_OUTPUT_TOKENS` | `65536` | Gemini 4's max; thinking tokens count inside it, so the old dev `16000` (or the default 32000) can be eaten by thinking and leave no text |
| `COMPACT_AT_TOKENS` | `200000` | keeps 65,536 output + estimation error inside the 1M window while avoiding needless lossy compactions (dev used 48,000 only to save money) |
| `REASONING_EFFORT` | `high` | Gemini 4's effective maximum (gateway default is high; `max` maps to high / reasons less on Argon) |

`kit validate` on the new entry:
`ok: lex-ple-harness, google-cloud/gemini-4-neon (Gemini 4 Neon); egress none`.

## 3. Container constraints

| constraint | status |
|---|---|
| 2 CPU / 4 GB RAM | harness is a single asyncio loop + OpenAI HTTP client; at `COMPACT_AT_TOKENS=200000` the message list is ~0.8 MB of text; no local subprocesses, no numpy, no local models |
| 6 h/task | `agent_timeout_sec` from the task message drives `time_left()`; `FINISH_MARGIN_SEC=180`; unchanged |
| read-only `/opt/harness` | `serve.py`/`taskbridge.py` write no files at all (no logs, no caches, no `open(...,'w')`); Python's `__pycache__` write failure on a read-only dir is silently ignored by the import system |
| install ≤ 30 min | `requirements.txt` = `openai==3.26.1`, `websockets==15.0.1` (installed by `uv` in seconds); official sample `install` line kept verbatim |
| serve binds `0.0.0.0:$PORT` ≤ 120 s | measured 1.46 s (env test) and 1.86 s (smoke) to listen + accept WebSocket; `taskbridge.serve_forever` binds `0.0.0.0` (`/proc/net/tcp` check in `tests/test_stage2_env.py`) |
| smoke test | `tests/stage2_smoke.py` (offline): fake SSE gateway + fake evaluator over WebSocket → write_file deliverable → final answer → gate → verifier inspection → PASS → `done`. 4 model calls, all wire params asserted (`model=gemini-4-neon`, `reasoning_effort=high`, `max_completion_tokens=65536`, `stream_options.include_usage=true`) |

Not run here: `kit check` (needs Docker, which this VM has no access to).
`kit validate` passes; `kit artifacts` returns rc 0 accepted with the expected
warning that the harness changed since run 13's artifacts.

## 4. `.github/workflows/ple-kit.yml` — SiliconFlow & in-job proxy removed

- Deleted the "Start in-job model proxy (glm-5.2)" step (in-job LiteLLM
  container, `proxy.yaml`, `MODEL_PROXY_URL=http://127.0.0.1:4000/v1` with
  `model_name: glm-5.2`), the `host_mode` input, and every SiliconFlow URL/key
  (`api.siliconflow.cn`, `DEV_JUDGE_BASE_URL`, `DEV_JUDGE_MODEL`, `SILICONFLOW_*`
  secrets, `SILICONFLOW_API_KEY` / `DEEPSEEK_API_KEY` env lines).
- Default command is now offline `validate` (also `test`, `artifacts`); `test`
  and `validate` run the four offline test scripts (no model needed).
- `check` / `eval` now require the kit's own google-cloud proxy contract:
  repository secrets `MODEL_PROXY_URL` + `MODEL_PROXY_KEY` (a `kit/model_proxy`
  against the team's own Google Cloud project, docs/models.md). Without them
  the workflow exits 2 with an explanatory message and calls nothing.
  `eval` additionally needs `JUDGE_BASE_URL` / `JUDGE_MODEL` / `JUDGE_API_KEY`
  (a google-cloud entry has no judge of its own).
- `Write local.env` only writes secrets that actually exist (no defaults).
- Everything else (checkout, uv + harbor, clone ple, disk cleanup, commit
  artifacts, verifier output, upload logs) kept.

Other workflows: `smoke.yml` (nproc/free) unchanged; `mtest.yml` (GitHub Models
probe) does not reference SiliconFlow — left as is.

## 5. Tests (all offline, run with the repo venv: `openai` + `websockets`)

```
tests/test_harness_v3.py     -> ALL TESTS PASSED
tests/test_review_fixes.py   -> rc 0
tests/test_stage2_env.py     -> 6 tests OK (env fallbacks, precedence, Gemini/Claude defaults, 0.0.0.0:$PORT bind + WS in 1.46 s)
tests/stage2_smoke.py        -> stage2_smoke: OK (4 model calls, deliverable written, verifier PASS)
```

## 6. What this does not do / hand-off

- `artifacts/` still comes from run 13 (`google-cloud/glm-5.2`, harness tree
  `269a4c1`-era). `kit artifacts` rc 0 with a "harness changed after these
  artifacts were made" warning. The artifacts worker's plan (re-run the 29 dev
  tasks with the new harness) is the fix; the reviewer compares the harness
  tree, not `model_api`, so the model switch itself does not invalidate
  `artifacts/`.
- Stage 1 writeup (submitted at `2e1fb7a`) describes `google-cloud/glm-5.2`;
  the lead decides whether to re-submit with the neon config before the
  deadline (2027-01-05 23:59 UTC).
- No SiliconFlow endpoint, key, or API call was used anywhere in this work.