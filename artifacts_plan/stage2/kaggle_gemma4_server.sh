#!/usr/bin/env bash
# =====================================================================
# Kaggle Notebook 服务器脚本 — Gemma 4 26B A4B (GGUF Q4_K_M) + llama.cpp
# ---------------------------------------------------------------------
# 在哪跑：Kaggle Notebook（Settings: Accelerator = GPU T4 x2；Internet = On；
#         Persistence = Files only）。把本文件内容贴进一个 cell（%%bash）执行。
# 它做什么：
#   1. 生成 LOCAL_MODEL_KEY（打印出来 → 总指挥 `gh secret set LOCAL_MODEL_KEY`）
#   2. 构建 llama.cpp 的 llama-server（CUDA，sm_75 = T4）
#   3. 下载 unsloth 的 gemma-4-26B-A4B-it-UD-Q4_K_M.gguf（16.95 GB）
#   4. 启动 llama-server（0.0.0.0:8000；--alias gemma-4-26b；-c 262144；KV q8_0）
#   5. 起 cloudflared quick tunnel（免账号 https），打印 UPSTREAM_URL
#   6. 冒烟：/v1/models + 一条流式 tool-call 请求（docs/local-models.md §4）
#   7. 心跳循环保持 interactive session 存活（12 h 硬上限；interrupt 停）
#
# 命名约定（2026-12-18 总指挥裁决 v3：不搞别名冒充）：
#   - 本脚本的 llama-server 用上游名 `gemma-4-26b`（--alias）。
#   - dev 阶段 submission.yaml 的 model_api = `google-cloud/gemma-4-26b`；GitHub
#     Actions job 里的 LiteLLM 代理把公开名 `gemma-4-26b` 与 `gemma-4-26b-judge`
#     （= eval/run.py 给 judge 追加的 -judge）都映射到 `openai/gemma-4-26b` @ 本隧道。
#   - 所以 manifest 如实记 gemma-4-26b；29/29 跑完后由总指挥在 master 把
#     submission.yaml 切回 `google-cloud/gemini-4-neon`（规则允许，至多 1 条非阻断
#     harness-changed 警告；Writeup 如实披露本地 Gemma 4 26B 自托管 + 本地 judge）。
#
# 上下文为什么是 262144：
#   dev 阶段 submission.yaml 的 env（沿用 master e5db1f1 的 env 块）:
#   MAX_OUTPUT_TOKENS=65536, COMPACT_AT_TOKENS=200000, REASONING_EFFORT=high。
#   本地必须能装下 ~200k 的 prompt，否则 serve.py 会频繁走 context-full 强制压缩。
#   Gemma 4 max_position=262144；KV 缓存 q8_0 量化后 ~5.6 GB（fp16 要 11.2 GB），
#   16.95 GB 权重 + 5.6 GB KV ≈ 22.5 GB < 2×T4 = 32 GB。
#   llama-server 默认复用前缀 KV（prompt cache），追加步只 prefill 新增后缀。
#
# 注意：
#   - 每次新 Kaggle 会话隧道 URL 都会变：把新打印的 UPSTREAM_URL 填进
#     `gh workflow run ... -f upstream_url=...`。
#   - **为什么必须设 `-n 16384`（关键，2026-12-18 实源核实）**：serve.py 发的是
#     `max_completion_tokens`（serve.py:1248 `self.token_limit="max_completion_tokens"`），
#     而 llama-server 的参数表只认 `max_tokens` / `n_predict`
#     （tools/server/server-task.cpp 的映射表）；`max_completion_tokens` 被**静默忽略**，
#     于是 slot 回落到 `params_base.n_predict`（server-context.cpp:2328
#     `slot.n_predict_max = task.params.n_predict != -1 ? ... : params_base.n_predict`）。
#     不设 `-n` 时它默认 -1 = "生成到上下文满"（262144 tok）→ 单步可能跑几十分钟。
#     设 `-n 16384` 后每步上限 16k（历史均值 455 tok/步，够宽松），单步最坏 ~11 min。
#   - Gemma 4 官方 chat template：`enable_thinking | default(false)`；仍显式传
#     `{"enable_thinking":false}` 双保险（若某版 GGUF 模板默认 true，不关会让
#     tool-call 落进 reasoning_content，而 serve.py 读 tool_calls）。
#   - 若 llama.cpp 某 flag 不认，以 `/kaggle/working/llama-server --help` 为准。
# =====================================================================
set -euo pipefail

ALIAS="${ALIAS:-gemma-4-26b}"                       # 上游名：LiteLLM 的 openai/<这个>
GGUF_REPO="${GGUF_REPO:-unsloth/gemma-4-26B-A4B-it-GGUF}"
GGUF_FILE="${GGUF_FILE:-gemma-4-26B-A4B-it-UD-Q4_K_M.gguf}"   # 16.95 GB；更快可换 UD-Q3_K_XL（12.91 GB，但 200k ctx 不变）
CTX="${CTX:-262144}"                                # Gemma 4 上限；要装下 COMPACT_AT_TOKENS=200000 的 prompt
NPREDICT="${NPREDICT:-16384}"                       # 单步默认输出上限（见下「为什么必须设 -n」）
PORT="${PORT:-8000}"
WORK="${WORK:-/kaggle/working}"   # commit 模式可改 /tmp：/kaggle/working 每版本会被快照，17 GB GGUF 会拖慢保存
SUDO=""; if [ "$(id -u)" != 0 ] && command -v sudo >/dev/null 2>&1; then SUDO="sudo"; fi

echo "==== 0. GPU / disk"; nvidia-smi -L || { echo "NO GPU: set Settings → Accelerator = GPU T4 x2"; exit 1; }
df -h / /kaggle/working /tmp | tail -3

echo "==== 1. key (env LOCAL_MODEL_KEY > /tmp/local_model_key > new random)"
KEY="${LOCAL_MODEL_KEY:-}"
if [ -z "$KEY" ]; then
  KEY_FILE=/tmp/local_model_key
  if [ ! -f "$KEY_FILE" ]; then openssl rand -hex 24 > "$KEY_FILE"; fi
  KEY=$(cat "$KEY_FILE")
  echo "(generated random key; to reuse one key across sessions, set it in the first notebook cell: %env LOCAL_MODEL_KEY=<key>)"
fi
echo "LOCAL_MODEL_KEY=$KEY     <-- 总指挥: gh secret set LOCAL_MODEL_KEY -R ijok86037-cyber/ple-harness -b \"$KEY\""

echo "==== 2. llama-server (build first, then free the build tree before the 17 GB download)"
BIN="$WORK/llama-server"
if [ ! -x "$BIN" ]; then
  command -v cmake >/dev/null 2>&1 || pip install -q cmake
  $SUDO apt-get -qq update >/dev/null 2>&1 || true
  rm -rf /tmp/llama.cpp
  git clone --depth 1 https://github.com/ggml-org/llama.cpp /tmp/llama.cpp
  # T4 = sm_75；只编这一个 arch，否则 build 很慢
  cmake -S /tmp/llama.cpp -B /tmp/llama.cpp/build \
        -DGGML_CUDA=ON -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF \
        -DCMAKE_CUDA_ARCHITECTURES=75
  cmake --build /tmp/llama.cpp/build --target llama-server -j 4
  cp /tmp/llama.cpp/build/bin/llama-server "$BIN"
  rm -rf /tmp/llama.cpp
fi
"$BIN" --version | head -2
df -h /kaggle/working | tail -1

echo "==== 3. model files ($GGUF_FILE, 16.95 GB)"
if [ -n "${GGUF:-}" ] && [ -f "$GGUF" ]; then
  echo "using pre-mounted GGUF: $GGUF  ($(du -h "$GGUF" | cut -f1))"
else
pip install -q -U huggingface_hub >/dev/null 2>&1 || true
python3 - "$GGUF_REPO" "$GGUF_FILE" "$WORK/models" <<'PY'
import sys, os
from huggingface_hub import hf_hub_download
repo, fn, dest = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(dest, exist_ok=True)
if not os.path.exists(os.path.join(dest, fn)):
    hf_hub_download(repo_id=repo, filename=fn, local_dir=dest)
p = os.path.join(dest, fn)
print("gguf:", p, round(os.path.getsize(p) / 1e9, 2), "GB")
PY
GGUF="$WORK/models/$GGUF_FILE"
fi
ls -la "$GGUF"

echo "==== 4. start llama-server on 0.0.0.0:$PORT (alias=$ALIAS, ctx=$CTX, KV q8_0, n_predict=$NPREDICT)"
pkill -f 'llama-server' 2>/dev/null || true
sleep 2
nohup "$BIN" -m "$GGUF" --alias "$ALIAS" \
  --host 0.0.0.0 --port "$PORT" --api-key "$KEY" \
  --jinja --chat-template-kwargs '{"enable_thinking":false}' \
  -c "$CTX" -n "$NPREDICT" -fa on -ctk q8_0 -ctv q8_0 -ngl 99 -np 1 \
  > /tmp/llama-server.log 2>&1 &
LPID=$!
ok=0
for i in $(seq 1 240); do
  code=$(curl -s -o /dev/null -w '%{http_code}' -m 5 -H "Authorization: Bearer $KEY" "http://127.0.0.1:$PORT/v1/models" || true)
  if [ "$code" = "200" ]; then ok=1; break; fi
  if ! kill -0 $LPID 2>/dev/null; then echo "llama-server exited"; tail -60 /tmp/llama-server.log; exit 1; fi
  sleep 5
done
if [ "$ok" != 1 ]; then echo "llama-server not ready"; tail -80 /tmp/llama-server.log; exit 1; fi
curl -s -H "Authorization: Bearer $KEY" "http://127.0.0.1:$PORT/v1/models" | head -c 600; echo
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader | head -2

echo "==== 5. cloudflared quick tunnel"
CF=/tmp/cloudflared
if [ ! -x "$CF" ]; then
  curl -sL -o "$CF" https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
  chmod +x "$CF"
fi
pkill -f 'cloudflared tunnel' 2>/dev/null || true
nohup "$CF" tunnel --url "http://127.0.0.1:$PORT" --no-autoupdate > /tmp/cloudflared.log 2>&1 &
TUNNEL=""
for i in $(seq 1 60); do
  TUNNEL=$(grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' /tmp/cloudflared.log | head -1 || true)
  if [ -n "$TUNNEL" ]; then break; fi
  sleep 3
done
if [ -z "$TUNNEL" ]; then echo "no tunnel url"; tail -40 /tmp/cloudflared.log; exit 1; fi
echo "UPSTREAM_URL=$TUNNEL/v1"

echo "==== 6. smoke via tunnel"
curl -s -m 30 -H "Authorization: Bearer $KEY" "$TUNNEL/v1/models" | head -c 400; echo
# 应该看到 tool_calls 里 name=bash（docs/local-models.md §4 的 curl，model 换成 $ALIAS）
curl -s -N -m 180 "$TUNNEL/v1/chat/completions" -H "Authorization: Bearer $KEY" \
  -H 'Content-Type: application/json' -d "{\"model\": \"$ALIAS\", \"stream\": true,
  \"messages\": [{\"role\": \"user\", \"content\": \"List the files in /app.\"}],
  \"tools\": [{\"type\": \"function\", \"function\": {\"name\": \"bash\", \"parameters\": {\"type\": \"object\",
  \"properties\": {\"command\": {\"type\": \"string\"}}, \"required\": [\"command\"]}}}]}" | grep -m1 -E '"name": ?"bash"' \
  && echo "SMOKE OK: streaming tool_call bash seen" \
  || echo "SMOKE FAILED: inspect raw output (tool parser / enable_thinking flag?)"

echo "==== 6b. serve.py-shaped smoke: tool_choice=auto + stream_options.include_usage + reasoning_effort=high + max_completion_tokens"
python3 - "$TUNNEL/v1" "$KEY" "$ALIAS" <<'PY'
import json, sys, urllib.request, urllib.error
base, key, model = sys.argv[1:4]
body = {
  "model": model,
  "messages": [{"role": "user", "content": "List the files in /app."}],
  "tools": [{"type": "function", "function": {"name": "bash", "parameters": {
      "type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}}],
  "tool_choice": "auto",
  "stream": True,
  "stream_options": {"include_usage": True},
  "reasoning_effort": "high",
  "max_completion_tokens": 2048,
}
req = urllib.request.Request(
    base + "/chat/completions", data=json.dumps(body).encode(),
    headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=300) as r:
        raw = r.read().decode("utf-8", "replace")
    flat = raw.replace(" ", "")
    print("HTTP 200; chunks:", raw.count("data:"), "| tool name bash:", '"name":"bash"' in flat,
          "| reasoning split:", '"reasoning_content"' in flat)
except urllib.error.HTTPError as e:
    txt = e.read().decode("utf-8", "replace")[:400]
    print("HTTP", e.code, txt)
    print(">>> 若 400 文案含 reasoning_effort: 预期行为（fixes 已核 llama.cpp 原话），serve.py drop_effort() 会自动剥离并重试")
except Exception as e:
    print("smoke 6b error:", repr(e))
PY

echo "==== 6c. 输出上限探针（serve.py 发 max_completion_tokens，llama.cpp 不认；确认兜底生效）"
python3 - "$TUNNEL/v1" "$KEY" "$ALIAS" <<'PY'
import json, sys, urllib.request
base, key, model = sys.argv[1:4]
body = {"model": model, "messages": [{"role": "user", "content": "Count from 1 to 60, comma separated, no other words."}],
        "stream": False, "max_completion_tokens": 6, "temperature": 0}
req = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(),
                             headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=600) as r:
    d = json.load(r)
u = d.get("usage") or {}
n = u.get("completion_tokens")
fin = (d.get("choices") or [{}])[0].get("finish_reason")
print(f"completion_tokens={n} finish_reason={fin}")
print("  若 n<=8 → 服务端真的认 max_completion_tokens（无需 -n 兜底）")
print("  若 n>8  → 如预期被忽略；此时靠 -n=16384 兜底，单步上限 16k")
PY

# commit（Save & Run All）模式下没人能往里打字：把 URL 自动写成仓库 Actions 变量，
# workflow 的 upstream_url 留空时回落到 vars.UPSTREAM_URL。只需 Kaggle Secret: GH_TOKEN（repo 权限 PAT）。
if [ -n "${GH_TOKEN:-}" ]; then
  python3 - "$TUNNEL/v1" "$GH_TOKEN" <<'PYURL'
import json, sys, urllib.request, urllib.error
url, tok = sys.argv[1], sys.argv[2]
repo, name = "ijok86037-cyber/ple-harness", "UPSTREAM_URL"
body = json.dumps({"name": name, "value": url}).encode()
for method in ("PUT", "POST"):
    path = f"/repos/{repo}/actions/variables" + (f"/{name}" if method == "PUT" else "")
    req = urllib.request.Request("https://api.github.com" + path, data=body, method=method,
                                 headers={"Authorization": f"Bearer {tok}",
                                          "Accept": "application/vnd.github+json",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"GH var {method}: {r.status}"); break
    except urllib.error.HTTPError as e:
        print(f"GH var {method}: {e.code} {e.read()[:200]}")
PYURL
fi

echo "=================================================================="
echo "READY. 给 GitHub Actions workflow_dispatch 用（ple-kit-stage2.yml）："
echo "  command        = eval"
echo "  upstream_url   = $TUNNEL/v1        <-- 每次新会话都会变"
echo "  model_alias    = gemma-4-26b       （默认值，不用改）"
echo "  upstream_model = gemma-4-26b       （默认值，不用改）"
echo "  target_branch  = stage2-artifacts  （默认值，不用改）"
echo "  secret LOCAL_MODEL_KEY = $KEY   （用 %env LOCAL_MODEL_KEY=<key> 预置则跨会话不变，secret 只需设一次）"
echo "=================================================================="

echo "==== 7. keep-alive (interrupt kernel 结束；Kaggle 单会话 12 h 上限)"
while true; do echo "alive $(date -u +%FT%TZ)"; sleep 300; done

# ---------------------------------------------------------------------
# 备选（vLLM + AWQ，若 T4/sm75 的 AWQ 内核能跑；需实测）：
#   pip install -q "vllm>=0.29"
#   vllm serve cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit --served-model-name gemma-4-26b \
#     --host 0.0.0.0 --port 8000 --api-key "$KEY" --max-model-len 262144 \
#     --tensor-parallel-size 2 --dtype float16 --enable-auto-tool-choice \
#     --tool-call-parser gemma4 --reasoning-parser gemma4 --max-num-seqs 1
#   （vLLM 官方有 gemma4_tool_parser；T4 = Turing sm_75，AWQ/GPTQ 是否可用须冒烟确认）
# ---------------------------------------------------------------------