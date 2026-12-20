#!/usr/bin/env bash
# Stage 1 release rehearsal — one command, all mechanical gates.
#
#   tools/stage1_release_check.sh <candidate_dir> [options]
#
# Runs, in order, against the candidate worktree/commit:
#   1. writeup_gate   python3 tools/writeup_gate.py            (W1-W4)
#   2. stage1_check   python3 qa/stage1_check.py <dir>         (G0-1..G0-6, R5-3)
#   3. kit validate   uv run python -m kit validate <dir>      (submission.yaml)
#   4. kit artifacts  uv run python -m kit artifacts <dir>     (29 dev artifacts)
#   5. kit check      uv run python -m kit check <dir>         (Docker build+smoke;
#                     SKIP when no Docker daemon is available, e.g. this VM)
#
# Options:
#   --kit-repo DIR     official plebench kit checkout (default: ../ple next to the
#                      candidate, or $PLE_KIT_REPO)
#   --kit-python PY    use this interpreter instead of `uv run python`
#   --stage1-check F   path to qa/stage1_check.py when not present in the candidate
#   --skip-kit-check   don't attempt kit check (Docker) at all
#
# Exit code: 0 iff every mandatory step returned 0 (kit check SKIP is not a failure).
set -u

CAND=""
KIT_REPO="${PLE_KIT_REPO:-}"
KIT_PY="${KIT_PYTHON:-}"
S1_CHECK="${STAGE1_CHECK:-}"
SKIP_CHECK=0

while [ $# -gt 0 ]; do
  case "$1" in
    --kit-repo) KIT_REPO="$2"; shift 2;;
    --kit-python) KIT_PY="$2"; shift 2;;
    --stage1-check) S1_CHECK="$2"; shift 2;;
    --skip-kit-check) SKIP_CHECK=1; shift;;
    -h|--help) sed -n '2,26p' "$0"; exit 0;;
    *) CAND="$1"; shift;;
  esac
done

if [ -z "$CAND" ] || [ ! -d "$CAND" ]; then
  echo "usage: $0 <candidate_dir> [--kit-repo DIR] [--kit-python PY] [--stage1-check F] [--skip-kit-check]" >&2
  exit 2
fi
CAND="$(cd "$CAND" && pwd)"

if [ -z "$KIT_REPO" ]; then
  for d in "$CAND/../ple" "$CAND/../../work/ple" "$PWD/../ple"; do
    [ -f "$d/pyproject.toml" ] && [ -d "$d/kit" ] && KIT_REPO="$(cd "$d" && pwd)" && break
  done
fi

echo "== stage1 release rehearsal =="
echo "candidate : $CAND"
( cd "$CAND" && git log --oneline -1 2>/dev/null | sed 's/^/commit    : /' )
echo "kit repo  : ${KIT_REPO:-<not found>}"
echo

FAILS=0
declare -a SUMMARY

run_step() {  # name, required(1/0), then command...
  local name="$1" req="$2"; shift 2
  echo "---- $name"
  "$@"
  local rc=$?
  if [ $rc -eq 0 ]; then
    SUMMARY+=("$(printf '%-15s rc=%-3s PASS' "$name" "$rc")")
  elif [ "$req" = "1" ]; then
    FAILS=$((FAILS+1))
    SUMMARY+=("$(printf '%-15s rc=%-3s FAIL' "$name" "$rc")")
  else
    SUMMARY+=("$(printf '%-15s rc=%-3s WARN' "$name" "$rc")")
  fi
  echo
  return 0
}

skip_step() {
  local name="$1" why="$2"
  echo "---- $name"
  echo "SKIP: $why"
  echo
  SUMMARY+=("$(printf '%-15s %-8s SKIP (%s)' "$name" "-" "$why")")
}

# 1. writeup_gate (lives in the candidate tree)
if [ -f "$CAND/tools/writeup_gate.py" ]; then
  run_step writeup_gate 1 bash -c 'cd "$1" && python3 tools/writeup_gate.py' _ "$CAND"
else
  skip_step writeup_gate "tools/writeup_gate.py not in candidate (pre-PR#48 tree)"
  FAILS=$((FAILS+1))
  SUMMARY[-1]="$(printf '%-15s %-8s FAIL (missing)' "writeup_gate" "-")"
fi

# 2. stage1_check (QA script; not on master yet -> locate externally)
if [ -z "$S1_CHECK" ]; then
  for f in "$CAND/qa/stage1_check.py" "$CAND/../claimslint/qa/stage1_check.py"; do
    [ -f "$f" ] && S1_CHECK="$f" && break
  done
fi
if [ -n "$S1_CHECK" ] && [ -f "$S1_CHECK" ]; then
  run_step stage1_check 1 python3 "$S1_CHECK" "$CAND"
else
  skip_step stage1_check "qa/stage1_check.py not found (pass --stage1-check FILE)"
  FAILS=$((FAILS+1))
  SUMMARY[-1]="$(printf '%-15s %-8s FAIL (missing)' "stage1_check" "-")"
fi

# 3-5. official kit
KEYS=()
if [ -n "$KIT_REPO" ]; then
  if [ -n "$KIT_PY" ]; then
    KIT_CMD=("$KIT_PY" -m kit)
  elif command -v uv >/dev/null 2>&1; then
    KIT_CMD=(uv run --offline python -m kit)
  else
    KIT_CMD=(python3 -m kit)
  fi

  kit_step() { ( cd "$KIT_REPO" && "${KIT_CMD[@]}" "$1" "$CAND" ); }

  run_step kit_validate 1 kit_step validate
  run_step kit_artifacts 1 kit_step artifacts

  if [ "$SKIP_CHECK" = "1" ]; then
    skip_step kit_check "--skip-kit-check"
  elif ! command -v docker >/dev/null 2>&1 || ! timeout 10 docker info >/dev/null 2>&1; then
    skip_step kit_check "no Docker daemon here -> run via gh workflow ple-kit.yml command=check target_branch=<branch>"
  else
    run_step kit_check 0 kit_step check
  fi
else
  skip_step kit_validate "kit repo not found (pass --kit-repo DIR)"
  skip_step kit_artifacts "kit repo not found (pass --kit-repo DIR)"
  skip_step kit_check "kit repo not found (pass --kit-repo DIR)"
  FAILS=$((FAILS+1))
fi

echo "== summary =="
for l in "${SUMMARY[@]}"; do echo "$l"; done
echo "fails=$FAILS"
exit $([ "$FAILS" -eq 0 ] && echo 0 || echo 1)