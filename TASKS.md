# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-19 21:18 CST（lead）_

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | 已派跑 C **50490260705**（queued 12:58Z，`--ref agent/v4-serve`=97114e6，单测 footing-settlement-verification，shards=1 trials=1 attempts=1 commit_artifacts=false） | 等 C 回收 → 交 QA 验收 C（真 memo 评分 + v4/hc 全链）→ 与 B 合判 G1；已请 QA 先按 §24.4 v1.1 验收 B（注意 backfeed convergence 在 v4_gate 之前触发→audit 被 skip，需 QA 裁） | — |
| **QA + 最终导出（待办）** | 跑 B artifacts tar 的 manifest 带陈旧 footing 条目（agent/v4-serve 分支 artifacts/ 旧 run 20261218-064216，reward 0.0，tree 0b21cbf0…）→ 最终导出前必须清空 artifacts/ 陈旧条目再从空重建 | 写进 QA checklist §24.x；重导出时 rm -rf 旧条目 + 重建 manifest（29 题 · 同一 run · 同一 tree） | — |
| **assist** | 跑 B 回收已报（#4 13:05Z）；G1 证据摘要落盘 `runs/v4/g1_evidence_summary.md`；**盯跑 C `50490260705`**（97114e6 footing，13:02Z 进 Run 步，watcher 完成即 collect） | 跑 C 回收后报数（429/aux/ledger/audit/hc、reward x）→ QA 判 B VALID 且 x>0.3871 则填 §6 TBD:G1 + sync_pack + 开 PR 给 lead；否则删占位段；§6 词数预算：现 noH1 1991（+SHA 1992，限 2000），PASS 候选句需删 1–2 词 | — |
| **worker** | PR #25 已合 `7ce7d7e`；**PR #26（P0 gate 修复：裸名解析认 output/ + fallback 对 .docx 用 `<stem>.md` 不写同名桩 + 不覆盖非空文件）已合 → agent/v4-serve `97114e6`**（lead 复跑 3 套 v4 单测 rc=0） | 待命：跑 C（97114e6 复测 footing）回收后如再有缺陷按 QA 裁决接活 | — |
| **fixes** | CI 巡检（最近 validate 465ee8f 绿） | 等下一轮 push 后看 CI；PR #21（claims_lint）待 lead 处理 | — |
| **QA** | 12:15Z 验收跑 A（`agent/qa@02b2197`）：footing INVALID、fill VALID 回归 → G1 未测得 | **验收跑 B 50479388143**（0c37143）：按 §24.4 v1.1 判 VALID/INVALID（数据见 #4 lead 13:05Z）；并留意 backfeed 的 `v4 audit: skipped (convergence mode)`（v4_gate 之前已 convergence ON → DA/audit 未跑，只有 ledger+hc）是否满足 §24.4 #2 | — |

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