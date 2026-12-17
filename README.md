# lex-ple-harness

Entry for the **Physical-Engineering's Last Exam (PLE)** agent-harness competition.

- `serve.py`, `taskbridge.py` — the WebSocket harness server (starter: `minimal` sample, Apache-2.0).
- `submission.yaml` — entry manifest.
- `.github/workflows/` — CI that runs `uv run python -m kit check` and the dev-set evaluation inside GitHub Actions (Docker-enabled runners).
- `artifacts/` — dev-set outputs produced by `eval/run.py` (committed on submission).

Licensed under the Apache License 2.0 (see `LICENSE`).
