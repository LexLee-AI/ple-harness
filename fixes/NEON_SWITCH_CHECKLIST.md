# 换 neon 合规清单（D-01 回执）

- 分支：`agent/stage2-neon-fixes`（基于 master `018016f` = PR #16 / `2586a97` 的 D-01）
- 对象：`submission.yaml` 声明 `model_api: google-cloud/gemini-4-neon`
- 回执四项：① 头注释 dev 替身口径；② artifacts 口径；③ serve.py / workflow 的
  gemini-4-neon 路径；④ Stage 2 注意点。末尾附：writeup 过期点、本分支改动、测试记录。

## 0. 结论速览

| # | 问题 | 结论 | 状态 |
|---|------|------|------|
| ① | submission.yaml 头注释 dev 替身口径 | **要小改**：`Stage 2 alone is served that model and its judge` 不实（官方 rubric judge 是 Claude Opus 5.5）；`lowers it once it learns`、`the room the server reports` 两处措辞不准；补 `-f model_alias=gemini-4-neon` 前提。别名 `gemini-4-neon` / `gemini-4-neon-judge` 本身**正确，保留** | 已改（本分支） |
| ② | artifacts 口径 | `eval/run.py` 记的 `manifest.harness.model_api` **就是 submission.yaml 的 `model_api`**（与上游实际是谁无关）→ 终版 29 题 run 必须在**带 neon submission.yaml 的检出**上跑，别名传 `gemini-4-neon`；重跑前 `verify_artifacts.py` 的 B/C2/E/F FAIL 是**预期**；harness tree 覆盖全仓 tracked 文件 → writeup/docs 要在终版导出**之前**定稿 | 清单见 §2；verify_artifacts 已改语义 + 新增 F |
| ③ | serve.py / workflow 对 gemini-4-neon 的路径 | thought signature ✓（已补单测钉住）；cache ✓（不插 cache_control）；reasoning_effort ✓（默认 high）；65536 ✓；**200000 有 bug（已修）**：学到 1M 窗口时 `compact_at()` 返回 262144 把 200000 顶掉；workflow 的 `model_alias` 默认 `gemma-4-26b` 等旧默认值已改 | serve.py/workflow 已改 |
| ④ | Stage 2 注意点 | 见 §4（judge、v4-serve 合并冲突、target_branch、freeze 顺序） | 见 §4 |

---

## ① submission.yaml 头注释：dev 替身口径

**要改的地方（master `018016f` 原文 → 新文，均在本分支 `submission.yaml`）**

1. `Stage 2 alone is served that model and its judge;` → 不实。
   `eval/README.md:27-28`：`JUDGE_MODEL` 默认 `claude-opus-5-5`，"The benchmark leaderboard
   grades with Claude Opus 5.5, which other judge models only approximate."
   → Stage 2 只有**被测模型**是 neon；rubric 判分是官方 judge（Claude Opus 5.5）。
   新文：`Stage 2 serves the declared model to the harness; rubric tasks are graded by
   the official judge (Claude Opus 5.5, eval/README.md).`
   本地/CI 走 `<alias>-judge` 只是替身近似（`eval/README.md:29-32`：走 `MODEL_PROXY_URL`
   时 `eval/run.py` 请求 `<model>-judge`，用模型标准默认 reasoning effort）。
2. `COMPACT_AT_TOKENS 200000 - compaction trigger; serve.py lowers it once it learns the
   server window` → 实际是**上限**：未知窗口或 1M 窗口都保持 200000，只有学到的窗口
   `window - room - 1024 < 200000` 才下压（`Agent.compact_at`，见 §3.5）。已改为
   "an upper bound: serve.py only lowers it when the learned window cannot hold it plus
   the output ceiling"。
3. `MAX_OUTPUT_TOKENS … serve.py clamps every request to the room the server reports`
   → serve.py 不会「报告」窗口：`context_window` 默认为 None（`output_limit()` 此时
   直接用 65536），只有 400 报错文案命中 `WINDOW_RE`/`PROMPT_RE`（`learn_context`，
   serve.py:159-177, 2221）才学到。已改为 "the learned window leaves"。
4. 补 `with \`-f model_alias=gemini-4-neon\``：本地/CI 代理必须以 submission 的 `<id>`
   （=`MODEL_NAME`，`kit/models.py environment()`）为别名，否则 harness 第一句就
   model-not-found；而且 workflow 的别名决定 manifest 记什么（见 §2）。
5. 别名口径 `gemini-4-neon` / `gemini-4-neon-judge` ← `nvidia/nemotron-3.5-lightning-30b-a3b`
   **保留不改**（D-01 已定）。

**证据**：`cd work/ple && .venv/bin/python -m kit validate ../neonfix`
→ `ok: lex-ple-harness, google-cloud/gemini-4-neon (Gemini 4 Neon); egress none`

---

## ② artifacts 口径（rules.md → 我们的操作）

**规则原文**（`work/ple/docs/rules.md:62-65, 72`）：

> Your committed `artifacts/` must be exported by `eval/run.py` from the harness you
> submit, running the `model_api` declared in `submission.yaml`. Re-running individual
> dev tasks and exporting their results is fine, but do not create or edit files in
> `artifacts/` by hand, with another harness, or with another model.
>
> The `model_api` in `submission.yaml` must match the model your harness actually calls.

**导出机制（读源码确认）**：`eval/run.py` 取 `sub.name, sub.model.api` →
`export.provenance(entry, name, model)` 写 `manifest.harness.model_api`
（`kit/export.py:113,127`）。→ **manifest 里记的是 submission.yaml 的 `model_api`**，
所以：在含 neon submission.yaml 的检出上跑，manifest 自动记
`google-cloud/gemini-4-neon`（上游实际是 dev 替身，writeup 必须如实披露，见 §2.4）。

### 2.1 终版 29 题 run 参数（`gh workflow run ple-kit.yml`，由总指挥 dispatch）

```bash
gh workflow run ple-kit.yml --repo ijok86037-cyber/ple-harness --ref master \
  -f command=eval \
  -f target_branch=<带 neon submission.yaml + 新 harness 的分支，见 2.2> \
  -f model_alias=gemini-4-neon \
  -f upstream_url=https://integrate.api.nvidia.com/v1 \
  -f upstream_model=nvidia/nemotron-3.5-lightning-30b-a3b \
  -f tasks=<29 题逗号列表，见 2.3> \
  -f shards=5 \
  -f commit_artifacts=false \
  -f extra="--trials <N> --attempts <N>"   # 按 eval 需要
```

- `model_alias` 本分支起默认已是 `gemini-4-neon`（显式写更稳）。
- `upstream_url` 选 NVIDIA Build（`https://integrate.api.nvidia.com/v1`，key = secret
  `LOCAL_MODEL_KEY`）或 Kaggle llama-server 隧道；`upstream_model` 填上游自己的模型 id
  （NVIDIA）或 `--alias`（llama-server）。
- `commit_artifacts=false`（分片时）；5 个 job 各上传 `ple-artifacts-<run_id>-s0..s4`，
  下载后用 `tools/merge_shards.py` 合并（2.4）。

### 2.2 `target_branch` 陷阱（**要 lead 拍板**）

workflow 的 `actions/checkout` 用 `ref: ${{ inputs.target_branch }}`（`.github/workflows/ple-kit.yml:79`）
—— checkout 的是 **target_branch，不是 master**。现状：

| 分支 | submission.yaml | manifest | 说明 |
|---|---|---|---|
| `master` `018016f` | `gemini-4-neon` | 旧 run13：`google-cloud/glm-5.2`、1 题 footing reward 0、0 files、tree `0b21cbf0d909…` | 不能直接交 |
| `origin/stage2-artifacts` `164c3be` | `gemma-4-26b` | `gemma-4-26b`、29 题、tree `0b139397284c…`、dirty False | 旧 Route A 产物，非 master 祖先 |

→ 直接在默认 `target_branch=stage2-artifacts` 上跑 neon：manifest 会记
`gemma-4-26b`（因为该分支的 submission.yaml 还是 gemma），harness.tree 也不是 master 的。
**建议**：从最新 master（合入本分支后）新建分支如 `stage2-artifacts-neon`（或把
`stage2-artifacts` 重置/更新到 master），把它作为 `target_branch`；29 题全重跑
（`eval/run.py` 的导出是**合并**语义 `export.into_entry`：替换跑过的题、保留其它题目录
并合并 manifest → 旧的旧 tree 题会留成 stale，必须 29 题全覆盖）。

### 2.3 29 题 dev id（必须显式传，`shards>1` 时尤其）

workflow 的 Shard selection：`if [ "$INPUT_COMMAND" != "eval" ] || [ "${SHARDS:-1}" = "1" ]; then … exit 0; fi`，
shards>1 时对 `INPUT_TASKS` split 轮转 → **tasks 为空时每个 shard 都 `skip=1`**。

```
data-hall-mep-routing,fire-test-validation-memo,data-hall-mep-routing-offset,eor-review-corrections,foundation-strategy,landscape-sheet-revision,data-center-site-model,engineers-estimate-check,footing-settlement-verification,solar-supplemental-review,solar-witness-test-package,frame-extension-method,fire-solve-convergence,les-mesh-resolution,mv-conveyance-study,data-hall-device-takeoff,division-26-specifications,heat-rejection-life-cycle-cost,cooling-water-flush-plan,wind-diaphragm-shear,seismic-diaphragm-shear,roof-deck-design,fill-compaction-acceptance,shoring-design-verification,emergency-spillway-check,pre-application-capacity-response,permission-to-operate-memo,backfeed-energization-reply,lv-cable-sizing
```

（`work/ple/eval/dev_set.yaml` 29 条 `^- id:`，已核对 29 个。）

### 2.4 合并与验收

```bash
# 1) 下载 5 个 artifact 到 shards/（每个解包成 <name>/artifacts/…）
gh run download <run_id> --repo ijok86037-cyber/ple-harness -D shards
# 2) 干跑看清单
python3 tools/merge_shards.py --shards shards/ --out artifacts_merged/ --dry-run --expect 29
# 3) 真合并（校验每题 tree 一致、拒收空目录）
python3 tools/merge_shards.py --shards shards/ --out artifacts_merged/ --expect 29
# 4) 把 artifacts_merged/ 写回 target_branch 的 artifacts/ 并提交（由 lead 做）
# 5) 验收（在最终提交 commit 上）
python3 tools/verify_artifacts.py <checkout> --expect-tasks 29
../ple/.venv/bin/python -m kit artifacts <checkout>
```

**`verify_artifacts.py` 新语义（本分支）**

- B：`manifest.harness.model_api` **必须等于**声明的 `model_api`；`--allow-model-mismatch`
  降为 WARN，**只给中间态用**，终版验收不带这个 flag（文案已改为
  `interim only: re-export with the declared model_api (-f model_alias=<id>) before submitting`）。
- **新增 F**：`HEAD` 的 harness digest == `manifest.harness.tree`。算法与
  `kit.artifacts.harness_tree` 一致（`git ls-tree -r -z HEAD`，排除 `.env`、`.git/`、
  顶层 `(dev[-_]?)?artifacts?`、`runs/*/artifacts`；对余下 blob 按 path 排序
  `sha256("<mode> <sha> <path>\n")`）。实测对 `work/neon`（`018016f`）：
  `head_tree = 1f36ff941ee60f61ebc674b62635a49baa3b9042a0e31a1aecc74f91b51610ed`，与 kit
  自己算的一致（n=67）。git 不可用时只 warn。
- 其余 A/C/C2/D/E 不变。

**重跑前（master `018016f` / `work/neon`）的预期输出——FAIL 属预期**：

```
$ python3 tools/verify_artifacts.py .        # 在 018016f 上（未含本分支 F 项时 F 行没有）
  ok   A submission.yaml model_api: google-cloud/gemini-4-neon
  FAIL B manifest.harness.model_api: 'google-cloud/glm-5.2' vs declared 'google-cloud/gemini-4-neon'
  ok   D manifest.harness.dirty: False
  FAIL F HEAD harness tree == manifest.harness.tree: HEAD 1f36ff941ee6 vs manifest 0b21cbf0d909
  ok   C every task tree == manifest.harness.tree: 1 task(s)
  FAIL C2 dev task coverage: 1 of 29 dev task(s) in the manifest
       footing-settlement-verification: 0 file(s), final_message
  FAIL E every dev task has a payload: 1 of 29 usable
VERDICT: FAIL

$ ../ple/.venv/bin/python -m kit artifacts ../neon
artifacts/: 1 of 29 dev tasks usable, 28 missing
warning: the harness changed after these artifacts were made (...)
```

**harness tree 覆盖全仓 tracked 文件（重要）**：`kit/artifacts.py:2410 harness_tree` /
`_harness_rows`：除 `.env`、`.git/`、顶层 `(dev[-_]?)?artifacts?`、`runs/*/artifacts`
外**全部计入**（`writeup/`、`tests/`、`.github/`、README、`submission.yaml` 注释都算；
`artifacts/` 目录本身不进 digest）。→ **终版导出之前**把 writeup、docs、tests、
submission.yaml 注释全部定稿并提交；导出之后**任何** tracked 文件改动都会让 F FAIL、
`kit artifacts` 报 "the harness changed after these artifacts were made"。
（kit 只 warning 不拒，但 `docs/artifacts.md:236-240` 要求提交 commit 的 digest 匹配。）

**建议执行顺序**：writeup/docs 定稿 → 合 master（含本分支 + v4-serve）→ 建
`stage2-artifacts-neon`（从 master）→ 29 题 5 shard 跑 → `merge_shards.py` 合并 →
提交 artifacts 到该分支 → 在该 commit 上 `verify_artifacts.py` 全 ok + `kit artifacts` 无
warning → lead 合回 master。

---

## ③ serve.py / workflow 对 gemini-4-neon 的路径审计

### 3.1 环境变量（无需改）

`serve.py` 只读 `MODEL_BASE_URL` / `OPENAI_BASE_URL`、`MODEL_API_KEY` / `OPENAI_API_KEY`、
`MODEL_NAME` / `OPENAI_MODEL`（`tests/test_stage2_env.py` 6 OK；`tests/stage2_smoke.py`
用**仅评测注入变量**启动 serve.py 过 smoke）。`kit/models.py environment()` 对
`google-cloud/*` 不注入 base_url/key（Stage 2 注入）。无 SiliconFlow / LiteLLM 依赖。

### 3.2 Thought signatures ✓（已补单测）

- `CALL_FIELDS={"index","id","type","function"}` / `FUNCTION_FIELDS={"name","arguments"}`
  （serve.py:195-196）；`extra_fields(part, CALL_FIELDS)` 取 `model_extra`（含
  `extra_content`）；`Reply.add_call` 里 `call["extra"] = merged(call["extra"], …)`
  （serve.py:1141）；`Reply.message()` 里 `{**c["extra"], "id":…, "type":"function",
  "function":{…}}`（serve.py:1171 起）→ `extra_content.google.thought_signature`
  原样回到 assistant tool_call 上。
- 新增 `tests/test_thought_signature.py`（离线，真 openai SDK 类型
  `ChatCompletionChunk.model_validate`）：4 用例 PASSED —— ① signature 回到
  `Reply.message()` 的 tool_call 且 JSON 往返保持；② 只在第一个 delta 上时不重复；
  ③ signature 在后续 delta 才到时仍落到同一 call（首值不被覆盖）；④ 普通 OpenAI
  tool_call 不多出 `extra_content`。**改前 master tests 无此用例（grep `extra_content`
  tests = 0）**。
- 尾部 `finish_reason=="length"` 且 content 空无 tool_calls → 走截断续写（上一轮已合
  `f6659ce`，`tests/test_reasoning_reply.py`）。

### 3.3 Cache ✓（无需改）

`CACHE_MARK = "claude" in MODEL.lower()`（serve.py:84）→ neon 为 False → 不插
`cache_control`。`docs/models.md:150-151`：Claude 要显式 cache breakpoint；
"Gemini, OpenAI, and vLLM cache prefixes automatically."

### 3.4 reasoning_effort ✓（无需改）

- `EFFORT = os.environ.get("REASONING_EFFORT") or ("max" if any(m in MODEL.lower() for m in
  MAX_EFFORT_MODELS) else "high")`，`MAX_EFFORT_MODELS=("claude","glm","gpt-6","deepseek-v4")`
  → neon 为 `high`；submission env 也写 `REASONING_EFFORT=high`。
- `docs/models.md:158-164`：Google 模型不指定 reasoning level 时默认最高档——Claude/GLM
  是 `max`，**Gemini 是 `high`**。`docs/models.md:166-170`：Gemini 4 的 thinking level
  是 `low`/`medium`/`high`（`MAX` 反而更差）→ 我们的 `high` 正确。
- 400 自愈：`drop_effort()`（文案含 `reasoning[._\s-]?effort` 时置空）。
- judge 别名 `<alias>-judge` 走模型标准默认档（`eval/README.md:29-32`）。

### 3.5 65536 / 200000

- `MAX_OUTPUT_TOKENS=65536`（submission env）→ `output_ceiling`；`output_limit() =
  min(output_ceiling, room())`，`room = context_window - prompt_tokens - CONTEXT_MARGIN`
  （`CONTEXT_MARGIN=1024`，`MIN_OUTPUT=1024`），未知窗口时直接 65536；`shrink_output()`
  在 400 时降 ceiling。`docs/models.md:171-173`：65,536 输出 / 1,048,576 窗口（输入、思考、
  输出共享）。✓
- **200000 的 bug（已修）**：master `compact_at()` 是
  `max(window//4, min(COMPACT_AT_TOKENS, window - room - CONTEXT_MARGIN))` → 一旦学到
  1,048,576 窗口（`fits≈1,048,576-4096-1024`）返回 `max(262144, 200000) = 262144`，把提交的
  200000 顶掉，压缩触发点变成窗口的 1/4。按 d32466a 改为
  `fits = window - room - CONTEXT_MARGIN; floor = min(COMPACT_AT_TOKENS, window // 4);
  return max(floor, min(COMPACT_AT_TOKENS, fits))` → 未知窗口 / 1M 窗口 = 200000；只有窗口
  装不下（fits < 200000）才压到 `max(min(200000, window//4), fits)`。
- 新增 `tests/test_compact_budget.py`（读 submission.yaml 的 env）：
  `200000 + 65536 + 1024 = 266560 <= 1048576 (headroom 782016)`，5 用例 PASSED
  （`test_entry_declares_gemini_and_fits_its_window`、`test_gemini_window_keeps_the_configured_trigger`、
  `test_smaller_window_shrinks_but_stays_above_a_quarter`、
  `test_unknown_window_uses_the_configured_trigger`、`test_window_smaller_than_output_still_leaves_room`）。
  回退 serve.py 复测：`FAIL test_gemini_window_keeps_the_configured_trigger: 262144`（1 FAILED）。

### 3.6 workflow（`.github/workflows/ple-kit.yml`，本分支已改）

| 位置 | 旧 | 新 |
|---|---|---|
| `inputs.model_alias` | 默认 `gemma-4-26b` | 默认 `gemini-4-neon`；描述 "must equal the `<id>` of model_api in submission.yaml" |
| `inputs.upstream_model` | 默认 `gemma-4-26b`，描述 Kaggle llama-server | 默认 `nvidia/nemotron-3.5-lightning-30b-a3b`；描述 NVIDIA Build 模型 id 或 llama-server `--alias` |
| `inputs.upstream_url` | 只写 Kaggle 隧道 | 写 NVIDIA Build 基址或 cloudflared 隧道 |
| `inputs.tasks` | — | 描述加 "(shards > 1 needs the explicit list)" |
| 头部注释 1–24 行 | 旧 Route A 口径（"29/29 后切回 neon"） | 重写：D-01 声明 neon、两条别名、`target_branch` 必须带 neon submission、shards 陷阱、local.env 键 |
| 代理步骤注释 160–168 行 | "Dev submission.yaml = google-cloud/gemma-4-26b … After 29/29 the lead switches back" | 改为 D-01 默认 `gemini-4-neon` 口径 |
| 代理步骤名 / 上游 fast-fail 文案 | "self-hosted open-weight upstream" / "Kaggle tunnel/model server…" | "dev upstream stand-in" / "upstream model server is not answering (check upstream_url, upstream_model and LOCAL_MODEL_KEY)" |
| Unit tests 步骤 | 无新测试 | 追加 `tests/test_compact_budget.py`、`tests/test_thought_signature.py` |

工作流内已无 `gemma` 字样（grep 0）；YAML 解析通过。`python3 -c yaml.safe_load` ok。

---

## ④ Stage 2 注意点

1. **Stage 2 注入**：评测代理注入 `MODEL_BASE_URL` / `OPENAI_BASE_URL`、`MODEL_API_KEY` /
   `OPENAI_API_KEY`、`MODEL_NAME=gemini-4-neon`，屏蔽自定义 key、外部模型服务器、联网搜索。
   serve.py 只读这些变量 ✓；workflow 里的 LiteLLM 只是本地/CI dev 回路，Stage 2 不经过它。
2. **容器约束**：2 CPU / 4GB RAM / 6h；`/opt/harness` 只读（venv 装到 `/opt/harness/venv`）；
   安装 30min 内（`uv venv --python 3.12 /opt/harness/venv && uv pip install -r requirements.txt`）；
   `serve.py` 120s 内绑 `0.0.0.0:$PORT` 并过 smoke test → `stage2_smoke.py` OK（见测试记录）。
3. **官方 judge 是 Claude Opus 5.5**（`eval/README.md:27-28`）；本地/CI 的
   `<alias>-judge`（nemotron）只是近似替身。writeup 不得写 "that model and its judge"。
4. **v4-serve（`agent/v4-serve` @ 966af62）合并注意**：只改 serve.py（+1691 行）/tests/
   analysis，不动 submission.yaml/workflow/verify_artifacts；它的 `compact_at` 仍是
   旧式 → 合并时保留本分支的 `compact_at`（或 rebase 后重跑
   `tests/test_compact_budget.py`）。v4 合入后 harness.tree 必变 → 终版导出必须在 v4 合入后。
5. **harness.tree 全仓覆盖**：终版导出后不要动任何 tracked 文件（writeup 图/表/数字都算）。
6. **artifacts 不能手改**（rules.md）；`--allow-model-mismatch` 不能用于终版验收。
7. **workflow `Commit artifacts` 无 `shards == 1` 守卫**（master 现状；旧 `agent/ple-kit-shard-fix`
   分支有但未合）→ 分片跑时**务必** `commit_artifacts=false`，否则 5 个 job 会互相 push
   冲突/半成品。本分支未改该步骤（超出本轮范围）。
8. **时间线**（WIN_PLAN）：12/30 code freeze → 1/5 23:59 UTC 截止；回滚线 12/22 前可退回
   `google-cloud/gemma-4-26b`（用户费用红线：不准硅基流动、不 dispatch 付费 eval）。

---

## 5. writeup / 文档过期点（**我不改**，交 writeup worker / lead；改完要在终版导出前）

| 文件 | 行（约） | 现状 | 改法 |
|---|---|---|---|
| `writeup/WRITEUP.md` | 29 | 别名写 `gemma-4-26b` / `gemma-4-26b-judge` | `gemini-4-neon` / `gemini-4-neon-judge` |
| `writeup/WRITEUP.md` | 33 | "The artifacts were not generated on the declared model (§6) — Stage 2 alone is served `google-cloud/gemma-4-26b` and its judge" | 删整段，改为「artifacts 由 eval/run.py 在本提交 harness 上以声明 `google-cloud/gemini-4-neon` 导出；rubric 由官方 judge（Claude Opus 5.5）判分；dev 数值来自 dev 替身上游，不代表 Stage 2」 |
| `writeup/WRITEUP.md` | 60 | "Dev artifacts were not generated by the declared `google-cloud/gemma-4-26b` … `gemma-4-26b-judge` … the declared model runs only on the official Stage-2 server" | 同上重写 |
| `writeup/KAGGLE_PACK.md` | 84 / 115 / 166 / 167 | 同上 gemma 口径 | 同上 |
| `writeup/make_architecture_s2.py` | 77 / 88 | 图里文字 `gemma-4-26b` | `gemini-4-neon`（或 "gemini-4-neon (dev: nemotron)"）后重出图 |
| `writeup/make_sweep_figures.py` | 101 / 160 | 同上 | 同上 |
| `RESULTS_S2.md` | 10-11 | 同上 | 如实写「dev 替身」 |
| `artifacts_plan/STAGE2_RUNBOOK.md` | 全文 | “声明模型 gemma-4-26b（不切回 gemini-4-neon）”、`bash /tmp/ple_merge.sh`（不存在）、五路分片命令无 `model_alias` | 改用 §2.1 命令 + `tools/merge_shards.py`，或标注作废旧路线 |
| `artifacts_plan/PLAN.md` | 全文 | 旧规划 | 标注作废，指向本清单 |
| `tools/verify_artifacts.py` | docstring / B / `--allow-model-mismatch` 文案 | Route A 口径（dev=gemma，终版=neon） | **本分支已改** |

（writeup 里凡说 "dev artifacts were made with gemma / another model" 的「坦白段」都要删：
D-01 之后 artifacts 必须就是声明模型导出的；要披露的是「上游是替身、分数不代表官方 Stage 2」。）

改完用 `python3 tools/claims_lint.py .` 自检（本分支新增，离线只读）：当前树
H1/H2 ok，**H3 FAIL 25 行**（就是上表那些写坏的声明句）、H4 WARN 10 个文件仍有
`gemma-4-26b` 字样、H5 WARN `artifacts_plan/STAGE2_RUNBOOK.md:50` 仍写
`bash /tmp/ple_merge.sh`。writeup/docs 改完后应 `VERDICT: PASS`（H4/H5 的 WARN 清零或
确认属历史陈述）。QA 的 `qa/stage2_gate.sh` G1–G8 不扫这类残留，本工具补这个洞；可挂进
Final Acceptance Runbook。

---

## 6. 本分支（`agent/stage2-neon-fixes`）改动清单

| 文件 | 改动 |
|---|---|
| `serve.py` | `Agent.compact_at()`：修 1M 窗口时 262144 顶掉 200000 的 bug（d32466a 方案） |
| `tests/test_compact_budget.py` | 新增：5 用例（submission env 200000/65536/neon 声明 + 各窗口下 compact_at / output_limit） |
| `tests/test_thought_signature.py` | 新增：4 用例（Gemini `extra_content.google.thought_signature` 经 `Reply` 回传） |
| `.github/workflows/ple-kit.yml` | `model_alias`/`upstream_model` 默认值 + descriptions、头部/代理注释、步骤名、fast-fail 文案、挂两个新单测 |
| `submission.yaml` | 仅注释：judge 口径、COMPACT/MAX_OUTPUT/REASONING_EFFORT 说明、`-f model_alias=gemini-4-neon`；`model_api` 不变 |
| `tools/verify_artifacts.py` | docstring/B 文案改新语义；新增 `head_tree()` + F 项（HEAD harness digest == manifest.harness.tree） |
| `tools/claims_lint.py` | 新增：Route-A 残留声明 lint（H1 workflow `model_alias` 默认 / H2 submission model_api / H3 writeup、artifacts_plan、*.md、submission、workflow 里的旧声明句 FAIL / H4 `gemma-4-26b` 残留 WARN / H5 `/tmp/ple_merge.sh` WARN）；`python3 tools/claims_lint.py .`，FAIL=1 |
| `tests/test_claims_lint.py` | 新增：7 用例（干净树 PASS、旧声明 FAIL、judge 别名 FAIL、gemma WARN、workflow 默认 FAIL、model_api 错 FAIL、ple_merge WARN） |
| `fixes/NEON_SWITCH_CHECKLIST.md` | 本文件 |

### 测试记录（离线，全部在 `work/neonfix`，`no_proxy=127.0.0.1,localhost`）

```
test_harness_v3            rc=0 ALL TESTS PASSED
test_review_fixes          rc=0 F10 collapse guard ok
test_stage2_env            rc=0 OK
test_llama_compat          rc=0 PASSED
test_mcp_prompt            rc=0 ALL PASSED
test_reasoning_reply       rc=0 ALL PASSED
test_merge_shards          rc=0 ALL PASSED
test_compact_budget        rc=0 PASSED          （修前：FAIL test_gemini_window_keeps_the_configured_trigger: 262144）
test_thought_signature     rc=0 PASSED
stage2_smoke               rc=0 verifier round 1/2: PASS
deliverable_fallback_smoke rc=0 output/answer.txt
llama400_smoke             rc=0 LLAMA400 SMOKE OK
ctx400_smoke               rc=0 CTX400 SMOKE OK
test_claims_lint           rc=0 PASSED (7 cases)
kit validate ../neonfix    ok: lex-ple-harness, google-cloud/gemini-4-neon (Gemini 4 Neon); egress none
yaml.safe_load(ple-kit.yml) ok
verify_artifacts.py (neonfix HEAD, 未提交前) → A ok / B FAIL / D ok / F FAIL / C ok / C2 FAIL / E FAIL（预期）
```