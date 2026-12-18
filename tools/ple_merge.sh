#!/usr/bin/env bash
# Merges the per-shard artifacts of a sharded ple-kit eval run and commits them.
#
# Runbook step 3. One command, from the top of the repo, after the sharded eval:
#
#   bash tools/ple_merge.sh <run_id> [--expect 29] [--branch stage2-artifacts] [--push]
#
# What it does:
#   1. `gh run download <run_id>` into a temp dir (all ple-artifacts-* shards);
#   2. `tools/merge_shard_artifacts.py` merged into one artifacts/ tree,
#      refusing shards from different harnesses or differing task contents;
#   3. refuses to go on unless the merged manifest has --expect tasks (29);
#   4. replaces ./artifacts with the merged tree and commits it;
#   5. with --push, pushes the commit to --branch (never to master).
#
# Test hook: set SHARDS_DIR to a directory of already-downloaded shards to skip
# step 1 (the selftest does this).
#
# Exit: 0 merged (and pushed with --push), 1 refused (count mismatch, mixed
# harnesses, git failure), 2 usage or missing tool.
set -euo pipefail

ROOT=$(git rev-parse --show-toplevel 2>/dev/null || true)
[ -n "$ROOT" ] || { echo "not inside the repository" >&2; exit 2; }
cd "$ROOT"
MERGER="$ROOT/tools/merge_shard_artifacts.py"
[ -f "$MERGER" ] || { echo "missing $MERGER" >&2; exit 2; }

RUN_ID=""
EXPECT=29
BRANCH="stage2-artifacts"
PUSH=0
while [ $# -gt 0 ]; do
  case "$1" in
    --expect) EXPECT=${2:?--expect needs a number}; shift 2 ;;
    --branch) BRANCH=${2:?--branch needs a name}; shift 2 ;;
    --push) PUSH=1; shift ;;
    -h|--help) sed -n '2,25p' "$0"; exit 0 ;;
    -*) echo "unknown flag: $1" >&2; exit 2 ;;
    *) RUN_ID=$1; shift ;;
  esac
done
[ -n "$RUN_ID" ] || [ -n "${SHARDS_DIR:-}" ] || { echo "usage: $0 <run_id> [--expect N] [--push]" >&2; exit 2; }

TMP=$(mktemp -d "${TMPDIR:-/tmp}/ple-merge-XXXXXX")
trap 'rm -rf "$TMP"' EXIT

if [ -n "${SHARDS_DIR:-}" ]; then
  TMP="$SHARDS_DIR"
  trap - EXIT
  echo "== using pre-downloaded shards in $SHARDS_DIR"
else
  command -v gh >/dev/null || { echo "gh is not installed" >&2; exit 2; }
  echo "== downloading artifacts of run $RUN_ID"
  gh run download "$RUN_ID" -R "${REPO:-ijok86037-cyber/ple-harness}" -D "$TMP"
fi

shopt -s nullglob
SHARDS=("$TMP"/ple-artifacts-*)
shopt -u nullglob
[ ${#SHARDS[@]} -gt 0 ] || { echo "no ple-artifacts-* directories in $TMP" >&2; exit 1; }
echo "== ${#SHARDS[@]} shard(s)"

python3 "$MERGER" --out "$TMP/merged" --expect "$EXPECT" "${SHARDS[@]}"

echo "== replacing ./artifacts with the merged tree"
rm -rf "$ROOT/artifacts"
cp -a "$TMP/merged" "$ROOT/artifacts"

echo "== summary"
python3 "$ROOT/tools/verify_artifacts.py" "$ROOT" || {
  echo "verify_artifacts.py failed: do not commit yet" >&2; exit 1; }

git add -A artifacts
if git diff --cached --quiet; then
  echo "== artifacts unchanged; nothing to commit"
  exit 0
fi
git commit -m "stage2 dev artifacts: ${EXPECT}/${EXPECT} (sharded run ${RUN_ID:-local})"
echo "== committed on $(git rev-parse --abbrev-ref HEAD)"

if [ "$PUSH" = 1 ]; then
  git push origin "HEAD:refs/heads/$BRANCH"
  echo "== pushed to $BRANCH"
else
  echo "== not pushed (add --push to push to $BRANCH)"
fi