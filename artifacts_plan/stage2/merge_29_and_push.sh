#!/usr/bin/env bash
# =====================================================================
# Stage 2：把 shards=5 的 28 题 artifacts + footing 单题 artifacts
#           合并成 29/29，提交到 stage2-artifacts，并跑两道验收。
# ---------------------------------------------------------------------
# 用法：
#   ./merge_29_and_push.sh 50301704972                 # 下载→合并→提交→推送→验收
#   ./merge_29_and_push.sh 50301704972 --no-push       # 只合并不推（干跑）
#   FROM_DIR=/tmp/x ./merge_29_and_push.sh 0           # 跳过 gh run download，用本地目录
#   FOOTING_RUN=50300299707（默认）
#
# 输入（都来自 GitHub Actions run 的 artifact）：
#   - ple-artifacts-<RUN>-s0..s4  ：5 个 shard 各自 upload 的 artifacts/ 树（含各自的 manifest.json）
#   - ple-artifacts-<FOOTING_RUN>-s0：footing-settlement-verification 单题（50300299707，success）
# 合并规则（merge_shards.py）：
#   - manifest.tasks 按 task id 取并集（**不能**朴素覆盖：每个 shard 的 manifest 只知自己那几题）
#   - 同一路径不同内容 → 报 conflict；harness/dev_set 不一致 → 拒；--expect 29 --tasks ALL29 → 查漏题
# 验收：
#   1) kit artifacts 快照复核（verify_artifacts.sh）→ 期望 "29 of 29 dev tasks usable"
#   2) tools/verify_artifacts.py --expect-tasks 29 → 期望 "VERDICT: PASS"
# =====================================================================
set -uo pipefail

REPO="ijok86037-cyber/ple-harness"
REPO_DIR="${REPO_DIR:-/home/user/Doubao/chats/38460983693620994/ple-harness}"
FOOTING_RUN="${FOOTING_RUN:-50300299707}"
BRANCH="${BRANCH:-stage2-artifacts}"
HERE="$(cd "$(dirname "$0")" && pwd)"
MERGE="$HERE/merge_shards.py"
VERIFY_SH="$HERE/verify_artifacts.sh"

RUN28="${1:-}"; shift || true
PUSH=1
for a in "$@"; do
  case "$a" in
    --no-push) PUSH=0 ;;
    --push)    PUSH=1 ;;
  esac
done
if [ -z "$RUN28" ] && [ -z "${FROM_DIR:-}" ]; then
  echo "usage: $0 <28-task sharded run id> [--no-push]" >&2; exit 2
fi

ALL29="data-hall-mep-routing,fire-test-validation-memo,data-hall-mep-routing-offset,eor-review-corrections,foundation-strategy,landscape-sheet-revision,data-center-site-model,engineers-estimate-check,footing-settlement-verification,solar-supplemental-review,solar-witness-test-package,frame-extension-method,fire-solve-convergence,les-mesh-resolution,mv-conveyance-study,data-hall-device-takeoff,division-26-specifications,heat-rejection-life-cycle-cost,cooling-water-flush-plan,wind-diaphragm-shear,seismic-diaphragm-shear,roof-deck-design,fill-compaction-acceptance,shoring-design-verification,emergency-spillway-check,pre-application-capacity-response,permission-to-operate-memo,backfeed-energization-reply,lv-cable-sizing"

WORK="${WORK:-/tmp/stage2-merge-$RUN28}"
rm -rf "$WORK"; mkdir -p "$WORK/shards"

# ---------- 1. download -------------------------------------------------
if [ -n "${FROM_DIR:-}" ] && [ -d "${FROM_DIR:-}" ]; then
  echo "== using local dirs under $FROM_DIR"
  INPUTS=($FROM_DIR/*)
else
  echo "== gh run download $RUN28 (ple-artifacts-*)"
  gh run download "$RUN28" -R "$REPO" -p 'ple-artifacts-*' -D "$WORK/shards" 2>&1 | tail -2
  echo "== gh run download $FOOTING_RUN (ple-artifacts-${FOOTING_RUN}-s0)"
  gh run download "$FOOTING_RUN" -R "$REPO" -n "ple-artifacts-${FOOTING_RUN}-s0" -D "$WORK/footing" 2>&1 | tail -1
  INPUTS=("$WORK"/shards/ple-artifacts-* "$WORK/footing")
fi
echo "-- inputs:"; for d in "${INPUTS[@]}"; do
  [ -d "$d" ] && echo "   $d ($(find "$d" -type f | wc -l) files, manifest=$( [ -f "$d/manifest.json" ] && echo yes || ([ -f "$d/artifacts/manifest.json" ] && echo yes || echo NO) ))"
done

# ---------- 1b. drop the stale pre-existing footing each shard drags ----
# 分支 stage2-artifacts 的 artifacts/ 里本来就有旧的 footing(glm-5.2, tree 0b21cbf…, reward 0)；
# kit 的 export 会保留其它任务文件夹 → 每个 shard 的 artifact 都带着这份旧 footing，
# 与 50300299707 的新 footing (0b139397…, 0.387) 同路径不同内容 → 不剔除就必报 conflict。
if [ -z "${FRESH:-}" ]; then
  if [ -n "${FROM_DIR:-}" ] && [ -d "$FROM_DIR/footing" ]; then FRESH="$FROM_DIR/footing"; else FRESH="$WORK/footing"; fi
fi
PRUNE=()
for d in "${INPUTS[@]}"; do
  if [ "$d" != "$FRESH" ] && [ "$d" != "$WORK/footing" ] && [ -d "$d" ]; then PRUNE+=("$d"); fi
done
if [ -d "$FRESH" ] && [ -f "$FRESH/manifest.json" ] && [ ${#PRUNE[@]} -gt 0 ]; then
  python3 "$HERE/prune_stale.py" --keep-from "$FRESH" "${PRUNE[@]}" || { echo "!! prune failed"; exit 3; }
fi

# ---------- 2. merge ----------------------------------------------------
echo "== merge_shards.py -> $WORK/merged"
python3 "$MERGE" --out "$WORK/merged" --expect 29 --tasks "$ALL29" "${INPUTS[@]}"
mrc=$?
if [ $mrc -ne 0 ]; then
  echo
  echo "!! MERGE STOPPED rc=$mrc —— 没提交任何东西。"
  echo "   rc=1 conflict(同路径不同内容) / rc=2 漏题(看上面 missing 名单，只补跑那几题) / rc=3 harness 不一致"
  exit $mrc
fi

# ---------- 3. stage into a worktree of the branch ----------------------
echo "== staging into worktree of origin/$BRANCH"
git -C "$REPO_DIR" fetch -q origin "$BRANCH" || { echo "!! fetch failed"; exit 1; }
WT="$WORK/wt"
git -C "$REPO_DIR" worktree remove --force "$WT" 2>/dev/null || true
rm -rf "$WT"
git -C "$REPO_DIR" worktree add --detach -q "$WT" "origin/$BRANCH" || { echo "!! worktree add failed"; exit 1; }
# keep repo-level attributes if the merged tree lacks them
for f in .gitattributes .gitignore; do
  if [ -f "$WT/artifacts/$f" ] && [ ! -f "$WORK/merged/$f" ]; then cp -a "$WT/artifacts/$f" "$WORK/merged/$f"; fi
done
rm -rf "$WT/artifacts"
cp -a "$WORK/merged" "$WT/artifacts"

cd "$WT"
git add -A artifacts
if git diff --cached --quiet; then
  echo "== no changes vs origin/$BRANCH (already merged?)"
else
  git -c user.name="artifacts-worker" -c user.email="artifacts-worker@users.noreply.github.com" \
      commit -q -m "stage2 artifacts: 29/29 merged (shards run $RUN28 + footing $FOOTING_RUN)"
  echo "-- commit: $(git rev-parse --short HEAD)  $(git log -1 --format=%s | cut -c1-90)"
  if [ "$PUSH" = "1" ]; then
    if ! git push origin HEAD:refs/heads/$BRANCH 2>&1 | tail -2; then
      echo "-- push rejected; rebase + retry"
      git pull --rebase -q origin "$BRANCH" && git push origin HEAD:refs/heads/$BRANCH 2>&1 | tail -2
    fi
    echo "-- pushed to $BRANCH"
  else
    echo "-- (--no-push) 未推送。worktree 在 $WT"
  fi
fi
cd "$REPO_DIR"

# ---------- 4. verify ---------------------------------------------------
if [ "$PUSH" != "1" ]; then
  echo "== (--no-push) 跳过远端验收；本地看 $WT/artifacts"
  exit 0
fi
echo "== verify 1/2: kit artifacts (verify_artifacts.sh)"
bash "$VERIFY_SH" "$BRANCH" > "$WORK/verify1.log" 2>&1
kit_rc=$?
tail -14 "$WORK/verify1.log"
SNAP="${SNAP:-/tmp/stage2-verify-$(echo "$BRANCH" | tr '/' '_')}"
echo "== verify 2/2: tools/verify_artifacts.py (origin/master 的版本，才有 --expect-tasks) --expect-tasks 29"
# 注意：stage2-artifacts 分支自带的 tools/verify_artifacts.py 还停在旧版（不认 --expect-tasks）→ 用 master 的
git -C "$REPO_DIR" show origin/master:tools/verify_artifacts.py > "$WORK/verify_artifacts.py"
python3 "$WORK/verify_artifacts.py" "$SNAP" --expect-tasks 29
vrc=$?
echo "== kit_rc=$kit_rc verify_rc=$vrc"
exit $vrc