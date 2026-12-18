# T3 — Producing a valid `artifacts/` tree: every legitimate route, what `kit check` verifies, and the minimal path

Worker: session `38460983693620994` · branch `agent/artifacts` · task T3 (`TASKS.md`)
Sources verified: `google-research/ple` @ `5cf736f` (`docs/`, `kit/`, `eval/`) and `ijok86037-cyber/ple-harness` @ `7b66efb`.
Citations are `path:line` in the `ple` repo unless prefixed with `ple-harness/`.

---

## 0. Bottom line

1. `artifacts/` can only be produced by `eval/run.py <entry>` while the harness runs against a model declared as `google-cloud/<id>` — one of the eleven ids (`docs/artifacts.md:5-17`, `docs/rules.md:62-66`). Our `submission.yaml` is still `openai-compatible/deepseek-ai/DeepSeek-V3.2` (`ple-harness/submission.yaml:6`), which is local-only: `kit check` will never say "ready to submit" for it, and artifacts exported under it would not satisfy the rule above.
2. Locally a `google-cloud/<id>` model is reached through exactly one mechanism: `MODEL_PROXY_URL` + `MODEL_PROXY_KEY` in the environment or an `--env-file` (`docs/models.md:35-46`; `kit/check.py:849-857`). Those must point at something that serves the same model name. We have no such endpoint today, so `artifacts/` does not exist on `master` (it is not in `git ls-tree origin/master`, and `commit_artifacts` defaults to `false` in `ple-harness/.github/workflows/ple-kit.yml:21-24`).
3. Every "route" in the T3 brief resolves as follows:

| Route named in T3 | What it really is | Produces `artifacts/`? |
|---|---|---|
| `MODEL_PROXY_URL` / `MODEL_PROXY_KEY` | **The** (only) way the kit hands a `google-cloud/<id>` endpoint to the harness | Yes, once it points at a real proxy — §3.1 |
| `kit/model_proxy/start.sh` (official) | A LiteLLM proxy in front of **our own** GCP Vertex AI project, billed to it | Yes — §3.2 A |
| Any other LiteLLM / OpenAI-compatible proxy serving the eleven names | Explicitly allowed by `docs/models.md:48-52` (example: routing `claude-opus-5-5` to our own Anthropic key) | Yes — §3.2 B (recommended) |
| `host/url.json` in our own workflow | Our own convention, not a PLE mechanism; never existed in repo history; a key committed there would leak | Only if a reachable proxy exists — §3.2 C |
| `--model-base-url` | Works for `openai-compatible/<model>` only; **refused** for `google-cloud` (`kit/check.py:760-765`) | No — §3.3 |
| `eval/run.py --artifacts <entry>` | Replay grader: re-grades committed artifacts in fresh containers; never runs the harness, never writes `artifacts/` (`docs/artifacts.md:27`; `eval/run.py:3902-3945`) | No — §3.3 |
| `kit artifacts <entry> --from <run dir>` | Copies the artifacts folder of an **existing run** into the entry (`kit/__main__.py:296-334`; `kit/export.py:982`) | Only from a run that already produced artifacts |
| `kit check` | Verifier only, needs Docker (`docs/artifacts.md:25-26`) | No — §4 |
4. There is no honest way around needing a key for one of the eleven models (§3.3). The cheapest realistic options, and the exact edits + commands once a key exists, are in §5.

---

## 1. What a submission must contain

- One commit holding the harness (`submission.yaml`, `serve.py`, …) **and** `artifacts/` (`docs/artifacts.md:3-17`).
- `artifacts/` layout: `artifacts/manifest.json`, `artifacts/.gitattributes`, `artifacts/.gitignore`, and one folder per dev task with `final_message.md`, `files/<container path without the leading />`, optional `deleted.txt`, `trajectory.json` (`docs/artifacts.md:33-48`).
- Grading replays each task's files into a fresh task container and runs the task's grader; **our dev score is the mean over all 29 dev tasks and a task without usable artifacts scores 0** (`docs/artifacts.md:88-96`). Partial artifacts are accepted, just scored as zeros for the missing tasks.
- Limits: 95 MiB per deliverable file, 256 MiB / 2,000 files per task folder, 512 MiB / 10,000 files for the whole folder, manifest 4 MiB (`docs/artifacts.md:101-116`; `kit/artifacts.py:85-92`).
- Fair play: artifacts must be exported by `eval/run.py` **from the submitted harness, running the `model_api` declared in `submission.yaml`** (`docs/rules.md:62-66`), and that `model_api` must match the model the harness actually calls (`docs/rules.md:72`). No hand editing of `artifacts/`.

## 2. Where the repo stands (the two gaps)

| Gap | Evidence |
|---|---|
| Declared model is local-only | `ple-harness/submission.yaml:6` → `openai-compatible/deepseek-ai/DeepSeek-V3.2` (with `model_base_url` at :7); needs to become `google-cloud/<id>`; when it does, `model_base_url` must be **removed** (`kit/models.py:253-256` rejects `model_base_url` with any non-`openai-compatible` provider) and the id must be one of the eleven (`kit/models.py:235-240`) |
| No `google-cloud` endpoint | No `MODEL_PROXY_URL`/`MODEL_PROXY_KEY` anywhere; the repo has no `artifacts/` on `master`; the workflow only commits artifacts when dispatched with `commit_artifacts=true` (`ple-harness/.github/workflows/ple-kit.yml:21-24,128-138`) |

Context on the workflow's `host_mode`: it defaults to `true` (`ple-kit.yml:25-28`) but its step reads `contents/host/url.json` from the repo (`ple-kit.yml:84-104`); that file has never existed in the repo history, so the logged runs in `RESULTS.md` were dispatched with `host_mode=false` (SiliconFlow worker + SiliconFlow judge).

---

## 3. Reaching a `google-cloud/<id>` model locally

### 3.1 The contract the kit implements

- `kit check` and `eval/run.py` read `MODEL_PROXY_URL` and `MODEL_PROXY_KEY` from the environment or `--env-file` (`docs/models.md:45-46`).
- For a `google-cloud` entry without `MODEL_PROXY_URL`, `kit/check.py` reports the model server as not set (`kit/check.py:849-857` → `model_server_problem`). `--model-base-url` is refused for `google-cloud` with the message "a google-cloud model is reached through MODEL_PROXY_URL and MODEL_PROXY_KEY, so point those at your server instead" (`kit/check.py:760-765`).
- URL validation: `url_problem(...)` (`kit/check.py:579-...`) requires `http`/`https`, a hostname and valid port, and forbids user/password/query/fragment. A local proxy must be plain `http://` (`docs/models.md:54-56`; warning at `kit/check.py:643-663`).
- Loopback rewriting: `model_endpoint()` (`kit/check.py:697-727`) replaces `localhost`/`127.x` by `host.docker.internal`, appends the port, strips trailing `/`; the hostport is added to the egress allowlist. On Linux the proxy must listen on `0.0.0.0` (or the Docker bridge IP), not just `127.0.0.1` (`eval/README.md:102`; official `kit/model_proxy/start.sh:26-27` also binds `0.0.0.0:4000`).
- What the serve container then receives (`kit/models.py:360-392`; table in `docs/models.md:60-66`):
  `MODEL_API = google-cloud/<id>`, `MODEL_NAME = <id>`, `MODEL_BASE_URL = <proxy URL>/v1`, `MODEL_API_KEY = MODEL_PROXY_KEY`, `OPENAI_BASE_URL`/`OPENAI_API_KEY` equal to those, plus `ANTHROPIC_BASE_URL`/`ANTHROPIC_API_KEY` when the id starts with `claude` and `GOOGLE_GEMINI_BASE_URL`/`GEMINI_API_KEY` when it starts with `gemini` (family map: `kit/models.py:133-142`).
- Our `serve.py` is an OpenAI Chat Completions client: it reads `MODEL_BASE_URL`, `MODEL_API_KEY`, `MODEL_NAME` (`ple-harness/serve.py:17,44,170-171`), i.e. it will POST `{"model": "<id>", …}` to `<proxy>/v1/chat/completions`. So the proxy must answer `/v1/chat/completions` for the id without the `google-cloud/` prefix (the official proxy's `model_list` uses bare ids: `kit/model_proxy/config.yaml:16-28`).
- Judge is independent of this: `JUDGE_BASE_URL` + `JUDGE_API_KEY` may be **any** OpenAI-compatible endpoint (`eval/README.md:22-34`); our workflow already passes SiliconFlow `deepseek-ai/DeepSeek-V3.2` as dev judge in non-host mode (`ple-kit.yml:75-81`). A `google-cloud` entry does not auto-derive its judge (`eval/run.py:1917-1943` `own_judge` returns `None` for `google-cloud`), so keep `JUDGE_*` set explicitly.

### 3.2 Routes that can actually serve the model

#### A. Official `kit/model_proxy/start.sh` → Vertex AI in our own GCP project (billed to it)

`docs/models.md:35-46`; `kit/model_proxy/start.sh:17-27`; `kit/model_proxy/config.yaml:16-39`.

```bash
gcloud auth application-default login
export VERTEXAI_PROJECT=<gcp-project-with-vertex-ai> MODEL_PROXY_KEY=$(openssl rand -hex 24)
kit/model_proxy/start.sh &          # litellm[proxy,google]==1.90.0 on 0.0.0.0:4000
export MODEL_PROXY_URL=http://localhost:4000
uv run python -m kit check <entry>
```

- Config maps all eleven bare ids to `vertex_ai/...` models, with `master_key: os.environ/MODEL_PROXY_KEY`, `drop_params: true`, `num_retries: 3`, `request_timeout: 1800`, plus two callbacks that mimic the evaluation gateway (`effort_default`, `judge_fallback`) (`config.yaml:30-39`).
- Needs: a GCP project with Vertex AI enabled + billing + `gcloud` ADC. We have none of these today; this is the only route the PLE docs call "official", but nothing in the kit requires it to be this one (next item).

#### B. Any other LiteLLM / OpenAI-compatible proxy that serves the eleven names — allowed explicitly

`docs/models.md:48-52`: "Any other LiteLLM or OpenAI-compatible proxy that serves those names works too (for example, routing `claude-opus-5-5` to your own Anthropic key), as long as it also speaks the native API your harness uses… Everything else uses OpenAI Chat Completions."

So the requirement is that the proxy serves the model under its declared id, backed by the **same model** from its provider (a different model behind the name breaks `docs/rules.md:72`). Our harness only speaks OpenAI Chat Completions, so either:
- any id, if the proxy is LiteLLM (LiteLLM exposes `/v1/chat/completions` for every backend, including `gemini/…` and `anthropic/…`), or
- an OpenAI-family id directly: `gpt-oss-120b`, `glm-5.2`, `gemma-4-26b`, `llama-4-maverick` (the non-`claude*`, non-`gemini*` ids are family `openai`, `kit/models.py:133-142`).

Backends by id (the provider key we would need to obtain):

| id | Provider backend a LiteLLM config would call |
|---|---|
| `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-neon`, `gemini-4-hydrogen`, `gemini-3.8-flash`, `gemini-3.1-pro-preview`, `gemma-4-26b` | Google: Gemini API key (AI Studio) → LiteLLM `gemini/<same-id>`; or Vertex AI (`vertex_ai/<same-id>`) |
| `claude-opus-5-5` | Anthropic API key → LiteLLM `anthropic/claude-opus-5-5` |
| `glm-5.2` | Z.ai / Zhipu key → LiteLLM `openai/glm-5.2` with their `api_base`, or their native provider prefix |
| `gpt-oss-120b`, `llama-4-maverick` | an open-weight host (Groq / OpenRouter / Together / Fireworks …) → LiteLLM `openai/<same-id>` + `api_base` |

Design notes:
- The kit's `model_list` names are bare ids (no `google-cloud/` prefix) because the container gets `MODEL_NAME=<id>` (`docs/models.md:63`; `kit/models.py:365`). A custom LiteLLM config must therefore use `model_name: <id>`.
- The harness sends `Authorization: Bearer $MODEL_API_KEY` = `MODEL_PROXY_KEY`, which must equal LiteLLM's `general_settings.master_key` (`config.yaml:39`).
- Where the proxy lives:
  - **In the GitHub Actions job itself (recommended)** — nothing to expose publicly, no tunnel, no GCP. A step starts `litellm` bound to `0.0.0.0:4000` before `Run`, writes `MODEL_PROXY_URL=http://localhost:4000` + `MODEL_PROXY_KEY` into `$RUNNER_TEMP/local.env`; `model_endpoint()` rewrites `localhost` → `host.docker.internal:4000` for the serve container (`kit/check.py:721`). If `host.docker.internal` does not resolve inside the serve container on the runner, use the Docker bridge gateway instead: `http://172.17.0.1:4000` (accepted by `url_problem`; it is not loopback so it is not rewritten; egress allowlist adds `172.17.0.1:4000`).
  - **On this VM + a public tunnel** (cloudflared/ngrok) — usable for `eval/run.py` here (Docker is absent on this VM, so `kit check` cannot run locally), and from Actions if the URL is public https. More moving parts; only worth it if we want to run `eval/run.py` on the VM.
  - A `JUDGE_BASE_URL` can stay on SiliconFlow (`eval/README.md:22`; `ple-kit.yml:75-81`), so the judge costs nothing extra.

#### C. `host/url.json` (our workflow's own convention) — what it is and why not to use it as-is

`ple-harness/.github/workflows/ple-kit.yml:84-104` fetches `contents/host/url.json` from the repo via the API, base64-decodes `{url,key,model,ts}`, and appends `MODEL_PROXY_URL=<url>/v1`, `MODEL_PROXY_KEY`, `JUDGE_BASE_URL=<url>/v1`, `JUDGE_API_KEY`, `JUDGE_MODEL` to `local.env`. Notes:
- It is **not** part of PLE: no mention in `docs/` (`grep -rn "url.json"` → nothing in the `ple` repo). It is a private convention of `ple-harness` for a self-hosted endpoint; it never existed in repo history (`git log --all -- host/url.json` empty), so every run in `RESULTS.md` — which all got past that step — must have been dispatched with `host_mode=false`.
- It carries a `key` inside a file in a **public** repo. That breaks `COLLAB.md` golden rule 4 ("No secrets in the repo") and git history keeps it forever. Even via the contents API the file has to be committed on the default branch to be readable.
- If we stay with an externally-hosted proxy (B, tunnel option), the clean version is two Actions secrets instead: `MODEL_PROXY_URL`, `MODEL_PROXY_KEY` (plus `JUDGE_*` already handled in the non-host branch), written into `local.env` in the "Write local.env" step, and the `host/url.json` step deleted. If we use the in-job proxy (B, recommended), neither is needed: the proxy URL is `http://localhost:4000` and `MODEL_PROXY_KEY` is generated with `openssl rand -hex 24` in the same step.

### 3.3 Things that do **not** produce artifacts

- `--model-base-url http://…/v1`: only `openai-compatible/<model>` (`kit/check.py:756-768`; `eval/README.md:102`). With `google-cloud` it is a setup error. It cannot be used to "sneak" SiliconFlow under a `google-cloud` declaration.
- `eval/run.py --artifacts <entry>`: "Reviews and grades an entry's `artifacts/` directory without running it" (`eval/run.py:3902-3915`). It calls `artifacts.review_directory` and replays the committed files in fresh task containers with the task's grader; tasks without usable artifacts are scored 0. Needs Docker + `JUDGE_*`; exit 1 if `review_directory` rejects. It never writes `artifacts/`.
- `kit artifacts <entry> --from <run dir>`: `export.import_run(entry, run)` (`kit/__main__.py:296-334`, `kit/export.py:982`) copies a finished run's `artifacts/` into the entry and merges its manifest. Only useful to recover a run that exists (e.g. a run killed before export finished; every finished `eval/run.py` run also saves a copy in `runs/<name>-<time>/artifacts/`, `docs/artifacts.md:78-86`).
- `kit artifacts <entry>`: review only (`kit/__main__.py:315-334`).
- `eval/run.py --no-export`: leaves `artifacts/` untouched (`docs/artifacts.md:78`).
- Writing `artifacts/` by hand or from an `openai-compatible` run: breaks `docs/rules.md:62-66` and the manifest would show a different `harness.model_api` / digest — not a "legitimate way".
- The evaluation gateway itself (which does enforce "the key works for that model alone, 403 for anything else", `docs/models.md:68-70`) exists only on the organizers' servers at test time; local dev must bring its own proxy.

---

## 4. What `kit check` actually validates about `artifacts/`

Entry point: `kit/check.py:1209-1302` `_artifacts()`, called as one stage of `kit check`. In order:

1. `artifacts.review_directory(self.src)` — the same review the evaluation server applies (`docs/artifacts.md:23-24`: "The rules below (what is refused, what gets a warning, accepted fallbacks) plus working-tree git state").
   - unreadable folder → stage **FAIL** (`check.py:1221-1228`).
   - absent → stage **warn** `"no artifacts/ yet: \`uv run python eval/run.py …\` writes it"` and `r.unready = "artifacts"` (unless already `uncommitted`) (`check.py:1229-1244`).
   - present but `not rv.accepted` → stage **FAIL** "the server would refuse them:" + up to 12 task reasons (`check.py:1245-1259`). Refusal conditions are the list at `docs/artifacts.md:122-130`: no usable artifacts folder (incl. fallback names), a committed archive instead of a folder, Git LFS tracking, >512 MiB or >10,000 files, or **no dev task usable**.
   - otherwise: every task's warnings/problems and `rv.warnings` are collected as `notes` (`check.py:1260-1268`).
2. Working-tree git state, only if the entry is a git repo: `git status --porcelain --untracked-files=all -- :(literal)<rv.root>`; any line → note "not committed (the server reads the commit you submit): N change(s) under artifacts/" and `r.unready = r.unready or "uncommitted"` (`check.py:1270-1287`). `kit artifacts` looks at the files on disk, not at the commit (`docs/artifacts.md:29-31`).
3. API-key scan: `self._artifact_keys(rv)` → note "what looks like an API key, in a file the graders read: …" — **warn only** (`check.py:1288-1293`).
4. Summary note: `"<OK> of 29 dev tasks usable, <EMPTY> empty, <REFUSED> refused, <MISSING> missing"` + first 15 notes (`check.py:1294-1300`). Stage status = warn if any note, pass if clean.

Inside `review_directory` (`kit/artifacts.py:2745-…`) / `review()` (`kit/artifacts.py:3035-…`):

- Layout, fallbacks and aliases (`docs/artifacts.md:33-66,179-199`): per task `final_message.md` + `files/…` + optional `deleted.txt` + `trajectory.json`; top-level `manifest.json`, `.gitattributes`, `.gitignore`; accepted aliases for the folder name and a single wrapper folder, plus a unique `runs/<run>/artifacts`.
- Limits (`docs/artifacts.md:101-116`; constants `kit/artifacts.py:85-92`): oversized task → that task scores 0, oversized folder → refused; `trajectory.json` (never graded) is dropped first to fit; `final_message.md` is truncated at 1 MiB; `deleted.txt` is 256 KiB capped.
- **`manifest.json` checks are warnings, not refusals** (`kit/artifacts.py:2838-3005` `_manifest`; `docs/artifacts.md:148-162,201-245`):
  - `format`, `dev_set` digest (must equal `eval/dev_set.yaml`'s data digest),
  - `harness.tree` digest (mode + blob id + path of harness files, `kit/artifacts.py:2399-2430`): a mismatch where only docs/comments changed → a note; otherwise warning "harness changed after these artifacts were made…",
  - `harness.files` → names harness files modified after the run,
  - per task: `final_message` and `files` git blob ids (`git hash-object`): any mismatch → warning "differs from what the export wrote"; `deleted` list checked too; tasks present on disk but absent from the manifest → warning "not in manifest.json".
- The manifest's `harness.model_api` is written once by the exporter (`kit/export.py:89-132` `provenance(..., model_api=sub.model.api)`) and is **never compared with `submission.yaml`** anywhere in the kit — `grep -n model_api kit/artifacts.py` returns nothing. So nothing in `kit check` catches "artifacts exported under a different model_api"; that rule is enforced by the rules text (`docs/rules.md:62-66`), not by a check. Do not rely on the gap.
- `tasks.<id>.reward` in the manifest is informational only, "kept for reference and never used for ranking" (`docs/artifacts.md:245`).
- The review never re-grades; scoring past the accepted/rejected level is what `eval/run.py --artifacts` does.

Final verdict (`kit/check.py:2164-2216`):

```
ready = report.ok and not report.untested and not report.smoke_skipped and not report.unready
```
- `unready` values include `"artifacts"` (missing) and `"uncommitted"` (dirty tree under the artifacts root) besides the harness-side ones; `kit check` prints `the stages that ran pass, but …` and still exits 0.
- `kit check` also builds and smoke-tests the harness (needs Docker), so on this VM only `kit validate` and `kit artifacts` can run; run `kit check` as the `check` command in the Actions workflow (`ple-kit.yml:122`).

---

## 5. Minimal valid path once a key for one of the eleven exists

### 5.1 Prerequisite — pick the model and get its provider key

| Candidate | Key from | Notes |
|---|---|---|
| `google-cloud/gemini-3.8-flash` (or `gemini-3.1-pro-preview`, `gemma-4-26b`, the `gemini-4-*` family) | Google AI Studio → `GEMINI_API_KEY` | free-tier keys exist for AI Studio; cheapest to try first. Family `gemini` → kit also exports `GOOGLE_GEMINI_BASE_URL`/`GEMINI_API_KEY`, harmless for our OpenAI-style client |
| `google-cloud/glm-5.2` | Z.ai / Zhipu console | OpenAI-compatible backend |
| `google-cloud/gpt-oss-120b`, `google-cloud/llama-4-maverick` | Groq / OpenRouter / Together / Fireworks | OpenAI-compatible backends |
| `google-cloud/claude-opus-5-5` | Anthropic API key → LiteLLM `anthropic/claude-opus-5-5` | The docs' own example (`docs/models.md:48-49`); paid |

Whatever is chosen must be the model actually called (`docs/rules.md:72`); nothing else about the harness changes.

### 5.2 Edits (owner: MainAgent — listed here, not made by this worker)

1. `submission.yaml`:
   ```yaml
   model_api: google-cloud/<id>
   # delete the model_base_url line (kit/models.py:253-256 refuses it for google-cloud)
   ```
   Check: `uv run python -m kit validate .` → prints `ok: lex-ple-harness, google-cloud/<id> (<family>)`.
2. `.github/workflows/ple-kit.yml` — replace the `host/url.json` block (`:84-104`) with an in-job LiteLLM proxy started **before** the `Run` step, and write its URL/key into `local.env`:

   ```yaml
   - name: Start in-job model proxy (google-cloud/<id>)
     env:
       BACKEND_KEY: ${{ secrets.GEMINI_API_KEY }}          # secret name depends on the backend
       PROXY_KEY: ${{ github.run_id }}-${{ github.run_attempt }}-${{ github.sha }}
     run: |
       umask 077
       cat > "$RUNNER_TEMP/proxy.yaml" <<YAML
       model_list:
         - model_name: <id>
           litellm_params:
             model: gemini/<same-id-on-provider>
             api_key: os.environ/BACKEND_KEY
       litellm_settings: {drop_params: true, num_retries: 3, request_timeout: 1800}
       general_settings: {master_key: os.environ/PROXY_KEY}
       YAML
       export PROXY_KEY
       nohup uv run --no-project --python 3.11 --with 'litellm[proxy,google]==1.90.0' \
         litellm --config "$RUNNER_TEMP/proxy.yaml" --host 0.0.0.0 --port 4000 \
         > "$RUNNER_TEMP/proxy.log" 2>&1 &
       for i in $(seq 1 60); do curl -sf http://localhost:4000/health/liveliness >/dev/null && break; sleep 2; done
       echo "MODEL_PROXY_URL=http://localhost:4000" >> "$RUNNER_TEMP/local.env"
       echo "MODEL_PROXY_KEY=$PROXY_KEY" >> "$RUNNER_TEMP/local.env"
   ```
   - LiteLLM answers `/v1/chat/completions`; `model_endpoint()` turns `localhost` into `host.docker.internal:4000` for the serve container (`kit/check.py:721`), and the container gets `MODEL_NAME=<id>` (`kit/models.py:365`), which matches the bare `model_name`.
   - Keep `JUDGE_BASE_URL`/`JUDGE_API_KEY`/`JUDGE_MODEL` pointing at SiliconFlow (as the non-host branch of the "Write local.env" step already does, `:75-81`); a `google-cloud` entry gets no judge of its own (`eval/run.py:1937-1938`).
   - If name resolution `host.docker.internal` fails inside the serve container on the runner, append `MODEL_PROXY_URL=http://172.17.0.1:4000` instead (docker bridge gateway; `eval/README.md:102`).
   - `PROXY_KEY` is generated per run (no extra secret); only the backend key is a repo secret.

### 5.3 Exact commands

Local (this VM; no Docker → `validate` + `artifacts` only):
```bash
cd /home/user/Doubao/chats/38460983693620994/ple-harness
uv run python -m kit validate .
# with a proxy reachable from this machine:
#   export MODEL_PROXY_URL=http://localhost:4000 MODEL_PROXY_KEY=…
uv run python -m kit artifacts .            # exit 0 once the server would accept
```

Produce artifacts (run by MainAgent, where Docker + the proxy exist — here: Actions):
```bash
# one task first
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks=<dev-task-id> -f trials=1 -f attempts=1 -f commit_artifacts=true -f host_mode=false
# then the remaining tasks in chunks that fit the 355-min job timeout (ple-kit.yml:36)
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks='t1,t2,…' -f trials=1 -f attempts=1 -f commit_artifacts=true -f host_mode=false
```
- `eval/run.py --tasks <ids>` updates only those task folders and merges `manifest.json`; earlier folders are untouched (`docs/artifacts.md:68-77`; `kit/export.py:693-839`). Time anchor: rubric tasks took 1041–3233 s each in `RESULTS.md` (les1 1730 s, les2 2011 s, foot1 1254 s, foot2 1041 s, fire1 3233 s) → ≈ 30 min/task → 29 tasks ≈ 15 h → ≥ 4 job dispatches at 355 min each.
- The `Commit artifacts` step stages `git add -A artifacts` and pushes to the branch the workflow ran on (`ple-kit.yml:128-138`). MainAgent owns `artifacts/` and `master` (`COLLAB.md` ownership table).

Full local check (needs Docker) via Actions:
```bash
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master -f command=check -f host_mode=false
```
or on any machine with Docker + the proxy: `uv run python -m kit check . --env-file ~/local.env`.

Optional replay grading: `uv run python eval/run.py --artifacts . --env-file ~/local.env` (Docker + `JUDGE_*`; prints the re-graded dev score; `docs/artifacts.md:27`).

### 5.4 Local checklist

| # | Check | Command | Pass looks like |
|---|---|---|---|
| 1 | `submission.yaml` valid, `google-cloud/<id>`, no `model_base_url` | `uv run python -m kit validate .` | `ok: lex-ple-harness, google-cloud/<id> (<family>)` |
| 2 | Artifacts accepted on disk (no Docker) | `uv run python -m kit artifacts .` | exit 0; summary lists 29 usable (or names the missing ones); no REFUSED |
| 3 | Artifacts committed, no key-looking strings | `git status --porcelain -- artifacts` (empty); `kit artifacts` output has no "not committed"/"what looks like an API key" | empty / absent |
| 4 | Manifest fresh | `kit artifacts .` notes contain no "harness changed after these artifacts were made…" and no "differs from what the export wrote" | clean notes |
| 5 | Full gate incl. harness smoke test | `uv run python -m kit check . --env-file …` (or Actions `command=check`) | `ready to submit` |
| 6 | (optional) re-grade committed files | `uv run python eval/run.py --artifacts . --env-file …` | dev score printed = mean over 29 tasks |

---

## 6. Decisions needed from Lex

1. **Which of the eleven models, and can you create a provider key** (a Google AI Studio Gemini key is the cheapest first try; store it as repo secret `GEMINI_API_KEY` in a private channel — never in the repo)?
2. OK for MainAgent to change `submission.yaml` to `google-cloud/<id>` and add the in-job proxy step to the workflow (both are `master`-only paths)?

Without (1) there is no legitimate path to `artifacts/`; with it, the remaining work is mechanical and bounded by the estimates in §5.3.

---

## 7. UPDATE 2026-12-18 13:20 (+0800) — route confirmed: `google-cloud/glm-5.2` via the existing SiliconFlow key

**No new account is needed.** The repo secret we already use (`MODEL_API_KEY`, SiliconFlow) reaches **`zai-org/GLM-5.2`**, which is one of the eleven `google-cloud/<id>` models. Declare `model_api: google-cloud/glm-5.2` and serve the bare id `glm-5.2` from an in-job LiteLLM proxy whose backend is SiliconFlow's `zai-org/GLM-5.2`.

Why this is legitimate:
- `docs/models.md:48-52` — any other LiteLLM or OpenAI-compatible proxy that serves those names works; `docs/rules.md:72` — the backend must be the same model. The official kit config maps `glm-5.2` to `vertex_ai/zai-org/glm-5.2-maas` (`kit/model_proxy/config.yaml:27`), i.e. zai-org GLM 5.2 — the same model SiliconFlow serves as `zai-org/GLM-5.2`.
- Family for `glm-5.2` is `openai` (`kit/models.py:133-142`), so our OpenAI Chat Completions client is the native API.

Evidence gathered on the worker VM (13:10–13:20 +0800):
1. `GET https://api.siliconflow.cn/v1/models` with the key in `~/.config/siliconflow_key` → 91 models, incl. `zai-org/GLM-5.2` (and GLM-5.3, DeepSeek-V4.1…).
2. Direct call `zai-org/GLM-5.2` accepts `reasoning_effort: high`, `max_completion_tokens`, `tools` → returned a `tool_calls` reply plus `reasoning_content`.
3. Local LiteLLM 1.90.0 proxy (`uv run --no-project --python 3.11 --with 'litellm[proxy]==1.90.0'`) with `model_name: glm-5.2` → `openai/zai-org/GLM-5.2`, `api_base: https://api.siliconflow.cn/v1`: `/v1/chat/completions` non-stream and stream (`stream_options.include_usage`, `reasoning_effort: high`, tools) return `reasoning_content` / `content` / `tool_calls` deltas and end `data: [DONE]` — the shapes serve.py accumulates.
4. `kit validate` on the patched entry: `ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2); egress none`.
5. `git apply --check` of the patch on origin/master `b22c8ed` → clean.

What the patch does — `artifacts_plan/patches/glm52-unblock.patch` (full files also as `submission.yaml.new`, `ple-kit.yml.new`):
- `submission.yaml`: `model_api: google-cloud/glm-5.2`; `model_base_url` deleted; header comment updated.
- `.github/workflows/ple-kit.yml`:
  - "Write local.env": the SiliconFlow dev judge (`JUDGE_BASE_URL=https://api.siliconflow.cn/v1`, `JUDGE_API_KEY=$MODEL_API_KEY`, `JUDGE_MODEL=deepseek-ai/DeepSeek-V3.2`) is written whenever `MODEL_API_KEY` is set, not only when `host_mode != true`. Required: a google-cloud entry gets no own judge (`eval/run.py:1917-1943`) and without `JUDGE_*` the judge would fall back to `MODEL_PROXY_URL` with `DEFAULT_JUDGE_MODEL = claude-opus-5-5` (`eval/run.py:114`), which the proxy does not serve.
  - Replaces the dead `host/url.json` step (old lines 84-104) with **"Start in-job model proxy (glm-5.2)"** (`if: inputs.host_mode`): writes `$RUNNER_TEMP/proxy.yaml`, starts litellm on `0.0.0.0:4000` with a random `PROXY_KEY` (`general_settings.master_key`), waits for `/health/liveliness`, appends `MODEL_PROXY_URL=http://localhost:4000` + `MODEL_PROXY_KEY` to `$RUNNER_TEMP/local.env`. Backend key is `secrets.MODEL_API_KEY` as `BACKEND_KEY` (never printed).
  - Run / Commit steps unchanged. `host/url.json` is gone; `host_mode=true` now means "use the in-job proxy". (`host_mode=false` with the google-cloud entry fails `model_server_problem`: no MODEL_PROXY_URL — as it should.)

How to apply (MainAgent, on master):
```bash
git apply artifacts_plan/patches/glm52-unblock.patch
# or: cp artifacts_plan/patches/submission.yaml.new submission.yaml; cp artifacts_plan/patches/ple-kit.yml.new .github/workflows/ple-kit.yml
uv run python -m kit validate .      # from the ple repo: ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2)
git commit -am "submission: declare google-cloud/glm-5.2 + in-job glm-5.2 proxy (SiliconFlow zai-org/GLM-5.2)"
# one-task smoke; keep host_mode=true and commit_artifacts=true
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks=<one-task-id> -f trials=1 -f attempts=1 -f commit_artifacts=true -f host_mode=true
```
then the remaining tasks in chunks as in §5.3 (≥4 dispatches of ≤355 min; ≈30 min/task; **serial** — the in-job proxy shares the SiliconFlow key/TPM quota with the judge; RESULTS.md observation 5).

Risks / notes:
- If the egress proxy cannot reach `host.docker.internal` on the runner (it is the container that gets `--add-host host.docker.internal:host-gateway`, `kit/stack.py:890-891`), fall back to `MODEL_PROXY_URL=http://172.17.0.1:4000` (Docker bridge gateway; passes `url_problem`, not loopback so not rewritten). Try `localhost` first (`eval/README.md:102`).
- After the first remote run, check `$RUNNER_TEMP/proxy.log` (or the run log) to confirm the serve container actually reached the proxy.
- Grading calls the real `google-cloud/glm-5.2`; our artifacts are produced by the same GLM-5.2 weights via SiliconFlow — no other harness change needed.
- Tried and abandoned: OpenRouter sign-up via GitHub OAuth / email. Cloudflare Turnstile on `openrouter.ai/sign-up/protect-check` fails with `[Cloudflare Turnstile] Error: 600010` on this VM, and Lex could not pass it either. No account was created; nothing to clean up.