#!/usr/bin/env python3
"""Extract CFEC state JSONs from chunked log markers.

`serve.write_state` cannot attach a sidecar to a single-file deliverable, so
with CFEC_STATE_ARTIFACTS_ENABLED=1 it also writes one marker line per chunk:

  CFEC_STATE_JSON_BEGIN name=<file> sha256=<hex> size=<n> chunks=<n> seq=<i>/<n> b64=<chunk> CFEC_STATE_JSON_END

This helper scans `runs/**/agent/lex-ple-harness.txt`, verifies every chunk,
decodes the original bytes and writes `<out>/<trial>/<file>.json` plus
manifests for the upload artifact.  Malformed/partial markers fail non-zero.
"""

from __future__ import annotations

import argparse
import base64
import glob
import hashlib
import json
import os
import re
import sys
from typing import Any

MARK_RE = re.compile(
    r"^CFEC_STATE_JSON_BEGIN name=(?P<name>\S+) sha256=(?P<sha>[0-9a-f]{64}) "
    r"size=(?P<size>\d+) chunks=(?P<chunks>\d+) seq=(?P<seq>\d+)/(?P<total>\d+) "
    r"b64=(?P<b64>[A-Za-z0-9+/=]+) CFEC_STATE_JSON_END$")


class StateLogError(Exception):
  pass


def _choose(groups: dict[str, dict[str, Any]]) -> tuple[str, dict[str, Any]]:
  """Returns the latest complete marker group for one state file."""
  complete = [(meta.get("last", -1), sha, meta)
              for sha, meta in groups.items()
              if meta["chunks"] and len(meta["parts"]) == meta["chunks"]]
  if not complete:
    raise StateLogError("incomplete marker chunks for %s" % next(iter(groups)))
  complete.sort(key=lambda x: x[0])
  _, sha, meta = complete[-1]
  b64 = "".join(meta["parts"][i] for i in range(meta["chunks"]))
  try:
    data = base64.b64decode(b64, validate=True)
  except Exception as exc:  # pylint: disable=broad-except
    raise StateLogError("bad base64 for %s: %s" % (sha, str(exc)[:100]))
  if len(data) != meta["size"]:
    raise StateLogError("size mismatch for %s: %d != %d" % (
        sha, len(data), meta["size"]))
  got = hashlib.sha256(data).hexdigest()
  if got != sha:
    raise StateLogError("sha256 mismatch for %s: %s" % (sha, got))
  return sha, {"data": data, "size": meta["size"], "chunks": meta["chunks"]}


def parse_log(path: str) -> dict[str, dict[str, Any]]:
  """Parses one agent log; returns state_name -> {sha,data,size,chunks}."""
  groups: dict[str, dict[str, dict[str, Any]]] = {}
  with open(path, encoding="utf-8", errors="replace") as f:
    for lineno, line in enumerate(f):
      line = line.rstrip("\n")
      if "CFEC_STATE_JSON_BEGIN" not in line:
        continue
      m = MARK_RE.match(line)
      if not m:
        raise StateLogError("%s:%d malformed marker" % (path, lineno + 1))
      name, sha = m.group("name"), m.group("sha")
      size, chunks = int(m.group("size")), int(m.group("chunks"))
      seq, total = int(m.group("seq")), int(m.group("total"))
      if chunks < 1 or total != chunks or not 0 <= seq < chunks:
        raise StateLogError("%s:%d bad chunk index" % (path, lineno + 1))
      by_sha = groups.setdefault(name, {})
      meta = by_sha.setdefault(sha, {"size": size, "chunks": chunks,
                                     "parts": {}, "last": lineno})
      if meta["size"] != size or meta["chunks"] != chunks:
        raise StateLogError("%s:%d inconsistent marker metadata" % (
            path, lineno + 1))
      meta["parts"][seq] = m.group("b64")
      meta["last"] = lineno
  out: dict[str, dict[str, Any]] = {}
  for name, by_sha in groups.items():
    if name not in (
        "cfec_revalidation.json", "cfec_grader.json",
        "cfec_metrics.json", "cfec_ifc_final.json"):
      raise StateLogError("unexpected state file name: %s" % name)
    sha, rec = _choose(by_sha)
    out[name] = {"sha256": sha, **rec}
  return out


def extract(runs_dir: str, out_dir: str) -> dict[str, Any]:
  logs = sorted(glob.glob(os.path.join(runs_dir, "**", "agent",
                                       "lex-ple-harness.txt"),
                          recursive=True))
  manifest: dict[str, Any] = {
      "schema_version": "c2-cfec-state-manifest/1",
      "runs_dir": os.path.abspath(runs_dir),
      "logs_found": len(logs),
      "trials": {},
  }
  if not logs:
    manifest["status"] = "no_logs"
  found = 0
  announced = False
  for log in logs:
    trial = os.path.basename(os.path.dirname(os.path.dirname(log))) or "unknown"
    with open(log, encoding="utf-8", errors="replace") as f:
      announced = announced or any(
          "CFEC_STATE_ARTIFACTS=on" in line for line in f)
    states = parse_log(log)
    if not states:
      continue
    trial_dir = os.path.join(out_dir, trial)
    os.makedirs(trial_dir, exist_ok=True)
    files: dict[str, Any] = {}
    for name, rec in sorted(states.items()):
      path = os.path.join(trial_dir, name)
      with open(path, "wb") as f:
        f.write(rec["data"])
      files[name] = {
          "sha256": rec["sha256"],
          "size": rec["size"],
          "chunks": rec["chunks"],
          "path": os.path.relpath(path, out_dir).replace(os.sep, "/"),
      }
    with open(os.path.join(trial_dir, "cfec_state_manifest.json"), "w",
              encoding="utf-8") as f:
      json.dump({"schema_version": "c2-cfec-state-manifest/1",
                 "trial": trial, "log": log, "files": files}, f,
                ensure_ascii=False, indent=2, sort_keys=True)
    manifest["trials"][trial] = {"log": log, "files": files}
    found += len(files)
  manifest["files_found"] = found
  manifest["enabled_marker"] = announced
  if found:
    manifest["status"] = "ok"
  elif announced:
    manifest["status"] = "enabled_no_state"
  else:
    manifest["status"] = manifest.get("status", "no_markers")
  os.makedirs(out_dir, exist_ok=True)
  with open(os.path.join(out_dir, "cfec_state_manifest.json"), "w",
            encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2, sort_keys=True)
  return manifest


def main(argv: list[str] | None = None) -> int:
  ap = argparse.ArgumentParser(description=__doc__)
  ap.add_argument("--runs-dir", required=True)
  ap.add_argument("--out", required=True)
  ap.add_argument("--require", action="store_true",
                  help="fail when no state files were extracted")
  args = ap.parse_args(argv)
  try:
    manifest = extract(args.runs_dir, args.out)
  except StateLogError as exc:
    print("CFEC state extract failed: %s" % exc, file=sys.stderr)
    return 2
  print(json.dumps({"status": manifest.get("status"),
                    "files_found": manifest.get("files_found", 0),
                    "out": os.path.abspath(args.out)}, ensure_ascii=False))
  if manifest.get("status") == "enabled_no_state":
    return 3
  if args.require and not manifest.get("files_found"):
    return 3
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
