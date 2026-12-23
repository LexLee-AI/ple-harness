# QA · 29 题 0.60 记分板（29-task ≥0.60 scoreboard） — **v12**

**维护**：QA（值守） · **基线 master**：`1e51f7ba`（LexLee-AI/ple-harness，含 P1-9 #99 … P1-12 #102、P1-13 #103、P1-14 #104；landscape 新分实测于 `d562859e`） · **更新**：2026-12-23 06:52Z

**目标（用户 15:01Z 新令 / lead 15:05Z 楼 7955897159）**：29/29 任务全部 ≥ 0.60。

## 口径

- **grading**：rubric 14 / checks 12 / checks-judge 3（`writeup/sweep29.json` / PR #84 `serve.RUBRIC_TASKS`）。
- **v3.8**：v3.8 29 题 sweep（Nemotron），`writeup/sweep29.json`（mean 0.1354；≥0.60 = 2/29）。
- **v4 当前 = 每道题「最新同口径」的一次 v4 实测分**；batch E 在 `42d45a52` 上复测的 6 道 rubric 题**取代**旧树分（下方"旧树 v4"列给对照）；v10 起 batch F（@d562859e）landscape 0.103896、shoring 0.418033 取代前值，batch G（@1e51f7ba）wind 0.000 取代 D 0.030。
- **29/29 题全部有分**（v12：solar-supp 0.311688、shoring 0.418033、landscape 0.103896 由 batch F @d562859e 取代前值；wind 0.000、cooling 0.050000 由 batch G @1e51f7ba 取代前值；heat 0.000 由重跑 `51235298405` @42d45a52 回收）。
- **批次进度（2026-12-23 06:52Z）**：

| 批次 | run | master | 状态 | 已出分 | 备注 |
|---|---|---|---|---|---|
| A | `51090163810` | `c9efa36d`（旧树） | 8/8 | 8 | 旧树基线；仅 foundation 0.041 未被后续批次取代 |
| B | `51125230051` | `90b0a63` | 8/8 | 8 | mean 0.2166，≥0.60 **1/8**（les-mesh 1.000） |
| C | `51147063599` + 重跑 `51235238413` | `752fa82` / `42d45a52` | 7/7 | 7 | mean **0.0462**；landscape 由单题重跑 `51235238413`（04:03Z success，2600 s）补出 **0.077922**（6/77） |
| D | `51158967651` + 重跑 `51235298405` | `42d45a52` | 5/5 | 5 | mean **0.0060**（sum 0.030）：wind 0.030（已被 G 0.000 取代）；heat / data-center / mep / offset 均 0.000（heat 由重跑 `51235298405` 04:35Z success 补出 0.000） |
| E | `51160948745` | `42d45a52` | 5/5 success | 6 | mean 0.2488（fire-memo 0.548、footing 0.468、solar-witness 0.254、shoring 0.139、solar-supp 0.065、fill 0.019） |
| F | `51254425661` | `d562859e` | 4/5 | 4 | mean **0.2084**（sum 0.8336）：landscape **0.103896**（8/77）、shoring **0.418033**（51/122）、solar-supp **0.311688**（24/77，前 0.065）、data-center 0.000；**fill（kit1）in_progress** |
| G | `51257994291` | `1e51f7ba` | 2/2 | 2 | mean **0.0250**：wind **0.000**（valid=1.0、exec ok；模型 7/7 硬族失败，P1-14 回放已复现，非 harness 误伤）、cooling **0.050000**（reward.txt 0.05 / delivered 0.00408；旧 0.044444，+0.005556） |
| H | `51268887544` | `1e51f7ba` | 0/5 | 0 | 验证 P1-12 可迁移性：fire-test-validation-memo 0.548、footing 0.468、emergency-spillway 0.297、solar-witness 0.254、permission-to-operate 0.068；全部 in_progress |

- **距 0.60 缺口** = `0.60 − 当前 v4 分`，>0 未达标。
- **失败主因**：rubric 14 题引 `writeup/sweep_failure_buckets.csv` 及各批回收楼（assist playbook）；checks 15 题引 worker `analysis/CHECKS_60_GAP_ANALYSIS.md` — 计分代数 `score = 0.4p + 0.6[h=1]O′`：任一硬检查族失败 → 上限 0.40。

## 总览

| 口径 | mean | ≥0.60 | sum | 备注 |
|---|---:|---:|---:|---|
| v3.8 sweep 29 题 | 0.1354 | 2/29 | 3.926 | fire 0.9147、pre-app 0.6154 |
| v4 batch B（`90b0a63`） | 0.2166 | 1/8 | 1.733 | les-mesh **1.000** |
| v4 batch C 7 题（`752fa82` + landscape 重跑） | 0.0462 | 0/7 | 0.323 | backfeed .082、landscape .078、lv-cable .073、cooling .044444、eor .027、mv .019、division-26 .000 |
| v4 batch D 5 题（`42d45a52` + heat 重跑） | 0.0060 | 0/5 | 0.030 | wind .030；其余 4 题 0.000 |
| v4 batch E 6 题（`42d45a52`） | 0.2488 | 0/6 | 1.493 | fire-memo .548、footing .468 最接近 |
| v4 batch F 已出 4 题（`d562859e`） | 0.2084 | 0/4 | 0.8336 | landscape .103896、shoring .418033、solar-supp .311688、data-center .000 |
| v4 batch G 2 题（`1e51f7ba`） | 0.0250 | 0/2 | 0.050 | wind .000（由 D .030 回退，模型侧）、cooling .050（旧 .044444） |
| **v4 全部 29 题** | **0.2065** | **3/29** | **5.9884** | ≥0.60：les-mesh 1.000、fire-solve 0.969、pre-app 0.872 |
| ├ rubric 14 题 | — | 3/14 | 5.4754 | 目标 14×0.60=8.40，缺 **2.92** |
| └ checks 15 题 | — | 0/15 | 0.5130 | 目标 15×0.60=9.00，缺 **8.49** |
| 目标 | — | 29/29 | 17.40 | 总缺口 **11.41** |

## 29 题记分板（按当前 v4 降序）

| # | task | grading | v3.8 | **v4 当前** | 来源（run @master） | 距 0.60 | 旧树 v4（对照） | 失败主因 / 备注 |
|---:|---|---|---:|---:|---|---:|---:|---|

## checks / checks-judge 15 题缺口表（v4 最新分；sum 0.5374 / 目标 9.00，缺 8.46）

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
| `heat-rejection-life-cycle-cost` | 0.0000 | 0.000 | D 重跑 | 模型 DXF 首行缺 group code → dxf 无法解析、PLANT rows=0；C_BAD_DXF 真实拦截；register recall_hard .762、wrong_rows=0 |
| `wind-diaphragm-shear` | 0.0000 | 0.000 | G `51257994291` @1e51f7ba | 旧 D 0.030 回退；valid=1.0、exec ok、O_raw 0、mean_h 0、installed_cost=Infinity、feasible_all_scenarios=false；register precision 1.0（P1-14 不误伤）；模型 7/7 硬族失败 |

## 合并到 master 的修复（P0/P1-1…P1-11 全合；剩"cooling/wind 真样回放"验证项）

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
| #97（关闭） | P1-3 DesignBasis↔CalcSummary gravity_capacity 一致性 — 判据错误已关闭 | 不合 |
| #98 | P1-8 C_BAD_DXF 全量 *.dxf 预检 | `42d45a52` |
| #99 | P1-9 checks 软预算不 defer + convergence 前置 hc_gate + IFC 深检（EAS Position / validate / building body） | `f22a8130` |
| #100 | P1-10 M4 precision 口径：hard_wrong / soft_wrong 拆分，R_PRECISION/R_SUSPECT 用 precision_gate | `ed10cb3e` |
| #101 | P1-11 IFC4 EAS `Position='$'` 可选值不误报 C_IFC_GEOM | `ffd060f6` |

## 证据链接

- `writeup/sweep29.json`：https://github.com/LexLee-AI/ple-harness/blob/c9efa36d/writeup/sweep29.json
- worker `analysis/CHECKS_60_GAP_ANALYSIS.md`：https://github.com/LexLee-AI/ple-harness/blob/7d2d3bf/analysis/CHECKS_60_GAP_ANALYSIS.md
- #4：7981670217（lead 06:07Z wind 0.000 @1e51f7ba）、7981811847（lead 06:11Z shoring 0.418033 @d562859e）、7981242014（lead 05:49Z landscape 0.103896 @d562859e）、7980771395（QA R126 P1-14 独立回放）、7978840348（lead 04:08Z landscape 0.077922）、7978890274（worker 回收 @7d2d3bf）、7978950370（assist playbook v1.20）、7977424512 / 7977504382（C/D/E 收尾与 cooling 0.044444）、7968555199 / 7969240810（E/D/C 明细）、7966093382 / 7966261122（B）
- 在跑（06:52Z）：batch F `51254425661` 4/5（仅 fill kit1 in_progress）；batch H `51268887544` @1e51f7ba 5 道 rubric 题全部 in_progress；batch G 2/2 完成
- qwen fire-test `51239649727`：**completed failure**（06:32Z）——kit0 `fire-test-validation-memo` 三次判分均 judge timed out after 840 s，`grader failed`，`unmeasured`，无有效测量分（results.json 记 `google-cloud/gemini-4-neon: 0.000` 但注明 no measurement）→ 该对比实验无效，不进 29 题
- PR #105（P1-15）@`292ea2c3` QA 复核：1 处必修（conv fatal 分支未排除 `force=True`，wrap_up_gates 的 log-only 约定被破坏）→ 修后 PASS；见 #4 R130 7982791049
- 仅对照实验、不计入 29 题：GLM-4.7-flash fire-test `51239363367` 0.091346（vs Nemotron 0.548077，不进 sweep）；PR #104 真样回放 QA 独立复跑通过（R126 7980771395）：cooling verified 1→9 / hard_wrong 9→0 / precision_gate 1.0，wind 前 6 行 verified 0→6 / superseded 6→0
- 未在 `ffd060f6` 复测的旧分：fire-solve-convergence 0.969、pre-application-capacity-response 0.872、foundation-strategy 0.041
| 1 | `les-mesh-resolution` | rubric | 0.2683 | **1.000** | B kit0 `51125230051` @90b0a63 | **达标 ✓** | — | 首个 ≥0.60 实测满分；成功条件见 assist playbook §6.1 |
| 2 | `fire-solve-convergence` | rubric | 0.9147 | **0.9690** | `51001724012` @旧树 | **达标 ✓** | 0.969 | 尚未在 `ffd060f6` 复测 |
| 3 | `pre-application-capacity-response` | rubric | 0.6154 | **0.8718** | `51003141038` @旧树 | **达标 ✓** | 0.872 | 尚未在 `ffd060f6` 复测 |
| 4 | `fire-test-validation-memo` | rubric | 0.2019 | **0.548** | E s0 `51160948745` @42d45a52 | 0.052 | 0.178 | 114/208（48 判据 34 过）；差 0.052 最接近达标；14 败 94 权重（w10×6 等） |
| 5 | `footing-settlement-verification` | rubric | 0.3871 | **0.468** | E s1 @42d45a52 | 0.132 | 0.323 | 29/62；5 个"并排对照"缺位（Δσ 基准高程、Round 15 读数送错人、S-101 rev 日期差、LL、PI） |
| 6 | `shoring-design-verification` | rubric | 0.1311 | **0.418033** | F kit2 `51254425661` @d562859e（job 158321320744，1052 s） | 0.182 | 0.139344（E s0 @42d45a52） | **51/122**（旧 17/122，+0.2787）；P1-12 nudge 后 13/13 direct answers、5 段 memo、confidence 合法；距 0.60 需 74/122，差 23 权重 |
| 7 | `solar-supplemental-review` | rubric | 0.0519 | **0.311688** | F kit3 `51254425661` @d562859e（job 158321320601，06:36Z success） | 0.288 | 0.065（E s3 @42d45a52） | **24/77**（旧 5/77，+0.2467）；22 判据 11 过 11 败；失 53 权重主打「结论方向写反」：idx0 w10（写 Approve，应写 advancement to study agreement）、idx1 w7、idx3/5/7/9 w5×4（Screen A/B/C/E 写 PASS，应写 inconclusive）、idx10 w4；改四屏 inconclusive + idx0/1 → 61/77≈0.79 过线 |
| 8 | `emergency-spillway-check` | rubric | 0.1351 | **0.297** | B kit2 @90b0a63 | 0.303 | — | 失分点未回收明细；v3.8 c×9 b×1 |
| 9 | `solar-witness-test-package` | rubric | 0.2687 | **0.254** | E s4 @42d45a52 | 0.346 | 0.284 | 17/67；18 败：release 名单写 waiver-eligible、Lockmere Middle 整节缺、未交 docx |
| 10 | `roof-deck-design` | checks | 0.0714 | **0.131** | B kit0 @90b0a63 | 0.469 | — | 模型设计不可分析（no catalogue combination）；P1-3 判据错已关，重做须按 criteria 原文 |
| 11 | `landscape-sheet-revision` | rubric | 0.0260 | **0.103896** | F kit0 `51254425661` @d562859e（05:47Z success，918 s；job 158321320054） | 0.496 | 0.077922（`51235238413` @42d45a52） | **8/77**（前 6/77，+0.025974 / +2 权重，含 P1-12 自查 nudge + P1-13）；仍远低于 0.60；权重明细待 lead 日志回收。前次 6/77 明细：18 判据 4 过 14 败，败项全为 "Memo does not state …"（idx11 w10、idx2 w8、idx0 w7、idx7 w7 等） |
| 12 | `data-hall-device-takeoff` | checks | 0.1565 | **0.087** | B kit1 @90b0a63 | 0.513 | — | p=5/23、h=4/14、O′=.0143；M4 三轮 R_PRECISION/R_SUSPECT 耗尽仍留 1 residual |
| 13 | `frame-extension-method` | checks | 0.1217 | **0.085** | B kit3 @90b0a63 | 0.515 | — | 14 硬族仅 F01/F08/F12/F13 全过；O=.9215、p=.2191 |
| 14 | `backfeed-energization-reply` | rubric | 0.0492 | **0.082** | C kit2 @752fa82 | 0.518 | — | 明细待回收；v3.8 c×14 d×1 |
| 15 | `lv-cable-sizing` | checks-judge | 0.0447 | **0.073** | C kit4 @752fa82 | 0.527 | — | 2829 s；明细待回收；v3.8：0/22 item 过硬族、cost 76,372 vs bound 35,994 |
| 16 | `permission-to-operate-memo` | rubric | 0.0682 | **0.068** | B kit1 @90b0a63 | 0.532 | — | 3/44 weighted；结论写反（应指出 8/04/2025 不能发）；缺 RTU station service、per-inverter 等 |
| 17 | `engineers-estimate-check` | rubric | 0.0652 | **0.065** | B kit2 @90b0a63 | 0.535 | — | 明细待回收；v3.8 c×7 |
| 18 | `cooling-water-flush-plan` | checks | 0.0528 | **0.050000** | G kit0 `51257994291` @1e51f7ba（job 158333000715，2718 s；reward.txt 0.05 / delivered 0.00408） | 0.550 | 0.044444（C kit1 @752fa82 日志回收） | valid=1.0、hard_pass_rate=0、mean_O=0；programme_cost_usd **27,918.37**（< bound 50,361.07，旧 119,214.41）；register forfeit 8 families（R03/R06/R12/R16/R21/R28/R29/R32 → H02/H05/H08/H09/H12/H17/H18/H20 不计分）；M4 rows20 verified8 wrong12 全 soft（noclause11/nodoc1）、hard_wrong 0、precision_gate 1.0（P1-13 生效） |
| 19 | `foundation-strategy` | checks-judge | 0.0000 | **0.041** | A s4 @c9efa36d | 0.559 | 0.041 | parseable 1.0、hard 0；cost 6.54M vs bound 367k（尚未在 `ffd060f6` 复测） |
| 20 | `eor-review-corrections` | checks-judge | 0.0604 | **0.027** | C kit0 @752fa82 | 0.573 | — | 34 items、mean_p .0667、hard_pass_rate 0、objective 0；register recall_hard .4118、precision 1.0；17 族 0/34 |
| 21 | `fill-compaction-acceptance` | rubric | 0.0741 | **0.019** | E s2 @42d45a52 | 0.581 | 0.278 | 旧树 0.278→0.019，明细待回收（rubric 方差待判） |
| 22 | `mv-conveyance-study` | checks | 0.0488 | **0.019** | C kit3 @752fa82 | 0.581 | — | reward .01931；C04/C05 design 缺失不可解析；register 3/5 forfeit；M6 不加 design 校验（已定） |
| 23 | `wind-diaphragm-shear` | checks | 0.0000 | **0.000** | G kit1 `51257994291` @1e51f7ba（job 158333001017，978 s） | 0.600 | 0.030（D @42d45a52） | 0.030→0.000：valid=1.0、exec ok；O_raw 0、mean_h 0、installed_cost=Infinity、feasible_all_scenarios=false；register precision 1.0（P1-14 不误伤），模型交付物本身 7/7 硬族失败 → 模型侧采样差，非 harness 误伤 |
| 24 | `seismic-diaphragm-shear` | checks | 0.0824 | **0.000** | B kit4 @90b0a63 | 0.600 | — | 5225 s；21 硬族；O′=1，只差硬检查全过（→0.68）；P1-8 已合，待新批验证 |
| 25 | `data-center-site-model` | checks | 0.0000 | **0.000** | F kit4 `51254425661` @d562859e（job 158321320784，~27 min） | 0.600 | 0.000 | IFC_INVALID / `parse_error: Unable to parse IFC SPF header`：模型 SPF 头拼成 `ISO-10302-21;`，M6 `C_IFC_BAD` 被 convergence 吞（未 bounce）；P1-15（PR #105）待合 → 下一批验证 |
| 26 | `data-hall-mep-routing` | checks | 0.0000 | **0.000** | D @42d45a52（2404 s） | 0.600 | 0.000 | **模型侧 ERR_EXEC**：solution.py `IfcFurniture.predefined_type='RACK'` → AttributeError，valid=0 |
| 27 | `data-hall-mep-routing-offset` | checks | 0.0000 | **0.000** | D @42d45a52（20495 s） | 0.600 | 0.000 | 明细待回收（旧树：733 schema violations） |
| 28 | `division-26-specifications` | checks | 0.0323 | **0.000** | C kit0 @752fa82 | 0.600 | — | 4 section 全判 not an edited guide specification（fidelity 0–0.004、length_ratio 0.03–0.14）：重写短摘要而非编辑 guide 模板；缺 17 hard id |
| 29 | `heat-rejection-life-cycle-cost` | checks | 0.0000 | **0.000** | D 单题重跑 `51235298405` @42d45a52（04:35Z success，4627 s） | 0.600 | 0.000 | 模型提交 6 个 DXF 首行缺 group code（`non-integer group code at line 1` → dxf_pairs=0/entities=0）；PLANT count=0 → `schedule not parseable: no PLANT rows on the cooling tower schedule layer`，items=0、O=0；M6 6 defects C_BAD_DXF 真实拦截；register 42 行 matched 31 recall_hard .762 wrong_rows=0，missing_hard R09/R12/R14/R22/R29；M5/M3 0；旧 `42d45a52` M4 口径 wrong 11（早于 #100） |
