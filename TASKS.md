# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-19 22:42 CST（lead）_

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | 合 PR #29（assist checklist）；清 master 陈旧 artifacts（`eeb21e4`）；**G1 FAIL 后路线决定**：不设 G1-r、按预注册止损转 hard-check 主线（#4 14:40Z） | 等 worker ① PR 合入 → 派 **2 个零分 checks 题消融**（wind-diaphragm-shear、data-hall-mep-routing，tip=① 合入后的 agent/v4-serve） | — |
| **worker** | 实现 convergence ①（`audit_calls≥1 or audit_pass` + env `HC_BUDGET_DEFER_AUDIT` + 单测 7g，base `dcd4bcd`）；**footing 回归 post-mortem** | 开 PR 报 #4（next owner leader）→ 之后接 checks 题分析 | — |
| **QA** | 跑 C 验收已发（`agent/qa@66303f3`）：footing 0.129032 VALID-C；**G1 = FAIL 裁决**；交流题回复（预算线 $500、分批 10+10+9、shards=1、止损） | 等 ① 合入后验下一批 run（2 零分 checks 题）；`accept_run.py` 统计 VALID-FULL/VALID-C/INVALID | — |
| **assist** | PR #28（删 TBD:G1、词数 1976/1977/1995）+ PR #29（checklist 记跑 C VALID-C）已合；evidence summary 含跑 C 与终判 | 把路线决定（转 hard-check 主线）写进 WIN_PLAN/相关文档；等下一批 run 回收 | — |
| **fixes** | CI 巡检 | 等下一轮 push 看 CI；PR #21（claims_lint）待 lead 处理 | — |

## 当前数字（锚：RESULTS.md / #4）

- v3.8 sweep 29 题 mean **0.1354**（rubric 14 题 0.2326；checks 12 题 0.0472；checks-judge 3 题 0.0350；6 个零分全是 checks）。
- 4 题 rubric 基线（Nemotron）：footing 0.3871 / fill 0.0741 / backfeed 0.0492 / shoring 0.1311，mean 0.160375。
- v4 结果：跑 A `50463916023` → fill 0.0278（VALID，回归）、footing 1.0 INVALID；跑 B `50479388143` → backfeed 0.0820、shoring 0.7541（VALID-C，2/2 改善）；跑 C `50490260705` → footing **0.129032**（VALID-C，真 memo 被评）。
- **G1 = FAIL**：2/4 改善，4-sum 0.992875，mean 0.248219，Δ +0.0878 < +0.10 → 留档，不设 G1-r；按 WIN_PLAN 止损 → **停 rubric 扩面，转 hard-check 主线**。
- 29 sweep 预算：硬上限 **$500**，分批 10+10+9，shards=1（至多 2），批间验收。

## 分支 / HEAD

- master `eeb21e4`（PR #28 / #29 已合；陈旧 artifacts/ 已清）。
- agent/v4-serve `dcd4bcd`（PR #25 `7ce7d7e` + PR #26 `97114e6` + PR #27 `dcd4bcd`；① 的 PR 待开）。
- agent/qa `66303f3`。
- writeup v5：词数 1976 / 1977 / 1995；§6 TBD:G1 已删。
- stage2-artifacts `164c3be`（旧）→ 终版从空 artifacts/ 以冻结树重建 29 题。
