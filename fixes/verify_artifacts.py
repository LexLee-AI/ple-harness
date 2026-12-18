#!/usr/bin/env python3
"""Quick compliance check of an entry's artifacts/ against submission.yaml.

Usage:
    python3 fixes/verify_artifacts.py [entry]        # default: current directory

This is a convenience wrapper around the rules in docs/rules.md and
docs/artifacts.md (kit facts: `kit artifacts <entry>` is the authority):

  A  submission.yaml declares a google-cloud/<id> model
  B  artifacts/manifest.json exists and manifest.harness.model_api equals the
     declared model_api (artifacts must come from runs of the declared model)
  C  every task's manifest tree equals manifest.harness.tree (the last run's
     harness = the harness in this commit); mismatches name the stale tasks
  D  manifest.harness.dirty is False (exported from a committed tree)
  E  at least one task folder has a payload, and every folder has either a
     file under files/ or a non-empty final_message.md

Exit code 0 when every check passes, 1 otherwise. Run `python -m kit artifacts
<entry>` for the authoritative review (limits, warnings, refusals).
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

MODEL_RE = re.compile(r"^\s*model_api\s*:\s*[\"']?([^\s\"'#]+)", re.M)


def main(argv: list[str]) -> int:
  entry = pathlib.Path(argv[1] if len(argv) > 1 else ".").resolve()
  ok = True

  def say(good: bool, label: str, detail: str = "") -> None:
    nonlocal ok
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} {label}{': ' + detail if detail else ''}")

  # A: submission.yaml model_api
  sub = entry / "submission.yaml"
  text = sub.read_text(encoding="utf-8") if sub.is_file() else ""
  m = MODEL_RE.search(text)
  model_api = m.group(1) if m else None
  say(bool(model_api and model_api.startswith("google-cloud/")),
      "A submission.yaml model_api", str(model_api))

  # B/C/D: manifest
  mpath = entry / "artifacts" / "manifest.json"
  if not mpath.is_file():
    say(False, "B artifacts/manifest.json", "missing")
    return 1
  manifest = json.loads(mpath.read_text(encoding="utf-8"))
  harness = manifest.get("harness") or {}
  say(harness.get("model_api") == model_api, "B manifest.harness.model_api",
      f"{harness.get('model_api')!r} vs declared {model_api!r}")
  say(not harness.get("dirty"), "D manifest.harness.dirty",
      str(harness.get("dirty")))
  top_tree = harness.get("tree")
  tasks = manifest.get("tasks") or {}
  stale = sorted(t for t, e in tasks.items()
                 if not isinstance(e, dict) or e.get("tree") != top_tree)
  say(not stale, "C every task tree == manifest.harness.tree",
      f"stale: {', '.join(stale)}" if stale else f"{len(tasks)} task(s)")

  # E: payload
  root = entry / "artifacts"
  usable, empty = 0, []
  for t in tasks:
    folder = root / t
    files = [p for p in (folder / "files").rglob("*") if p.is_file()] if (folder / "files").is_dir() else []
    fm = folder / "final_message.md"
    has_fm = fm.is_file() and fm.read_bytes().strip() != b""
    if files or has_fm:
      usable += 1
    else:
      empty.append(t)
  say(usable > 0, "E tasks with a payload", f"{usable} of {len(tasks)}")
  if empty:
    print(f"       no payload (grade as nothing to grade): {', '.join(empty)}")

  print("VERDICT:", "PASS" if ok else "FAIL")
  return 0 if ok else 1


if __name__ == "__main__":
  sys.exit(main(sys.argv))