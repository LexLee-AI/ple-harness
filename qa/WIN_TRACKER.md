# 夺冠线 G5 — QA 预注册目标（「遥遥领先于同行，稳定拿到一等奖」的量化定义）

- 编制：QA 会话 `38461066311196674`；时间 2026-12-19 07:40Z（master `d18c9e3`）
- 性质：**预注册目标**（不改阈值作弊；每次更新只加事实）。口径依赖 `qa/STAGE2_QA_CHECKLIST.md` §24（D-01 后：声明模型 `google-cloud/gemini-4-neon`；证据有效性前置判据 §24.4）与 `qa/STAGE2_COST_LEDGER.md`。

## 0. 一句话

**现在的状态离一等奖很远：dev v3.8 的 mean 0.1354 还低于 Stage 2 的 0.138 资格线；G4 的 0.35 也只是过程闸，不足以「遥遥领先」。**
夺冠线（G5）= **dev 29 题（nemotron 口径）mean ≥ 0.50**，且 **G3 / G4 / 终版 三次 29 题干净 sweep 都 ≥0.50、worst ≥0.45、σ ≤0.03**，**mean cost/task ≤ $15**（flat list），zeros = 0。

## 1. 为什么是 0.50，不是 0.35（外部标尺）

| 事实 | 数字 | 来源 |
|---|---|---|
| Stage 2 资格线 | mean **≥ 0.138** 进 performance-cost Pareto frontier；奖给 frontier 上 mean 最高 top 3（$250k / $100k / $50k） | WIN_PLAN §0 |
| 评审规模 | 3 次 × 56 hidden = **168 task runs**，用声明的 `model_api` | WIN_PLAN §0 |
| 外部标尺（hidden-56，native harness） | `gemini-4-neon` **0.507±0.003（#1）**；claude-opus-5-5 0.483；gemini-4-carbon 0.468；gemini-4-argon 0.406；gemini-4-hydrogen 0.401；gemini-3.8-flash 0.275 | ple-bench.com（读于 12-18） |
| 自家 dev baseline（v3.8，nemotron worker+judge，29/29） | mean **0.1354**；rubric(14) 0.2326；checks(12) 0.0472；checks-judge(3) 0.0350；zeros 6 | RESULTS_S2.md |
| 模型换强的实测倍数 | v3.8 4 题：nemotron **0.160** → qwen4-35b **0.416**（×2.6） | V4_PLAN.md |
| 自家成本 baseline | mean **$21.79/task**（flat list $3/$15）；6 个零分题 = **45.2%** 总成本 | STAGE2_COST_LEDGER.md |

- **为什么不能以 G4=0.35 为满足**：强队用 `gemini-4-neon` 时**光模型就有 0.4–0.5 级**（native harness 0.507）。我们的 dev 是更弱的 nemotron 评的——dev 0.35 换算到 neon 未必能压过 0.507 档。
- **为什么拿 nemotron dev 口径当夺冠线**：Stage 2 用 neon 评卷，我们本地没有 neon key、量不了；只能用「更弱模型下也 0.50」去换「强模型下大概率 0.55+」的把握（qwen 重放 ×2.6 是唯一实测倍数证据）。
- 这 0.50 是**内部代理线**，不是对 hidden 56 的预测；它只用来判「我们有没有资格说自己准备好了」。

## 2. 目标表（G5 夺冠线）

| 指标 | v3.8 | G3（过程） | G4（过程） | **G5 夺冠线** |
|---|---:|---:|---:|---:|
| overall mean（dev 29，nemotron） | 0.1354 | ≥0.30 | ≥0.35 | **≥0.50**（三 sweep worst ≥0.45，σ ≤0.03） |
| rubric mean（14 题） | 0.2326 | — | — | **≥0.60** |
| checks mean（12 题） | 0.0472 | ≥0.15 | — | **≥0.45** |
| checks-judge mean（3 题） | 0.0350 | ≥0.10 | — | **≥0.30** |
| zeros | 6 | ≤1 | — | **0** |
| 最弱 domain | structural 0.0535 | — | — | **每个 domain ≥0.35**（mechanical 0.2054 / electrical 0.1484 / civil 0.1045 / structural 0.0535） |
| mean cost/task（flat list） | $21.79 | — | — | **≤$15.00** |
| reward/$ | 0.0062 | — | — | **≥0.033**（5.4× baseline） |
| zero-reward 成本占比 | 45.2% | — | — | **≤10%** |
| 重复性 | — | — | — | G3 / G4 / 终版 3 次 29 题 sweep：**全部 ≥0.50、worst ≥0.45、σ ≤0.03** |

**分数账（29 题总分，证明组合可达）**
- baseline：(14×0.2326 + 12×0.0472 + 3×0.0350)/29 = 3.928/29 = **0.1354**
- G5 组合 A：(14×0.60 + 12×0.45 + 3×0.30)/29 = 14.70/29 = **0.5069**
- G5 组合 B：(14×0.65 + 12×0.40 + 3×0.25)/29 = 14.65/29 = **0.5052**
- 达标下限（0.45 一条线）：(14×0.55 + 12×0.40 + 3×0.30)/29 = 13.40/29 = **0.4621**
- 分块贡献（baseline→G5 组合 A，+10.77 分）：**rubric +5.14 分（48%）**、**checks +4.83 分（45%）**、checks-judge +0.79 分（7%）。
- 结论：**两条腿都必须到**。只做 rubric 层（按 G2 0.45）最高到 (14×0.45+12×0.0472+3×0.035)/29 = **0.2404**，离 0.50 差一半。

## 3. 「稳定」的可执行定义（稳定性协议 S1–S5）

官方是 3 次 × 56 hidden；方差来自三类：① 单题 0 分（最伤）；② 基础设施（429 / 超时 / 崩溃）；③ LLM judge 抖动。QA 每条都要证据：

- **S1 干净 sweep**：`STAGE2_QA_CHECKLIST.md` §24.4 全过 —— 429 行 = 0；v4 层每题真跑（`ledger source=llm`、`DA ok`、`memo inserted`、`audit round PASS|FAIL`，无 skipped/parse fail）；manifest tree 一致、dirty=false；题集 = 29。
- **S2 重复性**：G3、G4、终版 **三次 29 题 sweep**（同一 tree、同一配置）**全部 ≥0.50**；worst ≥0.45；σ(mean) ≤0.03；每次 zeros = 0。
- **S3 零容忍项**：29/29 usable；无超时；**无单题 steps >150 或 prompt >15M**（长尾风险）；无 `ledger_fallback` / `v4 audit: skipped`。
- **S4 终版**：12/30 code freeze；之后 fresh 29 题 sweep 用 `model_alias=gemini-4-neon` 导出 artifacts；`kit validate` / `kit artifacts` 29/29 / `verify_artifacts.py --expect-tasks 29` 全绿；**1/2 前完成 Kaggle 提交**（留 3 天 buffer）。
- **S5 回滚线**：12/22 前 D-01 有工程硬伤 → 回 `gemma-4-26b`。按 hidden 榜（gemma 档 ≈0.1 级 vs neon 0.507），**回滚≈放弃一等奖**——除非 12/22 前 neon + 我们 harness 出现不可修的硬伤。

## 4. 当前阻断项（按 ROI 排序；2026-12-19 07:40Z）

| # | 阻断项 | 证据 | 修法 / 所有者 |
|---|---|---|---|
| 1 | **G1 复跑（今晚）**：v4 4 题配对全 INVALID | 4 题：footing 0.177419 / fill 0.037037 / backfeed 0.147541 / shoring 0.057377；mean 0.1048 vs baseline 0.1604（Δ −0.0556，改善 1/4）；4 题全部 429 31–62 行 + `ledger_fallback`/empty + audit 0/4 成功 | 并发 1–2（shards=1 / 2 题 run）；PR #17（`d18c9e3`）litellm `num_retries` 3→6；复跑后先过 §24.4 再按 G1 判 |
| 2 | **v4 ledger 抽取失效** | 4 题：3 题 `source=code notes=['ledger_fallback']`（n=1–3）、1 题 empty → M1 的 LLM 抽取在 429/长指令下几乎不进 | worker：parse 0 条要重试（当前直接 fallback）；抽不到条目的题不要静默 inert |
| 3 | **v4 audit 解析失败** | 4 题 audit 成功 **0/4**（2× `reply was not a JSON object`、1× 429、1× skipped） | worker：audit 解析/重试/长度；`ledger is None` 时直接 skip（别白烧一次 audit，966af62 serve.py L3306–3334） |
| 4 | **hard-check 层 M3–M7**（占 G5 分数 45%） | checks 0.0472、checks-judge 0.0350、zeros 6（全都是 hard 题） | worker（12/24 检查点；只保 M4+M5+M6 也得做）；G2 的两题消融（wind-diaphragm-shear、data-hall-mep-routing） |
| 5 | **合规 C3/C4**：29 题 artifacts 须以 `model_alias=gemini-4-neon` 重跑 | 现 `stage2-artifacts@164c3be` manifest 仍是 `google-cloud/gemma-4-26b` → `verify_artifacts.py --expect-tasks 29` B 项预期 FAIL | fixes/lead；终版重跑 + 合并时逐题核 `tasks[t].tree == harness.tree`（50446891987 artifacts 已混进旧 footing 0.0，tree `0b21cbf0…`） |
| 6 | **writeup 过期** | 仍写 declared `gemma-4-26b`；`writeup/make_figures.py:108` 仍含 SiliconFlow 字样（门禁 G8 命中） | assist：writeup v4/v5（neon、v4 数字、披露、SHA、词数 ≤1950） |
| 7 | **成本** | $21.79/task，45.2% 花在 6 个零分题 | M7 预算闸；G5 线 ≤$15/task、zero 成本占比 ≤10% |

## 5. 不能写的口径（防「遥遥领先」变成吹牛）

1. 不拿 INVALID 的 v4 数字说「v4 有效」或「v4 不行」——4 题是「未测得」。
2. 不拿 `verify_artifacts` B 项当模型身份证据（§20.5）；模型身份靠 writeup 披露。
3. 成本只报 flat list 口径 + 原始 tokens；cached 折价只能写敏感性。
4. 在 G5 未达成前，对外（writeup / 评论）不写「已具备夺冠水平」；只写事实数字。
5. 0.50 是 dev 代理线，不是 hidden 56 的预测值。

## 6. QA 的跟进（每次 sweep 回收后更新本文件 §2 的实际列）

1. 每批 run 回收：`python3 qa/cost_account.py <artifacts_dir> --expect-tasks 29` 记账。
2. 过 §24.4 有效性 → 按 grading 分组算 mean → 更新 §2。
3. 12/30 封板 + 终验 runbook 全绿 → 出最终 GO/NO-GO。