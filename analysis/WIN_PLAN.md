# 一等奖作战计划 — Win First Place ($250,000)

Status: lead decision, 2026-12-19 07:10Z. Deadline 2027-01-05 (17 days). Base: master `eedfe22`;
v4 rubric layer in flight (`agent/v4-serve` 966af62, runs 50446885016 / 50446891987).
See also: `analysis/V4_PLAN.md` (v4 mechanisms M1–M7 + pre-registered pass lines).

## 0. 一等奖怎么评（规则事实）

- Main Track $400,000: 1st **$250,000** / 2nd $100,000 / 3rd $50,000.
- Stage 2: each finalist is run **3 times × 56 hidden tasks (168 task runs)** with the
  `model_api` declared in `submission.yaml`.
- 门槛: Stage 2 mean score **≥ 0.138** to qualify for the performance-cost Pareto frontier;
  prizes go to the **top 3 systems by mean score on that frontier**.
- So 1st place = (highest mean score) **and** (not dominated on cost: no other system with
  ≥ our score at ≤ our cost). Score first; cost is the tie-breaker that creates the frontier.
- Field: 10,242 entrants / 318 teams (2026-12-19).
- 标尺 (ple-bench.com hidden 56, native harness, read 2026-12-18): gemini-4-neon 0.507±0.003 (1st)
  · claude-opus-5-5 0.483 · gemini-4-carbon 0.468 · gemini-4-argon 0.406 · gemini-4-hydrogen 0.401
  · gemini-3.8-flash 0.275. Paper: model is the primary driver (50-point spread between frontier
  models); harness is secondary but material.

## 1. 按现状拿不到一等奖的三件事（诊断）

1. **声明模型是垫底档**：`submission.yaml` 冻结 `google-cloud/gemma-4-26b`（公开 dev 5.2，
   十一赞助模型末段）。Stage 2 就是拿声明的模型考我们 → 上限 ~0.1 级；别人用 gemini-4-neon
   是 0.5 级。**必须解冻。**
2. **硬检查层几乎零分**：checks 12 题 mean 0.0472、checks-judge 3 题 0.0350、6 个零分题全是
   硬检查题。它们占 29 题的一半，dev 只拿 ~0.03–0.05 → 不修永远上不了 0.4。
3. **rubric 层 79% 的失分是「memo 没写」**：v3.8 rubric 0.2326，丢 867/1159 分里 684 分
   (79%) 是 missing statement。v4 M1+M2 在测（今天出结果）。另 ρ(reward, prompt) = −0.62：
   堆 token 买不到分，成本还会在 Pareto 上被支配。

## 2. 总路线：四个杠杆

| 杠杆 | 内容 | 目标 |
|---|---|---|
| L1 模型解冻 | `model_api` → `google-cloud/gemini-4-neon`（今天） | 隐藏榜第 1 的模型为 Stage 2 考卷 |
| L2 rubric 层 | v4 M1+M2（已实现，今天出 4 题配对结果） | rubric 0.23 → ≥ 0.45 |
| L3 硬检查层 | v4 M3–M7：conflict register / register precision-first / truth alignment / output contract validator / budget gate | checks 0.047 → ≥ 0.15；checks-judge 0.035 → ≥ 0.10；zeros 6 → ≤ 1 |
| L4 成本 | M7 预算/收敛闸；每题 prompt tokens 限额 | 平均成本 ≤ 同级对手（Pareto） |

## 3. 决定 D-01：推翻 Route A，改走路线 B（解冻模型）

- **新**：`submission.yaml` `model_api: google-cloud/gemini-4-neon`，env 65536 / 200000 / high
  （fixes 的 `fixes/stage2_changes.md` 已备好，`kit validate` 在那条分支上已验证过）。
- **理由**：hidden 榜第 1（0.507 ±0.003，最小误差）；价 $3/$15 < claude-opus-5-5 $4/$20 →
  对 opus 双维支配（分更高、价更低）；Gemini 4 跨 harness 稳（论文 Argon 40.2–43.2 across
  4 non-native harnesses vs 41.7 native）；fixes 已写 Gemini-4 代码路径（automatic cache、
  thought signatures、`reasoning_effort` high、1M ctx / 65536 out）。
- **为什么推翻 Route A**：旧裁决的前提「Stage 2 分数不来自声明模型强弱」被论文与隐藏榜
  证伪（模型是 50 分差 primary driver；0.507 的 neon vs dev 5.2 的 gemma）。声明模型就是
  Stage 2 的考卷，不能自己选最弱的一张。
- **随之必做（规则硬要求，rules.md Fair play）**：
  a) `submission.yaml` 改 `model_api` + 头注释；`kit validate` 通过；
  b) `artifacts/` 必须由 `eval/run.py` 用声明的 `model_api` 导出 → 终版 29 题 artifacts 重跑，
     `model_alias=gemini-4-neon`（上游仍是 NVIDIA 免费端点做 dev 替身，writeup 披露口径不变）；
     v4 改完本来就要重跑 29 题，不额外增加成本；
  c) writeup 改「声明模型」段落 + 新 SHA；
  d) 提交前 `tools/verify_artifacts.py --expect-tasks 29` PASS。
- **回滚线**：12/22 前若发现规则/工程硬伤 → 退回 gemma-4-26b。

## 4. 逐日时间表（每个 Gate 预注册判据）

### Phase 0 — 12/19（今天）
- [lead] PR：`submission.yaml` → gemini-4-neon（D-01 写进 PR body）→ merge。
- [assist] 回收 50446885016 / 50446891987（manifest 4 题 reward + v4 日志 + ledger state）→ **G1**。
- [worker] 开 `agent/v4-hardchecks`（基于 `agent/v4-serve` 966af62）实现 M3–M7；顺序
  M6 contract validator → M4 register precision → M5 truth alignment → M3 conflict register →
  M7 budget gate（V4_PLAN.md §2）。
- [fixes] 「换 neon 合规清单」：submission.yaml diff、kit validate 证据、writeup 改法、
  artifacts 重跑命令。
- [QA] 更新目标口径 + 成本账（list price，逐题 tokens × 单价）。

**Gate G1（今晚）**：4 题配对 ≥3/4 改善 且 Δmean ≥ +0.10（vs Nemotron 四题 0.1604）。
过 → Phase 1 双线；不过 → 停 rubric 扩面（只留不亏的 M1），全力 hard-check 层。

### Phase 1 — 12/20–12/22（v4 全量 + 硬检查层）
- 14 rubric 题 run（v4 rubric 层）→ **G2**：rubric mean ≥ 0.45。
- 2 个零分硬检查题消融（wind-diaphragm-shear、data-hall-mep-routing）：0.0 → M4+M5+M6 > 0。
- 29 题 v4 sweep（5 shards，nemotron）→ **G3**：mean ≥ 0.30、checks ≥ 0.15、
  checks-judge ≥ 0.10、zeros ≤ 1。

### Phase 2 — 12/23–12/26（迭代）
- 失败分析 → v4.1；qwen 4 题重放验模型无关性（≥ v3.8 qwen 的 0.416）；第二轮 29 题 sweep
  → **G4**：mean ≥ 0.35。

### Phase 3 — 12/27–12/31（终版 artifacts + 提交物料）
- 12/30 code freeze（之后只接受 G4 级证据的改动）。
- 终版 29 题 artifacts：`model_alias=gemini-4-neon` → stage2-artifacts → master；
- writeup v5（v4 数字、neon、新 SHA）；submission.yaml 终检；
  `kit validate` / `kit artifacts` / `verify_artifacts.py` 全绿；
- Kaggle writeup Update Submission → 刷新核验（SHA / 词数 / gallery）。

### Phase 4 — 1/1–1/5（封板）
- 只做验证复核；1/5 截止前 24h 不再动仓库。

## 5. 分工

| 角色 | 会话 | 职责 |
|---|---|---|
| lead | 38458675473057282 | D-01、PR、run 派发/回收、Gate 判定、终提交、writeup 终审 |
| assist | 38461066147510018 | 4 题回收 → 14 题 → writeup v4/v5 改写 |
| worker | 38460983693620994 | M3–M7 实现 + 单测 |
| fixes | 38461115422150402 | neon 切换合规 + Stage 2 稳定性 |
| QA | 38461066311196674 | 目标口径、成本账、合规 checklist |

## 6. 风险与止损

| 风险 | 止损 |
|---|---|
| v4 rubric 4 题不过 G1 | 不扩面，转 hard-check 主线 |
| M3–M7 到 12/24 没写完 | 只保 M4+M5+M6（最高 ROI），M3/M7 降级为 prompt 段 |
| Actions 队列 / NVIDIA 限速 | 2 题/run、shards=2，避开高峰 |
| 模型切换出工程问题 | 12/22 前可回滚 gemma-4-26b |
| 成本被支配 | M7 限额；终版 sweep 记录 mean prompt tokens/task |