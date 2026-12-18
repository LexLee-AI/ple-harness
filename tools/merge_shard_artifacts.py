#!/usr/bin/env python3
"""Merges the per-shard `artifacts/` trees of a sharded `ple-kit` eval run.

Sharded eval (`inputs.shards > 1`) runs `eval/run.py` on disjoint task lists in
parallel jobs and uploads each job's `artifacts/` as the GitHub artifact
`ple-artifacts-<run_id>-s<shard>`. Each of those trees carries its own
`manifest.json` listing only that shard's tasks, so they cannot simply be copied
over one another, and five jobs cannot push five commits to the same branch
(they would race on `artifacts/manifest.json`).

This tool merges them into one tree that `kit artifacts` accepts:

    gh run download <run_id> -R ijok86037-cyber/ple-harness -D shards
    python3 tools/merge_shard_artifacts.py --out artifacts-merged shards/ple-artifacts-*
    rm -rf artifacts && mv artifacts-merged artifacts
    git add -A artifacts && git commit -m "stage2 dev artifacts: 29/29 (sharded)"

It refuses to merge trees whose harness digest, model_api, dev-set digest or
manifest format differ (those artifacts did not come from one harness), and it
refuses two shards that claim the same task with different contents. The output
keeps each task folder byte for byte; only `manifest.json` is rewritten, with
`tasks` sorted and `created` set to the newest input.

Usage:
    python3 tools/merge_shard_artifacts.py --out DIR [--expect N] SHARD [SHARD...]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys

MANIFEST = "manifest.json"


def artifacts_root(path: pathlib.Path) -> pathlib.Path:
  """Returns `path/artifacts` when it exists, else `path` itself."""
  nested = path / "artifacts"
  return nested if nested.is_dir() else path


def load(path: pathlib.Path) -> tuple[pathlib.Path, dict]:
  root = artifacts_root(path)
  manifest = root / MANIFEST
  if not manifest.is_file():
    sys.exit(f"{path}: no {MANIFEST} (looked in {root})")
  return root, json.loads(manifest.read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
  ap = argparse.ArgumentParser(description=__doc__,
                               formatter_class=argparse.RawDescriptionHelpFormatter)
  ap.add_argument("--out", required=True, help="directory to write artifacts/ into")
  ap.add_argument("--expect", type=int, default=0,
                  help="expected number of tasks (0 = do not check)")
  ap.add_argument("shards", nargs="+", help="downloaded shard directories")
  a = ap.parse_args(argv[1:])

  out = pathlib.Path(a.out).resolve()
  merged = None
  tasks: dict[str, dict] = {}
  owner: dict[str, pathlib.Path] = {}
  dev_sets, trees = set(), set()

  for shard in a.shards:
    root, man = load(pathlib.Path(shard))
    harness = man.get("harness") or {}
    key = (man.get("format"), harness.get("tree"), harness.get("model_api"),
           man.get("dev_set"))
    if merged is None:
      merged = man
    elif key != (merged.get("format"), (merged.get("harness") or {}).get("tree"),
                 (merged.get("harness") or {}).get("model_api"),
                 merged.get("dev_set")):
      sys.exit(f"{shard}: different harness/format/dev_set than the first shard;"
               " these artifacts did not come from one run of one harness")
    dev_sets.add(man.get("dev_set"))
    trees.add(harness.get("tree"))
    for task, entry in (man.get("tasks") or {}).items():
      if task in tasks and tasks[task] != entry:
        sys.exit(f"{shard}: task {task!r} also appears in {owner[task]} with"
                 " different contents; refusing to pick one")
      tasks[task] = entry
      owner.setdefault(task, pathlib.Path(shard))

  if len(dev_sets) != 1 or len(trees) != 1:
    sys.exit("shards disagree on the dev set or the harness tree")

  out.mkdir(parents=True, exist_ok=True)
  copied = 0
  for task in sorted(tasks):
    src = artifacts_root(owner[task]) / task
    dst = out / task
    if dst.exists():
      shutil.rmtree(dst)
    if src.is_dir():
      shutil.copytree(src, dst)
      copied += 1
    else:
      print(f"warning: {task}: no folder in {owner[task]}, listed only in manifest")

  merged = dict(merged)
  merged["created"] = max((m.get("created") or "") for m in
                          (json.loads((artifacts_root(pathlib.Path(s)) / MANIFEST)
                                      .read_text(encoding="utf-8"))
                           for s in a.shards))
  merged["tasks"] = {t: tasks[t] for t in sorted(tasks)}
  (out / MANIFEST).write_text(json.dumps(merged, indent=1) + "\n", encoding="utf-8")

  print(f"merged {len(a.shards)} shard(s) -> {out}")
  print(f"  tasks in manifest: {len(tasks)}; folders copied: {copied}")
  print(f"  harness: {merged['harness'].get('name')} "
        f"{merged['harness'].get('model_api')} tree={str(merged['harness'].get('tree'))[:12]}")
  if a.expect and len(tasks) != a.expect:
    print(f"  EXPECTED {a.expect} tasks: {a.expect - len(tasks)} still missing")
    return 1
  return 0


if __name__ == "__main__":
  sys.exit(main(sys.argv))