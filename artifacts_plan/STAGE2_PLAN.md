# Stage 2 冲刺 — 29 dev artifacts 盘点 · Kaggle 免费 GPU 重跑方案 · 29/29 usable 最小交付清单

Worker: session `38460983693620994`（artifacts）· 分支 `agent/artifacts-stage2`（基于 master `2e1fb7a`）· 2026-12-18 晚（UTC+8）
配套文件：`artifacts_plan/stage2/checklist_29.md`、`artifacts_plan/stage2/ple-kit-stage2.yml`（workflow 提案）、`artifacts_plan/stage2/kaggle_gemma4_server.sh`（Kaggle cell 脚本）。
核对来源：`google-research/ple` @ `5cf736f` 的 `docs/`、`kit/`、`eval/`；`ijok86037-cyber/ple-harness` @ `2e1fb7a`；竞赛页 overview（2026-12-18 抓取）；HF API（Gemma 4 26B A4B config / GGUF 清单，2026-12-18 查）。

---

## 0. 结论（TL;DR）

1. **盘点**：master `2e1fb7a` 上 `kit artifacts` 实测 = **1/29 usable（28 missing → 记 0）**。唯一 usable 的 `footing-settlement-verification` 只有 `final_message.md`（2,022 B）+ `trajectory.json`（166,478 B），**0 个交付文件**；原因是 run 13 带临时 `TOKEN_BUDGET=420000` 守卫，21 步 / 444 s 时触发 `finish()`，在写 docx 前被截停（score 0.000）。
2. 13 个历史 run 只跑过 **6/29 道题**（wind、les、footing、fire、eng、solar）；其中 5 题曾产出过真实交付文件（eng 未知），但都因 `commit_artifacts=false` / 旧 harness 没进 `artifacts/`。**23 题从未跑过**。15 个非-rubric 题（12 `checks` + 3 `checks-judge`，`final_message: false`）**即使有 final_message 也判 EMPTY → 0**，必须有 ≥1 个交付文件。
3. **方案**：`eval/run.py` 必须 Docker + Harbor，而 **Kaggle Notebook 不支持 Docker**（官方论坛答复：Docker-in-Docker 不支持）。所以分工：
   - **Kaggle Notebook（GPU T4×2，2×16 GB，4 vCPU，29 GB RAM，12 h/会话，30 h/周）只当模型服务器**：`llama.cpp llama-server` + `unsloth` 的 **Gemma 4 26B A4B GGUF UD-Q4_K_M（16.95 GB）**，别名 `gemma-4-26b`，`cloudflared` quick tunnel 出公网 https；
   - **GitHub Actions `ubuntu-latest`（有 Docker；public repo 免费）跑 `eval/run.py`**：in-job LiteLLM 代理（`0.0.0.0:4000`）→ 隧道 → Kaggle；沿用 run 13 已验证的 `MODEL_PROXY_URL` → `host.docker.internal:4000` 路径（`kit/check.py:697-727`，egress 白名单例外）。
   - **Plan A（推荐，与 assist 提议一致）**：`submission.yaml` 保持 `google-cloud/gemma-4-26b`，本地自托管**同名同权重**的开源 Gemma 4 26B A4B。manifest.model_api 与声明一致、submission.yaml 不用改、无 harness-changed 警告。judge 自动走同一个本地模型（`JUDGE_MODEL=gemma-4-26b` → eval/run.py 请求 `gemma-4-26b-judge`，见 `eval/run.py:506-520` → LiteLLM 里加 `<alias>-judge` 别名）。
   - **Plan B（兜底）**：`openai-compatible/<alias>` + `model_base_url: https://llm.example.org/v1` + `--model-base-url http://localhost:4000/v1`；跑完把 submission.yaml 改回 `google-cloud/<id>`，会有 1 条非阻断警告（harness changed (submission.yaml)，与 `2e1fb7a` 现状同类）。
4. **耗时**：本地 Gemma 4 26B A4B Q4（T4×2 单流）估 **25–45 min/题（中位 ~35）**；29 题 ≈ **18–26 GPU 墙钟小时**（decode ≈ 13.5 h + prefill ≈ 2.4 h + judge/容器/工具开销 ≈ 3–5 h + 冒烟/重试）。12 h/会话 → **2 个整会话 + 1 个短会话**，跨 1–2 周配额（30 h/周；若 T4×2 按 2×GPU-hour 计则 15 墙钟 h/周 → 2 周）。**¥0，全程不调硅基流动**（新 workflow 删掉了 SiliconFlow judge env 与 GLM-5.2 代理后端；新增 secret `LOCAL_MODEL_KEY`）。
5. **最小交付**：14 道 `rubric` ≥ 非空 `final_message.md`；**15 道 `final_message: false` 必须有 ≥1 个非空文件**在 `files/<deliverable path>`（solution.py ×2、model.ifc ×1、submission.zip ×12）。分批 7 次 dispatch（B0 冒烟 + B1–B6，每批 ≤ ~3.5 h，低于 355 min job 上限），每次 `commit_artifacts=true`。

---

## 1. 盘点（工单①）

### 1.1 master 实测（对 `origin/master`=`2e1fb7a` 的 clean 快照）

```
$ uv run python -m kit artifacts <snapshot of 2e1fb7a>
artifacts/: 1 of 29 dev tasks usable, 28 missing
  warning  28 of 29 dev tasks have no folder and count 0: …
  ok       footing-settlement-verification  (0 file(s), 0.2 MiB)
  …（其余 28 行 missing）
  warning  the harness changed after these artifacts were made (changed since the run: RESULTS.md, submission.yaml)   ← 在 git 快照下才打印
```

- `artifacts/footing-settlement-verification/`：`final_message.md` 2,022 B + `trajectory.json` 166,478 B；**没有 `files/`**。
- `artifacts/manifest.json`：`created 2026-12-18T07:17:53Z`，run `lex-ple-harness-20261218-064216`，trial `footing-settlement-verification__eGiusfE`，`ended ok`，`reward 0.0`，`files {}`，`final_message daed631…`，`harness.commit 269a4c1`，`dirty false`，`harness.model_api google-cloud/glm-5.2`，`tree 0b21cbf0…`。
- `kit validate`（master）：`ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2); egress none`。

### 1.2 29 题逐题表

完整表（含每题最小交付路径、master 现状、历史 runs 交付文件）在 **`artifacts_plan/stage2/checklist_29.md`**。汇总：

| grading | 题数 | usable 判定（`kit/artifacts.py:2075-2094`） | 其中 master 现状 |
|---|---|---|---|
| `rubric`（`final_message: true`） | 14 | 非空 `final_message.md` 即 OK（无文件也行，但拿分需 `files/`） | 1 OK（footing，0 文件）+ 13 missing |
| `checks`（`final_message: false`） | 12 | **必须 ≥1 个非空文件**在 `files/<deliverable>`；只有 final_message → `EMPTY: nothing this task's grader reads` → 0 | 0 OK + 12 missing |
| `checks-judge`（`final_message: false`） | 3 | 同上（还要过 judge，但 judge 失败只影响分数，不影响 usable） | 0 OK + 3 missing |
| **合计** | **29** | | **1 usable / 28 missing（0 文件）** |

### 1.3 历史 runs（r1–r13，RESULTS.md）覆盖与交付文件

| 题 | run | steps | s | 交付文件（deliverables/） | score |
|---|---|---|---|---|---|
| wind-diaphragm-shear | r1 崩；r2；r3 | 25 / 69 / 97 | 1328 / 2760 / 2956 | r2: submission.zip 40,707 B；r3: submission.zip 41,386 B | 0 / 0 / 0 |
| les-mesh-resolution | r4；r7 | 53 / 82 | 1730 / 2011 | r4: 8 files（docx 39,583 B 等）；r7: 2 files（docx 38,269 B） | 0.305 / 0.146 |
| footing-settlement-verification | r5；r8；r13 | 61 / 58 / 21 | 1254 / 1041 / 444 | r5: 1 file docx 40,357 B；r8: 2 files（docx 41,059 B + py）；**r13: 0 files（→ master）** | 0.097 / 0.242 / 0.000 |
| fire-test-validation-memo | r6；r10 | 101 / 46 | 3233 / 1415 | r6: 0 files（仅 final_message）；r10: 9 files（54,053 chars） | 0.216 / 0.236 |
| engineers-estimate-check | r9 | 160 | 5065 | 未落盘本地（RESULTS 未记条数） | 0.065 |
| solar-supplemental-review | r11；r12 | 4 / 75 | 252 / 1590 | r11: 0 files（429@req4）；r12: 3 files 0.3 MiB | 0.000 / 0.091 |

- 共 **6/29 题跑过**；**23 题从未跑过**；曾产出 ≥1 交付文件的 **5 题确认 + 1 题未知**。
- **没有一题的交付物在 master 的 `artifacts/` 里**（旧 runs 的 `commit_artifacts` 均为 false；`agent/artifacts-recover` 分支的 5 题旧 artifacts 是旧 harness+`openai-compatible/DeepSeek` 且当时被否，不入 master）。

### 1.4 原因归类（为什么 usable=0 / 空）

| 类别 | 题数 | 说明 |
|---|---|---|
| A. 从未跑过 | 23 | 13 次 run 每次只跑 1 题（成本/时间限制：单题 ~¥0.5–3，13 run 用掉一天）；且 SiliconFlow 429 TPM 再三中断（r10 46 步、r11 4 步崩） |
| B. 跑过、有交付、没进 artifacts | 4–5 | `commit_artifacts=false`；r12 solar4 明确 `commit_artifacts skipped`；旧 run 的 harness 版本也早已不是 master |
| C. 在 artifacts 里但 0 交付 | 1（footing） | r13 临时 `TOKEN_BUDGET=420000` 守卫在写 docx 之前触发（21 步 444 s），`finish()` 只写了 final_message；该 task 属 rubric（grader 读 final_message）所以 "usable" 但得 0 分 |

---

## 2. 规则核对（Stage 2 新规 vs kit 源码）

### 2.1 竞赛页原文（kaggle.com/competitions/physical-engineerings-last-exam/overview，2026-12-18 抓取）

- Minimum Requirements #3：*"Set `model_api` in `submission.yaml` to one of the … official `google-cloud/<id>` models when submitting for Stage 2 evaluation (no Google Cloud or Vertex AI billing account is required during local dev; **you can run local experiments and generate `artifacts/` with any self-hosted open-weight model or personal LLM subscription/API key**)."*
- #4：*"Committed `artifacts/` must be an unpacked directory (≤512 MiB, ≤10,000 files, no LFS or symlinks) generated by `uv run python eval/run.py`. **Switching `model_api` in `submission.yaml` to your target `google-cloud/<id>` model before committing (after generating `artifacts/` on a local or personal API model) will not disqualify you**, and paid LLM-judge API calls are not required for local dev runs, **as long as you document which local model and judge setup you used in your Writeup. Organizers will re-score `artifacts/` using the official judge.**"*
- Submission Requirements #3：*"If you use an open-weight or custom local judge (JUDGE_MODEL) instead of a frontier model when generating dev scores, you should state which judge model you used in your Writeup."*
- Stage 2：56 隐藏题 ×3；每题 2 CPU / 4 GB RAM / 6 h；`model_api` 须为 11 个 `google-cloud/<id>` 之一；均分 ≥0.138 才进奖池；评测注入 key（`MODEL_BASE_URL`/`OPENAI_BASE_URL`…），屏蔽自定义 key、外部模型服务器与联网搜索。

### 2.2 kit 源码事实（`ple` @ `5cf736f`）

| 事实 | 位置 |
|---|---|
| 正式提交只认 `google-cloud/<id>`；`openai-compatible/<model>` 是 local-only，`kit check` 会标 `unready="own-model"`，永不 `ready to submit` | `docs/models.md`、`kit/check.py:990`、`kit/spec.py:352` |
| `google-cloud` 条目本地只有一条路：`MODEL_PROXY_URL` + `MODEL_PROXY_KEY`（`--model-base-url` 对 google-cloud 直接拒绝）；`model_endpoint()` 把 `localhost`→`host.docker.internal` 并入 egress 例外；serve 容器拿到 `MODEL_API=google-cloud/<id>`、`MODEL_NAME=<id>`、`MODEL_BASE_URL=<proxy>/v1`、`MODEL_API_KEY=MODEL_PROXY_KEY` | `kit/check.py:744-768, 816-872`、`kit/models.py:360-392` |
| `openai-compatible/<model>` + `model_base_url`（public https 占位，如 `https://llm.example.org/v1`）+ `--model-base-url http://localhost:PORT/v1`；`kit validate` 输出 `ok: …, openai-compatible/<model>; egress llm.example.org:443` + note（local only） | `docs/local-models.md`、`kit/check.py:758-759`（已实测 validate 输出） |
| judge 解析：`JUDGE_BASE_URL` → 否则 `MODEL_PROXY_URL`（`from=MODEL_PROXY_URL`）→ 否则 own model；**当 `from=MODEL_PROXY_URL` 时给 judge 模型名追加 `-judge` 后缀**（`JUDGE_MODEL` 缺省 `claude-opus-5-5` → 请求 `claude-opus-5-5-judge`） | `eval/run.py:386-434, 506-520` |
| judge 容器在 Linux 上把 `localhost` 改写成 Docker bridge gateway（`172.17.0.1` 等）；judge 端口须在该地址上可连（启动前会检查） | `eval/run.py:495-540` |
| usable / 得 0：任务无文件夹→0；任务文件夹有 symlink/超 95 MiB 文件 / >2000 文件 / >256 MiB / 非法路径 / 大小写冲突 / LFS 指针 → 0；无交付且无 final_message → EMPTY；`final_message:false` 的题只有 final_message → `EMPTY: nothing this task's grader reads` → 0 | `docs/artifacts.md:120-145`、`kit/artifacts.py:2075-2094` |
| 警告非阻断：缺题、harness 改过（`harness.tree` 不匹配）、manifest 不一致、文件夹外文件…… | `docs/artifacts.md:147-175` |
| 限值：单文件 95 MiB；单任务 256 MiB & 2000 文件；`artifacts/` 总 512 MiB & 10000 文件；`final_message.md` 1 MiB；`trajectory.json` 32 MiB（超了导出器先丢 trajectory）；仓库 1 GiB（含历史，>512 MiB 会警告） | `docs/artifacts.md:101-118` |
| 每道 dev 题的 `[agent] timeout_sec` 固定 6 h（`spec.AGENT_TIMEOUT_SEC = 6*3600`，不可配置）；harness 的 `session.time_left()` 即此期限 | `kit/spec.py:32`、`eval/run.py:1326-1356` |
| `eval/run.py --tasks a,b,c` 只更新这些 task 的 artifact 文件夹，其他保持不动；`--trials N` 并行 N 题 | `docs/artifacts.md:68-78`、`eval/README.md` |

### 2.3 两条合规路线

| | **Plan A（推荐）** | **Plan B（兜底）** |
|---|---|---|
| `submission.yaml` | **不改**：`model_api: google-cloud/gemma-4-26b`（11 个之一，Open-Weight） | 临时 `model_api: openai-compatible/gemma-4-26b` + `model_base_url: https://llm.example.org/v1`；跑完改回 `google-cloud/<id>` |
| 模型来源 | 自托管 **google/gemma-4-26B-A4B-it**（官方开源权重，Apache-2.0，HF ungated）→ 与声明的 `google-cloud/gemma-4-26b` 同名同权重 | 同一份自托管权重（名字随 `openai-compatible/<alias>`） |
| 接入 kit | `MODEL_PROXY_URL` + `MODEL_PROXY_KEY`（google-cloud 唯一路径） | `--model-base-url http://localhost:4000/v1` + env `MODEL_API_KEY` |
| judge | 自动 = 同一本地模型（`JUDGE_MODEL=gemma-4-26b` → 请求 `gemma-4-26b-judge`；LiteLLM 加别名） | `own_judge()` → JUDGE_MODEL=`<alias>`（无 `-judge` 后缀） |
| `kit artifacts` | 干净（harness 未变，无警告） | 多 1 条非阻断 warning：`harness changed (submission.yaml)`（2e1fb7a 先例已被 QA 接受） |
| `kit check` | 提交前 `submission.yaml` 仍是 `google-cloud/*` → 正常 `ready to submit` | 最终 commit 已改回 `google-cloud/<id>` → 同样可过 |
| 合规依据 | 官方 #3/#4 原文（本地 dev 可用 self-hosted open-weight 模型）；同名同权重模型 → "running the model_api declared" 字面成立 | 官方 #4 明确写了「跑完把 model_api 换回 google-cloud/<id> 不取消资格」 |

> 注意：Plan A 以「最终提交的目标模型就是 `google-cloud/gemma-4-26b`」（assist 的建议——它是 11 个里最便宜的开源权重，利于 Stage 2 performance-cost Pareto）为前提。若总指挥最终选别的 id（如 `claude-opus-5-5`/`gemini-4-argon`），收尾就等同 Plan B：改 `model_api` → 出现 1 条非阻断 `harness changed (submission.yaml)` 警告（另在 Writeup 披露本地模型/judge）。
>
> **两条路线都不走**：手写/编辑 `artifacts/`、改 manifest、拿别的 harness 的 run、或把 SiliconFlow 当后端（均已违反 fair play / 用户红线）。

---

## 3. 重跑方案（工单②）：Kaggle 免费 GPU 当模型服务器 + GitHub Actions 跑 eval

### 3.1 为什么必须拆两边

- `eval/run.py` 需要 Docker + Harbor 0.20.0 起 task 容器（serve 容器 + verifier 容器）与 judge —— 本 VM 无 Docker（2 vCPU / 3 GB），**Kaggle Notebook 也不支持 Docker-in-Docker**（Kaggle 官方论坛 product-feedback/522012：「Docker is not supported inside Kaggle Notebooks」）。
- 我们已有现成的 Docker 环境 = GitHub Actions `ubuntu-latest`（4 vCPU / 16 GB / ~14GB 盘 → `Free disk space` 步骤腾盘；public repo，分钟数免费；单 job 上限 6 h，我们设 `timeout-minutes: 355`）。runs 1–13 全部跑在这里。
- 所以：**Kaggle（T4×2）= 模型推理服务器；Actions = 跑 harness/eval/导出 artifacts 的 Docker 执行端**；中间用 in-job LiteLLM 代理 + 隧道连起来（run 13 已把「serve 容器 → host.docker.internal:4000 → in-job LiteLLM」这条链验证过，只是后端从 SiliconFlow 换成隧道）。

### 3.2 拓扑

```
GitHub Actions runner (ubuntu-latest, Docker)                   Kaggle Notebook (GPU T4 x2)
┌──────────────────────────────────────────────┐                ┌────────────────────────────────────┐
│ eval/run.py  (--env-file local.env)          │                │ llama-server 0.0.0.0:8000          │
│  ├ Harbor serve 容器 (serve.py) ──egress──▶ host.docker.internal:4000 │  --api-key $LOCAL_MODEL_KEY  │
│  └ Harbor verifier 容器 (judge) ──bridge IP:4000 ─▶ │   │  -m gemma-4-26B-A4B-it-UD-Q4_K_M.gguf │
│ in-job LiteLLM 0.0.0.0:4000  (master_key=PROXY_KEY) │   │  --alias gemma-4-26b                │
│   model_list:                                       │   │  --jinja --chat-template-kwargs     │
│     - gemma-4-26b        → openai/gemma-4-26b @ UPSTREAM_URL      │  '{"enable_thinking":false}'  │
│     - gemma-4-26b-judge  → openai/gemma-4-26b @ UPSTREAM_URL      │  -c 65536 -fa on -ngl 99 -np 1  │
│ outbound https ──▶ cloudflared quick tunnel https://<rand>.trycloudflare.com ──▶ llama-server    │
└──────────────────────────────────────────────┘                └────────────────────────────────────┘
```

- `OUT=UPSTREAM_URL` 是 workflow_dispatch input（每次 Kaggle 会话换一次）；`LOCAL_MODEL_KEY` 是新 repo secret（= Kaggle llama-server 的 `--api-key`）；`PROXY_KEY` 每次 run 随机生成（同 run 13 的 `openssl rand -hex 24`，只写进 `$RUNNER_TEMP/local.env`）。
- **不要再用 `secrets.MODEL_API_KEY`（SiliconFlow key）**；新 workflow 一次都不引用它。

### 3.3 模型选型与显存算术（T4×2 = 2×16 GB，Turing sm_75，无 bf16）

`google/gemma-4-26B-A4B-it`（HF 实查 config，2026-12-18）：
- 25.8B 参数 BF16（51.6 GB 放不下）；30 层 = 25 个 `sliding_attention`（窗口 1024）+ 5 个 `full_attention`；KV heads 8（local）/ 2（global）；head_dim 256 / 512；`attention_k_eq_v=true`；`max_position_embeddings=262144`；vocab 262,144；Apache-2.0，HF ungated。
- **KV cache 估算**：full 层 5 层 × 2 kv heads × 512 dim × 2 B ≈ 10 KB/token → 64k 上下文 ≈ 0.65–1.3 GB；sliding 层按 1024 窗口 ≈ 0.1 GB。→ **64k 上下文很轻松**（harness 要 48k compact + 16k output）。
- 可用权重（HF 实查）：
  - `unsloth/gemma-4-26B-A4B-it-GGUF`：`UD-Q4_K_M` **16.95 GB**、`UD-Q3_K_XL` 12.91 GB、`UD-Q3_K_M` 12.73 GB、`IQ4_XS` 13.60 GB、`UD-Q5_K_M` 21.15 GB；
  - `cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit`（compressed-tensors，vLLM 用）；官方 QAT q4_0 GGUF ≈16 GB。
  - （`nvidia/Gemma-4-26B-A4B-NVFP4` 是 Blackwell 专用，T4 不用。）
- **推荐：llama.cpp + `UD-Q4_K_M`（16.95 GB），2×T4 分层切分（`-ngl 99`，默认 split-mode=layer）**：权重 ~17 GB + KV(64k) ~1 GB + compute buffer ~2–4 GB ≈ **20–22 GB ≤ 30 GB**。社区实测 Q3_K_XL 在 24 GB 统一内存的 MacBook 上 49 tok/s、tool calling 正常（`--jinja`；需 `--chat-template-kwargs '{"enable_thinking":false}'`，否则 Gemma 4 的 thinking 会把 tool-call 推到 `reasoning_content`）。
- 备选：**vLLM + AWQ 4bit**：`vllm serve cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit --served-model-name gemma-4-26b --tensor-parallel-size 2 --dtype float16 --max-model-len 65536 --enable-auto-tool-choice --tool-call-parser gemma4 --reasoning-parser gemma4`（vLLM 官方文档有 `gemma4_tool_parser`；SGLang 亦有 `--tool-call-parser gemma4`）。**风险**：T4 是 sm_75，AWQ/GPTQ 内核在 Turing 上要冒烟实测；不行就回到 llama.cpp。
- 放不下（结论：不做主模型）：`gpt-oss-120b`（MXFP4 ≈63 GB）、`llama-4-maverick`（≈400B）、`glm-5.2`（自托管不可行）、Gemma bf16（51.6 GB）。同理 `gpt-4…` 等非开源。Stage 2 的 11 个 id 里本地能自托管同权重 Open-Weight 的：`gemma-4-26b`（✔ 主选）、`gpt-oss-120b`（✘ 装不下；其小兄弟 gpt-oss-20b 可做跨模型对照，非 11 id 之一）。

### 3.4 Kaggle 侧：启动脚本（`artifacts_plan/stage2/kaggle_gemma4_server.sh`）

要点（脚本里有完整命令）：
1. Kaggle Settings：Accelerator = **GPU T4 x2**；Internet = **On**；Persistence = Files only；账号须完成 **手机验证**（否则 GPU 不可用；2024 年起要求）。
2. 生成 `LOCAL_MODEL_KEY`（`openssl rand -hex 24`），打印 → 填 GitHub repo secret `LOCAL_MODEL_KEY`（只需一次）。
3. 下载 GGUF（`huggingface_hub.hf_hub_download`，16.95 GB；HF 上 ~1–3 分钟–10 分钟视带宽）。
4. 构建 `llama-server`：`cmake -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 -DLLAMA_CURL=OFF` → 只编 sm_75，省时间（估计 5–15 min，4 vCPU）。**每会话一次**（可把二进制和 GGUF 存到 `/kaggle/working`，同一会话内复用；跨会话可用 Kaggle Dataset 挂载省下载——可选优化）。
5. 启动 `llama-server --alias gemma-4-26b --host 0.0.0.0 --port 8000 --api-key $KEY --jinja --chat-template-kwargs '{"enable_thinking":false}' -c 65536 -fa on -ngl 99 -np 1`；轮询 `/v1/models` 到 200（加载 ~2–5 min）。
6. `cloudflared tunnel --url http://127.0.0.1:8000 --no-autoupdate`（免账号）→ 解析 `https://<rand>.trycloudflare.com` → 打印 `UPSTREAM_URL=<tunnel>/v1`。
7. 冒烟（`docs/local-models.md` §4 的两条 curl，model 换成 `gemma-4-26b`）：`/v1/models` 应回 200；流式 tool-call 应出现 `"name": "bash"`；再经隧道复测一次。
8. 心跳循环（`while true; do echo alive; sleep 300; done`）保持 interactive session 不被 20 min idle 回收；**单会话 12 h 硬上限**；用完 interrupt kernel（省配额）。

### 3.5 GitHub Actions 侧：workflow 修订提案（`artifacts_plan/stage2/ple-kit-stage2.yml`）

> 只提案，不改 `.github/workflows/`（那是 fixes/总指挥 的目录）。**需合入 master 才能 `gh workflow run`**（`workflow_dispatch` 要求 workflow 文件在默认分支）。

相对 master `ple-kit.yml` 的改动（已写成完整替换稿）：
1. 新 inputs：`model_name`（默认 `gemma-4-26b`）、`upstream_url`（Kaggle 隧道 https 基址，必填）、`target_branch`（默认 `master`）。
2. `Write local.env`：只写 `HF_TOKEN`。**删掉** SiliconFlow 的 `DEV_JUDGE_BASE_URL=https://api.siliconflow.cn/v1` / `JUDGE_*` / `secrets.MODEL_API_KEY` 写入。
3. `Start in-job model proxy (glm-5.2)` → 改成 `… (self-hosted open-weight upstream)`：LiteLLM 配置
   ```yaml
   model_list:
     - model_name: ${MODEL_ALIAS}          # gemma-4-26b
       litellm_params: {model: openai/${MODEL_ALIAS}, api_base: ${UPSTREAM_URL}, api_key: os.environ/UPSTREAM_KEY}
     - model_name: ${MODEL_ALIAS}-judge    # eval/run.py 的 judge 请求名（MODEL_PROXY_URL 路径固定加 -judge）
       litellm_params: {model: openai/${MODEL_ALIAS}, api_base: ${UPSTREAM_URL}, api_key: os.environ/UPSTREAM_KEY}
   litellm_settings: {drop_params: true, num_retries: 3, request_timeout: 3600}
   general_settings: {master_key: os.environ/PROXY_KEY}
   ```
   `UPSTREAM_KEY=${{ secrets.LOCAL_MODEL_KEY }}`；启动后把 `MODEL_PROXY_URL=http://localhost:4000`、`MODEL_PROXY_KEY=$PROXY_KEY`、`JUDGE_MODEL=$MODEL_ALIAS` 写进 local.env；并用 `curl -H "Authorization: Bearer $PROXY_KEY" http://localhost:4000/v1/models` 做 **fast-fail**（上游隧道不通就别白跑 eval）。
4. `Run`：不变（`eval/run.py "$GITHUB_WORKSPACE" --env-file $ENVFILE --trials … --attempts … --tasks … $extra`）。Plan A 不需要额外参数；Plan B 在 `extra` 里传 `--model-base-url http://localhost:4000/v1`。
5. `Commit artifacts`：`git add -A artifacts` → commit →（`target_branch=master`）`git pull --rebase origin master && git push origin HEAD:master`；否则推 `target_branch`（用 `--ref <branch>` dispatch 时）。
6. `Upload logs`：不变（可留 `proxy.log` 给 fixes 加）。

**dispatch 模板**（每批一条，串行，不并发）：

```bash
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks="<task ids 逗号分隔>" -f trials=1 -f attempts=1 \
  -f commit_artifacts=true -f host_mode=true \
  -f model_name=gemma-4-26b -f upstream_url="https://<rand>.trycloudflare.com/v1"
gh run list -R ijok86037-cyber/ple-harness --workflow ple-kit.yml -L 3
gh run watch <run-id> -R ijok86037-cyber/ple-harness   # 或等 Issue 通知
gh run download <run-id> -R ijok86037-cyber/ple-harness -n ple-logs-<run-id> -D runs/<name>   # 留档
```

**为什么 `JUDGE_MODEL=gemma-4-26b` 会在 LiteLLM 那变成 `gemma-4-26b-judge`**：`judge_env()` 从 `MODEL_PROXY_URL` 得到 judge URL 并把 `from`=`MODEL_PROXY_URL`（`eval/run.py:407-432`）；`judge_in_containers()` 见 `proxied and not JUDGE_MODEL.endswith("-judge")` → 追加 `-judge`（`eval/run.py:506-520`）。LiteLLM 里必须有这个 `model_name`，否则 judge 全 400/404（rubric/checks-judge 的 grading 会失败）。**这是 Plan A 最容易漏的一步。**

### 3.6 端到端步骤（建议顺序）

| 阶段 | 做什么 | 谁 | 预估 | 判据 |
|---|---|---|---|---|
| S0 | 代码/配置落盘：fixes 把 `ple-kit-stage2.yml` 合入 `.github/workflows/ple-kit.yml`（+ serve.py 的 `OPENAI_BASE_URL` 优先、`harness.py` 若 rubric 要）；总指挥建 secret `LOCAL_MODEL_KEY`；确认 `submission.yaml` 最终形态（model_api + env） | fixes/总指挥 | — | master 上有新 workflow；`kit validate` ok |
| S1 | Kaggle 会话 #1：跑 `kaggle_gemma4_server.sh` → 得 `UPSTREAM_URL` + `LOCAL_MODEL_KEY` | 用户/我（浏览器） | 20–30 min | `/v1/models` 200；流式 tool-call 出现 `"bash"` |
| S2 | Actions 端到端冒烟：`command=check`（Docker 构建 harness + smoke）→ 再 `command=artifacts` 看当前 1/29 → 再单题 `command=eval tasks=footing-settlement-verification commit_artifacts=true` | 我/总指挥 | ~1 h | r13 的 footing 被新 artifacts 覆盖；`kit artifacts` 仍 1/29 但 footing 有新文件（docx） |
| S3 | 分批跑 29 题（B0–B6，§6），每批 `commit_artifacts=true`；每批后 `gh run download` 留 logs + 记 RESULTS | 我 | 18–26 h（跨 2–3 个 Kaggle 会话） | 每批 commit 进 master `artifacts/`；`kit artifacts` usable 计数递增 |
| S4 | 收尾：`kit artifacts` 期望 `29 of 29 dev tasks usable, 0 missing`；`kit check`（Docker）→ `ready to submit`；确认 submission.yaml 为最终 `google-cloud/<id>`；assist 更新 Writeup（披露本地模型/judge + 新 SHA + 图）；QA 复核；总指挥定稿 SHA → Kaggle 重新提交 | 总指挥/QA/assist | — | 29/29；kit check 过；Writeup 重提交 |

### 3.7 冒烟必查项（避免白烧配额）

| # | 检查 | 期望 | 失败时 |
|---|---|---|---|
| V1 | `curl /v1/models`（带 key，经隧道） | `{"id":"gemma-4-26b"}`（或 alias） | 查 `--api-key`、隧道 |
| V2 | 流式 tool-call curl（`docs/local-models.md` §4） | 流里出现 `delta.tool_calls[0].function.name="bash"` | `enable_thinking:false` 是否生效；换 vLLM `--tool-call-parser gemma4 --reasoning-parser gemma4` |
| V3 | 经 in-job LiteLLM：`curl -H "Authorization: Bearer $PROXY_KEY" -d '{"model":"gemma-4-26b",...}' http://localhost:4000/v1/chat/completions`；以及 `"model":"gemma-4-26b-judge"` | 两条都 200 并出内容 | LiteLLM model_list 别名/端口/`master_key` |
| V4 | serve.py 会发 `reasoning_effort: "high"`（`serve.py:1224`）；llama.cpp / vLLM 是否 400 | 400 之前先观察 | 400 的话：fixes 在 serve.py 对不支持端点省略该字段，或 LiteLLM `drop_params` 无效时在 proxy 侧剥字段 |
| V5 | 前缀缓存生效：同一长 prompt 第二遍是否快（llama-server 默认 prompt cache / vLLM APC） | 第二遍 prompt eval 接近 0 | 没有复用 → prefill 会 ×10；改 vLLM APC 或查 llama.cpp `--prompt-cache`/slot 设置 |
| V6 | `kit check`（S2） | 全 stages pass → `ready to submit` | 按 log 修 |

---

## 4. 耗时估算（工单②）

### 4.1 历史基线（runs 4–13，DeepSeek-V3.2 / GLM-5.2 API，单题）

| run | task | steps | s | out tok | out/step | s/step | 新增 prefix tok（in−cached） |
|---|---|---|---|---|---|---|---|
| r4 les1 | les-mesh-resolution | 53 | 1730 | 29,708 | 561 | 32.6 | 105,170 |
| r5 foot1 | footing-settlement-verification | 61 | 1254 | 25,125 | 412 | 20.6 | 56,813 |
| r6 fire1 | fire-test-validation-memo | 101 | 3233 | 69,033 | 683 | 32.0 | 203,672 |
| r7 les2 | les-mesh-resolution | 82 | 2011 | 37,229 | 454 | 24.5 | 91,629 |
| r8 foot2 | footing-settlement-verification | 58 | 1041 | 19,521 | 337 | 17.9 | 67,013 |
| r9 eng1 | engineers-estimate-check | 160 | 5065 | 69,296 | 433 | 31.7 | 292,145 |
| r10 fire2 | fire-test-validation-memo | 46 | 1415 | 19,331 | 420 | 30.8 | 50,636 |
| r12 solar4 | solar-supplemental-review | 75 | 1590 | 25,462 | 339 | 21.2 | 69,623 |
| r13 glm | footing（含守卫） | 21 | 444 | 31,906 | 1519 | 21.1 | 158,023 |
| **均值（8 次完成）** | | | | **36,838** | **455** | **26.4 s** | **117,088** |

### 4.2 本地速度假设（llama.cpp，Gemma 4 26B A4B UD-Q4_K_M，2×T4 单流）

- decode：MoE 4B 活跃 → 估 **20–25 tok/s**（T4×2 640 GB/s 理论带宽；社区在 24GB 统一内存 MacBook Q3_K_XL 实测 49 tok/s，T4 算力/带宽更低，取保守）。
- 新 token prefill：估 **300–500 tok/s**；依赖 prompt-cache 复用（V5）。
- Rubric/checks-judge 的 judge：每任务 1–2 次请求，输出 ~1–3k tok、输入 20–60k tok（缓存后增量小）→ ~1–3 min。

### 4.3 单题与总量

| 项 | 计算 | 时间 |
|---|---|---|
| decode | 36.8k tok ÷ 22 tok/s | ~1,670 s（28 min） |
| prefill（增量） | 117k tok ÷ 400 tok/s | ~290 s（5 min） |
| 工具执行 + HTTP + 解析（~79 步 ×1.5 s） | | ~2 min |
| 容器起/构建摊销 + judge（17 道有 judge 的题） | | ~3–4 min |
| **单题合计** | | **~35–40 min（区间 25–70）** |
| **29 题** | 29 × 37 min | **~18 h** |
| + 每 Kaggle 会话启动（下载/构建/加载/隧道） | 2–3 会话 × 15–25 min | +0.5–1 h |
| + S1–S2 冒烟 | | +1–1.5 h |
| + 慢题/重试余量（~30%） | | +5 h |
| **总计** | | **20–26 GPU 墙钟小时** |

- **配额**：Kaggle 30 GPU-h/周（T4×2）。若按墙钟计 → 1 周内可完成；若按 2×GPU-hour 计（30 h → 15 墙钟 h/周）→ 需跨 2 周（本周 + 下周，12-21 起新配额）。两种情况在 1-5 截止前都充裕（还有 2.5 周）。
- **会话**：12 h/会话上限 → 2 个整会话（12+12）或 12+12+6；每次新会话重跑 S1（新 tunnel URL → 新 dispatch 参数）。
- **提速/降配杠杆**（如配额吃紧或冒烟太慢；需总指挥决定，改动要在跑 artifacts **之前**定稿，跑中别改 harness）：
  - `--trials 2` + llama-server `-np 2`（vLLM `--max-num-seqs 2`）：两题并发，墙钟 ×0.65–0.8；代价：runner 4 vCPU 分给两个 Harbor 任务（偏紧），KV 翻倍（仍 ≤ 30GB）。
  - `UD-Q3_K_XL`（12.9 GB）替代 Q4_K_M：更快一点（+20–30%），质量略降。
  - 缩 harness token 预算（`COMPACT_AT_TOKENS` 48k→32k、`MAX_OUTPUT_TOKENS` 16k→8k、`VERIFY_ROUNDS` 2→1）：token −25–40%，但可能降分，且 Stage 2 也用这套 env → 总指挥/assist 权衡。
  - 配额不够的退路：`gemma-4-26b` 全 29 题第一优先；对照模型（gpt-oss-20b / Qwen 家族）只在 rubric 子集做（Writeup rubric 3 允许如实说明样本）。

---

## 5. 分批计划（每批一条 workflow_dispatch，串行）

> 每批估时按「35 min/题均值」算；**第一批实测后按实际速率调整后面的批**。任何一批若逼近 355 min（job timeout）→ 下次拆小。job 超时被杀时**该批尚未导出的 artifacts 不落盘**（已有批次的 commit 不受影响），代价只是白烧 GPU 时间。

| 批 | tasks | 题数 | 估时 | 备注 |
|---|---|---|---|---|
| **B0** | `footing-settlement-verification` | 1 | ~35 min | 冒烟+校准（r13 的 footing 被新结果覆盖：应出现 `files/` docx） |
| **B1** | `fire-test-validation-memo`, `solar-supplemental-review`, `landscape-sheet-revision`, `solar-witness-test-package`, `fire-solve-convergence` | 5 | ~3 h | 全是 rubric（历史有 3 题的分数可对比） |
| **B2** | `les-mesh-resolution`, `fill-compaction-acceptance`, `shoring-design-verification`, `emergency-spillway-check`, `permission-to-operate-memo` | 5 | ~3 h | rubric |
| **B3** | `backfeed-energization-reply`, `pre-application-capacity-response`, `engineers-estimate-check`, `eor-review-corrections`, `foundation-strategy` | 5 | ~3.2 h | 3 rubric + 2 checks-judge（后者要文件） |
| **B4** | `data-hall-mep-routing`, `data-hall-mep-routing-offset`, `data-center-site-model`, `frame-extension-method`, `lv-cable-sizing` | 5 | ~3.3 h | checks/checks-judge：solution.py ×2、model.ifc、submission.zip ×2 |
| **B5** | `mv-conveyance-study`, `data-hall-device-takeoff`, `division-26-specifications`, `heat-rejection-life-cycle-cost`, `cooling-water-flush-plan` | 5 | ~3.3 h | checks：submission.zip ×5 |
| **B6** | `wind-diaphragm-shear`, `seismic-diaphragm-shear`, `roof-deck-design` | 3 | ~2 h | checks：submission.zip ×3（wind 有 r2/r3 可对比） |

（合计 1+5+5+5+5+5+3 = 29 ✓；若能开 `--trials 2`，把 B1–B6 各合并两批。）

**每批结束后**（我或总指挥）：
- `gh run download <run-id> -n ple-logs-<run-id> -D runs/<name>` 留 logs（看 verifier `grade.json`、`deliverables/capture.json` 确认交付文件）；
- 在 Issue #4 记一行：batch / run id / tasks / 结果（artifacts commit SHA、`kit artifacts` 的 usable 计数、异常题）；
- 更新 `RESULTS.md` 的 run 表（谁改由总指挥定；我可以写草稿）。

---

## 6. 29/29 usable 最小交付清单（工单③）

### 6.1 判定规则（`kit/artifacts.py:2075-2094`，`review_task()`）

- `status = OK`（= usable）当且仅当：`files/` 非空，**或**（`final_message.md` 非空 **且** 该题 `final_message: true`）。
- `files/` 为空 且 `final_message` 非空 但 `final_message: false` → `EMPTY: nothing this task's grader reads` → **0 分**。
- 文件夹 missing → 0；symlink / LFS 指针 / 单文件 >95 MiB / >2000 文件 / >256 MiB / 非法路径 / 大小写冲突 → 该题 0。
- `final_message: true` 的题若 `final_message.md` 缺或空 → warning（不进 usable 判定，因为没文件时已 EMPTY）。

### 6.2 最小清单（逐题路径见 `artifacts_plan/stage2/checklist_29.md`）

**G1 — rubric 14 题（usable = 非空 `final_message.md`；要拿分需 `files/` 里有真交付物）**

`fire-test-validation-memo`, `landscape-sheet-revision`, `engineers-estimate-check`, `footing-settlement-verification`, `solar-supplemental-review`, `solar-witness-test-package`, `fire-solve-convergence`, `les-mesh-resolution`, `fill-compaction-acceptance`, `shoring-design-verification`, `emergency-spillway-check`, `pre-application-capacity-response`, `permission-to-operate-memo`, `backfeed-energization-reply`

- 最小：`artifacts/<task>/final_message.md` 非空（run 13 的 footing 已示范：2 KB 即可 usable）。
- 目标（拿分）：`artifacts/<task>/files/...`（docx/xlsx 等，写在 `/filesystem/`、`/app/output/`、`/app/files/` 下——导出器按 `deliverables` 自动收）。
- harness 的 deliverable gate（`DELIVERABLE_GATE_ATTEMPTS=2`）会在模型交白卷时逼它写文件 → 冒烟时确认该 gate 对 gemma-4-26b 生效。

**G2 — `checks` 12 题 + `checks-judge` 3 题 = 15 题（usable = `files/` 里至少 1 个非空文件；必须落在 deliverable 路径）**

| 最小文件 | 题 |
|---|---|
| `files/app/files/dc_model__hall_seed000_d000__mep_routing/output/solution.py` | data-hall-mep-routing |
| `files/app/files/dc_model__hall_seed005_d100__mep_routing/output/solution.py` | data-hall-mep-routing-offset |
| `files/app/files/frontier__DCBim__p6_002/submission/model.ifc` | data-center-site-model |
| `files/filesystem/field_eng__constructability_4d__blind/output/submission.zip`（或 `…/filesystem/filesystem/…` 备选路径） | frame-extension-method |
| `files/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` | mv-conveyance-study |
| `files/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip` | data-hall-device-takeoff |
| `files/filesystem/final_batch4__electrical_task8_electrical_specs__blind/output/submission.zip` | division-26-specifications |
| `files/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip` | heat-rejection-life-cycle-cost |
| `files/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` | cooling-water-flush-plan |
| `files/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip` | wind-diaphragm-shear |
| `files/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip` | seismic-diaphragm-shear |
| `files/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip` | roof-deck-design |
| `files/filesystem/dc_structural__eor_revision__blind/output/submission.zip`（或备选路径） | eor-review-corrections |
| `files/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip`（或备选路径） | foundation-strategy |
| `files/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`（或备选路径） | lv-cable-sizing |

- 这些文件由 harness 在容器里写（任务指令本身就要求写 `output/submission.zip` 或 `solution.py`/`model.ifc`），导出器自动收进 `files/…`；**不要**手造空文件/占位文件（fair play：artifacts 必须由 `eval/run.py` 导出；且 grader 只认真文件 → 占位拿 0 分还留把柄）。
- 若某题跑完 `files/` 仍为空（模型没写出来）→ 该题 unusable：重跑（必要时单独重试 + 提醒 gate），并在 #4 标黄。

### 6.3 全局合规清单（过 `kit artifacts` / `kit check`）

- [ ] `artifacts/` 布局：`manifest.json`（导出器写，**不要手改**）、`.gitattributes`、`.gitignore`、29 个 `<task-id>/` 文件夹；每文件夹 `final_message.md` + `files/…`（+ 可选 `trajectory.json` / `deleted.txt`）。
- [ ] 没有 symlink、没有 LFS 指针、没有大小写冲突、路径合法（≤64 层 / ≤1024 B / 文件名 ≤255 B）。
- [ ] 限值：单文件 ≤95 MiB；单任务 ≤256 MiB & ≤2000 文件；`artifacts/` ≤512 MiB & ≤10000 文件；`final_message.md` ≤1 MiB；`trajectory.json` ≤32 MiB（超了导出器会先丢它）；仓库（含 `.git` 历史）≤1 GiB。
  - 体积预估：final_message 29×2–4 KB ≈ 0.1 MB；files 每题 docx/zip 40 KB–2 MB → 10–30 MB；trajectory 29×0.15–1 MB → 5–25 MB；**单次快照 ~15–60 MB**；7 次 commit 的增量累加 < 150 MB（git 压缩后更小）→ 远低于 512 MiB/1 GiB。
- [ ] **harness 一致性**：所有批次期间 `submission.yaml` / `serve.py` / 其他 harness 文件不要动（否则 `harness changed after these artifacts were made` 警告——非阻断，但干净更好）。要改 harness 就在 S0 一次性定稿。
- [ ] 每次 `commit_artifacts=true` 的 commit 是 `artifacts/` 的增量（workflow 里 `git add -A artifacts`）；`manifest.json` 由导出器按 task 合并更新。
- [ ] 收尾验收（docker 侧由总指挥/QA 在 Actions 上跑 `command=artifacts` 与 `command=check`）：
  - `uv run python -m kit artifacts <entry>` → `artifacts/: 29 of 29 dev tasks usable, 0 missing`（accepted）
  - `uv run python -m kit check <entry>` → `ready to submit`
  - `uv run python -m kit validate <entry>` → `ok: lex-ple-harness, google-cloud/gemma-4-26b (…); egress none`
- [ ] Writeup（assist）：写明本地模型与 judge 设置——*worker & judge = 自托管 Gemma 4 26B A4B（GGUF UD-Q4_K_M, llama.cpp llama-server, Kaggle T4×2, `--jinja`, thinking off）；judge = 同一模型（`JUDGE_MODEL=gemma-4-26b`）；无付费 API/无 SiliconFlow；官方会用官方 judge 重评 artifacts*——并更新 40 位 SHA。

---

## 7. 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| Kaggle 无 Docker | 不能在 Kaggle 内跑 eval | 已拆两边（§3）；Actions 有 Docker（历史 13 runs 证明） |
| T4 sm_75 无 bf16；vLLM AWQ 内核可能不支持 Turing | vLLM 起不来 | 主选 llama.cpp+GGUF（不依赖 AWQ）；vLLM 只作冒烟备选（V2） |
| `reasoning_effort` 字段被 llama.cpp/vLLM 拒（400） | 每步 400 | V4：冒烟先测；fixes 改 serve.py/代理剥掉该字段 |
| judge 请求带 `-judge` 后缀 → LiteLLM 无此 model_name | rubric/checks-judge 判分全挂（artifacts 仍导出） | model_list 加 `<alias>-judge` 别名（§3.5）；V3 专测 |
| Cloudflare quick tunnel：125 s 首字节上限（`docs/local-models.md`）；URL 每次变；偶发 502 | 长 prefill 请求 524；会话切换要改 dispatch 参数 | 先预热（V1）；模型加载后才 dispatch；`COMPACT_AT_TOKENS` 若 32k → prefill 更短；备选 ngrok/localhost.run；URL 作为 input 每次传 |
| 单题跑到 6 h deadline（`AGENT_TIMEOUT_SEC` 固定）→ 超过 355 min job 上限 | 该 dispatch 被杀、本批未导出 → 白烧配额 | 小批起步（B0 单题）实测；慢题单独 dispatch；必要时给 `submission.yaml` env 临时加 `TOKEN_BUDGET`（如 2.5M tokens）并接受跑完后再改回（=1 条 warning，2e1fb7a 先例） |
| llama.cpp 前缀缓存不生效 | prefill ×10，单题 >2 h | V5 专测；改 vLLM（APC 默认开）或调 llama.cpp slot cache 参数 |
| 12 h 会话上限 + 30 h/周配额 | 跑不完 | 2 会话 24 h；跨周重置；`--trials 2` 或换 Q3_K_XL 提速；优先保 29/29 usable 再谈质量 |
| Kaggle 账号未手机验证 / 登录过期 | 开不了 GPU | S1 前请用户确认 Kaggle 账号已手机验证；登录态需用户接管（已有先例） |
| gemma-4-26b 质量弱 → 某题 loop 不写文件 | 该题空 → unusable | gate 会逼交文件；仍空则单题重试；记录在 #4 |
| 规则理解偏差（自托管模型 vs "declared model_api"） | 资格风险 | 以官方原文（§2.1）为依据 + Writeup 显式披露；Plan A 同名同权重；Plan B 走官方写明的「跑完改回」路径；两份都在 #4 留档 |
| 并发 dispatch 抢同一模型（单流） | 双方变慢/超时 | **串行**：一次只 dispatch 一条；等它 finish 再下一条 |

---

## 8. 需要总指挥 / 其他会话配合（need）

1. **总指挥**：
   - 裁决 **Plan A（保持 `google-cloud/gemma-4-26b`，推荐）还是其它目标 id**（若选别的 id → 收尾改 `model_api` 出现 1 条非阻断 warning，流程同 Plan B 收尾）；并拍板 `submission.yaml` 的 env（`MAX_OUTPUT_TOKENS`/`COMPACT_AT_TOKENS`/`VERIFY_ROUNDS`）最终值——**跑 artifacts 前一次性定稿，跑中不动 harness**。
   - 授权把 `artifacts_plan/stage2/ple-kit-stage2.yml` 合入 `.github/workflows/ple-kit.yml`（或让 fixes 合）；建 repo secret **`LOCAL_MODEL_KEY`**；决定 `commit_artifacts` 推 **master** 还是 `stage2-artifacts` 分支（workflow 已有 `target_branch` input）。
2. **fixes**：`serve.py` 的 `OPENAI_BASE_URL`/`OPENAI_API_KEY` 优先（可选）+ `harness.py`；若 V4 发现 `reasoning_effort` 400 → 在 serve.py（或代理）省略该字段；确认 workflow 提案与其改动无冲突。
3. **用户**：确认 Kaggle 账号已手机验证、Windows/云电脑浏览器 Kaggle 登录态可用（S1 要在 Kaggle 网页建 notebook 并开 GPU）；如登录过期需要接管一次。
4. **assist**：S4 拿到 29 题结果后更新 Writeup（本地模型/judge 披露 + 跨模型表 + 新 SHA + 3 图重画）。
5. **QA**：对照 §6.3 清单复核；在 runner 上跑 `kit check`（Docker）确认 `ready to submit`；核对新 commit 的 `kit artifacts` 输出。

---

## 9. 关键源码/文档位置（复核用）

- `docs/artifacts.md:33-175`（layout、得 0 条件、警告、fallback、limits、manifest）
- `kit/artifacts.py:2075-2094`（OK/EMPTY 判定）、`kit/artifacts.py:1520-1530`（counts）
- `kit/check.py:744-768`（`--model-base-url` 对 google-cloud 拒绝）、`816-872`（`runtime()`：proxy 分支、exceptions）、`697-727`（`model_endpoint()` localhost→host.docker.internal）、`990`（local_only → unready own-model）
- `kit/models.py:360-392`（环境变量：`MODEL_API`/`MODEL_NAME`/`MODEL_BASE_URL`/`MODEL_API_KEY`/`OPENAI_*`）
- `eval/run.py:386-434`（`judge_env`）、`495-540`（`judge_in_containers`：`-judge` 后缀 + bridge IP 改写）、`1917-1945`（`own_judge`）、`3300-3400`（CLI 参数）
- `kit/spec.py:32`（`AGENT_TIMEOUT_SEC = 6*3600`）
- `docs/local-models.md`（llama.cpp/vLLM/Ollama、Caddy gate、cloudflared、Cloudflare 125 s 提示、§4 冒烟 curl）
- `docs/rules.md:62-72`（fair play）、`docs/models.md`（11 个 id、openai-compatible local-only）
- `sample_submissions/local-model/{submission.yaml,local.env.example,host/Caddyfile,host/cloudflared.yml,README.md}`
- 竞赛页：<https://www.kaggle.com/competitions/physical-engineerings-last-exam/overview>（Minimum Requirements #3/#4、Stage 2 描述、Submission Requirements #3）
- HF：`google/gemma-4-26B-A4B-it`（config.json：30 层、25 sliding/5 full、kv 8/2、head_dim 256/512、max_pos 262144、25.8B BF16 51.6 GB）；`unsloth/gemma-4-26B-A4B-it-GGUF`（UD-Q4_K_M 16.95 GB、UD-Q3_K_XL 12.91 GB、IQ4_XS 13.60 GB）；`cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit`；vLLM `gemma4_tool_parser`（`--tool-call-parser gemma4`，还需 `--reasoning-parser gemma4`）
- Kaggle：Notebooks 文档（T4×2：2 GPU/4 CPU/29 GB RAM/12 h；30 h/周，手机验证）；Kaggle 论坛 522012（Docker 不支持）；P100 退役（2026-09-15，第三方博客 fastero.com）
---

## 10. 总指挥裁决落地（2026-12-18，v2；与 §3.2 / §3.4 / §3.5 / §8 冲突处以本节为准）

**裁决原文要点**（Issue #4，总指挥）：
1. `stage2-fixes` 已合入 master：**master = `e5db1f1`**；`submission.yaml` = `google-cloud/gemini-4-neon`，env `MAX_OUTPUT_TOKENS=65536` / `COMPACT_AT_TOKENS=200000` / `REASONING_EFFORT=high`。
2. 批准 **Plan A 变体**：本地自托管 gemma-4-26B 只作为 dev artifacts 的推理后端；**LiteLLM 的公开别名 = `gemini-4-neon` 与 `gemini-4-neon-judge`**（对齐 submission.yaml 与 eval/run.py 的 `-judge` 后缀）；`artifacts/*/manifest` 里 `model_api` 记 `gemini-4-neon`；Writeup 披露「本地用 Gemma 4 26B 自托管 + 本地 judge」。
3. 已授权：把 `artifacts_plan/stage2/ple-kit-stage2.yml` **基于新 master `e5db1f1` rebase 后推 `agent/artifacts-stage2`**，报总指挥合入；新 repo secret 名 **`LOCAL_MODEL_KEY`**，由总指挥 `gh secret set`。
4. `commit_artifacts` 推到新分支 **`stage2-artifacts`**（从 master `e5db1f1` 切；本会话已建远端分支）；**29/29 后由总指挥合 master**。

**据此做的三处事实修订**

| 项 | v1 方案（§3） | v2 落地（本节） |
|---|---|---|
| LiteLLM 别名 | `gemma-4-26b` / `gemma-4-26b-judge` | **`gemini-4-neon` / `gemini-4-neon-judge`**，两条都映射 `openai/gemma-4-26b` @ `upstream_url`；llama-server 仍 `--alias gemma-4-26b` |
| llama-server 上下文 | `-c 65536`（fp16 KV） | **`-c 262144` + `-ctk q8_0 -ctv q8_0`**（KV 11.2→5.6 GB；权重 16.95 GB → 合计 ≈22.5 GB < 2×T4 32 GB）。原因：新 submission.yaml 的 `COMPACT_AT_TOKENS=200000` 是给 1M 窗口的 gemini-4-neon 调的，本地若只有 64k，serve.py 每一步都会撞 llama.cpp 的 `exceed_context_size_error`（`request (N tokens) exceeds the available context size (C tokens)`；其文案不匹配 serve.py 的 `WINDOW_RE`/`PROMPT_RE`，`context_window` 学不到，只能反复强制 compact） |
| commit 目标 | `master` | **`stage2-artifacts`**（workflow input `target_branch` 默认值；checkout 也用它） |

**workflow 相对 master `e5db1f1` 的最终 diff**（`artifacts_plan/stage2/ple-kit-stage2.yml`，完整替换稿，YAML+bash 语法已校验）：
- inputs 新增：`model_alias`（默认 `gemini-4-neon`）、`upstream_model`（默认 `gemma-4-26b`）、`upstream_url`（required for check/eval）、`target_branch`（默认 `stage2-artifacts`）。
- `checkout` 增加 `ref: ${{ inputs.target_branch }}`；`Write local.env` 只写 `HF_TOKEN`（与 master 一致）。
- 新增 `Start in-job model proxy (self-hosted open-weight upstream)`（`if: command == 'check' || command == 'eval'`）：
  - 先 fast-fail：`GET $UPSTREAM_URL/models`（Bearer `LOCAL_MODEL_KEY`）必须 200；
  - 写 `proxy.yaml`：`gemini-4-neon` 与 `gemini-4-neon-judge` → `openai/gemma-4-26b`，`api_key: os.environ/UPSTREAM_KEY`，`drop_params: true`，`num_retries: 3`，`request_timeout: 3600`，`master_key: os.environ/PROXY_KEY`（每次运行随机 `openssl rand -hex 24`）；
  - `uv run --no-project --python 3.11 --with 'litellm[proxy]==1.90.0' litellm --config ... --host 0.0.0.0 --port 4000`（后台），等 `/health/liveliness`；
  - local.env 追加 `MODEL_PROXY_URL=http://localhost:4000`、`MODEL_PROXY_KEY=$PROXY_KEY`、`JUDGE_MODEL=gemini-4-neon`（→ eval/run.py `judge_in_containers()` 追加 `-judge` → 请求模型名 `gemini-4-neon-judge`）；
  - 经代理对两个别名各做一条 `max_tokens=16` 的 chat smoke。
- `Run` / `Verifier output` 沿用 master；`Upload logs` 多收 `proxy.log`。
- `Commit artifacts`：`git add -A artifacts` → commit → `git pull --rebase origin "$TARGET_BRANCH"` → `git push origin HEAD:refs/heads/$TARGET_BRANCH`。

**新 dispatch 模板**（每批一条，串行；`workflow` 文件须先由总指挥把 `artifacts_plan/stage2/ple-kit-stage2.yml` 覆盖到 master 的 `.github/workflows/ple-kit.yml`）：

```bash
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks="<task ids 逗号分隔>" -f trials=1 -f attempts=1 \
  -f commit_artifacts=true \
  -f model_alias=gemini-4-neon -f upstream_model=gemma-4-26b \
  -f upstream_url="https://<rand>.trycloudflare.com/v1" -f target_branch=stage2-artifacts
```

**env 变更新增的注意点**：
- `MAX_OUTPUT_TOKENS=65536`（旧 16000）：serve.py 每步请求 `max_tokens=65536`；llama.cpp 只按 prompt token 判 `exceed_context_size_error`（`server-context.cpp`：`n_tokens >= n_ctx`），生成到 `n_ctx` 尽头会以 `finish_reason=length` 正常收尾；prompt 到 200k 时剩余窗口 62k，足够。
- `REASONING_EFFORT=high`：serve.py 会带 `reasoning_effort: "high"` 发给 OpenAI 兼容端；llama.cpp 若 400 点名该字段 → serve.py `drop_effort()` 自动去掉重试（`ple-harness/serve.py:2041-2056`）；LiteLLM `drop_params: true` 也会兜底。
- 官方 Gemma 4 chat template（`google/gemma-4-26B-A4B-it/chat_template.jinja`，2026-07-09 版）第 186 行：`{%- set enable_thinking = enable_thinking | default(false) -%}` —— 默认就是关；脚本仍显式传 `--chat-template-kwargs '{"enable_thinking":false}'` 双保险。
- 前缀缓存：llama-server 默认复用槽位 KV 前缀（会话 append-only），长上下文下每步只 prefill 新增后缀（历史均值 ~2k–5k tok/步）。

---

## 11. 裁决修正（v3，2026-12-18）— 不搞别名冒充；dev 阶段 `model_api = google-cloud/gemma-4-26b`

**总指挥修正第 (2) 条**：不对 harness/judge 冒充 `gemini-4-neon` ——
- **dev 阶段** `submission.yaml` 的 `model_api` = **`google-cloud/gemma-4-26b`**（11 个受赞助 id 之一，`kit/models.py:37` 有登记；也是 e5db1f1 之前 master 用过的条目，`7c34e25:submission.yaml`）。于是 `MODEL_NAME=gemma-4-26b`，**manifest 如实记 `gemma-4-26b`**。
- LiteLLM 的公开别名 = **`gemma-4-26b`** 与 **`gemma-4-26b-judge`**（`eval/run.py:506-520` 在 `MODEL_PROXY_URL` 路径给 `JUDGE_MODEL=gemma-4-26b` 追加 `-judge`），两条都指向 `openai/gemma-4-26b` @ `upstream_url`。`ple-kit-stage2.yml` 的 `model_alias` 默认值已改回 `gemma-4-26b`。
- **29/29 跑完后**：由总指挥在 master 把 `submission.yaml` 改回 `model_api: google-cloud/gemini-4-neon`（Stage 2 规则明确允许「先生成 artifacts 再切 model_api」不取消资格）；`kit artifacts` 会多出 **1 条非阻断** `harness changed after these artifacts were made (changed since the run: submission.yaml)`；Writeup 如实披露「本地 Gemma 4 26B 自托管 + 本地 judge（gemma-4-26b）」。
- 其余不变：master 仍 `e5db1f1`；`submission.yaml` 的 env 保持 `MAX_OUTPUT_TOKENS=65536 / COMPACT_AT_TOKENS=200000 / REASONING_EFFORT=high`；secret `LOCAL_MODEL_KEY`；`commit_artifacts` → `stage2-artifacts`；Kaggle 脚本 `-c 262144 -ctk q8_0 -ctv q8_0`（262144 上下文同时兼容 200000 与旧的 48000 两种 `COMPACT_AT_TOKENS`）。

**dev 阶段 master 上要打的一行补丁**（`artifacts_plan/stage2/submission.dev.diff`，`git apply --check` 已过）：
```diff
-model_api: google-cloud/gemini-4-neon
+model_api: google-cloud/gemma-4-26b
```
总指挥应用（submission.yaml 归 MainAgent 所有，我不直接改）：
```bash
git checkout master && git pull
git apply artifacts_plan/stage2/submission.dev.diff   # 或手改这一行
git commit -am "stage2 dev: submission.yaml model_api -> google-cloud/gemma-4-26b (dev artifacts; flip back to gemini-4-neon after 29/29)"
git push origin master
git push origin master:stage2-artifacts               # 同步 dev 分支（stage2-artifacts 现在 == e5db1f1，可快进）
```
（若总指挥先合了 `ple-kit-stage2.yml` 的 workflow commit 到 master，上面 `git push origin master:stage2-artifacts` 同样把 workflow + submission.yaml 一起快进过去。）

**dispatch 模板（v3，默认值）**：
```bash
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks="<task ids>" -f trials=1 -f attempts=1 -f commit_artifacts=true \
  -f upstream_url="https://<rand>.trycloudflare.com/v1"
# 默认：model_alias=gemma-4-26b, upstream_model=gemma-4-26b, target_branch=stage2-artifacts
```

---

## 12. 关键缺陷修正（v4，2026-12-18）：llama-server 静默忽略 `max_completion_tokens` → 必须 `-n 16384`

**事实链（全部对着 llama.cpp master 源与 serve.py 源核过，不是推测）**
1. `serve.py:1248`：`self.token_limit = "max_completion_tokens"`；`serve.py:2200-2210` 每次请求带 `{max_completion_tokens: self.max_output}`（`self.max_output = output_limit()` ≤ `MAX_OUTPUT_TOKENS=65536`）。只在后端**显式 400 点名**时才 `use_max_tokens()` 降级（`serve.py:2027-2040`）。
2. `tools/server/server-task.cpp` 的请求键映射表只有 `{"max_tokens", n_predict}` / `{"n_predict", n_predict}`；`oaicompat_chat_params_parse()` 会把未知键原样留在 `llama_params`，但 slot 只按映射表取值 → **`max_completion_tokens` 被静默忽略，不报错**。
3. `tools/server/server-context.cpp:2328`：`slot.n_predict_max = task.params.n_predict != -1 ? task.params.n_predict : params_base.n_predict;` → 请求没给 `max_tokens/n_predict` 时回落到服务端默认 `params_base.n_predict`，即 CLI `-n/--n-predict`；不设时默认 **-1 = 生成到上下文满**（我们 `-c 262144`）。
4. 后果估算：单步最坏 = 262144 tok ÷ ~25 tok/s ≈ **3 小时/步**；历史均值 455 tok/步、p99 也就几 k，所以平时看不出来，一旦模型进入长输出就直接把 355 min 的 job 打爆，且 artifacts 一个都不落。

**修正（dev 侧，零代码改动）**
- Kaggle 脚本加 `-n 16384`（`NPREDICT` 可覆盖）：单步上限 16k（≈历史均值的 36 倍），最坏 ~11 min；`repeat_last_n` 也随之从 512 提到 16384（`server-context.cpp:7409`），长输出不会陷入复读。
- 脚本新增 `==== 6c` 探针：发一条 `max_completion_tokens: 6` 的请求并打印 `completion_tokens`。`n<=8` 说明服务端其实认这个键（无需兜底）；`n>8` 说明如预期被忽略、由 `-n` 兜底。
- 已用本机 LiteLLM 1.90.0 + mock upstream 端到端验证代理层：`/v1/models` 同时列出 `gemma-4-26b` 与 `gemma-4-26b-judge`；两个别名都以上游 `model=gemma-4-26b` 转发；`stream_options.include_usage`、`tool_choice:"auto"`、tools 全部透传；`reasoning_effort` 被 `drop_params` 静默丢弃（正好，llama.cpp 不会因它 400）。
- **不需要改 workflow / serve.py**：`-n` 是纯 dev 侧兜底；Stage 2 正式跑的是 google-cloud 网关，`max_completion_tokens` 在那边是正确键。

**对总指挥的影响**：已贴 v2 脚本的 notebook **需要重跑一次该 cell**（脚本幂等：`llama-server` 已构建、GGUF 已在 `/kaggle/working` 时只花 ~2–3 min 重启；隧道 URL 会变，重新贴即可）。若不想重跑，本轮 B0 也能跑，但每步没有输出上限，风险自负。

---

## 13. v5（2026-12-18）：把一锅端改成「逐题跑 + 逐题提交」，因为 6h 单题超时会吞掉整批

**问题**
- `AGENT_TIMEOUT_SEC = 6*3600`（`kit/spec.py:32`）：**单题**允许跑 6 h，而 job 上限 `timeout-minutes: 355`。一题卡住就能吃掉整个 job。
- 原 Run 步骤一次 `--tasks a,b,c,d,e` 全塞给 `eval/run.py`，`Commit artifacts` 在 job 末尾才跑 → **一旦超时，已经产出的 artifacts 全部蒸发**。
- 5 题 × 40–60 min = 200–300 min，贴着 355 min 上限，失败概率不低。

**改法（`artifacts_plan/stage2/ple-kit-stage2.yml` = 待合 master 的 v5）**
1. Run 步骤按逗号**逐题**调 `eval/run.py --tasks <one>`，每题包 `timeout ${per_task_timeout_min}m`（默认 75，本机派发用 60）。
2. 每题结束**立刻** `git add -A artifacts` → commit → `pull --rebase origin $TARGET_BRANCH` → push。进度以题粒度落盘，超时/崩溃最多损失当前一题。
3. 单题非零退出不中断整批（`eval_rc` 记最后失败码），`::group::` 便于在日志里按题折叠。
4. 新 input `token_budget`（→ `TOKEN_BUDGET` 环境变量）：`serve.py:1330` 命中后走 `finish("The token budget for this task is used up.")`，**`final_message` 非空** → 14 个 rubric 题靠它保 usable，属"花小钱买确定性"。
5. `run_batches.sh` 同步：`CHUNK=3`（每 run 最多 3 题）、`TASK_TIMEOUT=60`、`BUDGET=0|450000`。

**本地实测**（`bash -e -o pipefail` + 假 `uv` + 临时裸仓）：`a` 正常 → 提交推送；`hang` 被 `timeout` 杀掉 rc=124，**循环继续**；`fail` rc=3 仍提交已有文件、不吞后续；`b` 正常。远端得到 3 个独立 commit，`eval_rc=3` 正确带出。YAML `safe_load` + 每个 `run:` 段 `bash -n` 全绿。

**为什么值得多合一次 master**：29 题按 40–60 min 计是 19–29 h 墙钟；不改的话任何一次卡题都要重跑整批（3–5 题白烧 = 6–10 GPU-h，约一周配额的 1/3）。

---

## 14. Runbook：分批串行口径（`/tmp/ple_drive.sh` 语义，已固化进 `run_batches.sh`）

> 驱动脚本口径：**先 `check` 探活 → B0 单题验 judge → B1..B6 串行**，每批 `commit_artifacts=true` 且 `target_branch=stage2-artifacts`。
> 本机 `/tmp/ple_drive.sh` 未留存副本，下列口径以其行为描述为准，`artifacts_plan/stage2/run_batches.sh` 是等价实现（可直接替代它跑）。

**顺序（不可并行、不可乱序）**
1. `command=check`，`tasks` 空。目的：拉起 in-job LiteLLM（两个别名）+ 打 `$UPSTREAM_URL/models` + 双别名 smoke。**红则立刻停**，不要往下烧 GPU。
2. **B0 = `footing-settlement-verification`（单题）**。唯一目的：验证 `serve.py → 代理 → llama-server` 与 `verifier 容器 → 代理 -judge 别名` 两条链路都通，并落 `artifacts/`。看 3 个信号：`rc=0`、`runs/**/grade.json` 存在且 `usable`、`stage2-artifacts` 上出现 `stage2 dev artifacts: footing-...` 的 commit。
3. **B1→B6 串行**：一批跑完、`verify_artifacts.sh` 复核、再派下一批。理由：同一个 Kaggle 隧道单实例（`-np 1`），并发只会互相排队并把 355 min 的 job 拖死。
4. 每批结束自动 `gh run download` 留档到 `runs/<batch>_<run_id>/`（`grade.json`/`serve.log`/`verifier/`），失败的题带日志进 #4，不重试超过 1 次。

**每批的固定参数**
| 参数 | 值 | 理由 |
|---|---|---|
| `command` | `eval` | 跑 dev 任务 |
| `commit_artifacts` | `true` | artifacts 必须落 `stage2-artifacts` |
| `target_branch` | `stage2-artifacts` | 29/29 后由总指挥合 master |
| `model_alias` / `upstream_model` | `gemma-4-26b` | 与 dev `submission.yaml` 一致（不冒充） |
| `trials` / `attempts` | `1` / `1` | 配额有限，先保覆盖再谈稳定性 |
| `per_task_timeout_min` | `60` | 单题硬上限；v5 才有，未合并前靠 job 355 min 兜底 |
| `token_budget` | `0`（非 rubric）/ `450000`（rubric） | rubric 题靠 `final_message` 判 usable，小预算换确定性 |

**命令（二选一）**
```bash
# A. 驱动脚本（推荐）：CHUNK 控制每 run 题数、BUDGET 控制预算
CHUNK=2 TASK_TIMEOUT=60 bash artifacts_plan/stage2/run_batches.sh https://xxx.trycloudflare.com/v1 B0
CHUNK=2 TASK_TIMEOUT=60 BUDGET=450000 bash artifacts_plan/stage2/run_batches.sh https://xxx.trycloudflare.com/v1 B1,B2,B3
CHUNK=2 TASK_TIMEOUT=60 bash artifacts_plan/stage2/run_batches.sh https://xxx.trycloudflare.com/v1 B4,B5,B6

# B. 纯 gh 等价（一次一批）
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f tasks="<a,b>" -f trials=1 -f attempts=1 \
  -f commit_artifacts=true -f target_branch=stage2-artifacts \
  -f model_alias=gemma-4-26b -f upstream_model=gemma-4-26b \
  -f upstream_url="https://xxx.trycloudflare.com/v1"
```

**批次表（29 题）**：B0 1 · B1 5 · B2 5 · B3 5 · B4 5 · B5 5 · B6 3。**建议执行序不是 B1..B6 字面序**，而是"先 rubric 后文件"：
- 第一波（便宜、确定性高，14 题）：`fire-test-validation-memo, solar-supplemental-review, solar-witness-test-package, landscape-sheet-revision, fire-solve-convergence, les-mesh-resolution, fill-compaction-acceptance, shoring-design-verification, emergency-spillway-check, permission-to-operate-memo, backfeed-energization-reply, pre-application-capacity-response, engineers-estimate-check` + B0 的 footing。
- 第二波（必须落文件，15 题）：`data-hall-mep-routing, data-hall-mep-routing-offset, data-center-site-model, frame-extension-method, lv-cable-sizing, mv-conveyance-study, data-hall-device-takeoff, division-26-specifications, heat-rejection-life-cycle-cost, cooling-water-flush-plan, wind-diaphragm-shear, seismic-diaphragm-shear, roof-deck-design, eor-review-corrections, foundation-strategy`。

**中断/失败处理**
- 隧道断（Kaggle 12 h 上限或重排队）：拿新 `UPSTREAM_URL`，从**未完成的题**继续，已提交的题不会重跑（v5 逐题 push）→ 未合 v5 时必须 `CHUNK=2` 以内，否则一个 run 的尾题全丢。
- 单题 `rc=124`（timeout）：记 #4，题号留给第二遍；不要无限重试。
- `verify_artifacts.sh` 的 usable 数每批都要记账（#4 表格），避免"跑了很多但 usable 没涨"。

---

## 12bis. 更正（2026-12-18 晚）：§12 的结论错了，`max_completion_tokens` 是生效的

§12 说 llama-server 静默忽略 `max_completion_tokens`、单步可能跑满 262144。**本机实测推翻**（llama.cpp `b13435` CPU 预编译 + Qwen2.5-1.5B GGUF，`/tmp/lc`）：

| 请求 | 实测 |
|---|---|
| `max_completion_tokens: 16` | `completion_tokens=16`、`finish_reason=length` → **生效** |
| `max_tokens: 16` | 同上 |
| 都不带（服务端 `-n 128`） | `completion_tokens=128` → `-n` 作为默认上限接管 |

原因：我只看了 `server-task.cpp` 的键映射表，漏了 `oaicompat_chat_params_parse` 里对 `max_completion_tokens` 的处理。

**保留动作**：`-n 16384` 继续留在 Kaggle 脚本里当纯保险（请求不带 cap 时的默认上限），但**不再需要为它重跑 notebook cell**（脚本注释已同步更正）。
**顺带实测**：真 llama-server + 真 LiteLLM 1.90.0（workflow 同配置）下，`tools` + `tool_choice:auto` + 流式 + `stream_options.include_usage` + `reasoning_effort:high` 全部正常：tool_call 增量拼装正确、usage chunk 有值、两个别名都通 → **proxy 段不用改**。

---

## 15. B 计划定论 + 分片合并审计（2026-12-18）

### 15.1 结论：commit（Save & Run All）模式**能**同时托管模型 + 对外隧道，但有三个前提

| 问题 | 结论 | 依据 |
|---|---|---|
| 给不给 GPU | **给**，但要在 Save Version → **Advanced Options → "Run with GPU for this session"** 勾上；Kaggle GPU 文档明确建议"只在 batch 会话里用 GPU" | kaggle.com/page/GPU-tips-and-tricks |
| 允不允许长驻进程 | **允许**。notebook 只有所有 cell 结束才算完成，心跳 cell 挂着就能一直跑到会话上限 | 同上 + notebooks 文档 |
| 超时多少 | **12 h**（TPU 9 h），不受 interactive 的 idle 20/60 min 影响，关掉标签页照跑 | notebooks 文档："Save & Run All runs the notebook in a separate session… must complete within 12 hours" |
| 输出能不能被外部读到 | **运行中只有日志**（View Active Events → ⋯ → Open Logs in Viewer）；**没有运行中拉输出的 API**（`kaggle kernels output` 只在版本结束后有内容）→ 隧道 URL 必须由 notebook 自己推出去 | 版本输出语义 |

**所以**：技术上"能"，但 `UPSTREAM_URL` 送不出来 = 白跑。已实现的出口是脚本里的 `GH_TOKEN` 分支 → 写 repo **Actions 变量 `UPSTREAM_URL`**，workflow 侧 `${{ inputs.upstream_url || vars.UPSTREAM_URL }}` 回落（这 1 行要随 v5 patch 合入，否则 commit 模式不能用）。
**代价**：一次 12 h＝**24 GPU-h**，周配额 30 h，一周只够一次；且 commit 里不能改参数，错了只能停会话重来。

### 15.2 若继续用交互式（推荐）：GGUF / 二进制进 Dataset，只跑 server + tunnel

- **Dataset**：`ple-gemma4-26b-gguf`（private），内含
  - `gemma-4-26B-A4B-it-UD-Q4_K_M.gguf`（16.95 GB）
  - 可选 `llama-server`（b13435 预编译包或自编，~50 MB）
- **挂载路径**：`/kaggle/input/ple-gemma4-26b-gguf/`
- **启动命令差异**（脚本已支持两个覆盖变量，不改代码）：
  ```bash
  GGUF=/kaggle/input/ple-gemma4-26b-gguf/gemma-4-26B-A4B-it-UD-Q4_K_M.gguf \
  BIN=/kaggle/input/ple-gemma4-26b-gguf/llama-server \
  WORK=/tmp bash kaggle_gemma4_server.sh
  ```
  → 跳过 §2 编译（~5 min）和 §3 下载（~12–15 min），冷启动从 ~18 min 压到 **~2–3 min**。`WORK=/tmp` 还能避免 17 GB 文件被快照进版本。
- **生成 Dataset**：交互会话右侧 outputs 面板对已缓存的 gguf 选 "Create Dataset"；或本机 `kaggle datasets create -p <dir>`（需 API token）。
- 权重是开源再分发，**保持 private** 即可。

### 15.3 分片合并审计（master `42ef577` / `26d74fb`）

**口径本身一致**：选片 `k % n == i` 对同一 `tasks` 串是**完备且不相交**的（不会漏题、不会重复跑）；每 shard 上传 `ple-artifacts-<run_id>-s<shard>`，`path: artifacts`。

**但"合并 → 提交"这条腿有三处缺口**：

1. **manifest 覆盖（确定存在，会静默丢数据）**：`artifacts/manifest.json` 是**共享文件**，`tasks` 是按题 id 的 dict；每个 shard 的 manifest 只含自己那几题。朴素覆盖式合并 = 只留最后一个 shard 的 manifest → 其余题**文件在、manifest 不在**，`kit artifacts` 按 manifest 判，等于没跑。
2. **并发推**：master 的 `Commit artifacts` 只有 `skip != 1` 守卫，**没有 shard 守卫**；`b708783`（禁并发推）**未合入**。`shards>1` + `commit_artifacts=true` → 5 个 job 同时对同一分支 `pull --rebase && push`，大概率互相打回。
3. **不可复现**：合并逻辑只存在于 `/tmp/ple_merge.sh`（本机没有），无冲突检测、无覆盖率断言，换个会话就重写一遍。

**处置**：新增 `artifacts_plan/stage2/merge_shards.py`（**按 task key 合并 manifest**；同路径不同字节报冲突；`harness`/`dev_set` 不一致直接拒；`--expect/--tasks` 断言覆盖）。本地四场景实测：并集 `rc=0`、文件冲突 `rc=1`、漏题 `rc=2`、shard 代码不一致 `rc=3`。

**推荐命令链**（`shards>1` 时）：
```bash
gh run download <run_id> -R ijok86037-cyber/ple-harness -p 'ple-artifacts-*' -D runs/shards
python3 artifacts_plan/stage2/merge_shards.py --out artifacts --expect 29 --tasks "$ALL29" runs/shards/*
bash artifacts_plan/stage2/verify_artifacts.sh stage2-artifacts   # 或先就地 kit artifacts
git add -A artifacts && git commit -m "stage2 artifacts: merged shards <run_id>" && git push origin HEAD:stage2-artifacts
```
`shards>1` 时必须 `-f commit_artifacts=false`，直到 `b708783` 合入。

---

## 16. 本轮三问（2026-12-18 22:00 CST / 14:00 UTC）：shards=5 撞不撞 355 min + 29 题合并的可执行命令

状态快照：run `50301704972`（28 题 / shards=5 / commit_artifacts=false）5 个 job 全部 `in_progress` 于 `Run` 步骤（13:08Z 起；13:56Z 查 steps=9/15）。以下只做静态复核，**没有 dispatch 任何 run**。

### 16.1 355 min 评估：算「整 job 墙钟」，最大变量不是模型，是 per-task 镜像 build

先纠正口径：12:06 的告警按「GPU 上 agent 吞吐」估；远端 serverless 的瓶颈**不是**模型（NVIDIA 端点 5 并发实测 2.64 s 全 200），而是**每个任务自己的 docker build**。

**结构（读 ple `eval/run.py`）**
- `stage_for_run → stage_tasks`（`eval/run.py:2816`）在 **任何 attempt 开跑之前**先把本次收到的全部任务过一遍；凡 `task.toml` 里 `verifier_image == "task"` 的，逐个 `docker build -q`（`task_image()`→`_built()`；单题上限 `max(build_timeout_sec, LOCAL_BUILD_SEC=3600)`，"up to 60 min" 即此）。
- 所以 6 题 shard 的墙钟 = **Σ6 次 build（串行、前置）** + Σ6 次 attempt（agent+verifier）+ 固定开销（checkout/uv/下载 2298 个 task 文件 1.7 min/proxy ~1 min/上传）≈ +2.5 min。
- 单题 `AGENT_TIMEOUT_SEC = 6h` 远大于 job 的 `timeout-minutes: 355` → **天花板是 job 的 355 min，不是 agent 超时**。

**实测标定（13 次单题 run；job 墙钟 = gh run `createdAt→updatedAt`，attempt = `result.json` `started_at→finished_at`）**

| 任务 | grading | run | job 墙钟(min) | attempt(min)〔agent s + verifier s〕 | 反推 build(min) |
|---|---|---|---|---|---|
| footing | rubric | 50300299707 (nemotron) | 42.7 | 17.6〔594 + 401〕 | **21.5（日志直接量到：13:03:03→13:24:34）** |
| footing | rubric | 50241293502 (glm-5.2) | 41.9 | 8.7〔444 + 16〕 | ~30 |
| footing | rubric | 50120703522 | 46.5 | 23.7〔1254 + 103〕 | ~20 |
| footing | rubric | 50132921251 | 50.7 | 20.2〔1041 + 98〕 | ~28 |
| solar-supplemental-review | rubric | 50228665200 | 85.2 | 32.3〔1590 + 135〕 | ~50 |
| solar-supplemental-review | rubric | 50222525839 | 46.9 | 7.3〔252 + 16〕 | ~37 |
| engineers-estimate-check | rubric | 50210141168 | 110.1 | 86.2〔5065 + 58〕 | ~21 |
| fire-test-validation-memo | rubric | 50224144294 | 31.4 | 27.7〔1415 + 224〕 | ~1 |
| fire-test-validation-memo | rubric | 50120664302 | 59.5 | 57.1〔3233 + 171〕 | ~0–1 |
| les-mesh-resolution | rubric | 50107075662 | 44.7 | 31.2〔1730 + 87〕 | ~11 |
| les-mesh-resolution | rubric | 50132880475 | 52.4 | 35.9〔2011 + 80〕 | ~14 |
| wind-diaphragm-shear | checks | 50075617872 | 49.7 | 47.9〔2760 + 26〕 | 0（日志无 task 镜像 build 行） |
| wind-diaphragm-shear | checks | 50088246066 | 53.1 | 51.3〔2956 + 27〕 | 0 |

（build 列 = 墙钟 − attempt − ~2.5 min 固定开销。29 题 grading 分布：rubric 14 / checks 12 / checks-judge 3；`time_limit_min` 全 360。）

**结论**
1. 旧模型下**单题均值 56.9 min / 中位 50.7**；build 均值 ~18、中位 ~20，**0（wind 这类）到 50（solar）**，方差极大。
2. nemotron 只省 attempt：footing agent 594 s（比最老 1254 s 快 ~2×，与 glm-5.2 的 444 s 同档）。按 attempt×0.55 折算 13 次观测 → **单题 ≈ 40 min**（含 build）。
3. 28 题 / 5 shard = **6/6/6/5/5**（k%5）。**6 题 shard ≈ 240 min、5 题 ≈ 200 min**，余量 90–125 min → **大概率不撞 355**，预计 ~16:50–17:10 UTC（00:50–01:10 CST）陆续出。
4. 尾部风险：单题 sd≈17 → 6 题和 sd≈41 → 单 shard >355 约 0.3%（5 shard ≈1.5%）；**若 nemotron 并不比旧模型快（attempt 只打 0.8 折）→ 均值 ~48 min/题 → 6 题 ~290 min，撞线 ~8%/shard（5 shard ~30%）**；最坏组合（solar 50 + engineers 63 + 几个 45）可到 300–330。
5. **撞线代价 = 整 shard 颗粒无收**：`export_artifacts()` 只在 `run_attempts()` 全部结束后调一次（`eval/run.py:3551`），355 被杀 → 没 export → `Upload artifacts tree`（`if: always()`）传的是 checkout 里的**旧 artifacts/**（旧 footing）。v5 的逐题 export 未合入。→ 超时 = 白跑；合并会以 rc=2 missing 暴露。
6. 不能靠 shards=8 摊薄：matrix `shard: [0,1,2,3,4]` 硬编码，n>5 时 k%n∈{5,6,7} 的题静默没人跑。
7. 若总指挥传的 INPUT_TASKS 是 checklist 顺序去 footing（我唯一能假设的排序，实际以派单为准）：s2 = `data-hall-mep-routing-offset, engineers-estimate-check, les-mesh-resolution, cooling-water-flush-plan, shoring-design-verification, lv-cable-sizing`（最重），s3 = `eor-review-corrections, solar-supplemental-review, mv-conveyance-study, wind-diaphragm-shear, emergency-spillway-check`（次重），估 ~250 min 量级，仍 < 355。

**监控点（不派新 run）**：`gh run view 50301704972`，job 一 completed 就 `gh run download <run> -n ple-artifacts-<run>-s<i>`；job 到 19:05 UTC（13:10+355）还没完 = 撞线，下载 `ple-logs-<run>` 看 `ple_run.log` 的 `missing` 名单，只补那几题（拆小批）。

### 16.2 29 题合并：一条命令（可直接执行）

前提：`ple-artifacts-50301704972-s0..s4` + footing `50300299707`（success）。

```bash
cd /home/user/Doubao/chats/38460983693620994/ple-harness
bash artifacts_plan/stage2/merge_29_and_push.sh 50301704972
```

按序做 6 件事：
1. `gh run download 50301704972 -p 'ple-artifacts-*' -D /tmp/stage2-merge-50301704972/shards`；`gh run download 50300299707 -n ple-artifacts-50300299707-s0 -D .../footing`。
2. **`prune_stale.py --keep-from .../footing <5 shard>`（本轮新补丁，关键）**：每个 shard 从 `stage2-artifacts`(9d3af53) checkout，其 `artifacts/` 本来就有一份**旧 footing**（glm-5.2、tree `0b21cbf…`、reward 0.0）；`kit` 的 `export.into_entry` 会「保留其它任务文件夹」（`kit/export.py:690`）→ 不剔掉，合并时 `footing/final_message.md`、`trajectory.json` 与新 footing（tree `0b139397…`、0.387）同路径不同内容 → **必报 rc=1 conflict + manifest task conflict**。prune 只删「与新 footing 同名」的旧条目和旧目录。
3. `merge_shards.py --out .../merged --expect 29 --tasks "$ALL29" <footing> <s0..s4>`：按 task key 并 manifest、同路径不同字节报冲突、harness/dev_set 不一致退出 3。**rc=1 conflict / rc=2 漏题（列 missing）/ rc=3 harness 不一致（如 shard 没 checkout stage2-artifacts）→ 不提交直接退**。
4. 在 `git worktree`（`origin/stage2-artifacts` 游离头）里 `rm -rf artifacts && cp -a merged artifacts`（缺 `.gitattributes`/`.gitignore` 时从旧版补），commit + `git push origin HEAD:refs/heads/stage2-artifacts`（非 fast-forward 则 `pull --rebase` 重试一次）。
5. `bash artifacts_plan/stage2/verify_artifacts.sh stage2-artifacts` → 官方 `uv run python -m kit artifacts <snap>`，期望 `29 of 29 dev tasks usable`。
6. `git show origin/master:tools/verify_artifacts.py` → `--expect-tasks 29`，期望 `VERDICT: PASS`（A `google-cloud/gemma-4-26b` / B manifest 一致 / C 29 task `tree==harness.tree` / C2 29 of 29 / D dirty False / E 29 of 29 usable）。**坑：stage2-artifacts 分支自带的 `tools/verify_artifacts.py` 是旧版，不认 `--expect-tasks`（打印 `unknown flag(s)` exit 2），必须用 master 的版本。**

**干跑/本地测试**：加 `--no-push`（只合并不推，worktree 留 `/tmp/stage2-merge-<RUN>/wt`）；`FROM_DIR=/tmp/x` 跳过 gh 下载。本轮已实测：① 只有 footing → rc=2、列 28 个 missing、不提交；② 合成 29 题（**带旧 footing 的 5 shard** + 新 footing）→ prune 5 行 → `RESULT: clean`、`manifest tasks: 29`、commit 成功（`--no-push`）→ 用 master 版 verify 得 `VERDICT: PASS`。

**手工等价**（不用脚本时）：
```bash
RUN=50301704972; W=/tmp/s2merge; rm -rf $W; mkdir -p $W/shards
gh run download $RUN -R ijok86037-cyber/ple-harness -p 'ple-artifacts-*' -D $W/shards
gh run download 50300299707 -R ijok86037-cyber/ple-harness -n ple-artifacts-50300299707-s0 -D $W/footing
python3 artifacts_plan/stage2/prune_stale.py --keep-from $W/footing $W/shards/ple-artifacts-*
python3 artifacts_plan/stage2/merge_shards.py --out $W/merged --expect 29 --tasks "<29 ids>" $W/footing $W/shards/ple-artifacts-*
git fetch origin stage2-artifacts && git worktree add --detach $W/wt origin/stage2-artifacts
rm -rf $W/wt/artifacts && cp -a $W/merged $W/wt/artifacts
( cd $W/wt && git add -A artifacts && git commit -m "stage2 artifacts: 29/29" && git push origin HEAD:refs/heads/stage2-artifacts )
bash artifacts_plan/stage2/verify_artifacts.sh stage2-artifacts
git show origin/master:tools/verify_artifacts.py > /tmp/va_master.py && python3 /tmp/va_master.py /tmp/stage2-verify-stage2-artifacts --expect-tasks 29
```

**合并后 manifest 形态**：`harness.model_api=google-cloud/gemma-4-26b`、`harness.tree=0b139397…`、`harness.commit=9d3af53…`、`tasks` 29 key、`created`=最大者、`merged_from`=6 个目录。之后由总指挥合 master 再切 `submission.yaml`→`google-cloud/gemini-4-neon`（那时 verify 需 `--allow-model-mismatch`，B 变 WARN）。
