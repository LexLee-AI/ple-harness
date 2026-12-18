#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Colab（或任何有 GPU 的机器）上的 Gemma 4 26B A4B 服务器
#   目标：把 `--alias gemma-4-26b` 的 llama-server 通过 cloudflared 隧道暴露成
#         OpenAI 兼容端点，打印两行给总指挥：LOCAL_MODEL_KEY / UPSTREAM_URL
#
# 在 Colab 里只需要两个 cell：
#   cell 1:  !nvidia-smi
#   cell 2:  !bash -c "$(curl -fsSL https://raw.githubusercontent.com/ijok86037-cyber/ple-harness/master/artifacts_plan/stage2/colab_server.sh)"
#
# 退出条件：Ctrl-M 或 Colab 运行时被回收。
# ---------------------------------------------------------------------------
set -uo pipefail

say() { echo -e "\n\033[1;36m[$1]\033[0m $2"; }

# 0. 环境
command -v nvidia-smi >/dev/null || { say FATAL "没有 GPU：Runtime → Change runtime type → T4 GPU"; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
VRAM_MB=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1 | tr -d ' ')
NGPU=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l)
say GPU "VRAM=${VRAM_MB}MiB × ${NGPU} 卡"

WORK=${WORK:-/content}
mkdir -p "$WORK" && cd "$WORK"

# 1. 依赖
if [ ! -x "$WORK/build/bin/llama-server" ]; then
  say BUILD "安装编译依赖（约 1 分钟）"
  apt-get -qq update >/dev/null 2>&1
  apt-get -qq install -y build-essential cmake git curl libcurl4-openssl-dev >/dev/null 2>&1
  say BUILD "clone llama.cpp"
  [ -d "$WORK/llama.cpp" ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp "$WORK/llama.cpp" >/dev/null 2>&1
  say BUILD "编译 llama-server（CUDA sm_75，约 8-12 分钟，别中断）"
  cmake -S "$WORK/llama.cpp" -B "$WORK/build" \
        -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 -DLLAMA_CURL=ON \
        -DCMAKE_BUILD_TYPE=Release >/dev/null 2>&1
  cmake --build "$WORK/build" -j "$(nproc)" --target llama-server 2>&1 | tail -3
fi
[ -x "$WORK/build/bin/llama-server" ] || { say FATAL "llama-server 没编出来"; exit 1; }
say BUILD "llama-server ok"

# 2. 选权重：显存够就 Q4_K_M（16.95 GB），不够就 Q3_K_M（~13 GB）
REPO=https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF/resolve/main
pick_quant() {
  if [ "$VRAM_MB" -ge 24000 ]; then echo "Q4_K_M"; else echo "Q3_K_M"; fi
}
QUANT=$(pick_quant)
GGUF="$WORK/gemma-4-26B-A4B-it-${QUANT}.gguf"
if [ ! -s "$GGUF" ]; then
  for q in "$QUANT" Q4_K_M; do
    u="$REPO/gemma-4-26B-A4B-it-${q}.gguf"
    say DL "试 $q"
    if curl -fL --retry 2 -o "$GGUF" "$u" 2>/dev/null; then QUANT=$q; break; fi
    rm -f "$GGUF"
  done
fi
[ -s "$GGUF" ] || { say FATAL "GGUF 没下下来，检查 HF 是否可达"; exit 1; }
say DL "权重 OK: $(du -h "$GGUF" | cut -f1) ($QUANT)"

# 3. 层数与上下文：16 GB 卡放不下 262k 上下文，降到 64k 并把 KV 量化
NGL=999
if [ "$VRAM_MB" -lt 24000 ] && [ "$QUANT" = "Q4_K_M" ]; then NGL=40; fi
CTX=${CTX:-65536}
KEY=$(openssl rand -hex 24)
PORT=${PORT:-8080}

say RUN "llama-server: -ngl $NGL -c $CTX (KV q8_0) alias=gemma-4-26b"
nohup "$WORK/build/bin/llama-server" \
  --model "$GGUF" --alias gemma-4-26b \
  --host 127.0.0.1 --port "$PORT" \
  --api-key "$KEY" \
  --n-gpu-layers "$NGL" \
  --ctx-size "$CTX" -ctk q8_0 -ctv q8_0 \
  --jinja --no-warmup \
  > "$WORK/llama.log" 2>&1 &
LPID=$!

for i in $(seq 1 180); do
  if curl -sf -m 3 -H "Authorization: Bearer $KEY" "http://127.0.0.1:$PORT/v1/models" >/dev/null; then break; fi
  sleep 5
  if [ $((i % 12)) -eq 0 ]; then say WAIT "还在加载模型（$(du -h "$WORK/llama.log" | cut -f1) 日志）"; tail -2 "$WORK/llama.log"; fi
done
curl -sf -m 5 -H "Authorization: Bearer $KEY" "http://127.0.0.1:$PORT/v1/models" >/dev/null \
  || { say FATAL "llama-server 没起来"; tail -30 "$WORK/llama.log"; exit 1; }

# 4. 真发一次，确认能出话
say SMOKE "发一条 chat/completions"
curl -s -m 300 "http://127.0.0.1:$PORT/v1/chat/completions" \
  -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d '{"model":"gemma-4-26b","messages":[{"role":"user","content":"Reply with the single word: pong"}],"max_tokens":16}' \
  | head -c 400; echo

# 5. 隧道
if [ ! -x "$WORK/cloudflared" ]; then
  say TUN "下载 cloudflared"
  curl -fsSL -o "$WORK/cloudflared" https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 \
    && chmod +x "$WORK/cloudflared"
fi
nohup "$WORK/cloudflared" tunnel --url "http://127.0.0.1:$PORT" --no-autoupdate \
  > "$WORK/tunnel.log" 2>&1 &
for i in $(seq 1 60); do
  URL=$(grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' "$WORK/tunnel.log" | head -1)
  [ -n "$URL" ] && break
  sleep 2
done
[ -n "${URL:-}" ] || { say FATAL "隧道没起来"; tail -20 "$WORK/tunnel.log"; exit 1; }

# 6. 给总指挥的两行
cat <<EOF

==================================================================
把下面两行原样贴给总指挥（第一行是 key，第二行是 URL）：
LOCAL_MODEL_KEY=$KEY
UPSTREAM_URL=$URL/v1

（$QUANT, ngl=$NGL, ctx=$CTX, KV q8_0, llama-server pid=$LPID）
==================================================================

EOF

# 7. 心跳：保持 cell 不结束，Colab 才不会回收
while kill -0 "$LPID" 2>/dev/null; do
  sleep 300
  say ALIVE "$(date -u +%H:%MZ) 隧道 $URL  ·  $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
done
say STOP "llama-server 退出了"; tail -20 "$WORK/llama.log"