#!/usr/bin/env python3
"""Drop stale pre-existing task folders that shard artifacts drag along.

Each shard job starts from a checkout of `stage2-artifacts`, whose
`artifacts/` already holds an OLD `footing-settlement-verification` folder
(model glm-5.2, harness tree 0b21cbf..., reward 0.0). `kit`'s export into the
entry keeps other tasks' folders ("preserving other tasks' folders and merging
their manifests"), so every shard artifact ends up carrying that old footing
PLUS its own new tasks.

Merging five such shard trees with the FRESH footing (run 50300299707, tree
0b139397..., reward 0.387) would then die on a file conflict
(final_message.md / trajectory.json differ) and on a manifest task conflict.

This tool removes, from each shard dir, every task that the fresh dir (passed
with --keep-from) supersedes: its manifest entry and its folder.

Usage:
    prune_stale.py --keep-from <fresh dir> <shard dir> [<shard dir> ...]
Exit: 0 (pruned or nothing to do), 3 bad input.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path


def root_of(d: Path) -> Path:
    return d / "artifacts" if (d / "artifacts").is_dir() else d


def main(argv: list[str]) -> int:
    keep = None
    dirs: list[str] = []
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == "--keep-from":
            keep = Path(argv[i + 1]); i += 2
        else:
            dirs.append(a); i += 1
    if not keep or not dirs:
        print(__doc__, file=sys.stderr); return 3
    km = root_of(keep) / "manifest.json"
    if not km.is_file():
        print(f"!! --keep-from has no manifest: {km}", file=sys.stderr); return 3
    keep_ids = set((json.loads(km.read_text()).get("tasks") or {}).keys())
    for d in dirs:
        r = root_of(Path(d))
        mp = r / "manifest.json"
        if not mp.is_file():
            continue
        m = json.loads(mp.read_text())
        tasks = m.get("tasks") or {}
        stale = sorted(t for t in tasks if t in keep_ids)
        if not stale:
            continue
        for t in stale:
            tasks.pop(t, None)
            folder = r / t
            if folder.is_dir():
                shutil.rmtree(folder)
            print(f"pruned stale {t} from {d} (superseded by --keep-from)")
        m["tasks"] = tasks
        mp.write_text(json.dumps(m, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))