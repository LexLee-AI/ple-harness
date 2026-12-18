# Final QA Checklist — PLE / Kaggle submission（final commit 冻结后执行）

- **Owner**: QA session `38461066311196674`（分支 `agent/qa`，目录 `qa/`）
- **触发条件**: 总指挥在 issue #4 宣布 **final commit**（最后一次 `commit_artifacts=true` 的 run 已完成、`RESULTS.md` / `writeup/` 已合并、仓库冻结）之后
- **原则**: 本清单只读验证；不改 `master`、`writeup/`、`artifacts/`、`serve.py`、`RESULTS.md`、workflow。发现问题立刻在 #4 报，不自行修
- **禁止**: QA 不点最终 **Submit**（由总指挥点）；不派 workflow；不跑评测
- **当前状态（2026-12-18 07:28 UTC，终验完成）**: `origin/master` = **`2e1fb7aaf4b6973af81b75313ed226eac91b1be1`**（final，clean worktree）；run 13 `50241293502` 合规 artifacts 已提交为 `951bb6c`（父 `269a4c1`），final `2e1fb7a` 仅回退 dev guard + 更新 RESULTS。**QA 结论：GO（0 阻断，1 条非阻断 warning `harness changed after artifacts`；`kit check` 因本机无 Docker 未跑，已披露）**。详见 §H 与 `qa/qa_report_draft.md` §13。

约定变量（按实际路径替换）：

```bash
export REPO_DIR=/path/to/ple-harness          # 已 checkout 到 final commit
export PLE_KIT=/path/to/ple                   # 官方 google-research/ple 的本地克隆（含 kit/ 与 eval/）
export FINAL_SHA=$(git -C "$REPO_DIR" rev-parse HEAD)
printf '%s\n' "$FINAL_SHA"
```

## A. Final commit 与仓库冻结（先做，失败即停）

- [ ] **A1 — SHA 是 40 位十六进制**：`printf '%s' "$FINAL_SHA" | grep -Eq '^[0-9a-f]{40}$'`
- [ ] **A2 — 这是“最后一次 artifacts run 的提交”**：向总指挥确认 final commit = 最后一次 `commit_artifacts=true` 的 run 产出的 `manifest.harness.tree` 对应的提交；之后 `RESULTS.md`/`writeup/` 没有再改动导致树变（若有 warning 必须评估）。
- [ ] **A3 — origin/master 与本地一致**：`git -C "$REPO_DIR" fetch origin && test "$(git -C "$REPO_DIR" rev-parse origin/master)" = "$FINAL_SHA"`；工作区干净 `test -z "$(git -C "$REPO_DIR" status --porcelain)"`。
- [ ] **A4 — 根目录必备文件**：`submission.yaml`、`serve.py`（或 `harness.py`）、`LICENSE`（Apache-2.0/MIT）、`artifacts/manifest.json` 均存在。
  ```bash
  cd "$REPO_DIR"
  ls -l submission.yaml serve.py LICENSE artifacts/manifest.json
  head -n 5 LICENSE   # 确认 Apache-2.0 或 MIT
  ```
- [ ] **A5 — 声明模型合法且一致**：`submission.yaml` 中 `model_api` 是 11 个官方 `google-cloud/<id>` 之一（当前预期 `google-cloud/glm-5.2`），无 `model_base_url`：
  ```bash
  grep -nE '^(name|model_api|model_base_url):' submission.yaml
  ```
- [ ] **A6 — 没有 `agent/artifacts-recover` 的旧 `artifacts/` 混入**：`artifacts/` 来自声明模型 `google-cloud/glm-5.2` 的新 run，而不是 branch `agent/artifacts-recover`（旧 DeepSeek artifacts；COLLAB/合规已判定永不提交）。

## B. 官方工具链与 artifacts 合规

在官方 `ple` kit 根目录执行（如果 `kit validate` 不存在，按本机 `ple` 版本等价命令执行并记录）：

```bash
cd "$PLE_KIT"
uv run python -m kit validate "$REPO_DIR"
uv run python -m kit check "$REPO_DIR"
uv run python -m kit artifacts "$REPO_DIR"
```

- [ ] **B1 — `kit validate`**：输出 `ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2)`（或最终声明模型）且无 error。
- [ ] **B2 — `kit check`**：exit 0，无阻断项；确认运行模式与部署要求一致（host_mode=true 的代理路由已在 workflow 验证；若 check 输出 `egress`/`artifacts` 警告，逐条记录并给总指挥裁决）。
- [ ] **B3 — `kit artifacts`**：exit 0，输出 `N of 29 dev tasks usable` 且 N ≥ 1；**不能**是 `no artifacts folder: 0 of 29 dev tasks usable, 29 missing` / `REFUSED`。
- [ ] **B4 — `verify_artifacts.py`（若 `agent/fixes` e2b2ac6 已合入 master 或可只读调用）**：
  ```bash
  cd "$REPO_DIR"
  python3 fixes/verify_artifacts.py .   # 期望 exit 0
  ```
  不能跑脚本时人工逐条确认它检查的 5 项：
  - [ ] A `submission.yaml` 的 `model_api` 属于 `google-cloud/*`
  - [ ] B `artifacts/manifest.json` 的 `harness.model_api` == 声明的 `model_api`
  - [ ] C 每个 task 的 `tree` == `manifest.harness.tree`（列出 stale tasks 必须为空）
  - [ ] D `manifest.harness.dirty == false`
  - [ ] E 每个 task payload 存在且非空
- [ ] **B5 — 数量与体积限制**（竞赛：`artifacts/` ≤ 512 MiB、≤ 10,000 files，不含 Git LFS/symlink）：
  ```bash
  find artifacts -type f | wc -l
  du -sb artifacts
  find artifacts -type l
  git ls-files artifacts | head
  ```
  期望：文件数 ≤10,000；总大小远低于 512 MiB；无 symlink；artifacts 文件由 git 正常跟踪（无 LFS 指针）。
- [ ] **B6 — 单文件体积 / 仓库卫生**：仓库单文件 ≤5 MB，figures ≤1 MB（COLLAB 规则）：
  ```bash
  find . -path ./.git -prune -o -type f -size +5M -print
  find artifacts -type f -size +5M -print
  find writeup/figures -type f -size +1M -print
  ```
- [ ] **B7 — 无密钥入库**：无 `local.env`、无 API key / token / cookie / `gho_` / `sk-` 等 secrets；workflow 里只使用 `${{ secrets.* }}`；`submission.yaml` / `serve.py` 无硬编码 key。
- [ ] **B8 — 测试**：`tests/test_harness_v3.py` 8/8 + `tests/test_review_fixes.py` 9/9 = 17/17（在带依赖的环境，如 `uv run`）；`git log -1 --stat` 确认 final commit 不含脏改动/大日志。

## C. Writeup 内容终检（static，对最终合并后的 `writeup/WRITEUP.md`）

- [ ] **C1 — 40 位 SHA 清零占位符**：
  ```bash
  cd "$REPO_DIR"
  grep -RInE 'TODO|e18045c|PLACEHOLDER|FINAL_SHA' writeup assist/writeup_v35 2>/dev/null | head -n 40
  ```
  交付给 Kaggle 的 Project Description 中不得含 `TODO`、`e18045c` 或任何旧短 SHA；描述第一行是完整 `$FINAL_SHA`。

  **总指挥 14:15 已定口径（不再需要“先问总指挥”）**：最终 40 位 SHA **只写入 Kaggle Project Description 第一行**；repo 文本在 artifact run（`commit_artifacts=true`）之前定稿，run 后**不再回填 repo**，避免 `manifest.harness.tree` 变旧（`harness changed after…`）和 SHA 自引用。因此 repo 内 `writeup/WRITEUP.md` L3/L82 的 `e18045c` 是 v3.6 harness 版本号、可保留；但 `writeup/KAGGLE_PACK.md` L24 的 `TODO` 与 L27 的候选 `e18045c7854804bde446276cf9bfe76570197b3c` **必须在粘贴前替换为最终 40 位 SHA**（由总指挥/assist 在操作时处理），严禁把 TODO 或候选值贴进 Kaggle。QA 终验核对：repo 无回填动作、描述第一行是 `$FINAL_SHA`、粘贴文本无 `TODO`/`e18045c`。
- [ ] **C2 — 字数（硬限 2000；总指挥 13:48 决策：按最严口径执行）**：

  **三种口径（都先去掉 `<!-- 合并说明 -->` 注释和末尾 `---`；本地脚本保守地保留 H1，比真正 Project Description 多约 19 词）**
  - **A — 空白分隔**：`len(body.split())`。来源：Kaggle staff 讨论帖（“standard word count assessments (words separated by a space)”）。最宽松。
  - **B — 表格展开（`|`→空格）**：`len(body.replace('|', ' ').split())`。模拟富文本把 Table 1 渲染成真表格后每个单元格算词。**这是团队的本地硬 gate**（总指挥 13:48）。
  - **C — 正则字母数字词**：`re.findall(r"[A-Za-z0-9]+(?:['’\-./][A-Za-z0-9]+)*", body)`。只做参考，不单独作 gate。

  **取舍 / 判定规则**
  1. 本地 gate：**B ≤ 2000**，目标 **≤ 1950** 留余量；B > 2000 直接 FAIL（A 再低也不算过）。
  2. 最终事实：**Kaggle Project Description 编辑器实时计数器**。粘贴后实时计数必须 ≤ 2000，且目标留 10+ 词；实时计数 > 2000 即 FAIL，即使 A/B 都低。记录实时计数截图/数值。
  3. 91408db 已把 Table 1 改为图片 `figures/run_table.png`（不占词数）；Table 1 若上传图库会变成第 4 张图（需按 `KAGGLE_PACK` 的说明或确认表单是否允许），不影响 3 张必填图。
  4. 任何新增（40 位 SHA 行、solar4/GLM 第 11 行、caption）后都重跑本项。

  ```bash
  cd "$REPO_DIR"
  python3 - <<'PY'
  import re
  for path in ['writeup/WRITEUP.md', 'assist/writeup_v35/WRITEUP.md']:
      try:
          s=open(path,encoding='utf-8').read()
      except FileNotFoundError:
          continue
      b=re.sub(r'<!--.*?-->','',s,flags=re.S).strip()
      b=re.sub(r'\n---\s*$','',b).strip()  # drop trailing hr, keep H1 conservatively
      A=len(b.split())
      B=len(b.replace('|',' ').split())
      C=len(re.findall(r"[A-Za-z0-9]+(?:['’\-./][A-Za-z0-9]+)*", b))
      print(path, 'A(whitespace)=',A, 'B(pipe->space, GATE)=',B, 'C(regex, ref)=',C)
  PY
  ```
  参考：`agent/assist` `91408db` = **A 1950 / B 1950 / C 1966**（含 H1 保守计；实际 Project Description 去 H1 为 1931，+1 行 SHA = 1932）；已满足最严口径与 ~1950 目标。若 final 稿加第 11 行/新文字，重新跑本项。
- [ ] **C3 — Title / Subtitle**：Title ≤80（当前 78）；Subtitle ≤140（当前 125）；与 `KAGGLE_PACK` 最终版一致且没有换行/截断。
- [ ] **C4 — 图件**：三张必填图（architecture / score-vs-cost / failure decomposition）全部在正文以 `figures/...` 引用，合并后文件存在且为**最新 v3.6 版**（非 master 旧图）；另有 `figures/run_table.png`（Table 1 内嵌图，3279×1300，~365 KB）也必须在合并后存在；全部 ≤1 MB；上传到 Kaggle 的三张必填图（+ 必要时 run_table 第 4 张）与正文相对路径指向的文件字节一致（`sha256sum` 比对）。
  ```bash
  ls -lh writeup/figures
  sha256sum writeup/figures/*.png
  # 期望 4 个 PNG：architecture, failure_decomposition, score_vs_cost, run_table
  ```
- [ ] **C5 — 封面**：`assist/cover_560x280.png`（560×280）上传到 Card and Thumbnail Image 槽位（不是只放 Media Gallery）。
- [ ] **C6 — 图序 / 图注 / caption**：图库上传顺序按竞赛列举顺序 **architecture → score-vs-cost → failure decomposition**（`KAGGLE_PACK` §3）；caption 跟文件走，正文编号保持 Figure 1（architecture）、Figure 3（score_vs_cost）、Figure 2（failure）；Table 1 = `run_table.png` 内嵌在 §2 末（正文 `![Table 1](...)` + Table 1 caption），不参与 3 张必填图编号；检查正文四张图都正确渲染、图号无错配。
- [ ] **C7 — Table 1 与 `RESULTS.md` 逐项一致**（最终版必须重跑；91408db 的 Table 1 是图片 `figures/run_table.png`，须逐行目检/OCR 核对，不能只看脚本）：
  - 行数 = RESULTS 中最终采用的 runs；未列的行在表注说明。
  - 每行 score（4 位四舍五入）、criteria、steps、wall s、total tokens = in+out、harness 短 SHA、模型标签均一致。
  - 历史坑：run 1 的 harness 以 `RESULTS.md` 为准（`bailian v4-pro`，不是 `deepseek-v4-pro`），除非 RESULTS 同步更正。
- [ ] **C8 — 失败分解口径一致**：若最终仍是 runs 4–10 的 7-run 口径，确认 §5 六桶仍为 `163+271+86+39+33+3=595`、`35+41+12+7+7+1=103`、百分比 27/46/14/7/6/1 与图一致，§6 洞察 2 已改为 **27%（163/595）**；若加了第 11 个 rubric run，必须重新生成 Figure 2 / §5 / §6 scope，不能保留“all / seven runs”的旧表述。
- [ ] **C9 — fair-play 披露**：TL;DR / §1 / §2 / §6.5 写明 `submission.yaml` 声明的 `google-cloud/glm-5.2`、in-job proxy 实际调用 SiliconFlow `zai-org/GLM-5.2`、dev judge 为 SiliconFlow `deepseek-ai/DeepSeek-V3.2`；若新增了 GLM-5.2 实际 run，worker/judge/host_mode/模型族数（“one model family”）随之更新，且不出现“worker and judge are DeepSeek-V3.2”覆盖 GLM worker 的句子。
- [ ] **C10 — 正文与 pack 一致**：最终把 `KAGGLE_PACK.md` 的 Project Description 与 `writeup/WRITEUP.md` 去 H1/去 HTML 注释/去尾部 `---` 后逐字比对；禁止正文未同步只改 pack；合并不带 `<!-- 合并说明 -->` 注释。
- [ ] **C11 — 拼写/格式抽查**：markdown 标题层级正常；无乱码/截断；**正文无 markdown 表格行**（Table 1 已是图片）；`![Table 1](figures/run_table.png)` 等四张图在 Kaggle 编辑器正常显示；无嵌套 HTML 注释或未渲染的 `![...](...)` 文本残留；`KAGGLE_PACK` 操作说明与最终图片版一致（旧表工具说明已在 master `8cd2b7e` / `6013754` 修掉，复核通过；最终稿若再改 pack 须重查）。

## D. Kaggle 表单 6 项 checklist（编辑器实际检查）

按 `assist/kaggle_submission_runbook.md` 实测表单；六项全绿 Submit 才会启用：

- [ ] **1. Basic Details** — Title 已填，≤80 字符（当前 78/80）。
- [ ] **2. Subtitle** — 已填，≤140 字符（当前 125/140）。
- [ ] **3. Card and Thumbnail Image** — 已上传 `assist/cover_560x280.png`，预览为 560×280 封面。
- [ ] **4. Submission Track** — 选中 *Main Track*（Competition track / PLE Writeup，按表单实际名称）。
- [ ] **5. Project Description** — 已粘最终正文；顶部第一行是完整 40 位 `$FINAL_SHA`；实时词数 ≤2,000；三张必填图 + `run_table.png`（Table 1）共 4 张图按正文位置插入并渲染；Table 1 图片正常显示；无 `TODO`/旧 SHA/HTML 注释。
- [ ] **6. Project Links** — 只填 `https://github.com/ijok86037-cyber/ple-harness`。

**表单六项之外的硬性项（竞赛必须满足）**：

- [ ] **D7 — Media Gallery**：三张必填图按 architecture → score-vs-cost → failure decomposition 上传为 3 张独立图，caption 正确（Figure 1 / 3 / 2）；若编辑器不允许正文内嵌未上传图片，则一并上传第 4 张 `run_table.png`（Table 1，inline 引用）；封面图另在 Card and Thumbnail Image 槽位。
- [ ] **D8 — Preview 复查**：点 Preview 查看渲染稿：SHA 在第一行、标题/副标题/封面正确、四张图（三张必填 + Table 1 图）均可见且清晰、Figure 1/2/3 编号与正文一致、Table 1 图未被裁切、词数仍 ≤2000。
- [ ] **D9 — 保存并回读**：Save Draft（或自动保存）→ 刷新页面重新打开同一 Writeup → 再确认六项、SHA、词数、图片仍在（防表单丢失）。
- [ ] **D10 — 谁点 Submit**：由**总指挥**确认并点击 Submit；QA 不代点。若总指挥授权点击，须再次在 #4 明示并记录时间。
- [ ] **D11 — 提交后确认**：Writeups 页状态为 **Submitted**（不是 Draft）；竞赛页顶部不再显示 “You haven't created a writeup yet”；保存提交 URL、提交时间、final SHA、截图路径；在 issue #4 回报。
- [ ] **D12 — 截止时间**：竞赛截止 2027-01-05 23:59 UTC（2027-01-06 07:59 GMT+8）；提交前确认系统时间远早于截止；未提交草稿不评分。

## E. QA 终验判定模板（结论 + 证据）

| 区块 | 结果 | 证据（命令输出 / 截图 / URL） | 阻断? |
|---|---|---|---|
| A. Final commit & freeze | PASS / FAIL | `FINAL_SHA=...`，worktree clean，必需文件 | |
| B. `kit validate/check/artifacts` | PASS / FAIL | `ok ...`，usable N/29，verify_artifacts exit 0 | |
| B. artifacts manifest / size / secrets | PASS / FAIL | counts, manifest checks | |
| C. Writeup static checks | PASS / FAIL | 词数、图 hash、表对比、SHA grep=0 | |
| D. Kaggle 6-item + Media gallery + preview | PASS / FAIL | 实时词数截图、状态 Submitted URL | |

**终验结论只能是**: `FINAL QA PASS — 0 blockers` 或 `FINAL QA FAIL — blockers: ...`（逐条附文件/行号/截图）。有任一阻断项时，不在 #4 报 PASS，不点 Submit。

## F. 快速回归（若最后一轮又改了文字）

1. 只改文字/图片但不动 `artifacts/` 或仓库树：先确认 `manifest.harness.tree` 是否因整树哈希变化触发 `harness changed after...` 警告（警告不拒，但应向总指挥报告并决定是否重跑/冻结）。
2. 若必须重跑 `commit_artifacts=true`：先确认余额 ≥ 单题预估花费；串行只跑 1 个任务；期间不推 `artifacts/` 或 `RESULTS.md`（避免 `git pull --rebase` 冲突）；跑完重新从 A 开始全清单。
3. 任何最终 SHA 变化后：重做 A1/A3、C1（所有 SHA 占位）、D5（描述第一行 + team line + §8）。

## G. 阶段性状态快照（2026-12-18 06:32 UTC，非终验结论）

### G.1 已完成的 QA 复核（只作基线，最终稿若变须重跑）

- **master = `8cd2b7e`**（PR #7 合并，父 `e733078`）：只改 `writeup/`；`WRITEUP.md` 与 `agent/assist@91408db` 正文一致（仅删末尾 `---` + `<!-- 合并说明 -->`）；无 `assist/` 路径、无合并说明残留；无 markdown 表格行。
- **词数（保守含 H1、去注释、去尾部 `---`）**：A 空白 **1950** / B 表格展开 **1950** / C 正则 1966；去 H1 实际描述正文 **1931**（H1 19 词），+1 行 SHA = **1932**；`KAGGLE_PACK` 描述正文 1931，`equal_body=True`。Title 78/80，Subtitle 125/140。
- **图件（sha256 与 `91408db` 5/5 相同，全部 <1 MB）**：
  - `architecture.png` `f6b19075c139c6e904e977450fb0ea7e616ab351477c0a6acf4811d67098c8c8` 3200×2520 / 877,291 B
  - `failure_decomposition.png` `a114f602c953d9028c290db83a112c94c3c782e935f6bd397fd699fdb5e21eb0` 3300×1600 / 473,855 B
  - `run_table.png` `c7e774b3c0c9ff9386f158e0b58ac625141832b18221d31759fb6190bbfff915` 3279×1300 / 364,610 B
  - `score_vs_cost.png` `2ae0dc1e3fa2c7bfe581a157945042d4a210446ddf9756ec93aac03a92a3c221` 3300×1240 / 367,832 B
  - `cover_560x280.png` `66219accd8fae32021f827b42f55abe2ab15779644c43f648dc32e89894501d0` 560×280 / 72,816 B
- **pack 状态**：旧“table tool / 8 columns / 11 rows”说明已删；§3 图库顺序 `architecture → score_vs_cost → failure_decomposition`；Table 1 为 `run_table.png` 图片、必要时第 4 张图库图；**仍含 L24 `TODO: 40-char SHA…` 与 L27 候选 `e18045c…`，粘贴前必须替换**。
- **master `artifacts/`**：空（`git ls-tree -d origin/master artifacts` 无输出；无 `dev artifacts` 提交）。

### G.2 solar4（`50228665200`）核对结果

- `success`；head `b22c8ed9d00daf2d7f8b3a85501ae71a78543836`（v3.4）；worker `openai-compatible/deepseek-ai/DeepSeek-V3.2`、judge `deepseek-ai/DeepSeek-V3.2`；`host_mode=false`；task `solar-supplemental-review`；score **0.090909**；**4/22 criteria、7.0/77.0 weighted**；**75 steps**；1590 s；tokens in **1,157,239** / cached **1,087,616** / out **25,462** = **1,182,701**；3 files（docx 39,258 B + 2 py）。
- **步骤 9 `Commit artifacts: completed skipped`**；master 仍 `8cd2b7e`，无污染、无需 revert。
- **合规判定**：v3.4 + DeepSeek + host_mode=false → **不是合规 artifacts run，不得恢复/合入 `artifacts/`**；仅可作为 `RESULTS.md` 第 12 行与 writeup 素材。若纳入 writeup 的 Table 1/§5/Figure 2，必须扩为 8 个 rubric run 重算六桶（或显式限定 runs 4–10）+ 重测词数。

### G.3 终验开始前必须解决（blockers / 待总指挥）

1. **合规 artifacts run 缺失**：需 `google-cloud/glm-5.2` + `host_mode=true` + `commit_artifacts=true`（建议 `footing-settlement-verification`）在 master 冻结期间串行跑完，workflow 自动推 `dev artifacts: …` commit；否则 A/B 终验无法开始。**余额风险**：总指挥 13:55 记录 ¥2.8625，assist 06:26 转述 14:15 巡检 ¥2.0684；fixes 估算相近 footing 配置需 ¥2.58–3.15 → 余额可能不足，且中途耗尽会导致 Run 失败、artifacts 不提交。QA 不派 workflow；由总指挥确认充值/硬 token cap/是否仍派。
2. **最终 40 位 SHA**：artifact run + master 冻结后由总指挥给出；只写 Kaggle Project Description 第一行；`KAGGLE_PACK` 的 TODO/候选值不得直接粘贴。
3. **solar4/GLM 是否入 writeup**：主会话未决；如入表须同步 §3/§5/§6.5/Figure 2/run_table/pack 并重测最严词数与图件哈希。
4. **Kaggle 表单实测**：6 项、实时词数、图库 3+1 图、Preview、Save Draft 后回读均待 final 稿。

**触发终验**：总指挥在 Issue #4 宣布 final commit（合规 artifacts run 完成且 master 冻结）后，QA 按 A→B→C→D 顺序从头执行；此前不改清单结论为 PASS。

## H. 终验结果 — `2e1fb7aaf4b6973af81b75313ed226eac91b1be1`（2026-12-18 07:28 UTC）

**最终判定：GO（可提交）— 0 阻断，1 条非阻断 warning；Kaggle 表单尚未实测。** 逐项见 `qa/qa_report_draft.md` §13；证据摘要：

| 区块 | 结果 | 证据 |
|---|---|---|
| A. Final commit & freeze | **PASS** | `FINAL_SHA=2e1fb7aaf4b6973af81b75313ed226eac91b1be1`（40 hex）= origin/master；clean checkout；commit 链 `269a4c1 → 951bb6c (dev artifacts) → 2e1fb7a`；final 仅改 `RESULTS.md` + `submission.yaml`，`writeup/` 零改动；`submission.yaml` model `google-cloud/glm-5.2`，无 model_base_url；无旧 DeepSeek artifacts 混入。A2 例外：final tree ≠ run tree（见 B2 warning），经评估为非阻断。 |
| B. `kit validate` / `kit check` / `kit artifacts` / `verify_smoke` / tests | **PASS（`kit check` 未运行）** | `kit validate` rc=0 `ok: lex-ple-harness, google-cloud/glm-5.2 (GLM 5.2); egress none`；`kit artifacts` rc=0 `accepted=true, problems=[]`，`1 of 29 usable, 28 missing`，`provenance: manifest=ok, dev_set=same, harness=changed, edited=[]`；`verify_artifacts.py` 5/5 PASS；`verify_smoke.py` 5/5 PASS（egress 17 allowed / 0 refused，serve model glm-5.2，results model google-cloud/glm-5.2）；17/17 单测 PASS。**`kit check` 未运行**：QA 云电脑无 Docker（`docker: command not found`），已披露，不声称通过。 |
| B. artifacts 卫生 | **PASS** | 5 files / 181,290 B / 无 symlink / 无 LFS / 无 >5 MiB；`artifacts/.gitignore`=`!*`、`.gitattributes` 为 kit 原样；manifest 未被手改；final_message/trajectory 与 run 13 日志逐字节一致，blob hash 匹配；无密钥。 |
| B2. warning | **非阻断（需接受）** | `the harness changed after these artifacts were made (changed since the run: RESULTS.md, submission.yaml)` → 官方 docs 分类为 “Warned about, then graded as it is”，非 refused；run 13 manifest 对应 `269a4c1`（含临时 dev guard），final 回退 guard。 |
| C. Writeup static | **PASS** | A 1950 / B 1950 / C 1966（含 H1）；去 H1 1931，+SHA 行 1932；Title 78/80，Subtitle 125/140；4 正文图 + cover 560×280（5/5 sha256 不变，均 <1 MB）；无 markdown 表格；pack 正文与 WRITEUP `equal_body=True`；图库顺序 architecture → score_vs_cost → failure_decomposition，Figure 1/3/2 对应正确。 |
| C1. SHA 填写 | **PASS（按 14307bb 分支）** | master `2e1fb7a:KAGGLE_PACK.md` L24 仍 TODO（总指挥决定不合分支；L27/L56/L135 保留旧短 SHA）；`agent/artifacts-sha` = `14307bb9db8414dd1e5a79dfc1eab0abc3afe04e`（基于 2e1fb7a，仅 1 行改动）把 L24 替换为 **`2e1fb7aaf4b6973af81b75313ed226eac91b1be1`**，核验 40 hex 且 == FINAL_SHA。粘贴 Kaggle 第一行必须取该分支行，不得用 master TODO 或候选 e18045c。 |
| D. Kaggle 6 项 + 图库 + Preview + Submit | **未实测（用户/总指挥）** | 本 QA 未登录 Kaggle 表单；需由总指挥/用户按 `KAGGLE_PACK` 粘贴、实时词数 ≤2000、上传 3 必填图 + run_table + cover、Save Draft 回读、Preview、最终 Submit。 |

**提交前硬条件**：① 第一行 40 位 SHA = `2e1fb7aaf4b6973af81b75313ed226eac91b1be1`（取 `14307bb` pack）；② 接受并披露 `harness changed` warning；③ **不再向 master 提交任何 commit**（否则 SHA 变）。**成绩说明**：dev artifacts score 0.000（1/29 usable，0 交付文件）；本 GO 只表示合规与材料验收通过，不表示得分为正。欠费 ¥0.9190 由用户决定，与本验收独立。

## I. Stage 2 门槛 / 约束清单与审计（2026-12-18 09:40 UTC，非 Stage 2 GO）

**完整清单见 `qa/STAGE2_QA_CHECKLIST.md`**（MR-1..MR-4 Minimum Requirements、S2-01..S2-12 容器/构建/协议/运行时、硬编码 SiliconFlow 审计、独立证据）。要点：

- **master 变动**：只读 fetch 发现 `origin/master` 已 FF 自 `2e1fb7a` 到 **`e5db1f1`**（= `agent/stage2-fixes`，09:37:04 UTC）；Stage 1 已提交 Writeup 首行仍是 `2e1fb7a…`，需总指挥确认并同步。
- **`e5db1f1` 静态/离线证据**：`kit validate` rc=0 `ok: lex-ple-harness, google-cloud/gemini-4-neon (Gemini 4 Neon); egress none`；`kit artifacts`（clean worktree）accepted=true、problems=[]、`ok=1 / empty=0 / refused=0 / missing=28`、warning 28 missing + harness changed（8+ 文件）；`test_stage2_env` 6/6 PASS（0.0.0.0:$PORT WS 1.46 s）、`stage2_smoke` OK（1.51 s、4 calls、model `gemini-4-neon`）、`test_harness_v3` ALL PASS、`test_review_fixes` 9 项 PASS；`uv` 模拟 install 15 packages（venv 26 MB + src 3.2 MB）。
- **硬编码审计**：`serve.py` 无 SiliconFlow/外部端点/key；`taskbridge.py` 与官方 sample 字节一致（仅 127.0.0.1 本地回调、绑 0.0.0.0:$PORT）；`submission.yaml` 1,973 B、`google-cloud/gemini-4-neon`、无 `model_base_url`；workflow 无 SiliconFlow/in-job proxy；官方 `key_lines()` 0 命中。旧 run 13 artifacts 的 `glm-5.2` 来源须替换。
- **Stage 2 阻断/待办**：① `kit check --rebuild --cancel-test` 未运行（无 Docker；需合法 `MODEL_PROXY_URL/KEY`，不得硅基流动）→ `ready to submit` 未取得；② `artifacts/` 1/29 usable、0 文件、28 missing，需免费合规路线 29 题重跑替换；③ Writeup 需按 29 题跨模型/失败分解/score-vs-budget 重写并重交新 SHA；④ `harness.py` 缺（`serve.py` 为官方入口且 validate 通过，待确认是否要薄入口）。
- **Stage 2 结论：NO-GO / 待补件**；红线未破（未调硅基流动、未 dispatch、未改 master/writeup/artifacts、未点 Submit）。
## J. Stage 2 dev 运行态审计 — `aed1ad5`（2026-12-18 10:30 UTC）

详见 `qa/qa_report_draft.md` §15。要点：

- **对象**：`master` = `stage2-artifacts` = `aed1ad5`（父 `e5db1f1`）；改动 = `submission.yaml` 1 行（dev 期 `model_api: google-cloud/gemma-4-26b`）+ `ple-kit.yml` 重写（自托管上游 LiteLLM，推 `stage2-artifacts`）。
- **PASS 证据**：`kit validate` → `ok: lex-ple-harness, google-cloud/gemma-4-26b (Gemma 4 26B A4B); egress none`；`kit artifacts` accepted=true / problems=[] / `1/29`；四个离线测试 rc=0；Actions run `50275846644`（aed1ad5, validate）success，`ple_run.log` 末行同上；workflow 无 SiliconFlow、secrets 仅 HF_TOKEN + LOCAL_MODEL_KEY、无硬编码 upstream；kit `model_endpoint()` 与 `-judge` 后缀逻辑与 workflow 路由吻合。
- **P1 门禁**：F1 头部注释仍 gemini-4-neon / 正文 gemma-4-26b（切回时四项同查）；F2 kit `docs/rules.md`(2026-11-09) 与竞赛页「本地模型生成后切目标模型不淘汰」冲突 → 需总指挥书面决策 + Writeup 披露 dev 模型/judge + 备选「最终仍声明 gemma-4-26b」。
- **P2 前置**：`LOCAL_MODEL_KEY` 未设置 → `check`/`eval` 会 fast-fail；`target_branch` 无 master 守卫；离线 validate 会检出 target_branch 需注意同步；`MODEL_API_KEY`（SiliconFlow 时代）secret 建议删除。
- **结论**：dev 运行态 PASS（可推进 B0），**最终提交态 NO-GO**。
- **可执行门禁**：`bash qa/stage2_gate.sh <clean-checkout>`（默认期望 `google-cloud/gemini-4-neon`）。对 `aed1ad5` 快照 = 12 PASS / 5 FAIL（G2/G3 模型未切回、G4 1/29、G6 缺交付、G8 `writeup/make_figures.py:108` 仍写 SiliconFlow 旧链路）；人工合规树 = 16 PASS / 1 FAIL（仅官方 kit 的 G4 因伪造文件判 empty/edited）。
