# ARTIFACT_RUN_PLAN — v3.6 in-job proxy reachability, budget pick, smoke checklist

Owner: artifacts worker (session 38460983693620994), branch `agent/artifacts`.
Written 2026-12-18 ~14:00 +0800 against `origin/master` = `e18045c` (v3.6, `google-cloud/glm-5.2` + in-job LiteLLM proxy).
Scope: answer MainAgent's two questions for the first GLM-5.2 smoke run — (A) can the serve/tool containers reach the in-job proxy on the runner, (B) which 1–2 tasks to spend the remaining ~¥10 on and how to verify the hits.

---

## 0. TL;DR

- **Yes, reachable — no workflow change needed for the first smoke.** The only component that calls the model is the **serve container** (`serve.py`), and its env pins `HTTP_PROXY/HTTPS_PROXY/ALL_PROXY` (+ lowercase) to the stack's **egress container** with `NO_PROXY=""` (`kit/stack.py:967-978`). The egress container is created with **`--add-host host.docker.internal:host-gateway`** (`kit/stack.py:890-891`) and gets `--except host.docker.internal:4000` (`kit/stack.py:914`, from `kit/check.py:861`). So `http://host.docker.internal:4000` is resolved *inside the egress container* via `/etc/hosts` → docker host gateway → runner's litellm bound on `0.0.0.0:4000`. The serve container never has to resolve that name itself (verified with the real openai 3.26.1 / httpx2 2.18.1 client, §1.4).
- **Fallback if that fails** (only visible as `{"kind":"failed"}` lines in `egress.log`): switch `MODEL_PROXY_URL` to the Docker bridge gateway, `http://172.17.0.1:4000` (or compute it in the workflow step, §3). Passes `url_problem`, is not loopback so `model_endpoint()` leaves it alone, `--except 172.17.0.1:4000` connects directly by IP.
- **Budget pick (remaining ~¥10):** ① **footing-settlement-verification** (~¥2.6–3.2, best score 0.242) ② **les-mesh-resolution** (~¥3.8–4.0, best score 0.305). Together ≈ **¥6.5–7.5** (with a 1.3× margin ≈ ¥8.5–9.5), leaving a small buffer for judge calls. **Skip** fire (~¥7.9), engineers (~¥11), wind (¥5–7, score 0), solar (0): worst score per ¥ (§4).
- **Smoke proof**: after the run, `agent/egress.log` must show `start` line with `"exceptions": ["host.docker.internal:4000"]`, `allowed` lines `host=host.docker.internal, port=4000, reason="the evaluator's model server"`, no `refused`/`failed`; `agent/serve.log` must say `model glm-5.2`; `results.json` must show `model: google-cloud/glm-5.2`. **`proxy.log` is NOT uploaded by the current workflow** — one-line fix suggested in §5.4.

---

## 1. Reachability audit of the v3.6 chain (source + local measurements)

### 1.1 Who calls the model

| component | where it runs | calls the model? | env |
|---|---|---|---|
| `serve.py` (`serve:8765`) | container on the stack's internal `serve` network | **yes** — worker turns + verifier turns | `MODEL_API`, `MODEL_NAME=glm-5.2`, `MODEL_BASE_URL=http://host.docker.internal:4000/v1`, `MODEL_API_KEY=<random MODEL_PROXY_KEY>`, `OPENAI_BASE_URL`, `OPENAI_API_KEY` (`kit/models.py:365-372`; `serve.py:44,174-175`) + the fixed proxy env of §1.2 |
| Harbor task container (the `bash`/`read_file`/… tools) | Harbor's task container, via the relay | **no** — it only runs shell tools; all LLM calls happen in `serve.py` | — |
| rubric judge | `eval/run.py` on the **runner host** (not in a container) | yes, directly to `JUDGE_BASE_URL=https://api.siliconflow.cn/v1` (DeepSeek-V3.2) | `JUDGE_*` written by the workflow's "Write local.env" step |
| in-job litellm | runner host, `0.0.0.0:4000` | calls SiliconFlow | `PROXY_KEY` master key |

→ Only the **serve container → egress container → host:4000** hop needs to work. The Harbor task container is irrelevant for the proxy question.

### 1.2 What the serve container does with `MODEL_BASE_URL`

1. `submission.yaml` (v3.6) → `model_api: google-cloud/glm-5.2` → `Model(api='google-cloud/glm-5.2', provider='google-cloud', name='glm-5.2', base_url='')`, `allowed_hosts == []` (checked by loading the file with `kit.spec.load`).
2. Workflow appends `MODEL_PROXY_URL=http://localhost:4000` + `MODEL_PROXY_KEY=...` to `$RUNNER_TEMP/local.env`.
3. `kit/check.py:855-861` (`runtime()`): `served, hostport = model_endpoint(url)`:
   - `model_endpoint("http://localhost:4000")` → `('http://host.docker.internal:4000', 'host.docker.internal:4000')` (`kit/check.py:697-727`: `this_machine()` rewrites localhost/127.x → `host.docker.internal`).
   - `exceptions = [hostport]` → `['host.docker.internal:4000']`.
   - `models.environment()` builds `MODEL_BASE_URL=http://host.docker.internal:4000/v1` (`openai_base()` adds `/v1`), `MODEL_NAME=glm-5.2`, `MODEL_API_KEY=<proxy key>`.
4. `kit/stack.py` starts the serve container with the fixed env (`kit/stack.py:967-978`):
   `HTTP_PROXY = HTTPS_PROXY = ALL_PROXY = http_proxy = https_proxy = all_proxy = http://egress:<PROXY_PORT>`, `NO_PROXY = no_proxy = ""`, `NODE_USE_ENV_PROXY=1`.
5. `serve.py` uses `AsyncOpenAI(base_url=MODEL_BASE_URL, api_key=MODEL_API_KEY)` (`serve.py:174-175`) → openai SDK → httpx `AsyncClient(trust_env=True)` → **plain HTTP via the proxy in absolute-URI form**: `POST http://host.docker.internal:4000/v1/chat/completions HTTP/1.1` + `Host: host.docker.internal:4000`. **No local DNS lookup of `host.docker.internal` happens in the serve container.**
6. The egress container receives that request (`kit/egress.py:857-905`, non-CONNECT branch): parses `urlsplit(target)` → `host, port = host.docker.internal, 80→4000` → `Policy.decide(host, port)`:
   - `(host, port) in self.exceptions` → returns `[host], "the evaluator's model server"` (`kit/egress.py:199-200`) — note the exception path returns the **hostname**, not an IP;
   - `asyncio.open_connection(address='host.docker.internal', port=4000)` **inside the egress container**, where Docker's `--add-host host.docker.internal:host-gateway` (`kit/stack.py:890-891`) has put `<host-gateway IP> host.docker.internal` into `/etc/hosts`;
   - on success: `{"kind":"allowed", "method":"POST", "host":"host.docker.internal", "port":4000, "address":"host.docker.internal", "reason":"the evaluator's model server"}`, then `"closed"` with `bytes_up/bytes_down`.
   - The egress container is attached to both networks (`--network EGRESS_NETWORK` + `docker network connect --alias egress <serve network>`) so `egress:<port>` resolves from serve and the egress container can dial the docker host gateway. `EGRESS_NETWORK` is a **plain NAT bridge** (`docker network create`, no `--internal`: `kit/stack.py:714-724`) — it is the same default route that reached `api.siliconflow.cn:443` in v3.5 runs, so `host-gateway` (`172.17.0.1`) is reachable through it.
7. Allowlist is empty for google-cloud (`allowed_hosts == []`), so the egress `start` line will read `"allow": [], "exceptions": ["host.docker.internal:4000"]` — that line alone confirms `--except` made it in.

### 1.3 What would show up if it does NOT work

| symptom in `agent/egress.log` (downloaded with `ple-logs-<run_id>`) | meaning | fix |
|---|---|---|
| `{"kind":"refused","host":"host.docker.internal","port":4000,"reason":"host.docker.internal:4000 is not the model's endpoint"}` | `--except` missing → `MODEL_PROXY_URL` did not go through `model_endpoint()` (e.g. someone passed `-e MODEL_BASE_URL` yaml override in `submission.env`) | use `MODEL_PROXY_URL` in local.env only; `submission.yaml` v3.6 has no `MODEL_BASE_URL` in `env` |
| `{"kind":"failed","host":"host.docker.internal","port":4000,"address":"host.docker.internal","error":"[Errno -2] Name or service not known"}` (then a 502 to serve) | egress container lacks the `/etc/hosts` entry (old kit, or Docker without host-gateway) | §3 fallback: `MODEL_PROXY_URL=http://172.17.0.1:4000` |
| `{"kind":"failed", ..., "error":"[Errno 111] Connection refused"}` | DNS ok, but nothing listening on host:4000 (litellm died / bound 127.0.0.1) | check `proxy.log`: it must say `--host 0.0.0.0`; the workflow already waits on `/health/liveliness` |
| no `egress.log` file at all / `serve.log` missing | the run died before the stack started (e.g. `SetupError: model ... MODEL_PROXY_URL is not set`) | dispatch with `-f host_mode=true` |

### 1.4 Measurements done on the worker VM (2026-12-18 ~13:00–14:00 +0800)

- `uv run --project ple` → `kit.check.model_endpoint()` / `url_problem()` outputs:

  | input `MODEL_PROXY_URL` | `url_problem` | `model_endpoint` → `(served_url, hostport)` |
  |---|---|---|
  | `http://localhost:4000` | None | `('http://host.docker.internal:4000', 'host.docker.internal:4000')` |
  | `http://172.17.0.1:4000` | None | same, hostport `172.17.0.1:4000` |
  | `http://host.docker.internal:4000` | None | same, hostport `host.docker.internal:4000` |
- `kit.spec.load('submission.yaml')` → `Model(api='google-cloud/glm-5.2', provider='google-cloud', name='glm-5.2', base_url='')`, `allowed_hosts == []`.
- **openai client behaviour** (`/tmp/rv` venv: openai 3.26.1, httpx2 2.18.1): with `HTTP_PROXY=http://127.0.0.1:<port>` (+lowercase, `NO_PROXY=""`), an `AsyncOpenAI(base_url="http://host.docker.internal:4000/v1")` chat call reached the fake proxy as
  `POST http://host.docker.internal:4000/v1/chat/completions HTTP/1.1` with `Host: host.docker.internal:4000` — **absolute URI, no local DNS**. `AsyncClient.trust_env` default is True; `AsyncOpenAI._trust_env` True.
  (Note: the VM itself exports lowercase `http_proxy`, so a test must clear *both* cases before setting — the serve container sets both to the same egress URL and `NO_PROXY=""`, so this pitfall does not apply there.)
- Earlier (13:10–13:25): the workflow's two proxy steps were replayed verbatim in `/tmp/ghsim` → `MODEL_PROXY_URL=http://localhost:4000`, 48-char key, `/health/liveliness` OK, `glm-5.2` answered `Pong`, wrong key rejected. `litellm[proxy]==1.90.0` non-stream + stream + tools all fine against SiliconFlow `zai-org/GLM-5.2`.

---

## 2. Cost model — what one GLM-5.2 task costs

Pricing (SiliconFlow GLM-5.2, per MainAgent): **¥8 / M input (uncached), ¥2 / M cached, ¥28 / M output**.

`¥ = (input − cached)×8/1e6 + cached×2/1e6 + output×28/1e6`

Token counts are the worker usage recorded in `runs/*/.../results.json` (`tokens: {input, cache, output}`). GLM-5.2 may reason longer than DeepSeek-V3.2 → add a **1.3× margin**. Judge tokens are **not** recorded anywhere (`grade.log` has no token fields) but the candidates are small (2–16 KB) and 14–17 criteria → judge ≈ ¥0.1–0.5 per task on DeepSeek-V3.2.

| task | run (harness) | input | cached | output | GLM-5.2 ¥ | ×1.3 | score | score/¥ |
|---|---|---|---|---|---|---|---|---|
| les-mesh-resolution | les1 (v3.1) | 1,148,754 | 1,043,584 | 29,708 | 3.76 | 4.89 | 0.305 | 0.081 |
| les-mesh-resolution | les2 (v3.2.2) | 1,210,605 | 1,118,976 | 37,229 | 4.01 | 5.22 | 0.146 | 0.036 |
| footing-settlement-verification | foot1 (v3.2) | 766,317 | 709,504 | 25,125 | 2.58 | 3.35 | 0.097 | 0.038 |
| footing-settlement-verification | foot2 (v3.2.2) | 1,102,661 | 1,035,648 | 19,521 | 3.15 | 4.10 | 0.242 | 0.077 |
| fire-test-validation-memo | fire1 (v3.2) | 2,349,848 | 2,146,176 | 69,033 | 7.85 | 10.21 | 0.216 | 0.027 |
| fire-test-validation-memo | fire2 (v3.3, crashed @46 steps, no verifier) | 976,332 | 925,696 | 19,331 | 2.80 (partial) | 3.64 | 0.236 | — |
| engineers-estimate-check | eng1 (v3.2.2) | 3,708,593 | 3,416,448 | 69,296 | 11.11 | 14.44 | 0.065 | 0.006 |
| wind-diaphragm-shear | wind2 (v2) | 1,396,454 | 1,219,968 | 55,590 | 5.41 | 7.03 | 0 | 0 |
| wind-diaphragm-shear | wind3 (v3) | 2,252,442 | 2,038,784 | 58,309 | 7.42 | 9.65 | 0 | 0 |
| solar-supplemental-review | solar3 (v3.2.2) | 10,943 | 5,120 | 161 | 0.06 | 0.08 | 0 — crashed on 429 TPM (treated as 0/"unmeasured") | — |

Notes:
- `wind*` / `solar*` scores 0 for reasons that are 0-score tasks for this harness (wind: register precision 0.20 → voided; solar3: 429 crash) → no reason to spend on them again until something changes.
- `eng1` is 3× more expensive than foot and scored 0.065 → skip.
- `fire1` full run is ~¥8 → equals the entire remaining coupon → skip for now.
- `les` and `footing` are rubric-graded with 14 / 17 criteria; the v3.5 verifier fixes (F1–F10) target exactly the verifier failures both tasks hit (les2 "verifier FAIL ×2 with real recomputes", foot1 "verifier burned 20 steps, no verdict").
- The two les / two foot runs show run-to-run variance (±0.15 score) — cost is stable, score is not. Treat the "best" numbers as the ceiling.

---

## 3. Fallback: Docker bridge gateway instead of `host.docker.internal`

Use only if §1.3 row 2 appears. In `.github/workflows/ple-kit.yml` (MainAgent, master), the "Start in-job model proxy (glm-5.2)" step currently ends with
`echo "MODEL_PROXY_URL=http://localhost:4000" >> "$RUNNER_TEMP/local.env"`.
Replace that one line with either

```yaml
          echo "MODEL_PROXY_URL=http://172.17.0.1:4000" >> "$RUNNER_TEMP/local.env"
```

or, robust to a non-default bridge subnet:

```yaml
          GW=$(docker network inspect bridge --format '{{range .IPAM.Config}}{{.Gateway}}{{"\n"}}{{end}}' | head -1)
          echo "MODEL_PROXY_URL=http://${GW:-172.17.0.1}:4000" >> "$RUNNER_TEMP/local.env"
```

Quick edit for the simple case (line 122 of master's `ple-kit.yml`):
```bash
sed -i 's#MODEL_PROXY_URL=http://localhost:4000#MODEL_PROXY_URL=http://172.17.0.1:4000#' .github/workflows/ple-kit.yml
```
(the host-side health check `curl http://localhost:4000/health/liveliness` in the step above is unaffected — litellm binds `0.0.0.0:4000`.)

Why this works: `172.17.0.1` is not `this_machine()` → `model_endpoint()` returns it unchanged → `exceptions = ['172.17.0.1:4000']` → egress `decide()` returns `['172.17.0.1']` → `asyncio.open_connection('172.17.0.1', 4000)` direct IP (no DNS needed at all). Both `url_problem` and `model_endpoint` were run on this string (§1.4). On GitHub ubuntu runners the default bridge gateway is `172.17.0.1` — the same address `host-gateway` resolves to, so this is equivalent, just without `/etc/hosts`.

---

## 4. The pick — 1–2 tasks to run first with the remaining ~¥10

> **UPDATE 14:25 +0800 — the actual coupon balance is ¥2.8625, not ~¥10 (Main, #4).** With that, only **one** run is affordable, and even the cheapest pick (footing: raw ¥2.58 on the v3.2 run, ¥3.15 on v3.2.2) has < ¥0.3 headroom → a run that behaves like foot2 (¥3.15) runs out mid-way (credit exhausted ⇒ upstream 4xx ⇒ `Run` rc≠0 ⇒ `Commit artifacts` skipped because it has no `always()`). Decide with the balance in hand: top up first, or accept the risk for one footing run. Do **not** plan two tasks anymore. (§2's per-run ¥ table stands.)

| priority | task | why | expected ¥ (with 1.3×) | score evidence |
|---|---|---|---|---|
| **1** | `footing-settlement-verification` | cheapest rubric task; score already 0.242 on v3.2.2 (9/17 criteria) after verifier fixes; 17 criteria | **¥3.4–4.1** | 0.097 (v3.2) → 0.242 (v3.2.2) |
| **2** | `les-mesh-resolution` | highest score ever (0.305, 5/14 on v3.1); dipped to 0.146 only through verifier recompute disputes that v3.5 fixes; 14 criteria | **¥4.9–5.2** | 0.305 (v3.1) → 0.146 (v3.2.2) |

Total: **≈ ¥8–9.5** with margin (¥6.6–7.2 without) → fits the ~¥10 coupon with ~¥1–2 left for judge calls (¥0.1–0.5 each).
If only one run is affordable after seeing the first bill, the order is footing → les.

Serial only (`trials=1 attempts=1`, one task per dispatch): the in-job proxy shares the SiliconFlow key/TPM quota with the judge; concurrent runs killed solar3 with 429 (`RESULTS.md` observation 5).

Dispatch template (MainAgent; this worker does not dispatch):
```bash
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks=footing-settlement-verification -f trials=1 -f attempts=1 \
  -f commit_artifacts=true -f host_mode=true
```

---

## 5. Smoke checklist (one task, `host_mode=true`, `commit_artifacts=true`)

### 5.1 Before dispatch
- [ ] `git fetch origin && git show origin/master:submission.yaml | grep model_api` → `google-cloud/glm-5.2`
- [ ] `git show origin/master:.github/workflows/ple-kit.yml | grep -c "Start in-job model proxy"` → 1
- [ ] No other eval workflow is in_progress (`gh run list -R ijok86037-cyber/ple-harness --workflow ple-kit.yml -L 3`) — **serial**
- [ ] `trials=1 attempts=1`

### 5.2 While the job is running (Actions log, within the first ~2 min)
- [ ] Step "Write local.env" → `local.env keys: MODEL_API_KEY HF_TOKEN JUDGE_BASE_URL JUDGE_API_KEY JUDGE_MODEL`
- [ ] Step "Start in-job model proxy (glm-5.2)" → `model proxy ready on 0.0.0.0:4000 (glm-5.2 -> SiliconFlow zai-org/GLM-5.2)` (if it exits 1, the tail of `proxy.log` is printed in the step)
- [ ] Step "Run" starts; no `SetupError: model` line

### 5.3 After the run: download and check the three logs
```bash
gh run download <run_id> -R ijok86037-cyber/ple-harness -n ple-logs-<run_id> -D runs/glm-<task>
D=$(echo runs/glm-<task>/ple-logs-*/ple/runs/*/attempt1/jobs/dev/*/agent)
head -1 "$D/egress.log"                                        # start line
grep -c '"kind": "allowed"' "$D/egress.log"
grep '"host": "host.docker.internal"' "$D/egress.log" | head -3
grep '"kind": "refused"\|"kind": "failed"' "$D/egress.log"    # must be empty
head -3 "$D/serve.log"
R=$(echo runs/glm-<task>/ple-logs-*/ple/runs/*/results.json)
python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(d['model'],d['score'],[t['tokens'] for t in d['tasks']])" "$R"
```

Pass = ALL of:
0. Quick way: `python3 artifacts_plan/verify_smoke.py runs/glm-<task>` runs checks 1–5 below and prints `VERDICT: PASS|FAIL` (exit 0/1); `--hostport 172.17.0.1:4000` if the gateway fallback was used.
1. `egress.log` line 1 ≈ `{"kind": "start", "allow": [], "exceptions": ["host.docker.internal:4000"], "forward": "serve:8765"}` → proves the exception reached the egress container.
2. ≥ 1 line `{"kind": "allowed", "method": "POST", "host": "host.docker.internal", "port": 4000, "address": "host.docker.internal", "reason": "the evaluator's model server"}` followed by `"closed"` with `bytes_down > 0` → proves the serve container's model calls went through the egress proxy to litellm.
3. No `"kind": "refused"` and no `"kind": "failed"` lines.
4. `serve.log` header: `task: workdir ..., model glm-5.2, 1 MCP server(s)` (old runs say `model deepseek-ai/DeepSeek-V3.2`).
5. `results.json`: `model == "google-cloud/glm-5.2"`, task `status == "ok"`, `score > 0` (or a rubric score present), `tokens.output > 0`.
6. Optional: Actions log "Run" step has no retry-ladder warnings; `commit_artifacts` step pushed `artifacts/<task>/...` to master.

### 5.4 `proxy.log` — NOT uploaded today
`Upload logs` does not include `${{ runner.temp }}/proxy.log`; it only exists on the runner. If per-request LiteLLM lines are wanted (status, model, duration, token usage), MainAgent can add ONE of:
- `${{ runner.temp }}/proxy.log` to the `Upload logs` `path:` list (it will land next to `ple_run.log` in the artifact), or
- a step after Run: `- name: Proxy log tail` / `if: always()` / `run: tail -c 4000 "$RUNNER_TEMP/proxy.log" || true`.

Without it, items 1–5 above already prove proxy hits; `proxy.log` only adds the litellm-side request lines.

---

## 6. Housekeeping notes for MainAgent
- `artifacts_plan/patches/*.new` and `glm52-unblock.patch` were the pre-merge drafts. **`origin/master` `e18045c` is authoritative now**; the only drift is the `host_mode` description line (master kept the old wording) and the `Commit artifacts` step (master added `git pull --rebase origin master`). Do **not** re-apply the patch on master.
- After the smoke, we should read the actual SiliconFlow bill (token usage) once to recalibrate the ×1.3 margin before deciding on the second task.
- This worker's next steps if asked: (a) re-run the checklist on the downloaded smoke logs, (b) if §1.3 row 2 fires, prepare the gateway fallback patch on `agent/artifacts`.
---

## 7. Runbook (added 14:25 +0800): after solar4 `50228665200` finishes — artifacts acceptance & master merge

State at write time: `origin/master` = **`8cd2b7e`** (PR #7 writeup merged; `writeup/` present), **no `artifacts/` on master** (`git ls-tree origin/master artifacts` → nothing; `uv run python -m kit artifacts <master snapshot>` → `rc=1`, `no artifacts folder: 0 of 29 dev tasks usable, 29 missing`, `REFUSED`). solar4 was dispatched at 04:58Z from `b22c8ed` (v3.4): its `submission.yaml` was `openai-compatible/deepseek-ai/DeepSeek-V3.2`, task `solar-supplemental-review`. Every earlier run's `Commit artifacts` step ended `skipped` (commit_artifacts defaults to false) → solar4 is expected to push **nothing** to master.

### 7.1 The moment solar4 completes (any duty session)

1. `gh run view 50228665200 -R ijok86037-cyber/ple-harness --json status,conclusion,updatedAt` → `completed`.
2. **Did it touch master?** `git fetch origin && git log origin/master --oneline -5 | grep "dev artifacts"`:
   - expected: **no match** → nothing to merge from solar4; go to 7.1.3.
   - if a commit `dev artifacts: solar-supplemental-review` (github-actions[bot]) appears: **reject it** — it was made by the v3.4 harness (`b22c8ed`) with `model_api: openai-compatible/deepseek-ai/DeepSeek-V3.2`, not the declared `google-cloud/glm-5.2` (same reason `agent/artifacts-recover` fb80ff8 cannot merge — `fixes/v36_compliance_review.md` §4; `docs/rules.md` fair play). Main: `git revert --no-edit <sha> && git push origin master`, and record it in #4.
3. Download + read (update `RESULTS.md` row and report score + token spend in #4, per the 13:55 duty rules):
   ```bash
   gh run download 50228665200 -R ijok86037-cyber/ple-harness -n ple-logs-50228665200 -D runs/solar4
   R=$(ls runs/solar4/ple-logs-50228665200/ple/runs/*/results.json)
   python3 -c "import json;d=json.load(open('$R'));print(d['score'],d['complete']);[print(t['id'],t['status'],t['score'],t['tokens']) for t in d['tasks']]"
   ```
   plus `.../attempt1/jobs/dev/solar-supplemental-review__*/verifier/grade.log` / `grade.json` (criteria + weighted points).
4. **solar4 artifacts verdict: NOT usable.** Do not try to recover or merge them into `artifacts/` (wrong harness + wrong model_api). solar4's only outputs are the RESULTS row, the writeup material and the logs.

### 7.2 What can actually put `artifacts/` on master — the glm-5.2 smoke

Only a run on current master (≥ `e18045c`; `submission.yaml: google-cloud/glm-5.2`) with `-f commit_artifacts=true` may commit `artifacts/` (the workflow pushes it itself, §5/§4 command). Before dispatch:
- balance: ¥2.8625 (14:25) → see the §4 UPDATE: one footing run, may run dry; serial (`gh run list ... -L 3` must show nothing `in_progress`).
- **freeze master from dispatch until the `dev artifacts:` commit lands.** `harness` provenance is the working tree at run start (`eval/run.py:3201` → `export.provenance`), so any commit in between — even `RESULTS.md` / `writeup/*.md` — makes `kit artifacts` warn `the harness changed after these artifacts were made` (`kit/artifacts.py:2924`; only `README/LICENSE/CHANGELOG` count as docs-only). `artifacts/` itself is excluded from the digest (`bundle_excluded`), so the workflow's own `dev artifacts:` commit does not invalidate it.

### 7.3 Accepting the smoke run's artifacts (after `gh run view <id>` says completed)

1. `gh run download <id> -R ijok86037-cyber/ple-harness -n ple-logs-<id> -D runs/glm-footing` then `python3 artifacts_plan/verify_smoke.py runs/glm-footing` → must print `VERDICT: PASS` (+ `est_GLM-5.2=¥…`). *(verify_smoke.py is on `agent/artifacts` (4e2b085) only; if master has not merged that branch yet, use `git show origin/agent/artifacts:artifacts_plan/verify_smoke.py > /tmp/verify_smoke.py`.)*
2. The workflow pushed the artifacts itself: `git fetch origin && git log origin/master --oneline -4` → expect `dev artifacts: footing-settlement-verification` by `github-actions[bot]`; `git show --stat HEAD`.
   - Missing? Read the `Commit artifacts` step log: `no artifact changes`, or `Run` failed → step skipped (it has no `always()`), or push rejected. Do not hand-write artifacts — fix the cause and re-dispatch.
3. Validate on a **clean snapshot of origin/master** (do not validate on your working branch):
   ```bash
   mkdir -p /tmp/ple-verify && git archive origin/master | tar -x -C /tmp/ple-verify
   cd ple && uv run python -m kit artifacts /tmp/ple-verify      # expect rc=0, "1 of 29 dev tasks usable" (was: rc=1, 0 of 29, REFUSED)
   uv run python -m kit validate /tmp/ple-verify                 # expect: ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2); egress none
   python3 ../ple-harness/fixes/verify_artifacts.py /tmp/ple-verify   # fixes worker's A–E (model_api match, tree == manifest.harness.tree, dirty=false, payload) — on agent/fixes e2b2ac6 (not yet on master)
   ```
   - Expect **no** `the harness changed after these artifacts were made` warning (master was frozen). If present → the run's tree differs from current master; record it in #4 (warning, not refusal) and decide whether to re-run (cost) or accept.
   - `artifacts/manifest.json`: `harness.model_api == "google-cloud/glm-5.2"` and `harness.tree` equals the current worktree digest (`verify_artifacts.py` checks C/D).
4. **Merge = the workflow's own push.** Nothing manual: confirm `git merge-base --is-ancestor <dev-artifacts-sha> origin/master` (exit 0) and that its parent is the master at dispatch.
5. Close-out: report in #4 (run id, score, tokens→¥, `verify_smoke` VERDICT, `kit artifacts` / `kit validate` output, artifact commit sha); ping assist to add the run row, QA to run `qa/FINAL_QA_CHECKLIST.md`. **After that master is frozen** (any later commit → "harness changed" warning); per QA ② the final 40-char SHA goes in the Kaggle Project Description only.

### 7.4 If the smoke fails before it can export artifacts (e.g. credit runs out mid-run)
- `Run` rc≠0 → `Commit artifacts` is skipped (no `always()`, workflow L149) → master unchanged, nothing to accept, no partial artifacts committed.
- `Upload logs` has `if: always()` (L172) → the ple-logs still download; run `verify_smoke.py` for the diagnosis (egress.log / serve.log separate a proxy-path failure from an upstream 4xx/429).
