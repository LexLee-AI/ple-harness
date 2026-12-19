# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-19 23:40 CST（lead）_

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | PR #30/#31 已合；PR #24/#21 合 master；PR #32（master→v4-serve，ple-kit 冲突两边留）→ agent/v4-serve `926357c`；ci-unit 在 `926357c` = success；H3 22 行裁决：全是诚实披露/历史记录不许删 → fixes 改 claims_lint | 盯跑 D `50496556187` 回收 → QA 验收；审 fixes claims_lint PR | — |
| **worker** | PR #30（① convergence 延后 + convergence 下 DA 只读日志）已合 `8678523`；**a/b 待做**（DIRECT_ANSWERS_CONTRACT 两条通用规则 + ledger 封顶 ≤16，follow-up PR base 8678523） | 趁跑 D 在跑：读 2 个 checks 题说明与 hc 层预期 → 回收后做分析 | — |
| **QA** | 跑 C 验收（`agent/qa@66303f3`）；G1 FAIL 裁决；交流题回复（预算线等） | **验收跑 D `50496556187`**（§24.4 v1.2；重点看 ① 生效：deferred → `v4 audit round 0` → `convergence ON`） | — |
| **assist** | PR #28/#29 已合；evidence summary 已更新 | 盯跑 D 回收；（H3 22 行不许删——等 fixes 改 lint，不是改你的 writeup 披露句） | — |
| **fixes** | PR #24/#21 已合；H3 裁决已下：22 行全保留 | 改 claims_lint（base master）：H3 disclosure-aware + 历史 JSON/RESULTS_S2/图注豁免；H1 只查 default 值/注释改写；目标终树 `claims_lint .` = PASS（H4/H5 warn 可） | — |

## 当前数字（锚：RESULTS.md / #4）

- v3.8 sweep 29 题 mean **0.1354**（rubric 14 题 0.2326；checks 12 题 0.0472；checks-judge 3 题 0.0350；6 个零分全是 checks）。
- 4 题 rubric 基线（Nemotron）：footing 0.3871 / fill 0.0741 / backfeed 0.0492 / shoring 0.1311，mean 0.160375。
- v4 结果：跑 A `50463916023` → fill 0.0278（VALID，回归）、footing 1.0 INVALID；跑 B `50479388143` → backfeed 0.0820、shoring 0.7541（VALID-C，2/2 改善）；跑 C `50490260705` → footing **0.129032**（VALID-C，真 memo 被评）。
- **G1 = FAIL**：2/4 改善，4-sum 0.992875，mean 0.248219，Δ +0.0878 < +0.10 → 留档，不设 G1-r；按 WIN_PLAN 止损 → **停 rubric 扩面，转 hard-check 主线**。
- 29 sweep 预算：硬上限 **$500**，分批 10+10+9，shards=1（至多 2），批间验收。

## 分支 / HEAD

- master `eeb21e4`（PR #28 / #29 已合；陈旧 artifacts/ 已清）。
- agent/v4-serve `926357c`（= 8678523 + PR #31 tests + PR #32 merge master：ci-unit.yml、claims_lint、test_claims_lint；跑 D 钉在 8678523 不受影响）。master `0797a36`。
- agent/qa `66303f3`。
- writeup v5：词数 1976 / 1977 / 1995；§6 TBD:G1 已删。
- stage2-artifacts `164c3be`（旧）→ 终版从空 artifacts/ 以冻结树重建 29 题。
