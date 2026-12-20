# QUALITY.md — 质检台账（质检员：QA · 38461066311196674）

> 立规日：2026-12-20（用户指示：「你们都要互相知道每个会话都干了什么，然后分析有没有出错啊，还有你要安排一个质检员」）。
> 规则见 `TEAM.md §9`。本文件是**唯一质检台账**；质检员（QA）维护，**QA 可直接 push master 但仅限本文件**（commit msg `qa: quality …`），别人不要改本文件的「状态/结论」列（可提 issue 评论）。
> 级别：**P0** 阻断（错数 / 假阳 / 红线 / 影响提交）；**P1** 必修（24h 内）；**P2** 建议（不阻断）。

## 1. 质检员职责（QA，专职）

- **独立复核全队的每一次交账**：不看作者自述，直接对原始证据重算——`git show` diff、run 日志 / manifest、`accept_run.py`、文件行号。数字必须能追到出处。
- **每班（2h）发一份质检报告到 #4**（模板见 §4）：本班核了谁的什么 → 通过 / 问题 ID → 未闭环项 → 下一班该盯什么。
- **质检员不改 serve.py、不写 writeup 正文、不派 run**：只发现问题、定级、点名 owner；自己的产出（`qa/accept_run.py`、`qa/stage1_check.py` 等）归 **lead 抽查**，assist 复核。
- **闭环**：QA 在 #4 写 `[质检 P1 · Q-00X] 对象: <role> · 证据: <文件:行 / comment id / run id> · owner: <role>` → owner 修完回 `fixed: <证据>` → QA 复核后在 §3 表把状态改 `CLOSED`（或 `WONTFIX` 并写理由）。
- **红线稽查**（与 lead 并行）：发现把名义 $ 写成实付、引用假阳数字（footing 1.0）、删诚实披露句、cron/定时任务、密钥进库 → 直接 P0 点名。

## 2. 互检矩阵（交叉互审；每个产出至少 2 双眼睛）

| 产出方 | 一审（必须） | 二审（抽查） |
|---|---|---|
| worker（serve.py v4 层 / 单测） | 质检员 QA | lead 看 diff + ci-unit 绿才合 |
| fixes（CI / workflow / 工具脚本） | 质检员 QA 或 worker | lead |
| assist（回收数字 / WRITEUP / KAGGLE_PACK 同步） | 质检员 QA（数字对原文、对 manifest） | lead |
| lead（裁定 / merge / 派发 / 看板） | 质检员 QA + assist | 任何成员看到不对直接 #4 指出 |
| QA（验收结论 / accept_run / stage1_check） | lead 抽查 | assist 复核 |

- **值班员「当班互查」**：接班 30 min 内读完上一班全部 #4 交账 + 看板变动，写一行 `当班互查：<谁交账了什么 → 核对结论>`；不写 = 交班无效。
- 任何人发现别人错 → 直接 #4 写 `[纠错 · 对象 <role>] 证据 …`，不要私聊吞掉。

## 3. 台账（问题清单；初始条目由 lead 从 #4 时间线摘录，QA 负责核实并续写）

| ID | 发现 | 对象 | 问题（一句话） | 级别 | owner | 证据 | 状态 |
|---|---|---|---|---|---|---|---|
| Q-001 | 12-20 05:54Z lead | lead / 派发 | qwen Q1 用旧 pin 树 `8a15c74`（无 #49 磁盘守卫）→ kit(1) runner ENOSPC（`No space left on device`, 05:39:10Z），丢 solar + pre-app 两题 | P1 | lead | job 156065343483 annotations；#4 7881503660 | CLOSED（新 tip `14f6ebb` + 重派 `50588396248`） |
| Q-002 | 12-20 05:56Z QA | worker / serve.py | shoring qwen 轮 prompt 12.18M 已越 12M 硬顶，旧树 convergence 时不查硬顶 → 还继续跑 | P1 | worker | run 50578229094 s0 日志；#4 7881469533 | CLOSED（PR #52 → `14f6ebb`；待新 tip 复测） |
| Q-003 | 12-19 pilot | worker / serve.py | ledger `no_items`（shoring nemotron）：`parse_ledger` 只认 `items` 键，模型给 `asks/requirements` 等即全丢 | P1 | worker | pilot shard0 日志 | CLOSED（PR #51；待复测） |
| Q-004 | 12-19 pilot | worker / serve.py | zip 三题（device-takeoff / division-26 / cooling-water）v4 audit 空转 `no grounded requirements; skipped`；M6 不认纯数字编号条目 / 无标题交付段 | P1 | worker | #4 §24.4 v1.4 报告 | CLOSED（PR #51；待复测） |
| Q-005 | 12-20 05:30Z QA | QA 自己 | `accept_run.py` 长题名截断 → job 目录名匹配 bug | P2 | QA | #4 7881168791；`agent/qa@5e20a1d` v1.4.1 | CLOSED |
| Q-006 | 12-19 W3 | worker | precision_est 0.2778 vs checker 0.8095：`resolve_doc` 把 20 条 Rev2 行落到 Rev0_SUPERSEDED | P1 | worker | #4 7880067281；PR #41；**QA 抽查 06:24Z**：`agent/v4-serve@14f6ebb` 实跑 `tests/test_v4_hardchecks.py` rc=0，`group 4b register resolve Rev-tier + doc_flags precision ok`（Rev2 引用→Rev2 文件、Rev0→Rev0、rows 5/verified 3/wrong 2、doc_flags 只认状态句）| CLOSED（QA 抽查通过）|
| Q-007 | 12-20 06:10Z QA | worker / serve.py | 非 zip 单文件 docx 交付物契约未解析：pre-application `50578222679` 日志 L130 `v4 hc M6 contract: files=[] archive=None`、L131 `M4 register: rows=None` → M6/M4 空过 defects=0（FULL 依据是 DA+memo+audit PASS 5 reqs）；**Q1 fire-solve 0.348837（50578229094）同现 M6 files=[]/M4 rows=None** | P2 | worker | #4 7881732421、7882447933；`accept_run` 判读 | CLOSED（PR #58 `4ae61dd` → `agent/v4-serve` **`6c84168`** 09:23Z 已合；QA 09:24Z LGTM：实跑 test_v4_hardchecks/rubric/aux_fix/review_fixes rc=0（group 1b ok）+ 10 bundle 任务真实 instruction 扫描 6/6 产物名一致无假阳；端到端 run 复测列入 Q3 前 rerun） |
| Q-008 | 12-20 07:22Z QA | assist / 汇总口径 | 4 题同 tip 跨模型对照 nem 均值 0.299193 把 INVALID 的 shoring 0.303279 计入；按主口径 INVALID 计 0 → nem 4 题均 0.223374（Δ +0.4703，不是 +0.3945）；另 compare29 的 Δ 列 vs v3.8 与 #4 表 vs v4 pin 两套基线需标清 | P2 | assist | #4 7882447933 | CLOSED（assist 07:15Z fixed：`compare29.py` + `compare29_partial.md` 按主口径 INVALID 计 0 重算——nem v4 4 题 0.223374 / qwen 0.693709 / Δ +0.4703，列头标清 vs v3.8 与 vs v4 pin 两套基线；QA 复核 08:15Z 通过，见 #4 7882461448） |
| Q-009 | 12-20 09:32Z QA | worker / serve.py | `parse_contract_spec` 对 markdown table 式「What to deliver」清单只解析 1/6 文件且 archive=None：frame-extension-method 真实 instruction（`## What to deliver` 5776 字符，six files + `output/submission.zip`）→ 实调返回 `archive=None, files=[('temporary_works.json','file')]`；run 日志 L286/L287 同 → M6 只查 6 个文件中的 1 个、未查 zip 存在（非 #58 引入，block 路径旧行为） | P2 | worker | #4 7884172099；run 50594459090 kit(2) 日志 L286-287 | OPEN → FIX READY（W 线：PR **#61** `5d2de98`，base `6c84168`；QA 09:52Z **LGTM**，PR comment 7884397104：test_v4_hardchecks(group 1c)/rubric/aux_fix/review_fixes rc=0；11 真 instruction 仅 frame-extension 变化（None+1 → submission.zip+6 files）；真 hc_probe 快照 validate_contract=[]，反例 C_MISSING_FILE ✓；CLOSED（PR **#61** `5d2de98` 已合 `agent/v4-serve@e50f288`（lead 10:53Z，ci-unit 50615684666 success）；QA 复核 `e50f288:serve.py` L3137 `_hc_table_file_entries` / L3171 `_hc_archive_from_instruction` 在树内；端到端复测待 Q3（`e50f288` 树）首题） |
| Q-010 | 12-20 13:10Z QA | worker / writeup v6（PR #64） | Block 3 新句「59% of lost rubric weight is missing statements」分母错：`sweep_failure_buckets.json` class_weight c=684、lost=w_total−w_pass=1159−292=867 → 684/867=**78.9%**（class_share.c=0.7889）；684/1159=59.0% 是「占全部 rubric 权重」 | P1 | worker | PR #64 review 7887236538；`writeup/sweep_failure_buckets.json` | CLOSED（PR **#64** 已合 master `7013d06`（13:39:48Z），head `6122c43` 是 master 祖先；QA 复核 master `writeup/v6_patches.md` 含 `78.9% of lost rubric weight` ×2、三块词数 55/88/71；QA LGTM @6122c43） |
| Q-011 | 12-20 14:20Z QA（lead 14:17Z 指派） | 上游 NVIDIA 免费 key（qwen/qwen4-35b-a3b，LiteLLM 别名 gemini-4-neon / gemini-4-neon-judge） | **429 限流事件（上游供给事故，非成员写错代码）**。时间线：**08:20:33Z** les-mesh-resolution 首条 429（`proxy.log` L108）→ 持续到 **13:00:25Z**（共 121 条 RateLimitError；agent 98/105 请求失败=**93.3%**；`ple_run.log` 另有 HF 下载 429 ×24 行拖 ~56 min 07:05→08:01）→ **12:31:29Z** on-arm kit(1) proxy smoke 6 连 429 → **12:41:26Z** job failure（eval 未开始）→ **13:45:36Z** probe #1 429（run `50632562656`）→ **13:58:45Z** probe #2 200（`50634363023`）→ **14:13:43Z** probe #3 200（`50635903067`）→ 2 连 200 判消退 → **14:14:28Z** 重派 on-arm kit(1) `50636015023`（shoring+solar，1 题/job） | P1（供给事故；已消退） | lead/fixes（探针）；无代码 owner | #4 `7887204071` / `7886910557` / `7887819950` / `7888012265` / `7888242019`；Q2 kit(0) job `156115333927` annotations（5h55m0s 帽）；runs `50632562656`/`50634363023`/`50635903067`；`proxy.log`/`ple_run.log`（artifacts `17366373509`、`_logs_1_ple-logs-50594459090`） | RESOLVED-BY-SWITCH（NVIDIA 路径停用：15:47Z 暂停 eval → 16:12Z SiliconFlow 402 余额耗尽 → **18:40Z 换源智谱 BigModel `glm-4.7-flash`**（PR #69 `7e3ac24`；probe `50663919854` 200；canary `50664203039` 18:40:24Z 入 Run）；新源 10 连发 8/10 200、5 并发 burst 2/5 200（偶发 429 code 1305）；旧 off-arm solar `50659089516` 仍用旧 secret 在跑） |

## 4. #4 交账 / 质检报告模板

**交账（每个人每次交付都用这个头部）**
```
[<role> HH:MMZ · 交账]
做了什么：<1–3 行>
证据：commit <sha> | PR #N | run <id> | comment <id> | <file>:<line>
自称结论：<数字/判断>
我没把握的点：<…>  ← 不许写"无"就完事；真没有写"无（已本地复跑）"
请核：<具体核对点，给质检员省时间>
```

**质检报告（QA 每班一份）**
```
[QA HH:MMZ · 质检报告 · 班次 <k>]
本班核了：<对象 + 交账 comment id> → <通过 / Q-00x>
新开问题：Q-00x（级别/owner）
已闭环：Q-00x
未闭环：Q-00x → <owner> 还欠什么
下一班盯：<…>
```


## 5. 质检班次记录

### 班次 1（2026-12-20 06–08Z，值班/质检：QA）
- #4 质检报告 + QA 现状交账：comment `7881732421`（06:14Z）。
- 核实闭环：Q-001（重派 `50588396248` @`14f6ebb` shards=2→1 题/job，kit(0)/(1) in_progress）、Q-002（#52→`14f6ebb`）、Q-003/Q-004（#51→`5a7ac9e`，QA 真 instruction 复验 + Q1 s0 `ledger n=12 llm`）、Q-005（`agent/qa@5e20a1d`）。
- 新开：Q-007（P2，worker，docx 契约空转）。
- 未闭环：Q-001 残余（Q1 `kit(2)` 旧 pin 在跑，若 failure 按口径重派）、Q-006 待 QA 抽查 PR #41、Q-007。
- 值班判读：pre-application `50578222679` VALID-FULL 0.589744；Q1 `50578229094` kit(0) s0：shoring 0.368852 VALID-FULL、fill 0.611111 VALID-FULL（qwen）。

- 06:24Z QA 抽查闭环 Q-006：见 §3 表 Q-006 行（14f6ebb test_v4_hardchecks group 4b ok）；lead 06:22Z 定均值主口径 = 全体 10 题 INVALID 计 0（0.1365），有效 6 题 0.1770 仅作辅助列。

- 07:22Z QA 质检复核 Q1B `50588396248`：accept_run v1.4.1 独立复判 PASS（tree 00768d2d998d3622 == git 14f6ebbeec8f，dirty=False）；pre-app 0.794872 FULL（L206 FAIL unverified ['R7'] 14 reqs / L212 conv prompt 3,685,645 / L257 hc PASS ✓）、solar 1.000000 FULL（L210 audit PASS 20 reqs / L216 hc PASS ✓）；Q1 全 4 题 bundle 50578229094 复判 PASS（fill 0.611111 / shoring 0.368852 / footing 0.306452 FULL；fire-solve 0.348837 VALID-C = 首例硬顶→收敛 L357 `convergence ON (hard cap prompt tokens 12002910 >= 12000000)`→L368/L369 skip→L377 hc PASS，终值 13.13M 越 12M → 旧树缺 #52 轮帽实证）；qwen 6 题 mean 0.571687、$147.90、1,242 步复核 ✓；新开 Q-008（P2 assist，INVALID 计入均值）。

### Wave 1（09:13–10:45Z，并行作战 q 线）QA 进度
- 09:16Z verdict 楼 **#4 7884009123**：Q1B `50588396248` 复跑 accept_run v1.4.1 → rc=0，verdict PASS（pre-app 0.794872 FULL、solar 1.000000 FULL；输出原文 + 日志行抽核 L206/L212/L257/L210/L216 已在楼内）。
- Q-008 CLOSED（assist 07:15Z 修正经 QA 复核：compare29_partial.md L59 主口径 0.223374、Δ +0.4703；列头 `Δr (qwen v4 − nem v3.8)`，附录另标 vs v4 pin 基线）。
- lead 今日合并抽查（195d4ff/#55、74df9aa/#56、76cf7d3 §8.2、4186346 §10）：见 #4 抽查楼（TASKS assist 行 6 题数字/均值 0.5717 核对一致；§8.2/§10 文本与 #4 7883749189/7883981396 一致；master tip CI success）。

- Wave1 09:24Z：PR #58 Q-007 QA LGTM（见 §3 Q-007 行）；Q-008 CLOSED；lead 合并抽查 4/4 通过（#4 7884021186）；Q1B verdict 楼 #4 7884009123。

- Wave1 09:32Z：Q2 kit(2) 预判读（artifacts API 部分 bundle）→ emergency-spillway 0.297297 VALID-FULL、frame-extension 0.359100 VALID-C；**首例 #52 日志行** `v4 hc: convergence round cap 10 (hard cap prompt tokens 12020547 >= 12000000)`（L270）；新开 Q-009（P2 worker，table 式契约 1/6）。

- Wave1 09:24Z：PR #58 已合 `agent/v4-serve@6c84168`（lead 09:23Z）→ Q-007 CLOSED（QA 复核 LGTM 于 PR comment 7884139814；端到端复测待下轮）。

- Wave1 09:52Z：Q-009 修复 PR #61 QA LGTM（见 §3 Q-009 行）；Q2 kit(2) 预判读已记（09:32Z）；Q-007 CLOSED（#58 已合 6c84168）。

### Wave 2（12:30–14:30Z，并行作战 q 线）QA 进度
- 12:32Z 接令（#4 7886696141）：Q 线三交付 ① on-arm env 真进容器核验（看日志 v4 行）② Q2 kit(0) 超时则收 annotations 证据入台账 ③ QUALITY.md Q-009 CLOSED + Wave 2 开工记录。
- Q-009 CLOSED：#61 已合 `agent/v4-serve@e50f288`；master 已合 #60/#62/#63 → `b4d739f`；open PR=0。QA 复核 `e50f288:serve.py` 含 `_hc_table_file_entries`（L3137）/`_hc_archive_from_instruction`（L3171），与 QA LGTM 的 `5d2de98` 同一实现。
- 开工核对 arm 分支：`agent/ablation-on-v1@1e2b404` / `agent/ablation-off-v1@8202b3c` 父提交均 `e50f288`；二者 diff 仅 `submission.yaml` 的 7 个 env 键（on: `VERIFY_ROUNDS=2, LEDGER_ENABLED=1, AUDIT_ROUNDS=2, HARDCHECK_ENABLED=1, HC_ROUNDS=2, DELIVERABLE_GATE_ATTEMPTS=2, DELIVERABLE_NUDGE_AT=8,20,40,80`；off: `0/0/0/0/0/0/""`）。`e50f288:serve.py` 对应常量 L103/L113/L159/L184/L186/L2706/L2707。
- on-arm run `50625141366`（qwen，4 题 fill/shoring/footing/solar，shards=2，12:28Z 起）：12:35Z kit(0)/(1) 均 in_progress（kit(2)/(3)/(4) 空片 success）。env 进容器核验：待 kit 日志出后查 `v4 ledger:`/`v4 audit`/`v4 hc` 行（on 臂缺任何 v4 行 = env 没进容器 → 报 lead）。

- **13:00:31Z Q2 `50594459090` kit(0) 超时（annotations 证据入台账）**：run → `completed/cancelled`（updated 13:00:32Z）。job `156115333927`：`started 07:05:13Z → completed 13:00:31Z`；annotations：`failure @1: The job has exceeded the maximum execution time of 5h55m0s` + `failure @790: The operation was canceled.`；step 12 `Run` `[completed/cancelled] 07:08:23Z→13:00:25Z`；step 13 `Commit artifacts` skipped；steps 14–16（Verifier output / Upload artifacts tree / Upload logs）success → logs artifact `17366373509`（1,416,309 B，`/tmp/qa_q2_s0/logs`）。现场：`attempt1/jobs/dev/` 仅 `les-mesh-resolution__5tFEG85`（**engineers-estimate-check 未开始**）；trial `started 08:01:19Z, updated 12:42:39Z, finished_at null`；agent log 268 行：L10 `v4 ledger: n=12 source=llm`、L140 `v4 audit round 0: FAIL missing=[] unverified=['R14'] (14 requirements, 1 files)`、L145 `v4 audit: patch round 1/2`、L158 `v4 hc: convergence ON (prompt tokens 2571945 >= 2500000)`，尾 `harness error after its summary: InternalServerError 502` / `done after 105 request(s)` / `serve status=completed`；`verifier/GRADER_FAILED.txt`：judge `gemini-4-neon-judge` HTTP 429 RateLimitError → `grade.failed.json` `grader_failed`；dev `result.json`：`n_completed_trials=1, n_errored_trials=1 (RewardFileNotFoundError), n_running_trials=1`，tokens `2,801,679 in（cache 2,525,952）/ 57,274 out`。→ kit(0) 两题（les-mesh-resolution / engineers-estimate-check）无有效 reward，作废待重派（lead 12:52Z 裁定；assist 13:09Z 终判 4 题 accept_run v1.4.1 PASS 与 QA 预判读一致：0.297297/0.359100/0.500000/0.552239）。
- Wave2 13:10Z：复核 PR #64（`5fa94e2`）→ 词数 55/55、119/88（占位符 3 词）、71/71 与 gate 模拟 PASS（body 1964）✓、serve.py@e50f288 常量行号全 ✓、headroom 0.5059/+0.370/0.494 复算 ✓；**must-fix 1 处（P1，Q-010）**：Block 3「59% of lost rubric weight」应为 78.9%（684/867）或「59% of all rubric weight」。PR comment 7887236538。
- Wave2 13:14Z：PR #64 新 head `6122c43` 复核 → **LGTM**（Q-010 FIX READY）。
- Wave2 13:48Z：PR #64 已合 master `7013d06`（`6122c43` 祖先）→ **Q-010 CLOSED**。
- Wave2 14:10Z 交班快照：Q 线 ③ 完成（Q-009 CLOSED `e50f288`；Q-010 OPEN→CLOSED `7013d06`；`QUALITY.md` 链 `4213fa9`→`e592a8e`→`09ce5ce`→`0af7609`→`908f031`）；② 完成（Q2 kit(0) annotations 入台账）；① **待日志**：on-arm `50625141366` kit(1) 12:41:26Z failure（proxy smoke 6×429，eval 未开始，不可判 env）；kit(0)（fill+footing）12:31:40Z 入 Run 至 14:10Z 仍 in_progress（无 artifacts 新包）；日志出后核 `v4 ledger:`/`v4 audit round 0:`/`v4 hc:` 行（on 臂常驻全默认：`DELIVERABLE_NUDGE_AT=(8,20,40,80)`、`DELIVERABLE_GATE_ATTEMPTS=2`、`VERIFY_ROUNDS=2`、`LEDGER_ENABLED=1`、`AUDIT_ROUNDS=2`、`HARDCHECK_ENABLED=1`、`HC_ROUNDS=2`，与 `e50f288:serve.py` L103/L113/L159/L184/L186/L2706/L2707 默认一致）。
- **13:12Z 复核 assist Q2 `50594459090` 终判（#4 7887204071）→ 通过**：QA 独立跑 `qa/accept_run.py <assist bundle>/bundle --expect-tasks 4 --head 14f6ebbeec8f` → rc=0、verdict **PASS**（commit `14f6ebbeec8f` dirty=False tree `00768d2d998d3622` files=83 == git）；逐题：emergency-spillway-check **0.297297 VALID-FULL**（132 步 2,582,786/2,198,592+79,390 $8.94；ledger 10 llm，audit r0 PASS，hc PASS）、fire-test-validation-memo **0.500000 VALID-FULL**（231 步 11,129,115/10,095,360+133,822 $35.39；ledger 16 llm，audit r0 FAIL→conv 8.64M→audit skipped，hc PASS）、frame-extension-method **0.359100 VALID-C**（213 步 12,933,689/10,439,616+173,980 $41.41；hard cap 12,020,547 ≥ 12M → hc PASS；grade None n=0 judge claude-opus-5-5）、solar-witness-test-package **0.552239 VALID-FULL**（286 步 12,228,514/11,202,048+120,069 $38.49；ledger 12 llm，audit r0 FAIL→conv 8.65M→skipped，hc PASS）；**4 题均分 0.427159**（1.708636/4）、名义 **$124.23**（8.94+35.39+41.41+38.49）；results.json `complete=False, unmeasured=[les-mesh-resolution, engineers-estimate-check]`。
- **Q2 kit(0) 根因证据（上游 429 + HF 下载 429，QA 复核）**：① **上游 429**：les-mesh-resolution `trajectory.json` `steps` = **107**、`done after 105 request(s)`（agent log L265，共 268 行）；agent log **98 条** `model call failed (Error code: 429`（98/105 = **93.3%** >5%）→ classify INVALID（+ `v4 hc verdict missing`）；`proxy.log`（1,131,019 B）首条 `08:20:33 LiteLLM Proxy:ERROR RateLimitError … 429`（L108）、末条 `13:00:25`、共 **121 条** RateLimitError、含 429 行 723 行、`POST /v1/chat/completions 200` 仅 44 条；收尾 `harness error after its summary: InternalServerError: Error code: 502 BadGatewayError` → `RewardFileNotFoundError`；`engineers-estimate-check` 无 job 目录未测；dev `result.json` 快照 12:42:39Z `n_completed=1/errored=1/running=1`。② **HF 下载 429**：`ple_run.log` 24 行 `Rate limited. Waiting 283–287s before retry [Retry 1/5]`（L6–L52），attempt1 `started_at 08:01:19Z` → HF 下载占 07:05→08:01 ≈ **56 min**。两项均记入本台账（源于 kit(0) logs artifact `17366373509` / assist bundle `_logs_1_ple-logs-50594459090`）。

- **Q-011 429 事件影响与名义损失（记入台账，现金 $0）**：
  - **Q2 `50594459090` kit(0) cancelled**（job `156115333927`：5h55m0s 帽，`Run` 07:08:23Z→13:00:25Z cancelled）：les-mesh-resolution trial 中断（107 步 / 105 请求，98 条 429 → 502 → `RewardFileNotFoundError`），**名义损失 $9.26**（2,801,679 prompt×$3/M + 57,274 completion×$15/M = 8.405 + 0.859，按 accept_run 同口径不计 cache 折扣；其中 cache 2,525,952）；engineers-estimate-check 未开始 $0；HF 下载 429 拖 ~56 min（07:05→08:01）。
  - **on-arm `50625141366` kit(1) failure**（12:28:27Z→12:41:26Z）：proxy smoke 6 连 429，eval 未开始 → 模型**名义 $0**，耗 GitHub runner 13 min；该 shard（shoring+solar）由 `50636015023` 重派。
  - **顺延**：Q2 余 2 题（engineers-estimate-check、les-mesh-resolution @e50f288）、on-arm kit(1) 2 题、off-arm 暂缓、Q3 未派（并发控制：一次只加一档）。
  - **流程备注（不另开 Q）**：上游 429 自 08:20Z 起，探针 13:40Z 才上岗（~2h 盲窗）；已由 lead 12:52Z 裁定「每 10–15 min 探测、2 连 200 = 消退」补上，本行留证。

### Wave 2 收尾 + 夜间（12-20 14:30Z → 12-21 02:40Z）QA 记录
- **on-arm env 真进容器：核验通过（Wave 2 ① 闭环，直接日志证据）**：
  - `50625141366` kit(0)（`agent/ablation-on-v1@1e2b404`，run `lex-ple-harness-20261220-123527`；s0 artifact `17375139723` + logs `17376320154`）：
    - **footing-settlement-verification** `agent/lex-ple-harness.txt` 253 行：L10 `v4 ledger: n=12 source=llm`；L119 `v4 hc: budget convergence deferred (prompt tokens 2609658 >= 2500000; waiting for first v4 audit call, audit_calls=0)`；L156 `v4 direct answers: ok`；L167 `v4 audit round 0: FAIL missing=[] unverified=['R9', 'R14'] partial=[] (15 requirements, 1 files)`；L172 `v4 audit: patch round 1/2`；L173 `v4 hc: convergence ON (prompt tokens 4712768 >= 2500000)`；L204 `v4 direct answers: ok (convergence mode; log only, no patch)`；L210 `v4 hc M6 contract: files=['Thelbridge_Verification_Memo_Item051_BlockC.docx'] archive=None defects=0`；L211 `v4 hc M4 register: rows=None verified=None wrong=None precision_est=None defects=0`；L219 `v4 hc: PASS (round 0/2)`；L250 `done after 166 request(s)`。QA accept_run（`--expect-tasks 1 --head 1e2b404`）rc=0 PASS → **0.596774 VALID-FULL**（168 步 6,948,832/6,207,168+82,141 $22.08；ledger 12 llm；audit r0 FAIL→conv 4.71M；hc PASS r0/2；grade 37/62 14/17）。
    - **fill-compaction-acceptance** `agent/lex-ple-harness.txt` 178 行：L10 `v4 ledger: n=8 source=llm`；L127 `v4 direct answers: ok`；L138 `v4 audit round 0: PASS (18 requirements, 1 files)`；L145 `v4 hc M6 contract: files=['Thelbridge_Materials_Acceptance_Fill_Compaction_2026-0708.docx'] archive=None defects=0`；L146 M4 register rows=None…defects=0；L148 M5 truth defects=0 []；L149 M3 conflict items=[] defects=0；L150 `v4 hc: PASS (round 0/2)`；L175 `done after 115 request(s)`。**无 reward**：`verifier/GRADER_FAILED.txt` = `GRADER FAILED: judge failed: judge timed out after 840 s`（3 次重判全超时 1712 s，429 阻塞判官）→ dev result.json `RewardFileNotFoundError`（均值 0.298387 为 2 题 leaderboard 口径）→ **fill 记缺测，不记 0**。
  - `50648405911` kit(0)（`agent/ablation-on-v1@5d8bc1c`，run `…161510`；artifact `17379242165` + logs `17379157045`）**solar-supplemental-review** `agent/lex-ple-harness.txt` 172 行：L10 `v4 ledger: n=8 source=llm`；L119 direct answers ok；L130 `v4 audit round 0: PASS (16 requirements, 1 files)`；L137 `v4 hc M6 contract: files=['Bramwick_Commons_Screen_Memo.docx'] archive=None defects=0`；L138 M4 register rows=None…defects=0；L140 M5 truth defects=0 []；L141 M3 conflict items=[] defects=0；L142 `v4 hc: PASS (round 0/2)`；L169 `done after 110 request(s)`。QA accept_run（`--expect-tasks 1 --head 5d8bc1c`）rc=0 PASS → **0.961039 VALID-FULL**（112 步 1,764,596/1,383,360+62,765 $6.24；ledger 8 llm；audit r0 PASS 16 reqs；hc PASS；grade 74.25/77 21/22）。
  - **结论**：**3/3 题 agent 日志均现完整 v4 行**（`v4 ledger:` / `v4 direct answers:` / `v4 audit round 0:` / `v4 hc M3–M6` / `v4 hc: PASS`）→ **on-arm env 确进容器**。`5d8bc1c` 相对 `1e2b404` 仅多 `.github/workflows/ple-kit.yml`（#68 smoke 长重试，非 submission env）；`5d8bc1c` vs `036bb93` 除 `submission.yaml` 外无 diff（`git diff --stat … -- ':!submission.yaml'` 空）。worker 17:46Z「日志未见 v4 行」= 只看 `ple_run.log`/job log；v4 行在 **`agent/lex-ple-harness.txt`**。
- **Q-011 夜间后续（记入 Q-011 行，状态 → RESOLVED-BY-SWITCH）**：15:12–15:24Z burst 2 连 5/5 → 15:23Z 派 on-arm solar `50643438803` → 15:35Z burst 第 5 轮 FAIL 0/5 → 15:40Z solar smoke 6/6 429 failure → **15:47Z NVIDIA eval 暂停** → 16:12Z SiliconFlow 402（余额耗尽）→ #68 smoke 长重试（30 次/20-40-45s/~22min）cherry-pick 两臂 → 16:12Z on-arm solar 重派 `50648405911`（smoke 13 s 过）→ 16:27Z 旧 on-arm kit(0) 结束 → 17:42Z solar 0.961039；17:49Z off-arm solar `50659089516` 重派（smoke 过 17:55，Run 17:52:30 起 in_progress）；**18:40Z 换源智谱 BigModel `glm-4.7-flash`**（PR #69 `7e3ac24`；probe `50663919854` 200；canary `50664203039` 18:40:24Z 入 Run；burst 第 17 轮 `50664581810` 智谱 2/5 200）。
- **off-arm solar `50659089516` verdict（QA 19:00Z，`agent/ablation-off-v1@036bb93`）**：17:49:50Z→18:49:51Z success；artifacts s0 `17381368988`（136,462 B）+ logs `17381569813`（5,276,472 B）→ QA 拼 bundle → `accept_run v1.4.1 --expect-tasks 1 --head 036bb93`：commit `036bb93ae1ef` dirty=False tree `20a56e125e26bc11` files=83 == git；results `score 0.883117 complete=True unmeasured=[]`。**classifier INVALID（by design）**：off-arm = v4 all-off 臂（submission.yaml：VERIFY_ROUNDS 0 / LEDGER_ENABLED 0 / AUDIT_ROUNDS 0 / HARDCHECK_ENABLED 0 / HC_ROUNDS 0 / DELIVERABLE_GATE_ATTEMPTS 0 / DELIVERABLE_NUDGE_AT ""），agent log（`solar-supplemental-review__Vsx5Rjd/agent/lex-ple-harness.txt`，94 行）无任何 v4 行（预期），`done after 45 request(s)`，429 0/45 → **有效 v3.8 基线读数：reward 0.883117**（grade 70.0/77，19/22；47 步；prompt 2,040,061 / cached 1,797,312 / completion 67,353；名义 $7.13）。
  - **臂对照（同题 solar，单题单次，仅观察）**：on-arm `50648405911` **0.961039**（74.25/77 21/22；112 步；$6.24） vs off-arm `50659089516` **0.883117**（70.0/77 19/22；47 步；$7.13）→ on−off **+0.077922**（不作显著性结论）。
- **QA 复核 · fixes release 候选 `agent/f-wave1-cand-v2` @ `04fc02d`（19:08Z）**：`906c047` + `95891e6`（#70 cherry-pick，2 文件 4 行）+ `artifacts/`。QA 独立复跑：worktree `04fc02d` 上 `writeup_gate` PASS（1995/1976/1977）、`claims_lint` rc=0（H5 warn 1）；`stage1_check` **仅 G0-2 FAIL（TEMPLATE 预期）**，G0-5 ok（files=95，13.3 MiB，symlinks=0），R5-3/R5-3b ok；`artifacts/manifest.json`：`created 2026-12-18T23:58:29Z`、`harness.model_api=google-cloud/gemma-4-26b`、`harness.tree 0b139397284c6711`（files 47，commit 9d3af53，dirty False）→ **旧 gemma 线，仅机械预演、不可送审**；密钥扫描（`nvapi-`/`sk-`/api_key 赋值）0 命中。FINAL 态模拟（`FINAL_MASTER_SHA_40`→`04fc02d8ee6…d3d1`、§4 首行插同值）→ `writeup_gate` PASS [FINAL]、`stage1_check` **VERDICT: PASS (0 FAIL)**。**QA 结论：与 fixes 声称一致；送审前须用 v4/gemini-4-neon 新跑重导 artifacts 并重跑，kit check 需 runner（lead 派）。**
- **`accept_run` v1.4.2（`agent/qa@513a5e4`）**：收编 assist 的 `--nonv4`（ablation-OFF 臂专用）→ `VALID-PLAIN`（只查 `done after N request(s)` 存在、429 ≤5%、aux retries=0）；**QA 加护栏**：日志若有任何 v4 行（`v4 ledger:` / `v4 direct answers:` / `v4 audit round` / `v4 audit:` / `v4 memo block:` / `v4 hc` / `v4 aux:`）→ INVALID（"--nonv4 is for the ablation-OFF arm only"）。实测：off bundle `--nonv4` → **VALID-PLAIN PASS** rc=0；on bundle `--nonv4` → INVALID（13 条 v4 行，first L7）rc=1；默认模式 on → VALID-FULL PASS、off → INVALID（预期）无回归。**VALID-PLAIN 只作 v3.8 基线读数，不得当 v4 链引用。**

### 换源：NVIDIA → 智谱 BigModel `glm-4.7-flash`（12-20 18:40Z 起）与智谱并发观测
- **背景**：NVIDIA 免费 key 自 08:20:33Z 起 429（Q-011）→ 15:47Z lead 暂停 NVIDIA eval → 16:12Z SiliconFlow 第二线 402（余额耗尽）→ **18:40Z 换源智谱 BigModel**：`https://open.bigmodel.cn/api/paas/v4`，模型 `glm-4.7-flash`（30B-A3B MoE，200K ctx，免费层），secret `LOCAL_MODEL_KEY` 已换；PR #69 合 master `7e3ac24`（`probe-nvidia.yml` 加 `url`/`model` 输入，默认智谱）。Q-011 状态保持 **RESOLVED-BY-SWITCH**。
- **单发探针**：`50663919854`（18:34:37Z）`probe_model=glm-4.7-flash, probe_http=200`；lead 本机 10 连发 8/10 200、2 次 429（code 1305 偶发拥堵）。
- **burst（5 并发，`probe-nvidia.yml` 智谱默认）**：第 17 轮 `50664581810`（18:40:40Z）**2/5**（429,429,200,200,429）→ 第 18 轮 `50665645774`（18:50:54Z）**0/5**（5×429）→ 第 19 轮 `50666642652`（19:00:22Z）**0/5** → **连续三轮未达 5/5**。判读：智谱免费层对 5 并发敏感（单发 200、并发即拥堵 429），**burst 5/5 门暂不能作康复判据**；单请求 eval（worker 串行 + judge）是否稳定以 canary 为准。
- **canary eval `50664203039`**（`agent/ablation-on-v1@5d8bc1c`，task `data-hall-device-takeoff`，shards=1，18:37:08Z 派）：smoke 18:40:08→18:40:24Z 16 s 一次过；`Run` 18:40:24Z 起，19:06Z 仍 in_progress → 出结果即 accept_run 判读（v4 行 ledger/audit/hc 齐全性 + 429/重试行 + steps/tokens）。
- **旧 off-arm solar `50659089516`**（旧 NVIDIA secret，17:49:50Z 派）不受换源影响：18:49:51Z success（0.883117 基线，见上）。
- **dev 上游文案改智谱（三位一体：图 `architecture_v5.png` + §3 行 1 图注 + WRITEUP L31/§10）**：lead 19:07Z 裁定**先不动 WRITEUP**（现 1995 词已满，v6 补丁待合），等 lead 定。
- **候选 v2 `agent/f-wave1-cand-v2` @ `a22bf95c8b31` 复核 PASS（19:20Z）**：非 artifacts 与 master 一致（`git diff --stat origin/master -- ':!artifacts'` 空）；`artifacts/` 与 `04fc02d` 逐字节相同（95 files / 13,984,895 B / symlinks=0）。QA 实跑：`writeup_gate` PASS、`claims_lint` rc=0、`stage1_check` 仅 G0-2 FAIL（TEMPLATE 预期）、G0-5 ok（95 files 13.3 MiB）、R5-3 ok；FINAL 模拟（SHA=a22bf95…71f6）→ `writeup_gate` PASS [FINAL]、`stage1_check` **PASS (0 FAIL)**。**manifest 未对齐终版 submission.yaml**：`harness.model_api=google-cloud/gemma-4-26b`、`tree 0b139397284c6711`、`commit 9d3af53` vs `submission.yaml model_api: google-cloud/gemini-4-neon` → 旧 gemma 线，**仅预演不可送审**。
- **PR #71 补审 PASS（`075d5f5`）**：`ple-kit.yml` L216 / `probe-nvidia.yml` L41 `contains(inputs.upstream_url|inputs.url, 'nvidia') && secrets.NVIDIA_KEY || secrets.LOCAL_MODEL_KEY`；输入名 `upstream_url`（ple-kit，带 /v1 基址）/`url`（probe，完整端点）✓；`NVIDIA_KEY` secret 存在（19:07:09Z 建）✓；`UPSTREAM_KEY` 作用域覆盖 smoke + litellm 启动 ✓；文案仍写 LOCAL_MODEL_KEY（小瑕疵）。**但两臂未落地**：19:15Z `git ls-remote` 仍 `5d8bc1c` / `036bb93`（旧 `UPSTREAM_KEY: secrets.LOCAL_MODEL_KEY`），git 里查无 `8922036`/`ca03f1f` → 已发 `[纠错 · 对象 lead]` #4 7892883712。
- **on-arm shoring `50667660255` failure（19:12Z）根因**：`upstream_url` 误传 probe 口径 `https://integrate.api.nvidia.com/v1/chat/completions` → ple-kit step 11 快失败 `curl $UPSTREAM_URL/models` = `.../chat/completions/models` **HTTP 404** → exit 1（job `156344337318`）；ple-kit `upstream_url` 要基址 `https://integrate.api.nvidia.com/v1`（workflow 描述原文）。eval 未开始 → 模型名义 $0，耗 runner ~3 min。叠加「旧臂 key 行 = 智谱 key」→ 即便 URL 改对仍 401；须先推两臂 dual-key 再重派。
- **zhipu canary `50664203039` 终局判读（QA 20:01Z）**：`agent/ablation-on-v1@5d8bc1c`，task `data-hall-device-takeoff`，18:37:08Z 派→18:41:56Z trial start→**19:56:24Z 结束（72.5 min，4352 s）**，run success；artifacts s0 `17385315095`（91,011 B）+ logs `17384459153`（197,730 B）；accept_run v1.4.1 `--expect-tasks 1 --head 5d8bc1c --repo …`：commit `5d8bc1c37394` dirty=False tree `a38467124d52e396` files=83 == git；results `score 0.086957 complete=True unmeasured=[]` → **verdict INVALID**（reasons: `audit failed to parse/call`）。
  - **读数**：reward **0.086957**（paper_score：p=5/23、h=3/14、G=0、A=0、O'=1.0；metrics combined_score 0.018904）；193 步；prompt 2,780,718 / cached 2,044,878（73.5%）/ completion 104,979 → 名义 **$9.92**；`done after 191 request(s)`；**429 0/191 = 0.0%**（client-visible）；aux n=1 retries=0 reasoning=4034 effort=on（ledger 调用 1 次成功）。
  - **v4 行齐全性**（`agent/lex-ple-harness.txt` 288 行）：L3 `v4 aux: model=gemini-4-neon finish=stop len=6670 completion=5688 reasoning=4034 effort=on retries=0`；L6 `v4 ledger: n=12 source=llm notes=['ledger_unverified:2'…':5']`；L241 `v4 hc: budget convergence deferred (prompt tokens 2532374 >= 2500000; waiting for first v4 audit call, audit_calls=0)`；L244 `v4 direct answers: ok`；**L251 `v4 audit: call failed ()`**；L252 `v4 audit: skipped (no parsable reply)`；L258 `M6 contract: files=['takeoff.csv','locations.csv','bom.csv','register.csv','basis.md'] archive=submission.zip defects=0`；L259 M4 `rows=None…defects=0`；L261 M5 truth defects=0；L262 M3 conflict items=[] defects=0；L263 `v4 hc: PASS (round 0/2)` → **audit 轮缺（audit_rounds=[]），无 convergence、memo=None（zip 交付无 memo）**。
  - **audit 失败根因（代码定位 `serve.py@5d8bc1c`）**：`run_audit` → `aux_complete` L5230 `asyncio.wait_for(cli.chat.completions.create(...), remaining)`，`remaining` 来自 `AUDIT_BUDGET_SEC=180`（serve.py L189）；`wait_for` 超时抛 `asyncio.TimeoutError()`（无 args → `str(exc)==""`），`aux_complete` L5289 `if time.monotonic() + wait >= deadline: raise` 复抛 → L5632 日志 `call failed ()` 正好空串。→ **判为 audit 调用 180 s 预算内未回（首次尝试即耗尽预算，无重试日志）**；不是 429 直击（agent log 0 条）、不是解析失败（未到 parse）。
  - **glm-4.7-flash 单 job 稳定性判读**：**能跑完**——191 请求 client-visible 429=0、ledger/DA/hc 各层正常、193 步 72.5 min 完赛不崩；**但慢**（~22.8 s/请求，vs on-arm solar NVIDIA 20.7 s/请求；单题 74.5 min）；**且 audit 180 s 超时是新失败模式**（NVIDIA 线 audit r0 都在预算内回）。建议：`AUDIT_BUDGET_SEC` 调大（如 300–600 s）或 audit 失败不直接判死（重试一次）——待 lead/worker 定。
- **on-arm shoring `50668738350`**（19:19:35Z 派，head `8922036`，NVIDIA qwen）：step 11 19:22:26→19:22:37Z 11 s 过 smoke → step 12 `Run` 19:22:37Z 起 → 20:03Z 仍 in_progress。
  - **与 assist 20:00Z 楼数字独立复核一致 ✓**：reward 0.086957、193 步、prompt 2,780,718 / cached 2,044,878 / completion 104,979、$9.92、191 requests、429 0/191、p=5/23 h=3/14 G=0 A=0 O'=1.0、combined 0.018904。QA 补：audit 失败 = **180 s 超时（代码级定位，见上）**，非格式 400。另：`data-hall-device-takeoff` 交付物是 `submission.zip`（无 memo）→ 此题型在 v1.4.1 下即使 audit 成功也至多 VALID-C（memo=None）？——待查 accept_run 对 zip-only 交付的 memo 要求（若确实要求 memo，应记 Q-012 口径）。
