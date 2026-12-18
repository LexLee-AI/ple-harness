#!/usr/bin/env bash
# =====================================================================
# Stage 2 分批执行器（本机跑；只 dispatch，不改任何文件）
# ---------------------------------------------------------------------
# 用法：
#   ./run_batches.sh <upstream_url> B0            # 派发 B0 并等它结束（前台阻塞 ~35-60 min）
#   ./run_batches.sh <upstream_url> B0 --no-watch # 只派发，打印 run id 后退出
#   ./run_batches.sh <upstream_url> all           # 串行 B0..B6（约 20-26 h，建议 nohup 后台）
#   ./run_batches.sh <upstream_url> B4,B5         # 只跑指定批
#   CHUNK=2 BUDGET=450000 ./run_batches.sh <url> B1   # rubric 批：小预算、3 题一 run
#
# 依赖：gh（已登录）、ple-harness 仓库在 $REPO_DIR。
# 行为：deps → gh workflow run(--ref master) → 抓 run id → gh run watch --exit-status
#       → gh run download 到 runs/<batch>_<run_id>/ → 调 verify_artifacts.sh 复核 usable。
# 红线：本脚本不调用硅基流动、不改 submission.yaml、不 push 到 master（artifacts 由 workflow 推 stage2-artifacts）。
# =====================================================================
set -uo pipefail

REPO="ijok86037-cyber/ple-harness"
REPO_DIR="${REPO_DIR:-/home/user/Doubao/chats/38460983693620994/ple-harness}"
RUNS_DIR="${RUNS_DIR:-/home/user/Doubao/chats/38460983693620994/runs}"
WORKFLOW="${WORKFLOW:-ple-kit.yml}"
TRIALS="${TRIALS:-1}"
ATTEMPTS="${ATTEMPTS:-1}"
CHUNK="${CHUNK:-2}"                 # 每 run 题数：v5 未合入前用 2（master 的提交在 job 末尾，超时会丢整 run）
TASK_TIMEOUT="${TASK_TIMEOUT:-60}"  # 单题硬超时（分钟）；workflow 逐题 timeout + 逐题提交
BUDGET="${BUDGET:-0}"               # per-task TOKEN_BUDGET；0=不限。rubric 题用 450000 很划算

UPSTREAM="${1:-}"; shift || true
BATCHES="${1:-B0}"; shift || true
WATCH=1
for a in "$@"; do [ "$a" = "--no-watch" ] && WATCH=0; done

if [ -z "$UPSTREAM" ]; then
  echo "usage: $0 <upstream_url https://xxx.trycloudflare.com/v1> [B0|B1..B6|all|B4,B5] [--no-watch]" >&2
  exit 2
fi
UPSTREAM="${UPSTREAM%/}"
case "$UPSTREAM" in
  https://*.trycloudflare.com/v1) ;;
  *) echo "warn: upstream_url 不像 cloudflared 隧道（应以 https:// 开头并以 /v1 结尾）: $UPSTREAM" >&2 ;;
esac

# 每批的 task ids（见 artifacts_plan/STAGE2_PLAN.md §5，合计 1+5+5+5+5+5+3 = 29）
tasks_for() {
  case "$1" in
    B0) echo "footing-settlement-verification" ;;
    B1) echo "fire-test-validation-memo,solar-supplemental-review,landscape-sheet-revision,solar-witness-test-package,fire-solve-convergence" ;;
    B2) echo "les-mesh-resolution,fill-compaction-acceptance,shoring-design-verification,emergency-spillway-check,permission-to-operate-memo" ;;
    B3) echo "backfeed-energization-reply,pre-application-capacity-response,engineers-estimate-check,eor-review-corrections,foundation-strategy" ;;
    B4) echo "data-hall-mep-routing,data-hall-mep-routing-offset,data-center-site-model,frame-extension-method,lv-cable-sizing" ;;
    B5) echo "mv-conveyance-study,data-hall-device-takeoff,division-26-specifications,heat-rejection-life-cycle-cost,cooling-water-flush-plan" ;;
    B6) echo "wind-diaphragm-shear,seismic-diaphragm-shear,roof-deck-design" ;;
    *)  echo "" ;;
  esac
}

if [ "$BATCHES" = "all" ]; then BATCHES="B0,B1,B2,B3,B4,B5,B6"; fi

overall=0
IFS=',' read -ra LIST <<< "$BATCHES"
for B in "${LIST[@]}"; do
  T="$(tasks_for "$B")"
  if [ -z "$T" ]; then echo "!! unknown batch: $B" >&2; overall=1; continue; fi
  echo "=================================================================="
  echo "[$B] tasks: $T   (chunk=$CHUNK, task_timeout=${TASK_TIMEOUT}m, budget=$BUDGET)"
  echo "  upstream: $UPSTREAM"
  IFS=',' read -ra ALLT <<< "$T"
  n=${#ALLT[@]}; i=0
  while [ "$i" -lt "$n" ]; do
    SLICE="$(printf '%s,' "${ALLT[@]:$i:$CHUNK}")"; SLICE="${SLICE%,}"
    i=$((i+CHUNK))
    echo "-- [$B] dispatching: $SLICE"
    before="$(gh run list -R "$REPO" --workflow "$WORKFLOW" -L 1 --json databaseId --jq '.[0].databaseId' 2>/dev/null || echo 0)"
    gh workflow run "$WORKFLOW" -R "$REPO" --ref master \
      -f command=eval -f tasks="$SLICE" -f trials="$TRIALS" -f attempts="$ATTEMPTS" \
      -f commit_artifacts=true -f per_task_timeout_min="$TASK_TIMEOUT" -f token_budget="$BUDGET" \
      -f model_alias=gemma-4-26b -f upstream_model=gemma-4-26b \
      -f upstream_url="$UPSTREAM" -f target_branch=stage2-artifacts || { overall=1; continue; }

    RID=""
    for _ in $(seq 1 30); do
      sleep 4
      RID="$(gh run list -R "$REPO" --workflow "$WORKFLOW" -L 1 --json databaseId --jq '.[0].databaseId' 2>/dev/null || true)"
      [ -n "$RID" ] && [ "$RID" != "$before" ] && break
    done
    if [ -z "$RID" ] || [ "$RID" = "$before" ]; then echo "!! [$B] 没抓到新 run id" >&2; overall=1; continue; fi
    echo "-- [$B] run id = $RID  -> https://github.com/$REPO/actions/runs/$RID"

    if [ "$WATCH" = "1" ]; then
      gh run watch "$RID" -R "$REPO" --exit-status --interval 60 >/dev/null 2>&1
      rc=$?
      concl="$(gh run view "$RID" -R "$REPO" --json conclusion --jq '.conclusion' 2>/dev/null || echo unknown)"
      echo "-- [$B] watch rc=$rc conclusion=$concl"
      [ "$rc" != "0" ] && overall=1
      mkdir -p "$RUNS_DIR"
      gh run download "$RID" -R "$REPO" -n "ple-logs-$RID" -D "$RUNS_DIR/${B,,}_$RID" 2>&1 | tail -1 || true
    fi
  done
done

if [ "$WATCH" = "1" ]; then
  echo "=================================================================="
  echo "复核 artifacts（stage2-artifacts 最新）..."
  bash "$(dirname "$0")/verify_artifacts.sh" stage2-artifacts || overall=1
fi
exit $overall