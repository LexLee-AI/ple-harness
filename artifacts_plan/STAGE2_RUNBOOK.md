# Stage 2 运行手册（2026-12-18 定稿口径）

> ⚠️ **SUPERSEDED — 历史记录（2026-12-19, D-01）**：本手册是 gemma-4-26b Route-A 时期的定稿；
> 下表「声明模型 / 上游权重 / 目标分支」以及 §1–§3 的命令（Kaggle llama-server、shards=5、
> 合并 shard 的旧脚本）均已过期。现行口径：`submission.yaml` 声明
> `google-cloud/gemini-4-neon`（D-01），见 `analysis/WIN_PLAN.md` §3 与
> `.github/workflows/ple-kit.yml` 头注释；权威看板是 issue #4。以下仅作历史留档。

> 读者：总指挥 / 任何接手的人。所有数字都能在 issue #4 里找到对应 run 号。

## 0. 已定的口径

| 项 | 值 | 依据 |
|---|---|---|
| 声明模型 | `google-cloud/gemma-4-26b`（**不切回** `gemini-4-neon`） | 裁决 G-H 路线 A，comment 7838343285 |
| 上游权重 | Gemma 4 26B A4B，GGUF Q4_K_M（16.95 GB） | 自托管，Kaggle T4×2 |
| 目标分支 | `stage2-artifacts` | 29/29 后再合 master |
| artifacts 归属 | 必须来自声明模型 | `tools/verify_artifacts.py` 强校验 |

## 1. 三条已验证的链路（都不花钱）

| 链路 | 证据 run | 结论 |
|---|---|---|
| Docker 29.4.2 构建 + serve 起监听 + smoke | `50277671015` | `ready to submit`, rc=0 |
| serve 容器 → 宿主 LiteLLM | 同上 `egress.log` | `allowed POST host.docker.internal:4000` |
| **judge 容器 → 宿主 LiteLLM** | `50279656136` | 26 组 `allowed/closed`，`bytes_up/down` 非零；`proxy.log` 见 `172.19.0.2` |

复现自检（6 分钟）：
```
gh workflow run ple-check-local.yml -R ijok86037-cyber/ple-harness --ref master
# 想连 judge 一起验，加 -f tasks="footing-settlement-verification"
```

## 2. Kaggle 会话：卡死 vs 排队

`Draft Session Starting…` 持续十几分钟且**电源按钮 title 是 `Start session`** = 孤儿请求，不是排队。
复位三步（Settings 菜单是 MUI，`bu.click` 对它无效，必须 `elementFromPoint` + `mousedown/click`）：

1. `Settings → Accelerator → None` → badge 变 `Draft Session off (run a cell to start)`
2. `Settings → Accelerator → GPU T4 x2` → 弹窗点 `Turn on GPU T4 x2`（页面会写 `You have 30 hours remaining`）
3. `Run All`

## 3. 模型起来之后（一次命令跑完 29 题）

```bash
# 1) 从 Kaggle 输出里抄 KEY 和 UPSTREAM_URL
gh secret set LOCAL_MODEL_KEY -R ijok86037-cyber/ple-harness --body "<KEY>"

# 2) 五路并行跑 29 题（每 job 约 6 题，墙钟从 ~13 h 压到 ~3 h）
gh workflow run ple-kit.yml -R ijok86037-cyber/ple-harness --ref master \
  -f command=eval -f shards=5 -f trials=1 -f attempts=1 \
  -f commit_artifacts=false \
  -f upstream_url="<https://xxx.trycloudflare.com/v1>"

# 3) 合并 5 个 shard 的 artifacts 并推 stage2-artifacts
bash /tmp/ple_merge.sh <run_id>

# 4) 验收（必须 29/29 + 模型一致才 PASS）
uv run --offline python -m kit artifacts /path/to/ple-main
python3 tools/verify_artifacts.py /path/to/ple-main
```
`commit_artifacts=false` + 上传 artifacts 树，是为了避免 5 个 shard 同时 push 打架；合并由 `ple_merge.sh` 一次提交。

## 4. 失败桶（拿到数据后跑的）

`analysis/failure_buckets.py`（assist，`agent/assist-analysis@7d239dc`）→ 29 题六桶分解 + 图 3。

## 5. 已知坑

- `tools/verify_artifacts.py` 旧版把 1/29 判 PASS（已修，`41aaaaa`）；现在 C2 要求 manifest 覆盖 29 题、E 要求每题都有 payload。
- `kit check` 的 `model` 阶段只测连通性，**不校验模型身份**：拿 3B 顶替 gemma 照样 PASS。所以「kit check 通过」≠「声明模型已验证」。
- `mcp` 那步的 WARN 在 3B 上是模型能力问题（写成了工具名 `apps__secret_word`），不是 relay bug；26B 上要复核。
- Colab / aistudio 在本机浏览器网络不可达（`ERR_TIMED_OUT`），拿不到 Google 免费 key，别再试。