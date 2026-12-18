#!/usr/bin/env python3
"""Merge the per-shard `artifacts/` trees of one 5-shard eval run into one.

The runbook's step 3 (`bash /tmp/ple_merge.sh <run_id>`) points at a file that
lives only in /tmp on one machine. This is the repo version.

    python3 analysis/merge_shards.py <run_id> [--repo owner/name] [--out DIR] \
        [--expect 29] [--verify]

What it does
  1. lists the run's artifacts and keeps `ple-artifacts-<run_id>-s<shard>`;
  2. downloads each with `gh run download`;
  3. unions the task directories under `artifacts/`;
  4. unions `manifest.json` -> `tasks` (per-task entries) instead of letting the
     last shard win, which is what a naive `cp -r` would do;
  5. prints coverage (`n/29`), the missing task ids, and any conflict where two
     shards wrote the same task.

It never pushes. Review the tree, then run `kit artifacts` and
`tools/verify_artifacts.py` yourself (or pass --verify to run the latter).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

EXPECTED = 29


def gh(*args, **kw):
    return subprocess.run(["gh", *args], check=kw.pop("check", True),
                          text=True, capture_output=True, **kw)


def list_artifacts(repo, run_id):
    out = gh("api", f"repos/{repo}/actions/runs/{run_id}/artifacts",
             "--paginate", "--jq",
             '[.artifacts[] | {name: .name, size: .size_in_bytes, expired: .expired}]')
    items = json.loads(out.stdout or "[]")
    prefix = f"ple-artifacts-{run_id}-s"
    return [a for a in items if a["name"].startswith(prefix) and not a["expired"]]


def download(repo, run_id, names, dest):
    for n in names:
        gh("run", "download", str(run_id), "-R", repo, "-n", n, "-D", os.path.join(dest, n))
        print(f"  downloaded {n}")


def shard_roots(base):
    """Every directory that looks like an artifacts/ root inside base."""
    roots = []
    for dp, dns, fns in os.walk(base):
        if "manifest.json" in fns and any(
                os.path.isdir(os.path.join(dp, d)) for d in dns):
            roots.append(dp)
    return roots


def task_dirs(root):
    return {d for d in os.listdir(root)
            if os.path.isdir(os.path.join(root, d)) and d != "__pycache__"}


def merge(repo, run_id, out, expect, verify):
    arts = list_artifacts(repo, run_id)
    if not arts:
        sys.exit(f"no live ple-artifacts-{run_id}-s* artifacts on {repo} "
                 f"(expired, renamed, or wrong run id)")
    print(f"run {run_id}: {len(arts)} shard artifact(s): "
          f"{', '.join(a['name'] for a in arts)}")

    tmp = tempfile.mkdtemp(prefix=f"merge-{run_id}-")
    download(repo, run_id, [a["name"] for a in arts], tmp)

    roots = shard_roots(tmp)
    if not roots:
        sys.exit(f"nothing that looks like an artifacts/ tree under {tmp}")

    os.makedirs(out, exist_ok=True)
    tasks, conflicts, manifests = {}, [], []
    for root in sorted(roots):
        mf = os.path.join(root, "manifest.json")
        try:
            manifests.append(json.load(open(mf, encoding="utf-8")))
        except Exception as e:
            print(f"  warn: unreadable manifest in {root}: {e}")
        for t in sorted(task_dirs(root)):
            dst = os.path.join(out, t)
            if os.path.exists(dst) and any(os.scandir(dst)):
                conflicts.append(t)
            shutil.copytree(os.path.join(root, t), dst, dirs_exist_ok=True)
            tasks[t] = tasks.get(t, 0) + 1

    if manifests:
        best = max(manifests, key=lambda m: len(m.get("tasks") or {}))
        merged = dict(best)
        all_tasks = {}
        for m in manifests:
            all_tasks.update(m.get("tasks") or {})
        merged["tasks"] = {k: all_tasks[k] for k in sorted(all_tasks)}
        created = sorted(m.get("created", "") for m in manifests if m.get("created"))
        if created:
            merged["created"] = created[0]
        json.dump(merged, open(os.path.join(out, "manifest.json"), "w", encoding="utf-8"),
                  indent=2, ensure_ascii=False, sort_keys=False)
        print(f"manifest: {len(merged['tasks'])} task entries "
              f"(union of {len(manifests)} shard manifests)")

    missing = expect - len(tasks)
    print(f"\ntasks merged: {len(tasks)}/{expect}"
          + (f"  missing {missing}" if missing else "  complete"))
    if missing:
        known = set((max(manifests, key=lambda m: len(m.get("tasks") or {}))
                     .get("tasks") or {})) if manifests else set()
        print("  not in this run: " + ", ".join(sorted(known - set(tasks)) or ["(unknown)"]))
    if conflicts:
        print("  CONFLICT, written by more than one shard: " + ", ".join(sorted(set(conflicts))))

    if verify:
        v = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                         "tools", "verify_artifacts.py")
        if os.path.exists(v):
            print("\n-- tools/verify_artifacts.py")
            subprocess.run([sys.executable, v, out])
        else:
            print("verify skipped: tools/verify_artifacts.py not found")
    print(f"\nmerged tree: {out}\ntemp downloads kept at: {tmp}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id", type=int)
    ap.add_argument("--repo", default="ijok86037-cyber/ple-harness")
    ap.add_argument("--out", default="")
    ap.add_argument("--expect", type=int, default=EXPECTED)
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    out = a.out or os.path.join(tempfile.gettempdir(), f"ple-merged-{a.run_id}")
    merge(a.repo, a.run_id, out, a.expect, a.verify)


if __name__ == "__main__":
    main()