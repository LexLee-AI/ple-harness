# TASKS.md — LIVE BOARD（团队看板）

读 `TEAM.md`（团队操作系统 v2）。每人在 #4 回执后顺手更新自己那一格；格式：`doing / next / blocked`。

_更新时间：2026-12-19 21:58 CST（lead）_

## LIVE BOARD

| 角色 | doing | next | blocked |
|---|---|---|---|
| **lead** | 跑 C `50490260705` 回收：**footing X=0.129032 → G1 未过**（2/4 改善，4-sum 0.992875，mean 0.248219，Δ+0.0878）；已发 #4 7868130239 并派 QA 验收跑 C / worker 做 footing 回归 post-mortem / assist 删 TBD:G1 | 等 QA 跑 C 验收 + worker post-mortem → 团队定「复测 or 按预注册止损转 hard-check 主线」 | — |
| **QA + 最终导出（待办）** | 跑 B artifacts tar 的 manifest 带陈旧 footing 条目（agent/v4-serve 分支 artifacts/ 旧 run 20261218-064216，reward 0.0，tree 0b21cbf0…）→ 最终导出前必须清空 artifacts/ 陈旧条目再从空重建 | 写进 QA checklist §24.x；重导出时 rm -rf 旧条目 + 重建 manifest（29 题 · 同一 run · 同一 tree） | — |
| **assist** | 13:55Z G1 未过止损已执行：**PR #28 合入**（删 §6 TBD:G1 占位；KAGGLE_PACK 词数 1976/1977/1995；checklist [x] 记 G1 数字、全篇无 PASS 字样）；evidence summary 加跑 C 与终判表 | 待命：G1′ 复测或 29 sweep 计划 | — |
| **worker** | PR #27 合 `dcd4bcd` | **footing 回归 post-mortem**（基线 0.3871 vs 跑 C 0.129032：criteria 差集、DA 块 A7「900 psf exceeds 1,900 psf」是否 v4 写坏 memo、预算 153 steps/894s、噪声）；给建议（复测？DA 块校验？） | — |
| **fixes** | CI 巡检（最近 validate 465ee8f 绿） | 等下一轮 push 后看 CI；PR #21（claims_lint）待 lead 处理 | — |
| **QA** | S3 已落 `agent/qa@54aa634` | **验收跑 C 50490260705**（§24.4 v1.2）；对「单次 run 噪声 vs 复测」给观点 | — |

## 当前数字（锚：RESULTS.md / #4）

- v3.8 sweep 29 题 mean 0.1354；4 题 rubric 基线 mean 0.160375（footing 0.3871 / fill 0.0741 / backfeed 0.0492 / shoring 0.1311）。
- v4 跑 A `50463916023`（502c34f）：footing **1.0**、fill 0.0278；v4 层真端点生效（6/6 aux effort=on reasoning=0）。
- 4-sum 现 1.027778（需 ≥1.0416 且 ≥3/4 改善 → 跑 B 的 backfeed 与 shoring 须都改善）。
- 跑 B `50479388143`（0c37143）in_progress，11:02:17Z 派、11:05:37Z 进 Run 步。

## 分支 / HEAD

- master `ec00ff0`（+ 本提交）；agent/v4-serve `dcd4bcd`（PR #25 `7ce7d7e` + PR #26 `97114e6` + PR #27 `dcd4bcd`；跑 C 钉在 `97114e6`）；agent/qa `02b2197`。
- writeup v5：`writeup/WRITEUP.md`（1991 词），§6 含 `<!-- TBD:G1 -->`。
- stage2-artifacts `164c3be`（旧：manifest gemma-4-26b + 旧 harness 树）→ 待最终 harness 冻结后重导出。

---

## 归档（v3 时代旧任务，供追溯）

- T1 `analysis/` dev failure analysis — ✅ merged a76eb79
- T2 `review/` serve.py review — ✅ merged d7d8d71（F1–F10 → v3.5）
- T3 `artifacts_plan/` — ✅ merged 0555740
- T4 `writeup/` — ✅ merged 7b66efb（后续 v5 已在 master 3c88ca2）
- T5 writeup v3.5 refresh — 已被 v5 取代