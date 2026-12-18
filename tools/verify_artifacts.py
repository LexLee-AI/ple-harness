#!/usr/bin/env python3
"""Dev-run artifact acceptance check for the Stage 2 branch.

Usage:
    python3 tools/verify_artifacts.py [entry] [--allow-model-mismatch]

`kit artifacts <entry>` is the authority (limits, warnings, refusals); this is a
fast, dependency-free summary of the same rules from docs/rules.md and
docs/artifacts.md, tuned for the Stage 2 dev run (29 dev tasks, artifacts pushed
to `stage2-artifacts`):

  A  submission.yaml declares a google-cloud/<id> model
  B  artifacts/manifest.json exists and manifest.harness.model_api equals the
     declared model_api (artifacts must come from runs of the declared model).
     With --allow-model-mismatch a difference is a WARN instead of a FAIL: the
     dev run exports artifacts under google-cloud/gemma-4-26b (the sponsored id
     we can self-host) while the final entry declares google-cloud/gemini-4-neon.
     That difference must be stated in the writeup.
  C  every task's manifest tree equals manifest.harness.tree (the last run's
     harness = the harness in this commit); mismatches name the stale tasks
  D  manifest.harness.dirty is False (exported from a committed tree)
  E  at least one task folder has a payload, and every folder has either a
     file under files/ or a non-empty final_message.md

Exit code 0 when every required check passes, 1 otherwise.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

MODEL_RE = re.compile(r"^\s*model_api\s*:\s*[\"']?([^\s\"'#]+)", re.M)


def main(argv: list[str]) -> int:
  args: list[str] = []
  flags: set[str] = set()
  flags_map: dict[str, str] = {}
  it = iter(argv[1:])
  for a in it:
    if a.startswith("--"):
      if "=" in a:
        k, v = a.split("=", 1)
        flags.add(k)
        flags_map[k] = v
      elif a == "--expect-tasks":
        # value follows
        flags.add(a)
        flags_map[a] = next(it, "29")
      else:
        flags.add(a)
    else:
      args.append(a)
  unknown = set(flags) - {"--allow-model-mismatch", "--expect-tasks"}
  if unknown:
    print(f"unknown flag(s): {', '.join(sorted(unknown))}", file=sys.stderr)
    return 2
  entry = pathlib.Path(args[0] if args else ".").resolve()
  ok = True

  def say(good: bool, label: str, detail: str = "") -> None:
    nonlocal ok
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} {label}{': ' + detail if detail else ''}")

  def warn(label: str, detail: str = "") -> None:
    print(f"  WARN {label}{': ' + detail if detail else ''}")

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
    print("VERDICT: FAIL")
    return 1
  manifest = json.loads(mpath.read_text(encoding="utf-8"))
  harness = manifest.get("harness") or {}
  made_with = harness.get("model_api")
  if made_with == model_api:
    say(True, "B manifest.harness.model_api", repr(made_with))
  elif "--allow-model-mismatch" in flags:
    warn("B manifest.harness.model_api",
         f"artifacts made with {made_with!r}, entry declares {model_api!r}"
         " - disclose in the writeup (dev run vs Stage 2 model)")
  else:
    say(False, "B manifest.harness.model_api",
        f"{made_with!r} vs declared {model_api!r}")
  say(not harness.get("dirty"), "D manifest.harness.dirty",
      str(harness.get("dirty")))
  top_tree = harness.get("tree")
  tasks = manifest.get("tasks") or {}
  stale = sorted(t for t, e in tasks.items()
                 if not isinstance(e, dict) or e.get("tree") != top_tree)
  say(not stale, "C every task tree == manifest.harness.tree",
      f"stale: {', '.join(stale)}" if stale else f"{len(tasks)} task(s)")
  expect = int(flags_map.get("--expect-tasks", 29))
  covered = len(tasks)
  say(covered >= expect, "C2 dev task coverage",
      f"{covered} of {expect} dev task(s) in the manifest")

  # E: payload, with a per-task count that makes "29 of 29 usable" checkable
  root = entry / "artifacts"
  usable, empty = 0, []
  for t in sorted(tasks):
    folder = root / t
    files = ([p for p in (folder / "files").rglob("*") if p.is_file()]
             if (folder / "files").is_dir() else [])
    fm = folder / "final_message.md"
    has_fm = fm.is_file() and fm.read_bytes().strip() != b""
    if files or has_fm:
      usable += 1
      print(f"       {t}: {len(files)} file(s)"
            f"{', final_message' if has_fm else ''}")
    else:
      empty.append(t)
  # 1 of 29 is not a pass: every dev task listed in the manifest must carry a
  # payload, otherwise the entry cannot claim a 29/29 dev run.
  say(len(empty) == 0 and usable >= expect, "E every dev task has a payload",
      f"{usable} of {max(len(tasks), expect)} usable"
      + (f", empty: {', '.join(empty)}" if empty else ""))
  if empty:
    print(f"       no payload (grade as nothing to grade): {', '.join(empty)}")

  print("VERDICT:", "PASS" if ok else "FAIL")
  return 0 if ok else 1


if __name__ == "__main__":
  sys.exit(main(sys.argv))