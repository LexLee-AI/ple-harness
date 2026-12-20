"""Tests tools/merge_shards.py on synthetic shard trees (offline, no API).

Run: python3 tests/test_merge_shards.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOL = os.path.join(ROOT, "tools", "merge_shards.py")
PY = sys.executable
FAILED = []


def check(name, cond, detail=""):
  if cond:
    print(f"ok   {name}")
  else:
    print(f"FAIL {name} {detail}")
    FAILED.append(name)


def make_shard(base, name, tasks, tree="abc1234", model="google-cloud/gemini-4-neon",
               payload=True, created="2026-12-19T16:00:00Z"):
  """Builds a shard with the real ple-kit manifest schema: tasks is a dict keyed by id."""
  root = os.path.join(base, name, "artifacts")
  os.makedirs(root, exist_ok=True)
  entries = {}
  for tid in tasks:
    d = os.path.join(root, tid)
    os.makedirs(d, exist_ok=True)
    if payload:
      with open(os.path.join(d, "answer.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"payload for {tid}\n")
    entries[tid] = {"run": "run-x", "trial": tid + "__abc", "ended": "ok", "reward": 0.5,
                    "tree": tree, "dev_set": "dev-29", "files": {"answer.txt": "x"}}
  with open(os.path.join(root, "manifest.json"), "w", encoding="utf-8") as fh:
    json.dump({"format": 1, "dev_set": "dev-29", "created": created,
               "harness": {"name": "lex-ple-harness", "model_api": model,
                           "tree": tree, "commit": tree, "dirty": False},
               "tasks": entries}, fh)
  return os.path.join(base, name)


def run(*args):
  return subprocess.run([PY, TOOL, *args], capture_output=True, text=True,
                        check=False)


def main():
  base = tempfile.mkdtemp(prefix="merge_shards_")
  try:
    # Happy path: two shards, disjoint tasks.
    a = make_shard(base, "shard-0", ["t01", "t02"])
    b = make_shard(base, "shard-1", ["t03"])
    shards = os.path.join(base, "shards")
    os.makedirs(shards, exist_ok=True)
    shutil.copytree(a, os.path.join(shards, "shard-0"))
    shutil.copytree(b, os.path.join(shards, "shard-1"))
    out = os.path.join(base, "merged")

    r = run("--shards", shards, "--out", out, "--dry-run")
    check("dry-run exits 0", r.returncode == 0, r.stderr.strip())
    check("dry-run writes nothing", not os.path.exists(out))
    check("dry-run reports the plan", "would copy t01" in r.stdout, r.stdout[-300:])

    r = run("--shards", shards, "--out", out, "--expect", "3")
    check("merge exits 0", r.returncode == 0, r.stderr.strip())
    mpath = os.path.join(out, "manifest.json")
    check("merged manifest exists", os.path.isfile(mpath))
    merged = json.load(open(mpath, encoding="utf-8"))
    check("merged has 3 tasks", len(merged["tasks"]) == 3, str(len(merged["tasks"])))
    check("merged tasks is a dict keyed by id", isinstance(merged["tasks"], dict)
          and set(merged["tasks"]) == {"t01", "t02", "t03"}, str(type(merged["tasks"])))
    check("merged keeps the harness tree", merged["harness"]["tree"] == "abc1234")
    check("merged keeps harness.model_api",
          merged["harness"]["model_api"] == "google-cloud/gemini-4-neon")
    check("merged copies payloads", os.path.isfile(os.path.join(out, "t03", "answer.txt")))
    check("merged manifest is sorted-stable",
          list(merged["tasks"]) == ["t01", "t02", "t03"], str(list(merged["tasks"])))
    check("merged keeps created", merged.get("created") == "2026-12-19T16:00:00Z",
          str(merged.get("created")))

    # Refuses to overwrite a non-empty output without --force.
    r = run("--shards", shards, "--out", out)
    check("refuses non-empty --out", r.returncode == 1 and "not empty" in r.stderr)

    # Per-task tree drift inside one manifest is refused.
    bad = make_shard(os.path.join(base, "bad"), "shard-2", ["t04"])
    mp = os.path.join(bad, "artifacts", "manifest.json")
    man = json.load(open(mp, encoding="utf-8"))
    man["tasks"]["t04"]["tree"] = "deadbee"
    json.dump(man, open(mp, "w", encoding="utf-8"))
    r = run("--shard", bad, "--out", os.path.join(base, "x1"))
    check("per-task tree drift refused", r.returncode == 1 and "tree differs" in r.stderr,
          r.stderr.strip())

    # Two shards built from different commits are refused.
    other = make_shard(os.path.join(base, "other"), "shard-3", ["t05"], tree="9999999")
    r = run("--shard", a, "--shard", other, "--out", os.path.join(base, "x2"))
    check("cross-shard tree drift refused", r.returncode == 1 and "harness.tree" in r.stderr,
          r.stderr.strip())

    # Duplicate task across shards is refused.
    dup = make_shard(os.path.join(base, "dup"), "shard-4", ["t01"])
    r = run("--shard", a, "--shard", dup, "--out", os.path.join(base, "x3"))
    check("duplicate task refused", r.returncode == 1 and "more than one shard" in r.stderr,
          r.stderr.strip())

    # Empty task dir is refused (and named), --force merges but still reports it.
    empty = make_shard(os.path.join(base, "empty"), "shard-5", ["t06"], payload=False)
    r = run("--shard", empty, "--out", os.path.join(base, "x4"))
    check("empty task dir refused", r.returncode == 1 and "empty in shard-5" in r.stderr,
          r.stderr.strip())
    r = run("--shard", empty, "--out", os.path.join(base, "x4"), "--force")
    check("--force merges an empty shard but reports 0 usable",
          r.returncode == 0 and "usable: 0" in r.stdout, r.stdout[-300:])

    # --expect is enforced.
    r = run("--shards", shards, "--out", os.path.join(base, "x5"), "--expect", "29")
    check("--expect 29 refused with 3 usable",
          r.returncode == 1 and "29 expected" in r.stderr, r.stderr.strip())

    # A shard whose manifest is missing is refused.
    bare = os.path.join(base, "bare")
    os.makedirs(os.path.join(bare, "artifacts"), exist_ok=True)
    r = run("--shard", bare, "--out", os.path.join(base, "x6"))
    check("missing manifest refused", r.returncode == 1 and "no manifest.json" in r.stderr,
          r.stderr.strip())

    # model_api drift is a warning, not a silent pass, unless allowed.
    m2 = make_shard(os.path.join(base, "m2"), "shard-6", ["t07"], model="google-cloud/glm-5.2")
    r = run("--shard", a, "--shard", m2, "--out", os.path.join(base, "x7"))
    check("model_api drift refused", r.returncode == 1 and "model_api" in r.stderr,
          r.stderr.strip())
  finally:
    shutil.rmtree(base, ignore_errors=True)

  print()
  if FAILED:
    print(f"FAILED {len(FAILED)}: {', '.join(FAILED)}")
    return 1
  print("ALL PASSED")
  return 0


if __name__ == "__main__":
  sys.exit(main())