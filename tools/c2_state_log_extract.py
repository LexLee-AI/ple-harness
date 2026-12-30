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
    r"^(?:harness: )?CFEC_STATE_JSON_BEGIN name=(?P<name>\S+) "
    r"sha256=(?P<sha>[0-9a-f]{64}) size=(?P<size>\d+) "
    r"chunks=(?P<chunks>\d+) seq=(?P<seq>\d+)/(?P<total>\d+) "
    r"b64=(?P<b64>[A-Za-z0-9+/=]+) CFEC_STATE_JSON_END$")


class StateLogError(Exception):
  pass


def _choose(name: str, by_sha: dict[str, list[dict[str, Any]]]) -> tuple[str, dict[str, Any], list[str]]:
  """Returns the latest marker group, failing if it is incomplete.

  A newer incomplete group must never fall back to an older complete one: the
  writer only re-emits a file when its bytes changed, so an incomplete newest
  group means the log was truncated or interleaved and the export is untrusted.
  """
  groups = [(meta.get("last", -1), sha, meta)
            for sha, runs in by_sha.items() for meta in runs]
  if not groups:
    raise StateLogError("no marker groups")
  groups.sort(key=lambda x: x[0])
  _, sha, meta = groups[-1]
  if len(meta["parts"]) != meta["chunks"]:
    raise StateLogError(
        "incomplete latest marker group for %s: %d/%d chunks" % (
            sha, len(meta["parts"]), meta["chunks"]))
  complete = [(last, s, m) for last, s, m in groups
              if len(m["parts"]) == m["chunks"]]
  conflicts: list[str] = []
  if len(complete) > 1:
    conflicts.append("multiple complete marker groups for %s: %s; using latest %s"
                     % (name, ",".join(x[1][:12] for x in complete),
                        sha[:12]))
  old_incomplete = [(last, s, m) for last, s, m in groups
                    if len(m["parts"]) != m["chunks"]]
  if old_incomplete:
    conflicts.append("older incomplete marker group for %s: %s"
                     % (name, ",".join(x[1][:12] for x in old_incomplete)))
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
  try:
    json.loads(data.decode("utf-8"))
  except Exception as exc:  # pylint: disable=broad-except
    raise StateLogError("invalid JSON for %s: %s" % (sha, str(exc)[:120]))
  return sha, {"data": data, "size": meta["size"], "chunks": meta["chunks"]}, conflicts


def parse_log(path: str) -> dict[str, dict[str, Any]]:
  """Parses one agent log; returns state_name -> {sha,data,size,chunks}.

  Real evaluator logs prefix each `session.log` line with `harness: `; the
  regex accepts exactly that optional prefix.  Duplicate or out-of-order
  chunks, inconsistent metadata, unknown names and non-JSON payloads all fail
  closed.
  """
  groups: dict[str, dict[str, list[dict[str, Any]]]] = {}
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
      if name not in EXPECTED_STATE_FILES:
        raise StateLogError("unexpected state file name: %s" % name)
      runs = groups.setdefault(name, {}).setdefault(sha, [])
      if not runs:
        meta = {"size": size, "chunks": chunks, "parts": {}, "last": lineno}
        runs.append(meta)
      else:
        meta = runs[-1]
      if meta["size"] != size or meta["chunks"] != chunks:
        raise StateLogError("%s:%d inconsistent marker metadata" % (
            path, lineno + 1))
      if seq in meta["parts"]:
        raise StateLogError("%s:%d duplicate chunk seq=%d" % (
            path, lineno + 1, seq))
      if seq != len(meta["parts"]):
        raise StateLogError("%s:%d out-of-order chunk seq=%d expected=%d" % (
            path, lineno + 1, seq, len(meta["parts"])))
      meta["parts"][seq] = m.group("b64")
      meta["last"] = lineno
  out: dict[str, dict[str, Any]] = {}
  for name, by_sha in groups.items():
    sha, rec, conflicts = _choose(name, by_sha)
    out[name] = {"sha256": sha, "conflicts": conflicts, **rec}
  return out


EXPECTED_STATE_FILES = (
    "cfec_revalidation.json", "cfec_grader.json",
    "cfec_metrics.json", "cfec_ifc_final.json",
)


def _trial_gate(enabled: bool, files: dict[str, Any],
                errors: list[str]) -> tuple[bool, list[str], list[str]]:
  """Returns (export_ok, missing, errors) for one trial.

  OFF/未出现启用标记且无 marker: export_ok=true (missing/errors empty).
  Enabled: all four files present and every marker validated => true.
  """
  if not enabled:
    return True, [], []
  missing = [n for n in EXPECTED_STATE_FILES if n not in files]
  return (not missing and not errors), missing, list(errors)


def _trial_manifest(trial: str, log: str, files: dict[str, Any],
                    errors: list[str], announced: bool,
                    marker_seen: bool, expected_arm: str = "auto",
                    conflicts: list[str] | None = None) -> dict[str, Any]:
  actual = bool(announced or marker_seen or errors)
  enabled = bool(actual or expected_arm == "on")
  export_ok, missing, gate_errors = _trial_gate(enabled, files, errors)
  return {
      "schema_version": "c2-cfec-state-manifest/1",
      "trial": trial,
      "log": log,
      "enabled_marker": actual,
      "expected_arm": expected_arm,
      "files_found": len(files),
      "files": files,
      "export_ok": export_ok,
      "missing": missing,
      "errors": gate_errors,
      "conflicts": list(conflicts or []),
  }


def extract(runs_dir: str, out_dir: str, arm: str = "auto") -> dict[str, Any]:
  logs = sorted(glob.glob(os.path.join(runs_dir, "**", "agent",
                                       "lex-ple-harness.txt"),
                          recursive=True))
  manifest: dict[str, Any] = {
      "schema_version": "c2-cfec-state-manifest/1",
      "runs_dir": os.path.abspath(runs_dir),
      "logs_found": len(logs),
      "expected_arm": arm,
      "trials": {},
  }
  found = 0
  announced_any = False
  errors_all: list[str] = []
  conflicts_all: list[str] = []
  for log in logs:
    trial = os.path.basename(os.path.dirname(os.path.dirname(log))) or "unknown"
    source_log = os.path.abspath(log)
    with open(log, encoding="utf-8", errors="replace") as f:
      announced = any("CFEC_STATE_ARTIFACTS=on" in line for line in f)
    announced_any = announced_any or announced
    errors: list[str] = []
    conflicts: list[str] = []
    states: dict[str, dict[str, Any]] = {}
    try:
      states = parse_log(log)
    except StateLogError as exc:
      errors.append(str(exc))
    for rec in states.values():
      conflicts.extend(rec.get("conflicts") or [])
    marker_seen = bool(states or errors)
    trial_dir = os.path.join(out_dir, trial)
    os.makedirs(trial_dir, exist_ok=True)
    files: dict[str, Any] = {}
    for name, rec in sorted(states.items()):
      path = os.path.join(trial_dir, name)
      with open(path, "wb") as f:
        f.write(rec["data"])
      files[name] = {
          "trial": trial,
          "source_log": source_log,
          "sha256": rec["sha256"],
          "size": rec["size"],
          "chunks": rec["chunks"],
          "path": os.path.relpath(path, out_dir).replace(os.sep, "/"),
      }
    trial_man = _trial_manifest(
        trial, source_log, files, errors, announced, marker_seen, arm,
        conflicts)
    with open(os.path.join(trial_dir, "cfec_state_manifest.json"), "w",
              encoding="utf-8") as f:
      json.dump(trial_man, f, ensure_ascii=False, indent=2, sort_keys=True)
    manifest["trials"][trial] = {
        k: trial_man[k] for k in (
            "log", "enabled_marker", "expected_arm", "files_found",
            "files", "export_ok", "missing", "errors", "conflicts")
    }
    found += len(files)
    for err in errors:
      errors_all.append("%s: %s" % (trial, err))
    for c in conflicts:
      conflicts_all.append("%s: %s" % (trial, c))
  manifest["files_found"] = found
  manifest["enabled_marker"] = announced_any
  manifest["conflicts"] = list(dict.fromkeys(conflicts_all))
  trials = list(manifest["trials"].values())
  enabled_trials = [t for t in trials if t["enabled_marker"]]
  if arm == "on" and not enabled_trials:
    manifest["missing"] = list(EXPECTED_STATE_FILES)
    manifest["errors"] = ["ON arm expected but no CFEC_STATE_ARTIFACTS=on "
                          "announcement or marker was found"]
    manifest["export_ok"] = False
    manifest["status"] = "on_expected_missing"
  elif arm == "off" and enabled_trials:
    manifest["missing"] = []
    manifest["errors"] = ["unexpected CFEC state markers in OFF arm"]
    manifest["export_ok"] = False
    manifest["status"] = "unexpected_on"
  elif not enabled_trials:
    manifest["missing"] = []
    manifest["errors"] = []
    manifest["export_ok"] = True
    manifest["status"] = "off_no_marker"
  else:
    missing_all: list[str] = []
    for t in enabled_trials:
      for name in t["missing"]:
        if name not in missing_all:
          missing_all.append(name)
    manifest["missing"] = missing_all
    manifest["errors"] = errors_all
    manifest["export_ok"] = all(t["export_ok"] for t in enabled_trials)
    if manifest["export_ok"]:
      manifest["status"] = "ok"
    elif errors_all:
      manifest["status"] = "error"
    elif not found:
      manifest["status"] = "enabled_no_state"
    else:
      manifest["status"] = "partial"
  os.makedirs(out_dir, exist_ok=True)
  with open(os.path.join(out_dir, "cfec_state_manifest.json"), "w",
            encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2, sort_keys=True)
  return manifest


def main(argv: list[str] | None = None) -> int:
  ap = argparse.ArgumentParser(description=__doc__)
  ap.add_argument("--runs-dir", required=True)
  ap.add_argument("--out", required=True)
  ap.add_argument("--arm", choices=("auto", "on", "off"), default="auto",
                  help="expected arm: on requires announcement/markers; off "
                       "treats no markers as expected; auto infers")
  ap.add_argument("--require", action="store_true",
                  help="fail when no state files were extracted")
  args = ap.parse_args(argv)
  manifest = extract(args.runs_dir, args.out, args.arm)
  print(json.dumps({"status": manifest.get("status"),
                    "export_ok": manifest.get("export_ok", False),
                    "files_found": manifest.get("files_found", 0),
                    "missing": manifest.get("missing", []),
                    "out": os.path.abspath(args.out)}, ensure_ascii=False))
  if manifest.get("status") in ("enabled_no_state", "on_expected_missing"):
    return 3
  if manifest.get("errors"):
    return 2
  if manifest.get("status") == "partial":
    return 3
  if args.require and not manifest.get("files_found"):
    return 3
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
