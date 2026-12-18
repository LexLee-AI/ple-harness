#!/usr/bin/env bash
# =====================================================================
# Kaggle Notebook 服务器脚本 — Gemma 4 26B A4B (GGUF Q4_K_M) + llama.cpp
# ---------------------------------------------------------------------
# 在哪跑：Kaggle Notebook（Settings: Accelerator = GPU T4 x2；Internet = On；
#         Persistence = Files only）。把本文件内容贴进一个 cell（%%bash）或者
#         上传为 notebook 的 utility file 后执行。
# 它做什么：
#   1. 生成 LOCAL_MODEL_KEY（打印出来 → 填进 GitHub repo secret `LOCAL_MODEL_KEY`）
#   2. 下载 unsloth 的 gemma-4-26B-A4B-it-UD-Q4_K_M.gguf（16.95 GB）
#   3. 构建 llama.cpp 的 llama-server（CUDA, sm_75 = T4），启动在 0.0.0.0:8000
#   4. 起 cloudflared quick tunnel（免账号 https），打印 UPSTREAM_URL
#   5. 冒烟：/v1/models + 一条流式 tool-call 请求（docs/local-models.md §4）
#   6. 心跳循环保持 interactive session 存活（12 h 硬上限；Ctrl-C / interrupt 停）
#
# 注意：
#   - 远端模型名必须是 `gemma-4-26b`（= submission.yaml 的 google-cloud/<id>），
#     因为 in-job LiteLLM 代理与 harness 发送的 model 字段都是这个名字。
#   - 每次新 Kaggle 会话隧道 URL 都会变：把新打印的 UPSTREAM_URL 填进
#     `gh workflow run ... -f upstream_url=...`。
#   - Gemma 4 默认强制 thinking；社区实测不关的话 tool-call 会落到
#     reasoning_content 里（我们的 serve.py 读 tool_calls）→ 用
#     --chat-template-kwargs '{"enable_thinking":false}' 关掉。
#   - 若 llama.cpp 某 flag 不认，以 `/kaggle/working/llama-server --help` 为准。
# =====================================================================
set -euo pipefail

ALIAS="${ALIAS:-gemma-4-26b}"                       # 必须 = submission.yaml 里的 google-cloud/<id>
GGUF_REPO="${GGUF_REPO:-unsloth/gemma-4-26B-A4B-it-GGUF}"
GGUF_FILE="${GGUF_FILE:-gemma-4-26B-A4B-it-UD-Q4_K_M.gguf}"   # 16.95 GB；更快可换 UD-Q3_K_XL（12.91 GB）
CTX="${CTX:-65536}"                                 # 48k compact + 16k output 的余量
PORT="${PORT:-8000}"
WORK=/kaggle/working

echo "==== 0. GPU"; nvidia-smi -L || true

echo "==== 1. key"
KEY_FILE=/tmp/local_model_key
if [ ! -f "$KEY_FILE" ]; then openssl rand -hex 24 > "$KEY_FILE"; fi
KEY=$(cat "$KEY_FILE")
echo "LOCAL_MODEL_KEY=$KEY     <-- 填进 GitHub repo secret LOCAL_MODEL_KEY（只需一次）"

echo "==== 2. model files"
pip install -q -U huggingface_hub >/dev/null 2>&1 || true
python3 - "$GGUF_REPO" "$GGUF_FILE" "$WORK/models" <<'PY' || true
import sys, os
from huggingface_hub import hf_hub_download
repo, fn, dest = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(dest, exist_ok=True)
if not os.path.exists(os.path.join(dest, fn)):
    hf_hub_download(repo_id=repo, filename=fn, local_dir=dest)
print("gguf:", os.path.join(dest, fn), os.path.getsize(os.path.join(dest, fn)) / 1e9, "GB")
PY
GGUF="$WORK/models/$GGUF_FILE"
ls -la "$GGUF"

echo "==== 3. llama-server (build once per session)"
BIN="$WORK/llama-server"
if [ ! -x "$BIN" ]; then
  sudo apt-get -qq update >/dev/null 2>&1 || true
  git clone --depth 1 https://github.com/ggml-org/llama.cpp /tmp/llama.cpp
  # T4 = sm_75；只编这一个 arch，否则 build 很慢
  cmake -S /tmp/llama.cpp -B /tmp/llama.cpp/build \
        -DGGML_CUDA=ON -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF \
        -DCMAKE_CUDA_ARCHITECTURES=75
  cmake --build /tmp/llama.cpp/build --target llama-server -j 4
  cp /tmp/llama.cpp/build/bin/llama-server "$BIN"
fi
"$BIN" --version | head -2

echo "==== 4. start llama-server on 0.0.0.0:$PORT"
nohup "$BIN" -m "$GGUF" --alias "$ALIAS" \
  --host 0.0.0.0 --port "$PORT" --api-key "$KEY" \
  --jinja --chat-template-kwargs '{"enable_thinking":false}' \
  -c "$CTX" -fa on -ngl 99 -np 1 \
  > /tmp/llama-server.log 2>&1 &
LPID=$!
ok=0
for i in $(seq 1 180); do
  code=$(curl -s -o /dev/null -w '%{http_code}' -m 5 -H "Authorization: Bearer $KEY" "http://127.0.0.1:$PORT/v1/models" || true)
  if [ "$code" = "200" ]; then ok=1; break; fi
  if ! kill -0 $LPID 2>/dev/null; then echo "llama-server exited"; tail -40 /tmp/llama-server.log; exit 1; fi
  sleep 5
done
if [ "$ok" != 1 ]; then echo "llama-server not ready"; tail -60 /tmp/llama-server.log; exit 1; fi
curl -s -H "Authorization: Bearer $KEY" "http://127.0.0.1:$PORT/v1/models" | head -c 600; echo

echo "==== 5. cloudflared quick tunnel"
CF=/tmp/cloudflared
if [ ! -x "$CF" ]; then
  curl -sL -o "$CF" https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
  chmod +x "$CF"
fi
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

echo "=================================================================="
echo "READY. 给 GitHub Actions dispatch 用："
echo "  upstream_url = $TUNNEL/v1"
echo "  model_name   = $ALIAS"
echo "  secret LOCAL_MODEL_KEY = $KEY"
echo "  （还有 HF_TOKEN 等保持不变）"
echo "=================================================================="

echo "==== 7. keep-alive (interrupt kernel / Ctrl-C 结束；Kaggle 单会话 12 h 上限)"
while true; do echo "alive $(date -u +%FT%TZ)"; sleep 300; done

# ---------------------------------------------------------------------
# 备选（vLLM + AWQ，若 T4/sm75 的 AWQ 内核能跑；需实测）：
#   pip install -q "vllm>=0.29"
#   vllm serve cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit --served-model-name gemma-4-26b \
#     --host 0.0.0.0 --port 8000 --api-key "$KEY" --max-model-len 65536 \
#     --tensor-parallel-size 2 --dtype float16 --enable-auto-tool-choice \
#     --tool-call-parser gemma4 --reasoning-parser gemma4 --max-num-seqs 1
#   （vLLM 官方有 gemma4_tool_parser；T4 = Turing sm_75，AWQ/GPTQ 是否可用须冒烟确认）
# ---------------------------------------------------------------------