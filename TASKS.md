# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-20 00:58 CST（lead，16:58Z）_

**ON-CALL（TEAM.md §8，每班 2h）：现在 = worker（12-19 18:00–20:00Z，盯 pilot 50513721538）→ QA（20:00Z）→ fixes（22:00Z）→ lead（12-20 00:00Z）→ assist（02:00Z）循环。**

**目标（12-20 用户裁定）：一等奖 $250,000** —— Stage 2 隐藏 56 题 ×3 次 = 168 run 的 mean 均分第一且留在 performance–cost Pareto 前沿（均分 ≥0.138 才有资格）。**Stage 1 官方满分只是地板（入场券）**，契约见 #4 7872320014 / 目标重述见 #4 新楼。

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | PR #48（writeup_gate）已合 → master `2a32d3b`；G0-2 裁定：送审 commit = C = master tip，KAGGLE_PACK 留 TEMPLATE，SHA 只贴 Kaggle 文本框；pilot shard1 撞盘 → 5 题拆 3 run 重派（50524217392 wind / 50524227707 solar+seismic / 50524237675 device-takeoff+division-26） | 等 shard0 与 3 重派 run 回收 → QA 判 → hard-check 消融；推进满分契约（qwen 29 题回放、重写、出包） | — |
| **worker** | 已完成 04–06Z 值班并交班 QA（#4 7881158786）；PR #49/#50/#46/#51/#52 均已合；zip contract/ledger/硬顶轮帽交付；**交账完成: 7881729652** | 新 tip 上 zip 三题+shoring rerun 验证；Q1 `50578229094` kit(1) failure 待当班排查；Stage1 草稿待 QA 复算 | — |
| **QA** | PR #44 复核 LGTM（7871023436）| 值班 20:00Z；pilot 回收用新版 accept_run 判读；**逐条验收满分契约的证据是否站得住** | — |
| **assist** | qwen 回放 6/29 题已收（Q1 50578229094 4 题 + Q1B 50588396248 2 题：solar **1.000000**、pre-app **0.794872**、fill 0.611111、shoring 0.368852、footing 0.306452、fire-solve 0.348837；均值 0.5717 vs nem v3.8 0.3624）；PREAPP 回收 + accept_run 截断名 bug → QA v1.4.1；compare29_partial.md；**交账完成: 7881817851**（补账 7882046373 / 7882314942 / 7882402979） | 盯 Q2（50594459090，14f6ebb）→ 回收判读入 compare29；Q3–Q5（14f6ebb，每 job ≤2 题）；29×2 全表 + 「跨模型共有收益 vs 单模型有效」；建议 nemotron 14f6ebb 复测 fire-solve/footing/solar/fill/shoring | — |
| **fixes** | PR #48（writeup_gate，已合）+ PR #45（已合）+ PR #49 review must-fix（已修已合）；出包预演候选 `agent/stage1-candidate@4367011`（旧 gemma 血统机械预演，仅过门槛演示）；**交账完成: 7881792183** | 终版树（重写 WRITEUP + 新 artifacts）到位 → 候选 C + 三件套（writeup_gate/stage1_check/kit）；G0-2 按裁定：KAGGLE_PACK 留 TEMPLATE、SHA 只贴 Kaggle、不做 C'；08:00Z fixes on-call | — |

## 当前数字（锚：RESULTS.md / #4）

- v3.8 sweep 29 题 mean **0.1354**（rubric 14 题 0.2326；checks 12 题 0.0472；checks-judge 3 题 0.0350；6 个零分全是 checks）。
- 4 题 rubric 基线（Nemotron）：footing 0.3871 / fill 0.0741 / backfeed 0.0492 / shoring 0.1311，mean 0.160375。
- v4 结果：跑 A `50463916023` → fill 0.0278（VALID，回归）、footing 1.0 INVALID；跑 B `50479388143` → backfeed 0.0820、shoring 0.7541（VALID-C，2/2 改善）；跑 C `50490260705` → footing **0.129032**（VALID-C，真 memo 被评）。
- **G1 = FAIL**：2/4 改善，4-sum 0.992875，mean 0.248219，Δ +0.0878 < +0.10 → 留档，不设 G1-r；按 WIN_PLAN 止损 → **停 rubric 扩面，转 hard-check 主线**。
- 29 sweep 预算：硬上限 **$500**，分批 10+10+9，shards=1（至多 2），批间验收。

## 分支 / HEAD

- master `eeb21e4`（PR #28 / #29 已合；陈旧 artifacts/ 已清）。
- agent/v4-serve **`8a15c74`**（= 9770d91 + PR #44 硬顶→convergence；**pilot 50513721538 钉在此**）。
- agent/qa `66303f3`。
- writeup v5：词数 1976 / 1977 / 1995；§6 TBD:G1 已删。
- stage2-artifacts `164c3be`（旧）→ 终版从空 artifacts/ 以冻结树重建 29 题。
