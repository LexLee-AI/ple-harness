# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-19 20:45 CST（lead）_

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | 合 PR #26 → `97114e6`（P0 gate 修复进 agent/v4-serve） | 等跑 B（50479388143）回收（12:41Z 仍在 Run 步，1h39m）→ **回收后立即派跑 C：`--ref agent/v4-serve`（97114e6）单测 footing-settlement-verification**（不与 B 并发，避免共享 NVIDIA key 把 B 的 429 残余顶过 §24.4 v1.1 的 5% 线）→ 合 G1 证据 | — |
| **assist** | 盯跑 B `50479388143`（0c37143，backfeed + shoring；11:05:37Z 进 Run 步，12:20Z 仍 in_progress） | 回收：backfeed>0.0492 且 shoring>0.1311 两题都改善 → 才可能 G1；看 v4 aux/ledger/audit/hc 行；**G1 口径已改：footing 1.0 INVALID，要过须复测 footing(修后)** | — |
| **worker** | PR #25 已合 `7ce7d7e`；**PR #26（P0 gate 修复：裸名解析认 output/ + fallback 对 .docx 用 `<stem>.md` 不写同名桩 + 不覆盖非空文件）已合 → agent/v4-serve `97114e6`**（lead 复跑 3 套 v4 单测 rc=0） | 待命：跑 C（97114e6 复测 footing）回收后如再有缺陷按 QA 裁决接活 | — |
| **fixes** | CI 巡检（最近 validate 465ee8f 绿） | 等下一轮 push 后看 CI；PR #21（claims_lint）待 lead 处理 | — |
| **QA** | 12:15Z 验收跑 A 已发 #4（`agent/qa@02b2197`）：工程 PASS；fill VALID 但回归；**footing INVALID**（v4 未跑 + 1.0 评的是 3,657B fallback 桩不是 42k memo + 3 次 GRADER_FAILED）→ **G1 = 未测得** | 等跑 B 回收后按 §24.4 v1.1 验收（429 残余 ≤5% 且 aux retries=0 才 VALID） | — |

## 当前数字（锚：RESULTS.md / #4）

- v3.8 sweep 29 题 mean 0.1354；4 题 rubric 基线 mean 0.160375（footing 0.3871 / fill 0.0741 / backfeed 0.0492 / shoring 0.1311）。
- v4 跑 A `50463916023`（502c34f）：footing **1.0**、fill 0.0278；v4 层真端点生效（6/6 aux effort=on reasoning=0）。
- 4-sum 现 1.027778（需 ≥1.0416 且 ≥3/4 改善 → 跑 B 的 backfeed 与 shoring 须都改善）。
- 跑 B `50479388143`（0c37143）in_progress，11:02:17Z 派、11:05:37Z 进 Run 步。

## 分支 / HEAD

- master `ec00ff0`（+ 本提交）；agent/v4-serve `97114e6`（PR #25 `7ce7d7e` + PR #26 P0 gate 修复；跑 B 钉在 `0c37143`）；agent/qa `02b2197`。
- writeup v5：`writeup/WRITEUP.md`（1991 词），§6 含 `<!-- TBD:G1 -->`。
- stage2-artifacts `164c3be`（旧：manifest gemma-4-26b + 旧 harness 树）→ 待最终 harness 冻结后重导出。

---

## 归档（v3 时代旧任务，供追溯）

- T1 `analysis/` dev failure analysis — ✅ merged a76eb79
- T2 `review/` serve.py review — ✅ merged d7d8d71（F1–F10 → v3.5）
- T3 `artifacts_plan/` — ✅ merged 0555740
- T4 `writeup/` — ✅ merged 7b66efb（后续 v5 已在 master 3c88ca2）
- T5 writeup v3.5 refresh — 已被 v5 取代