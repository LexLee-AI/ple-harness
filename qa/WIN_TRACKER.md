# 夺冠线 G5 — QA 预注册目标（「遥遥领先于同行，稳定拿到一等奖」的量化定义）

- 编制：QA 会话 `38461066311196674`；时间 2026-12-19 07:40Z（master `d18c9e3`）
- 性质：**预注册目标**（不改阈值作弊；每次更新只加事实）。口径依赖 `qa/STAGE2_QA_CHECKLIST.md` §24（D-01 后：声明模型 `google-cloud/gemini-4-neon`；证据有效性前置判据 §24.4）与 `qa/STAGE2_COST_LEDGER.md`。

## 0. 一句话

**现在的状态离一等奖很远：dev v3.8 的 mean 0.1354 还低于 Stage 2 的 0.138 资格线；G4 的 0.35 也只是过程闸，不足以「遥遥领先」。**
夺冠线（G5）= **dev 29 题（nemotron 口径）mean ≥ 0.50**，且 **G3 / G4 / 终版 三次 29 题干净 sweep 都 ≥0.50、worst ≥0.45、σ ≤0.03**，**mean cost/task ≤ $15**（flat list），zeros = 0。

> 2026-12-19 13:45Z 更新：v4 4 题配对 **G1 = FAIL**（footing 0.1290 / fill 0.0278 / backfeed 0.0820 / shoring 0.7541 → mean 0.2482，Δ +0.0878；2/4 改善）。见 §2.1 与 `STAGE2_QA_CHECKLIST.md` §24.10。

## 1. 为什么是 0.50，不是 0.35（外部标尺）

| 事实 | 数字 | 来源 |
|---|---|---|
| Stage 2 资格线 | mean **≥ 0.138** 进 performance-cost Pareto frontier；奖给 frontier 上 mean 最高 top 3（$250k / $100k / $50k） | WIN_PLAN §0 |
| 评审规模 | 3 次 × 56 hidden = **168 task runs**，用声明的 `model_api` | WIN_PLAN §0 |
| 外部标尺（hidden-56，native harness） | `gemini-4-neon` **0.507±0.003（#1）**；claude-opus-5-5 0.483；gemini-4-carbon 0.468；gemini-4-argon 0.406；gemini-4-hydrogen 0.401；gemini-3.8-flash 0.275 | ple-bench.com（读于 12-18） |
| 自家 dev baseline（v3.8，nemotron worker+judge，29/29） | mean **0.1354**；rubric(14) 0.2326；checks(12) 0.0472；checks-judge(3) 0.0350；zeros 6 | RESULTS_S2.md |
| 模型换强的实测倍数 | v3.8 4 题：nemotron **0.160** → qwen4-35b **0.416**（×2.6） | V4_PLAN.md |
| 自家成本 baseline | mean **$21.79/task**（flat list $3/$15）；6 个零分题 = **45.2%** 总成本 | STAGE2_COST_LEDGER.md |

- **为什么不能以 G4=0.35 为满足**：强队用 `gemini-4-neon` 时**光模型就有 0.4–0.5 级**（native harness 0.507）。我们的 dev 是更弱的 nemotron 评的——dev 0.35 换算到 neon 未必能压过 0.507 档。
- **为什么拿 nemotron dev 口径当夺冠线**：Stage 2 用 neon 评卷，我们本地没有 neon key、量不了；只能用「更弱模型下也 0.50」去换「强模型下大概率 0.55+」的把握（qwen 重放 ×2.6 是唯一实测倍数证据）。
- 这 0.50 是**内部代理线**，不是对 hidden 56 的预测；它只用来判「我们有没有资格说自己准备好了」。

## 2. 目标表（G5 夺冠线）

| 指标 | v3.8 | G3（过程） | G4（过程） | **G5 夺冠线** |
|---|---:|---:|---:|---:|
| overall mean（dev 29，nemotron） | 0.1354 | ≥0.30 | ≥0.35 | **≥0.50**（三 sweep worst ≥0.45，σ ≤0.03） |
| rubric mean（14 题） | 0.2326 | — | — | **≥0.60** |
| checks mean（12 题） | 0.0472 | ≥0.15 | — | **≥0.45** |
| checks-judge mean（3 题） | 0.0350 | ≥0.10 | — | **≥0.30** |
| zeros | 6 | ≤1 | — | **0** |
| 最弱 domain | structural 0.0535 | — | — | **每个 domain ≥0.35**（mechanical 0.2054 / electrical 0.1484 / civil 0.1045 / structural 0.0535） |
| mean cost/task（flat list） | $21.79 | — | — | **≤$15.00** |
| reward/$ | 0.0062 | — | — | **≥0.033**（5.4× baseline） |
| zero-reward 成本占比 | 45.2% | — | — | **≤10%** |
| 重复性 | — | — | — | G3 / G4 / 终版 3 次 29 题 sweep：**全部 ≥0.50、worst ≥0.45、σ ≤0.03** |

**分数账（29 题总分，证明组合可达）**
- baseline：(14×0.2326 + 12×0.0472 + 3×0.0350)/29 = 3.928/29 = **0.1354**
- G5 组合 A：(14×0.60 + 12×0.45 + 3×0.30)/29 = 14.70/29 = **0.5069**
- G5 组合 B：(14×0.65 + 12×0.40 + 3×0.25)/29 = 14.65/29 = **0.5052**
- 达标下限（0.45 一条线）：(14×0.55 + 12×0.40 + 3×0.30)/29 = 13.40/29 = **0.4621**
- 分块贡献（baseline→G5 组合 A，+10.77 分）：**rubric +5.14 分（48%）**、**checks +4.83 分（45%）**、checks-judge +0.79 分（7%）。
- 结论：**两条腿都必须到**。只做 rubric 层（按 G2 0.45）最高到 (14×0.45+12×0.0472+3×0.035)/29 = **0.2404**，离 0.50 差一半。

### 2.1 G1 证据列（定稿；2026-12-19 13:45Z：跑 C `50490260705` @ `97114e6` 入列 → **G1 = FAIL**）

**G1 判据（预注册，未改）**：4 题配对 **≥3/4 改善** 且 **Δmean ≥ +0.10**（4-sum ≥ 1.0416 vs 0.641499）；每题先过 §24.4（v1.1 的 429 条 + v1.2 分层 `VALID-FULL` / `VALID-C`，见 `STAGE2_QA_CHECKLIST.md` §24.9-D / §24.10）。

| 题 | v3.8 基线 | v4 有效值 | 来源 | Δ | §24.4 | 改善？ |
|---|---:|---:|---|---:|---|---|
| `footing-settlement-verification` | 0.3871 | **0.129032**（8.0/62，6/17 条过） | 跑 C `50490260705` @`97114e6` | **−0.258065** | VALID-C | ✗ 回归 |
| `fill-compaction-acceptance` | 0.0741 | 0.027778 | 跑 A `50463916023` @`502c34f` | −0.046296 | VALID-FULL 类推 | ✗ 回归 |
| `backfeed-energization-reply` | 0.0492 | 0.081967 | 跑 B `50479388143` @`0c37143` | +0.032787 | VALID-C | ✓ |
| `shoring-design-verification` | 0.1311 | 0.754098 | 跑 B `50479388143` @`0c37143` | +0.622951 | VALID-C | ✓ |

- **G1 判定：FAIL（未过）**。改善 **2/4**（需 ≥3/4）✗；4-sum = 0.992876（基线 0.641499）→ mean **0.248219** vs 0.160375 → **Δmean +0.0878**（需 ≥ +0.10）✗。**不改阈值；不写 PASS。**
- 成本（flat list $3/$15）：footing **$15.68**（153 步、4.88M prompt；基线 $6.86，+129%）｜fill $7.79｜backfeed $16.76｜shoring $13.20 → 4 题 **$53.43、均 $13.36**。
- caveat：4 个数来自 3 个 commit（fill=502c34f、backfeed/shoring=0c37143、footing=97114e6）；backfeed/shoring/footing 为 VALID-C（不得称「v4 全链路 / M2 盲审有效」）。
- caveat 2（14:35Z 加）：**基线 0.3871/0.0741/0.0492/0.1311 是 gemma-4-26b 别名 worker + judge 的值（跨模型/跨 judge 参考值；逐条通过集为反推，无 grade.json）**；跑 A/B/C 为 gemini-4-neon 别名 → G1 的 Δ 是跨模型配对；G1=FAIL 不变，写 Δ 时须标「参考值」。
- 下一步（lead 决策，QA 只列）：① 认 G1 失败 → v4 不作得分主线（回滚 v3.8 基线或只留正收益部分）；② 查 footing/fill 回归（v4 prompt 契约 / 预算闸 2.5M / DA 两轮补丁）→ 修后重测 4 题；③ 若要「G1 未过仍进 G2」→ lead 公开留档。
- 历史：跑 A footing 1.0 → INVALID（评的是 3,657 B fallback 桩）；跑 B 两题 VALID-C（M7 convergence 在 gate 前）。
- P1：跑 B manifest 混入旧 footing 根因（`agent/v4-serve` 提交 `artifacts/`，`951bb6c`）已由 PR #27 `dcd4bcd` 修（agent/v4-serve 已删）；**master `8dfdc95` 仍有 `artifacts/`**（待 lead 清；否则 `--ref master` 会再混入）。
- 已对齐 S3（lead 13:25Z 同意）：`v4 hc: convergence ON` 次数单独上报、steps 线 300。

## 3. 「稳定」的可执行定义（稳定性协议 S1–S5）

官方是 3 次 × 56 hidden；方差来自三类：① 单题 0 分（最伤）；② 基础设施（429 / 超时 / 崩溃）；③ LLM judge 抖动。QA 每条都要证据：

- **S1 干净 sweep**：`STAGE2_QA_CHECKLIST.md` §24.4 全过 —— 429 行 = 0；v4 层每题真跑（`ledger source=llm`、`DA ok`、`memo inserted`、`audit round PASS|FAIL`，无 skipped/parse fail）；manifest tree 一致、dirty=false；题集 = 29。
- **S2 重复性**：G3、G4、终版 **三次 29 题 sweep**（同一 tree、同一配置）**全部 ≥0.50**；worst ≥0.45；σ(mean) ≤0.03；每次 zeros = 0。
- **S3 零容忍项**（2026-12-19 13:25Z lead 同意修订，与 M7 convergence 对齐）：29/29 usable；无超时；无 `ledger_fallback` / `ledger: empty`；**无 `v4 audit: skipped (no parsable reply)` / `audit: call failed` / `reply was not a JSON object`**；**`v4 hc: convergence ON` 次数单独上报**（不列零容忍）；**无单题 steps >300 或 prompt >15M**（长尾风险；或按 2.5M token 预算线判）。
- **S4 终版**：12/30 code freeze；之后 fresh 29 题 sweep 用 `model_alias=gemini-4-neon` 导出 artifacts；`kit validate` / `kit artifacts` 29/29 / `verify_artifacts.py --expect-tasks 29` 全绿；**1/2 前完成 Kaggle 提交**（留 3 天 buffer）。
- **S5 回滚线**：12/22 前 D-01 有工程硬伤 → 回 `gemma-4-26b`。按 hidden 榜（gemma 档 ≈0.1 级 vs neon 0.507），**回滚≈放弃一等奖**——除非 12/22 前 neon + 我们 harness 出现不可修的硬伤。

## 4. 当前阻断项（按 ROI 排序；2026-12-19 07:40Z）

| # | 阻断项 | 证据 | 修法 / 所有者 |
|---|---|---|---|
| 1 | **G1 复跑（今晚）**：v4 4 题配对全 INVALID | 4 题：footing 0.177419 / fill 0.037037 / backfeed 0.147541 / shoring 0.057377；mean 0.1048 vs baseline 0.1604（Δ −0.0556，改善 1/4）；4 题全部 429 31–62 行 + `ledger_fallback`/empty + audit 0/4 成功 | 并发 1–2（shards=1 / 2 题 run）；PR #17（`d18c9e3`）litellm `num_retries` 3→6；复跑后先过 §24.4 再按 G1 判 |
| 2 | **v4 ledger 抽取失效** | 4 题：3 题 `source=code notes=['ledger_fallback']`（n=1–3）、1 题 empty → M1 的 LLM 抽取在 429/长指令下几乎不进 | worker：parse 0 条要重试（当前直接 fallback）；抽不到条目的题不要静默 inert |
| 3 | **v4 audit 解析失败** | 4 题 audit 成功 **0/4**（2× `reply was not a JSON object`、1× 429、1× skipped） | worker：audit 解析/重试/长度；`ledger is None` 时直接 skip（别白烧一次 audit，966af62 serve.py L3306–3334） |
| 4 | **hard-check 层 M3–M7**（占 G5 分数 45%） | checks 0.0472、checks-judge 0.0350、zeros 6（全都是 hard 题） | worker（12/24 检查点；只保 M4+M5+M6 也得做）；G2 的两题消融（wind-diaphragm-shear、data-hall-mep-routing） |
| 5 | **合规 C3/C4**：29 题 artifacts 须以 `model_alias=gemini-4-neon` 重跑 | 现 `stage2-artifacts@164c3be` manifest 仍是 `google-cloud/gemma-4-26b` → `verify_artifacts.py --expect-tasks 29` B 项预期 FAIL | fixes/lead；终版重跑 + 合并时逐题核 `tasks[t].tree == harness.tree`（50446891987 artifacts 已混进旧 footing 0.0，tree `0b21cbf0…`） |
| 6 | **writeup 过期** | 仍写 declared `gemma-4-26b`；`writeup/make_figures.py:108` 仍含 SiliconFlow 字样（门禁 G8 命中） | assist：writeup v4/v5（neon、v4 数字、披露、SHA、词数 ≤1950） |
| 7 | **成本** | $21.79/task，45.2% 花在 6 个零分题 | M7 预算闸；G5 线 ≤$15/task、zero 成本占比 ≤10% |

## 5. 不能写的口径（防「遥遥领先」变成吹牛）

1. 旧 v4 4 题（50446885016 / 50446891987）全 INVALID，不再引用（已「未测得」过时）；现行 4 题配对结论见 §2.1：**G1 = FAIL**（2/4 改善、Δmean +0.0878）。
2. 不拿 `verify_artifacts` B 项当模型身份证据（§20.5）；模型身份靠 writeup 披露。
3. 成本只报 flat list 口径 + 原始 tokens；cached 折价只能写敏感性。
4. 在 G5 未达成前，对外（writeup / 评论）不写「已具备夺冠水平」；只写事实数字。
5. 0.50 是 dev 代理线，不是 hidden 56 的预测值。
6. **不写「v4 让 footing 0.3871→1.0」**：run A 的 1.0 是 3,657 B fallback 桩（+ FINAL_MESSAGE）被评的，42,121 B 的 memo 没被 grader 读到；且那轮 footing 的 v4 只跑了 ledger，无 DA/audit/hc（见 §2.1）。
7. **不拿跑 B 两题（VALID-C）写「v4 全链路有效 / M2 盲审已证明有效」**：backfeed 的 DA 未跑、audit 未跑（convergence 在首个 gate 前）；shoring 的 audit r1 真跑 FAIL、r2 被 convergence 跳过，且 memo 里没有 A 行块（仅 worker 自写一句 `DIRECT ANSWERS BLOCK:`）。只能写「v4 prompt 契约 + ledger + hc 生效；分数改善」。
8. **不写「G1 通过」或「v4 有效」**：G1 = FAIL（2/4 改善、Δmean +0.0878 < +0.10）；也不写「v4 完全无效」——只能说 4 题配对 2 题大涨（shoring +0.623、backfeed +0.033）、2 题回归（footing −0.258、fill −0.046）。写「G1 未过，未达标」即可。
9. **不写「跑 A 的 footing 1.0 是 v4 的提升」**：那是 gemini-4-neon-judge 对 3.6 KB fallback 桩的 17/17 假阳（evidence 还引了桩里没有的 Article 3.6.B）→ 已作废（§24.10-G1）。
10. **不把基线 0.3871 与 v4 的 0.129/0.082/0.754 当「同模型同 judge 严格配对」**：基线=gemma-4-26b 别名（worker+judge）、通过集为反推；跑 A/B/C=gemini-4-neon 别名。只能写「跨模型/跨 judge 参考值」；G1=FAIL 结论不变（§24.10-G2）。
11. **不写「v4/DA 块把错句写进 memo」**：A7 的 `900 psf exceeds … 1,900 psf` 错句是 worker 自写（DA v1 与 memo F4 同句），harness 只做逐字镜像 + 收尾 re-inserted(replaced)；正确表述「DA 逐字镜像 + 门只验格式 → 放大 worker 自写错句」（§24.10-G3）。
12. **不写「跑 D 的 wind 0.011111 是 v4 在新题上的有效提升」**：跑 D `50496556187` @`8678523` 两题按 §24.4 v1.2 均 **INVALID**（wind：`ledger n=12 source=code` + 无 `v4 hc: PASS` 且无 convergence 行；data-hall：`ledger n=7 source=llm` ✓ 但无任何 `v4 hc:` 行）→ 两题分数（0.011111 / 0.0）不得计入 G1–G4。只能说「预注册判据『任一题>0』字面满足＝0.4×1/36（唯一命中 F8_PIER_DRIFT），属边际观察、非证据」（§24.10-N）。
13. **不写「data-hall 0 分是没交付/超时/门坏了」**：0 分＝`ERR_VALIDATE`（`model.ifc` 1046 schema/EXPRESS violations）；也不是 gate 坏：L524 `convergence ON` 后 30 个 tool 轮用尽 `HC_CONVERGE_MAX_ROUNDS` → `finish()` 直出（不走 gate）→ 所以 0 条 v4 行（§24.10-N）。
14. **不写「跑 D 说明 v4 链路失效」**：PR #30/#33 的 budget defer 在 data-hall 实证生效（defer → audit round 1 跑出 FAIL → convergence ON）；两题 429 残余 0.95%/0%、aux retries 全 0、无禁用行、tree 一致。失效的是**有效性口径**（ledger source / 缺 hc PASS），不是工程链路。
15. **零自掏腰包红线（用户 12-20 17:05Z；TEAM.md §4 最高红线）**：项目里所有 `$` 数字（$222.31 / $450 / $45 / $56 等）都是按 gemini-4-neon 牌价（$3/$15 每 M token）的**名义记账**，**不是真花出去的钱**；实际现金支出 = **$0**（NVIDIA 免费 key + 公开仓库 GH Actions 免费额度 + Kaggle 免费算力）。报告 / writeup / 验收评论**不得写「已花费 / 已支付」**，只写「名义 $X（牌价记账，非实际支出）」；免费额度用完 → 429/失败 → 停报 lead，绝不允许改道付费 key。QA 的 $45/$56/$450 止损阈值继续按**名义 $** 使用。

## 6. QA 的跟进（每次 sweep 回收后更新本文件 §2 的实际列）

1. 每批 run 回收：`python3 qa/cost_account.py <artifacts_dir> --expect-tasks 29` 记账。
2. 过 §24.4 有效性 → 按 grading 分组算 mean → 更新 §2。
3. 12/30 封板 + 终验 runbook 全绿 → 出最终 GO/NO-GO。