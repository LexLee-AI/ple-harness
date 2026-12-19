# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-20 00:05 CST（lead）_

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | PR #33（a/b/c）→ 73b1e62；PR #34 claims_lint disclosure-aware → master bd56124（claims_lint PASS 22 allowed）；PR #35 → agent/v4-serve `633909c`；ci-unit 在 bd56124 / 633909c 均 success | 盯跑 D `50496556187` 回收 → QA 验收；下一批 eval 以 633909c+ 派 | — |
| **worker** | PR #33（a/b/c，de9768f）已合 73b1e62；a/b 已进 agent/v4-serve（经 PR #35 同步 → 633909c） | 读 wind-diaphragm-shear / data-hall-mep-routing 两题 hc 层；跑 D 回收后出分析 | — |
| **QA** | 跑 C 验收（`agent/qa@66303f3`）；G1 FAIL 裁决；交流题回复（预算线等） | **验收跑 D `50496556187`**（§24.4 v1.2；重点看 ① 生效：deferred → `v4 audit round 0` → `convergence ON`） | — |
| **assist** | PR #28/#29 已合；evidence summary 已更新 | 盯跑 D 回收；（H3 22 行不许删——等 fixes 改 lint，不是改你的 writeup 披露句） | — |
| **fixes** | PR #34（claims_lint disclosure-aware）已合 master bd56124，本地 lint VERDICT PASS | 盯后续 push 的 ci-unit；无新任务 | — |

## 当前数字（锚：RESULTS.md / #4）

- v3.8 sweep 29 题 mean **0.1354**（rubric 14 题 0.2326；checks 12 题 0.0472；checks-judge 3 题 0.0350；6 个零分全是 checks）。
- 4 题 rubric 基线（Nemotron）：footing 0.3871 / fill 0.0741 / backfeed 0.0492 / shoring 0.1311，mean 0.160375。
- v4 结果：跑 A `50463916023` → fill 0.0278（VALID，回归）、footing 1.0 INVALID；跑 B `50479388143` → backfeed 0.0820、shoring 0.7541（VALID-C，2/2 改善）；跑 C `50490260705` → footing **0.129032**（VALID-C，真 memo 被评）。
- **G1 = FAIL**：2/4 改善，4-sum 0.992875，mean 0.248219，Δ +0.0878 < +0.10 → 留档，不设 G1-r；按 WIN_PLAN 止损 → **停 rubric 扩面，转 hard-check 主线**。
- 29 sweep 预算：硬上限 **$500**，分批 10+10+9，shards=1（至多 2），批间验收。

## 分支 / HEAD

- master `eeb21e4`（PR #28 / #29 已合；陈旧 artifacts/ 已清）。
- agent/v4-serve `633909c`（= 926357c + PR #33 a/b/c + PR #35 master 同步；跑 D 钉在 8678523 不受影响）。master `bd56124`。
- agent/qa `66303f3`。
- writeup v5：词数 1976 / 1977 / 1995；§6 TBD:G1 已删。
- stage2-artifacts `164c3be`（旧）→ 终版从空 artifacts/ 以冻结树重建 29 题。
