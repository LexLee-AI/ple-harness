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
