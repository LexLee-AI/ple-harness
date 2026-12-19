#!/usr/bin/env bash
# Stage 2 final gate — read-only checks for a candidate submission commit.
#
# Usage:
#   bash qa/stage2_gate.sh <repo-dir> [expected_model_api]
#
# Defaults: expected_model_api = google-cloud/gemini-4-neon
#   D-01 (2026-12-19 07:10Z, master 018016f / PR #16) 把 submission.yaml 的 model_api 从
#   gemma-4-26b 改回 gemini-4-neon；此默认值随之从 gemma-4-26b 改回 gemini-4-neon（见
#   qa/STAGE2_QA_CHECKLIST.md §24.1）。Stage 2 终验时显式传第二个参数最稳。
# Kit python: $PLE_KIT_PY, default /home/user/Doubao/chats/38458675473057282/ple_hack/ple/.venv/bin/python
# Kit repo:   $PLE_KIT_DIR, default /home/user/Doubao/chats/38458675473057282/ple_hack/ple
#
# Writes nothing into <repo-dir>. Exit 0 only when every gate passes.

set -uo pipefail

DIR="${1:?usage: stage2_gate.sh <repo-dir> [expected_model_api]}"
EXPECT="${2:-google-cloud/gemini-4-neon}"
KIT_PY="${PLE_KIT_PY:-/home/user/Doubao/chats/38458675473057282/ple_hack/ple/.venv/bin/python}"
KIT_DIR="${PLE_KIT_DIR:-/home/user/Doubao/chats/38458675473057282/ple_hack/ple}"

pass=0; fail=0
ok()   { printf '  PASS  %s\n' "$1"; pass=$((pass+1)); }
bad()  { printf '  FAIL  %s\n' "$1"; fail=$((fail+1)); }
note() { printf '  ..    %s\n' "$1"; }

echo "== Stage 2 final gate: $DIR (expected model_api=$EXPECT)"

# G1 git root + clean
top=$(git -C "$DIR" rev-parse --show-toplevel 2>/dev/null || true)
if [ "$(cd "$DIR" && pwd -P)" = "$(cd "${top:-/nonexistent}" 2>/dev/null && pwd -P)" ]; then
  ok "G1 entry is the root of its own git repository"
else
  bad "G1 entry is not a git repository root (top=$top)"
fi
if [ -z "$(git -C "$DIR" status --porcelain 2>/dev/null)" ]; then
  ok "G1 working tree clean"
else
  bad "G1 working tree not clean: $(git -C "$DIR" status --porcelain | head -3 | tr '\n' ' ')"
fi
HEAD_SHA=$(git -C "$DIR" rev-parse HEAD 2>/dev/null || echo none)
note "HEAD=$HEAD_SHA"

# G2 submission.yaml
if [ -f "$DIR/submission.yaml" ]; then
  got=$(grep -m1 '^model_api:' "$DIR/submission.yaml" | awk '{print $2}')
  [ "$got" = "$EXPECT" ] && ok "G2 model_api=$got" || bad "G2 model_api=$got (want $EXPECT)"
  hdr=$(grep -m1 -oE 'models?: google-cloud/[a-z0-9.-]+' "$DIR/submission.yaml" | grep -oE 'google-cloud/[a-z0-9.-]+' | head -1 | sed 's/[.]$//')
  if [ -n "$hdr" ] && [ "$hdr" != "$EXPECT" ]; then
    bad "G2 header comment mentions $hdr but model_api=$got"
  else
    ok "G2 header comment consistent (${hdr:-none})"
  fi
  sz=$(wc -c < "$DIR/submission.yaml")
  [ "$sz" -le 16384 ] && ok "G2 submission.yaml $sz B <= 16 KiB" || bad "G2 submission.yaml $sz B > 16 KiB"
else
  bad "G2 submission.yaml missing"
fi

# G3 kit validate
if [ -x "$KIT_PY" ]; then
  out=$(cd "$KIT_DIR" && "$KIT_PY" -m kit validate "$DIR" 2>&1); rc=$?
  note "kit validate: $out"
  if [ $rc -ne 0 ]; then
    bad "G3 kit validate rc=$rc"
  elif ! printf '%s' "$out" | grep -q "$EXPECT"; then
    bad "G3 kit validate names another model (want $EXPECT)"
  else
    ok "G3 kit validate rc=0 and names $EXPECT"
  fi

  # G4 kit artifacts
  json=$(cd "$KIT_DIR" && "$KIT_PY" -m kit artifacts --json "$DIR" 2>/dev/null)
  printf '%s' "$json" > /tmp/stage2_gate_artifacts.json
  g4=$("$KIT_PY" - "$EXPECT" <<'PY'
import json, sys
d = json.load(open('/tmp/stage2_gate_artifacts.json'))
c = d['counts']
alerts = []
if not d['accepted']: alerts.append('accepted=false problems=%s' % d['problems'])
if c.get('ok') != 29: alerts.append('ok=%s != 29' % c.get('ok'))
if c.get('missing'): alerts.append('missing=%s' % c.get('missing'))
if c.get('empty'): alerts.append('empty=%s' % c.get('empty'))
if c.get('refused'): alerts.append('refused=%s' % c.get('refused'))
if d.get('provenance', {}).get('edited'): alerts.append('hand-edited folders=%s' % d['provenance']['edited'])
changed = [w for w in d.get('warnings', []) if 'harness changed' in w]
if len(changed) > 1: alerts.append('multiple harness-changed warnings')
print('  PASS  G4 kit artifacts accepted and 29/29 usable' if not alerts
      else '  FAIL  G4 artifacts: ' + '; '.join(alerts))
print('  ..    counts=%s provenance=%s' % (c, d.get('provenance')))
for w in d.get('warnings', []): print('  ..    warning: ' + w[:160])
sys.exit(0 if not alerts else 1)
PY
)
  printf '%s\n' "$g4"
  if printf '%s' "$g4" | grep -q '  FAIL  G4'; then fail=$((fail+1)); else pass=$((pass+1)); fi
else
  bad "G3 kit python not executable: $KIT_PY"
fi

# G5 artifacts hygiene
A="$DIR/artifacts"
if [ -d "$A" ]; then
  links=$(find "$A" -type l | wc -l)
  [ "$links" -eq 0 ] && ok "G5 no symlinks under artifacts/" || bad "G5 $links symlink(s) under artifacts/"
  n=$(find "$A" -type f | wc -l)
  [ "$n" -le 10000 ] && ok "G5 artifacts files $n <= 10000" || bad "G5 artifacts files $n > 10000"
  b=$(du -sb "$A" | awk '{print $1}')
  [ "$b" -le 536870912 ] && ok "G5 artifacts bytes $b <= 512 MiB" || bad "G5 artifacts bytes $b > 512 MiB"
  if git -C "$DIR" grep -q 'filter=lfs' -- . 2>/dev/null; then bad "G5 Git LFS filter found"; else ok "G5 no Git LFS filter"; fi
  keyhits=$(grep -rIlE '(sk-(ant-|proj-)?|AIza|gh[pousr]_|hf_|xox[baprs]-)[A-Za-z0-9_-]{20,}' "$A" 2>/dev/null | head -3)
  [ -z "$keyhits" ] && ok "G5 no key-like strings in artifacts/" || bad "G5 key-like strings: $keyhits"
else
  bad "G5 artifacts/ missing"
fi

# G6 per-task deliverable shape (rubric -> final_message; non-rubric -> >=1 non-empty file)
if [ -f "$KIT_DIR/eval/dev_set.yaml" ] && [ -d "$A" ]; then
  g6=$("$KIT_PY" - "$A" "$KIT_DIR/eval/dev_set.yaml" <<'PY'
import os, sys
try:
    import yaml
except Exception as exc:
    print('  ..    G6 skipped (no yaml: %s)' % exc); sys.exit(0)
art, dev = sys.argv[1], sys.argv[2]
tasks = yaml.safe_load(open(dev))['tasks']
bad = []
for t in tasks:
    tid = t['id']; folder = os.path.join(art, tid)
    rubric = bool(t.get('final_message', False))
    fm = os.path.join(folder, 'final_message.md')
    files_root = os.path.join(folder, 'files')
    nonempty_files = []
    for root, _, names in os.walk(files_root):
        for nm in names:
            p = os.path.join(root, nm)
            if os.path.getsize(p) > 0: nonempty_files.append(p)
    if rubric:
        if not (os.path.isfile(fm) and os.path.getsize(fm) > 0):
            bad.append('%s: rubric task without non-empty final_message' % tid)
    else:
        if not nonempty_files:
            bad.append('%s: non-rubric task without a non-empty deliverable file' % tid)
if bad:
    print('  FAIL  G6 deliverable shape: %d task(s)' % len(bad))
    for b in bad[:8]: print('  ..      ' + b)
    sys.exit(1)
else:
    print('  PASS  G6 every dev task has the shape its grader reads')
PY
)
  printf '%s\n' "$g6"
  if printf '%s' "$g6" | grep -q '  FAIL  G6'; then fail=$((fail+1)); else pass=$((pass+1)); fi
else
  note "G6 skipped (dev_set.yaml or artifacts/ missing)"
fi

# G7 writeup / figures / SHA
W="$DIR/writeup"
if [ -f "$W/WRITEUP.md" ]; then
  words=$(python3 - "$W/WRITEUP.md" <<'PY'
import re, sys
s = open(sys.argv[1], encoding='utf-8').read()
base = re.sub(r'<!--.*?-->', '', s, flags=re.S).rstrip().rstrip('-').rstrip()
def toks(t):
    return [x for x in re.split(r'\s+', t) if re.search(r'[A-Za-z0-9\u4e00-\u9fff]', x)]
img = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', base)
img = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', img)
syn = re.sub(r'[#*_`>]', ' ', base)
hyph = re.sub(r'[-/]', ' ', syn)
gate = [len(toks(base)), len(toks(img)), len(toks(syn))]
print(max(gate), ','.join(str(c) for c in gate + [len(toks(hyph))]))
PY
)
  wmax=${words%% *}; wdetail=${words#* }
  [ "$wmax" -le 2000 ] && ok "G7 WRITEUP words max=$wmax <= 2000 [raw,img,syntax|hyphen-info = $wdetail]" \
    || bad "G7 WRITEUP words max=$wmax > 2000 [$wdetail]"
  figs=$(find "$W" -name '*.png' -size +0 | wc -l)
  [ "$figs" -ge 5 ] && ok "G7 $figs png (4 figures + cover)" || bad "G7 only $figs png found"
  big=$(find "$W" -name '*.png' -size +1M | wc -l)
  [ "$big" -eq 0 ] && ok "G7 every png < 1 MiB" || bad "G7 $big png >= 1 MiB"
else
  note "G7 writeup/WRITEUP.md not present in this tree"
fi
if [ -f "$W/KAGGLE_PACK.md" ]; then
  shaline=$(grep -m1 -oE '\b[0-9a-f]{40}\b' "$W/KAGGLE_PACK.md" || true)
  if [ -n "$shaline" ] && [ "$shaline" = "$HEAD_SHA" ]; then
    ok "G7 KAGGLE_PACK 40-hex == HEAD (safe to paste)"
  else
    note "G7 KAGGLE_PACK 40-hex (${shaline:-none}) != HEAD ($HEAD_SHA): do NOT paste the pack value; paste HEAD by hand and re-check the description"
  fi
fi

# G8 leftover references that must not ship in the final tree
hits=$(git -C "$DIR" grep -nE 'api\.siliconflow\.cn|SILICONFLOW_|zai-org' -- '*.py' '*.yml' '*.yaml' 2>/dev/null | head -3)
if [ -n "$hits" ]; then
  bad "G8 SiliconFlow reference in code/workflow: $(printf '%s' "$hits" | tr '\n' ' ' | cut -c1-220)"
else
  ok "G8 no SiliconFlow endpoint/key in code or workflow"
fi

echo "== summary: pass=$pass fail=$fail"
[ "$fail" -eq 0 ] && echo "== STAGE 2 GATE: PASS" || echo "== STAGE 2 GATE: FAIL"
exit $([ "$fail" -eq 0 ] && echo 0 || echo 1)