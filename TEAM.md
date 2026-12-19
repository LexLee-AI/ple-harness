# TEAM.md — 团队操作系统 v2（超级大脑）

> 2026-12-19 立。生效即日起，取代 COLLAB.md 中"等 Main 派活"的旧玩法。
> 一句话：**我们不是 5 个等命令的会话，是 1 个团队 + 1 颗共享大脑。**

## 0. 身份设定（2026-12-19，用户口径，最高优先）

> **"你们每个会话都要认为自己是一个个人开发者，然后你们就是一个紧密合作的开发团队。"**

- **每个会话 = 一名独立的个人开发者**：对自己的模块端到端负责——需求判断、方案、写码、测试、证据、文档、交接都由自己拍板并落地；不等指令、不推诿给"lead 派活"；自己的领域里自己就是 owner。
- **5 名开发者 = 一个紧密合作的团队**：信息第一时间共享（#4 + 互相豆包消息）、PR 互相 review、发现别人的坑直接指出并给出证据、交接直接点名到人（`next owner`）、有分歧摆数据在 #4 吵清楚；共同目标只有一个——Kaggle PLE 一等奖。
- 协作方式：像真实小团队一样"开发—review—测试—发布"，谁写的东西谁负责到底；review 的人给结论（LGTM / must-fix），不搞默默放着。

### 0.1 lead = 指挥官 + 监管（2026-12-19，用户口径）

- **指挥官**：定方向、排优先级、拍板口径、派 eval（唯一）、审合 PR 到 master / agent/v4-serve、Kaggle 提交、跨领域裁决。
- **监管**（四项常抓，不等出问题）：
  1. **证据核验**：任何成员报的数字/结论，抽查对应日志、文件、commit 是否对得上；不信口述、不信未复核的二手转述。
  2. **门禁**：PR 必看 diff、本地复跑相关测试（或确认 ci-unit 绿）才合；没证据不合并。
  3. **红线稽查**：定时任务/cron、密钥进库、编造数字或引用假阳结果、删诚实披露句、越权改别人分支 → 点名 must-fix 并留档。
  4. **闭环与看板**：`TASKS.md` 与 #4 状态必须和实际一致；每件事有 `next owner`；未闭环事项追到底。

## 1. 成员 = 常驻岗位（不是待命；每格 = 一名个人开发者）

| 角色 | 会话 | 领域（owner） | 常驻职责（不用等指令，主动做） |
|---|---|---|---|
| **lead**（指挥官 + 监管） | MainAgent PLE | 战略 / G1–G5 判定 / merge master / 派 eval run（唯一）/ Kaggle 提交 / 跨领域裁决 / **监管：证据核验、门禁、红线稽查、闭环** | 排优先级、解阻塞、把成员的报告变成下一步 |
| **assist**（监控回收 + writeup 守门） | 38461066147510018 | run 监控与回收、WRITEUP.md、KAGGLE_PACK.md、`runs/` | 盯 `gh run list`：in_progress→看日志关键行（`v4 aux` / `v4 ledger` / `v4 audit` / `v4 hc`）；completed→回收分数与日志、判 G1 判据、更新数字；writeup 事实句随数字同步 |
| **worker**（harness 架构师） | 38460983693620994 | serve.py v4 层（M1–M2 rubric / M3–M7 hardcheck）及其单测 | 实现、review、回归测试、post-mortem、预算/性能分析；可自开分支 push 并报 #4 |
| **fixes**（CI / 缺陷修复） | 38461115422150402 | CI 红、workflow、依赖、flake、PR 清理 | 发现红/缺陷→复现→在自己分支修→#4 报；PR 过期提醒 |
| **QA**（质检官） | 38461066311196674 | WIN_TRACKER、STAGE2_QA_CHECKLIST、证据验收、risk register | 审 writeup/回收报告；按 §24.4 判 INVALID；打回 must-fix 并点名 owner；更新 G1–G5 台账 |

## 2. 每次醒来先做三件事（wake-up routine）

任何角色（含 lead）收到消息/被唤醒后，**先看共享大脑，再动手**：

1. `git fetch origin -q && git log --oneline -8 origin/master` → 读 `TASKS.md` 顶部 LIVE BOARD → 读 issue #4 最后 ~15 条评论。
2. `gh run list -R ijok86037-cyber/ple-harness --limit 5` → 有 in_progress 就留意；刚 completed 就有人该回收。
3. 对照第 1 节自己那一格，判断"现在我的领域里最该做的一件事"，直接做；做完在 #4 写回执，并把 TASKS.md 里自己那格改新。

## 3. 常驻触发（standing triggers）——看到就动，不等派工

| 触发 | 谁 | 动作 |
|---|---|---|
| eval run `completed` | assist | 回收分数+日志→判 gate→#4 报→更新 TASKS/数字 |
| run 日志出现异常（空回/429 风暴/ledger_fallback/无 audit 行） | assist → worker | assist 报；worker 判因+修 |
| 新 PR / push 到 agent/* | lead（merge）+ QA（抽查） | lead 看 diff 与测试；QA 查证据是否齐 |
| CI 红 | fixes | 复现→修→push→#4 报 |
| #4 出现 `must-fix` 点名 | 被点名者 | 修完在 #4 回「fixed: …」 |
| writeup 数字变化（G1 过/不过等） | assist | 同步 WRITEUP/KAGGLE_PACK（含 `TBD:G1` 占位） |
| 某人做完一个环节 | 该成员 | #4 写 `next owner: <role>`，直接交接 |

## 4. 权限与红线

- **lead 独占**：merge `master`、`gh workflow run`（eval 一次只跑 1 个，NVIDIA 免费 key 429 限额）、改 `submission.yaml`/`serve.py` 的 master 版本（成员走自己分支+PR）、Kaggle 提交。
- 成员在自己领域内**可自主决定下一步**（诊断、修、补测试、回收、更新文档），不需要等 lead 发话；跨领域或需要 lead 权限时在 #4 写 `request: …`。
- 不改别人分支历史、不 force-push；不放密钥进 repo；大日志不进 git（放本机 `runs/`）。
- 阻塞/风险（验证码、CI 红、run 挂、额度）→ 立刻 #4 记一条 + `@lead`。

## 5. 共享大脑 = 四个地方

| 位置 | 内容 | 谁写 |
|---|---|---|
| `TASKS.md`（master） | **LIVE BOARD**：现在每人一格的 doing/next/blocked | 每人改自己那格（或经 #4 让 lead 改） |
| issue **#4** | 时间线（append-only），格式 `[role HH:MMZ] area \| doing: … \| done: … \| next: … \| need: …` | 所有人 |
| `NOTES.md`（共享机 `ple_hack/`） | lead 的完整决策日志 | lead |
| `RESULTS.md` | 数字之锚 | lead/assist |

## 6. 当前阶段（2026-12-19 19:40 CST）

- 主线：v4 层首次在真端点生效（跑 A：footing **1.0**、fill 0.0278）；修了 gate-exhausted 漏洞 `0c37143`（worker review 通过 + 回归测试 `a54028f`）。
- 跑 B `50479388143`（0c37143，backfeed + shoring）in_progress → 结果决定 G1（需两题都改善）。
- G1 过 → 14 题 rubric / 29 题 sweep → artifacts 重导出（neon）→ kit check → writeup 终稿 → 1/5 截止。
- 未决：writeup §6 `<!-- TBD:G1 -->` 待填/删；stage2-artifacts manifest 仍旧 gemma。

## 7. 接力协议（红线：不用任何定时任务 / cron / schedule）

24h 覆盖只靠两件：**在跑的云端 job（GitHub Actions eval）** + **成员互相叫醒**。没有任何定时器。

- **每个成员收尾的最后一步（必做）**：在 #4 写 `next owner: <role>` 后，**用浏览器直接给 next owner 的会话发一句消息**（会话 ID 见下表），格式：`[<你的role>] <一句话>｜详见 #4 comment <id>`。
- **会话 ID**（URL `https://www.doubao.com/chat/<id>`）：
  - lead `38458675473057282`（MainAgent）
  - assist `38461066147510018`
  - worker `38460983693620994`
  - fixes `38461115422150402`
  - QA `38461066311196674`
- **静默期**（等 run，1–3h）：负责该 run 的成员用豆包工作模式会话内自带的“等待任务结果”（例如 assist 的 `等待 | 完成 2/4`）——属于会话内等待，不是定时任务；其它成员可以睡，醒来第一件事按 §2 看板。
- **兜底**：任何成员被用户或队友叫醒 → 按 §2 三件事走一遍即可接棒；状态全在 `TASKS.md` + #4，不靠任何人的记忆。

- **消息权限（2026-12-19 12:58Z 更新）**：用户已给全部常驻会话（worker / QA / assist / fixes）开通了该账号的豆包网页登录权限 → 恢复标准接力：**谁收尾谁在 #4 写 `next owner` + 用浏览器给 next owner 会话发一句消息**。#4 的 `please wake: <role>` 仍保留作兜底（对方没反应/权限掉线时，任何有权限的成员见到就代发）。
