# 最终验收 runbook（Stage 2 定稿时按顺序跑，约 10 分钟）

- 适用：总指挥宣布"最终 commit = C"之后
- 原则：全部只读；不改仓库、不 dispatch、不点 Kaggle Submit
- 记录：每步把命令与关键输出粘进 Issue #4 的终验评论
- **D-01（2026-12-19 07:10Z）**：声明模型已切回 `google-cloud/gemini-4-neon`（master `018016f`）。下文 `<声明模型>` = `google-cloud/gemini-4-neon`；artifacts 必须由 `model_alias=gemini-4-neon` 重跑导出（manifest 的 `harness.model_api` 必须等于它，否则 `verify_artifacts.py` B 项 FAIL）。终版成本账见 `qa/STAGE2_COST_LEDGER.md`（`qa/cost_account.py`）。

## 0. 取树

```bash
C=<最终 40 位 SHA>
rm -rf /tmp/final && mkdir -p /tmp/final
git -C <本地仓库> fetch origin --prune
git -C <本地仓库> archive "$C" | tar -x -C /tmp/final
cd /tmp/final && ls submission.yaml serve.py artifacts/manifest.json
```

## 1. 入口与构建（kit 必须 cd 进 kit 目录再 `-m kit`）

```bash
cd /home/user/Doubao/chats/38458675473057282/ple_hack/ple
.venv/bin/python -m kit validate /tmp/final
# 期望：ok: lex-ple-harness, google-cloud/<声明模型> (<显示名>); egress none
```

- `submission.yaml` ≤ 16 KiB：`wc -c /tmp/final/submission.yaml` ≤ 16384
- `model_api` 与头部注释一致；`serve:` 指向 `serve.py`

## 2. artifacts（29/29，权威口径）

```bash
.venv/bin/python -m kit artifacts /tmp/final --json > /tmp/final_artifacts.json
python3 - <<'PY'
import json; d=json.load(open('/tmp/final_artifacts.json'))
print(d['accepted'], d['problems'], d['counts'], d['provenance'])
PY
# 期望：True [] {'ok':29,'empty':0,'refused':0,'missing':0}
#       provenance={'manifest':'ok','dev_set':'same','harness':'same' 或 'changed(可接受)','edited':[]}
```

- 体量：`du -sb /tmp/final/artifacts` ≤ 512 MiB；`find /tmp/final/artifacts -type f | wc -l` ≤ 10000
- 单题：任一 `artifacts/<task>` ≤ 256 MiB 且 ≤ 2000 文件
- 卫生：`find /tmp/final/artifacts -type l` 空；`git -C /tmp/final grep -n 'filter=lfs'` 空
- 快速自检：`python3 /tmp/final/tools/verify_artifacts.py /tmp/final --expect-tasks 29` → 期望 `VERDICT: PASS`（终版**不许**带 `--allow-model-mismatch`，那是中间态开关；B 项须真过）
- 成本账：`python3 qa/cost_account.py /tmp/final/artifacts --expect-tasks 29`（list price $3/$15；终版 sweep 必记项见 `qa/STAGE2_COST_LEDGER.md` §4）

## 3. 离线测试（8 条）

```bash
cd /tmp/final
for t in test_harness_v3 test_review_fixes test_stage2_env test_llama_compat stage2_smoke llama400_smoke ctx400_smoke; do
  /home/user/Doubao/chats/38458675473057282/ple_hack/ple-harness/.venv/bin/python tests/$t.py >/dev/null 2>&1 && echo "ok $t" || echo "FAIL $t"
done
```

## 4. `kit check` 证据（必须是最终树 + 真模型）

- 找 head = C、`command=check` 的 run：`gh run list -R ijok86037-cyber/ple-harness -L 20 --json databaseId,headSha,conclusion`
- 期望 `success`，`ple_check.log` 末行 `ready to submit`，且阶段表 `model:` 的上游是声明的模型（不是替身）
- 若无此 run → **不可 GO**（check 只能在 CI 跑，本地无 Docker）

## 5. 门禁脚本一把过

```bash
bash qa/stage2_gate.sh /tmp/final google-cloud/<声明模型>
# 期望：pass=16 fail=0 或 1（仅 harness-changed/词数提示类）
```

## 6. Writeup（assist 稿）

- 三口径词数 ≤1950（`stage2_gate.sh` G7 会打印 raw/img/syntax，第四口径 hyphen-info 只作参考）
- 4 张正文图 + cover；`identify`/`python PIL` 核尺寸，cover = 560×280；每个 png < 1 MiB
- 首行 40 位 SHA == C；`writeup/KAGGLE_PACK.md` 里的 SHA == C
- 图题编号与正文顺序一致（Figure 1/2/3）
- 披露：dev artifacts 的 worker+judge 均为 `nvidia/nemotron-3.5-lightning-30b-a3b`（NVIDIA Build 个人 key，别名 `gemini-4-neon` / `gemini-4-neon-judge`）；声明模型 `google-cloud/gemini-4-neon` 只在官方 Stage 2 服务器运行；**不得**写「artifacts 由声明模型生成」；不得拿 `verify_artifacts` B 项当模型身份证据

## 7. 仓库卫生

```bash
grep -rIl --exclude-dir=.git -i 'siliconflow' /tmp/final || echo "clean"
git -C <本地仓库> ls-tree -r -l "$C" artifacts | awk '{print $4}' | sort -n | tail -1
```

## 8. 结论格式（贴 #4）

```
VERDICT: GO / NO-GO
commit: <C>
gate: pass=<n> fail=<n>（列出 FAIL）
kit validate: <原文一行>
kit artifacts: accepted=<..> problems=<..> counts=<..> provenance=<..>
kit check run: <run_id> <conclusion> <末行>
tests: 7/7 或列出失败
writeup: 词数=.. 图=.. SHA=..
blockers: <无 或 列表>
```
