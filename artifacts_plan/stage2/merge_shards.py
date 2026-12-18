#!/usr/bin/env python3
"""Merge per-shard `artifacts/` trees produced by ple-kit's sharded eval.

Why this exists: with `shards=k`, each matrix job runs its own slice of tasks and
uploads its own `artifacts/` tree. Two things break if you just copy the trees on
top of each other:

  * `artifacts/manifest.json` is a SHARED file holding a `tasks` dict keyed by task
    id. Every shard writes a manifest that knows only about its own tasks, so a
    plain copy keeps the last shard's manifest and silently drops everybody else's
    entries -- `kit artifacts` then treats those tasks as missing even though their
    files are on disk.
  * Nothing detects two shards writing the same relative path with different
    content (a mis-sliced or duplicated task), so the result depends on copy order.

This tool unions the trees, merges the manifests by task key, and fails loudly on
conflicts or missing tasks.

Usage:
    merge_shards.py --out /tmp/merged --expect 29 runs/s0 runs/s1 runs/s2
    merge_shards.py --out /tmp/merged --tasks a,b,c runs/*        (checks coverage)

Each input dir may be either the `artifacts/` directory itself or a parent that
contains `artifacts/` (that is what `gh run download` gives you).
Exit code: 0 clean, 1 conflicts, 2 missing tasks, 3 bad input / manifest mismatch.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

MANIFEST = "manifest.json"
SHARED_OK = (".gitattributes", ".gitignore")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def artifacts_root(d: Path) -> Path:
    if (d / "artifacts").is_dir():
        return d / "artifacts"
    return d


def collect(root: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for p in root.rglob("*"):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = p
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shards", nargs="+", help="downloaded shard dirs")
    ap.add_argument("--out", required=True, help="destination artifacts/ dir")
    ap.add_argument("--expect", type=int, default=0, help="expected number of tasks")
    ap.add_argument("--tasks", default="", help="comma separated expected task ids")
    ap.add_argument("--on-conflict", choices=("fail", "first"), default="fail")
    ap.add_argument("--allow-harness-mismatch", action="store_true",
                    help="proceed when shards disagree on manifest.harness (default: exit 3)")
    args = ap.parse_args()

    out = Path(args.out)
    trees = []
    for d in args.shards:
        root = Path(d)
        if not root.exists():
            print(f"!! missing shard dir: {d}", file=sys.stderr)
            return 3
        r = artifacts_root(root)
        files = collect(r)
        trees.append((d, r, files))

    # ---- conflicts on ordinary files -------------------------------------
    seen: dict[str, tuple[str, Path]] = {}
    conflicts: list[str] = []
    for d, _, files in trees:
        for rel, p in files.items():
            if rel == MANIFEST:
                continue
            if rel in seen:
                prev_sha, prev_p = seen[rel]
                if sha256(p) != prev_sha:
                    conflicts.append(f"{rel}: {prev_p.parent.parent.name} vs {d}")
                    if args.on_conflict == "first":
                        continue
                # identical content: keep the first copy
                continue
            seen[rel] = (sha256(p), p)

    # ---- manifests -------------------------------------------------------
    manifests: list[tuple[str, dict]] = []
    for d, r, _ in trees:
        mp = r / MANIFEST
        if mp.is_file():
            manifests.append((d, json.loads(mp.read_text())))
        else:
            print(f"?? {d}: no {MANIFEST}", file=sys.stderr)

    tasks: dict[str, dict] = {}
    task_src: dict[str, str] = {}
    task_conflicts: list[str] = []
    for d, m in manifests:
        for tid, entry in (m.get("tasks") or {}).items():
            if tid in tasks:
                if json.dumps(tasks[tid], sort_keys=True) != json.dumps(entry, sort_keys=True):
                    task_conflicts.append(f"{tid}: {task_src[tid]} vs {d}")
                    if args.on_conflict != "first":
                        continue
            else:
                tasks[tid] = entry
                task_src[tid] = d

    harnesses = {json.dumps(m.get("harness") or {}, sort_keys=True) for _, m in manifests}
    dev_sets = {m.get("dev_set") for _, m in manifests if m.get("dev_set")}
    if len(harnesses) > 1:
        print("!! shards disagree on manifest.harness (different code/model ran):", file=sys.stderr)
        for d, m in manifests:
            h = m.get("harness") or {}
            print(f"   {d}: model_api={h.get('model_api')} tree={str(h.get('tree'))[:12]}"
                  f" commit={str(h.get('commit'))[:10]}", file=sys.stderr)
        if not args.allow_harness_mismatch:
            return 3
        print("!! --allow-harness-mismatch: keeping the harness of the newest manifest;"
              " tasks from older trees will show as stale in verify_artifacts.py", file=sys.stderr)
    if len(dev_sets) > 1:
        print(f"!! shards disagree on dev_set: {sorted(dev_sets)}", file=sys.stderr)
        return 3

    # ---- write -----------------------------------------------------------
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for rel, (_, p) in seen.items():
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)

    if manifests:
        # the harness block is taken from the newest manifest (all equal unless overridden)
        import datetime as _dt
        newest = max(manifests, key=lambda dm: dm[1].get("created") or "")
        base = json.loads(json.dumps(newest[1]))
        base["tasks"] = dict(sorted(tasks.items()))
        base["created"] = max((m.get("created") or "") for _, m in manifests) or base.get("created")
        base["merged_from"] = [str(d) for d, _ in manifests]
        (out / MANIFEST).write_text(json.dumps(base, indent=2, sort_keys=False) + "\n")

    # ---- report ----------------------------------------------------------
    per_task_dirs = sorted(p.name for p in out.iterdir() if p.is_dir())
    print(f"shards        : {len(trees)}")
    for d, _, files in trees:
        print(f"  {d}: {len(files)} files")
    print(f"files merged  : {len(seen)}")
    print(f"manifest tasks: {len(tasks)}")
    print(f"task dirs     : {len(per_task_dirs)}")

    rc = 0
    if conflicts:
        print(f"!! file conflicts ({len(conflicts)}):", file=sys.stderr)
        for c in conflicts:
            print("   " + c, file=sys.stderr)
        rc = 1
    if task_conflicts:
        print(f"!! manifest task conflicts ({len(task_conflicts)}):", file=sys.stderr)
        for c in task_conflicts:
            print("   " + c, file=sys.stderr)
        rc = 1

    expected = [t.strip() for t in args.tasks.split(",") if t.strip()]
    if args.expect and len(tasks) != args.expect:
        print(f"!! expected {args.expect} tasks in manifest, got {len(tasks)}", file=sys.stderr)
        rc = 2
    if expected:
        missing = [t for t in expected if t not in tasks]
        extra = [t for t in tasks if t not in expected]
        if missing:
            print(f"!! missing from manifest ({len(missing)}): {', '.join(missing)}", file=sys.stderr)
            rc = 2
        if extra:
            print(f"?? unexpected tasks: {', '.join(extra)}", file=sys.stderr)
        no_dir = [t for t in expected if t not in per_task_dirs]
        if no_dir:
            print(f"?? manifest lists but no directory: {', '.join(no_dir)}", file=sys.stderr)

    print("RESULT:", "clean" if rc == 0 else f"problems (rc={rc})")
    return rc


if __name__ == "__main__":
    sys.exit(main())