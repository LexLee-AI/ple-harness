#!/usr/bin/env bash
# =====================================================================
# 离线复核 stage2-artifacts（或任意分支）上的 artifacts/ 现状
# ---------------------------------------------------------------------
# 用法：./verify_artifacts.sh [branch]        # 默认 stage2-artifacts
# 输出：usable 汇总行 + 每题状态（OK / EMPTY / missing）+ 关键体积
# 原理：git archive 出干净快照（无 .git → 不打印 harness-changed 警告），
#       再用官方 kit 的 artifacts 子命令复核，与总指挥/QA 用的口径一致。
# =====================================================================
set -uo pipefail
BRANCH="${1:-stage2-artifacts}"
REPO_DIR="${REPO_DIR:-/home/user/Doubao/chats/38460983693620994/ple-harness}"
PLE_DIR="${PLE_DIR:-/home/user/Doubao/chats/38460983693620994/ple}"
SNAP="${SNAP:-/tmp/stage2-verify-$(echo "$BRANCH" | tr '/' '_')}"

set -e
git -C "$REPO_DIR" fetch -q origin "$BRANCH"
SHA="$(git -C "$REPO_DIR" rev-parse "origin/$BRANCH")"
rm -rf "$SNAP" && mkdir -p "$SNAP"
git -C "$REPO_DIR" archive "origin/$BRANCH" | tar -x -C "$SNAP"
set +e

echo "branch=$BRANCH sha=$SHA"
cd "$PLE_DIR" || exit 1
OUT="$(uv run python -m kit artifacts "$SNAP" 2>&1)"
echo "$OUT" | head -3
echo "---- per task"
echo "$OUT" | grep -E '^\s+(OK|EMPTY|missing|warning)' | sed 's/^ *//' | awk '{print}' | sort | uniq -c | sort -rn | head -8
echo "---- usable / missing / empty"
echo "$OUT" | grep -E 'usable' | head -2
echo "---- files under artifacts/"
find "$SNAP/artifacts" -type f ! -name 'trajectory.json' ! -name 'final_message.md' -printf '%s\t%p\n' 2>/dev/null | sed "s|$SNAP/artifacts/||" | sort -k2 | head -40
echo "---- manifest model_api (unique)"
grep -rhoE '"model_api"[^,]*' "$SNAP/artifacts" 2>/dev/null | sort -u | head -5