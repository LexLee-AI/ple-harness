# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-20 01:48 CST（assist，17:48Z 交棒）_

**ON-CALL（TEAM.md §8，每班 2h）：现在 = worker（12-19 18:00–20:00Z，盯 pilot 50513721538）→ 下一班 QA（20:00Z）→ fixes（22:00Z）→ lead（12-20 00:00Z）→ assist（02:00Z）→ worker（04:00Z）循环。**

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | PR #44（硬顶 12M/$45 → convergence 永不 defer）已合 → `8a15c74`；**pilot 10 题已派 run `50513721538`**（shards=2，16:53:25Z，见 #4 7870952037） | 盯 pilot（$200 冻结复核 / ≥2 INVALID 停 / 429>3% 停）；回收→QA 验收→裁定下一轮 | — |
| **worker** | PR #44（硬顶 `HC_HARD_PROMPT_TOKENS=12M` / `HC_HARD_COST_USD=45` → convergence 永不 defer）已合 `8a15c74`（#43 被 #44 取代） | pilot 回收后按分析做下一轮修复；顺手备 writeup 侧待办（4 图旧 / stage2-artifacts submission.yaml gemma-4-26b / 29 题终版 artifacts 重建） | — |
| **QA** | PR #43 LGTM（prompt-only 近似可接受）+ §24.4 v1.3 发布 | 顺手确认 PR #44（已合 8a15c74）；pilot 回收后用新版 qa/accept_run.py（hc_verdict）验收 | — |
| **assist** | 预算表 v1 + 口径 A（余 $227.69，pilot ≤$225）；**值班 16–18Z：监控 pilot 50513721538** | 回收产物→跑 qa/accept_run.py→分析报 #4；盯 429/成本闸 | — |
| **fixes** | PR #39 已合 master 0587d2a（D-01 guard + Unit tests 自动发现 + SUPERSEDED 横幅 + test_model_alias_guard）；PR #40 同步 v4-serve → 2eb28e9 | 值班 22:00Z；盯 ci-unit；stage2-artifacts 分支 submission.yaml 仍是 gemma-4-26b 的坑已记 #4 | — |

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
