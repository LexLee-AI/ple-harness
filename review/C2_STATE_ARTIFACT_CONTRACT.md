# C2 CFEC 状态产物双通道契约（2026-12-30）

本文件固定 B2-1 两条通道的 canonical 路径、schema 与门禁字段，供 QA 独立回读。

## 1. 目录型交付物：`.ple_state/`

- canonical 路径：`<deliverable-root>/.ple_state/<state-file>.json`
- manifest：`<deliverable-root>/.ple_state/cfec_state_manifest.json`
- schema：`cfec-state-manifest/1`
- 顶层与逐文件记录必须含：`files`、`export_ok`、`missing`、`errors`、`files_found`；逐文件含 `trial`、`source_log`、`path`、`size`、`sha256`、`chunks`。
- `export_ok=false` 当四份文件任一缺失或写失败；`missing` 列出缺失文件名，`errors` 列出原因。
- 单文件交付物不能带 `.ple_state` 侧车，改走日志 marker 通道。

## 2. 单文件交付物：日志 marker 还原

- 原始日志：`<run>/agent/lex-ple-harness.txt`（真实行可带 `harness: ` 前缀）。
- marker：`CFEC_STATE_JSON_BEGIN name=<file> sha256=<hex> size=<n> chunks=<n> seq=<i>/<n> b64=<chunk> CFEC_STATE_JSON_END`，每行 `<20000` 字符，chunk 为 12000 b64 字符。
- 还原路径：`<artifact>/cfec_state/<trial>/<state-file>.json`
- manifest：`<artifact>/cfec_state/<trial>/cfec_state_manifest.json` 与顶层汇总，schema `c2-cfec-state-manifest/1`。
- 顶层与每 trial 必须有 `export_ok`、`missing`、`errors`、`files_found`；逐文件 `trial/source_log/path/size/sha256/chunks`。
- 语义：ON 启用标记存在但四份缺任一或校验失败 ⇒ `export_ok=false`、非零退出；OFF 无 marker ⇒ `export_ok=true`、`status=off_no_marker`；四份齐全且 SHA/size/chunks/JSON 全过 ⇒ `export_ok=true`、`status=ok`。

## 3. 同名 manifest 的差异

两条通道都会产生名为 `cfec_state_manifest.json` 的文件，因此以路径区分：

- `.ple_state/cfec_state_manifest.json`：serve 侧目录镜像，schema `cfec-state-manifest/1`。
- `cfec_state/<trial>/cfec_state_manifest.json`：extractor 侧还原清单，schema `c2-cfec-state-manifest/1`。

二者不互相覆盖；QA 回读时按路径选择，不能用一种 schema 解释另一种。

## C2 回读补充（2026-12-30 第二轮）

- `.ple_state/cfec_state_manifest.json`（serve）与 `c2/cfec_state/cfec_state_manifest.json`
  （extractor）同名不同路径；两份顶层与每个 trial 都带 `export_ok`、`missing`、`errors`。
- extractor 逐文件记录 `trial`、`source_log`、`path`、`size`、`sha256`、`chunks`；同一 name
  出现多个完整 marker 组时在 `conflicts` 记录全部组并选最新，不静默丢弃；最新组不完整直接失败。
- `CFEC_STATE_ARTIFACTS=1` 但 `/` 目录写失败或原始 state 写失败会进入 manifest `errors` 并令
  `export_ok=false`；部分 root 失败会回写其余 root manifest，避免同 run 两份 manifest 口径不一致。
- 单文件任务由 `agent/lex-ple-harness.txt` 的 `harness: CFEC_STATE_JSON_BEGIN ... END` 还原；
  workflow 的 C2 state 上传显式 `include-hidden-files: true`，`if-no-files-found: error`。
- 任务未声明/未投递任何 `.ifc` 时，`cfec_ifc_final.json` 写 `status="not_applicable"`，不把
  “无 IFC 任务”误判为 IFC 缺失；声明或投递 `output/model.ifc` 的任务缺失时写
  `CFEC_IFC_FINAL_MISSING` 且 `res.ok=false`，由 CFEC gate fail-closed。
- 30 条台账顶层 `fixture_root_sha256` 与 `temp_dir_manifest_sha256` 同链，`frozen_defect_spec`
  固定冻结 v3 文档 52,219 B / SHA256 `5cbc489b...1047d`；`code_commit` 缺失时 `main` 直接返回 2，
  不生成可被误读为 PASS 的台账。
