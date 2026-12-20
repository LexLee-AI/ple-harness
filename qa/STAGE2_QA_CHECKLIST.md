# Stage 2 QA — Minimum Requirements 门槛核查、容器/构建/协议可测清单与硬编码审计

- 编制：QA 会话 `38461066311196674`
- 时间：2026-12-18 17:40（Asia/Shanghai）/ 09:40 UTC
- 依据：Issue #4 总指挥 Stage 2 工单（comment 7836198631）、官方 kit `kit/README.md`、`docs/models.md`、`docs/protocol.md`、`docs/artifacts.md`、`kit/check.py`、`kit models`
- 红线：本 QA 未调用硅基流动任何接口，未 dispatch 任何 workflow/eval，未代充值/补缴/重试支付；所有验证均为本地离线或只读 GitHub 操作。
- 本 QA 机无 Docker（`command -v docker` = 无），因此 **`kit check` 及真实容器内 build/serve/egress/smoke 均未运行**，下文一律标为 `UNVERIFIED`，不伪造通过。

> **⚠ 现场变动（09:40 UTC fetch 观测，需总指挥确认）**
> `origin/master` 已从 `2e1fb7a` **fast-forward 到 `e5db1f1`**（`e5db1f1` 的父提交 = `2e1fb7a`，作者/提交者 `ijok86037-cyber`，提交时间 `2026-12-18T09:37:04Z`；`origin/agent/stage2-fixes` 与之同一 SHA）。截至最后一条 Issue #4 评论（7836490307，09:37:50Z）没有总指挥合并公告。
> - QA 只读记录，不碰 master，不擅自回退。
> - Stage 1 已提交的 Kaggle Writeup（comment 7835174473）首行仍为 `2e1fb7a…`；`2e1fb7a` 仍是 `e5db1f1` 的父提交、对象仍可访问，但 GitHub 默认分支 HEAD 已不是它。若评审检查“填写的 40 位 SHA = 仓库当前 HEAD”，存在**协调风险**；请在 Issue #4 确认是有意合入 Stage 2 候选，并在 Stage 2 最终重交 Writeup 时同步替换为首行 40 位 SHA。

---

## 0. 审核对象与快照

| 对象 | SHA / 状态 | 备注 |
|---|---|---|
| `origin/master`（09:40 UTC） | `e5db1f1827f34b46671840e7e8089a44e8d9f943` | 刚观测到 FF 自 `2e1fb7a`；Stage 2 候选代码 |
| Stage 1 已提交基线 | `2e1fb7aaf4b6973af81b75313ed226eac91b1be1` | Kaggle Writeup 已 Submitted（1911 词；首行此 SHA）；本轮只读基线 |
| `origin/agent/stage2-fixes` | `e5db1f1`（同上） | fixes 工单交付；本审计对象 |
| `origin/agent/artifacts-stage2` | `01e42c42bc6ee245491f9cd8d9a85120bfb2d9ac` | artifacts worker 方案分支（4 新文件 802 行，未合入 master；本 QA 未逐行复核其方案） |
| `origin/agent/qa` | `4289b5e` + 本文档提交 | 仅写 `qa/` |
| 官方 kit | `/home/user/Doubao/chats/38458675473057282/ple_hack/ple` @ `5cf736f`，Python 3.12.11 venv | `kit validate` / `kit artifacts` / `kit models` 可用；无 Docker |
| 本地 clean export | `qa_stage2_e5db1f1`（`git archive origin/agent/stage2-fixes`） | 离线测试与静态审计对象；另有临时 git worktree 跑 `kit artifacts --json` |

**一句话结论（对 `e5db1f1` 候选）**
1. **硬编码外部 SiliconFlow 端点/key：无（PASS）**；模型环境变量读取与离线 smoke 通过（6/6 + smoke PASS；`kit validate` PASS）。
2. **Stage 2 还不能报 GO**：`kit check` 全流程 `UNVERIFIED`（需 Docker + 合法 `MODEL_PROXY_URL/MODEL_PROXY_KEY`）；`artifacts/` 仍为 1/29 usable、**0 交付文件**、28 missing，且是旧 run 13（SiliconFlow 后端 `glm-5.2`）产物；Writeup 尚未按 Stage 2 rubric 更新重交；`harness.py` 不存在（见 MR-2 说明）。
3. `origin/master` 已变为 `e5db1f1`，与 Stage 1 提交的 `2e1fb7a` 不再相同，需总指挥确认并同步 Writeup SHA。

---

## 1. Minimum Requirements 门槛核查清单（Stage 1 资格门槛，4 条全过）

> 依据：assist 对竞赛 overview 的核对（comment 7836235921）及官方 kit 文档；每条给出“怎么测/当前状态/还差什么”。**Stage 1 当前已提交版本的通过记录只作基线，Stage 2 任何最终提交都必须按最终 commit 重测。**

### MR-1 Kaggle Writeup（≤2000 词、5 项 rubric、3 张必填图 + cover、已 Submit）

| 检查项 | 测试 / 证据 | 当前状态 |
|---|---|---|
| 词数 ≤2000 | 三个口径都算：A 空白分隔、B 表格展开、C 正则去 markdown 符号；保守含 H1、去 HTML 注释与末尾 `---`。Stage 1 终验 A/B = **1950/1950**，C = 1966；实际描述正文 1931（去 H1），+SHA 行 1932 | **Stage 1 基线 PASS**（`2e1fb7a` 提交版，comment 7835174473 / QA 4289b5e）；Stage 2 新稿需重算 |
| 状态 Submitted | Kaggle Writeup 页面 `Submitted!`，可于截止前 edit/resubmit；草稿不计分 | **PASS（Stage 1）**：`https://www.kaggle.com/competitions/physical-engineerings-last-exam/writeups/new-writeup-1797570832692`；QA 本轮未登录 Kaggle 实测 |
| 3 张必填图 | (1) architecture diagram；(2) score-vs-cost plot；(3) failure breakdown **on the 29 dev tasks**；另有 Media Gallery cover（560×280） | **Stage 1 基线 PASS**：4 正文图 + cover；但 Fig 2 `failure_decomposition.png` 是 **7 个 rubric run**口径，**不是 29 dev tasks**；Stage 2 必须重画 |
| 5 项 rubric 内容 | ① Insight & Failure Analysis（25）：真实 dev 失败 + 受控消融 A→B + 失败想法；② Engineering Reasoning（25）：真实轨迹 vs 工程师工作流；③ Cross-Model Generalizability（15）：**29 道公开 dev 题至少 2 个模型**（含本地开源权重/个人 API，尽量跨家族）+ 对比表 + 哪些改动通用/只对一个有效 + 模型对准确率/token 成本影响；④ Efficiency & Scaling（20）：**29 题口径 dev 分 vs 算力预算**图（calls/tokens/runtime/并行验证次数，标平台/headroom）；⑤ Clarity & Visuals（15）：面向非土木/机械/电气背景 ML 研究者、发现前置、3 图、<2000 词 | **Stage 1 基线有覆盖但 Stage 2 必须重写**：缺 29 题跨模型（rubric 3）、29 题失败分解（Fig 2/rubric 1）、29 题 score-vs-budget（rubric 4）；现稿 1911 词 |
| 模型/judge 披露 | 若 dev artifacts 用自托管开源权重或个人 API，须在 Writeup 写明模型与 judge；官方用官方 judge 重评 artifacts | **待写入**：Stage 1 终稿披露了 GLM-5.2/DeepSeek；Stage 2 免费路线重跑后须更新为实际本地模型 + 实际 judge + Kaggle T4×2 硬件等 |
| 首行 40 位 SHA | Project Description 第一行必须是最终提交 commit 的 40 位 SHA | **待替换**：现提交版为 `2e1fb7a…`；Stage 2 新 commit 产生后必须换新 SHA；`KAGGLE_PACK.md` L24 仍 TODO（以 `agent/artifacts-sha@14307bb` 为 Stage 1 取向，但 Stage 2 需重新生成） |

**操作检查**：每次改 Writeup 后必须重跑三口径词数、图件 sha256/像素/大小、正文图题与 Media Gallery 顺序（architecture → score_vs_cost → failure_decomposition，caption 按 Figure 1/3/2），并核对 Kaggle 表单 6 项、Preview、Submit 状态；QA 不代点 Submit。

### MR-2 Project Links、仓库根文件与 unpacked `artifacts/`

| 检查项 | 测试 / 命令 | `e5db1f1` 当前状态 |
|---|---|---|
| Project Links：GitHub 仓库链接 + 40 位 SHA 置顶 | 链接 `https://github.com/ijok86037-cyber/ple-harness`；正文首行 40 hex；`git rev-parse <sha>` 可解析 | **Stage 1 基线 PASS**（`2e1fb7a`）；**Stage 2 待最终 commit 后替换**；当前 master HEAD=`e5db1f1` 与已提交 Writeup 的 SHA 不一致（见顶部警告） |
| 根目录 `submission.yaml` | `test -f submission.yaml`；`python -m kit validate <dir>` | **PASS**：`ok: lex-ple-harness, google-cloud/gemini-4-neon (Gemini 4 Neon); egress none`（rc=0） |
| 根目录入口 `serve.py` / `harness.py` | 根目录有 `serve.py` 且 `submission.yaml` 的 `serve:` 指向它；官方 kit README 示例入口为 `serve.py`，`kit validate` 通过 | **PASS（serve.py）**：`serve: /opt/harness/venv/bin/python {src}/serve.py`。**无单独 `harness.py`**；官方 `docs/artifacts.md` 也写 `serve.py`，`/` 应为二选一。若竞赛页字面检查器/总指挥要求额外薄入口，请 fixes 增加并重跑测试；本项不单独列阻断，但需在 Issue #4 说明口径 |
| LICENSE | 根目录 `LICENSE`；Apache-2.0 或 MIT | **PASS**：Apache License 2.0，11,357 B，`LICENSE` 首行 `Apache License Version 2.0, January 2004` |
| `artifacts/` 为根目录 unpacked 目录，≤512 MiB、≤10,000 文件、无 LFS、无 symlink | `find artifacts -type l`；`du -sb artifacts`；`find artifacts -type f | wc -l`；`git grep -n 'filter=lfs'`；`git ls-tree -r -l <sha> artifacts` | **格式 PASS / 内容 FAIL**：`e5db1f1` 继承 run 13：5 files / **173,098 B** / 无 symlink / 无 LFS（`artifacts/.gitattributes` 为 kit 原样 `* -text -filter -ident -working-tree-encoding`，`.gitignore` 为 `!*`）/ 远低于 512 MiB 与 10,000 文件；但 **仅 1/29 usable、0 交付文件、28 missing** |
| `kit artifacts` 通过 | `python -m kit artifacts --json <clean worktree>`；rc、`accepted`、`problems`、`counts` | **格式通过、覆盖不足**：rc=0，`accepted=true`，`problems=[]`，`counts={ok:1, empty:0, refused:0, missing:28}`；warning 2 条：28 missing；`the harness changed after these artifacts were made (changed since the run: .github/workflows/ple-kit.yml, README.md, RESULTS.md, fixes/stage2_changes.md, serve.py and 3 more)`；`provenance={manifest:"ok", dev_set:"same", harness:"changed", edited:[]}`。官方 `docs/artifacts.md` 归类为 warned 仍评分，非 refused；但 Stage 2 必须替换为合规新产物 |
| 全部 committed & 仓库根 | `git status --porcelain` 空；入口在 repo 根；仓库 `.git` ≤1 GiB；无密钥/LFS | `e5db1f1` archive 51 files / 3.2 MiB / 无 symlink / 无 >1 MiB 文件；commit 对象 blob 总计 5.40 MiB（104 blobs；52 commits），远低于 1 GiB；`serve.py` 无 CRLF；官方 `kit.check.key_lines()` 扫描 0 命中；完整 `kit check files` 阶段因无 Docker **UNVERIFIED** |
| `kit check` 通过（含 build/model/listen/smoke/mcp/cancel/artifacts，末尾 `ready to submit`） | 在带 Docker 的机器跑干净 `kit check --rebuild --cancel-test --env-file <外部 env>`；需本地 Docker daemon，不支持远程 `DOCKER_HOST` | **UNVERIFIED（阻断待办）**：QA 机无 Docker；且需要合法 `MODEL_PROXY_URL` + `MODEL_PROXY_KEY`（不得硅基流动）才能过 `model`/`smoke`。未打印 `ready to submit` 前不得报 Stage 2 GO |

### MR-3 `model_api` 必须为 11 个官方 `google-cloud/<id>` 之一；dev artifacts 模型/judge 披露

| 检查项 | 测试 / 证据 | 当前状态 |
|---|---|---|
| `model_api` 合法 | `python -m kit models` 列出 11 个：`google-cloud/gemini-4-argon`、`gemini-4-carbon`、`gemini-4-neon`、`gemini-4-hydrogen`、`gemini-3.8-flash`、`gemini-3.1-pro-preview`、`claude-opus-5-5`、`gpt-oss-120b`、`glm-5.2`、`gemma-4-26b`、`llama-4-maverick`；`grep '^model_api:' submission.yaml` | **PASS**：`model_api: google-cloud/gemini-4-neon` 在官方列表内；`kit validate` ok；非 `openai-compatible`/`model_base_url` 本地模型条目 |
| 禁止自定义 key / `model_base_url` 绕过 | `submission.yaml` 无 `model_base_url`；无 key/token 字段；`kit validate` 只允许 google-cloud 11 个 | **PASS**：`submission.yaml` 1,973 B（≤16 KiB），无 `model_base_url`，无密钥；env 仅 `MAX_OUTPUT_TOKENS=65536`、`COMPACT_AT_TOKENS=200000`、`REASONING_EFFORT=high` |
| dev artifacts 允许自托管开源权重/个人 API，不要求付费 judge | 须在 Writeup 写明生成 artifacts 的模型与 judge；官方会用官方 judge 重评 artifacts；**生成 artifacts 后把 submission.yaml 的 model_api 换成目标 google-cloud/<id> 再提交不取消资格** | **当前旧 artifacts 不合 Stage 2 新提交口径**：run 13 的 manifest `model_api=google-cloud/glm-5.2`，trajectory `model_name=glm-5.2`，且外部历史记录显示其 worker/judge 走 SiliconFlow（GLM-5.2 + DeepSeek-V3.2）。Stage 2 红线禁止再调硅基流动；必须用免费/本地合规路线重跑并在新 Writeup 披露模型、judge、硬件；不可把旧 run 13 的 1/29 当作 Stage 2 交付 |
| 单一声明目标模型，跨模型实验不影响 `submission.yaml` | 最终 `submission.yaml` 只写一个 `google-cloud/<id>`；跨模型比较写进 Writeup；Stage 2 评测屏蔽自定义 key、外部模型服务器、联网搜索 | **PASS（静态）**：`submission.yaml` 单一 `google-cloud/gemini-4-neon`；`serve.py` 无 web 搜索工具、无外部 URL；`ple-kit.yml` 无第三方模型 endpoint（在线 `check/eval` 仅读 repo secrets `MODEL_PROXY_URL/KEY`，否则 exit 2） |

### MR-4 `kit check` + `kit artifacts` 通过（资格门槛）

- 官方说明：`kit check` 顺序为 `submission.yaml → model(settings) → files → build → model → listen → smoke → mcp → artifacts`（`--cancel-test` 加 `cancel`）；**仅当全部阶段通过、`artifacts/` 合法、`model_api` 属 google-cloud、入口为独立 repo 根且全部 committed 时打印 `ready to submit`**；退出码 0 仅表示已运行阶段通过，不等于 ready。
- 本 QA 已独立运行的离线部分：
  - `kit validate` rc=0（见 MR-2）。
  - `kit artifacts` rc=0，`accepted=true`、`problems=[]`，但 1/29 usable、0 文件（见 MR-2）。
  - 官方 `kit.check.key_lines()` 纯 Python 扫描 `e5db1f1` 全树：**0 命中**（未发现疑似 API key/PEM）。
  - 离线测试：`tests/test_harness_v3.py` → `ALL TESTS PASSED`；`tests/test_review_fixes.py` → 9 项 ok；`tests/test_stage2_env.py` → 6/6 OK（含 0.0.0.0:$PORT WS 绑定 1.46 s）；`tests/stage2_smoke.py` → `stage2_smoke: OK`（详见 §4）。
- **未运行（阻断）**：`kit check` 全流程无 Docker 未跑；`kit build/up` 未跑；真实模型网关/403 model scoping 未测。需总指挥/fixes 在带 Docker 的 runner 上以合规 `MODEL_PROXY_URL`/`MODEL_PROXY_KEY`（kit 自己的 Google Cloud proxy 或合法等价代理，**绝不可硅基流动**）执行并留存 `check.json`、`build.log`、`serve.log`、`egress.log`、`smoke`/`mcp`/`cancel` 日志与 `ready to submit` 输出。

---

## 2. Stage 2 容器 / 构建 / 协议 / 运行时约束可测清单

> 约束来源：`kit/README.md`「Build / Serve / Task / Resource and protocol limits」、`docs/models.md`「What your server receives」、`docs/protocol.md`、`docs/artifacts.md`、`eval/dev_set.yaml`（`time_limit_min: 360`）、`docs/protocol.md`（`agent_timeout_sec: 21600`）。

| ID | 约束（官方值） | 可测方法 / 验收标准 | `e5db1f1` 现状与证据 |
|---|---|---|---|
| S2-01 | `submission.yaml` ≤16 KiB；未知字段拒绝；`env` 不可覆盖 `PORT`/`HOME`/`USER`/代理变量（`HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY`/`NO_PROXY`/`NODE_USE_ENV_PROXY`）/模型变量；`model_api` 11 个 google-cloud 之一；`install` 在 `/opt/harness` 内，Python 用 `uv venv --python 3.12 /opt/harness/venv`（禁用 `python3 -m venv`） | `wc -c submission.yaml` ≤16384；`python -m kit validate` rc=0；逐项检查 `env` 键不在禁止列表；`grep -n 'python3 -m venv'` 必须无 | **PASS（静态）**：1,973 B；`kit validate` ok；env 仅 3 个合法旋钮；`install` 为 `uv venv --python 3.12 /opt/harness/venv && uv pip install --python /opt/harness/venv/bin/python -r {src}/requirements.txt`。真实 build 阶段 **UNVERIFIED** |
| S2-02 | Build 容器：`debian:bookworm` + uv + Node 22；root + 联网；≤**30 分钟**；匿名 clone 含 `.git`；子模块须公开 `https://`；不跑 LFS、不带云凭据；system apt 包不带入 serve | `kit build --rebuild` 或 clean `kit check --rebuild`，记录 `time`、`build.log`；确认无 `apt-get` 依赖在 serve 阶段；`git ls-tree` 检查子模块/ LFS | **部分 PASS（本地模拟）**：`uv venv --python 3.12` + `uv pip install -r requirements.txt` 成功，15 packages，venv 26 MB + src 3.2 MB，Python 3.12.11 / openai 3.26.1 / websockets 15.0.1；**正式 Docker build 时长与镜像内路径 UNVERIFIED** |
| S2-03 | `/opt/harness` bundle ≤**2 GiB packed**、≤**8 GiB unpacked**、单文件 ≤8 GiB、文件名/symlink 目标 ≤1024 字符；仓库含 `.git` ≤1 GiB | 在 builder 容器 `du -sb /opt/harness`、`find /opt/harness -type f -printf '%s %p\n' | sort -nr | head`、路径长度检查、`du -sh .git`；`kit build` 产出的 bundle 实测 | **静态远低于上限（PASS 预估）**：export 3.2 MiB / 51 files；本地 venv 26 MB，总 ~30 MB unpacked；git blob 5.40 MiB / 52 commits；无 symlink/大文件。正式 bundle 数字 **UNVERIFIED**（待 Docker `kit build`） |
| S2-04 | Serve 容器：`linux/amd64`；非特权 **uid 1000**；只读根文件系统；**2 CPU / 4 GB RAM / 512 进程 / 1 GB `/tmp` / 1 GB `$HOME`**；出站仅经 egress proxy 到声明的模型 API host（TLS+SNI）；联网搜索、外部 API、Provider 工具禁止（可能 HTTP 400）；Docker 28+ 禁止访问宿主机服务 | `kit check` 启动 serve 容器并读取 `docker inspect`/`docker stats --no-stream` 或 cgroup `memory.peak`/`pids.peak`；在容器内测非模型外连应被拒/400；检查 `serve.py` 无 web search/provider tools、无外部 URL；`egress.log` 只允许模型 host；做长上下文（`COMPACT_AT_TOKENS=200000`、`MAX_OUTPUT_TOKENS=65536`）跑一轮测峰值 RSS <4 GB | **UNVERIFIED（无 Docker）**；静态 PASS：`serve.py` 仅 Apache 许可证 URL，无 web/search 工具，仅读注入模型环境变量；`taskbridge.py` 与官方 sample 字节一致，只走模型 API + 本地 task MCP 回调。**风险提示**：200k compact + 65k output 在 4 GB 内存下的峰值 RSS 必须实测，不要只凭静态判断 |
| S2-05 | 启动 **120 秒内**在 **`0.0.0.0:$PORT`** 接受 WebSocket 连接 | `kit check` 的 `listen` 阶段计时；`tests/test_stage2_env.py::ServerStartupTest` 测绑定全接口 + 接受 WS；`stage2_smoke.py` 计时 | **本地 PASS；容器阶段 UNVERIFIED**：`taskbridge.py` 第 656/661-662 行 `_ws_serve(on_connect, "0.0.0.0", port, max_size=MAX_FRAME, ping_interval=None)`；`test_stage2_env` 6/6 OK，**0.0.0.0:51987 接受 WS 1.46 s**；`stage2_smoke` **bind + first listen 1.51 s**；正式 `kit check listen` 待 Docker |
| S2-06 | 评测注入：`MODEL_API`（`model_api` 原文）、`MODEL_NAME=<id>`、`MODEL_BASE_URL`、`MODEL_API_KEY`；Claude 额外 `ANTHROPIC_BASE_URL/ANTHROPIC_API_KEY`；Gemini 额外 `GOOGLE_GEMINI_BASE_URL/GEMINI_API_KEY`；`OPENAI_BASE_URL/OPENAI_API_KEY` 始终等于 `MODEL_BASE_URL/MODEL_API_KEY`；只能调用声明模型，其他模型 403；代理空闲 30 min 关连接 | 静态检查 `serve.py` 只用注入变量；跑 `test_stage2_env.py` + `stage2_smoke.py`（只用 OpenAI 名称的 env 做 fallback 端到端）；真实网关测试 `kit check model`（发短 prompt）+ 非声明 model 应 403；观察 `egress.log` 只出现允许 host、无 refused；长流式请求保持活跃 | **离线 PASS；真实网关 UNVERIFIED**：`serve.py` `_first_env("MODEL_NAME")`、`MODEL_BASE_URL = _first_env("MODEL_BASE_URL","OPENAI_BASE_URL")`、`MODEL_API_KEY = _first_env("MODEL_API_KEY","OPENAI_API_KEY")`；`AsyncOpenAI(base_url=MODEL_BASE_URL or None, api_key=MODEL_API_KEY or "none", max_retries=0, timeout=900)`；`test_stage2_env` 6/6 PASS（OPENAI fallback、优先级、空值穿透、Gemini/Claude 默认、缺失变量）；`stage2_smoke` 线上传输 model id `gemini-4-neon`、`reasoning_effort=high`、`max_completion_tokens=65536`，4 次 model call 通过假 SSE gateway；**未调用任何真实模型/Google 网关**（红线） |
| S2-07 | Protocol：1 task = 1 WS 连接；每帧 UTF-8 JSON ≤16 MiB；最多 8 个并发请求（第 9 个会阻塞读取，`done` 需注意）；`exec` 输出 100 KB 截断、`exec/http` 默认 120 s、上限 600 s；`read_file`/`write_file` ≤10 MB/次；`agent_timeout_sec=21600`（6 h，`eval/dev_set.yaml` `time_limit_min: 360`）；超时发 `cancel`，10 s 窗口内发 `done/error`；>20 malformed frames / >16 MiB frame / 服务崩溃=提前结束；egress proxy 空闲 30 min 关闭、256 MiB 内存上限 | `kit check --cancel-test` 必须通过（取消后仍发 `done`）；测试 16 MiB 大帧/10 MB 文件分块写；记录 smoke 是否 `/app/hello.txt` + `done`；查看 `serve.log` 的 `finish()`/verifier 行为；长任务留意 6 h 与 30 min idle；不在 evaluate 中制造 9 并发阻塞 `done` | **离线部分 PASS；容器/MCP/cancel UNVERIFIED**：`taskbridge.py` 与官方 sample 一致（`ping_interval=None`、`max_size=MAX_FRAME`）；`stage2_smoke.py` 4 次 model call、写入 `output/answer.txt` (`hello\nstage2\n` 13 B)、verifier PASS、发 final_message，本地端到端通过；`tests/test_harness_v3.py` 含 scripted loop/rate-limit retry 通过；`test_review_fixes.py` 9 项通过。**`kit check` smoke（`/app/hello.txt` + done）、mcp、cancel 未运行** |
| S2-08 | `artifacts/`：根目录 unpacked、≤**512 MiB**、≤**10,000 文件**、无 LFS/symlink；`manifest.json` 不手改；`artifacts/.gitattributes` 保持 kit 原样；`kit artifacts` 通过；29 个 dev 任务目标 `ok=29, empty=0, refused=0, missing=0`，且 rubric 任务需非空 final_message、非 rubric 任务需至少 1 个非空 deliverable 文件 | clean worktree 跑 `python -m kit artifacts --json`；检查 `counts`/`provenance`/`warnings`；`find artifacts -type l`；`git grep 'filter=lfs'`；`git ls-tree -r -l <sha> artifacts`；用 `eval/run.py --artifacts` 官方 judge 重评（需 Docker+judge）；核对 Writeup 披露 | **格式 PASS / 覆盖 FAIL**：5 files / 173,098 B / 无 symlink / 无 LFS / 低于大小与数量上限；`kit artifacts` accepted=true、`problems=[]`、`counts ok=1 empty=0 refused=0 missing=28`；warning: 28 missing + harness changed（8+ 文件，因 e5db1f1 改了 serve/workflow/submission 等；manifest commit=269a4c1）；旧 manifest `model_api=google-cloud/glm-5.2` / trajectory `model_name=glm-5.2` 来自 run 13；**必须用合规免费路线重跑 29 题并替换旧 artifacts**（详见 §5） |
| S2-09 | 评测规模与资格：56 隐藏题 × 3 次 = 168 次；每题 6 h；均分 ≥**0.138** 才进奖池；按均分–成本 Pareto 排名；judge = Claude Opus 5.5；Writeup 可 unsubmit/edit/resubmit；截止 **2027-01-05 23:59 UTC**（2027-01-06 07:59 GMT+8） | 在合法代理（非硅基流动）做 dev 试跑记录每题 wall time、tokens、峰值内存；确认单题能在 6 h 内 finish；最终提交后由总指挥记录 Stage 2 入口；剩余时间约 18 天；所有模型/token 成本披露进 Writeup | **UNVERIFIED（无真实网关/无 Docker，且本 QA 禁止 dispatch）**：历史 run 13 为 444 s（被临时 token guard 截停）；solar4 1590 s；均非 Stage 2 新配置真实测试；`submission.yaml` 注释声称 ple-bench 56 hidden 排名 `gemini-4-neon 0.507` 为 fixes 引用，本轮未独立核对排行榜 |
| S2-10 | 仓库卫生/密钥：repo 为独立根、全 committed、harness 文件无 LFS、无 API key/PEM、脚本 LF；入口可匿名 clone；不提交任何密钥；COLLAB 约束单文件 ≤5 MB | `git status --porcelain` 空；`python -m kit check` files 阶段（Docker）；官方 `key_lines()` 扫全树；`git grep 'filter=lfs'`；`file`/CRLF 检查；`git rev-parse --show-toplevel`；`git ls-files -s` | **静态 PASS；`files` 阶段 UNVERIFIED**：`serve.py` 0 个 CRLF；无 LFS 属性；`key_lines()` 0 命中；测试中 `sk-smoke-not-a-secret` 等假字符串未触发官方生成密钥正则；本次 archive 51 files / 3.2 MiB，最大单文件 `serve.py` 98,627 B（≤5 MB）；`kit check files` 待 Docker |
| S2-11 | CI/workflow 安全：默认离线 `validate`；在线 `check`/`eval` 需仓库 secrets `MODEL_PROXY_URL`+`MODEL_PROXY_KEY`，否则 exit 2；禁止 SiliconFlow/in-job proxy；`eval` 另需 `JUDGE_BASE_URL/JUDGE_MODEL/JUDGE_API_KEY`；不把密钥写进 repo；`commit_artifacts=true` 会把 artifacts 推回 master，只能由总指挥受控 dispatch | 读 `.github/workflows/ple-kit.yml`；`grep -Ei 'siliconflow|in-job|host_mode|litellm'`（应仅注释说明无）；核对 `if ! grep -q '^MODEL_PROXY_URL='` exit 2；检查 secrets 只在 `env:` 注入、不打印值；确认 QA 不 dispatch | **PASS（静态）**：workflow 无 SiliconFlow/host_mode/in-job proxy；默认 `validate`；`test` 跑 4 个离线测试；在线 `check/eval` 缺 `MODEL_PROXY_URL` 即 `exit 2`；`MODEL_PROXY_URL/KEY` 从 `secrets` 写入 `$RUNNER_TEMP/local.env`（`umask 077`），仅打印键名；`Commit artifacts` 步骤存在且 `git pull --rebase origin master` + `git push origin HEAD:master`，属**高影响操作，QA 不 dispatch，必须由总指挥确认后再跑**；工作流其他外部 URL 仅 `astral.sh/uv` 安装器与 clone `google-research/ple` |
| S2-12 | submission 状态与协作：Stage 1 已 Submitted；Stage 2 改动必须新 commit + 新 SHA + Writeup 重交；QA 只写 `agent/qa` + `qa/`，不碰 master/writeup/artifacts/serve.py，不点 Kaggle Submit，不发 workflow | `git log origin/master`；`gh api` 只读；QA 提交只含 `qa/`；Issue #4 回报；Kaggle 由用户/总指挥操作 | **进行中**：master 已被 FF 到 `e5db1f1`（需确认）；`agent/qa` 新文档只写 `qa/`；Stage 2 新 Writeup/新 SHA 尚未产生 |

---

## 3. 只读审计：`e5db1f1` 是否硬编码外部 SiliconFlow 端点或 key

### 3.1 方法与范围

- 在 `/home/user/Doubao/chats/38461066311196674/qa_stage2_e5db1f1`（`git archive origin/agent/stage2-fixes` 的 clean export）上检查。
- 搜索模式：`siliconflow|api\.siliconflow|SILICONFLOW|zai-org|glm-5\.2|DEEPSEEK|127\.0\.0\.1:4000|host\.docker\.internal|sk-[A-Za-z0-9]{8,}`，以及 `https?://`、`os.environ/getenv`、`api[_-]?key|secret|bearer`。
- 运行官方 `kit.check.key_lines()` 对全树做疑似密钥扫描；只读比对 `taskbridge.py` 与官方 `sample_submissions/taskbridge.py`。

### 3.2 逐文件结论

| 文件 | 发现 | 判定 |
|---|---|---|
| `serve.py`（e5db1f1） | 全文件 `https?://` 仅第 7 行许可证注释 `http://www.apache.org/licenses/LICENSE-2.0`；无 `api.siliconflow.cn`、`zai-org`、`glm-5.2`、`DEEPSEEK`、`sk-`；无硬编码 key；模型配置只来自：`MODEL = _first_env("MODEL_NAME")`、`MODEL_BASE_URL = _first_env("MODEL_BASE_URL","OPENAI_BASE_URL")`、`MODEL_API_KEY = _first_env("MODEL_API_KEY","OPENAI_API_KEY")`（54-67 行）；client `openai.AsyncOpenAI(base_url=MODEL_BASE_URL or None, api_key=MODEL_API_KEY or "none", max_retries=0, timeout=900)`（约 197-203 行）；`__main__` 缺 `MODEL_NAME` 或 base URL 时 stderr 警告（约 2664 行起）；429 分支仅留一般性 TPM 注释 | **PASS**（无硬编码外部端点/key） |
| `taskbridge.py` | 与官方 `sample_submissions/taskbridge.py` **字节一致**（`cmp` 相同）；唯一 URL 为 `http://127.0.0.1:{port}/{self.token}`（第 707 行，本地 task MCP 回调/内部协议）；`_ws_serve(on_connect, "0.0.0.0", port, ...)`（661-662 行）；port 取 `os.environ.get("PORT", 8765)`（656 行）；`ping_interval=None` | **PASS**（官方样例原样） |
| `submission.yaml` | `model_api: google-cloud/gemini-4-neon`；无 `model_base_url`；env 仅 3 个 harness 旋钮；1,973 B；install/serve 符合 README；注释含 ple-bench 排名与模型价格，属说明文本 | **PASS** |
| `.github/workflows/ple-kit.yml` | 无 `api.siliconflow.cn`/`SILICONFLOW_*`/`DEV_JUDGE_*`/`DEEPSEEK_API_KEY`/`host_mode`/in-job LiteLLM；默认 `validate` 离线；在线 `check/eval` 检查 `MODEL_PROXY_URL`，缺失 `exit 2`；只从 repo secrets 写 `$RUNNER_TEMP/local.env`（umask 077，不打印值）；`commit_artifacts` 可推 master（受控，见 S2-11）；工作流级 URL 仅 `astral.sh/uv` 安装器和 clone `google-research/ple` | **PASS**（无外部模型端点/key）；提醒：`commit_artifacts` 是高影响写 master 开关，QA 不 dispatch |
| `requirements.txt` | `openai==3.26.1`、`websockets==15.0.1` | **PASS**（无代理/密钥包） |
| `tests/` | `test_stage2_env.py`、`stage2_smoke.py` 等使用 `127.0.0.1` 本地假 gateway 与 `sk-smoke-not-a-secret`/`sk-openai-style` 等测试字面量；官方 `key_lines()` 0 命中；无外网请求（smoke 仅本机） | **PASS**（离线测试，无真实密钥） |
| 文档/历史/artifacts（非运行时） | `RESULTS.md`、`COLLAB.md`、`analysis/`、`artifacts_plan/`、`fixes/stage2_changes.md` 等保留历史 SiliconFlow/GLM-5.2 说明；`artifacts/manifest.json` 记 `model_api=google-cloud/glm-5.2`，`trajectory.json` 记 `model_name=glm-5.2`（run 13） | **代码不执行这些文档**；但 `artifacts/` 是评分数据：旧 run 13 源自 SiliconFlow 链路，Stage 2 必须替换并在 Writeup 披露新模型/judge；文档保留只作历史记录，不影响运行时审计 |

### 3.3 残余硬化建议（非阻断）

- `serve.py` 在缺 `MODEL_BASE_URL/OPENAI_BASE_URL` 时 `AsyncOpenAI(base_url=None)` 会退回 SDK 默认 OpenAI 地址（实际 Stage 2 始终注入，且 egress 只允许声明模型 host）；建议可选地在 `__main__` 对缺失 base URL/key 直接 `exit(2)` 而不是只警告，避免本地误连；**不是硬编码端点，不阻断本轮**。
- `MODEL_API_KEY or "none"` 在缺 key 时会发 401；同上可选 fail-fast。
- 旧 `artifacts/` 的 `glm-5.2` 来源必须由 artifacts worker/总指挥用免费合规路线替换；仅保留历史文档文字不构成违规，但旧 manifest/trajectory 不应作为 Stage 2 最终交付。

---

## 4. 本轮 QA 独立核验记录（可复现）

### 4.1 官方 kit 检查命令与输出

在 clean export / clean git worktree 上运行：

```bash
# 1) kit models（节选，确认 11 个官方 id 含 gemini-4-neon）
/home/user/Doubao/chats/38458675473057282/ple_hack/ple/.venv/bin/python -m kit models | grep 'gemini-4-neon'
# google-cloud/gemini-4-neon           Gemini 4 Neon

# 2) kit validate（clean export）
/home/user/Doubao/chats/38458675473057282/ple_hack/ple/.venv/bin/python -m kit validate /home/user/Doubao/chats/38461066311196674/qa_stage2_e5db1f1
# ok: lex-ple-harness, google-cloud/gemini-4-neon (Gemini 4 Neon); egress none
# rc=0

# 3) kit artifacts --json（clean git worktree @ e5db1f1）
# accepted=true, problems=[], rc=0
# counts: {'ok': 1, 'empty': 0, 'refused': 0, 'missing': 28}
# provenance: {'manifest': 'ok', 'dev_set': 'same', 'harness': 'changed', 'edited': []}
# warnings:
#  - 28 of 29 dev tasks have no folder and count 0
#  - the harness changed after these artifacts were made
#    (changed since the run: .github/workflows/ple-kit.yml, README.md, RESULTS.md,
#     fixes/stage2_changes.md, serve.py and 3 more)
# 注：在非 git 的 git-archive export 上 provenance.harness='unknown'，不显示 harness changed；
# 以 clean git worktree 的结果为准。
```

### 4.2 离线测试（本地 venv：Python 3.12.11 / openai 3.26.1 / websockets 15.0.1，无外网模型调用）

| 测试 | 结果 |
|---|---|
| `tests/test_harness_v3.py` | 输出 `ALL TESTS PASSED`（含 recomputed_ok、parse_verdict、collapse_guard、scripted loop、pass-without-inspection/recompute re-ask、output-contract dir gate、rate-limit retry） |
| `tests/test_review_fixes.py` | 9 项全部 ok（F1–F10 项；rc=0） |
| `tests/test_stage2_env.py` | `Ran 6 tests in 8.999s` → `OK`；含 `serve.py bound 0.0.0.0:51987 and accepted a WebSocket in 1.46 s`；覆盖 OPENAI_* fallback、MODEL_* 优先、空值穿透、Gemini/Claude 默认、绑全接口+接受 WS |
| `tests/stage2_smoke.py` | `stage2_smoke: OK`；`bind + first listen: 1.51 s`；`model calls: 4`；`model id on the wire: gemini-4-neon`；`reasoning_effort: high`；`max_completion_tokens: 65536`；交付 `output/answer.txt = 'hello\nstage2\n'`；final message 正常；`usage messages: 4`；verifier `PASS accepted (inspected=1, python=True, recomputed=True)` |

### 4.3 构建链路本地模拟（非 Docker）

```text
uv venv --python 3.12 /tmp/qa_harness_build/venv
uv pip install --python /tmp/qa_harness_build/venv/bin/python -r .../requirements.txt
→ 15 packages installed: openai==3.26.1, websockets==15.0.1, pydantic 2.14.4,
  pydantic-core 2.50.5, anyio 4.16.0, httpx2 2.18.1, httpcore2 2.18.1, ...
→ venv 26 MB + src 3.2 MB；Python 3.12.11；openai 3.26.1；websockets 15.0.1
```

注：这是本地 `uv` 模拟，不等价于 `debian:bookworm` builder 容器；正式 `kit build`/`kit check` 需 Docker。

### 4.4 元数据与卫生核对

- `LICENSE`：Apache-2.0，11,357 B；`submission.yaml` 1,973 B（≤16 KiB）；`serve.py` 无 CRLF；`taskbridge.py` 与官方 sample 字节一致。
- `e5db1f1` archive：51 files / 3.2 MiB；git blob 104 个 / 5.40 MiB；52 commits；无 symlink、无 >1 MiB 文件、无 `filter=lfs`。
- `artifacts/`：5 files / 173,098 B（`.gitattributes`、`.gitignore`、`manifest.json` 4,311 B、`final_message.md` 2,022 B、`trajectory.json` 166,478 B）；`.` 无 symlink/LFS；`manifest.harness.commit=269a4c1`、`dirty=false`、`tree=0b21cbf…`；run 13 `footing-settlement-verification` `reward=0.0`、`files={}`。
- 官方 key 扫描：`kit.check.key_lines()` 全树 0 命中。
- `origin/master`：09:40 UTC API 实测 `e5db1f1827f34b46671840e7e8089a44e8d9f943`（fast-forward 自 `2e1fb7a`）；`origin/agent/stage2-fixes` 同 SHA；`origin/agent/artifacts-stage2=01e42c42bc6ee245491f9cd8d9a85120bfb2d9ac`；`origin/agent/qa=4289b5e`（本文档提交前）。

### 4.5 本轮未验证（如实披露）

- `docker` 不存在：`kit check`、`kit build`、`kit up`、Docker smoke/MCP/cancel 均未运行。
- 未连接任何真实模型/官方 Google proxy；`model` 阶段真实连通性、403 模型隔离、egress `allowed/refused` 未实测（仅离线假 gateway）。
- 未登录 Kaggle 页面；Writeup 词数/图/提交状态为引用已记录基线，本轮未重新实测。
- 未调用任何 SiliconFlow API；未 dispatch 任何 GitHub Actions/eval；未改 master/writeup/artifacts/他人分支。

---

## 5. 待办与责任（Stage 2 想报 GO 前必须关闭）

1. **总指挥确认 master 变动**：`origin/master` 已在 09:37 UTC 由 `2e1fb7a` FF 到 `e5db1f1`，无 Issue #4 公告；请确认是否为预期 Stage 2 合入，并决定 Stage 1 已提交 Writeup 首行 `2e1fb7a…` 是否需要在重交时更新（`2e1fb7a` 仍是有效父提交，但 HEAD 已变）。
2. **fixes / 总指挥（Docker 必跑）**：在带 Docker 的 runner 用合法 `MODEL_PROXY_URL` + `MODEL_PROXY_KEY`（非硅基流动）运行 `kit check --rebuild --cancel-test`（干净 repo、全部 committed）；要求 `submission.yaml → model → files → build → model → listen → smoke（写 /app/hello.txt + done）→ mcp → cancel → artifacts` 全过并打印 `ready to submit`；留存 `check.json`、`build.log`、`serve.log`、`egress.log`、smoke/mcp/cancel 日志。若只有 `--no-smoke` 不打印 `ready to submit`，不算完成。
3. **artifacts worker / 总指挥（最大内容缺口）**：用 Kaggle 免费 GPU + 开源权重（或合规 judge）重跑 29 个 dev 任务，产出 29/29 usable 且 rubric 任务非空 final_message / 非 rubric 任务至少 1 个非空 deliverable 文件；替换旧 run 13（1/29、0 文件、glm-5.2 外部链路）的 `artifacts/`；确保 ≤512 MiB、≤10,000 文件、无 LFS/symlink、manifest 正确、全部 committed，`kit artifacts --json` counts `ok=29, missing=0` 且无 `harness changed`（或按规则披露）。**禁止调用硅基流动**。
4. **assist / 总指挥**：按 Stage 2 rubric 重写 Writeup（29 dev tasks 失败分解、29 题至少 2 个模型对比表及“哪些改动通用/只对一个有效”、29 题 score-vs-budget、受控消融 A→B、真实轨迹走查、模型/judge/硬件披露），重画 3 张必填图 + cover，正文 ≤2000 词三口径复算，首行 40 位新 SHA；在 Kaggle 重交（QA 不点 Submit）。
5. **fixes / 总指挥（口径确认）**：根目录无 `harness.py`；官方 `kit validate` 与 kit README 只要求 `serve.py` 入口且当前通过。若竞赛页字面检查/人工审核要求 `harness.py` 存在，则由 fixes 加薄入口并重跑 4 个离线测试 + `kit validate`；否则在 Issue #4 留痕“serve.py 即入口，无需另建”。
6. **QA 下一步**：等最终 Stage 2 commit + 新 artifacts + 新 Writeup 就绪后，按本文档 MR-1..MR-4 与 S2-01..S2-12 从头复验（含新的 `kit artifacts`、`git diff`、词数/图/SHA、最终 Issue #4 报告）；在 `kit check` 与 29 题 artifacts 补齐前，QA 结论保持 **Stage 2 NO-GO / 待补件**，不把局部 PASS 写成总 GO。
---

## 6. 增量复核：`aed1ad5`（dev 运行态，2026-12-18 10:30 UTC）

- **快照更新**：`origin/master` = `origin/stage2-artifacts` = `aed1ad59a5149eef1bf9650155389d0122e84c3d`（父 `e5db1f1`）；`agent/artifacts-stage2` = `cf63830`；`agent/qa` = `c85b9c1`+本文提交。
- **`submission.yaml`**：`model_api: google-cloud/gemma-4-26b`（dev 期），其余 install/serve/env 不变；`kit validate` → `ok: ... gemma-4-26b (Gemma 4 26B A4B); egress none`。
- **workflow 重写**：仅 `check`/`eval` 启动 in-job LiteLLM（`gemma-4-26b` + `gemma-4-26b-judge` → `openai/gemma-4-26b` @ `inputs.upstream_url`），secrets 仅 `HF_TOKEN` + `LOCAL_MODEL_KEY`；`Commit artifacts` 只推 `target_branch`（默认 `stage2-artifacts`）；无 SiliconFlow 引用。
- **CI 证据**：run `50275846644`（aed1ad5，`validate`）success；Unit tests 步 success、proxy 步 skipped、Run 步 success；`ple_run.log` = `ok: lex-ple-harness, google-cloud/gemma-4-26b (Gemma 4 26B A4B); egress none`。→ S2-11 由「静态 PASS」升级为「CI 实测 PASS（离线路径）」。
- **仍阻断**：S2-01/S2-02/S2-04/S2-05/S2-07 的容器阶段未跑（`kit check`）；S2-08 `artifacts` 仍 1/29、0 文件；`LOCAL_MODEL_KEY` 未设置（F6）；最终须切回 `google-cloud/gemini-4-neon`（F1）。明细见 `qa/qa_report_draft.md` §15 的 F1–F6。

---

## 7. 可执行最终门禁：`qa/stage2_gate.sh`

只读脚本，不向被测仓库写入任何文件。用法：

```bash
# 在最终候选 commit 的 clean checkout 上
bash qa/stage2_gate.sh /path/to/ple-harness            # 默认期望 google-cloud/gemini-4-neon
PLE_KIT_PY=/path/to/ple/.venv/bin/python bash qa/stage2_gate.sh /path/to/ple-harness
```

检查项与失败含义：

| 项 | 内容 | 失败含义 |
|---|---|---|
| G1 | 入口是独立 git 仓库根、worktree clean | 未提交改动 / 目录不是仓库根 → `kit check` 也不会 ready |
| G2 | `model_api` = 期望值；头部注释同值；`submission.yaml` ≤16 KiB | dev 状态未切回，或注释与正文不一致（F1） |
| G3 | `kit validate` rc=0 且输出含期望模型 id | 声明非法或仍是 dev 模型 |
| G4 | `kit artifacts --json`：accepted、`ok=29`、`missing/empty/refused=0`、`provenance.edited` 为空、harness-changed ≤1 条 | artifacts 未达 29/29，或存在手工改动目录 |
| G5 | `artifacts/` 无 symlink、≤10,000 文件、≤512 MiB、无 LFS、无 key 样式字符串 | 卫生不合规 |
| G6 | 每个 dev 题：rubric 题有非空 `final_message.md`；非 rubric 题 `files/` 下至少 1 个非空文件 | 交付形态错误（G4 的宽松预览） |
| G7 | Writeup 词数三口径 ≤2000、≥5 张 png、每张 <1 MiB；KAGGLE_PACK 40-hex 仅作提示 | 词数/图件不合规；pack 值不等于 HEAD 时**禁止直接粘贴** |
| G8 | 代码/workflow 中无 `api.siliconflow.cn`/`SILICONFLOW_`/`zai-org` | 仍有硅基流动引用（最终树必须清除） |

双向对照自测（2026-12-18 11:05 UTC）：

- 对 `aed1ad5` 快照：**12 PASS / 5 FAIL** —— G2/G3（仍是 dev `gemma-4-26b`）、G4（1/29）、G6（28 题缺交付）、G8（`writeup/make_figures.py:108` 仍写 “v3.6 route ... SiliconFlow zai-org/GLM-5.2”，即架构图生成器仍描述旧链路，Stage 2 必须重画并改掉）。
- 对人工构造的合规树（切 gemini-4-neon、29 个题目录按 grader 形态填好、删 SiliconFlow 行）：**16 PASS / 1 FAIL**，唯一失败是 G4 由官方 kit 判定 `empty=15`（假文件不在 declared deliverables 路径）且 `provenance.edited` 命中——证明 G4 用的是官方 kit 判定，脚本不会把手工伪造的 artifacts 判成通过。

**注意**：G4 的 `provenance.edited` 非空表示某题目录与 `manifest.json` 记载不一致（手工改过），官方会按异常处理；29/29 必须全部由 `eval/run.py` 导出。

---

## 8. B0 前置风险：GitHub Actions 上 Docker 29 + 宿主机模型代理可达性 —— **VERIFIED-ON-RUNNER（run `50277671015`）**

> **状态：已关闭（VERIFIED-ON-RUNNER）。** 证据：Actions run [`50277671015`](https://github.com/ijok86037-cyber/ple-harness/actions/runs/50277671015)，head `269011d`，`ple-check-local`，`success`，Docker **29.4.2**，`kit check` 四条核心阶段全 PASS 并打印 `ready to submit`：
>
> ```
> [PASS] submission.yaml: lex-ple-harness: google-cloud/gemma-4-26b, egress none
> [PASS] files: 48 files
> [PASS] build: bundle 117 MiB, built in 25 s
> [PASS] model: Gemma 4 26B A4B answered in 0.5 s through the egress proxy
> [PASS] listen: websocket accepted 2 s after start
> [PASS] smoke: hello.txt written, done in 38 s, 2 request(s), 2109 in / 31 out tokens
> [WARN] mcp: ... /app/mcp.txt holds 'apps__secret_word'
> [WARN] artifacts: 1 of 29 dev tasks usable, 28 missing
> ready to submit
> ```
>
> 读法（勿过头）：① 该 run 的上游是 `ple-check-local.yml` 里 alias 成 `gemma-4-26b` 的 `qwen2.5:3b`，证明的是**链路**（serve 容器 → egress proxy → 宿主 `0.0.0.0:4000` LiteLLM）与 Docker 29 不再拦宿主，**不等于真 Gemma 已验证**；② `mcp` 的 WARN 是 3B 替身把工具键名 `apps__secret_word` 当答案写进文件，`taskbridge.py` 与官方 sample 字节一致、协议层无误，属模型侧，非阻断；③ `artifacts 1/29` 属 G-F 未完成，与本风险无关。
>
> 仍需在**真 Gemma** 上复测的只有一条：judge 容器经 `bridge_gateway()`（`eval/run.py:523-527`）访问宿主代理——check 的 `model` 阶段走 `host.docker.internal`，与 judge 路径不同，B0 第 3 步（rubric 题）才是它的证据。

**原始风险描述（保留作背景）**：ubuntu-latest 的 Docker 版本 = **29.4.2**（证据：workflow run `50034275726` smoke 日志 `docker version` 段，2026-12-17）。kit `README.md:84-86` 写「On Docker 28+, the serve container is also blocked from reaching host services on your machine」，而本 workflow 把 LiteLLM 跑在 **runner 宿主机** `0.0.0.0:4000`，由 serve 容器经 `host.docker.internal` 访问（`kit/check.py:model_endpoint()` 改写，`kit/stack.py:891` 加 `host.docker.internal:host-gateway`）；`eval/run.py:518-527` 的 **judge 容器**则经 Docker 默认 bridge 网关 IP 访问同一代理。两条路径在 Docker 29 上都没有历史运行证据（run 1–13 的 judge 走的是外网 SiliconFlow，从未用过本地 judge）。

**风险**：若 Docker 29 拦截「容器 → 宿主 0.0.0.0:4000」，则 ① `kit check` 的 `model` 阶段失败；② rubric/checks-judge 题的 judge 调用失败（14 个 rubric + 3 个 checks-judge 受影响），而 checks 题（12 个）不受影响。

**建议的 B0 三步小步验证（每步失败即停，不连跑 29 题）**：

1. `command=check`（含 kit 的 `model` 探测 + listen + smoke + mcp）——验证 serve 容器 → 宿主代理这条路径。
2. `command=eval`，`tasks=<一个 checks 题>`（无 judge）——验证 harness 在 eval 链路里正常产出交付物。
3. `command=eval`，`tasks=footing-settlement-verification`（rubric）——验证 judge 容器 → 宿主代理这条路径；只有这步通过，rubric 类任务才有意义。

**每步必须留证**：`docker version`（建议加进 workflow 的 Free disk space 步）、`proxy.log`、`egress.log`、`check.json`、`results.json` 的 `judge` 字段。

**若第 1/3 步因宿主不可达失败**，备选（供 lead/fixes 评估，QA 不实现）：① 把 LiteLLM 放进容器并加入 kit 栈同一 Docker 网络，按 `kit model_proxy` 的官方容器化方式跑；② 用 `--model-base-url` + 容器化代理走 `openai-compatible/<model>` 路线（仅本地；最终提交仍须 `google-cloud/<id>`）；③ 将 judge 改为容器内可达的同一网络别名。**不要**为此改成外网第三方 API（红线）。

---

## 9. P0 阻断（B0 前必须解决）：master 会死在 llama.cpp 上下文 400；`command=test` 在 master 上永不成功

### 9.1 A/B 实测（同一份测试文件，离线，同一个 venv）

| 树 | HEAD | `tests/ctx400_smoke.py` | 结果 |
|---|---|---|---|
| `agent/stage2-llama-compat` | `9d3af53` | PASS | `output clamped to 50997 (room 50997)`，`no compaction round needed`，任务完成 |
| `master` | `aed1ad5` | **FAIL** | `AssertionError: serve.py sent error: BadRequestError: 400 … 'type': 'exceed_context_size_error'` → 任务直接判死 |

复现：把 `agent/stage2-llama-compat:tests/ctx400_smoke.py` 原样拷进 `aed1ad5` 的干净导出树，`tests/stage2_smoke.py` 用该树自带的，其余不动。

**为什么重要**：dev 用 `llama-server -c 262144`，而 `MAX_OUTPUT_TOKENS=65536`、`COMPACT_AT_TOKENS=200000`。prompt 一旦逼近 ~196k，llama.cpp 回 400 `exceed_context_size_error`；master 的 `WINDOW_RE`/`PROMPT_RE` 认不出这套措辞，`learn_context()` 学不到窗口与 prompt，`room()` 恒 None，输出上限不收缩，重试仍是同一个超限请求 → 任务失败。29 题里有 360 分钟、22 条 criteria 的长题，命中概率不低。

### 9.2 `command=test` 在 master 上不可能通过

- `ple-kit.yml:79`：`Clone ple kit` 的 `if: ${{ inputs.command != 'test' }}`。
- `ple-kit.yml:181` 的 `Run` 步有 `working-directory: ${{ runner.temp }}/ple` → `command=test` 时该目录不存在，**步骤在任何一行执行前就被 GitHub 判失败**。
- 分支 `d0aa57d` 去掉该 `working-directory`，改成 `( cd "$RUNNER_TEMP/ple" && … )`，只在 kit 真正存在时才 `cd`。

**含义**：Stage 2 要求的"CI 绿（含 test）"在 master 上不可能达成；此前所有"四测试 rc=0"都是本地结果，不是 CI。

### 9.3 分支现状（建议 FF 合入）

- `aed1ad5` → `9d3af53` 线性 5 个提交，**可 fast-forward**。
- 本地 7 个离线测试全过：`test_harness_v3` / `test_review_fixes` / `test_stage2_env` / `test_llama_compat` / `stage2_smoke` / `llama400_smoke` / `ctx400_smoke`。
- `kit validate` → `ok: lex-ple-harness, google-cloud/gemma-4-26b (Gemma 4 26B A4B); egress none`。
- `kit artifacts --json` → accepted=true、problems=[]、`missing=28` 不变（本次导出树无 `.git`，`provenance.harness` 显示 `unknown` 而非 `changed`，属预期）。
- 附带 `tools/verify_artifacts.py`（快速验收脚本）可用，但不是阻断项。

**建议顺序**：FF master → 9d3af53；跑 `command=test`（应为史上第一次绿）→ `command=validate` → 再走 §8 的 B0 三步。别去追 `harness changed` 警告变长（分支多了 tests/ 与 tools/，警告是信息性的）。

---

## 10. `tools/verify_artifacts.py` 会把 1/29 判成 PASS（工具口径过松，别拿它当验收）

实跑（master `9d3af53` 导出树）：`python3 tools/verify_artifacts.py . --allow-model-mismatch` →

```
ok   A submission.yaml model_api: google-cloud/gemma-4-26b
WARN B manifest.harness.model_api: artifacts made with 'google-cloud/glm-5.2', entry declares 'google-cloud/gemma-4-26b'
ok   D manifest.harness.dirty: False
ok   C every task tree == manifest.harness.tree: 1 task(s)
     footing-settlement-verification: 0 file(s), final_message
ok   E tasks with a payload: 1 of 1
VERDICT: PASS
```

问题在两处，都会让 Stage 2 的「29/29」被误判为通过：

1. **E 的条件是 `usable > 0`**，不是"每题都有 payload"；只要有一题有 `final_message.md` 就判 ok。
2. **分母取自 `manifest["tasks"]`**，不是 dev_set 的 29。manifest 只有 1 题时，输出是「1 of 1」，看起来完美。

建议补丁（`tools/` 属 fixes 目录，QA 不直接改）：

```python
  ap = argparse.ArgumentParser()
  ap.add_argument("--expect", type=int, default=0,
                  help="expected task count (29 for the dev set)")
  ...
  say(len(tasks) >= expect if expect else len(tasks) > 0,
      "E task count", f"{len(tasks)} of {expect or len(tasks)}")
  say(usable == len(tasks), "F every task has a payload",
      f"{usable} of {len(tasks)}")
```

验收命令应写成 `python3 tools/verify_artifacts.py . --allow-model-mismatch --expect 29`，并同时要求 `F` 行 ok。`kit artifacts` 仍是权威（它会给 `missing=N`），这个脚本只是快速自检——但自检不能比权威更宽松。

---

## 11. `kit check` 首次在 Actions 上跑到 `ready to submit`（run `50277671015`，commit `269011d`）

**结论：§8 的 P1 风险（Docker 29 下容器→宿主代理）已关闭。** 但这次跑的是 Ollama 替身，不等于"Gemma 4 26B 已验证"。

阶段表（`ple_check.log` 原文）：

```
[PASS] submission.yaml: lex-ple-harness: google-cloud/gemma-4-26b, egress none
[PASS] files: 48 files
[PASS] build: bundle 117 MiB, built in 25 s; image plebench-serve:e29f45f81e9bbedd
[PASS] model: Gemma 4 26B A4B answered in 0.5 s through the egress proxy
[PASS] listen: websocket accepted 2 s after start
[PASS] smoke: hello.txt written, done in 38 s with 2 request(s), 2109 in / 31 out tokens; final message 'HDR'
[WARN] mcp: done after 6 request(s), but /app/mcp.txt holds 'apps__secret_word'
[WARN] artifacts: 1 of 29 dev tasks usable, 28 missing
ready to submit
```

**读法（重要，别误读）**：

1. `model: … answered in 0.5 s through the egress proxy` 证明的是**链路**：serve 容器 → egress proxy → 宿主 `0.0.0.0:4000` 的 LiteLLM。上游是 runner 上的 `qwen2.5:3b`（`ple-check-local.yml` 里别名成 `gemma-4-26b`），**不是真的 Gemma**。所以这条只能写"声明模型名下的链路通"，不能写"Gemma 4 26B 可用"。
2. `build 25 s / 117 MiB`、`listen 2 s`（限 120 s）、`smoke 38 s / 2 请求 / 2109 in / 31 out` —— 容器规格、启动时限、协议握手都在预算内。
3. `mcp` 是 **WARN 不是 FAIL**（所以仍 `ready to submit`）。`/app/mcp.txt` 里是工具名 `apps__secret_word` 而不是随机词，说明模型把"工具名"当答案写进文件。两种可能：① 3B 替身模型不会用 MCP；② harness 没把 MCP 工具结果回灌给模型。**现有上传物不足以判定**，需要 `serve.log`/`trajectory`。
4. `cancel` 未跑（没传 `--cancel-test`），不影响 `ready to submit`。

## 12. 证据缺口：`check.json` 这次仍然没上传（路径指错了目录）

`kit check` 的工作目录是 `$HOME/.cache/plebench/<entry>`（`kit/build.py:161`，日志末尾 `ready to submit (logs in /home/runner/.cache/plebench/lex-ple-harness)` 也印证），而 `ple-check-local.yml` 的诊断与上传写的是：

```yaml
${{ runner.temp }}/ple/runs/**/check.json
${{ runner.temp }}/ple/runs/**/egress.log
${{ runner.temp }}/ple/runs/**/serve.log
${{ runner.temp }}/ple/runs/**/build.log
```

`ple/runs` 是 **eval** 的产物目录，`kit check` 不写那里。所以 artifact 里只有 `ple_check.log`、`proxy.log`、`ollama.log` 三个文件。

**应改为**（`Upload logs` 的 `path:` 增加，诊断同路径）：

```yaml
            ${{ runner.temp }}/ple_check.log
            ${{ runner.temp }}/proxy.log
            ${{ runner.temp }}/ollama.log
            /home/runner/.cache/plebench/**/check.json
            /home/runner/.cache/plebench/**/egress.log
            /home/runner/.cache/plebench/**/serve.log
            /home/runner/.cache/plebench/**/build.log
            /home/runner/.cache/plebench/**/*.log
```

（GitHub 托管的 ubuntu 上 `$HOME=/home/runner`；写死路径比 `~` 稳。）

有了 `check.json` 才能逐阶段看时间、失败项与 `unready` 原因；有了 `serve.log` 才能判 `mcp` 那个 WARN 是模型弱还是 relay 有 bug——这两件事直接决定 MCP 类 held-out 题敢不敢交。

---

## 13. 更正 + 新事实：`kit` 完全不比对 artifacts 与声明模型（F2 的性质因此变了）

**更正**：此前把「artifacts 的 manifest 模型 ≠ submission 声明模型」写成 kit 会报的警告，不准确。全 kit 搜索 `model_api` 只有三处用途：`models.py`（解析/校验 11 个 google-cloud id）、`spec.py`（读 submission.yaml）、`export.py`（把 `model_api` 写进 manifest）。**没有任何一处把 `manifest.harness.model_api` 与 submission 的 `model_api` 做比较**。

实证：当前 master 树的 artifacts 是 run 13 的 `glm-5.2` 产物，submission 声明 `gemma-4-26b`，`kit artifacts --json` 仍返回 `accepted: true, problems: []`，警告只有「28 missing」和「harness changed」两条，**没有模型不一致**。会报这条的只有我们自己的 `tools/verify_artifacts.py`（§10 的 B 行）。

**这改变了 F2 的性质**：

- 它不是工具门禁问题（`kit check`/`kit artifacts` 都不会因此失败），而是**交付物内部可见的不一致**：`artifacts/manifest.json` 里会明写 `"model_api": "google-cloud/gemma-4-26b"`，而 `submission.yaml` 写 `gemini-4-neon`。任何人（含主办方）打开 manifest 就能看到，Writeup 披露只能解释、不能消除。
- 竞赛页原文允许「本地/自托管模型产出后在提交前切到目标模型」，前提是"记录用了哪种本地模型和裁判设置"。所以两条路都合规，区别在**一致性**：
  - 路线 A（零不一致）：最终仍声明 `google-cloud/gemma-4-26b`，manifest 与 submission 逐字一致，无需解释。代价是排行榜按 26B 计分（hidden 均分 0.401 vs 0.507 的已知差距）。
  - 路线 B（分数优先）：最终声明 `gemini-4-neon`，manifest 仍是 gemma，必须在 Writeup 里逐字披露「artifacts 由自托管 Gemma 4 26B 产出」。
- QA 建议：**若 Stage 2 的目标是"进奖池 + 过 rubric"而不是冲榜，选 A**；只有确定要冲榜才选 B，且 B 的披露必须写进 Writeup 正文而不是脚注。

**顺带**：`kit check` 的 `model` 阶段只探测连通性，不校验模型身份（run `50277671015` 用 qwen2.5:3b 顶替 gemma 也 PASS），所以「`kit check` 通过」永远不能当作「声明模型已验证」的证据。

---

## 14. Stage 2 验收状态板（截至 run `50277671015`，2026-12-18 18:50 CST）

| 门 | 要求 | 当前状态 | 证据 | 还差什么 |
|---|---|---|---|---|
| G-A 仓库/入口 | 根目录 `submission.yaml` + `serve.py`，`kit validate` ok | **PASS** | `ok: lex-ple-harness, google-cloud/gemma-4-26b; egress none` | — |
| G-B 构建/启动 | 镜像可建、120 s 内绑 `0.0.0.0:$PORT` | **VERIFIED-ON-RUNNER**（run `50277671015`） | `build 25 s / 117 MiB`、`listen 2 s`（限 120 s） | 真 Gemma 下复测（B0） |
| G-C 模型连通 | 声明模型经 egress proxy 可达 | **VERIFIED-ON-RUNNER**（链路，非模型身份） | `model: answered in 0.5 s through the egress proxy`（上游为 qwen2.5:3b 替身） | 真 Gemma 下复测（B0） |
| G-D 协议 | smoke 完成、MCP 可用 | **PASS + 非阻断 WARN** | `smoke 38 s / 2 req / 2109 in / 31 out`；`mcp` WARN 系 3B 替身把工具键名 `apps__secret_word` 当答案（协议层与官方 sample 字节一致） | 真 Gemma 上观察一次 MCP 题 |
| G-E `kit check` 结论 | `ready to submit` | **VERIFIED-ON-RUNNER**（替身上游） | run `50277671015` rc=0，末行 `ready to submit` | 真 Gemma 下重跑 |
| G-F artifacts | 29/29 usable、manifest 一致、≤512 MiB/10k | **FAIL** | `1 of 29 usable, 28 missing`；内容为 run 13 `glm-5.2` | 29 题批量导出 |
| G-G Writeup | 29 题跨 ≥2 模型对比、失败分解、score-vs-budget、≤2000 词、3 图、cover | **FAIL** | Stage 1 稿 1911 词、7 rubric run 口径 | Stage 2 重写 |
| G-H 模型声明 | 最终 `model_api` 与 manifest 一致（或 Writeup 逐字披露） | **未定** | kit 不比对（§13） | 总指挥选 A/B 路线 |
| G-I 最终 commit | 干净树、首行 40 位 SHA 同步 Writeup/`KAGGLE_PACK.md` | **未定** | master 仍在动 | 定稿后统一替换 |

**结论：Stage 2 仍 NO-GO（G-F、G-G 未过；G-D 待证据；G-H/G-I 待决策）。** 已关闭的门：G-A、G-B/G-C 的链路部分、G-E 的替身部分；新增的确定性结论是「Docker 29 + 宿主代理这条路在 Actions 上能跑通」，因此 B0 的真实风险已从"可能连不上"收敛为"真 Gemma 的质量与稳定性"。

---

## 15. P3：`timeout-minutes` 与任务时限的算术（会让"跑到一半"的题零证据）

- dev_set 每题 `time_limit_min: 360`（6 h）；GitHub 托管 runner 单 job 上限也是 6 h（360 min）。
- `ple-kit.yml` 设 `timeout-minutes: 355`，扣掉 checkout/install/build（实测 build 25 s、install 视缓存 1–5 min、Kit 克隆 10 s）后，**单题可用预算 ≈ 340–350 min < 360**。
- `ple-check-local.yml` 设 `timeout-minutes: 150`，更短；它用于 smoke 可以接受，但**任何超过 150 min 的题都会被无声杀掉**，`results.json` 不会写。
- 实测历史最长单题 1 h 25 m（solar4），所以当前不致命；但 29 题里若有接近上限的题，结果会是"没有记录"而不是"低分"，容易被误读成工具故障。

**建议**：批量阶段一律 `--tasks` 只放 1–2 题（`run_batches` 的 CHUNK=2 方向正确）；单题 dispatch 时把 `timeout-minutes` 提到 360（GitHub 上限），并心里清楚"超过 5h45m 的题注定拿不到结果"。

**另**：`eval/run.py` 没有 `--time-limit` 之类的覆盖参数（`grep` 无匹配），所以不能靠 CLI 把 smoke 的时限压到 30 min 来快速失败——想快只能选题（优先单文件交付的 checks 题）。

---

## 16. 增量复核：候选 `67aa57b`（= `9d3af53` + `ple-check-local` 的 eval 分支）

`bash qa/stage2_gate.sh /tmp/qa_gate_67aa57b`（clean 导出，kit 3.12.11）→ **pass=12 / fail=5**，5 条 FAIL 全部是已登记的 Stage 2 缺口，无新增回归：

| FAIL | 说明 | 归属 |
|---|---|---|
| G2 `model_api=gemma-4-26b`（期望 gemini-4-neon） | dev 期如此；头部注释已是 gemini | 待最终切换 |
| G3 `kit validate` 点名 gemma | 同上 | 待最终切换 |
| G4 artifacts `ok=1 / missing=28` | 旧 run 13 产物 | G-F |
| G6 28 题交付形态缺失 | 同 G4 | G-F |
| （G6 明细）rubric 题缺 `final_message`、非 rubric 题缺交付文件 | 28 题全缺 | G-F |

其余 12 项全 PASS：`submission.yaml` 1,971 B ≤16 KiB、头部注释与声明一致、artifacts 无 symlink/LFS/密钥、5 文件 181,290 B ≤512 MiB、Writeup 三口径 1907/1895/1924 ≤2000、4 图 + cover 均 <1 MiB、代码与 workflow 无 SiliconFlow 引用。

**注意 G7 的第四口径**：`hyphen-info = 2064`（连字符拆分 + 图片 alt 计入）。Stage 1 已提交版也是这个量级且 Kaggle 接受，说明 Kaggle 计数器接近前三口径；但 Stage 2 重写仍应把前三口径压到 ≤1950，别贴着 2000 走。

---

## 17. 路线 A 落地后暴露的两处"按 gemini 写的"残留（必须在 29 题导出前改）

总指挥裁决路线 A：`model_api` 冻结 `google-cloud/gemma-4-26b`。QA 已把 `stage2_gate.sh` 默认期望改为 gemma 并复跑 `67aa57b` → **pass=13 / fail=4**，其中唯一"代码侧"FAIL 就是下面第 1 条；另外 artifact/writeup 两条属 G-F/G-G 未完成。

### 17.1 `submission.yaml` 头部注释仍写 gemini（与冻结值矛盾）

原文（`origin/master:submission.yaml`）：

```
# Declares one of the eleven google-cloud/<id> models: google-cloud/gemini-4-neon.
#   gemini-4-neon   0.507  <- chosen (highest of the 11 sponsored models)
# gemini-4-neon: 1,048,576-token context, 65,536 output tokens ..., $3 / $15 per M tokens
```

问题：① 声明值已是 gemma，注释却说 gemini 且标 `<- chosen`；② 1,048,576 上下文与 $3/$15 是 gemini 的参数，不是 gemma-4-26b 的；③ 路线 A 的全部价值就是"manifest 与 submission 逐字一致、零解释成本"，留着这段等于自己制造不一致，而且是**文件第一屏**。

建议改法（数值按我们自托管的实际窗口）：把第一行改成 `google-cloud/gemma-4-26b`；把 `<- chosen` 移到 gemma 行，并注明"declared: the model we self-host, so artifacts, dev judge and the declared model are the same"；把 1M/$3/$15 那段改成"served locally by llama.cpp at 262,144 tokens; price list entry not used for the dev budget"（或直接删掉价格句）。

### 17.2 env 是照 1M 窗口配的，在 262,144 下每个 compaction 边界必吃一次 400

- 自托管 `llama-server -c 262144`；
- `COMPACT_AT_TOKENS=200000`、`MAX_OUTPUT_TOKENS=65536`；
- 相加 = **265,536 > 262,144**，也就是 compaction 阈值之上再要 65k 输出，必然超窗。

`9d3af53` 的修复让这件事"可活"（学窗口 → 把 `max_completion_tokens` 收到 room ≈ 51k 重发），代价是**每次 compaction 边界多一次 400 往返**，且该轮输出被压到 ~51k 而非 65k。

建议：`COMPACT_AT_TOKENS` 调到 **180000**（180000 + 65536 = 245,536，余 16.6k 给估算误差），或 `MAX_OUTPUT_TOKENS` 降到 50000。两者取其一即可，改一个数、跑一遍 `ctx400_smoke` 确认不回归。

### 17.3 时序

两处都必须在 **29 题批量导出之前**改完。导出之后再动 `submission.yaml`/env，`artifacts/manifest.json` 的 harness 摘要就会变成 `changed`，要么重跑、要么在终验里多一条解释。

### 17.4 同批建议：`REASONING_EFFORT: "high"` 在 gemma 上是"每任务一次 400"

`submission.yaml` 的 env 现为 `MAX_OUTPUT_TOKENS 65536 / COMPACT_AT_TOKENS 200000 / REASONING_EFFORT high`。

llama.cpp 的 Gemma 4 聊天模板不接受该参数，会回 `reasoning_effort "high" is not supported by the chat template`（`tests/llama400_smoke.py` 就是照这条写的，说明 dev 期真实遇到过）。`serve.py` 的 `drop_effort()` 能识别并去掉参数重发，所以不会死；但**每个任务的新 Agent 第一次调用都会白吃一次 400**，29 题就是 29 次，日志里还会留下一串 `BadRequestError`，容易被误读成故障率。

建议：路线 A 下把 `REASONING_EFFORT` 从 env 删掉（gemma-4-26b 不是 reasoning 模型，harness 不传该参数时行为不变），或改成模板接受的级别。改完用 `tests/llama400_smoke.py` 验：期望"1 rejected, 0 after"而不是现在的"1 rejected, 4 after"。

---

## 18. 复跑：`41aaaaa`（含 `ple-check-local.yml` + `verify_artifacts` 修复）不破坏任何测试

**对象**：`origin/master` = `41aaaaa`（父 `67aa57b`；`ple-check-local.yml` 已存在，`tools/verify_artifacts.py` 已按 §10 修：1/29 不再 PASS）。干净导出 `/tmp/qa_41aaaaa`（`git archive`），`kit` 3.12.11 venv。

**A. 4 个单测脚本，26 条用例全过**

| 脚本 | 用例数 | 结果 |
|---|---|---|
| `tests/test_harness_v3.py` | 7（parse_verdict / collapse_guard / scripted loop / pass-without-inspection / pass-without-recompute / output-contract / rate-limit） | ALL TESTS PASSED |
| `tests/test_review_fixes.py` | 6（F3 / F4 / F4b / F5 / F6 / F10） | 全 ok |
| `tests/test_stage2_env.py` | 6 | `Ran 6 tests … OK` |
| `tests/test_llama_compat.py` | 7（context_full / drop_effort×2 / hosted / learn_context / remedy / unrelated） | `PASSED` |

**B. 3 个端到端 smoke 全过**（离线假服务端，127.0.0.1）

- `tests/stage2_smoke.py` → `verifier round 1/2: PASS`
- `tests/llama400_smoke.py` → `LLAMA400 SMOKE OK: 400 -> drop_effort -> task finished`
- `tests/ctx400_smoke.py` → `CTX400 SMOKE OK: window/prompt learned, output clamped`

合计 **7 个脚本 / 26 条单测用例 + 3 条端到端**，全部 rc=0。

**C. kit 与门禁（17 项 `stage2_gate.sh`）**

- `kit validate` → `ok: lex-ple-harness, google-cloud/gemma-4-26b (Gemma 4 26B A4B); egress none`
- `kit artifacts --json` → `accepted True / problems [] / {ok:1, missing:28}`（未变，属 G-F）
- `stage2_gate.sh` → **pass=13 / fail=4**：`G2 头部注释仍写 gemini`、`G4 artifacts 1/29`、`G6 交付形态 28 题`，以及 `G1 entry is not a git repository root`（`git archive` 导出无 `.git` 的方法性假阳性，真仓库 check-out 上不出现）。
- **无回归**：`ple-check-local.yml` 与 `verify_artifacts` 改动未影响 `kit validate`/`artifacts`/任何测试；`G8 no SiliconFlow` 仍 PASS（新 workflow 只引用 Ollama/LiteLLM）。

---

## 19. 评审：master `6ab1806` 的 eval 分片改造（`ple-kit.yml`）

**对象**：`.github/workflows/ple-kit.yml` @ `origin/master` = `6ab1806`（`a297c8a` 引入、`42ef577` 修接线；行号按该版本）。**结论：方向可用，但 2 个 P1（静默漏题 / 绿色空跑）+ 2 个 P2（skip 的 shard 仍起代理；commit 无守卫可推 master）+ 若干 P3。`shards` 必须 ≤5、`commit_artifacts` 必须 false、runbook §3 命令必须补 `-f tasks`。**

### 19.1 P1-1 `shards>5` 静默漏题

- `strategy.max-parallel: 5`、`matrix.shard: [0,1,2,3,4]` 写死 5 个（L70–73）；`Shard selection` 取模 `k % n == i`，n = `inputs.shards`（L101–106）。
- `shards=6`：`i` 只有 0..4，凡 `k%6==5` 的题没有任何 job 接 → **run 绿色 success、题却少了**，无任何断言。
- 修复：`n = int(SHARDS)` 后校验 `1 <= n <= 5`，否则 `exit 1`。

### 19.2 P1-2 空 `tasks` + `shards>1` = 5 个 job 全 skip、整 run 绿色空跑

- `inputs.tasks` 默认 `""`（L30–31 注释写 "empty = all"）；但分片分支 `tasks=[]` → 每个 shard `T=""` → `skip=1`（L108–109）→ Clone / Run / Upload artifacts tree 全被 `skip != '1'` 跳过；只剩 proxy 与 Upload logs → **run 结论 success，0 题执行**。
- `shards=1` 空 tasks 是「全跑」（Run 不传 `--tasks`，L241），`shards>1` 空 tasks 是「全不跑」——同一个空值两种相反语义。
- **runbook §3 的 5 路并行示例命令（`artifacts_plan/STAGE2_RUNBOOK.md` L44–47）恰好没有 `-f tasks`** → 照抄即空跑。
- 修复：分片分支里 `if not tasks: exit 1`；runbook 命令补 `-f tasks="..."`。

### 19.3 P2-1 被 skip 的 shard 仍跑 `Start in-job model proxy`

- L158：`if: ${{ inputs.command == 'check' || inputs.command == 'eval' }}` —— **没有 `steps.shard.outputs.skip != '1'`**。
- 实测 run `50300299707`（shards=1）：kit(1)(3)(4) 只跑 proxy 步就 success（各 2–3 min），Run 步 skipped。
- 代价：每次 dispatch 多 4 个 job 各 1 次 `/models` + 2 次 proxy smoke（上游多 ~12 次请求）；上游抖动/限流时本该跳过的 job 会变红，把整 run 变 failure。
- 修复：条件补 `&& steps.shard.outputs.skip != '1'`。

### 19.4 P2-2 `Commit artifacts` 无 `shards==1` 守卫；`target_branch` 自由输入 + `contents: write`

- L255–268：`if: inputs.command == 'eval' && inputs.commit_artifacts && steps.shard.outputs.skip != '1'`；L62–63 顶层 `permissions: contents: write`；L258 `TARGET_BRANCH: ${{ inputs.target_branch }}`（默认 `stage2-artifacts`，可填 `master`）。
- (a) `shards>1` + `commit_artifacts=true`：5 个 job 各拿自己 5–6 题的 `artifacts/`（各带自己的 `manifest.json`）→ commit → `git pull --rebase` → **`artifacts/manifest.json` 必冲突/非快进**，push 无重试 → 后到的 job 红，分支上还可能留半成品。
- (b) `-f target_branch=master` 可把 artifacts 直推 master（旧 F3 未修；无分支保护）。
- 修复：commit 步加 `inputs.shards == '1'`；`target_branch` 白名单（禁 master）；push 前 rebase 重试。

### 19.5 P2-3 checkout 的是 `inputs.target_branch`（`stage2-artifacts`=`9d3af53`），不是 dispatch 的 `6ab1806`

- L78：`actions/checkout` 的 `ref: ${{ inputs.target_branch }}` → 工作区 = `stage2-artifacts`=`9d3af53`。
- 目前**无害**：`git diff 9d3af53..6ab1806 --stat` 只改 5 个文件（`ple-check-local.yml`、`ple-kit.yml`、`STAGE2_RUNBOOK.md`、`colab_server.sh`、`verify_artifacts.py`）；`serve.py` / `taskbridge.py` / `submission.yaml` 与 master **逐字相同** → 跑的是同一份 harness。
- 但：`manifest.harness.commit = 9d3af53a8ac…`、`tree = 0b139397…`，master tree = `3823f8ae…` → 产物合进 master 后 `kit artifacts` 会报 harness changed（非阻断 WARN，路线 A 时已预告）；另若 5 个 shard 启动期间 `stage2-artifacts` 被推新 commit，5 job 可能跑不同 tree → `verify_artifacts` C 判 stale（该分支已 ~3.5 h 未动，当前无此问题）。

### 19.6 P3（记录，不阻断）

| # | 位置 | 现象 |
|---|---|---|
| a | L104 `int(sys.argv[3])` | `shards=0` → `k % 0` ZeroDivisionError；`shards=abc` → ValueError；5 job 全红 |
| b | L293 `name: ple-logs-${{ github.run_id }}` | 5 job 同名 artifact（50300299707 的 API 列出 5 个同名：1,442,363 B + 四个 1.2–1.3 KB）；实测 `gh run download <run> -n ple-logs-<run>` 与不带 `-n` 都能合并（3.6 MB 解包），不是硬伤；建议加 `-s${{ matrix.shard }}` |
| c | L240 | `${{ inputs.trials }}` / `${{ inputs.attempts }}` 直接内插进 bash（tasks/extra 都走了 env）；非越权，建议一并 env 化 |
| d | L95 | `if [ "${SHARDS:-1}" = "1" ]` 字符串比较，`shards=01` 会进分片分支 |
| e | L280–287 | `Upload artifacts tree` 用 `if: always() && eval && skip != '1'`，失败也上传已产出（设计对） |

### 19.7 已确认正常

- `INPUT_TASKS: ${{ steps.shard.outputs.tasks }}` 经 env（L222），Run 里 `--tasks "$INPUT_TASKS"` 带引号（L241）→ 无表达式注入。
- `fail-fast: false` + `max-parallel: 5` → 5 job 真并发（50301704972 实测 5 个同时在 Run）。
- 分片是 `k%n` 轮流（按题数），历史单题 444–5065 s → 题数均衡 ≠ 时间均衡；合并须容忍个别 shard 撞 355 min 的部分结果。

---

## 20. 复核：`tools/verify_artifacts.py`（`41aaaaa` 版 = master 现状）

**结论：默认路径已能挡 1/29（实测 FAIL）；但留 2 个一键绕过口子，且 B 项恒真、不能当「模型身份」证据。**

### 20.1 默认路径能挡 1/29（实测）

`git archive origin/master` 干净导出 `/tmp/qa_m` 上实跑：
```
  ok   A submission.yaml model_api: google-cloud/gemma-4-26b
  FAIL B manifest.harness.model_api: 'google-cloud/glm-5.2' vs declared 'google-cloud/gemma-4-26b'
  ok   D manifest.harness.dirty: False
  ok   C every task tree == manifest.harness.tree: 1 task(s)
  FAIL C2 dev task coverage: 1 of 29 dev task(s) in the manifest
  FAIL E every dev task has a payload: 1 of 29 usable
VERDICT: FAIL
```
→ §10 的 1/29 假绿已修。

### 20.2 绕过 #1（P1）：`--expect-tasks 0`（或负数）让 C2、E 恒真

```
python3 tools/verify_artifacts.py /tmp/qa_m --allow-model-mismatch --expect-tasks 0
  ok   C2 dev task coverage: 1 of 0 dev task(s) in the manifest
  ok   E every dev task has a payload: 1 of 1 usable
VERDICT: PASS   rc=0
```
`--expect-tasks -5` 同样 PASS。L106 `expect = int(...)` 无范围校验；`covered >= expect` / `usable >= expect` 在 expect≤0 时恒真。
**修复**：`expect < 1` 直接失败，或写死 `expect == 29`。

### 20.3 绕过 #2（P1）：C2 只数数量，不核对 29 个任务名

`covered = len(tasks)` 只比 `>= expect`（L107–109）→ manifest 里 29 个错名/重复/无关文件夹也 PASS；E 也只循环 `tasks` 的 key。
**修复**：内置 dev set 29 个 id，校验 `set(tasks) == DEV29`。

### 20.4 绕过 #3（P2）：E 的「payload」不按题型

E 只看 `files/` 有文件 **或** `final_message.md` 非空（L114–128）→ checks 类题（12 题）只有 final_message、没 `files/` 也算 usable；`stage2_gate.sh` G6 更严。
**修复**：按 dev_set grading 类型检查交付形状（至少 checks 题须有 files/）。

### 20.5 B 项恒真，不是门禁

`manifest.harness.model_api` 由 `eval/run.py` 抄 `submission.yaml` 声明值（`export.provenance(entry, name, model)`）→ 与实际上游无关；nemotron 别名成 `gemma-4-26b` 它也 `ok`。
→ **runbook L12「artifacts 归属 | 必须来自声明模型 | tools/verify_artifacts.py 强校验」不成立**：它只证明 manifest 字段与 submission 一致。

### 20.6 其他

- `--expect-tasks` 不带值 → `next(it, "29")` 悄悄取 29；`--expect-tasks=abc` → ValueError 堆栈（rc=1）。建议 try/except 给 rc=2。
- docstring 未更新（usage 仍只有 `--allow-model-mismatch`，仍讲 gemini-4-neon 旧故事）；路线 A 下**不要再用 `--allow-model-mismatch`**（它把 B 降成 WARN，方向相反）。
- C 只比 `tree` 不比 `commit`。

---

## 21. 按 `STAGE2_RUNBOOK.md` 逐条核对三条已验链路的证据

`artifacts_plan/STAGE2_RUNBOOK.md` L14–20 表（master `6ab1806`）。**结论：第 1 条可写（附注）；第 2 条引错 run（50277671015 没有 egress.log）；第 3 条数字与归属都不对（25 不是 26；172.19.0.2 是 egress 容器不是 judge）；judge 真证据在 50300299707。**

### 21.1 第 1 条「Docker 29.4.2 构建 + serve 起监听 + smoke | 50277671015」→ 可写

`ple_check.log`（artifact 原件）原文：
```
[PASS] build: bundle 117 MiB, built in 25 s; image plebench-serve:e29f45f81e9bbedd
[PASS] model: Gemma 4 26B A4B answered in 0.5 s through the egress proxy
[PASS] listen: websocket accepted 2 s after start
[PASS] smoke: hello.txt written, done in 38 s with 2 request(s), 2109 in / 31 out tokens; final message 'HDR'
ready to submit
```
✅ 可写：「Actions ubuntu-latest / Docker 29.4.2 / commit 269011d，`kit check` → `ready to submit`：build 117 MiB 25 s、listen 2 s、smoke 38 s（2 requests, 2109 in / 31 out tokens）」。
⚠️ `Gemma 4 26B A4B answered in 0.5 s` 的 "Gemma 4 26B A4B" 是 kit 从 submission.yaml 生成的**显示名**；该 run 上游是 Ollama `qwen2.5:3b`（日志有 `ollama pull qwen2.5:3b`）→ 不能写成「Gemma 4 26B 已答」，只能写「声明模型显示名下的一次连通性请求 0.5 s」。

### 21.2 第 2 条「serve 容器 → 宿主 LiteLLM | 同上 egress.log」→ 引错 run

- run `50277671015` 的 artifact **只有 3 个文件**：`ple_check.log / proxy.log / ollama.log` —— **没有 egress.log**（上传路径写 `$RUNNER_TEMP/ple/runs/**`，而 kit check 写 `~/.cache/plebench/…`，§12 已记）。
- 链路在后来两个 run 的 `agent/egress.log` 证据完整：
  - `50279656136`：51 行 = 1 start + **25 allowed + 25 closed**，全 `host.docker.internal:4000`，`reason: the evaluator's model server`，closed 字节全非零（Σ 655,145 / 841,985）。
  - `50300299707`：125 行 = 1 start + **62 allowed + 62 closed**，全 `host.docker.internal:4000`，零字节 0（Σ 6,416,018 / 2,989,629），跨度 593.4 s = agent 窗口（13:25:23→13:35:17Z）。
- ✅ 可写：「serve 容器出向必经 egress 代理，egress.log 记 `allowed → closed host.docker.internal:4000` 成对记录、字节非零（例：50300299707 62 对）」。**不要**写 50277671015 的 egress.log。

### 21.3 第 3 条「judge 容器 → 宿主 LiteLLM | 50279656136 | 26 组；proxy.log 见 172.19.0.2」→ 数字、归属都不对

| runbook 原文 | 实际 |
|---|---|
| 26 组 allowed/closed | **25 组**（51 行 = 1 start + 25 + 25；两份副本 md5 相同） |
| 该 egress.log 是 judge 的 | 是 **serve 栈 egress 容器（agent 侧）** 的日志（`harbor_agent._teardown` 收的 serve 栈 `serve.log`/`egress.log`） |
| 172.19.0.2 = judge | 50279656136 的 proxy.log 里 172.19.0.2 的 POST 恰 **25 条 = egress.log 的 25 组** → 是 **egress 容器**；该 run 除 2 条 127.0.0.1 smoke 外无别的 POST → **没调用过 judge**（score 0.000） |

- **judge 链路的真证据 = run `50300299707`**：
  - `proxy.log` **L128–129** 在 62 条 172.19.0.2 之后多出 **2 条来自 `172.18.0.2`** 的 `POST /v1/chat/completions … 200 OK`；
  - `verifier/grade.json`：`judge_model="gemma-4-26b-judge"`、`judge_backend="openai"`、`grading_method="portable_weighted_rubric_equivalent"`、17 条 `grades`（带 evidence 文本）、`weighted_points 24.0 / possible 62.0`、`score 0.387097`；
  - `result.json` 的 `verifier`：13:35:31Z → 13:42:12Z（6.7 min，紧接 agent 13:35:17Z 结束）。
  - 注意：**这次 judge 别名 `gemma-4-26b-judge` 同样指向 NVIDIA nemotron**，不是 Gemma。
- ✅ 可写：「judge 容器经 Docker bridge 到宿主 LiteLLM 的 `gemma-4-26b-judge` 别名完成 17 条 rubric 判分（50300299707：verifier 6.7 min、24.0/62.0）」+ 披露 judge = Nemotron。

### 21.4 不能写进 Writeup 的黑名单

1. 「三条链路在 50277671015 一次跑通」→ 链 1 在 50277671015；egress 对在 50279656136 / 50300299707；judge 在 50300299707。
2. 「50277671015 的 egress.log 显示 allowed POST host.docker.internal:4000」→ 该 run 没上传 egress.log。
3. 「50279656136 有 26 组 allowed/closed」→ 25 组，且是 agent 的 25 次调用。
4. 「proxy.log 的 172.19.0.2 是 judge 容器」→ 是 egress 容器；judge 是 50300299707 里的 172.18.0.2（2 条）。
5. 「Gemma 4 26B 通过 egress proxy 0.5 s 应答」→ 显示名，实际上游是 Ollama qwen2.5:3b。
6. 「judge 已用 Gemma / 真 judge 验证」→ 50300299707 的 judge 也是 nemotron。
7. 「verify_artifacts 强校验 artifacts 来自声明模型」→ B 恒真（§20.5）。
8. 「29/29 已在 Actions 跑通」→ 目前 1/29（50300299707）；28 题 run 50301704972 在跑（13:58Z 尚在 Run）。
9. runbook L10「上游权重 Gemma 4 26B A4B GGUF Q4_K_M」→ 只对路线 A 自托管成立；现在是 NVIDIA API nemotron。

### 21.5 runbook 其他要改

- L12「verify_artifacts 强校验」→ 改「manifest 字段一致；模型身份靠 Writeup 披露」。
- L20 第 3 行整行重写（21.3）。
- L44–47 命令补 `-f tasks="<28 个 id>"`（§19.2）。
- L50 `bash /tmp/ple_merge.sh <run_id>` → `tools/ple_merge.sh` **不在 master**（只在 `agent/ple-kit-shard-fix@5e8e520`；`merge_shards.py` 在 `agent/stage2-llama-compat`、`merge_shard_artifacts.py` 在 `agent/artifacts-stage2`）→ 引用 /tmp 不可复现。
- §1 标题「都不花钱」→ 链路 2/3 最新证据 50300299707 走 NVIDIA 免费 key。
- §3「墙钟 ~13 h 压到 ~3 h」→ 只对托管 API 成立（§23）。

---

## 22. 裁决建议：NVIDIA Build 免费 key 作 dev 上游 + Writeup 如实披露 → **GO（附硬性披露条件）**

**依据（竞赛页 Stage 2 规则原文，用户截图 OCR `/tmp/rt_4.txt`、`/tmp/rt_5.txt`）**：
- 「本地开发期间无需 Google Cloud 或 Vertex AI 计费账户；你可以运行本地实验并生成，使用任何自托管的开放权模型或个人 LLM 订阅/API 密钥」
- 「在提交之前切换到目标模型（在本地或个人 API 模型上生成之后）不会让你被淘汰，而且只要你在写作中记录了自己用了哪种本地模型和裁判设置……主办方将与官方裁判重新评分」
- 「在第 2 阶段，评估代理会阻止自定义 API 密钥、外部模型服务器和网络搜索」

**冲突留档**：kit `docs/rules.md` 仍写「artifacts … running the model_api declared in submission.yaml … do not … with another model」+「Organizers may disqualify」。该文档早于 Stage 2 规则页；**采信规则页 = GO 的前提是披露写成白纸黑字**。

**GO 的硬性条件（缺一即 NO-GO）**：
1. Writeup 的 Methods 逐字写清：dev artifacts 的 worker **和** judge 都是 `nvidia/nemotron-3.5-lightning-30b-a3b`（NVIDIA Build 托管 API，个人 API key），**不是** `google-cloud/gemma-4-26b`；judge 设置（别名 `gemma-4-26b-judge` → 同模型；judge_backend openai；in-job LiteLLM proxy on Actions runner）；声明模型只在 Stage 2 官方评测服务器上运行，官方评分以官方裁判重评结果为准。
2. 全文（含图注、表格、摘要）不得出现「artifacts 由 gemma-4-26b 生成 / 来自声明模型」；不得拿 `manifest.harness.model_api` 或 verify_artifacts B 项当证据（§20.5）。
3. 不得称「self-hosted」——NVIDIA 是第三方托管 API（规则页的「个人 LLM 订阅/API 密钥」分支）。
4. 总指挥在 Issue #4 写一句：已知 `docs/rules.md` 字面冲突、接受残余风险。
5. 不手改 `artifacts/` 任何文件；manifest 写 `gemma-4-26b` 是 `eval/run.py` 的声明字段。
6. 截止（2027-01-05）前若 Kaggle/Colab 真 Gemma 4 26B 可用，优先重跑，让此披露变成纯历史。

**本轮实测**：该 key `GET /v1/models` → 200，33 个模型，含 `nvidia/nemotron-3.5-lightning-30b-a3b`、`qwen/qwen4-35b-a3b`、`nvidia/nemotron-3-ultra-550b-a55b`；`POST /v1/chat/completions`（nemotron, max_tokens=16）→ 200，1.07 s。泄漏检查：run 50300299707 Actions 日志（1.03 MB）与 artifacts 树 `nvapi-` 命中 **0**，proxy.log 无 `Bearer`（仓库 public 也无妨）。免费层限速（公开资料）~40 RPM/模型、~10,000 请求/天；单题实测 6.3 RPM → 5 路 ≈ 31 RPM 贴近上限，可能 429（LiteLLM num_retries 3 + harness 429 ladder 兜）。

---

## 23. 复核：worker 的「shards=5 撞 355 min」告警 → **只适用于共享单 GPU 的本地 llama-server 拓扑**

- worker 原文（comment 7839866837）：GPU 吞吐固定，「29 题 × ~50 min ≈ 24 GPU-h → 5 路每路 6 题 ~25 h → 355 min 内每路只跑得完 ~1.4 题 → 5 job 同时被 kill」。
- 该推导前提是 **5 个 job 共享同一个模型服务（Kaggle T4×2 单 llama-server，`-np 1`）** → 并行只是切同一份吞吐 → 每 shard 墙钟 = 总串行时间。**只在这种自托管单 GPU 拓扑下成立**。
- **NVIDIA 托管 API 下不成立**：每 shard 独立 runner VM、各 1 个在飞请求 → 5 个并发由 NVIDIA 集群处理（不是一张卡），5 路是真并行。355 min 的 **per-job 上限仍对所有 job 生效**（L68），但 shard 时长 = 它 6 题的**串行和**。
- 定量（单题样本，50300299707）：`footing-settlement-verification` 594 s / 69 steps / 2.03M prompt / 52k completion tokens。历史单题 252–5065 s（中位 ~1600 s）→ 6 题 ≈ 2.7 h < 5.9 h；若 6 题全是 5065 s 极端值 ≈ 8.4 h > 5.9 h。
- 仍要盯的两点：① 单题 `time_limit_min: 360` > job `355 min` —— 某题跑近上限则 job 先死，该 shard 余题全丢；② 免费层 ~40 RPM 与 5 路并发 ~31 RPM 贴近。
- 观测：run `50301704972`（28 题，shards=5）13:08Z 启动，13:58Z（≈50 min）五个 job 全仍在 Run 步。
- **一句话**：355-min 告警的算术只适用于「所有 shard 共享一张本地 GPU / 一个 llama-server」的自托管拓扑；NVIDIA 托管上游不适用，但 355 min/job 与 360 min/题 的相互冲突仍要盯。

---

## 24. D-01 口径更新（2026-12-19 07:10Z）：目标表、Gate G1–G4、成本账、合规 checklist、v4 4 题复核

- 触发：派工 07:20Z（D-01 已合：`submission.yaml` → `google-cloud/gemini-4-neon`，PR #16，master `018016f`，`kit validate` ok）。
- 对象：`origin/master` = `018016f`（`2586a97` D-01 → `1d600bb` PR #15 → `8dd7bf7` WIN_PLAN → `eedfe22` → `c1f776c` → `cef1d08` → `2f4ff60` RESULTS_S2）；本 QA 分支新增 `qa/cost_account.py`，改 `qa/stage2_gate.sh` 默认 EXPECT，新增 `qa/STAGE2_COST_LEDGER.md`。
- 依据：`analysis/WIN_PLAN.md`（master）、`analysis/V4_PLAN.md`（`origin/agent/v4-plan`）、`RESULTS_S2.md`（master）、`submission.yaml`（master `018016f`）、run `50446885016` / `50446891987` 的 artifacts 与 logs（`/tmp/qa_v4a/`）。

### 24.1 口径基线（D-01 后唯一有效口径）

1. **声明模型** = `google-cloud/gemini-4-neon`（`submission.yaml`: `model_api`；env `MAX_OUTPUT_TOKENS 65536`、`COMPACT_AT_TOKENS 200000`、`REASONING_EFFORT high`）。旧的 `google-cloud/gemma-4-26b`（Route A）作废；回滚线 12/22。
2. **Stage 2 评法**（WIN_PLAN §0）：每个入围者跑 **3 × 56 hidden = 168 task runs**，用声明的 `model_api`；**mean ≥ 0.138** 才进 performance-cost Pareto frontier；奖品给 frontier 上 mean 最高 top 3（$250k / $100k / $50k）。→ **分数第一，成本是 frontier 的平局/支配判据。**
3. **dev baseline 只有一份**（`RESULTS_S2.md`，29/29，v3.8 harness tree `9d3af53`，Nemotron worker+judge，aliases `gemma-4-26b` / `gemma-4-26b-judge`）：
   - overall mean **0.1354**（23 非零，6 零）；rubric(14) **0.2326**；checks(12) **0.0472**；checks-judge(3) **0.0350**；steps 3,100；prompt 191,487,486（91.9% cached）/ completion 3,823,990。
   - 4 题配对 baseline（V4_PLAN）：`footing-settlement-verification` 0.3871 / `fill-compaction-acceptance` 0.0741 / `backfeed-energization-reply` 0.0492 / `shoring-design-verification` 0.1311 → **mean 0.1604**。
   - 2 个零分硬检查题：`wind-diaphragm-shear`、`data-hall-mep-routing`（0.0000）。
   - 6 个零分题全集：data-center-site-model、data-hall-mep-routing-offset、data-hall-mep-routing、foundation-strategy、heat-rejection-life-cycle-cost、wind-diaphragm-shear。
4. **任何 v4 数字要算「有效」，先过 §24.4 有效性前置判据**（429 污染 / v4 层未生效的 run 一律 INVALID，不算 PASS 也不算 FAIL）。

### 24.2 目标表 + 里程碑 Gate G1–G4（预注册判据，QA 按此逐条复核）

| 指标 | baseline（v3.8） | G2 目标（12/20–22） | G3 目标（Phase 1 末） | G4 目标（12/23–26） |
|---|---:|---:|---:|---:|
| overall mean（29 题） | 0.1354 | — | **≥ 0.30** | **≥ 0.35** |
| rubric mean（14 题） | 0.2326 | **≥ 0.45** | — | — |
| checks mean（12 题） | 0.0472 | — | **≥ 0.15** | — |
| checks-judge mean（3 题） | 0.0350 | — | **≥ 0.10** | — |
| zeros | 6 | — | **≤ 1** | — |
| 两题消融（wind-diaphragm-shear、data-hall-mep-routing） | 0.0 | **M4+M5+M6 > 0** | — | — |
| qwen 4 题重放（模型无关性） | qwen v3.8 = 0.416 | — | — | **≥ 0.416** |

| Gate | 何时 | 预注册判据（WIN_PLAN §4 原文） | QA 复核需要看到的证据 | 现状（07:15Z） |
|---|---|---|---|---|
| **G1** | 今晚（12/19） | 4 题配对 **≥3/4 改善** 且 **Δmean ≥ +0.10**（vs 四题 0.1604 → ≥ 0.2604） | 同一 harness tree 的 4 题 manifest（4 个 reward）；4 题 log 过 §24.4；Δ 逐题列出 | **INVALID（未测得）**，见 §24.5：50446885016 两题被 429 污染且 footing v4 层未生效；50446891987 仍在跑 |
| **G2** | 12/20–12/22 | 14 rubric 题 rubric mean **≥ 0.45**；同期 2 零分硬检查题消融 **0.0 → M4+M5+M6 > 0** | 14 题 + 2 题 manifest/rewards；日志过 §24.4；按 grading 分组算 mean | 未开始 |
| **G3** | Phase 1 末 | 29 题 v4 sweep：**mean ≥ 0.30、checks ≥ 0.15、checks-judge ≥ 0.10、zeros ≤ 1** | 29/29 artifacts（kit artifacts 29/29 usable、verify_artifacts PASS）+ 按 grading 分组 mean + zeros 名单 + §24.4 | 未开始 |
| **G4** | 12/23–12/26 | 第二轮 29 题 sweep **mean ≥ 0.35**；qwen 4 题重放 **≥ 0.416** | 同上 + qwen 4 题 manifest | 未开始 |

- 判定规则（QA）：G1 过 → Phase 1 双线（rubric 扩面 + 硬检查）；G1 不过 → 停 rubric 扩面（只留不亏的 M1），全力 hard-check 层。**「INVALID」不是「不过」**——没测到就先复跑，不得拿被污染的 run 判 FAIL。
- 注意命名：本表 G1–G4 是 **WIN_PLAN 的里程碑 Gate**；`qa/stage2_gate.sh` 里的 G1–G8 是**交付门禁检查项**，两者无关。

### 24.3 成本账（list price = gemini-4-neon $3 / $15 per M in/out）

- 完整账本：**`qa/STAGE2_COST_LEDGER.md`**（29 题逐题表 + 敏感性 + v4 样本 + 终版 sweep 必记项）；复算脚本：**`qa/cost_account.py`**（`python3 qa/cost_account.py <artifacts_dir> --expect-tasks 29`）。
- 公式：`cost = prompt_tokens×3/1e6 + completion_tokens×15/1e6`（prompt 含 cached；默认 cached 不折价=保守上界）；token 取 `trajectory.json final_metrics`，reward 取 `manifest.json`。
- **29/29 v3.8 baseline**（`stage2-artifacts@164c3be`，manifest.created 2026-12-18T23:58:29Z）：**总 $631.82、均 $21.79/task、中位 $17.84、min $1.74、max $59.93**；input $574.46 + output $57.36；**$160.86 / reward 点**。
  - **6 个零分题 = $285.44 = 45.2% 总成本**；最贵 5 题 = 42.8% 总成本（4 个 reward 0）。→ 成本第一杠杆是砍零分题长尾（M7 预算闸）。
  - 168-run 投影 ≈ **$3,661**（flat list；量级参考）。
  - 敏感性（非官方价）：cached 按 25% → 总 $235.99 / 均 $8.14；按 10% → $156.83 / $5.41。因 91.9% prompt 是 cached，**对外只报 flat list 口径 + 给 tokens 原值**。
- **终版 sweep 必记**（QA 硬项）：manifest.created/tree/model_api/commit；29 行 prompt/cached/completion/steps；逐题 cost + mean/median/max；input/output 拆分；cached 口径；`cost_account.py` 原文输出；与 v3.8 同比 Δ；zero-reward spend。
- **v4 样本成本**（50446885016，INVALID 仅记）：footing $12.54（v3.8 $6.86，+83%）、fill $3.65（v3.8 $2.64，+38%），mean $8.10 vs 两题 v3.8 $4.75（+70%）。

### 24.4 G1–G4 证据的有效性前置判据（QA 本次新增；50446885016 教训）

任何 run 要被算作 G1/G2/G3/G4 的证据，**必须同时满足**（否则记 INVALID，不算 PASS 也不算 FAIL）：

1. **429-free**：`agent/lex-ple-harness.txt` 里 `model call failed (Error code: 429` 计数 = 0（全 run 所有题）。
   （50446885016：fill 51 次 / 102 serve_requests、footing 40 次 / 102 —— 见 §24.5。）
2. **v4 层真跑起来**（针对 v4 数字）：日志含 `v4 ledger: n=… source=llm`（不是 `ledger_fallback`）、`v4 direct answers: ok`、`v4 memo block: inserted …`、`v4 audit round …: PASS|FAIL`；且**不能**出现 `v4 ledger: empty; v4 layer inert`、`v4 audit: skipped (no parsable reply)`、`v4 audit: call failed`。
3. **快照一致**：`manifest.harness.tree` 全程同一 tree 且 = 该 run head 的 harness tree；`dirty = false`；`manifest.harness.model_api` = 当时预期的 alias。
4. **题目集合 = 预注册集合**：G1 的 4 题 / G2 的 14+2 题 / G3·G4 的 29 题，不多不少（manifest tasks 核对）。
5. **同口径**：与 baseline 同 grading 分组、同 `trials=1`；reward 逐题从 manifest 取，不手抄。

> **注（2026-12-19 14:55Z，PR #30 起）**：`v4 direct answers: ok` 只计 **gate 路径**的行。PR #30 在 convergence 下的只读日志行以 ` (convergence mode; log only, no patch)` 结尾 → **不算** DA ok、不计入 VALID-FULL（`qa/accept_run.py` 已区分 `da_ok(gate)` vs `convergence-log-only`）。`v4 audit round 0: …` 是合法的第 1 轮 audit（编号从 0 起），按「≥1 轮」计。

### 24.5 v4 4 题回收数字复核 → **INVALID，不能当 G1 判据**

**run `50446885016`**（head `966af62` = PR #14 v4-serve 合并，created 05:05:39Z，kit(0) 05:05:47Z→07:08:25Z **success**；artifacts `ple-artifacts-50446885016-s0` + `ple-logs-50446885016`）：

| task | v4 reward | v3.8 baseline | Δ | steps | prompt tok | completion tok |
|---|---:|---:|---:|---:|---:|---:|
| `footing-settlement-verification` | **0.177419**（11.0/62.0，17 条 grades） | 0.3871 | −0.2097 | 104（v3.8 69） | 3,747,844（3,427,776 cached） | 86,513 |
| `fill-compaction-acceptance` | **0.037037**（4.0/108.0，28 条 grades） | 0.0741 | −0.0370 | 104（v3.8 44） | 987,883（827,904 cached） | 45,889 |
| mean | **0.1072** | 0.1604 | **−0.0532** | | | |

- 按字面：0/2 改善、Δmean −0.053 → 像 G1 FAIL；**但该 run 三重污染 → INVALID**：
  1. **429 刷屏**：fill 日志 51 行 `model call failed (Error code: 429 … litellm.RateLimitError … Received Model Group=gemma-4-26b …)`（首个 L10–12）/ 102 serve_requests；footing 40 行（首个 L18）/ 102。→ 一步一重试，轨迹质量与步数（两题都恰好 104 步）全变形。
  2. **footing：v4 层根本没生效**：L7 `v4 ledger: empty; v4 layer inert for this task`（ledger 抽取返回 0 条、fallback 也 0 条）→ 无 ledger、无 DA 契约注入、无 memo block；末尾 L87–88 `v4 audit: reply was not a JSON object` → `v4 audit: skipped (no parsable reply)`。**这题不是 v4 的测量**（只是 v3.8 行为 + 429）。
  3. **fill：ledger 走 fallback**：L9 `v4 ledger: n=3 source=code notes=['ledger_fallback']`（LLM 抽取没出合法 JSON → 确定性 fallback 3 条）；L86 `v4 direct answers: ok`；L91 `v4 memo block: inserted after the title of …Fill_Compaction_2026-0708.docx`；L96 `v4 audit: call failed (… 429 …)` → L97 `skipped (no parsable reply)` → **M2 审计也没跑成**。
  - manifest：`harness.model_api = google-cloud/gemma-4-26b`（该 run 在 D-01 前）、tree `18e8be0b1f65…`、`dirty=false`、commit `966af62`。
  - rewards 自 `results.json` `verifier_result.rewards.reward` 0.1774193548… / 0.0370370370…（与 grade.json 一致）。
- **另一 run `50446891987`**（head 同为 `966af62`，created 05:05:43Z）：kit(0)（job 155655896530）Run 步 **05:09:44Z 起 in_progress，至 07:15Z 已 ~2h05m 仍未结束**；其余 4 个 matrix job 秒过=skip。结果未出（按同批 429 情况，就算出来也要过 §24.4）。
- **代码观察（P3，非阻塞）**：`ledger` 为空时 `v4_gate` 仍会走到 `run_audit`（966af62 `serve.py` L3306–3334：`if n:` 才做 DA / memo，但 audit 无 ledger 门槛）→ 白烧一次 audit 调用（footing L87 即此）。建议：`self.ledger is None` 时直接 `return "skip"`；日志「v4 layer inert」与后续 audit 仍触发的措辞也对不上。
- **QA 判定**：**G1 = 未测得（INVALID）**，不是 FAIL。复跑前先：① 把并发降到 1–2（shards=1 / 2 题一 run，避开 ~40 RPM 免费层上限）；② 复跑后先过 §24.4 再按 G1 判据（≥3/4 改善 & Δmean ≥ +0.10）判；③ 429 未解决前，任何 v4 数字不进 Writeup。

### 24.6 D-01 后合规 checklist（终版提交前逐项打勾）

| # | 项 | 要求 / 证据 | 现状（07:15Z） |
|---|---|---|---|
| C1 | `submission.yaml` | `model_api: google-cloud/gemini-4-neon`；头注释与正文一致（`stage2_gate.sh` G2） | **PASS**（master `018016f`） |
| C2 | `kit validate` | 最终树 → `ok: lex-ple-harness, google-cloud/gemini-4-neon (Gemini 4 Neon); egress none` | 需在最终树复跑（QA 本地可跑） |
| C3 | artifacts 用声明 `model_api` 导出 | 29 题 artifacts 由 `eval/run.py` 以 `model_alias=gemini-4-neon` 重跑导出 → `manifest.harness.model_api = google-cloud/gemini-4-neon` | **OPEN**：现 `stage2-artifacts@164c3be` 的 manifest 仍是 `google-cloud/gemma-4-26b`（12-18 23:58Z 产） |
| C4 | `verify_artifacts.py --expect-tasks 29` | **PASS**，且 B 项不看 `--allow-model-mismatch`（只准中间态用） | **预期 FAIL（B 项）** 直到 C3 重跑；`--allow-model-mismatch` 仅中间态 |
| C5 | manifest 其他项 | `dirty=false`、`harness.tree` = 最终 commit 的 harness tree（C 项）、29/29 tasks | 重跑后核 |
| C6 | `kit artifacts` | `accepted=true`、counts `ok=29`、`missing/empty/refused=0`、`provenance.edited=[]`；`harness changed` 警告 ≤1 条（重跑后应为 0） | 重跑后核 |
| C7 | 不手改 artifacts | `provenance.edited` 必须为空；任何手改 = 违规 | 持续 |
| C8 | Writeup 披露 | dev artifacts 的 worker **和** judge = nemotron（NVIDIA Build 个人 key，别名 `gemini-4-neon` / `gemini-4-neon-judge`，in-job LiteLLM proxy）；声明模型只在官方 Stage 2 服务器上跑；**不得**写「artifacts 由声明模型生成」；**不得**拿 verify_artifacts B 项当模型身份证据 | 待 writeup v4/v5 |
| C9 | Writeup SHA / 词数 | 首行 40-hex = 最终 commit；`KAGGLE_PACK` 同 SHA；三口径 + hyphen 口径 ≤ 1950 词（≤ 2000）；4 正文图 + cover | 待 writeup v5 |
| C10 | rules.md 冲突留档 | kit `docs/rules.md`「artifacts 须与声明 model_api 同模型」字面冲突 → lead 在 Issue #4 声明已知并接受残余风险 | 待 lead 落字 |
| C11 | 成本账 | 终版 sweep 按 §24.3 必记项记账（`qa/cost_account.py`） | 终版 sweep 时 |
| C12 | `stage2_gate.sh` 默认 EXPECT | 已从 `google-cloud/gemma-4-26b` 改回 `google-cloud/gemini-4-neon`（本 commit；终验仍显式传第二参数最稳） | **DONE**（本 commit） |

**§24 一句话**：D-01 后口径已切到 `gemini-4-neon`（baseline 仍是 v3.8 mean 0.1354 / 4 题 0.1604 / checks 0.0472）；29 题 baseline 成本 = **$631.82、均 $21.79/task**（flat list，零分题占 45.2%）；v4 4 题回收的 2 题数字（0.1774 / 0.0370）**因 429 污染 + ledger 失效被判 INVALID，G1 尚未测得**，须按 §24.4 复跑；合规上最大 OPEN 项是 C3/C4（artifacts 需用 `gemini-4-neon` 重跑）。

### 24.7 补记（07:35Z）：run `50446891987` success → v4 4 题配对收齐，4/4 INVALID，G1 仍「未测得」

- run `50446891987`（head `966af62`，07:27:12Z success；manifest created 2026-12-19T07:27:05Z）两题：
  - `backfeed-energization-reply` **0.147541**（baseline 0.0492 → +0.0983，+200%）；206 步；prompt 4,575,712 / cached 4,344,384 / completion 53,896 → **$14.54**；429 行 62 / 204 serve_requests。
  - `shoring-design-verification` **0.057377**（baseline 0.1311 → −0.0737，−56%）；99 步；prompt 2,226,904 / cached 1,940,928 / completion 71,897 → **$7.76**；429 行 31 / 97 serve_requests。
  - 日志：两题都 `v4 ledger: n=… source=code notes=['ledger_fallback']`（backfeed n=3 L9；shoring n=1 L9）→ `v4 direct answers: ok` → `v4 memo block: inserted` → 审计失败：backfeed L316–317 `v4 audit: reply was not a JSON object` → skipped；shoring L98–99 `v4 audit: call failed (… 429 …)` → skipped。
- **v4 4 题配对**（fresh 4 题）：0.177419 / 0.037037 / 0.147541 / 0.057377 → mean **0.1048** vs baseline 0.1604（Δ **−0.0556**）；改善 **1/4**（仅 backfeed）。按字面 G1 不过（≥3/4 改善 & Δmean ≥+0.10 两条都不满足）——**但 4/4 过不了 §24.4**（ledger 0/4 来自 llm；audit 成功 0/4；429 每题 31–62 行；4 题全 fallback/empty）→ **INVALID**，G1 仍「未测得」。
- ⚠ **artifacts 混入旧目录**：该 run 的 `ple-artifacts-50446891987-s0/manifest.json` 有第 3 个 task `footing-settlement-verification`：`run=lex-ple-harness-20261218-064216`（昨天）、`tree=0b21cbf0…`、reward 0.0、`files {}`、21 步 —— 不是本 run 的产物（results.json 只有 2 题、score 0.102459）。→ G3 合并 29 题时必须逐题核 `tasks[t].tree == harness.tree`（verify_artifacts C 项也会查），别把旧 footing 带进去。

### 24.8 跑 A `50463916023` 验收（head `502c34f`，2026-12-19 12:15Z）→ 工程 PASS；G1 证据：fill 有效（回归）、**footing INVALID（1.0 不能当 v4 证据）**

#### A. 形式核验（全过）
- run `50463916023` **success**，08:12:45Z→10:52:33Z（2h39m48s）；`results.json`：`score=0.513889`、`complete=true`、2/2 measured、`tasks_revision=cff3e546…`。
- 快照：`harness.model_api=google-cloud/gemini-4-neon`；`commit=502c34fa…`；`dirty=false`；`harness.tree=36fb62c220776887…` —— QA 用 `tools/verify_artifacts.py` 同算法对 `git ls-tree -r 502c34f` **独立复算 = 同值**；两题 `tasks[t].tree` = harness.tree。
- 题集 = {`footing-settlement-verification`, `fill-compaction-acceptance`}（G1 预注册 4 题的子集，2 题，不多不少）；trials=1。
- v4 aux：**6/6 `finish=stop reasoning=0 effort=on retries=0`**（footing 2 + fill 4）→ PR #22 的 `allowed_openai_params` 透传在真端点生效（复现 `effort=on reasoning=0` 原话）。
- 429：footing **7** 行 / 138 serve_requests = **5.1%**；fill **6** / 176 = **3.4%**；`proxy.log`：429 行 78 / chat 209 / 200 184（对照 50446885016：429 行 564 / chat 200 行 159）。aux 6/6 `retries=0` → 429 没碰到任何一次 v4 调用。

#### B. `fill-compaction-acceptance` 0.027778（3.0/108.0；28 条里 3 条过：index 18/24/25）→ §24.4 **VALID**，但相对基线 0.0741 **回归 −0.0463**
- 完整 v4 链路（逐行）：L10 `v4 ledger: n=10 source=llm notes=[]` → L59 `v4 direct answers: FAIL ["DA_BAD_CONF: A1 Confidence '(missing)' is not high|med|low", …]` → L60 patch 1/2 → L75 `ok` → L80 `v4 memo block: inserted after the title of …/Thelbridge_Materials_Acceptance_Fill_Compaction_2026-0708.docx` → L86 `v4 audit round 1: FAIL … unverified=['R2','R6','R8']` → L88 `v4 reconcile: +2 (A11..A12)` → L92 patch 2/2 → L117 `ok` → L127 `v4 audit round 2: FAIL missing=[] unverified=['R6']` → L129 `final round reached; residual missing=[]` → hc M6/M4 defects=0、M3 defects=1 → L137/L156 `bounce 1/2、2/2` → L184 `v4 hc: PASS (round 2/2)` → L238 `convergence ON (verifier FAILED 2 times)` → L263 `v4 audit: skipped (convergence mode)`。
  - `skipped (convergence mode)` 是收敛模式的设计行为，**不是** §24.4 #2 禁止的 `skipped (no parsable reply)`；无 `call failed`、无 `ledger_fallback/empty`。→ 判 VALID。
- steps **178**（v3.8 44）；prompt 2,203,116（cached 1,953,600）/ completion 78,582 → **$7.79**。

#### C. `footing-settlement-verification` 1.0 → **INVALID（三条独立瑕疵，任一都足以不进 G1 证据）**
1. **v4 层只到 ledger**：L11 `v4 ledger: n=15 source=llm notes=['ledger_no_items','ledger_unverified:13']`（第 1 次抽取 0 条 → 重试成功 15 条）之后**没有任何 DA / memo / audit / hc 行** —— 502c34f 的 `elif gate_attempts >= DELIVERABLE_GATE_ATTEMPTS` 分支跳过 `v4_gate` + `hc_gate`（已由 `0c37143` 修 + `a54028f` 回归测试）。→ §24.4 #2 不满足。
2. **1.0 评的不是 memo（lead 11:05Z / worker 11:40Z 都没提到）**：
   - regrade3 的 candidate = `submission/Thelbridge_Verification_Memo_Item051_BlockC.docx` **根目录那份 3,657 B 的 fallback 桩**（首行 `# Answer written by the harness fallback … Treat the numbers in it as unverified`）+ `FINAL_MESSAGE.md`，合计 **7,117 chars**；`renderings/transform.log`：`docx_to_pdf /app/files/Thelbridge_Verification_Memo_Item051_BlockC.docx -> .pdf`。真正那份 **42,121 B / 70 段（17,896 chars）**的 memo 在 `submission/output/`，**没被评**。
   - 根因链（502c34f 仍未修）：`deliverables` 解析成**裸名** `["Thelbridge_Verification_Memo_Item051_BlockC.docx"]` → gate 在 `/filesystem` 下 `os.path.exists` 查不到 `output/…docx` → L139 `deliverable gate rejected final answer #1`、L158 `#2` → gate 用尽 → `ensure_deliverable()` 在根目录写 3,657 B 文本桩（后缀 `.docx`）→ grader 的 `Output Dependencies` 按同名解析命中**根级桩**。
   - 对照基线：`stage2-artifacts@164c3be` 里 footing 的 `files` **只有** `filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx`（根级，无 output/ 副本）→ 基线评的是 42k memo。**1.0 与 0.3871 不同量** → writeup / 评论**不许写**「v4 让 footing 0.3871→1.0」。
3. **前 3 次评分 GRADER_FAILED**（candidate md5 四次全同 `6673f30b…`）：attempt1 / regrade1 / regrade2 同一报错 `judge failed after 3 attempts: ValueError: criterion index mismatch: missing [16], unexpected []`（17 条 rubric 只回 16 条，每次内部重试 3 次仍缺 index 16）→ 第 4 次（regrade3）17/17、weighted 62.0/62.0 → 1.0。→ judge 输出抖动风险（Stage 2 官方评分同一 grader 代码）。
- steps 140（v3.8 69）；prompt 2,942,075（cached 2,608,320）/ completion 86,888 → **$10.13**。

#### D. §24.4 #1 修订 v1.1（**唯一一处放宽，公开声明，不改其他 4 条**）
- 原文「`model call failed (Error code: 429` 计数 = 0」在 NVIDIA 免费层**不可达**：run A 实测 7/138、6/176。→ 改为：
  > **429 残余 ≤ 5% of serve_requests（每任务）**，且所有 429 之后任务继续完成（`serve status=completed`、`stop condition: done`）；aux 调用 `retries=0`；不得出现 429 导致的 `v4 ledger: empty/fallback`、`v4 audit: skipped (no parsable reply)`、`v4 audit: call failed`。
- 其余 4 条（v4 层真跑、快照一致、题集、同口径）**不变**；旧 4 题（50446885016 / 50446891987）仍 INVALID（#2 本就不满足，与本修订无关）。
- 按 v1.1：fill = VALID；footing = **INVALID**（卡 #2）。

#### E. G1 裁决（12:15Z）
- **有效证据：fill 0.0741→0.0278（回归）；footing INVALID → 改善 0/2 → G1 = 未测得（不是 PASS）**。
- 「4-sum = 1.027778」是**把 footing 1.0 算进去的字面数** → 不采信（见 C.2）。就算跑 B `50479388143`（`0c37143`，backfeed + shoring）两题都改善，要过 G1 还差一块干净的 footing。
- 要过 G1：① 跑 B 两题都改善且过 §24.4；② 用 `0c37143` 复测 footing（拿到真 memo 评分 + 全链路 v4）或先修 gate。
- **P0（worker；`0c37143` 未修）**：gate 裸名解析（不认 `output/` 子目录）＋ `ensure_deliverable()` 根级 `.docx` 文本桩 → 桩抢走 grader `Output Dependencies`。`0c37143` 只修了「跳过 v4/hc」，没修「为什么会走到 gate-exhausted」和「桩抢位」。

#### F. 成本（flat list $3/$15，cached 全价）
footing **$10.13** + fill **$7.79** = **$17.92、均 $8.96**（≤ G5 的 $15/题线）；cost/reward-point $17.43（mean reward 0.514 为虚高，见 C）。

### 24.9 跑 B `50479388143` 验收（head `0c37143`，2026-12-19 13:10Z）→ 工程 PASS；两题 **VALID-C（converged）**；G1 = 条件待定（等跑 C）

#### A. 形式核验（全过）
- 工具：`python3 qa/accept_run.py <bundle> --expect-tasks N --repo <git repo>` 一键出本节 A/B/C/E 的 §24.4 v1.2 裁决 + grade/成本（QA 用跑 B bundle 回归：backfeed/shoring=VALID-C、陈旧 footing 标 `STALE`；单测 VALID-FULL 分支通过）。
- run `50479388143` **success**，11:02:17Z→12:51:58Z（1h49m49s）；`results.json`：`score=0.418033`、`complete=true`、2/2 measured、`tasks_revision=cff3e546…`、`judge_model=gemini-4-neon`（grade.json：`gemini-4-neon-judge`）；run 目录 `lex-ple-harness-20261219-111457`。
- 快照：`harness.model_api=google-cloud/gemini-4-neon`；`commit=0c3714333cadc33d1a66d51c2894ebaf758ca4e0`；`dirty=false`；`harness.tree=979dbd52024270b63d84e0285d9052bcf1e5cd2e51e3db4fe0c7f26b7933977d` —— QA 用 `verify_artifacts` 同算法独立复算 `git ls-tree -r 0c37143` = **同值**；两题 `tasks[t].tree` = 同值。
- 题集：**实际评测 2 题** = {`backfeed-energization-reply`, `shoring-design-verification`}（G1 4 题子集）；trials=1。（manifest tasks 多出 1 个陈旧 footing → 见 E，按 `results.json` 判题集 ✓。）
- 评分：两题各 1 份 grade.json，**无 GRADER_FAILED、无 regrade**（对照跑 A footing 前 3 次失败）。
- v4 aux：**4/4 `finish=stop reasoning=0 effort=on retries=0`**（backfeed 1 = ledger；shoring 3 = ledger / audit / reconcile）。
- 429：backfeed **7 / 192** serve_requests = **3.6%**；shoring **1 / 127** = **0.8%**（均 ≤5%）；`serve status=completed`、`stop condition: done`；aux `retries=0`。✓（§24.4 v1.1 #1）

#### B. `backfeed-energization-reply` **0.081967**（5.0/61.0；17 条 grades 3 条过）→ **VALID-C**
- binding：renderings `Halbray_Backfeed_Reply.pdf` + `_comments.txt`；files `FINAL_MESSAGE.md`、`Halbray_Backfeed_Reply.pdf.txt`、`_comments.txt`；chars 20878 → 评的是**真交付物**（docx 41,615 B / 50 段 / 17,075 chars；第 2 段 `Direct answers` + 17 条 `A1:`…`A17:` 行 —— QA 拆 docx 核实）。
- v4 逐行：L10 `v4 ledger: n=17 source=llm notes=['ledger_unverified:6', …:13,:15,:16,:17,:18]` → L78 / L134 `deliverable nudge #1/#2` → **L185 `v4 hc: convergence ON (prompt tokens 2553626 >= 2500000)`** → L219 / L281 `v4 audit: skipped (convergence mode)` → L220–227 hc M6 defects=0 / M4 defects=0 / M3 items=['A10','A11'] defects=0 → `v4 hc: PASS (round 0/2)` → L258 verifier round 1/2 FAIL（Kellett Township→Kelloway）→ L295 `verifier: PASS accepted (inspected=10, python=True, recomputed=True)` → L296 round 2/2 PASS → L301 `v4 memo block: re-inserted after the title of /filesystem/Halbray_Backfeed_Reply.docx` → L302 `done after 192 request(s)`。
- **缺**：`v4 direct answers` 行、`v4 audit round` 行 —— convergence（M7 prompt-token 闸）在**第一次 `v4_gate()` 调用前**置位，`v4_gate` 首行 `if self.convergence and not self.audit_pass: … return "skip"` → DA 校验 + audit 均不跑。**不是** `no parsable reply`、**不是** `call failed`、**不是** 429 导致。
- 成本：steps 194；prompt 5,293,129（cached 4,931,520 = 93.2%）/ completion 58,586 → **$16.76**（单题 > G5 的 $15/题线）。

#### C. `shoring-design-verification` **0.754098**（92.0/122.0；30 条 grades 24 条过）→ **VALID-C**
- binding：renderings `Thelbridge_Verification_Memo_Item048_BlockB.pdf` + `_comments.txt`；交付 docx 42,616 B / 58 段 / 19,006 chars。
- v4 逐行：L10 `v4 ledger: n=15 source=llm notes=['ledger_unverified:4', 'ledger_unverified:11']` → L103 `v4 direct answers: FAIL ['DA_ID_MISSING: A11 has no line' … A15]` → L104 patch round 1/2 → L122 `v4 direct answers: ok` → L130 aux(audit) → L132 `v4 audit round 1: FAIL missing=[] unverified=['R2','R3','R4','R6','R7'] partial=[] (8 requirements, 1 files)` → L133 aux(reconcile) → L134 `reconcile notes: 4×reconcile_drop:unverified` → L135 `v4 audit: patch round 2/2 missing=[]` → **L136 `v4 hc: convergence ON (prompt tokens 2603591 >= 2500000)`** → L167 audit skipped (convergence mode) → L168–171 hc M6/M4/M3 defects=0 → `v4 hc: PASS (round 0/2)` → L192 verifier round 1/2 PASS → L196 `done after 127 request(s)`。
- **缺 `v4 memo block: inserted` 行 = 另一回事（P2 瑕疵，不是 convergence）**：worker 自己已在 memo 第 9 段（index 8）写了 `DIRECT ANSWERS BLOCK: Item 048 — Kesterline Block B shoring design — is VERIFIED …`；`docx_block_insert()` 的幂等判据 `re.search(r"Direct\s+answers", text, re.I)` 命中 → 返回 None → **不插也不 log**。结果：**最终 docx 里没有 `A1:`–`A15:` 编号行**（QA 拆 docx：`A\d+:` 行 0 条），A 行正文只在 `/tmp/ple/direct_answers.md`（非交付物）→ grader 看不到 DA 清单。→ **P2（worker）**：幂等判据收窄到「已存在 harness 插入的块（如 `A1:` 行 + 标题）」，且返回 False 要 log。
- 成本：steps 129；prompt 3,994,418（cached 3,600,960 = 90.1%）/ 81,157 → **$13.20**。

#### D. §24.4 #2 修订 v1.2（convergence 口径；**公开声明，第二次修订**）
- 理由：`0c37143` 的 M7 预算闸（prompt tokens ≥ 2,500,000）**必在 `v4_gate()` 前**触发（长题第一次 gate 已是第 170+ 步）→ `v4_gate` 首行直接 `return "skip"`，**DA 校验也一并跳过**。字面 #2（同一 run 必含 ledger + `DA ok` + `memo inserted` + `audit round`）对 >2.5M prompt tokens 的题**设计上不可达**（跑 B 两题 5.29M / 3.99M）→ 照字面任何长题永远不能当证据。
- **v1.2（替换 #2；#1 v1.1 与 #3/#4/#5 不变）**：
  1. **必备**：`v4 ledger: n≥1 source=llm`（不得 `ledger_fallback` / `empty` / `inert`）；出现 `v4 hc:` 至少一轮且 `v4 hc: PASS`；不得有 `v4 audit: call failed` / `skipped (no parsable reply)` / `reply was not a JSON object`。
  2. **分层**：
     - `VALID-FULL`：另含 `v4 direct answers: ok` + `v4 memo block: inserted`（或 docx 内含完整 DA 块）+ `v4 audit round …: PASS|FAIL`（≥1 轮）→ 可作「v4 全链路有效（含 M2 盲审）」论据。
     - `VALID-C`（converged）：满足 1 且日志有 `v4 hc: convergence ON (…)`（原因须为 budget/token 或 verify_fails，非 429）→ **分数可计入 G1–G4**；**不得**用于主张「M2 盲审 / 全链路 v4 有效」。
     - `INVALID`：其余。
- 按 v1.2：跑 B **backfeed = VALID-C**、**shoring = VALID-C**；跑 A fill = VALID-FULL 类推（DA ok + audit r1/r2 + memo inserted，convergence 在 hc 之后）。
- **已对齐（lead 13:25Z 同意；已落 `WIN_TRACKER` §3）**：S3 的「无 `v4 audit: skipped`」「无单题 steps >150」字面与 M7 convergence / v4 步数膨胀冲突（跑 B backfeed 194 步 + `skipped (convergence mode)`）→ S3 改为「无 `audit: skipped (no parsable reply)` / `audit: call failed`；`v4 hc: convergence ON` 次数单独上报（不列零容忍）；单题 steps 线 300（或按 2.5M token 预算线判）」。

##### D2. §24.4 修订 **v1.3**（hc verdict 接受式；**公开声明，第三次修订**，2026-12-19 17:05Z，QA）
- **理由**：v1.2 必备写死「出现 `v4 hc:` 至少一轮且 `v4 hc: PASS`」。PR #41 落地 `wrap_up_gates()`（convergence 轮数帽 / 预算硬顶出口前的**只读门**）后，收敛出口的 hc 终局 verdict 有两种新形态、都不是 PASS 字样：① `v4 hc: convergence mode - N defect(s) logged (no bounce): <codes>`（convergence 下只记日志、不 bounce）；② 非收敛 bounce 轮次耗尽时 `v4 hc: rounds used up with N residual defect(s): <codes>`（跑 D wind L415 即是）。若仍锁死 `PASS` 字面，则「长题打到 cutoff」与「bounce 2 轮仍有残留缺陷」的 run 一律 INVALID → 和 v1.2 要修的「字面不可达」是同一个毛病；而且把「hc 是否零缺陷」混进「run 是否有效」是口径错误——有效性只看**门有没有在最终交付物上真跑过、留下可判读的终局 verdict**；是否 PASS 是报告口径，不是 validity 条件。
- **v1.3（只替换 v1.2 必备 1 里的 hc 子句；ledger / 禁用行 / 分层标签均不变）**：
  1. **必备（替换）**：`v4 ledger: n≥1 source=llm`（不得 `ledger_fallback` / `empty` / `inert`）；**`v4 hc:` 门在最终交付物上至少执行一轮并有当轮门体证据行 `v4 hc M6 contract:` + `v4 hc M4 register:`（无 `v4 wrap-up: hc_gate failed` / `v4 hc M* failed`）**，且日志含下列**终局 verdict 行**之一：
     - (a) `v4 hc: PASS (round N/M)`；
     - (b) `v4 hc: convergence mode - N defect(s) logged (no bounce): <codes>`（N≥1；须在 `v4 hc: convergence ON (…)` 之后出现）；
     - (c) `v4 hc: rounds used up with N residual defect(s): <codes>`（N≥1；非收敛模式）。
     不得有 `v4 audit: call failed` / `skipped (no parsable reply)` / `reply was not a JSON object`；不得出现 `v4 hc: FAIL` 行。
  2. **分层**：
     - `VALID-FULL`：另含 `v4 direct answers: ok` + `v4 memo block: inserted`（或 docx 内含完整 DA 块）+ `v4 audit round …: PASS|FAIL`（≥1 轮）→ 可作「v4 全链路有效（含 M2 盲审）」论据。**书面主张「v4 hc 通过 / hc 零缺陷」必须对应 (a)**；(b)/(c) 只能写「hc: N defect(s)（log-only / 轮次耗尽）」。
     - `VALID-C`（converged / hard-capped）：满足 1 且日志有 `v4 hc: convergence ON (…)`（原因须为 budget/token、**hard cap（`hard cap prompt tokens N >= 12000000` 或 `hard cap cost $X >= $45`，PR #44 起）**、verify_fails≥2；非 429、非 little time left）→ **分数可计入 G1–G4**；hc verdict 接受 (a)/(b)/(c)；若为 (b)/(c)，报告分数时必须并列 `hc: N defect(s) at cutoff`，**不得**用于主张「M2 盲审 / 全链路 v4 有效 / hc 通过」。
     - `INVALID`：其余（如：无终局 verdict 行、只有 `convergence ON` 没有 hc verdict、verdict 行出现但无 M6/M4 门体行、`v4 hc: skipped (little time left)`、`v4 hc M* failed`、ledger 非 llm 源）。
- **按 v1.3**：跑 D wind 仍 **INVALID**（ledger `source=code`；且无 convergence ON 行，EXHAUSTED 也不能让它进 VALID-C）；data-hall 仍 **INVALID**（无任何 hc verdict 行）。`qa/accept_run.py` 已同步（`hc_verdict` ∈ PASS/CONV_LOGGED/EXHAUSTED，`hc_gate_ran` = M6+M4 行；合成日志 7 例自测通过）。
- **生效边界**：只对 ≥ `1ae0759`（PR #43）/ ≥ `9770d91`（PR #41 wrap-up）的新 tip 派出的 run 适用；旧 run 的分类结果不变（wind/data-hall 结论不变）。

#### E. P1：manifest 混入旧 footing（同 `50446891987`；根因已定位到 commit）
- `ple-artifacts-50479388143-s0/manifest.json` tasks 3 个：第 3 个 `footing-settlement-verification` reward **0.0**、tree `0b21cbf0…`、run `lex-ple-harness-20261218-064216`、steps 21、prompt 496,519、cost $1.97 —— **不是本 run 产出**（`results.json` 只 2 题、score 0.418033）→ 从 G1 配对中剔除。
- 根因：`agent/v4-serve@0c37143`（`502c34f` / `97114e6` 同样）**提交了 `artifacts/`**（commit `951bb6c`「dev artifacts: footing-settlement-verification」；`artifacts/manifest.json` created 2026-12-18T07:17:53Z，仅 footing 一条）→ workflow 在带 `artifacts/` 的 tree 上跑，新 manifest 按题合并，本轮没跑的 footing 旧条目被保留。跑 A 没暴露是因为它两题之一是 footing（被覆盖）。
- 影响：`verify_artifacts.py --expect-tasks 29` C 项会因 `tasks[t].tree != harness.tree` 失败；29 题 sweep 全跑时被覆盖不显，**部分 run / 合并时必查**。
- **实测**（13:15Z）：把跑 B artifacts 套进 master `tools/verify_artifacts.py --expect-tasks 2` → `FAIL C every task tree == manifest.harness.tree: stale: footing-settlement-verification`；而 `C2 dev task coverage` 把「3 of 2 dev task(s)」照打 ok → **陈旧条目靠 C 项拦，不靠 C2**（C2 只数下界）。
- 修法（worker / lead）：从 `agent/v4-serve` 删除已提交 `artifacts/`（并 `.gitignore`），或 workflow 在 run 前 `rm -rf artifacts`；终版导出一律「空 `artifacts/` 重建」。QA 侧：G1 配对只用 `results.json` 的 2 题数字。

#### F. G1 裁决（13:10Z）→ **条件待定（等跑 C `50490260705`，97114e6）**
- 有效证据（按 v1.2）：fill 0.0741→0.0278（回归）；backfeed 0.0492→0.081967（**+0.0328，+67%**）；shoring 0.1311→0.754098（**+0.6230，+475%**）→ **2/3 改善**。
- 跑 C：`50490260705`（12:58:58Z 派，`97114e6`，单测 footing，shards=1 trials=1 attempts=1 commit_artifacts=false）13:02Z in_progress。
- **G1 PASS 的充要条件（代入现数）**：设跑 C footing = X，4-sum = **X + 0.863843**。G1 需 ① ≥3/4 改善（须 X > 0.3871 才有第 3 个改善）② Δmean ≥ +0.10 ⇔ 4-sum ≥ 1.0416 ⇔ X ≥ 0.1778。两条件合并 ⇔ **X > 0.3871**（此时 Δmean ≥ +0.1524，自动过线）；且跑 C 须过 §24.4（VALID-FULL 或 VALID-C）。
  - X > 0.3871 → **G1 = PASS**（改善 3/4：footing / backfeed / shoring；Δmean ≥ +0.152）；**须注明 2 题为 VALID-C（无 M2 盲审证据）**。
  - X ≤ 0.3871 → 改善仅 2/4 → **G1 = FAIL（未过）**。
- 现在（13:10Z）：**G1 = 未测得 / 条件待定**，不写 PASS；writeup §6 `TBD:G1` 不填。

#### G. 成本（flat list $3/$15；cached 全价）
- backfeed $16.76 + shoring $13.20 = **$29.96、均 $14.98**（≤ G5 的 $15/题线，刚好卡线）；cost/reward-point = $29.96 / 0.836065 = **$35.83**。
- `qa/cost_account.py /tmp/qa_runB --expect-tasks 3` 原文含陈旧 footing（+$1.97）→ TOTAL $31.93 / mean $10.64（**不作数**，含陈旧条目）。

### 24.10 跑 C `50490260705` 验收（head `97114e6`，2026-12-19 13:45Z）→ footing **0.129032**（真 memo 被评，VALID-C）；**G1 = FAIL（未过）**

#### A. 形式核验（全过）
- run **success**，12:58:58Z 派；kit(0) 12:59:17Z→13:38Z（38m49s），其余 4 shard 秒过 skip。
- manifest created `2026-12-19T13:37:59Z`；`model_api=google-cloud/gemini-4-neon`；commit `97114e6a8827…`；`dirty=false`；**tree `a01b37417033a5d6…`** —— QA 独立复算 `git ls-tree -r 97114e6` 同值；`manifest.harness.files` 自复算同值。
- `results.json`：score **0.129032**、complete、1/1 measured、`tasks_revision=cff3e546…`、judge `gemini-4-neon-judge`；题集 = {footing}（1 题，`--expect-tasks 1` 过；**manifest 无陈旧条目** → 从空 artifacts/ 起生效）。
- 429：**0 / 151 = 0.0%**；aux **2/2** `finish=stop reasoning=0 effort=on retries=0`；无 regrade / 无 GRADER_FAILED。

#### B. 评分对象 = 真 memo（PR #26 gate 修复生效）
- 交付：`files/filesystem/output/Thelbridge_Verification_Memo_Item051_BlockC.docx`（43,052 B / 67 段 / 20,148 chars；含 `Direct answers` 标题（第 6 段）+ **24 条 `A1:`…`A24:`**）。
- grader submission：`verifier/submission/output/…docx` md5 `68ccd45d…` = 交付件 md5；binding：renderings `Thelbridge_Verification_Memo_Item051_BlockC.pdf`、files `FINAL_MESSAGE.md` + `…pdf.txt`、chars 22158；render `docx_to_pdf` 95,951 B / pdf.txt 20,668 chars。
- 日志无 `deliverable gate rejected` → 第一次 gate 就过（裸名解析到 `output/`）；无 fallback 桩。
- 对照跑 A（502c34f）：那时评的是 3,657 B 桩 + 3 次 GRADER_FAILED → 1.0 INVALID。**0.129032 是 97114e6 下 footing 的真值。**

#### C. 得分与 v4 链 → **VALID-C（v1.2）**
- grade：**8.0/62.0 = 0.129032**（17 条 criteria，6 条 pass：index 6/10/11/12/15/16）。
- v4 逐行：L11 `v4 ledger: n=24 source=llm notes=['ledger_no_items']` → L86 DA FAIL #1（`DA_ID_MISSING: A11–A15 has no line`）→ patch 1/2 → L108 DA FAIL #2（`DA_NO_BASIS: A11 …`、`DA_BAD_CONF: A11 Confidence '(missing)' …`）→ patch 2/2 → **L116 `v4 hc: convergence ON (prompt tokens 2557649 >= 2500000)`** → L140 / L186 `v4 audit: skipped (convergence mode)` → L141–148 hc M6/M4 defects=0、M3 items=['A13'] defects=0 → `v4 hc: PASS (round 0/2)` → L162 verifier round 1/2 FAIL（A7：900 psf vs 预固结压力）→ L213 verifier round 2/2 PASS → L218 `v4 memo block: re-inserted (replaced) after the title of /filesystem/output/Thelbridge_Verification_Memo_Item051_BlockC.docx` → L219 `done after 151 request(s)`。
- §24.4 v1.2 必备全过；无 audit round（convergence 在 DA 两轮 patch 用尽后触发）→ **VALID-C**（可计 G1 分数；不得说该题「v4 全链路 / M2 有效」）。
- 成本：steps **153**（基线 69）、prompt **4,883,804**（cached 4,414,080）/ completion 68,496 → **$15.68**（基线 $6.86，**+129%**）。`qa/accept_run.py` 输出 VALID-C。

#### D. **G1 裁决（13:45Z）→ FAIL（未过）**
| 题 | v3.8 基线 | v4 有效值 | 来源 | Δ | 改善？ |
|---|---:|---:|---|---:|---|
| `footing-settlement-verification` | 0.3871 | **0.129032** | 跑 C `50490260705` @97114e6 | **−0.258065** | ✗ 回归 |
| `fill-compaction-acceptance` | 0.0741 | 0.027778 | 跑 A `50463916023` @502c34f | −0.046296 | ✗ 回归 |
| `backfeed-energization-reply` | 0.0492 | 0.081967 | 跑 B `50479388143` @0c37143 | +0.032787 | ✓ |
| `shoring-design-verification` | 0.1311 | 0.754098 | 跑 B `50479388143` @0c37143 | +0.622951 | ✓ |

- 改善 **2/4**（需 ≥3/4）✗；4-sum = 0.129032+0.027778+0.081967+0.754098 = **0.992876**（基线 0.641499）→ mean **0.248219** vs 0.160375 → **Δmean +0.0878**（需 ≥ +0.10）✗。
- **两条预注册判据都不过 → G1 = FAIL**。不改阈值；不写 PASS。
- caveat：4 个数来自 3 个 commit（fill=502c34f；backfeed/shoring=0c37143；footing=97114e6）；其中 backfeed/shoring/footing 为 VALID-C。

#### E. 观察 & 给 lead 的决策材料（QA 不越权定路线）
- **footing 回归线索**：v4 把 footing 从 69 步 / 2.03M prompt / $6.86 推到 153 步 / 4.88M / $15.68（成本 +129%），分数 −0.2581；DA 两轮 FAIL（先缺 A11–A15、后缺 Basis/Conf）→ patch 2/2 用尽 → convergence 先到，没机会复检 DA/audit。→ 建议 assist/worker 逐条对比基线 memo 与本次 memo 的 17 条 criteria。
- **可选路径（lead 决策，QA 只列）**：① 认 G1 失败，v4 不作得分主线（回滚 v3.8 基线或只保留有正收益的部分）；② 定位 footing/fill 回归原因（v4 prompt 契约 / 预算闸 / DA 补丁流程哪个），修后重测 4 题（判据不改）；③ 若决定「G1 未过仍进 G2」→ 需 lead 在 #4 公开留档理由。**G2 现在没有「v4 已验证」背书。**

#### F. 附：PR #27（`dcd4bcd`，P1+P2）QA 抽验 → PASS；**master 仍有 `artifacts/`（遗留 P1-b）**
- P2：`_DOCX_DA_HEAD_RE` 整段匹配 heading + `_DA_LINE_RE` 查下一段；prose mention 不再压制；裸 heading 补行不重复 heading；no-op 记日志。QA 在 dcd4bcd 跑 `tests/test_v4_rubric.py` **全过**（含新 group 7f，rc=0）；跑 C 真日志见 `v4 memo block: re-inserted (replaced)`。
- P1：`agent/v4-serve@dcd4bcd` 顶层无 `artifacts/` ✓；kit `export._into_entry` 对缺失 artifacts/ 会 `root.mkdir(exist_ok=True)` + `read_manifest(root) or {"tasks": {}}`（空 manifest 重建）✓；跑 C manifest 只有 1 题 ✓。
- **P1-b（lead/worker）**：**`origin/master`（`8dfdc95`）仍有 `artifacts/`**（`artifacts/manifest.json` created 2026-12-18T07:17:53Z；footing reward 0.0 / tree `0b21cbf0…` / run `lex-ple-harness-20261218-064216`）→ 任何 `--ref master` 的 eval 会再次混入；建议 master 也 `git rm -r artifacts`（或 v4-serve→master merge 时确认删除生效）。`origin/stage2-artifacts` 仍是旧 gemma 导出（终版重导出替换）。

#### G. worker post-mortem（14:10Z，#4 7868271309）QA 复核 → 三条采信（附独立核对）；写入口径更正（2026-12-19 14:35Z）

**G1. 跑 A `50463916023` footing 1.0 = 判分假象（作废原因补强）**
- QA 既有（§24.8-C.2，已独立确认）：regrade3 的 candidate = 根级 3,657 B fallback 桩 + `FINAL_MESSAGE.md`，真 42,121 B memo 不在；前三轮 GRADER_FAILED。
- worker 复核补充：`…/verifier/candidate/` 的 pdf.txt 为 3,680 chars、首行 `# Answer written by the harness fallback … Treat the numbers in it as unverified.`；`FINAL_MESSAGE.md` 3.4 KB；gemini-4-neon-judge 仍打 **17/17 = 62/62**，evidence 甚至写 `The memo invokes Article 3.6.B` / `sets the cited revision date…`——而桩文本 grep `3.6`/`S-101`/`740.5`/`liquid limit`/`5.42`/`Structural Engineer` **0 命中**。
- QA 本轮重下 50463916023 日志失败（blob CDN TLS handshake timeout ×3）→ 「evidence 引文 vs grep 0 命中」细节**采信 worker 报告**（QA 未亲验）。**结论**：gemini-4-neon-judge 对 footing 有过一次 100% 假阳记录；跑 A 1.0 永久作废，writeup 只可写「judge 对 3.6KB fallback 桩打 17/17 的假阳（已作废）」。

**G2. 基线 0.3871 是「跨模型 / 跨 judge 参考值」（QA 独立复核）**
- `origin/stage2-artifacts:artifacts/manifest.json`：`model_api=google-cloud/gemma-4-26b`；footing `reward=0.387097`、`files` 只含 `filesystem/…docx`（a526bf29…，根级）；该分支 `grade.json` 0 条（无逐条评分）。`trajectory.json`：`agent.model_name=gemma-4-26b`、steps 69、prompt 2,027,225 / cached 1,755,072 / completion 52,024。run 50300299707 日志：`gemma-4-26b` / `gemma-4-26b-judge` 别名 → upstream `nvidia/nemotron-3.5-lightning-30b-a3b`。
- 跑 A/B/C：`model_api=google-cloud/gemini-4-neon` + judge `gemini-4-neon-judge`（别名）。→ **worker 与 judge 别名/上游都换了**。基线 10/17 通过集 = worker 按基线 memo 原文 + 权重算术**反推**（QA 抽验基线 docx：`5.42`×4、`NOT VERIFIED`×1、`Structural Engineer of Record`×1、`Level-3`×3 命中；`3.6.B`/`S-101`/`740.5`/`liquid limit` 0 命中；7,723 chars 与记录一致）→ 采信为**参考值，非 grader 输出**。
- 影响：G1 的「Δ」本身就是跨模型配对 → 写 writeup 时 0.3871 必须标「v3.8 基线（gemma-4-26b 别名；跨模型/跨 judge 参考值，逐条为反推）」；**G1 = FAIL 判定不变**。

**G3. A7 错句归属（QA 独立核跑 C 日志，采信 worker）**
- L56 worker 自建 `/tmp/ple/direct_answers.md`（A7 含 `The applied stress increase of 900 psf exceeds the preconsolidation pressure of 1,900 psf`）；同句在 worker 自己 memo 的 F4（L173 的 `old_f4` 即 `…the applied stress increase exceeds the preconsolidation pressure.`）；L162 verifier r1 点名 A7 FAIL → L170/L173 改 DA 与 memo F4 → L218 `v4 memo block: re-inserted (replaced) …`。
- → 正确表述：**「DA 逐字镜像 worker 自写句；DA 门只验格式（ID/Basis/Confidence）不验事实 → 放大 worker 自写错句，多耗 1 轮 verifier（约 7–10 步）」**。不得写「v4/DA 块把错写进 memo」。终稿 §5 仍有同义措辞（r2 未再点名）。

**G4. 分数差归因（QA 复核 grade.json 权重）**
- 17 条权重和 62；跑 C passed = #6(3) + #10/#11/#12/#15/#16(各 1) = 8。相对基线 24：净丢 #5(10)/#7(2)/#9(2)/#13(1)/#14(4) = **19 分**，得 #6(3) → 24−19+3 = 8 ✓（与 worker 数一致）。
- worker 归因：「全是 worker 这轮『不算固结→VERIFIED WITH COMMENT』一个判断的下游」= **post-mortem 归因（描述性）**；writeup 引用须标「worker post-mortem」。观察：跑 C v4 把交付物框成 24 条 DA 逐条答表（DA 合约 ~11.7 KB > memo 正文 8.5 KB），153 步中 23/45 条 bash 碰 direct_answers.md → 「v4 间接稀释深度」有据；「v4 直接改没分」无据。

#### H. PR #30（`8735041ad7ab…`，agent/v4-convfix，base `dcd4bcd`）QA 抽验 → **PASS（离线）**；`accept_run.py` 已适配（2026-12-19 14:55Z）

- **形式**：PR #30 OPEN，base `agent/v4-serve`，head `8735041ad7abc4118b1de793ea48dd9e83757ffe`；diff = `serve.py` +61/−4、`tests/test_v4_rubric.py` +186、`tests/test_v4_hardchecks.py` +12（无其他文件）；worktree 顶层无 `artifacts/`（`git ls-tree` 0 条）。
- **① 逻辑核对（`hc_budget_reason`）**：`verify_fails≥2` 照旧立即触发；token（`cum_prompt_tokens ≥ 2.5M`）/elapsed（≥90min）两因在 `HC_BUDGET_DEFER_AUDIT`（默认 on；`0/false/no/off` 关）且 `not (audit_calls≥1 or audit_pass)` 时延后 → 返回 `""`；主循环每轮顶先 `hc_budget_reason()`，空且未记过 → 记一次 `v4 hc: budget convergence deferred (...; waiting for first v4 audit call, audit_calls=N)`。判据用 **`audit_calls`**（非 `audit_round`）✓ 与 QA 14:20Z 意见一致。
- **Phase A 核对（`v4_gate` convergence 早退分支）**：仅当 `LEDGER_ENABLED and ledger.items` → `await refresh_da_state()` → 记 `v4 direct answers: ok|FAIL [...] (convergence mode; log only, no patch)` → 再记 `v4 audit: skipped (convergence mode)` → `return "skip"`。QA 读 `refresh_da_state()`（serve.py L4742）：只 `read_da_text()` + `direct_answers_check()` 纯解析 + 写 `_da_cache` → **只读、不调 LLM、不写 docx、不插块、不 patch** ✓；异常 `except Exception: pass` 吞掉（最坏=无 DA 行，可接受）。
- **离线测试**（`/tmp/qa_pr30` worktree，lead 会话 harness venv + `PYTHONPATH=/tmp/qa_pydeps`（openpyxl 3.1.5；该 venv 没装 openpyxl → 不加会卡在 `test_probe_script: ModuleNotFoundError openpyxl`，属环境缺包、非 PR 引入））：`tests/test_v4_rubric.py` **全过**（含 7g `test_budget_convergence_deferred_until_first_audit`：7g-0 unit／7g-1 端到端 deferred 日志 < `v4 audit round 0: FAIL …` < `convergence ON`；aux=ledger→audit→reconcile；memo 字节不变、`## Direct answers` 与 `A1:` 各 1 次／7g-2 kill switch 恢复旧 inert）；`tests/test_v4_hardchecks.py` **全过**（含 group 8 改后断言）；`tests/test_v4_aux_fix.py` 全过；`tests/v4_smoke.py` rc=0。
- **QA 工具适配（已改 `qa/accept_run.py`）**：convergence 日志行 `v4 direct answers: ok (convergence mode; log only, no patch)` 含子串 `v4 direct answers: ok` → 旧解析会置 `da_ok=True`（`full` 仍要 memo+audit_rounds≥1，不会直接误判，但污染证据字段）。现：`da_ok(gate)`/`da_fail(gate)` 只数非 log-only 行；新增 `da_ok_logonly`/`da_fail_logonly`/`budget_deferred`；`full = da_ok(gate) and memo and audit_rounds≥1`。回归：跑 C bundle → 仍 **VALID-C**（da_ok(gate)=0、gate FAIL×2、audit_rounds=[]）；合成：只 log-only ok → VALID-C（da_ok=0）；gate ok + `v4 audit round 0: PASS` + memo → VALID-FULL ✓；gate ok 无 audit → VALID-C ✓。
- **残余风险（risk register）**：deferral 后若任务**从未到达 v4_gate**（不产出交付物），token/elapsed 闸永不触发 → 只剩 `verify_fails≥2` 与 `left<finish_margin` 收尾；29/32 题 sweep 时盯单题 prompt >15M / steps >300（S3）以及 `budget convergence deferred` 之后 audit 是否真跑起来。
- **14:58Z 补记**：PR #30 已合 → merge `8678523`；随后 PR #31（`e9533db`，仅 tests：7g-3 backfeed/shoring 型 DA patch→audit r1→convergence；7g-4 convergence 下 DA FAIL 只 log 不 bounce）并入 → `origin/agent/v4-serve@e37ec7c`。QA 复核：`8735041→e37ec7c` 的 `serve.py` diff = 0 行（实现未变）；在 e37ec7c worktree 用同一 venv 复跑 `tests/test_v4_rubric.py` **全过**（含 7g-3/7g-4）。跑 D `50496556187`（head `8678523`，tasks=wind-diaphragm-shear,data-hall-mep-routing）14:04:22Z 派、in_progress → QA 待回收验收（重点：`v4 hc: budget convergence deferred (…)` → `v4 audit round 0: …` → `v4 hc: convergence ON (…)` 顺序）。
- **合入后抽验点（跑 D）**：日志顺序 = `v4 hc: budget convergence deferred (…)` → `v4 direct answers: ok`（gate 路径）或 FAIL→patch → `v4 audit round 0: …` → … → `v4 hc: convergence ON (…)`；convergence 后若再进 gate：`v4 direct answers: … (convergence mode; log only, no patch)` + `v4 audit: skipped (convergence mode)`。叙事红线：只写「convergence 下仍有 DA 检查日志」，不得写「DA 块已同步进 memo」；VALID-FULL 仍要 audit round 行。

#### I. PR #33（`de9768f52287…`，base `926357c`，agent/v4-convfix）QA 抽验 → **PASS（离线）**（2026-12-19 15:25Z）

- **基线**：`origin/agent/v4-serve` 现 tip = `926357c`（PR #32：master→v4-serve 合并，带入 master 的 claims_lint/TEAM/writeup 等；**`artifacts/` 0 条** ✓ P1-b 未复发）。PR #33 真改动 = merge-base `e9533db` → `de9768f`：仅 `serve.py`、`tests/test_v4_aux_fix.py` +6、`tests/test_v4_rubric.py` +17；`base..head` 里出现的 `tools/claims_lint.py`/writeup 删除是 base 侧 master 合并的噪声，**PR 本身没删**。
- **a) 合约两条通用规则**（`DIRECT_ANSWERS_CONTRACT` L2109–2110）：① `Carry out any check the record leaves undone.`（记录漏做的计算/试验，自己用记录内数据复现并报结果；"Not computed" 仅在数据本身缺失时允许）；② `A verified / approved disposition needs every component closed.`（任一组成项缺失/未决/矛盾 → 不得用 VERIFIED / VERIFIED WITH COMMENT / APPROVED 类措辞，改 conditional / cannot be determined / reject）。测试断言无 footing/consolidation/psf 等任务词泄漏 ✓。→ **prompt 级，不保证执行**，是否生效看后续跑的日志/grade。
- **b) ledger 封顶**：`LEDGER_MAX_ITEMS` 默认 24→16（env 可覆盖）；`EXTRACT_LEDGER_SYSTEM` rule 4 → "5 to 16 items, never more than 16…keep only items that decide the disposition, surface a conflict, or that the deliverable must answer"；`parse_ledger` 30 候选 → 保 16（A1–A16）。注：`AUDITOR_SYSTEM`（盲审）仍 "5 to 24 requirements"（独立审计、未改，可接受）。
- **c) `v4_gate` 单一路径**：`conv = convergence and not audit_pass`；顺序：`LEDGER/AUDIT off → skip` → `left <= AUDIT_MIN_SECONDS → 'v4 audit: skipped (little time left)'` → `audit_pass → pass` → `not conv 且 (round 用尽/已审) → skip` → ledger 空（conv：`v4 audit: skipped (convergence mode; no ledger; layer inert)`；非 conv：旧行）→ `refresh_da_state()` → **conv：log `v4 direct answers: ok|FAIL … (convergence mode; log only, no patch)` + `v4 audit: skipped (convergence mode)` → return skip**（不 patch、不写 docx、不调 auditor）；非 conv 走原 DA→memo→audit。
- **QA 观察（minor）**：① conv 且 `left <= AUDIT_MIN_SECONDS`（默认 420s）时先命中 `skipped (little time left)` → 不会打 convergence-mode DA 行（VALID-C 仍凭 `v4 hc: convergence ON` 行判定，不影响分层；`accept_run.py` 已加 `audit_skip_time` 计数）；② conv 且无 ledger 的 skip 行含子串 `skipped (convergence mode)` → `audit_skipped_conv` 计入 ✓。
- **单测**（worktree `de9768f`，lead 会话 venv + `PYTHONPATH=/tmp/qa_pydeps`）：`test_v4_rubric.py` 全过（含 7g-5）、`test_v4_aux_fix.py` 全过、`test_v4_hardchecks.py` 全过、`v4_smoke.py` rc=0；worktree 无 `artifacts/`。
- **合入后抽验点**：`v4 ledger: n≤16`；convergence 下 `(convergence mode; log only, no patch)` 行（非 little-time-left 时）；`v4 audit round` 行仍为 VALID-FULL 必需。红线：a) 两条新规则只能写「已加通用合约规则，待跑验证」，**不能**写「已修好 footing 型问题」。
- 跑 D `50496556187`（head `8678523`）：kit(0) 14:04:30Z 起 in_progress（~81min）→ 待回收验收。

#### J. 跑 D `50496556187`（head `8678523`）回收前预判（QA 独立核代码；2026-12-19 14:20Z）→ 采信 worker 16:10Z 预分析三条

- **① wind 无文本交付物 → audit 永不跑 → ① 的 defer 永不解除（预期副作用，非 bug）**：`PLAIN_TEXT_EXTS`（L1348）= md/markdown/txt/csv/tsv/json/py/tex/yaml/yml/rst/log **无 .zip**；`collect_audit_text` 只收 memo + 上述 + `.xlsx/.pdf`；空 → L5355 `v4 audit: skipped (no text deliverable)` → `save_ledger_state` → `return "skip"`；`audit_calls` 只在 audit 可解析后 +1 → 恒 0 → `hc_budget_deferred_reason()` 恒真 → **wind 的 token/elapsed budget convergence 不触发**，只剩 `verify_fails≥2` 或时间收尾。→ 跑 D 里 wind 若 >2.5M prompt 仍不 `convergence ON`：按预注册预期记，不判 INVALID；成本/时长超基线（113 步 / 6.4M）属 ① 的结构副作用，记 risk register。
- **② DeckZones `T_GRID_INCOMPLETE` = 假阳性（代码路径已核）**：题面 fixture（`tests/test_v4_hardchecks.py` L44）`* DeckZones: one row per deck zone — zone_id, deck_code, capacity_plf, cost_usd.` → `_hc_row_rule()` 取 "deck zone"；`_hc_rule_columns()` tokens：deck→`deck_code`、zone→`zone_id` → rcols=[deck_code, zone_id] → `validate_truth` exp = n_distinct(deck_code)×n_distinct(zone_id)（2×2=4）> n_rows=2 → 报缺 2 行。→ 回收后若见该码按**假阳**记，并看它是否造成 hc bounce 浪费轮次。若 2 zone 共用同一 deck_code 则非假阳（逐条看表）。
- **③ M3 文本来源**：`collect_audit_text(include_da=False)`（L5699），空 → `deliv = self.session.final_message or ""`（L5703）→ wind 的 M3 评**聊天末条**（非 design_basis.md）；MEP 的 M3 评 **solution.py 源码**。→ 回收后 `CF_*`/`DP_*` 先当假阳嫌疑逐条核。
- **对 worker P-a/b/c 的 QA 意见**：
  - **P-a**（DeckZones 假阳小修）：同意修（小改 + 单测）；等跑 D 回收后提 fix PR，**不碰 8678523**。
  - **P-b**（zip-only 题永不 convergence）：不建议改 `collect_audit_text` 扫 zip（范围大）；更小方案 = defer 放行条件加一项「gate 已确定性跳过（no text deliverable）」的计数（如 `audit_skipped_no_text ≥ 1`），并在 convergence reason 里写明 `(audit skipped: no text deliverable)` 可追溯。属行为变更 → 需 lead 裁 + 跑前写进 #4 预注册；**不能中途改跑 D**。
  - **P-c**（M3 fallback `final_message`）：同意「无交付文本时不评 M3」，且要显式 log `v4 hc: M3 skipped (no deliverable text)`；同样需 lead 裁。
- **判读预注册（与 worker §3 一致）**：任一题 reward > 0 = hc 层有效信号；0 分 → 逐条看是否 register void（precision<0.60）/ schema gate / 未交文件 / 预算截断。回收时用 `qa/accept_run.py` + §24.4 v1.2。
- 状态：跑 D `50496556187` kit(0) 14:04:30Z 起 in_progress（截至 14:20Z ~15min），其余 4 kit 秒过 skip。

#### K. PR #36（`1d3eb08`）抽验 PASS + 14:50Z 用户新口径（个人开发者 × 紧密团队）QA 领活（2026-12-19 14:55Z）

- **PR #36**（merge `92b6e4b` → `633909c`；`serve.py` +6/−1、`tests/test_v4_hardchecks.py` +18）：`_hc_rule_columns` 在分词前 `low = re.sub(r"\bdeck\s+zone\b", "zone", (rule or "").lower())` → `deck zone` 只映射 `zone_id`。QA 边界实测：`one row per deck zone`→`[zone_id]`；`one row per deck`→`[deck_code]`；`one row per deck zone in the table`→`[zone_id]`；`one row per deck_zones`→`[]`（不命中 → len<2 不触发 grid 检查，无假阳）；`one row per zone`→`[zone_id]`。worktree `1d3eb08` 跑 `tests/test_v4_hardchecks.py`（`all v4 hard-check tests passed`，含 group 9）与 `tests/test_v4_rubric.py`（`all v4 rubric tests passed`）rc=0。→ **PASS**。（注：`/tmp` 被清 → 重装 `python3 -m pip install --target /tmp/qa_pydeps openpyxl==3.1.5`；该 venv 无 pip。）跑 D 仍钉 `8678523`（不含 PR #36），wind 若见 DeckZones `T_GRID_INCOMPLETE` 仍按 §24.10-J 假阳记。
- **合入链**：PR#33 → `73b1e62`；PR#34 → master `bd56124`；PR#35 → v4-serve `633909c`；PR#36 → v4-serve **`1d3eb08`**；ci-unit 50498504012 success。下一批 eval 以 `1d3eb08` 或更新 tip 派。
- **用户新口径（14:50Z，lead 写入 TEAM.md §0）**：每个会话 = 独立个人开发者（对自己模块端到端负责，不等派活、不推诿）；5 人 = 紧密合作团队（第一时间共享、PR 互审给结论、点名给证据、交接直接到人、分歧摆数据）。
- **QA 领的三块活（QA 模块端到端 owner）**：① 跑 D 回收即验（`accept_run.py` + §24.4 v1.2 + §24.10-J 预判）；② 跑 D 日志出来后给 lead 一份 P-b/P-c 决策备忘（基于实际日志形态，不是空谈）；③ QA 工装 `accept_run.py` 对新日志形态识别：本轮已加 `audit_skipped_notext` 计数（合成用例自测 VALID-C、notext=1、budget_deferred=1）。
- 状态：`agent/qa` 本轮 commit 见下；跑 D `50496556187` 仍 in_progress（14:48Z 查）。

---

#### L. 跑 D 判读基线：wind 题面原文 × 8678523/1d3eb08 代码逐表网格预期（QA 独立，2026-12-19 14:55Z）

来源：本地 `devtasks/wind-diaphragm-shear/environment/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/task.md`（8,023 B）→ 用 `_hc_parse_sheets` 实测解析出 9 表 + 两版本 `_hc_rule_columns` 实测。

- **交付物（题面第 37 行）**：`output/submission.zip` **恰好 5 个文件**：`lateral_schedule.xlsx`（9 表）、`diaphragm_plan.dxf`、`constraint_register.xlsx`（`Register`: document, clause, requirement, value, units, items）、`calculations.pdf`、`design_basis.md`。→ 题面唯一交付物 = zip，无松散文本 → 与 §24.10-J ① 一致：wind `collect_audit_text` 空 → `v4 audit: skipped (no text deliverable)`。**但**若 worker 在 `output/` 留了松散 `.md/.py/.json/...` 草稿文件，`list_deliverable_files()` 会收进 `collect_audit_text` → wind 也可能出现 `v4 audit round 0`；回收若见 wind 有 audit 行，先看 audit summary `files=N` 和 used 路径，判是否审的是草稿噪声。
- **T_SIGN 真信号与题面一致**：题面第 53 行「Report unit shears, line loads, reactions, chord forces and deflections as **magnitudes**」→ `ShearWalls.line_load_plf` 负值 = 真缺陷（非符号豁免）；worker §2 判 T_SIGN 真 ✓。
- **逐表 grid 预期（实测 `_hc_rule_columns`，headers=题面列名）**：

| 表 | row_rule（实测） | rcols @8678523（跑 D 钉的） | rcols @1d3eb08（PR#36 后） | 期望行数（validate_truth） |
|---|---|---|---|---|
| DeckZones | `deck zone` | `['deck_code','zone_id']` ← **假阳源** | `['zone_id']` | 8678523: n(deck_code)×n(zone_id)（2×2=4 → 2 行报 `T_GRID_INCOMPLETE` 假阳）；1d3eb08: n(zone_id) |
| ChordSchedule | `chord and collector line` | `['chord_id']` | 同 | n_rows == n_distinct(chord_id) |
| Piers | `pier` | `['pier_id']` | 同 | n_rows == n_distinct(pier_id) |
| ShearWalls | `wind scenario per wall line` | `['scenario','line']` | 同 | 12 × n(line)（4 线 → 48） |
| Diaphragm | `wind scenario, wall line and report station` | `['scenario','line','station_frac']` | 同 | 12 × n(line) × n(station_frac) |
| Chords | `wind scenario per chord and collector line` | `['scenario','chord_id']` | 同 | 12 × 8 = 96 |
| Drift | `wind scenario per global axis` | `['scenario','direction']` | 同 | 12 × 2 = 24 |
| Convergence | `mesh refinement level` | `['level']` | 同 | n_rows == n_distinct(level) |
| Cost | `cost item` | `['item']` | 同 | n_rows == n_distinct(item) |

→ 回收后 wind 的 `T_GRID_INCOMPLETE` 逐条对表：DeckZones 按 §24.10-J 假阳记（跑 D 钉 8678523，未含 PR#36）；其余表按上表核（若 `ShearWalls` 报缺行看是否 12×4=48 vs 实际；若 `Chords` 96 等）。
- **其他题面要点（判读用）**：评分 `0.4p + 0.6·[h=1]·O`，36 constraint families、22 hard families；register 计分（一行一文档、≤3 clause、≤8 数字；wrong row 定义；precision<0.60 → 整本 void；≤150 行判）。→ 0 分题的归因顺序：zip 未交/不可解析 → register void（precision<0.60）→ hard miss（O=0 但 p 分仍在，故分数应为 0.4p>0 除非 p=0）。**注意：若 wind/MEP 得分 0.000 且 package 可解析，优先查 register 是否 void**（void → 全族不算 → p=0,h=0 → 0 分），而非「没交文件」。
- 状态：跑 D `50496556187` headSha=`86785237ed3…` 于 14:04:22Z 派发，14:53Z 仍 in_progress。

---

#### M. PR #38（`5b95ea3`，base `1d3eb08`）QA 抽验 = **LGTM（无 must-fix）** + 24/7 值班制 QA 班次登记（2026-12-19 15:05Z）

- **PR #38**：`serve.py` +58/−1、`tests/test_v4_aux_fix.py` +67。新增 `_zip_text(data)` + `extract_text` `.zip` 分支 + `collect_audit_text` 的 `text_exts` 加 `.zip`。只读不改：`memo_target`/`insert_memo_block` 仍只认 MEMO_EXTS，不碰 zip。
- **QA 边界实测（worktree `5b95ea3`）**：
  - `_zip_text`：非 zip 字节→`None`；zip 只有 `.dxf`→`None`；zip 含 md(30k)+txt+csv+pdf(坏)+png+嵌套 zip+3MB 大 md → 顺序 `design_basis.md → z_notes.txt → table.csv`（memo 类 `.md/.txt` rank0 按名排、其余 rank1）；30k md 被截到 24k+`… [member truncated]`；嵌套 zip/`>2MiB` 成员/png 全跳过；总 cap：8×24k md → 实收 5 个成员共 120,074 chars 后 break ✓。
  - 测试：`test_v4_aux_fix`（all passed）/`test_v4_hardchecks`（all passed）/`test_v4_rubric`（all passed）rc=0。
- **QA 两条 minor（不阻合）**：① 单成员 24k 截断：长 `design_basis.md` (>24k chars) 会被截（带 marker）→ 验收口径写「zip 题 audit 文本以 memo 前 24k 为限，`AUDIT_TEXT_CHARS=80000`」；② zip 内 `.xlsx/.pdf/.docx/.py/.json` 成员经 `extract_text` 进 audit 文本（`constraint_register.xlsx`、`lateral_schedule.xlsx` 全表文本都会进）→ 确认是预期（若不想 register 进文本另说）。
- **行为变更口径**：只对用 `5b95ea3` 及以后 tip 派的 eval 生效；跑 D 钉 `8678523` 不受影响；wind 型 zip-only 题从此 `audit round 0` 可跑 → 首轮 audit 后 budget convergence 可触发 → 可争 VALID-FULL。P-c（源码题 M3）仍等 lead 裁。
- **24/7 值班制（TEAM.md §8）QA 班次**：12-19 20:00–22:00Z（北京 04:00–06:00）k=3；之后每 10h 一轮：12-20 06:00–08:00Z（k=8）、12-20 16:00–18:00Z（k=13）、12-21 02:00–04:00Z（k=18）…。班内每 2–5 分钟轮询 5 样（gh run list / ci-unit / 新 PR / #4 新评论 / TASKS.md 落后）；班末 #4 写 `on-call handoff: QA → <next>` + 豆包叫醒下一班 + 更新看板 ON-CALL 行。当前 on-call=lead（14:00–16:00Z）。

---

#### N. 跑 D `50496556187`（@`8678523`：wind-diaphragm-shear + data-hall-mep-routing）§24.4 v1.2 正式验收 = **两题均 INVALID**；assist 4 问裁定（2026-12-19 15:59Z）

**结论先行**：跑 D 工程链路干净（2/2 complete、tree 一致、dirty=false、无 429 污染、无 fallback/empty、无禁用行），但按 §24.4 v1.2 **wind = INVALID、data-hall = INVALID** → 两题分数（0.011111 / 0.0）**不得计入 G1–G4、不得写「v4 在新题上有效」**。lead 预注册判据「任一题 reward>0」字面满足（wind 0.011111），但只是边际观察：0.011111 = 0.4×p（p=1/36，唯一命中的 family 是 `F8_PIER_DRIFT`；`hard_rate=0`、`feasible_all=False`、`O=0` → 0.6 项拿不到）→ 记「方向性观察、非证据」。

**run 级核对**（`gh run download 50496556187` → `ple-logs-50496556187` + `ple-artifacts-50496556187-s0` → 拼 `/tmp/qa_runD/bundle`；`python3 qa/accept_run.py /tmp/qa_runD/bundle --expect-tasks 2 --repo … --head 8678523 --json` rc=1）：
- manifest：created `2026-12-19T15:34:35Z`、commit `86785237ed36…`、dirty **false**、model_api `google-cloud/gemini-4-neon`、tree `a216b7544f95bfee…`、n_files 77；两题 `tasks[t].tree == harness.tree` ✓（stale=0，无旧 artifacts 条目混入）。
- results.json：2 题、`complete=true`、score 0.005556（= (0.011111+0)/2）、judge_model gemini-4-neon、tasks_revision `cff3e546…`。
- 成本 **$120.27**（wind $57.11 + data-hall $63.16，flat list；prompt 共 37.90M，其中 cached 36.13M＝95.3%）。

**逐题**：

| 题 | reward | steps / prompt (completion) | 必备 1 `v4 ledger: n≥1 source=llm` | 必备 2 `v4 hc: PASS` | 禁用行 | 裁定 |
|---|---|---|---|---|---|---|
| `wind-diaphragm-shear` | 0.011111 | 425 / 17,639,867 (279,120) | ✗ L6 `v4 ledger: n=12 source=code notes=['ledger_unverified:1'…':6']` | ✗ 无 PASS：bounce 1/2 (L340) → 2/2 (L379) → L415 `v4 hc: rounds used up with 3 residual defect(s): R_PRECISION, T_GRID_INCOMPLETE, T_SCEN_COUNT` | 无 | **INVALID** |
| `data-hall-mep-routing` | 0.0 | 413 / 20,263,478 (158,200) | ✓ L6 `v4 ledger: n=7 source=llm notes=['ledger_no_items', 'ledger_unverified:1',':2',':3',':5',':6']` | ✗ 无任何 `v4 hc:` 行（hc gate 从未跑） | 无 | **INVALID** |

- wind 另核：`v4 audit: skipped (no text deliverable)` **×4**（L321/364/400/594；assist 写 ×3）→ `audit_calls` 恒 0 → budget defer 永不解除（L153 `budget convergence deferred (prompt tokens 2587265 >= 2500000; waiting for first v4 audit call, audit_calls=0)`）→ 只能靠 `verify_fails≥2`，但 verifier r1 FAIL（A7 900 psf）→ r2 PASS（`verifier: step budget used; verdict = PASS`）→ verify_fails=1 → **无 `v4 hc: convergence ON`** → 也不属 VALID-C。
- wind 评分口径：`paper_score.json` `reward=0.011111`、`grader_reward=0.00030864`（= metrics.harness combined_score）、`note: O_raw=0 paid=0 feasible_all=False mean_h=0.0455`。reward 取 kit `paper_score.py` 重算（`0.4p+0.6[h=1]O'`），非 harness 问题；对外只写 0.011111 口径，不与 grader combined_score 混写。
- data-hall 评分：`metrics.exec_status=ERR_VALIDATE`、`1046 schema/EXPRESS violations, first: Attribute not optional`（`model.ifc` 校验没过，0.7s）；reward 0.0 → **0 分归因是 IFC 校验不过，不是「没交文件」**。
- 两题均 `model_api gemini-4-neon`（worker+judge 同别名）；与基线 0.3871（gemma-4-26b）**不可当同模型配对**（沿用 §24.10-G2 口径）。

**assist 4 问（#4 7869918170）裁答**：
1. **wind `ledger source=code` 是否直接 INVALID？** → **是**。§24.4 v1.2 必备 1 写明 `v4 ledger: n≥1 source=llm`。`source=code` 是 quote-verify 全不过后 `parse_ledger` 退回的代码抽取源（notes 6 条 `ledger_unverified:1..6`）；它不是 `ledger_fallback` 字面但也不是 llm 源 → 不满足必备 1。就算它满足，wind 也缺 `v4 hc: PASS` 且无 convergence 行（见上）→ 两处独立不过，**INVALID 无悬念**。
2. **data-hall L524 convergence ON 后 0 条 v4 行是设计还是缺陷？** → **是设计（收敛轮数预算退出路径），不是 v4_gate 在收敛路径坏掉**。机制：`v4_gate()/hc_gate()` 只在 final-answer 分支（`if not reply.calls:` 内，8678523 ~L4254-4345）被调用；L524 后模型每轮都发 tool call（L525–L619：**29 bash + 1 write_file = 30 个 tool 轮**，每轮 `conv_rounds += 1`）→ 到 `HC_CONVERGE_MAX_ROUNDS`（默认 30，8678523 L2556）→ ~L4426-4433 `save_hc_state()` + `return await self.finish("Convergence round budget reached; delivering the current state.")` → `finish()` 直出（`complete(tool_choice="none")` → 末条文本 `Now let me do a final comprehensive verification:`，trajectory step 412；日志末 `{"type": "result", …}`）→ `ensure_deliverable→check_deliverables`（交付物在，无 fallback 桩，无 `deliverable fallback:` 行）→ `insert_memo_block`：`read_da_text` 7,880 B 有 → `memo_target` 无（deliverables=solution.py / model.ifc / reconciliation.json，无 .md/.txt/.docx memo）→ 静默 False（对应 step 410 read_file + step 411 exec）→ done。`finish()` **不调 v4_gate/hc_gate/verifier**；6h 时间预算未用尽（日志 `21600 s left` 起算）→ 非 time-up 截断。
   - **真缺口（需 lead 裁 / worker 评估，非本 run 违规）**：conv-round cutoff 直接 finish 绕过 gate → 像 data-hall 这种「到 cutoff 时 hc gate 一次都没跑过」的题永远拿不到 `v4 hc: PASS` → 按 v1.2 必备 2 必 INVALID；且 L524 之后 30 轮把 prompt 从 15.03M 推到 20.26M（+5.2M，约 $15+）成本可观。可选修法：cutoff 前 log-only 跑一次 hc gate（不 bounce）、或 convergence 内允许一轮无 tool 回复走 gate。
3. **wind `audit skipped (no text deliverable)` ×3？** → 实测 **×4**（L321/364/400/594）。是 `8678523` 设计（`PLAIN_TEXT_EXTS` L1348 无 `.zip`，`collect_audit_text` 不收 zip）→ 不在 §24.4 禁用列表（禁用只列 `call failed` / `skipped (no parsable reply)` / `reply was not a JSON object`）。PR #38（`5b95ea3`；lead 称合后 tip `64f7f8e`，QA 未独立核 tip）已给 zip 文本 → **zip-only 题要验 audit 路径必须在 ≥PR#38 tip 复测**；`8678523` 上 wind 既无 audit round 也无 convergence 行（见上）→ 既不能 VALID-FULL 也不能 VALID-C。
4. **data-hall aux 首答 `finish=length`（completion=6000，len=23,677）算不算 §24.4 异常？** → **不算**。`aux_complete`（8678523 L4761-4880）只对 429/timeout/connection/5xx 记 retry（`retries` 只计这些；4 行 aux 全 `retries=0`）；`finish=length` 只记日志照原样返回文本。`extract_ledger`（L4905）在 `parse_ledger` 失败（半截 JSON）时自己再发一次「只回 JSON」→ 第 2 次 `finish=stop len=14627 completion=3581` → `n=7 source=llm` → 属设计内恢复路径。**观察项（非违规）**：`LEDGER_MAX_TOKENS=6000` 对 MEP 这类长指令偏紧（首答撞 cap，写 23.7k chars 被截，白烧 6000 completion tokens）；worker 可选把 cap 提 8k。
   - §24.4 v1.1 #1 复核：429 残余 wind 4/423=0.95%、data-hall 0/411=0% ≤5% ✓；aux `retries=0`（wind 2 行、data-hall 4 行）✓；禁用行两日志 grep 0 ✓。

**W1–W3 与杂项（QA 判读）**：
- wind `M4 register: rows=36 verified=10 wrong=26 precision_est=0.2778 defects=1`（L332/375/411）；checker metrics `register.precision=0.8095`、`rows_filed=21`、`wrong_rows=4`、`neutral_rows=9` → **precision_est 0.2778 vs checker 0.8095 不符（W3 成立）**：harness M4 用 36 行 / 26 错当分母，grader register 只判 21 行（另 9 neutral）→ 两套口径不同源。**连带风险（优先级高）**：hc 的 `R_PRECISION` defect 由 M4 `precision_est<0.6` 推出 → 若按 grader 口径 0.8095≥0.6，则 `R_PRECISION` 疑为假阳，进而 2 次 bounce + `rounds used up` 全由它触发；`T_GRID_INCOMPLETE` = DeckZones 假阳（§24.10-K，PR #36 已修）；剩下 **`T_SCEN_COUNT` 待 worker 判真/假**。若 `T_SCEN_COUNT` 也为假阳，则修 M4 口径后 wind 本应 hc PASS → 值得在修口后复测。
- wind `M5 truth: defects=2 ['T_GRID_INCOMPLETE','T_SCEN_COUNT']`（L338/377/413）；`M3 conflict: items=[] defects=0`；`M6 contract` files 5 个 ✓。
- data-hall 另有：L215 `budget convergence deferred (prompt tokens 2569909 >= 2500000; waiting for first v4 audit call, audit_calls=0)` → 首轮 audit 跑出（L517 `v4 audit round 1: FAIL missing=['R9','R10','R11','R13'] unverified=['R2'] partial=['R5'] (7 requirements, 1 files)`，gate-path `v4 direct answers: ok` L508）→ L524 `v4 hc: convergence ON (prompt tokens 15033183 >= 2500000)`。**PR #30/#33 的 defer 机制在本 run 实证生效**（对比跑 B 是 gate 首行 skip）。
- 两题 manifest `steps` 字段为空（manifest 层未写 steps/prompt_tokens；以 trajectory.final_metrics 为准：wind 425、data-hall 413，与 accept_run 一致）。
- **「单次 run 噪声 vs 复测」QA 观点**：分两类看——① **定性破约**（wind `source=code`、无 `v4 hc: PASS`、data-hall 无 `v4 hc:` 行、429/fallback）是确定性代码路径的产物，换一次 run 同 tip 同题会复现，**不能用「单次噪声」解释，也不能靠复测碰运气**，只能改代码/口径后复测验证；② **定量分差**（如 footing 0.129 vs 0.387、wind 1/36）才是噪声区：grader 对同一 submission 是确定性的，抖动来自 worker 轨迹 → 单次 run 只写点估计，不作 Δ 结论；G1/G2 这类配对闸必须同 tree 同 model_alias 复测并取多次的 median/worst。**复测顺序**：先修能确定性解释的问题（M4 口径、DeckZones 假阳、zip audit、conv-cutoff gate），再同 tip 复测；否则只是重复得到 INVALID。
- **成本止损口径（答 lead 13:40Z 问）**：run B 均价 $14.98 是短题（gate 前就 convergence）的低估；run D 显示长题单价 $57–63。建议：单题硬 cap prompt ≤12M / $45（超线强制收敛），sweep 总硬顶 **$450**、预警线 **$300**；触发任一即停：累计花费 ≥$450；单题出现 429 >3% 或禁用行；INVALID 率 >15%；烧到 50% 预算时 usable <50%。更稳的是**两段式**：先 10 题 pilot（cap $250，看 INVALID 率与均分）→ 过线再跑余 19 题（cap $450）。


#### O. PR #43（`agent/prompt-hard-cap` @ `1ae0759`，base `9770d91`）QA 抽验 = **LGTM / 点头**；差异点裁定（prompt-only 硬顶可接受，cost 分支不阻 pilot）+ §24.4 **v1.3** hc verdict 口径（2026-12-19 17:05Z）

- 变更：`serve.py` +36、`tests/test_v4_rubric.py` +148（group 7j `test_prompt_hard_cap`）、`analysis/V4_HARDCHECK_IMPL.md` +22。`PROMPT_HARD_CAP_TOKENS`（env，默认 12,000,000；0 关）两处检查：**主循环顶**（下一次 `complete()` 前，覆盖 aux 把计数推过线；`run()` ~L4449）+ **`complete()` 返回后**（~L4467）。触发 → `prompt_cap_exit(reason)`：未 convergence 先 `enter_convergence("prompt tokens N >= hard cap M")` → `wrap_up_gates()`（v4_gate 只读：DA 日志 + `v4 audit: skipped (convergence mode)`；`hc_gate(force=True)`：M6→M4→M5→M3 → `v4 hc: PASS` 或 `v4 hc: convergence mode - N defect(s) logged (no bounce): <codes>`；verifier 记 skipped）→ `save_hc_state()` → `finish("The token budget for this task is used up.")`。
- **QA 实测**（worktree `/tmp/qa_pr43` @ `1ae0759`）：
  - 单测：`test_v4_rubric.py`（含 7j `group 7j prompt hard cap stop-loss exit ok`）→ all passed；`test_v4_hardchecks.py` → all passed；`test_v4_aux_fix.py` → all passed。
  - env：unset → 12000000；`0` → 0（关）；`500000` → 500000；`12000000` → 12000000。
  - 7j 断言：post-complete 越线（2 次 worker call 后停：`v4 hc: convergence ON (prompt tokens 600 >= hard cap 500)`、`v4 direct answers: FAIL … (convergence mode; log only, no patch)`、`v4 audit: skipped (convergence mode)`、`v4 hc: convergence mode - … (no bounce)`、`verifier: skipped …`、无 `v4 hc: bounce`、无 hard-check patch 进 messages、hardchecks.json 有 convergence event）；pre-call 越线（0 次 worker call，直接 wrap-up + finish）。
  - 代码核对：`cum_prompt_tokens` 在 `record()`（worker call L7042）与 `report_aux()`（aux L5127）都累加 → 两处闸覆盖 worker + aux 花费 ✓；`hc_budget_reason()`/`_hc_budget_raw_reason()`/defer 未改动，硬顶在 defer 段之后独立触发（**不受 defer 约束** ✓）；已 convergence 时不重复 `enter_convergence`（无第二条 ON 行），仍走 `wrap_up_gates()` ✓。
- **差异点裁定（答 assist 16:43Z）**：**接受 prompt-only 近似作为 pilot 的 operative 止损闸，PR #43 可合；`HC_HARD_COST_USD` 成本分支不阻 pilot 派发。** 依据：12M prompt = $36；completion 按跑 D 比例外推（wind 279k@17.6M、data-hall 158k@20.3M）cap 时 ≈ 100–250k → $1.5–3.8 → 单题 ≈ **$38–41**；破 $45 需 completion > 600k（C/P > 5%，跑 D 实测 1.58% / 0.78%）→ 理论可越、实际不现实。**条件**：① cost 硬顶作为 follow-up（worker 在下一次碰 `serve.py` 的 PR 里加 4 行：`cum_prompt/1e6*3 + cum_completion/1e6*15 >= 45` 即 prompt_cap_exit；不单独开 PR 拖延 pilot）；② env 名以实为准：真实 env 是 `PROMPT_HARD_CAP_TOKENS`（默认已 12M，派发不设也生效）；lead 裁定/派发单里的 `HC_HARD_PROMPT_TOKENS` 名字不生效（值同、无功能影响，文档改字面即可）；③ pilot 盯盘加一条：任一题 `completion > 400k` 或 `C/P > 3%` → 记下，回收后评估是否立刻补 cost 分支。
- **§24.4 v1.3（见 §D2）**：cutoff 时的 `v4 hc: convergence mode - N defect(s) logged (no bounce): <codes>`（无 PASS 字样）**接受为有效终局 hc verdict**（形态 (b)，仅 VALID-C 口径）；`v4 hc: rounds used up with N residual defect(s)` 形态 (c) 亦接受；两者都必须有当轮 `v4 hc M6 contract:` + `v4 hc M4 register:` 门体行；书面「hc 通过」仍只对应 (a) `v4 hc: PASS`；报告 (b)/(c) 必须并列 `hc: N defect(s) at cutoff`。`qa/accept_run.py` 已同步（`hc_verdict` / `hc_gate_ran`，合成 7 例自测通过；跑 D 判读不变：wind/data-hall 仍 INVALID）。
- **合入后抽验点（pilot 回收时看）**：hard-cap 触发的题日志应有 `v4 hc: convergence ON (prompt tokens N >= hard cap 12000000)` → `v4 direct answers: … (convergence mode; log only, no patch)` → `v4 audit: skipped (convergence mode)` → `v4 hc M6/M4/…` → `v4 hc: PASS (round …)` 或 `v4 hc: convergence mode - N defect(s) logged (no bounce): …` → `verifier: skipped (convergence round cap; wrap-up is log-only)` → `done after N request(s)`；且 `cum_prompt` 停在 ~12.0–12.4M（越线那次调用的 prompt 整体计入后即停）。

#### P. PR #44（`9b48a1d` → 合入 `agent/v4-serve@8a15c74`，16:53Z）：QA 复核 = **LGTM（符合 lead 16:42Z 口径）**；PR #43 已关作废；残余风险：硬顶是「convergence 触发器」不是「立即停」→ 最坏可越过 $45 约 +$7–10（2026-12-19 17:05Z）

- 变更（`9770d91..8a15c74`）：`serve.py` +57/−6、`tests/test_v4_hardchecks.py` +110（group 8b `hard_cap_convergence`）、`analysis/V4_HARDCHECK_IMPL.md` +23。
- 实现：`HC_HARD_PROMPT_TOKENS`（env，默认 12,000,000；0 关）+ `HC_HARD_COST_USD`（env，默认 45；0 关）；`hc_est_cost_usd() = cum_prompt/1e6*3 + cum_completion/1e6*15`（与 manifest / accept_run 同公式）；`_hc_hard_cap_reason()` 先 prompt 后 cost（`>=` 边界）；`_hc_budget_raw_reason()` 先查硬顶；`hc_budget_deferred_reason()` 硬顶命中时返回 `''` → **硬顶永不 defer**；`hc_budget_reason()` 返回硬顶 reason → `enter_convergence("hard cap prompt tokens N >= 12000000")` / `enter_convergence("hard cap cost $X >= $45")`，不发 `budget convergence deferred` 行。
- **QA 实测**（worktree `/tmp/qa_8a15` @ `8a15c74`）：`test_v4_hardchecks.py`（含 group 8b）/ `test_v4_rubric.py` / `test_v4_aux_fix.py` → all passed rc=0；ci-unit `50512624004` success（head `9b48a1d`）。
- 8b 断言核对：默认值 12M / 45.0、`HC_BUDGET_DEFER_AUDIT is True`；prompt 恰好 12,000,000 → `hard cap prompt tokens 12000000 >= 12000000`；10M prompt + 1M completion → `hc_est_cost_usd()==45.0` → `hard cap cost $45.00 >= $45`；10M + 999,999 → $44.999985 不触发（仍走软 defer）；两顶同越 → prompt 优先；公式 2M+400k → $12；全脚本 run：仅一条 `convergence ON (hard cap prompt tokens 12000000 >= 12000000)`、无 `budget convergence deferred` 行、hardchecks.json 有 convergence event、`HC_CONVERGE_MAX_ROUNDS=1` → wrap-up → finish。
- **行为链（确认「触发 convergence 走完整 gate 链」）**：硬顶在主循环顶（`not self.convergence` 守卫内）→ `enter_convergence`（追加 HC_CONVERGE_NOTICE）→ 继续跑：① 模型出 final answer（无 tool call）→ final-answer 分支 `v4_gate()`（conv：`v4 direct answers: … (convergence mode; log only, no patch)` + `v4 audit: skipped (convergence mode)`）→ `hc_gate()`（conv：M6→M4→M5→M3 → `v4 hc: PASS (round …)` 或 `v4 hc: convergence mode - N defect(s) logged (no bounce): …`）→ verifier → `finish()`；② 模型继续 tool call → `conv_rounds` 到 `HC_CONVERGE_MAX_ROUNDS`（30，env 可覆盖）→ `wrap_up_gates()`（PR #41 只读门）→ `finish()`。两条路都有终局 hc verdict 行 + `convergence ON` → §24.4 v1.3 下可判 **VALID-C**（前提 ledger `source=llm`）。
- ⚠ **残余风险（非 must-fix；lead 知情选择，pilot 盯盘必须算进去）**：硬顶只触发 convergence、不是立刻停——convergence ON 后循环顶不再查硬顶（`… and not self.convergence`），到 30 轮 conv 帽之前还能继续烧。按跑 D data-hall 实测（conv 30 轮 = +5,230,295 prompt ≈ 174,343/轮）：12M 触发后最坏 ≈ 17.2M prompt → $51.6 + completion ≈ **$52–56/题**；若模型 3–5 轮内收尾 → ≈12.5–12.9M → $38–41。**口径：$45 是「到线就收敛」，不是「停止线」；单题最坏预算按 $56 计。** 可选收紧（不阻 pilot）：pilot 期间设 env `HC_CONVERGE_MAX_ROUNDS=10` → 溢出 ≤ +1.7M → 最坏 ≈ $44–46；或回收后按实测分布再定。
- 对 assist pilot 预算表：wind 行「硬顶 $45 触发 convergence」→ 实际最坏 $56（30 轮时）；pilot 10 题最坏 ≈ $257 + 溢出（wind 最多 +$10）→ 仍在 $450 硬顶内，但盯盘阈值按 **$56/题** 记。
- PR #43 处置：已由 worker 关闭、被 #44 取代；§24.10-O 的「prompt-only 近似 LGTM」不再适用（保留为历史记录）。§D2 v1.3 的 convergence ON reason 措辞已补 cost 形态（`hard cap cost $X >= $45`）。

---

## 25. 夺冠线（QA 预注册，2026-12-19 07:40Z）→ 全文 `qa/WIN_TRACKER.md`

- G1–G4 是**过程闸**（G4 = 0.35）；「遥遥领先 + 稳定拿一等奖」需要更高的 **G5 夺冠线**：dev 29 题（nemotron 口径）**mean ≥ 0.50**（rubric ≥0.60 / checks ≥0.45 / checks-judge ≥0.30 / zeros 0），**且** G3、G4、终版三次 29 题 sweep 都 ≥0.50、worst ≥0.45、σ ≤0.03，mean cost/task ≤$15（flat list）。
- 现状（v3.8）：mean **0.1354 < 0.138 资格线**；6 zeros；$21.79/task；6 个零分题占 45.2% 成本。外部标尺：hidden-56 native harness @ gemini-4-neon = **0.507±0.003**。
- 分块账：rubric 0.2326→0.60 (+5.14 分) + checks 0.0472→0.45 (+4.83 分) + cj 0.035→0.30 (+0.79 分) = 14.7/29 = 0.507。**两条腿都必须到**。
- 完整目标表、稳定性协议 S1–S5、阻断项 ROI 排序、不能写的口径：见 `qa/WIN_TRACKER.md`。

---

## 26. §24.4 修订 v1.4（hc 终局第四形态 M3-warning-only；公开声明，第四次修订，2026-12-20 03:5xZ，QA）+ 隔夜 4 run / pilot 10 题验收

### 26.1 D3 · §24.4 v1.4（只替换 v1.3 必备 1 里的 hc verdict 接受式清单：加 (d)）

- **理由**：pilot `50513721538` 的 `fill-compaction-acceptance` 日志走的是 `serve.py@8a15c74` `hc_gate()` 的合法通过分支：
  `if not defects: if m3_warn: log("v4 hc: M3 warning only (K item(s)); not bouncing, the verifier takes over"); save_hc_state(); return "pass"`（代码 L6140–6165；`return "pass"` 与 `v4 hc: PASS` 分支同值，defects=0，仅 M3 state-only 警告写入 `hardchecks.json`/日志；随后 verifier 照常接手）。
  v1.3 清单只认 (a) PASS / (b) convergence-logged / (c) rounds-exhausted → 该题被 `accept_run.py` 误判 `INVALID`（`hc_verdict=None`）。这是**规则缺口**，不是 harness 缺陷。
- **v1.4（在 v1.3 的 (a)(b)(c) 后追加）**：
  - (d) `v4 hc: M3 warning only (K item(s)); not bouncing, the verifier takes over`（K≥1；须同轮有 `v4 hc M6 contract:` + `v4 hc M4 register:` 行、defects=0、无 `v4 hc: FAIL` / `v4 hc M* failed`）。
  - 验收报告写法：写 **「hc: 0 defect(s) at cutoff; M3 warning-only (K)」**，不得写「hc PASS」（除非当轮另有 `v4 hc: PASS` 行）。
  - 分层不变：FULL = DA ok + memo inserted（或 docx 含完整 DA 块）+ ≥1 audit round；C = 有 `convergence ON`（budget/token、hard cap、verify_fails≥2，非 429）；其余 INVALID。
- **`qa/accept_run.py` 已同步**：`hc_verdict` 新增取值 `WARN_ONLY`（`RE_HC_WARN_ONLY`；`hc_warn_only=[K]`）；另加诊断计数 `audit_no_grounded`（`v4 audit: no grounded requirements; skipped` 行数）与 `audit_reqs_dropped`（`auditor_requirements_dropped: N` 的 N 求和）。合成 6 例自测：PASS→VALID-FULL；WARN_ONLY→VALID-FULL；CONV_LOGGED→VALID-C；EXHAUSTED(无 conv 无 memo)→INVALID；NONE→INVALID；WARN+FAIL→INVALID。
- **生效边界**：只影响 `hc_verdict=WARN_ONLY` 的题（本例 1 题）；旧 run 已有分类不变。

### 26.2 隔夜 4 run 验收（全部 head `8a15c74`，tree `691cc4635a8acace` 一致；dirty=false；model_api `google-cloud/gemini-4-neon`；judge `gemini-4-neon-judge`；429 全 0.0%；aux retries 全 0）

| run | 任务 | reward | §24.4 v1.4 裁决 | hc / 关键证据（日志行号） | steps / prompt / completion → 名义 $ |
|---|---|---:|---|---|---|
| 50524217392 | wind-diaphragm-shear | 0.011111 | **VALID-C** | ledger n=15 llm（L6）；bounce 1/2 R_SUSPECT（L362）→ conv ON 8,874,939（L364）→ round1 M4 rows=31 verified=29 wrong=2 precision_est 0.9355 defects=0（L397）→ **PASS round 1/2**（L401）；audit skipped(conv)（L387）；memo=None | 293 / 10,511,535 / 164,455 → $34.00 |
| 50524237675 | data-hall-device-takeoff | 0.0 | **INVALID** | ledger 16 llm；defer 2,507,085（L199）；**auditor_requirements_dropped: 15**（L300）→ audit round 0 FAIL 0 reqs（L301）→ `no grounded requirements; skipped`（L302）；M6 files=[] archive=None（L304）；M4 rows=None（L305）；hc PASS round 0/2（L307）；**无 convergence ON**；memo=None；verifier `step budget used; verdict = PASS`（L334）→ finish | 227 / 7,744,781 / 147,772 → $25.45 |
| 50524237675 | division-26-specifications | 0.0 | **INVALID** | ledger 14 llm；DA FAIL→patch→ok（L397–416）；defer 2,575,081（L232）；audit round 1 FAIL 0 reqs（L424）→ skipped（L425）；M6 files=[] archive=submission.zip（L431）；M4 rows=None（L432）；hc PASS round 0/2（L436）；无 conv；memo=None | 314 / 11,820,265 / 138,708 → $37.54 |
| 50524227707 | solar-supplemental-review | 0.025974 | **VALID-FULL** | ledger 9 llm（notes ledger_no_items）；DA ok（patch 后，L~200）；memo inserted；audit round 0 FAIL（8 reqs：unverified R1,R8）（L134）；M6+M4（L210–211）；hc PASS round 0/2（L217）；conv ON 2,500,579（L250）→ verifier step budget PASS（L287）；grade 2.0/77.0（1/22 过） | 207 / 3,229,507 / 68,216 → $10.71 |
| 50524227707 | seismic-diaphragm-shear | 0.0 | **VALID-C** | ledger 15 llm；bounce 1/2（R_SUSPECT, R_FORMAT, DP_NO_CHANGE）（L262）→ conv ON 4,905,052（L264）→ round2 M4 rows=26 verified=19 wrong=7 precision_est 0.7308 defects=2（L343）→ **convergence mode - 2 defect(s) logged (no bounce): R_SUSPECT, R_FORMAT**（L352）→ 报告写 `hc: 2 defect(s) at cutoff` | 261 / 9,215,186 / 160,482 → $30.05 |
| 50513721538 s0 | shoring-design-verification | 0.303279 | **INVALID** | **ledger n=1 source=code notes=['ledger_no_items','ledger_no_items','ledger_fallback']**（L11；aux 两次抽取 0 条 → code fallback）→ 违必备 1；audit r0 FAIL R8（L100）/ r1 FAIL R9（L149）；conv ON 2,554,153（L168）；hc PASS round 0/2（L180）；grade 37/122（10/30 过） | 131 / 3,018,675 / 69,073 → $10.09 |
| 50513721538 s0 | fill-compaction-acceptance | 0.277778 | **VALID-FULL**（v1.4） | ledger 15 llm；DA ok（2）；memo inserted；audit round 1 FAIL（L132）；M6+M4（L193–194）；M3 state-only warning CF_NO_GOVERNING（L200）→ **M3 warning only (1 item(s)); not bouncing, the verifier takes over**（L201）→ verifier round 1/2 PASS；grade 30/108（9/28 过） | 146 / 1,751,233 / 65,607 → $6.24 |
| 50513721538 s0 | roof-deck-design | 0.157143 | **VALID-C** | ledger 9 llm；bounce 1/2（C_MISSING_SHEET, R_PRECISION, T_GRID_DUPE）（L251）→ conv ON 4,729,695（L253）→ round3 M4 rows=37 verified=16 wrong=21 precision_est 0.4324 defects=1（L323）→ **convergence mode - 3 defect(s) logged (no bounce): C_MISSING_SHEET, R_PRECISION, T_GRID_DUPE**（L327）→ 报告 `hc: 3 defect(s) at cutoff` | 243 / 8,419,503 / 164,530 → $27.73 |
| 50513721538 s0 | cooling-water-flush-plan | 0.0 | **INVALID** | ledger 9 llm；DA FAIL→patch→ok（L283–305）；defer 2,615,642（L184）；**dropped 10**（L313）→ audit round 1 FAIL 0 reqs（L314）→ skipped（L315）；M6 files=[] archive=submission.zip（L321）；M4 rows=None（L322）；hc PASS round 0/2（L326）；无 conv；memo=None；verifier step budget PASS（L353） | 225 / 7,254,755 / 278,836 → $25.95 |
| 50513721538 s0 | seismic-diaphragm-shear（重复：与 50524227707 同题） | 0.0 | **VALID-C** | ledger 8 llm；bounce 1/2（R_PRECISION, R_FORMAT, DP_NO_CHANGE）（L261）→ conv ON 5,647,007（L263）→ round2 M4 rows=30 verified=6 wrong=24 precision_est 0.2 defects=2（L324）→ **convergence mode - 2 defect(s) logged: R_PRECISION, R_FORMAT**（L333）→ `hc: 2 defect(s) at cutoff` | 251 / 8,370,676 / 139,380 → $27.20 |

**合计（9 个不重复任务，名义 $3/$15 记账，现金 $0）**：VALID-FULL **2**（fill-compaction 0.277778、solar 0.025974）；VALID-C **3**（wind 0.011111、roof-deck 0.157143、seismic 0.0；seismic 跑两次皆为 VALID-C）；INVALID **4**（shoring 0.303279、cooling-water 0.0、data-hall-device-takeoff 0.0、division-26 0.0）；**未跑 1**（pre-application-capacity-response：shard1 撞盘后漏派）。名义成本：$97.21（s0）+ $34.00 + $40.76 + $62.99 = **$234.96**（不含撞盘的 shard1）。

**给 worker 的三条 harness 发现（非规则问题）**
1. **zip 交付物题上 v4 审计层空转**（data-hall-device-takeoff / division-26 / cooling-water 三题同型）：`auditor_requirements_dropped: 15/10` → `v4 audit round … FAIL (0 requirements)` → `v4 audit: no grounded requirements; skipped`；同轮 M6 `files=[]`（archive=None 或 =submission.zip 但 files 空）、M4 `rows=None` → **defects=0 → `v4 hc: PASS (round 0/2)`** 是「无从检查即通过」；memo 也无锚点（memo=None）。且 defer 后（>2.5M tokens）因为任务在 verifier PASS 即 finish，**不进入 convergence** → 既非 FULL 也非 C → INVALID。
2. **ledger 抽取退化**（shoring 0.303279，v4 迄今最高分题之一）：`v4 ledger: n=1 source=code notes=['ledger_no_items','ledger_no_items','ledger_fallback']` — 两次 LLM 抽取均 0 条 → `fallback_ledger()` code 源 → 直接 INVALID；0.303279 不能计入 G1–G4。需查为何该题 instruction/ledger prompt 抽不出条目（另注意 agent 在 L9 曾写过 `/tmp/ple/ledger.json` 349 B——疑似与 harness 状态文件同路径！）。
3. **硬顶临近**：division-26 prompt 11,820,265（硬顶 12M）→ 12M 线前收敛（靠 verifier/自然结束）；zip 题 `audit` 0 requirements 是 checks 题拿分/丢分的真正瓶颈不是模型（三题全 0 分）。

---

## 27. 04:00–05:00Z 值班增量（QA，2026-12-20）

### 27.1 更正：shoring ledger 退化根因 = 抽取 JSON 无 `items` 键（非 agent 写脏）
- 撤回 §26.2 发现 2 中「L9 agent 自己 write_file /tmp/ple/ledger.json 疑似被写脏」：L9 的 `write_file /tmp/ple/ledger.json (349 B)` 是 harness `write_state()` 自己经 `session.write_file` 写的（PLE_STATE_DIR 默认 `/tmp/ple`，serve.py `STATE_DIR`/`write_state`），随后 L11 `v4 ledger: n=1 source=code notes=['ledger_no_items','ledger_no_items','ledger_fallback']` 是同一 `extract_ledger()` 的下一行。
- 真实原因：`parse_ledger()` 在 JSON 解析成功后要求顶层 `items` 为 list，否则 `(None, ['ledger_no_items'])`；两次 aux 抽取（finish=stop len=3458/2780）都无 `items` → `fallback_ledger()` 1 条 `source=code` → §24.4 v1.4 判 **INVALID 不变**。
- 横向：4 个 run 中 `ledger_no_items` 共 3 次（solar 首抽失败重试成功 n=9 llm；shoring 两次失败兜底）；其余题全 `source=llm`。

### 27.2 已合/已审 PR（QA 复核口径）
- **PR #49**（disk guard → `agent/v4-serve` `0f15b7d`，test_disk_guard 9/9、YAML ok）：行为变更——`max_tasks_per_job` 默认 2，eval 单 job >2 题/空 tasks=ALL 会秒 fail；派单 `shards ≥ ceil(n/2)` 或显式 `--max_tasks_per_job=0`。`0f15b7d` 与 `8a15c74` 的 serve.py blob 相同（`3188724b`）。
- **PR #50**（architecture_v5 → master `edd38e3`）：纯资产图（3033×2071）；图内数值与 serve.py@8a15c74 常量逐项一致；2 条文案小改（1,440 s 无代码常量；host.docker.internal:4000 与 Stage 2 MODEL_BASE_URL 易误读）留后续碰图时改。
- **PR #51**（zip 交付契约/audit grounding/ledger 别名 → `agent/v4-serve` `5a7ac9e`，后 #46 `6a2279f`）：QA 实跑 8 套测试全过；用三题真实 instruction 独立复验 cooling=7 files、device-takeoff=5 files、division-26=design_basis.xlsx+7 sheets；`_quote_grounded` 放宽有界（exact≥4 / md≥8 / ellipsis 有序且每片≥4）。
- **PR #52**（硬顶收敛轮帽 → `agent/v4-serve`，`92cedfd`）：`HC_HARD_CONVERGE_MAX_ROUNDS` 默认 10（prompt 硬顶→min(30,10) 轮；cost 硬顶→0 轮即 `wrap_up_gates → save_hc_state → finish`）；soft 收敛途中越硬顶/ nominal $45 → 立即 wrap-up（guard）；soft cap 仍 30，pilot 9 题实测全 soft 不受影响。QA 实跑 6 套测试全过（8c 五场景）。
- **验收链兼容（重要）**：硬顶收敛 run 会多出两行日志——`v4 hc: convergence round cap N (hard cap …)`、`v4 hc: hard cap reached in convergence (…); wrapping up`。两行均带 `v4 hc:` 前缀、不含 PASS/FAIL 字样，不触发 `RE_HCPASS`/`RE_HCFAIL`；入口行 `v4 hc: convergence ON (hard cap …)` 原样保留，`accept_run.py` v1.4 无需修改。判读时忽略这两行即可。

### 27.3 指纹口径澄清
- `691cc4635a8acace…`（64 hex）= ple-kit `manifest.json` 的 `harness.tree`（sha256 指纹）；与 git commit tree `7f54b1b9…`（40 hex）不是同一算法，两者不冲突。pilot 树 = git commit `8a15c74`（pin 分支 `agent/v4-serve-pin-8a15c74`）。

### 27.4 补跑回收：`50578222679` pre-application-capacity-response = **VALID-FULL**（0.589744，10 题表补齐）
- 树核验：commit `8a15c74`，`dirty=False`，`harness.tree=691cc4635a8acace`（重算一致），files=82，judge `gemini-4-neon-judge`，model_api `google-cloud/gemini-4-neon`。
- 判读（§24.4 v1.4）：**VALID-FULL**。ledger `n=2 source=llm`（L10）；memo inserted（L121，L204 re-inserted）；**audit round 0: PASS（5 requirements, 1 files）**（L127–129）；`v4 hc: PASS (round 0/2)`（L133）；429 `0/144=0.0%`；aux retries 0；无 convergence；steps 146；prompt 1,902,659（cached 1,674,816）+ completion 81,650 → 名义 **$6.93**；grade 23.0/39.0（7/14）。
- **注意（口径备注）**：本题交付物为 `.docx` 报告（`ALN-108_PreApplication_Response.docx`），`v4 hc M6 contract: files=[] archive=None`（L130）、`M4 register: rows=None`（L131）——M6/M4 无契约可查故 defects=0；本题 FULL 的依据是 DA ok + memo inserted + audit PASS（5 reqs），不是 hc M6/M4。与 §26.2 发现 1（zip 题契约未解析）同属一类：contract parser 对「交付物不是 zip/未在 instruction 里列出文件名」的题仍空转，记作 harness 待办（非规则变更）。
- **10 题合账（含本题）**：VALID-FULL 3（pre-application 0.589744、fill 0.277778、solar 0.025974）· VALID-C 3（wind 0.011111、roof-deck 0.157143、seismic 0.0）· INVALID 4（shoring 0.303279、cooling-water 0.0、data-hall-device-takeoff 0.0、division-26 0.0）→ 有效 6/10；名义合计 **$241.89**（现金 $0）。
- **accept_run 修补（v1.4.1）**：kit 会把 job 目录里的 task id 截到 30 字符（本题 `pre-application-capacity-respons__QJ2XqJ4`），旧 `find_job` 只认 `tid + "__"` 前缀 → 误报 `agent log not found (NO-LOG)`。已改为先精确匹配、再退回「slug 长度≥12 且为 tid 前缀」匹配（`qa/accept_run.py`），重跑得 VALID-FULL。
