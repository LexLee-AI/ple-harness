# Kaggle 托管模型的 B 计划 runbook（Save Version → Save & Run All (Commit)）

> 用途：interactive 会话排队 60+ 分钟时的替代路径；也是"人不在电脑前"时的唯一可行路径。
> 事实来源：Kaggle 文档（notebooks / efficient-gpu-usage）+ 本机实测脚本 `kaggle_gemma4_server.sh`（v4）。

## 0. 一句话结论

**能跑，但必须 Internet ON。** commit（batch）会话给 GPU、给 12 h、没有 interactive 的 20–60 min idle 杀会话；
代价是**没有人能往里打字**——所有交互（拿 URL、看进度）都得靠"脚本自己上报 + 你远程读日志"。
**offline 模式对本方案不可行**：不是"下载麻烦"，而是 cloudflared 隧道本身要出网，关了 Internet 就没有 endpoint。

## 1. 与 interactive（当前 v2 用法）的逐条差异

| 维度 | interactive 会话 | Save & Run All (Commit) | 对我们的影响 |
|---|---|---|---|
| 时长 | 12 h，但 **idle 20–60 min 就结束** | **12 h，不受 idle 影响** | commit 更适合"起服务后干等 Actions 跑完" |
| GPU | 设置里选 T4×2 | 同样 T4×2，但要在 **Advanced Options → Run with GPU for this session** 勾上 | 不勾 = 纯 CPU 跑 26B，等于白跑 |
| 配额 | 30 GPU-h/周 | 同一份额度 | 一次 12 h commit = 24 GPU-h，**一周只够一次**，务必算好 |
| 出网 | 按 notebook 的 Internet 开关 | 同上（**不是**默认关） | 见 §2 |
| 日志 | 控制台实时 | **View Active Events → ⋯ → Open Logs in Viewer**（运行中可看，结束后写进版本） | 我这边浏览器掉登录，需要你代看或让我远程读 |
| 输入 | 可以手工补跑 cell、改 `%env` | **不能**，只能改代码再存新版本 | 所有参数必须写死在 cell 里（`LOCAL_MODEL_KEY`、`WORK`、`GGUF`） |
| 输出 | 无 | `/kaggle/working` 快照进版本（**20 GB 上限**） | 17 GB GGUF 放这里会把快照撑爆 → commit 用 `WORK=/tmp` |
| 取消 | Stop Session | 同样 Stop Session（View Active Events → ⋯） | 用完立刻停，别占配额 |

## 2. 离线模式到底行不行（逐条）

| 动作 | Internet ON | Internet OFF |
|---|---|---|
| `git clone llama.cpp` + `cmake`（编 llama-server） | ✅ | ❌ 直接失败 |
| `hf_hub_download` 拉 16.95 GB GGUF | ✅ | ❌ |
| 下载 `cloudflared` 二进制 | ✅ | ❌ |
| 建 quick tunnel（`cloudflared tunnel --url`） | ✅ | ❌ **必须出网到 Cloudflare 边缘** |
| GitHub Actions 连进来 | ✅ | ❌ 没地址 |

**结论**：离线只适合"模型与二进制全在 Dataset 里、且完全不需要对外暴露"的场景；**我们要暴露 → 必须 ON**。
如果关 Internet 是为了别的考虑（配额/验证），正确做法是**用 Dataset 挂 GGUF 省下载**，而不是关网。

## 3. 操作步骤（你点，我待命）

1. notebook 右上 **Save Version**。
2. 版本类型选 **Save & Run All (Commit)**。
3. **Advanced Options** → 勾 **Run with GPU for this session**（T4×2）。
4. 确认 Settings 里 **Internet: ON**、**Persistence: Files only**。
5. Save。之后在 **View Active Events → ⋯ → Open Logs in Viewer** 看进度。
6. 脚本跑到 `==== 5` 会打印 `UPSTREAM_URL=...`；若配了 `GH_TOKEN`（见 §4）会**自动写进仓库变量**，不用你复制。

## 4. 让 commit 模式"无人值守"的两处补丁（脚本已实现，`agent/artifacts-stage2`）

```python
# cell 1（第一格，先于脚本）
%env LOCAL_MODEL_KEY=<你定的那个 key>     # 与 gh secret LOCAL_MODEL_KEY 一致
%env WORK=/tmp                            # 别让 17 GB GGUF 进版本快照
# 可选：Kaggle → Add-ons → Secrets 里加 GH_TOKEN（repo 权限的 PAT），脚本会把 URL 写进
#       repo Actions 变量 UPSTREAM_URL；workflow 的 upstream_url 留空即回落到它。
```

- `GH_TOKEN` 只用来写一个变量，**不会**把 `LOCAL_MODEL_KEY` 或 key 发到任何地方；URL 写进 **Actions 变量**（非公开 issue），避免隧道地址外泄。
- 没配 `GH_TOKEN` 也能用：从 Open Logs 里复制 `UPSTREAM_URL` 给我。

## 5. 失败时的替代（按代价从低到高）

1. **GGUF 走 Dataset 挂载**（推荐，省 12–15 min/次）：
   交互会话里 `/kaggle/working/models/gemma-4-26B-A4B-it-UD-Q4_K_M.gguf` 已存在 → 用 `kaggle datasets create -p /kaggle/working/models`（或网页 New Dataset 上传），
   之后 cell 里 `%env GGUF=/kaggle/input/<dataset>/gemma-4-26B-A4B-it-UD-Q4_K_M.gguf`，脚本会跳过下载。
   同理可把编好的 `llama-server` 二进制塞进同一个 Dataset（`%env BIN=` 目前不支持，需复制到 `$WORK`）。
2. **只跑 cloudflared**：模型/二进制都在 Dataset、隧道单独起（`cloudflared tunnel --url http://127.0.0.1:8000`），把 URL 手动配给 `llama-server` 的 `--api-key` 说明写清楚——本质与 §4 相同，只是把"下载"环节彻底去掉。
3. **退回 interactive**：commit 排队同样可能久；interactive 一旦起得来，仍是最省心的（可随时改参数）。
4. **不用 Kaggle**：GitHub runner 纯 CPU 跑 26B q4 约 1–2 tok/s，29 题不可行，仅作记录。

## 6. 两条硬约束（别踩）

- **配额**：commit 一次占满 12 h 就是 24 GPU-h，一周 30 GPU-h 只够一次。**一次 commit 会话要把能跑的都跑完**（这也是 v5 逐题提交的理由：会话中途断了，已提交的题不白跑）。
- **Kaggle AUP**：条款把 "server farming" 和与 ML 数据科学无关的用途列为滥用。本用法仅限竞赛 eval 窗口，跑完 `Stop Session`，不要在公开 issue 贴隧道 URL。