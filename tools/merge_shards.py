#!/usr/bin/env python3
"""Merges the per-shard artifact trees of a sharded `eval` run into one tree.

Each shard of `.github/workflows/ple-kit.yml` uploads `artifacts/<task>/...`
plus its own `manifest.json`. Writing one merged `artifacts/` by hand (cp -r)
loses two things this script checks:

  * every task keeps the harness tree of the run it came from — a shard built
    from a different commit would silently mix submissions that the evaluator
    replays with a different harness;
  * a task directory that holds no payload is refused instead of being
    committed, because `1 of 29 usable` is worse than a visible gap.

Usage:
  python3 tools/merge_shards.py --shards shards/ --out artifacts_merged/
  python3 tools/merge_shards.py --shards shards/ --out out/ --dry-run
  python3 tools/merge_shards.py --shard a/ --shard b/ --out out/ --expect 29

Shard directories are discovered as `*/artifacts` (an uploaded artifact tree
usually unpacks as `<name>/artifacts/...`); a directory that already looks like
an artifacts root is accepted too.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from dataclasses import dataclass, field


MANIFEST_KEYS = ("format", "dev_set", "model_api")


@dataclass
class Shard:
  name: str
  root: str
  manifest: dict = field(default_factory=dict)

  @property
  def tree(self) -> str:
    harness = self.manifest.get("harness") or {}
    return str(harness.get("tree") or "")

  @property
  def model(self) -> str:
    harness = self.manifest.get("harness") or {}
    return str(self.manifest.get("model_api") or harness.get("model_api") or "")

  @property
  def tasks(self) -> list[str]:
    raw = self.manifest.get("tasks")
    if isinstance(raw, dict):
      # Real ple-kit manifest: {"tasks": {<task_id>: {...}}}
      return [str(tid) for tid in raw]
    out = []
    for t in raw or []:
      if isinstance(t, dict):
        tid = str(t.get("task_id") or t.get("id") or "")
      else:
        tid = str(t)
      if tid:
        out.append(tid)
    return out


def find_root(path: str) -> str | None:
  """Returns the artifacts root inside `path`, or None."""
  if os.path.isfile(os.path.join(path, "manifest.json")):
    return path
  inner = os.path.join(path, "artifacts")
  if os.path.isfile(os.path.join(inner, "manifest.json")):
    return inner
  if os.path.isdir(inner):
    return inner
  return None


def load_shard(path: str) -> Shard:
  root = find_root(path)
  name = os.path.basename(os.path.normpath(path))
  shard = Shard(name=name, root=root or path)
  if not root:
    return shard
  mpath = os.path.join(root, "manifest.json")
  try:
    with open(mpath, "r", encoding="utf-8") as fh:
      shard.manifest = json.load(fh)
  except (OSError, json.JSONDecodeError) as exc:
    print(f"error: {mpath}: {exc}", file=sys.stderr)
    shard.manifest = {}
  return shard


def payload_files(task_dir: str) -> tuple[int, int]:
  """Counts non-empty files and total bytes under a task directory."""
  n = total = 0
  for cur, _, files in os.walk(task_dir):
    for fn in files:
      p = os.path.join(cur, fn)
      try:
        size = os.path.getsize(p)
      except OSError:
        continue
      if size > 0:
        n += 1
        total += size
  return n, total


def task_entries(manifest: dict) -> dict[str, dict]:
  raw = manifest.get("tasks")
  if isinstance(raw, dict):
    # Real ple-kit manifest: keyed by task id.
    return {str(tid): entry for tid, entry in raw.items() if isinstance(entry, dict)}
  out = {}
  for item in raw or []:
    if isinstance(item, dict):
      tid = str(item.get("task_id") or item.get("id") or "")
      if tid:
        out[tid] = item
  return out


def main(argv: list[str] | None = None) -> int:
  ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  ap.add_argument("--shards", default="", help="directory holding one subdirectory per shard")
  ap.add_argument("--shard", action="append", default=[], help="a shard directory (repeatable)")
  ap.add_argument("--out", required=True, help="merged artifacts root to create")
  ap.add_argument("--expect", type=int, default=0, help="required number of usable tasks")
  ap.add_argument("--allow-model-mismatch", action="store_true",
                  help="do not refuse when shards disagree on model_api")
  ap.add_argument("--dry-run", action="store_true", help="report what would be merged, write nothing")
  ap.add_argument("--force", action="store_true", help="merge even when --expect is not met")
  args = ap.parse_args(argv)

  paths = list(args.shard)
  if args.shards:
    if not os.path.isdir(args.shards):
      print(f"error: no such directory: {args.shards}", file=sys.stderr)
      return 2
    paths += [
        os.path.join(args.shards, d)
        for d in sorted(os.listdir(args.shards))
        if os.path.isdir(os.path.join(args.shards, d))
    ]
  if not paths:
    print("error: pass --shards DIR or --shard DIR", file=sys.stderr)
    return 2

  shards = [load_shard(p) for p in paths]
  errors: list[str] = []
  for sh in shards:
    if not sh.manifest:
      errors.append(f"{sh.name}: no manifest.json under {sh.root}")
  if errors:
    for e in errors:
      print(f"error: {e}", file=sys.stderr)
    return 1

  # 1. Every shard must come from the same harness tree and the same model.
  trees = {sh.tree for sh in shards if sh.tree}
  if len(trees) > 1:
    detail = ", ".join(f"{sh.name}={sh.tree or '?'}" for sh in shards)
    print(f"error: shards disagree on harness.tree: {detail}", file=sys.stderr)
    return 1
  models = {sh.model for sh in shards}
  models.discard("")
  if len(models) > 1 and not args.allow_model_mismatch:
    detail = ", ".join(f"{sh.name}={sh.model or '?'}" for sh in shards)
    print(f"error: shards disagree on model_api: {detail}", file=sys.stderr)
    return 1

  # 2. A task may appear in one shard only; per-task tree must match the run.
  taken: dict[str, Shard] = {}
  dupes = []
  for sh in shards:
    for tid in sh.tasks:
      if tid in taken:
        dupes.append(f"{tid} ({taken[tid].name}, {sh.name})")
      else:
        taken[tid] = sh
  if dupes:
    print(f"error: task in more than one shard: {', '.join(sorted(dupes)[:10])}", file=sys.stderr)
    return 1

  tree_mismatch = []
  for sh in shards:
    entries = task_entries(sh.manifest)
    for tid, item in entries.items():
      t = str(item.get("tree") or "")
      if sh.tree and t and t != sh.tree:
        tree_mismatch.append(f"{tid}: {t} != {sh.tree} ({sh.name})")
  if tree_mismatch:
    print("error: per-task tree differs from the shard's harness tree: "
          + "; ".join(tree_mismatch[:8]), file=sys.stderr)
    return 1

  # 3. Collect what each task would contribute; refuse empty task dirs.
  plan: list[tuple[str, Shard]] = []
  empty: list[str] = []
  for tid, sh in sorted(taken.items()):
    task_dir = os.path.join(sh.root, tid)
    if not os.path.isdir(task_dir):
      empty.append(f"{tid} (missing in {sh.name})")
      continue
    n, total = payload_files(task_dir)
    if n == 0 or total == 0:
      empty.append(f"{tid} (empty in {sh.name})")
      continue
    plan.append((tid, sh))

  usable = len(plan)
  if empty and not args.force:
    print(f"error: {len(empty)} task dir(s) hold no payload, refused"
          f" (pass --force to merge the rest): {', '.join(empty[:8])}", file=sys.stderr)
    return 1
  if args.expect and usable < args.expect and not args.force:
    print(f"error: {usable} task(s) usable, {args.expect} expected"
          f" (pass --force to merge anyway): {', '.join(empty[:8])}", file=sys.stderr)
    return 1

  # Real ple-kit manifest schema: {"format", "dev_set", "created", "harness",
  # "tasks": {<task_id>: {...}}}.  Keep "tasks" as a dict keyed by task id (the
  # kit manifest and qa/accept_run.py iterate it as a dict), and keep the harness
  # block of the (identical) shards.
  created = max((str(sh.manifest.get("created") or "") for sh in shards), default="")
  merged_manifest = {
      "format": shards[0].manifest.get("format"),
      "dev_set": shards[0].manifest.get("dev_set"),
  }
  if created:
    merged_manifest["created"] = created
  merged_manifest["harness"] = dict(shards[0].manifest.get("harness") or {})
  merged_manifest["tasks"] = {
      tid: dict(task_entries(sh.manifest).get(tid, {})) for tid, sh in plan
  }
  for key in MANIFEST_KEYS:
    vals = {json.dumps(sh.manifest.get(key), sort_keys=True) for sh in shards}
    if len(vals) > 1:
      print(f"warning: shards disagree on {key}: "
            + ", ".join(f"{sh.name}={sh.manifest.get(key)!r}" for sh in shards),
            file=sys.stderr)

  print(f"shards: {', '.join(sh.name for sh in shards)}")
  print(f"harness tree: {next(iter(trees), '?')}")
  print(f"model_api: {shards[0].model or '?'}")
  print(f"usable: {usable}" + (f" / expected {args.expect}" if args.expect else ""))
  if empty:
    print(f"empty or missing: {', '.join(empty)}")

  if args.dry_run:
    for tid, sh in plan:
      n, total = payload_files(os.path.join(sh.root, tid))
      print(f"  would copy {tid}: {n} file(s), {total} bytes from {sh.name}")
    print("dry run: nothing written")
    return 0

  if os.path.isdir(args.out) and os.listdir(args.out):
    if not args.force:
      print(f"error: {args.out} is not empty (pass --force to overwrite)", file=sys.stderr)
      return 1
    shutil.rmtree(args.out)
  os.makedirs(args.out, exist_ok=True)
  for tid, sh in plan:
    shutil.copytree(os.path.join(sh.root, tid), os.path.join(args.out, tid))
  with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8") as fh:
    json.dump(merged_manifest, fh, indent=2, sort_keys=True)
    fh.write("\n")
  print(f"wrote {args.out}: {usable} task(s), manifest.json")
  return 0


if __name__ == "__main__":
  sys.exit(main())