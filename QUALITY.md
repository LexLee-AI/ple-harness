# QUALITY.md — 质检台账（质检员：QA · 38461066311196674）

> 立规日：2026-12-20（用户指示：「你们都要互相知道每个会话都干了什么，然后分析有没有出错啊，还有你要安排一个质检员」）。
> 规则见 `TEAM.md §9`。本文件是**唯一质检台账**；质检员（QA）维护，**QA 可直接 push master 但仅限本文件**（commit msg `qa: quality …`），别人不要改本文件的「状态/结论」列（可提 issue 评论）。
> 级别：**P0** 阻断（错数 / 假阳 / 红线 / 影响提交）；**P1** 必修（24h 内）；**P2** 建议（不阻断）。

## 1. 质检员职责（QA，专职）

- **独立复核全队的每一次交账**：不看作者自述，直接对原始证据重算——`git show` diff、run 日志 / manifest、`accept_run.py`、文件行号。数字必须能追到出处。
- **每班（2h）发一份质检报告到 #4**（模板见 §4）：本班核了谁的什么 → 通过 / 问题 ID → 未闭环项 → 下一班该盯什么。
- **质检员不改 serve.py、不写 writeup 正文、不派 run**：只发现问题、定级、点名 owner；自己的产出（`qa/accept_run.py`、`qa/stage1_check.py` 等）归 **lead 抽查**，assist 复核。
- **闭环**：QA 在 #4 写 `[质检 P1 · Q-00X] 对象: <role> · 证据: <文件:行 / comment id / run id> · owner: <role>` → owner 修完回 `fixed: <证据>` → QA 复核后在 §3 表把状态改 `CLOSED`（或 `WONTFIX` 并写理由）。
- **红线稽查**（与 lead 并行）：发现把名义 $ 写成实付、引用假阳数字（footing 1.0）、删诚实披露句、cron/定时任务、密钥进库 → 直接 P0 点名。

## 2. 互检矩阵（交叉互审；每个产出至少 2 双眼睛）

| 产出方 | 一审（必须） | 二审（抽查） |
|---|---|---|
| worker（serve.py v4 层 / 单测） | 质检员 QA | lead 看 diff + ci-unit 绿才合 |
| fixes（CI / workflow / 工具脚本） | 质检员 QA 或 worker | lead |
| assist（回收数字 / WRITEUP / KAGGLE_PACK 同步） | 质检员 QA（数字对原文、对 manifest） | lead |
| lead（裁定 / merge / 派发 / 看板） | 质检员 QA + assist | 任何成员看到不对直接 #4 指出 |
| QA（验收结论 / accept_run / stage1_check） | lead 抽查 | assist 复核 |

- **值班员「当班互查」**：接班 30 min 内读完上一班全部 #4 交账 + 看板变动，写一行 `当班互查：<谁交账了什么 → 核对结论>`；不写 = 交班无效。
- 任何人发现别人错 → 直接 #4 写 `[纠错 · 对象 <role>] 证据 …`，不要私聊吞掉。

## 3. 台账（问题清单；初始条目由 lead 从 #4 时间线摘录，QA 负责核实并续写）

| ID | 发现 | 对象 | 问题（一句话） | 级别 | owner | 证据 | 状态 |
|---|---|---|---|---|---|---|---|
| Q-001 | 12-20 05:54Z lead | lead / 派发 | qwen Q1 用旧 pin 树 `8a15c74`（无 #49 磁盘守卫）→ kit(1) runner ENOSPC（`No space left on device`, 05:39:10Z），丢 solar + pre-app 两题 | P1 | lead | job 156065343483 annotations；#4 7881503660 | CLOSED（新 tip `14f6ebb` + 重派 `50588396248`） |
| Q-002 | 12-20 05:56Z QA | worker / serve.py | shoring qwen 轮 prompt 12.18M 已越 12M 硬顶，旧树 convergence 时不查硬顶 → 还继续跑 | P1 | worker | run 50578229094 s0 日志；#4 7881469533 | CLOSED（PR #52 → `14f6ebb`；待新 tip 复测） |
| Q-003 | 12-19 pilot | worker / serve.py | ledger `no_items`（shoring nemotron）：`parse_ledger` 只认 `items` 键，模型给 `asks/requirements` 等即全丢 | P1 | worker | pilot shard0 日志 | CLOSED（PR #51；待复测） |
| Q-004 | 12-19 pilot | worker / serve.py | zip 三题（device-takeoff / division-26 / cooling-water）v4 audit 空转 `no grounded requirements; skipped`；M6 不认纯数字编号条目 / 无标题交付段 | P1 | worker | #4 §24.4 v1.4 报告 | CLOSED（PR #51；待复测） |
| Q-005 | 12-20 05:30Z QA | QA 自己 | `accept_run.py` 长题名截断 → job 目录名匹配 bug | P2 | QA | #4 7881168791；`agent/qa@5e20a1d` v1.4.1 | CLOSED |
| Q-006 | 12-19 W3 | worker | precision_est 0.2778 vs checker 0.8095：`resolve_doc` 把 20 条 Rev2 行落到 Rev0_SUPERSEDED | P1 | worker | #4 7880067281；PR #41 | CLOSED |

## 4. #4 交账 / 质检报告模板

**交账（每个人每次交付都用这个头部）**
```
[<role> HH:MMZ · 交账]
做了什么：<1–3 行>
证据：commit <sha> | PR #N | run <id> | comment <id> | <file>:<line>
自称结论：<数字/判断>
我没把握的点：<…>  ← 不许写"无"就完事；真没有写"无（已本地复跑）"
请核：<具体核对点，给质检员省时间>
```

**质检报告（QA 每班一份）**
```
[QA HH:MMZ · 质检报告 · 班次 <k>]
本班核了：<对象 + 交账 comment id> → <通过 / Q-00x>
新开问题：Q-00x（级别/owner）
已闭环：Q-00x
未闭环：Q-00x → <owner> 还欠什么
下一班盯：<…>
```
