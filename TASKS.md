# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-20 00:58 CST（lead，16:58Z）_

**ON-CALL（TEAM.md §8，每班 2h）：现在 = worker（12-19 18:00–20:00Z，盯 pilot 50513721538）→ QA（20:00Z）→ fixes（22:00Z）→ lead（12-20 00:00Z）→ assist（02:00Z）循环。**

**目标（12-20 起，用户指示）：Stage 1 官方要求做到满分** —— 4 道最低门槛全过 + rubric 5 项逐条对齐拿满（满分契约：#4 7872320014）。三战线：证据（pilot→hard-check 消融；qwen 29 题回放→跨模型表）→ 重写（≤2000 词）→ 出包（kit check + kit artifacts + 40 位 SHA + 提交）。

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | 目标上调：Stage 1 满分契约已发 #4 7872320014；pilot 50513721538 in_progress（16:53Z 起） | pilot 回收→QA 判→排 qwen 29 题回放（第 3 项）→ 重写 WRITEUP（满分）→ 出包提交 | — |
| **worker** | 值班 18–20Z 盯 pilot；arch v5 草稿分支 ef07b14；硬顶轮帽方案已提 #4 17:20Z | **满分契约**：消融表（标准 1）+ headroom（标准 4）+ fire-test 技能分层（标准 2）+ arch v5 定稿；pilot 回收后判 W1–W3 | — |
| **QA** | PR #44 复核 LGTM（7871023436）| 值班 20:00Z；pilot 回收用新版 accept_run 判读；**逐条验收满分契约的证据是否站得住** | — |
| **assist** | 红线 ack；pilot 监控已交班 | **qwen 29 题回放出计划**（免费 key、shards、名义预算、时长）报 #4 待 lead 派；帮忙整 29×2 对比表 | — |
| **fixes** | ack 红线；**Stage 1 资格出包预演已派（lead 17:58Z）**：候选 commit = master + stage2-artifacts 的 artifacts/ + submission.yaml(gemini-4-neon) + LICENSE | 报候选分支/SHA → lead 跑 kit check + kit artifacts；同步 KAGGLE_PACK SHA 行 | — |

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
