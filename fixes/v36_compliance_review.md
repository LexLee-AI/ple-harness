# v3.6 compliance review — `google-cloud/glm-5.2` via the in-job SiliconFlow proxy

Worker session `38461115422150402` (fixes) · reviewed `origin/master` **e18045c**
(v3.6) against the public kit (`google-research/ple`, `docs/`, `kit/`).
Citations `docs/...`:line and `kit/...:line` are the kit repo; `serve.py:line`
is ple-harness `e18045c`.

**Verdict: no blocking fair-play violation found in v3.6.** It is compliant
with the written rules **provided** the four conditions in §5 hold — the one
that matters most: the committed `artifacts/` must come from new runs of this
harness with `google-cloud/glm-5.2` (so do **not** merge `agent/artifacts-recover`
`fb80ff8`, §6.3).

## 1. What v3.6 actually does (facts checked in the commit)

- `submission.yaml`: `model_api: google-cloud/glm-5.2`, no `model_base_url`;
  `env: MAX_OUTPUT_TOKENS=16000, COMPACT_AT_TOKENS=48000, REASONING_EFFORT=high`.
- `.github/workflows/ple-kit.yml` (`host_mode=true`, the default): starts an
  in-job LiteLLM 1.90.0 proxy on `0.0.0.0:4000` with a fresh random
  `master_key` (`PROXY_KEY=$(openssl rand -hex 24)`), a single
  `model_list` entry `model_name: glm-5.2` → `openai/zai-org/GLM-5.2` @
  `https://api.siliconflow.cn/v1` (`api_key: os.environ/BACKEND_KEY` ←
  `secrets.MODEL_API_KEY`); waits for `/health/liveliness`; appends
  `MODEL_PROXY_URL=http://localhost:4000` and `MODEL_PROXY_KEY=$PROXY_KEY`
  to `local.env`. `JUDGE_*` (SiliconFlow `deepseek-ai/DeepSeek-V3.2`) is
  written whenever `MODEL_API_KEY` exists. `Commit artifacts` does
  `git add -A artifacts` → commit → `git pull --rebase origin master` →
  `git push origin HEAD:master`.
- Local check on a clean `e18045c` worktree: `python -m kit validate` →
  `ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2); egress none`.

## 2. Fair play: GLM-5.2 through an in-job SiliconFlow-backed proxy

The rule text that applies:

- `docs/rules.md:21`: the harness "must call one of the Google-sponsored
  `google-cloud/<id>` models … and the entry contains no API keys".
- `docs/rules.md:62-66`: committed `artifacts/` must be exported by
  `eval/run.py` from the submitted harness, running the declared `model_api`;
  no hand edits, no other harness, no other model.
- `docs/rules.md:67-70`: no egress bypass; no host other than the model's
  endpoint.
- `docs/rules.md:72`: "The `model_api` in `submission.yaml` must match the
  model your harness actually calls."
- `docs/models.md:35-52`: "For local runs, you need a proxy that serves the
  same model names … **Any other LiteLLM or OpenAI-compatible proxy that
  serves those names works too (for example, routing `claude-opus-5-5` to
  your own Anthropic key)**, as long as it also speaks the native API your
  harness uses".
- `docs/models.md:68`: "Call only the model you declared."

Facts:

- The official proxy maps `glm-5.2` → `vertex_ai/zai-org/glm-5.2-maas`
  (`kit/model_proxy/config.yaml:26`). The in-job proxy maps the same bare id
  `glm-5.2` → `zai-org/GLM-5.2` on SiliconFlow — the same model
  (`zai-org` = Z.ai), served by a third-party host instead of Vertex MaaS.
  That is exactly the "any other proxy that serves those names" case the docs
  bless (their own example routes to the model vendor's own API).
- The task container never sees SiliconFlow or the backend key. The kit's
  `runtime()` (`kit/check.py:824-870`) hands the serve container only
  `MODEL_API = google-cloud/glm-5.2`, `MODEL_NAME = glm-5.2`,
  `MODEL_BASE_URL = model_endpoint(MODEL_PROXY_URL) + /v1`, and
  `MODEL_API_KEY = MODEL_PROXY_KEY` (the per-job random proxy key); "No other
  variable of `values` reaches the serve container".
- `model_endpoint()` (`kit/check.py:697-727`) rewrites `localhost` →
  `host.docker.internal`, makes port 4000 explicit, and the kit puts exactly
  that `host:port` on the container's egress allowlist. The container talks
  only to that one endpoint; the outbound call to `api.siliconflow.cn` is
  made by the in-job proxy on the runner host, which is the documented shape
  of a local proxy run (`docs/models.md:33-54`). No egress bypass.
- No key is in the repo: `PROXY_KEY` is random per job, the backend key is a
  GitHub secret; `kit check`'s `files` stage also greps for key-looking text.

**Residual judgment call (not a blocker).** A very strict reader could argue
that a local-run proxy for `google-cloud/glm-5.2` should be backed by the
Google gateway. The docs say the opposite for local runs (they only require
a proxy that serves the same model name and speaks the native API), and the
official evaluation (Stage 2) uses the organiser's gateway anyway because the
harness only reads `MODEL_NAME`/`MODEL_BASE_URL`/`MODEL_API_KEY`. Mitigate any
ambiguity by stating it plainly in the Writeup (§5 C3).

## 3. `submission.yaml` declaration vs what the harness actually calls

- `kit.spec.load()` on the v3.6 tree → `model.api = google-cloud/glm-5.2`,
  `model.name = 'glm-5.2'` (bare id; `kit/models.py` `environment()`).
- `serve.py:44` `MODEL = os.environ.get("MODEL_NAME", "")`; the only model
  name ever sent is `model=MODEL` (`serve.py:2174` streamed call,
  `serve.py:2250` non-streamed call); grep finds no other model string in
  `serve.py` or `taskbridge.py`.
- The in-job proxy exposes only `glm-5.2` (one `model_list` entry) — the
  container cannot call another model even by accident, matching
  `docs/models.md:68`.
- `model_base_url` is absent — required for a `google-cloud` entry
  (`kit/check.py:760-769` rejects `--model-base-url` for it anyway).
- Reasoning effort: `submission.yaml` sets `REASONING_EFFORT: "high"`, so
  `serve.py:49-50` sends `reasoning_effort="high"` (the `max` default for
  names containing "glm" is overridden). Probed SiliconFlow `zai-org/GLM-5.2`
  on 2026-12-18: `reasoning_effort: "high"` and `"max"` both return HTTP 200;
  `"max"` + `tools` + `stream` + `stream_options.include_usage` returns
  `finish_reason=tool_calls` with `tool_calls` deltas, `reasoning_content`
  deltas and usage (72 + 210 tokens) — so the first real call cannot 400 on
  the effort value.
- Judge: a `google-cloud` entry has no judge of its own, so `eval/run.py`
  uses `JUDGE_*` — here SiliconFlow `deepseek-ai/DeepSeek-V3.2`. Local
  dev-set runs may use any judge ("Local dev-set runs use the judge you
  configure", `docs/rules.md` Scoring); it only affects the dev score and
  must be disclosed (C3).
- Difference from the official proxy worth knowing (no compliance impact):
  the official config has an `effort_default` callback (a request without
  `reasoning_effort` gets the model's highest) and a Claude-only
  `judge_fallback` (`kit/model_proxy/config.yaml:31-36`). Our in-job proxy
  has neither; `serve.py` always sends an effort, and the judge is
  DeepSeek-V3.2, so neither gap fires. It does mean the judge's requests run
  at the provider's default effort, not "max".
- One operational coupling: the worker (through the proxy) and the judge both
  spend the same SiliconFlow account/TPM. Never run two evals concurrently
  (RESULTS.md observation 5); this is unchanged from v3.5.

## 4. `kit artifacts` / `check` / `validate` — what the kit really checks

- `kit validate <entry>` → submission.yaml only, no Docker. Expected (now):
  `ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2); egress none`.
- `kit artifacts <entry>` → the rules below + working-tree git state; exit 0
  if the server would accept the artifacts (warnings allowed), 1 if rejected
  (`kit/__main__.py:296-335`).
  - **Refused (whole commit)**: no usable `artifacts/` folder; an archive
    instead of a folder; artifacts tracked by Git LFS; `artifacts/` over
    512 MiB or 10,000 files; no dev task with usable artifacts.
  - **Task scores 0 (others still graded)**: symlink/submodule; a file over
    95 MiB, >2,000 files, >256 MiB per task; path with `.`/`..` segment,
    backslash, control char or non-UTF-8; path under `files/` deeper than 64
    folders, over 1,024 bytes, filename over 255 bytes; case-colliding paths;
    LFS pointer; nothing to grade (no deliverable file and empty
    `final_message.md`); only `final_message.md` for a file-only grader.
  - **Warned, still graded**: missing tasks (score 0); missing/empty
    `final_message.md` where the grader reads it; files outside deliverables;
    `.gitignore`/`.gitattributes`/`.gitmodules` in a task folder; unknown
    folders; raw Harbor trial folders; `manifest.json` missing or not
    matching the files (edited after export, other dev set, earlier harness).
  - Limits: final_message 1 MiB; deleted.txt 256 KiB; trajectory.json 32 MiB;
    manifest.json 4 MiB (dropped first if over); repo ≤ 1 GiB incl. git history
    (squash old runs if they pile up).
  - Dev score = mean over all 29 dev tasks of the task grader's reward; a
    task without usable artifacts = 0.
  - `manifest.harness.tree` is a digest over **all** repo entries except
    artifact folders / `runs/` / `.env` / `.git` (`kit/artifacts.py:2410-2428`).
    Editing even `RESULTS.md` after an artifacts run flips the review to
    `warning  the harness changed after these artifacts were made
    (changed since the run: …)` — a warning, not a refusal, but see C2.
- `kit check <entry>` (needs Docker; in this repo: Actions `command=check`,
  `host_mode=true` so the proxy is up and `MODEL_PROXY_URL/KEY` reach the
  model stage): stages `submission.yaml` → model settings → files → build →
  model → listen → smoke → mcp → artifacts; last line is `ready to submit`
  only when every stage passes, artifacts are valid, `model_api` is a
  `google-cloud/<id>` model, and the entry is a git repo with everything
  committed. Without artifacts it stops with the UNREADY sentence "a
  submission also holds the harness's dev-set artifacts: run `uv run python
  eval/run.py <entry>` …" (`kit/check.py:497-501`). The `files` stage fails
  on any file that looks like an API key (also scans `artifacts/`).
- `eval/run.py --artifacts <entry>` (Docker + judge): grades the committed
  files in a fresh task container — the dev score the server will compute.

Measured right now on clean `e18045c` (no `artifacts/`):

```
$ python -m kit validate ../v36-clean
ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2); egress none
$ python -m kit artifacts ../v36-clean ; echo exit=$?
no artifacts folder: 0 of 29 dev tasks usable, 29 missing
  REFUSED  no artifacts/ folder: run `uv run python eval/run.py <your entry>`, which writes it, then commit it (docs/artifacts.md)
  missing  data-hall-mep-routing
  … (29 missing lines)
exit=1
```

So the current master is **not submittable yet**: it has no `artifacts/` and
is REFUSED. At least one usable task folder from a `google-cloud/glm-5.2` run
is required for the commit to be accepted at all.

## 5. Conditions for v3.6 to stay compliant

- **C1 — artifacts from new runs only.** Every committed task folder must be
  exported by `eval/run.py` from this harness (current tree) with
  `google-cloud/glm-5.2`, i.e. a `ple-kit.yml` eval dispatched after v3.6 with
  `host_mode=true` (default) and `commit_artifacts=true`. Do not merge
  `agent/artifacts-recover` (`fb80ff8`, see §6.3); never hand-edit
  `artifacts/`.
- **C2 — freeze the repo after the last artifacts run.** `manifest.harness.tree`
  digests the whole repo tree. Do the final `commit_artifacts=true` run last —
  after RESULTS.md / writeup / docs edits are done — otherwise the review
  prints `the harness changed after these artifacts were made …` (warning,
  not refusal; docs-only edits like README/LICENSE/CHANGELOG print a note
  instead). Also: while an eval is in flight, do not push commits that touch
  `artifacts/` — the workflow's `git pull --rebase origin master` before
  pushing will conflict on `artifacts/manifest.json`.
- **C3 — disclose in the Writeup.** Say: submission declares
  `google-cloud/glm-5.2`; dev artifacts came from local `eval/run.py` runs
  with `MODEL_PROXY_URL` pointing at an in-job LiteLLM proxy serving the bare
  id `glm-5.2` backed by SiliconFlow `zai-org/GLM-5.2`; the dev judge was
  SiliconFlow `deepseek-ai/DeepSeek-V3.2`; the official evaluation hits the
  organizer's gateway because the harness is model-agnostic (`MODEL_NAME`).
- **C4 — one eval at a time; `command=check` also needs `host_mode=true`.**
  Worker and judge share one SiliconFlow account's TPM (429/50602 killed two
  runs before). `workflow_dispatch` input `host_mode` defaults to true — keep
  it true for every `eval` and `check` dispatch (without the proxy there is
  no `MODEL_PROXY_URL` and the model stage reports `not set: MODEL_PROXY_URL,
  MODEL_PROXY_KEY`).

## 6. Compliance of the artifacts threshold, and why `agent/artifacts-recover` fails it

### 6.1 The bar

- `docs/rules.md:62-66` is the hard rule: exported by `eval/run.py` from the
  submitted harness, with the declared `model_api`; no hand edits; not
  another harness; not another model. Breaking it = "Organizers may
  disqualify an entry" (`docs/rules.md:74`).
- `docs/artifacts.md` adds the mechanical bar in §4 above: at least one
  usable task or the commit is refused; missing tasks just score 0; limits;
  `manifest.json` must match the files.
- So the minimum is **1 usable task from a v3.6 google-cloud run**; every
  additional usable task raises the dev score (mean over 29).

### 6.2 What `kit artifacts` will say after a compliant run

`artifacts/: N of 29 dev tasks usable, 29-N missing` with `ok <task> (K file(s),
X MiB)` lines (and `missing <task>` lines for the rest); exit 0; no
`the harness changed after these artifacts were made` line if C2 held.

### 6.3 `agent/artifacts-recover` (`fb80ff8`) — do NOT merge (confirms MainAgent)

That branch was built from the `ple-logs-<run id>` downloads of 5 older runs
using the official exporter (`export.save_record` → `export.run_artifacts` →
`kit artifacts --from`), so the files are genuine exports — but of the wrong
runs:

| task | harness commit in manifest | model in manifest |
|---|---|---|
| wind-diaphragm-shear | `f48a732` (v3) | openai-compatible/deepseek-ai/DeepSeek-V3.2 |
| les-mesh-resolution | `61108f3` (v3.1) | same |
| footing-settlement-verification | `fba8a43` (v3.2.2) | same |
| solar-supplemental-review | `a0c7348` | same |
| fire-test-validation-memo | `635316c` (v3.3) | same |

- Top-level `manifest.harness.model_api = openai-compatible/deepseek-ai/DeepSeek-V3.2`
  ≠ declared `google-cloud/glm-5.2`.
- No task's `tree` equals the submitted `e18045c` tree.
- → violates `docs/rules.md:62-66` ("the harness you submit", "the model_api
  declared") and `docs/rules.md:72`. The kit only warns
  (`the harness changed after these artifacts were made`), but the rule
  carries disqualification. Keep the branch as a backup only; the five tasks
  must be re-earned by new google-cloud runs (or left missing → score 0).

## 7. Blockers

None in v3.6 itself. The only blocking item for submission is the absence
of compliant `artifacts/` on master today (REFUSED, §4) — to be fixed by the
next google-cloud `eval` dispatch with `commit_artifacts=true` (C1/C2).