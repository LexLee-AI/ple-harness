# QA · 29 题 0.60 记分板（29-task ≥0.60 scoreboard） — **v6**

**维护**：QA（值守） · **基线 master**：`42d45a52`（LexLee-AI/ple-harness） · **更新**：2026-12-23 03:36Z

**目标（用户 15:01Z 新令 / lead 15:05Z 楼 7955897159）**：29/29 任务全部 ≥ 0.60。

## 口径

- **grading**：rubric 14 / checks 12 / checks-judge 3（`writeup/sweep29.json` / PR #84 `serve.RUBRIC_TASKS`）。
- **v3.8**：v3.8 29 题 sweep（Nemotron），`writeup/sweep29.json`（mean 0.1354；≥0.60 = 2/29）。
- **v4 当前 = 每道题「最新同口径」的一次 v4 实测分**；batch E 在相同 master `42d45a52` 上复测了 6 道 rubric 题，**取代**它们在旧树（c9efa36d）上的旧分（下方"旧树 v4"列给对照）。
- **批次进度（2026-12-23 03:38Z）**：

| 批次 | run | master | 状态 | 已出分 | 备注 |
|---|---|---|---|---|---|
| A | `51090163810` | `c9efa36d`（旧树） | 8/8 | 8 | 旧树基线，仅 foundation 0.041、fire-test-memo→E 已复测 |
| B | `51125230051` | `90b0a63` | 8/8 | 8 | mean 0.2166，≥0.60 **1/8**（les-mesh 1.000） |
| C | `51147063599` | `752fa82` | 5/5 shard 结束（kit1 超时 cancel） | 6/7 题 | cooling 0.044444 从 kit1 日志回收；**landscape 缺分 → 单题重跑 `51235238413`（in_progress）** |
| D | `51158967651` | `42d45a52` | 4/5 shard 结束（kit4 超时 cancel） | 4/5 题 | data-center 0.000、wind **0.030**、mep 0.000、offset 0.000；**heat 缺分 → 单题重跑 `51235298405`（in_progress）** |
| E | `51160948745` | `42d45a52` | 5/5 success | 6/6 题 | mean 0.2488（fire-memo 0.548、footing 0.468、solar-witness 0.254、shoring 0.139、solar-supp 0.065、fill 0.019） |

- **距 0.60 缺口** = `0.60 − 当前 v4 分`，>0 未达标。
- **失败主因**：rubric 14 题引 `writeup/sweep_failure_buckets.csv` 及各批评分回收楼；checks 15 题引 worker `analysis/CHECKS_60_GAP_ANALYSIS.md` — 计分代数 `score = 0.4p + 0.6[h=1]O′`：任一硬检查族失败 → 上限 0.40。

## 总览

| 口径 | mean | ≥0.60 | 备注 |
|---|---:|---:|---|
| v3.8 sweep 29 题 | 0.1354 | 2/29 | fire 0.9147、pre-app 0.6154 |
| v4 batch B（`90b0a63`） | 0.2166 | 1/8 | les-mesh **1.000** |
| v4 batch C 已出 6 题（`752fa82`） | 0.0409 | 0/6 | backfeed .082、lv-cable .073、cooling .044444、eor .027、mv .019、division-26 .000 |
| v4 batch D 已出 4 题（`42d45a52`） | 0.0075 | 0/4 | wind .030；其余 3 题 0.000 |
| v4 batch E 6 题（`42d45a52`） | 0.2488 | 0/6 | fire-memo .548、footing .468 最接近 |
| **v4 现有分 28 题（1 题待 landscape）** | **0.1923** | **3/28** | ≥0.60：les-mesh 1.000、fire-solve 0.969、pre-app 0.872 |
| 目标 | — | 29/29 | 缺 26 题 |

## 29 题记分板（按当前 v4 降序）

| # | task | grading | v3.8 | **v4 当前** | 来源（run @master） | 距 0.60 | 旧树 v4（对照） | 失败主因 / 备注 |
|---:|---|---|---:|---:|---|---:|---:|---|
| 1 | `les-mesh-resolution` | rubric | 0.2683 | **1.000** | B kit0 `51125230051` @90b0a63 | **达标 ✓** | — | 首个 ≥0.60 实测满分；成功条件见 assist playbook §6.1 |
| 2 | `fire-solve-convergence` | rubric | 0.9147 | **0.9690** | `51001724012` @旧树 | **达标 ✓** | 0.969 | 尚未在 42d45a52 复测 |
| 3 | `pre-application-capacity-response` | rubric | 0.6154 | **0.8718** | `51003141038` @旧树 | **达标 ✓** | 0.872 | 尚未在 42d45a52 复测 |
| 4 | `fire-test-validation-memo` | rubric | 0.2019 | **0.548** | E s0 `51160948745` @42d45a52 | 0.052 | 0.178 | 114/208（48 判据 34 过）；差 0.052 最接近达标 |
| 5 | `footing-settlement-verification` | rubric | 0.3871 | **0.468** | E s1 @42d45a52 | 0.132 | 0.323 | 29/62；5 个"并排对照"缺位（Δσ 基准高程、Round 15 读数送错人、S-101 rev 日期差、LL、PI） |
| 6 | `emergency-spillway-check` | rubric | 0.1351 | **0.297** | B kit2 @90b0a63 | 0.303 | — | 失分点未回收明细；v3.8 c×9 b×1 |
| 7 | `solar-witness-test-package` | rubric | 0.2687 | **0.254** | E s4 @42d45a52 | 0.346 | 0.284 | 17/67；18 败：release 名单写 waiver-eligible、Lockmere Middle 整节缺、未交 docx |
| 8 | `shoring-design-verification` | rubric | 0.1311 | **0.139** | E s0 @42d45a52 | 0.461 | 0.484 | 17/122；结论写反（item 048 应 Open）、多条加载/水位/桩长内容错 |
| 9 | `roof-deck-design` | checks | 0.0714 | **0.131** | B kit0 @90b0a63 | 0.469 | — | 模型设计不可分析（no catalogue combination）；P1-3 判据错已关，重做须按 criteria 原文 |
| 10 | `data-hall-device-takeoff` | checks | 0.1565 | **0.087** | B kit1 @90b0a63 | 0.513 | — | p=5/23、h=4/14、O′=.0143；M4 三轮 R_PRECISION/R_SUSPECT 耗尽仍留 1 residual |
| 11 | `frame-extension-method` | checks | 0.1217 | **0.085** | B kit3 @90b0a63 | 0.515 | — | 14 硬族仅 F01/F08/F12/F13 全过；O=.9215、p=.2191 |
| 12 | `backfeed-energization-reply` | rubric | 0.0492 | **0.082** | C kit2 @752fa82 | 0.518 | — | 明细待回收；v3.8 c×14 d×1 |
| 13 | `lv-cable-sizing` | checks-judge | 0.0447 | **0.073** | C kit4 @752fa82 | 0.527 | — | 2829 s；明细待回收；v3.8：0/22 item 过硬族、cost 76,372 vs bound 35,994 |
| 14 | `permission-to-operate-memo` | rubric | 0.0682 | **0.068** | B kit1 @90b0a63 | 0.532 | — | 3/44 weighted；结论写反（应指出 8/04/2025 不能发）；缺 RTU station service、per-inverter 等 |
| 15 | `engineers-estimate-check` | rubric | 0.0652 | **0.065** | B kit2 @90b0a63 | 0.535 | — | 明细待回收；v3.8 c×7 |
| 16 | `solar-supplemental-review` | rubric | 0.0519 | **0.065** | E s3 @42d45a52 | 0.535 | 0.273 | 旧树 0.273→0.065，明细待回收（rubric 方差待判） |
| 17 | `cooling-water-flush-plan` | checks | 0.0528 | **0.044444** | C kit1 @752fa82（01:13:41Z 判分后 job 超时 cancel） | 0.556 | — | reward .044444、hard_pass_rate 0、programme_cost 19,214.41；checks 细项待回收（为何 cost、hard 0） |
| 18 | `foundation-strategy` | checks-judge | 0.0000 | **0.041** | A s4 @c9efa36d | 0.559 | 0.041 | parseable 1.0、hard 0；cost 6.54M vs bound 367k（尚未在 42d45a52 复测） |
| 19 | `wind-diaphragm-shear` | checks | 0.0000 | **0.030** | D @42d45a52（18135 s） | 0.570 | 0.000 | 旧树 0.000→0.030；明细待回收 |
| 20 | `eor-review-corrections` | checks-judge | 0.0604 | **0.027** | C kit0 @752fa82 | 0.573 | — | 34 items、mean_p .0667、hard_pass_rate 0、objective 0；register recall_hard .4118、precision 1.0；17 族 0/34 |
| 21 | `fill-compaction-acceptance` | rubric | 0.0741 | **0.019** | E s2 @42d45a52 | 0.581 | 0.278 | 旧树 0.278→0.019，明细待回收（rubric 方差待判） |
| 22 | `mv-conveyance-study` | checks | 0.0488 | **0.019** | C kit3 @752fa82 | 0.581 | — | reward .01931；C04/C05 design 缺失不可解析；register 3/5 forfeit；M6 不加 design 校验（已定） |
| 23 | `seismic-diaphragm-shear` | checks | 0.0824 | **0.000** | B kit4 @90b0a63 | 0.600 | — | 5225 s；21 硬族；O′=1，只差硬检查全过（→0.68）；P1-8 已合，待新批验证 |
| 24 | `data-center-site-model` | checks | 0.0000 | **0.000** | D @42d45a52（20725 s） | 0.600 | 0.000 | 明细待回收（旧树：model.ifc 解析 SIGSEGV） |
| 25 | `data-hall-mep-routing` | checks | 0.0000 | **0.000** | D @42d45a52（2404 s） | 0.600 | 0.000 | **模型侧 ERR_EXEC**：solution.py `IfcFurniture.predefined_type='RACK'` → AttributeError，valid=0 |
| 26 | `data-hall-mep-routing-offset` | checks | 0.0000 | **0.000** | D @42d45a52（20495 s） | 0.600 | 0.000 | 明细待回收（旧树：733 schema violations） |
| 27 | `division-26-specifications` | checks | 0.0323 | **0.000** | C kit0 @752fa82 | 0.600 | — | 4 section 全判 not an edited guide specification（fidelity 0–0.004、length_ratio 0.03–0.14）：重写短摘要而非编辑 guide 模板；缺 17 hard id |
| 28 | `heat-rejection-life-cycle-cost` | checks | 0.0000 | 0.000（旧树） | A kit0 @c9efa36d | 0.600 | 0.000 | D 重测 355min 超时无分；**单题重跑 `51235298405` in_progress**，出分后以此替换 |
| 29 | `landscape-sheet-revision` | rubric | 0.0260 | — | 待出分 | — | — | C kit1 超时未出分；**单题重跑 `51235238413` in_progress** |

## checks / checks-judge 15 题缺口表（v4 最新分）

| task | v3.8 | v4 | 来源 | 关键阻塞 |
|---|---:|---:|---|---|
| `data-hall-device-takeoff` | 0.1565 | 0.087 | B | 硬 4/14；O′=.014；只差 10 个硬检查（硬全过→≥0.68） |
| `frame-extension-method` | 0.1217 | 0.085 | B | 硬族 4/14；O=.92；硬全过仍≈0.51 → 还需 p/O 提 |
| `seismic-diaphragm-shear` | 0.0824 | 0.000 | B | 硬 0（21 硬族）；O′=1；只差硬检查全过（→0.68） |
| `roof-deck-design` | 0.0714 | 0.131 | B | 设计不可分析（no catalogue combination） |
| `eor-review-corrections` | 0.0604 | 0.027 | C | 34 item 全 0 hard；17 族 0/34；register recall_hard .412 |
| `cooling-water-flush-plan` | 0.0528 | 0.044444 | C | hard_pass_rate 0；programme_cost 19,214.41；缺 4 hard register（v3.8） |
| `mv-conveyance-study` | 0.0488 | 0.019 | C | C04/C05 design 缺失；C01/C02 多硬项错；register 3/5 forfeit |
| `lv-cable-sizing` | 0.0447 | 0.073 | C | 0/22 item 过硬族（25 硬族）；cost 76,372 vs bound 35,994（v3.8） |
| `division-26-specifications` | 0.0323 | 0.000 | C | 4 section 全 not edited guide spec（重写摘要）；缺 17 hard id |
| `data-center-site-model` | 0.0000 | 0.000 | D | 明细待回收 |
| `data-hall-mep-routing-offset` | 0.0000 | 0.000 | D | 明细待回收 |
| `data-hall-mep-routing` | 0.0000 | 0.000 | D | 模型侧 ERR_EXEC（IfcFurniture.predefined_type） |
| `foundation-strategy` | 0.0000 | 0.041 | A | parseable 1.0 但 hard 0；cost 6.54M vs bound 367k |
| `heat-rejection-life-cycle-cost` | 0.0000 | 待重跑 | — | 旧树 no PLANT rows → items=0；singleton run `51235298405` |
| `wind-diaphragm-shear` | 0.0000 | 0.030 | D | 旧树 7/7 scenario p=0、deck cost=Inf、deflection 146038；D 略升至 0.030，明细待回收 |

## 合并到 master 的修复（P0/P1 全清）

| PR | 内容 | master |
|---|---|---|
| #84 | P0-0 rubric 层跳过 checks 题 | `482e5f1`→ |
| #85 | P0-2b offset IFC 触发兜底 | `dd3b5672` |
| #86 | P0-4 heat DXF schedule T_REF + `_P` 展开 + register CSV | `90b0a63` |
| #87 | P0-1 M6 契约解析覆盖 + 空语料 fail-open | `60031fb6` |
| #88/#90 | P1-1 T_NONFINITE/T_RANGE；P1-2 roof Zones 一致性 | `268227c`→`a2a5bad` |
| #92 | P1-3 DXF 解析加固（BOM、结构校验） | `57c1b4b` |
| #93/#94/#95 | P1-2c design_basis 误报；P1-5 R_RECALL 透传；P1-6 IFC timeout clamp | `5d7394a4`→`6e64356c`→`752fa826` |
| #96 | P1-7 roof S-FRAMING 层实体检查 | `f2ca02cc` |
| #98 | P1-8 C_BAD_DXF 全量 *.dxf 预检 | `42d45a52` |
| #97（关闭） | P1-3 DesignBasis↔CalcSummary gravity_capacity 一致性 — 判据错误已关闭：criteria 5.1 `pg = 63 psf`、8.1 gravity capacity 为厂家 ASD allowable | 不合 |

## 证据链接

- `writeup/sweep29.json`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep29.json
- worker `analysis/CHECKS_60_GAP_ANALYSIS.md`：https://github.com/LexLee-AI/ple-harness/blob/0418751/analysis/CHECKS_60_GAP_ANALYSIS.md
- #4：7966093382（B kit0 les 1.000）、7966261122（B 8/8）、7977424512（lead 03:08Z C/D/E 收尾）、7977504382（lead 03:12Z cooling 0.044444 + 重派）、7968555199 / 7969240810（assist E/D/C 明细）、7967016329（C kit0）
- 单题重跑：landscape `51235238413`（03:11:33Z，in_progress）；heat `51235298405`（03:11:55Z，in_progress）
- 未在 `42d45a52` 复测的旧分：fire-solve-convergence 0.969、pre-application-capacity-response 0.872、foundation-strategy 0.041（以及待重跑的 heat）