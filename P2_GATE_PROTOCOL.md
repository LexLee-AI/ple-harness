# P2 GATE PROTOCOL（P2-04 预注册协议，CFEC）

- 版本：v1.3（2026-12-30，勘误：预注册 P2-05 自动 `output/model.ifc` IFC 复验路径、P2-06 四处 parseable 严格化（Python 语法、PDF 文本层、DOCX XML 良构、ZIP 根路径/额外成员）、P2-07 host grader provenance 最终绑定/fail 语义/状态写入错误升级及 P2-08 最终 IFC 读取异常 fail-closed；补齐 C1 代码树/协议/清单台账口径；门限/指标/预算定义不变；不改变 ON/OFF 对照、G2 门限与 650M/$2,500 硬停止线）
- 维护：lead；评审：QA、assist；批准：主协调（P2 方案与门限 2026-12-30 11:30 GMT+8 已批准）
- 依据：Issue #4 `8208053101`（P2 方案，CFEC）、`8208691470`（主协调批准与追加条件）、QA v60 scoreboard（`agent/qa-scoreboard` @ `5bc78b2b`，9/29，sum `8.967096257306`，mean `0.309210215769`）、assist 独立评审 `P2_independent_review_20261230.md`。
- 生效条件：本文件以 PR 合入 master，记录 merge commit 与文件 SHA256 后，方可运行第一次 C1/G2 run；首个 run 之后不得修改门限或指标定义（仅允许在首个 run 前发布勘误并记录 SHA/时间）。

## 1. 指标与定义（写死）

1. **29 题总体分**：29 道 dev 题各 1 次有效 measured run 的**无权平均**；unmeasured 记 0 分仅用于惩罚下限，但 G2 要求 `29/29 measured`、`unmeasured=0`。
2. **≥0.60 题数**：按未四舍五入的 `reward` 比较（`reward >= 0.60`）；不使用显示四舍五入值。
3. **硬判分题**：QA v60 中 checks 12 题 + checks-judge 3 题，共 15 题；rubric 14 题不计入“≥3 道硬判分题”。
4. **零分题**：`measured=true` 且 `reward == 0.0`（精确浮点零，不按 0.00 四舍五入）。
5. **基线与 delta**：v60 的 29 题 sum `8.967096257306`、mean `0.309210215769`、9/29 ≥0.60、8 零分；15 题硬判分 sum `0.527078168067`（mean 0.0351）；14 题 rubric sum `8.440018089239`（mean 0.6029）；跨模型 8 题基线 mean `0.1879825`。delta 一律用未四舍五入值报告（同时给绝对值与百分比）。
6. **measured 定义**：run 终态 completed/success，有可解析 `grade.json`/`reward`，judge/verifier 正常完成（非 timeout/非基础设施失败/非模型未启动）。
7. **成本口径**：prompt token = run 记录中 agent input tokens（含 cache 按原价、不折价）；completion/output token 单列；nominal cost = prompt/1e6×`$3` + completion/1e6×`$15`（**nominal list-price accounting**，来源 `writeup/cross_model_draft.md` 行 6：`$3/M prompt, $15/M completion`；真实 cash `$0`）；judge token 单列但不计入 agent prompt 门限；若结果字段缺失，该题记 unmeasured 并停止该轮新增 run。
   - **v1.2 分列口径（不改变门限）**：C1/G2 的最终成本门限（C1 平均 prompt ≤3.0M/题、G2 平均 ≤5.0M/题、单题 ≤10.0M、29 题总 nominal ≤`$520`、累计 ≤650M/≤`$2,500`）一律以 **run 记录中 agent input tokens（worker/agent 实际输入，含 cache）** 为准；`cfec_metrics.json` 的内部累计预算复用 `cum_prompt_tokens`（含 harness aux 与内部 verifier 的 token），用于运行时三段预算/硬停，不替代外层门限。台账与 48h 报告必须分列：worker/agent input、harness aux、内部 verifier、external judge token（external judge 不计入 agent prompt 与 nominal cost）。
8. **G2-CM 跨模型配对**：8 题 × 2 模型（`nvidia/nemotron-3.5-lightning-30b-a3b`、`qwen/qwen4-35b-a3b`），每模型 8 题 × 1 trial、CFEC ON；两模型各自 mean ≥0.25；两模型 mean 差 ≤0.10（未四舍五入，绝对值）；有效 measured 合计 ≥15/16 且每模型 ≥7/8；两个零分硬题各自至少 1 题非零（每一模型各自满足）。
   - **固定 8 题清单（v1.1 勘误补齐，与批准方案 Issue #4 `8208053101` 一致；首个 C1 run 前冻结）**：
     - 4 道 rubric：`solar-witness-test-package`、`permission-to-operate-memo`、`backfeed-energization-reply`、`footing-settlement-verification`；
     - 4 道硬判分：`wind-diaphragm-shear`、`data-hall-mep-routing-offset`、`roof-deck-design`、`data-hall-device-takeoff`。
   - **judge 口径修正**：当前 `ple-kit` dev workflow 的 `<alias>-judge` 指向与 worker 相同 upstream（candidate-as-judge）；因此不宣称“同一 judge”，统一写作**同一判分协议/同一 verifier 流程/同一 judge 调用与解析配置**，并在结果中披露 candidate-as-judge 混杂变量。若后续获主协调批准并接入独立固定 judge 端点，则改为固定 judge 并在 run 前记录端点与模型版本；不得把两者混写。

## 2. 预注册验收门（不事后降门）

### 2.1 C1（48h smoke，截止 2027-01-01 11:00 GMT+8）

- 代码前提：P2-01、P2-02、P2-03、P2-05（自动 IFC 复验）、P2-06（parseable hardening）、P2-07（provenance closure）、P2-08（最终 IFC 读取异常 fail-closed）每个 PR 均 QA PASS 且合并；本 P2-04 协议 v1.3 已合入；首次 C1 run 前记录冻结代码树 commit SHA / tree SHA、协议 v1.3 字节数与 SHA256、30 条缺陷集与 parseable 清单最终字节数与 SHA256，并全部记入 Issue #4 台账；首个 C1 run 前由 QA/assist 复核协议、缺陷集与 parseable 清单 SHA，并回读 ON/OFF 同树/同模型/同协议条件。首个 C1 run 后不得改 tracked 代码；仅允许在首个 run 前发布勘误并记 SHA/时间。
- 题目：`solar-witness-test-package`、`data-hall-mep-routing-offset`、`wind-diaphragm-shear`。
- **CFEC ON/OFF 同题同模型对照（主协调追加条件）**：以上 3 题，同一模型（dev worker，`nvidia/nemotron-3.5-lightning-30b-a3b` @ 同一 dev proxy / 同一树 / 同一预算与协议）分别跑 CFEC OFF 与 CFEC ON，共 6 次 canary runs（3 对，计入 ≤6 canary 预算）：
  - OFF：`CFEC_ENABLED=0`、`CFEC_EVIDENCE_ENABLED=0`、`CFEC_BUDGET_ENABLED=0`、`CFEC_IFC_FINAL_ENABLED=0`（完全保留旧行为，无 skeleton/revalidation/evidence/budget/IFC 扫描）；其余开关均不得改写旧行为。
  - ON（v1.2 写死并 v1.3 增补 `CFEC_IFC_FINAL_ENABLED=1`，全部 env 显式注入，不得依赖代码默认值）：
    - `CFEC_ENABLED=1`
    - `CFEC_SKELETON_ENABLED=1`
    - `CFEC_FINAL_REVALIDATION=1`
    - `CFEC_FINAL_MAX_BOUNCES=2`
    - `CFEC_EVIDENCE_ENABLED=1`
    - `CFEC_EVIDENCE_TRACE=advisory`（v1.2 明确：首个 C1 不使用 `strict`；assist 对严格模式下 xlsx audit / audit 异常 / 空 records 的缺口留作后续补丁，不在 C1 前静默切 strict）
    - `CFEC_EVIDENCE_PROMPT_CHARS=2200`
    - `CFEC_IFC_EXPRESS=0`（C1 默认关闭完整 EXPRESS 复验；若启用须先以新勘误写明并重记协议 SHA）
    - `CFEC_IFC_FINAL_ENABLED=1`（v1.3 写死；P2-05 自动 `output/model.ifc` 复验开关，受 `CFEC_EVIDENCE_ENABLED=1` 二次门控，OFF 臂已置 0）
    - `CFEC_BUDGET_ENABLED=1`
    - `CFEC_BUDGET_COMPLETE_PROMPT=2000000`
    - `CFEC_BUDGET_REPAIR_PROMPT=5000000`
    - `CFEC_BUDGET_HARD_PROMPT=10000000`
    - `CFEC_BUDGET_HARD_NOMINAL=30`
    - `CFEC_BUDGET_PROMPT_USD_PER_MTOK=3`
    - `CFEC_BUDGET_COMPLETION_USD_PER_MTOK=15`
  - **预算阶段与无进展口径（v1.2 按 QA #196 裁定写死，不改门限）**：`0–2.0M` explore；`2.0–5.0M` complete；`5.0–10.0M` repair-only（`5.0–8.0M` 与 `8.0–10.0M` 同为 repair-only，无独立 8M 阶段）；`≥10.0M` prompt 或 nominal ≥`$30` 硬停止。无进展停止按“连续 2 轮 observations defects 数不下降（**含持平或上升**）且 final artifact SHA256 不变”触发；触发后仅停止继续 repair（`cfec_gate` 返回 pass 不置 `cfec_pass`/`BIT_CFEC`），不代表 validator 通过或零缺陷。
  - **自动 IFC 复验与可审计路径（v1.3 预注册，写死；P2-05/P2-07/P2-08）**：CFEC final 自动链为 `serve.cfec_final_check()` → `cfec_evidence_check()` 之后调用 `cfec_ifc_final_check(res, wd)`；触发条件为 `CFEC_EVIDENCE_ENABLED=1` + `CFEC_IFC_FINAL_ENABLED=1` + `spec.status=compiled` + 候选 `output/model.ifc` 存在（spec 已声明 `.ifc` deliverable 时跳过，避免与 `audit_final` 双算）；`CFEC_IFC_FINAL_ENABLED` 代码默认 1 但仅随 `CFEC_EVIDENCE_ENABLED=1` 生效（OFF 臂显式 `CFEC_IFC_FINAL_ENABLED=0`）；validator 为 `cfec_evidence.revalidate_ifc_text`（`audit_ifc_artifact` 包装，`validator=cfec_evidence.revalidate_ifc_text`、`validator_version=revalidate_ifc_text/1`）；缺陷前缀为 `CFEC_IFC_ARTIFACT: E_IFC_* in output/model.ifc`，与 P1/P2 缺陷合并进 `cfec_revalidation` 的 `defects`，`ok` 联动；同一 `res` 写入 `cfec_revalidation.json` 与 `cfec_ifc_final.json`；逐 artifact 记录 `artifact_sha256`、`size`、`path`、`validator`、`validator_version`、原始 `codes`、`defects`、`baseline_ok`、`stats`、`express`、`trigger`；`defect_sources` 分账 `p1_structure/p2_evidence/p2_ifc/p2_state/total`；异常转 `CFEC_IFC_REVALIDATION_ERROR` 并令 `ok=false`（fail-closed）；`CFEC_EVIDENCE_TRACE=advisory` 下仍执行，`CFEC_IFC_EXPRESS=0` 时仅静态 `revalidate_ifc_text`；候选缺失时返回 `present=false`、`validated=false`、`status="missing_expected_product"`（带 validator/version/stats/trigger），不得记为 IFC PASS，由 host grader 的 `GRADER_MODEL_IFC_MISSING`/`GRADER_MODEL_IFC_INVALID` 兜底；`cfec_ifc_final.json` 写入失败须生成最终 defect `CFEC_IFC_STATE_WRITE_ERROR`、置 `res.ok=false`、写入 `res.state_write_errors` 并递增 `defect_sources.p2_state`，不得静默吞掉。
  - **Host grader 执行与 provenance（v1.3 预注册，写死；P2-06/P2-07/P2-08）**：MEP 的 `output/solution.py` 由 host grader 以 `python3 output/solution.py <output_ifc>` 执行（以实际任务 argv 为准），要求 exit code 0、写出非空 `output/model.ifc` 且通过 IFC 复验；失败记终态 defects：`GRADER_SCRIPT_EXEC_FAILED`（执行失败/非零退出）、`GRADER_MODEL_IFC_MISSING`（未写出/空 IFC）、`GRADER_MODEL_IFC_INVALID`（IFC 存在但基线复验不通过）；临时执行产物与最终交付 `output/model.ifc` 须分别绑定：`temp_output_path`/`temp_output_sha256` 与 `final_present`/`final_output_path`/`final_output_sha256`/`final_output_size`，`match` 仅当两者均存在且字节一致时为 true，不一致追加 `GRADER_MODEL_IFC_INVALID`，不得用临时哈希替代最终交付哈希；最终 `output/model.ifc` 存在但读取/哈希异常时须保留 `final_output_error`（P2-08：`final_present=true`、`match=null`、`failure_codes` 追加 `GRADER_MODEL_IFC_INVALID`、`ok=false`，`C_CFEC_GRADER_PROVENANCE` 使 gate 失败，不得仅记日志）；若 provenance 仅收到 `final_output_error` 而无 `final_output_path`，同样按 fail-closed 记 `final_present=false`、`failure_codes` 含 `GRADER_MODEL_IFC_INVALID` 并使 gate 失败；provenance 写入 `cfec_grader.json`（`schema_version=cfec-grader-provenance/1`、`script_path`、`script_sha256`、`command`、`exit_code`、`temp_output_path`、`temp_output_sha256`、`final_present`、`final_output_path`、`final_output_sha256`、`final_output_size`、`match`、`ifs_available`、`ifs_issues`、`baseline_ok`、`failure_codes`、`state_write_error?`、`gate_fail`、`gate_defects`、`ok`；旧 `output_path`/`output_sha256` 仅作临时别名），并在 `snap["ifc_run"]["provenance"]` 与 `info["ifc_run_provenance"]` 可回读；`provenance.ok=false`、`failure_codes` 非空或存在 `state_write_error` 时，`serve._hc_provenance_defects` 生成最终 defect `C_CFEC_GRADER_PROVENANCE` 使 HC/CFEC gate 失败，legacy `C_SOLUTION_*`/`C_IFC_*` 并行保留；`cfec_grader.json` 写入失败须重算 verdict 并进入 `info.state_write_errors`；内部 fallback 异常码为 `CFEC_GRADER_PROVENANCE_ERROR`（不占用三个文档化 `GRADER_*` 业务码白名单）；不得将夹具哈希记为真实 run 产物哈希；C1 台账须绑定脚本路径/SHA256、执行命令、退出码、临时/最终 IFC SHA256、`match`、`baseline_ok`、`gate_fail` 与 `gate_defects`。
  - **parseable 严格化（v1.3 预注册，写死；C1 条件 1 判定口径）**：
    - `.py`：CFEC 做语法解析（`compile`/AST，不只 `size>=120`），语法错 → `CFEC_BAD_SCRIPT`；CFEC 不执行提交脚本，执行与 IFC 产物验证归 host grader（上条）。
    - `.pdf`：不得仅查 `%PDF` magic；`/Encrypt` → `E_PDF_ENCRYPTED`；加密/损坏/无可解析文本层（至少 1 个非空文本块）→ `CFEC_BAD_PDF` detail 含 `E_PDF_ENCRYPTED` 或 `E_PDF_NO_TEXT_LAYER`。
    - `.docx`：必需部件 `[Content_Types].xml`、`_rels/.rels`、`word/document.xml` 均须 `ET.fromstring` 良构；失败 → `CFEC_BAD_DOCX` detail 含 `E_XML`。
    - `.zip`（wind `submission.zip`）：根成员精确等于 `lateral_schedule.xlsx`、`diaphragm_plan.dxf`、`constraint_register.xlsx`、`calculations.pdf`、`design_basis.md`；拒绝目录条目/嵌套/大小写变体/重复 → `CFEC_ARCHIVE_ROOT_MISMATCH`（base `C_ARCHIVE_ROOT_MISMATCH`），额外根成员 → `CFEC_ARCHIVE_EXTRA_MEMBER`（base `C_ARCHIVE_EXTRA_MEMBER`），缺成员 → `CFEC_ARCHIVE_MEMBER`；WIND-02 联合注入须同时检出 `CFEC_ARCHIVE_ROOT_MISMATCH` 与 `CFEC_ARCHIVE_EXTRA_MEMBER` 两码，**QA 接受两码出现在同一 obligation detail 中，不要求拆成两个独立缺陷对象；C1 断言语义为“任一最终 defect 字符串包含目标码”**；stray `dirs` 不得跳过根 manifest 检查。
  - 报告逐题 reward、可解析性、defects、prompt/output tokens（按 §1.7 分列）、steps、通过/失败原因，以及 ON−OFF 配对差（逐题与 3 题 mean）。
- **C1 通过条件（全过才继续）**：
  1) ON 3/3 生成可解析合法交付物（可被对应 parser/viewer 打开并通过 CFEC revalidation；并按 v1.3 parseable 严格化通过 Python 语法、PDF 文本层、DOCX XML 良构、ZIP 根 manifest 检查；MEP `solution.py` 另须经 host grader 执行 exit 0、写出非空 `output/model.ifc` 且通过自动 IFC 复验，provenance 记录 `gate_fail=false`/`gate_defects=[]`/`ok=true`；任何 `GRADER_SCRIPT_EXEC_FAILED`/`GRADER_MODEL_IFC_MISSING`/`GRADER_MODEL_IFC_INVALID`、`C_CFEC_GRADER_PROVENANCE`、临时/最终 IFC 哈希不一致或最终 IFC 读取/哈希异常均使条件 1 失败）；
  2) 预注册注入缺陷集 ≥27/30 被 CFEC validator 自动链检出（每任务 10 个：格式/字段/路径/数值/单位缺陷，共 30 个；**≥90%**，即至少 27 检出；v1.3 明确检出栈为 P1 structure + P2-05 自动 IFC 复验 + P2-06 parseable hardening + P2-07 provenance/状态汇总，目标 30/30，P1-only 不得宣称当前缺陷集通过；缺陷集文件与 SHA 在首个 C1 run 前记录）；
  3) ON 3 题平均 prompt ≤3.0M/题（agent input tokens，含 cache）；
  4) 6 次 run 全部有终态且可回读；基础设施失败（模型未启动、runner/网络/429 平台故障）允许预注册窄例外：记录 `infra_failed=true`，最多重试 1 次，不消耗新的 canary 名额（但计入 109 run 总上限与累计 prompt/nominal 台账；总名额已满则不得重试）；模型已开始的失败计为有效 run，不得重试同一树/同题以刷分。
- 任一条件失败：**C2 停损**，不重试同一树/同补丁、不临时加题特化规则、不降门；Issue #4 登记负结果并冻结 P2 分支。

### 2.2 G2（5d 主门，截止 2027-01-04 11:00 GMT+8）

全过才 PASS（任一项 FAIL 即停，不重试同树/同补丁）：
- 29 题 sweep（CFEC ON，同一冻结代码树，1 trial/题，29/29 measured、unmeasured=0）：mean ≥0.40；≥0.60 题数 ≥13/29 且至少 3 道硬判分题 ≥0.60；零分题 ≤4。
- 成本：平均 prompt ≤5.0M/题；单题 prompt ≤10.0M；29 题总 nominal cost ≤`$520`（formula §1.7）；29/29 measured。
- 跨模型 8×2 配对（§1.8）：两模型各自 mean ≥0.25；两模型差 ≤0.10；有效 measured ≥15/16；每个模型两个零分硬题中至少 1 题非零。
- 结构检查：`tools/cfec_structure_scan.py` `ok=true`、0 命中；无任务名/题号/固定输出分支；无 key/网络/付费 API；不改数据集/评测协议。
- 预算：现金 `$0`（仅 NVIDIA Build 免费 dev API + GitHub Actions）；累计 prompt ≤650M（硬停止线）；nominal ≤`$2,500`；run 总数上限 `109 = 87（≤3 次 29 题 sweep）+ 16（≤1 组 8×2 配对，ON 单臂）+ 6（≤6 次单题 canary，即 C1 3 题 × ON/OFF 两臂）`；不建 cron。**109 是 run 名额上限而非 entitlement**：650M prompt 与 $2,500 nominal 是累计硬停止线，任一先到即停止后续 run（哪怕 109 名额未用完）；C1 的 OFF 臂计入这 6 个 canary 名额；G2-CM 只跑 ON 单臂，G2 不另设 ON/OFF 配对子集（如要增加须先报主协调并重排预算）；29 题重导出（若 G2 PASS 后执行）计入累计 prompt/nominal 预算，单列台账。
- 首个 C1 run 前**冻结 30 个注入缺陷集文件与 parseable 格式清单**（每任务 10 个：格式/字段/路径/数值/单位缺陷；记文件字节数与 SHA256），由 QA 复核一致性；缺陷集不得包含任务答案值，只检验 CFEC validator 对注入缺陷的检出；v1.3 台账同时记录冻结代码树 commit/tree（含 P2-05/P2-06/P2-07/P2-08）、协议 v1.3 字节数/SHA256、30 条缺陷集与 parseable 清单最终字节数/SHA256、`cfec.py`/`serve.py`/`cfec_evidence.py`/`cfec_budget.py`/`tools/cfec_structure_scan.py` 等冻结文件 SHA256，以及 ON/OFF 同树/同模型/同协议回读证据（ON 3 runs 与 OFF 3 runs 均使用同一冻结树、同一模型与同一协议；C1 6 canary 未全部通过前不进入 29 sweep 或 8×2 配对）。

## 3. 48h 检查点报告与裁决（2027-01-01 11:00 GMT+8 前）

必须向 Issue #4 与主协调提交：
1) C1 全部结果（ON/OFF 6 runs）与 §2.1 判定；
2) **相对 v60 的可量化 delta**：
   - C1 三题 v60 基线：solar-witness-test-package `30/67=0.447761`、data-hall-mep-routing-offset `0.0`、wind-diaphragm-shear `0.0`；三题 sum `0.447761`、mean `0.149254`；报告 ON 三题逐题差与 mean delta、OFF 三题逐题差与 mean delta；
   - 若截至 48h 已有 29 题 sweep 中间结果/终态，报告相对 v60（9/29、sum `8.967096`、mean `0.309210`）的 sum/mean/≥0.60/零分 delta；若尚无完整 29 题结果，明确写“29 题 full-sweep delta 尚未可得”，不得用 C1 三题外推宣称 G2；
3) 明确裁决（三选一，按以下预注册规则）：
   - **继续**：C1 §2.1 四项全过，且按 C1 实测成本外推 29 题 sweep + 8×2 配对后仍在 650M prompt / $2,500 nominal / 109 run 硬上限内，且无预注册/运行阻断缺陷；
   - **调向**：C1 全部通过但「ON−OFF 三题 mean 差 ≤ 0」或「C1 ON 平均 prompt > 2.5M/题」或「按 C1 成本外推 29 题 sweep 会超过 $520 或 650M 硬停止线」；调向仅允许改实现/预算分配/题序，**不得降低 G2 门限或改指标定义**，最多 1 次；调向前须把修订方案报主协调批准并更新 Issue #4（新树须重新从 C1 跑，计入 6 次 canary 名额与 109 run 总上限及累计 prompt/nominal 台账；若剩余名额不足，必须报主协调批准修订预算上限并记勘误，否则按停止处理，不得超限运行）；
   - **停止**：C1 任一失败，或预算硬停止线已到，或发现数据/协议/硬编码绕过；按 C2 登记负结果，不重试同一树/同补丁。
4) 预算台账（累计 prompt/nominal/runs；按 §1.7 分列 worker/agent input、harness aux、内部 verifier、external judge token；外层 C1/G2 门限按 run-record agent input 回读，内部 `cfec_metrics.json` 的 `cum_prompt_tokens` 仅作运行时预算）。

## 4. 代码冻结与检查点

- **48h C1 通过后立即冻结候选代码树**（记录 commit SHA/tree SHA）；5d sweep/配对只读运行，不再改 tracked 代码；任何代码变更产生新树，必须重新预注册并从 C1 重跑（计入预算）。
- **5d G2（2027-01-04 11:00 GMT+8）**：QA 独立回读 29 题 sweep + 8×2 配对全部终态并裁决 PASS/FAIL；lead 汇总 Issue #4；主协调终核前不宣称 Stage 2 达标。
- **C3（截止 2027-01-06 07:59 GMT+8）**：Stage 1 冻结前不改 Kaggle 已提交正文/首行 SHA；任何 Kaggle 正文或首行 SHA 变更必须先报主协调批准。P2 未过 G2 不进 Stage 2 提交包。

## 5. `gemma-4-26b` 风险与 artifacts 重导出

- 风险当前保持 **OPEN/UNRESOLVED**；旧 `stage2-artifacts` @ `164c3be`（manifest 声明 `google-cloud/gemma-4-26b`）不得作为 model-identity 证据，不得用 `--allow-model-mismatch` 或代理别名冒充。
- 只有在 **G2 PASS** 且确认可访问真实 `google-cloud/gemini-4-neon` 上游（记录 upstream URL/模型 id/proxy 日志，费用归属已确认）后，才执行 29 题真实重导出：`model_alias=gemini-4-neon`、`commit_artifacts=false`、在最终冻结 P2 树运行；`target_branch` 不得用默认旧 `stage2-artifacts`；分波合并并 `tools/verify_artifacts.py --expect-tasks 29` PASS、`kit artifacts` 29/29 usable（WARN 原文留档，不写成 PASS）、notice 放 `artifacts/STAGE2_ARTIFACTS_NOTICE.md`（避免 F 项失败）。
- **内部 cutoff**：2027-01-05 12:00 GMT+8 前未完成 29/29 merge+verify+kit artifacts+notice，或 2027-01-05 18:00 前未完成最终冻结，则走 fallback：不提交 P2 artifacts、旧 `gemma-4-26b` 树不进最终提交包，Issue #4/writeup/README 明确写“无匹配模型 artifacts”。G2 FAIL 同样不重导、不提交。

## 6. 变更控制与边界

- 不重试 P1-84 同补丁；保留 Issue #4 `8201193154`、scoreboard v60、playbook v1.218 不动；P2 结果记入新分支 scoreboard v61（不改 v60）。
- 不调用外部付费/禁用 API；不改数据集/评测协议；不建 cron；新代码默认 CFEC OFF（`CFEC_ENABLED=0`）时不得改变旧行为；P2-05/P2-06/P2-07/P2-08 的 IFC/parseable/provenance/状态汇总严格化在 evidence OFF（`CFEC_EVIDENCE_ENABLED=0`、`CFEC_IFC_FINAL_ENABLED=0`）时不得触发或改写旧结果；P2 评测显式注入 `CFEC_ENABLED=1` 及 §2.1 ON/OFF env。
- 任何门限/预算/定义变更只能在首个 C1 run 前以勘误形式发布（记录 SHA、时间、批准），首个 run 后不得变更。
- 本协议文件 SHA256 与 merge commit 在第一个 C1 run 前由 lead 记录到 Issue #4；QA/assist 在 run 前复核协议与缺陷集 SHA。