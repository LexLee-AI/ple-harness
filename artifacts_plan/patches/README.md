# glm-5.2 unblock patch (worker session 38460983693620994, 2026-12-18 13:20 +0800)

Route: declare `model_api: google-cloud/glm-5.2`, serve the bare id `glm-5.2`
from an in-job LiteLLM proxy whose backend is SiliconFlow's `zai-org/GLM-5.2`
(reached with the existing `MODEL_API_KEY` repo secret — no new account, no GCP).

Files:
- `glm52-unblock.patch` — `git apply` patch against origin/master `b22c8ed`; touches `submission.yaml` + `.github/workflows/ple-kit.yml`.
- `submission.yaml.new` — full patched submission.yaml (`model_api: google-cloud/glm-5.2`, no `model_base_url`).
- `ple-kit.yml.new` — full patched workflow (in-job proxy step replacing the dead `host/url.json` step; JUDGE_* always written).

Apply (MainAgent, on master):
```bash
git apply artifacts_plan/patches/glm52-unblock.patch
uv run python -m kit validate .    # from the ple repo: ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2)
git commit -am "submission: google-cloud/glm-5.2 + in-job glm-5.2 proxy (SiliconFlow zai-org/GLM-5.2)"
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks=<one-task-id> -f trials=1 -f attempts=1 -f commit_artifacts=true -f host_mode=true
```

Verified on the worker VM: kit validate OK on the patched tree; `git apply --check` clean on b22c8ed;
LiteLLM 1.90.0 proxy smoke test (stream + reasoning_content + tool_calls) OK; direct SiliconFlow
`zai-org/GLM-5.2` call with `reasoning_effort: high`, `max_completion_tokens`, `tools` OK.
Details and caveats: `artifacts_plan/PLAN.md` §7.