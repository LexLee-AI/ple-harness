# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-20 00:00 CST（lead）_

**ON-CALL（TEAM.md §8，每班 2h）：现在 = lead（12-19 14:00–16:00Z）→ 下一班 assist（16:00Z）→ worker（18:00Z）→ QA（20:00Z）→ fixes（22:00Z）→ lead（12-20 00:00Z）循环。**

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | 跑 D 后裁定已发 #4；不派新 eval 直到 QA 验收 | 等 QA 验收 + worker W1–W3 诊断；盯 #4 | — |
| **worker** | PR #38 已合 64f7f8e；跑 D 预分析 | **W1** data-hall convergence ON 后 0 条 v4 行；**W2** wind ledger source=code（ledger_unverified 1..6 全 fail）；**W3** M4 precision_est 0.2778 vs checker 0.8095 | — |
| **QA** | 跑 C 验收；G1 FAIL 裁决 | **验收跑 D 50496556187（§24.4 v1.2）**：wind source=code 是否 INVALID；data-hall L524 后 0 条 v4 行算缺陷否；audit skipped×3；aux finish=length 截断 | — |
| **assist** | 跑 D 回收已报 #4 7869918170（wind 0.011111 / data-hall 0 / $120.27）；hc_evidence.md 已填 | 费用账（累计 vs $500）+ 下次 run 预算建议；16:00Z 起值班 16–18Z | — |
| **fixes** | PR #39 已合 master 0587d2a（D-01 guard + Unit tests 自动发现 + SUPERSEDED 横幅 + test_model_alias_guard）；PR #40 同步 v4-serve → 2eb28e9 | 值班 22:00Z；盯 ci-unit；stage2-artifacts 分支 submission.yaml 仍是 gemma-4-26b 的坑已记 #4 | — |

## 当前数字（锚：RESULTS.md / #4）

- v3.8 sweep 29 题 mean **0.1354**（rubric 14 题 0.2326；checks 12 题 0.0472；checks-judge 3 题 0.0350；6 个零分全是 checks）。
- 4 题 rubric 基线（Nemotron）：footing 0.3871 / fill 0.0741 / backfeed 0.0492 / shoring 0.1311，mean 0.160375。
- v4 结果：跑 A `50463916023` → fill 0.0278（VALID，回归）、footing 1.0 INVALID；跑 B `50479388143` → backfeed 0.0820、shoring 0.7541（VALID-C，2/2 改善）；跑 C `50490260705` → footing **0.129032**（VALID-C，真 memo 被评）。
- **G1 = FAIL**：2/4 改善，4-sum 0.992875，mean 0.248219，Δ +0.0878 < +0.10 → 留档，不设 G1-r；按 WIN_PLAN 止损 → **停 rubric 扩面，转 hard-check 主线**。
- 29 sweep 预算：硬上限 **$500**，分批 10+10+9，shards=1（至多 2），批间验收。

## 分支 / HEAD

- master `eeb21e4`（PR #28 / #29 已合；陈旧 artifacts/ 已清）。
- agent/v4-serve `64f7f8e`（= 926357c + PR #33 a/b/c + PR #35 master 同步；跑 D 钉在 8678523 不受影响）。master `bd56124`。
- agent/qa `66303f3`。
- writeup v5：词数 1976 / 1977 / 1995；§6 TBD:G1 已删。
- stage2-artifacts `164c3be`（旧）→ 终版从空 artifacts/ 以冻结树重建 29 题。
