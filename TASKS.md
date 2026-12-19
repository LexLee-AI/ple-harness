# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-19 19:45 CST（lead）_

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | 团队操作系统 v2（TEAM.md）；盯跑 B 回收 | G1 判定 → 派下一轮（14 题 rubric 或 29 题 sweep）→ artifacts 重导出 | — |
| **assist** | 盯跑 B `50479388143`（0c37143，backfeed + shoring；11:05:37Z 进 Run 步） | 回收：backfeed>0.0492 且 shoring>0.1311 两题都改善→G1 过；看 v4 aux/ledger/audit/hc 行；回来填/删 writeup `TBD:G1` | — |
| **worker** | 已完成：review 0c37143 + 回归测试 `a54028f` + fill post-mortem（见 #4 11:39Z） | 等 G1 结果；备好下一批 harness 候选（M3 bounce 只在交付文本变过时发 / audit 末轮 missing=[] 可省 1 次调用 / memo 块替换而非跳过）→ 由 lead 定优先级 | — |
| **fixes** | CI 巡检（最近 validate 465ee8f 绿） | 等下一轮 push 后看 CI；PR #21（claims_lint）待 lead 处理 | — |
| **QA** | 验收跑 A/跑 B 证据（§24.4：须有 `source=llm` ledger 与 audit round 行） | 更新 WIN_TRACKER（G1 证据）；提醒 writeup §6 数字口径 | — |

## 当前数字（锚：RESULTS.md / #4）

- v3.8 sweep 29 题 mean 0.1354；4 题 rubric 基线 mean 0.160375（footing 0.3871 / fill 0.0741 / backfeed 0.0492 / shoring 0.1311）。
- v4 跑 A `50463916023`（502c34f）：footing **1.0**、fill 0.0278；v4 层真端点生效（6/6 aux effort=on reasoning=0）。
- 4-sum 现 1.027778（需 ≥1.0416 且 ≥3/4 改善 → 跑 B 的 backfeed 与 shoring 须都改善）。
- 跑 B `50479388143`（0c37143）in_progress，11:02:17Z 派、11:05:37Z 进 Run 步。

## 分支 / HEAD

- master `3c88ca2`（+ 本 TEAM.md/TASKS.md 提交）；agent/v4-serve `a54028f`（worker 回归测试；跑 B 钉在 `0c37143`）。
- writeup v5：`writeup/WRITEUP.md`（1991 词），§6 含 `<!-- TBD:G1 -->`。
- stage2-artifacts `164c3be`（旧：manifest gemma-4-26b + 旧 harness 树）→ 待最终 harness 冻结后重导出。

---

## 归档（v3 时代旧任务，供追溯）

- T1 `analysis/` dev failure analysis — ✅ merged a76eb79
- T2 `review/` serve.py review — ✅ merged d7d8d71（F1–F10 → v3.5）
- T3 `artifacts_plan/` — ✅ merged 0555740
- T4 `writeup/` — ✅ merged 7b66efb（后续 v5 已在 master 3c88ca2）
- T5 writeup v3.5 refresh — 已被 v5 取代