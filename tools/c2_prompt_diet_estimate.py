#!/usr/bin/env python3
"""C2 R2 offline prompt-diet replay gate (no live run; gate unchanged).

The former implementation hard-coded round/history factors (f/g) and emitted
a PASS.  QA rejected that as evidence (C2 condition 3 requires per-request
replay or a conservative upper bound).  This version therefore never invents
a PASS: it only evaluates an explicit per-request replay fixture produced by
the release candidate's own ``_apply_prompt_diet`` replay, verifies the
fixture's schema and source-log hashes against ``--c1-root``, and fails
closed whenever any prerequisite is missing or malformed.  The 3,000,000 per
task gate is never lowered.

Fixture schema (``c2-prompt-diet-replay-fixture/2``)::

    {
      "schema_version": "c2-prompt-diet-replay-fixture/2",
      "harness_commit": "<40-hex commit of the replayed candidate>",
      "profiles": {
        "P0_baseline_off": {"passed": true, "source_log": "...",
                            "source_log_sha256": "<64-hex>"},
        "P1_abc_noE_noMainCap": {"passed": false, "source_log": "...",
                                 "source_log_sha256": "<64-hex>"},
        "P2_release_allowed": {
          "profile": "R2-Route-E",
          "passed": true,
          "tasks": [
            {"task": "solar-witness-test-package",
             "requests": [{"input_tokens_est": 1234}, ...],
             "verifier_tokens": 0,
             "source_log": "52722436350/request_replay.jsonl",
             "source_log_sha256": "<64-hex>"},
            ...
          ]
        }
      }
    }

P0 must PASS (baseline control), P1 (A+B+C, no E, no main cap) must FAIL
(anti-cheat: if a replay claims P1 passes, the estimator refuses to PASS),
and P2 must cover all three tasks with hash-verified source logs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C1_ROOT = os.environ.get("C1_RUNS_ROOT") or os.path.join(_ROOT, "review")
GATE = 3_000_000
SAFETY_NUM, SAFETY_DEN = 115, 100  # 1.15 conservative multiplier
SCHEMA_VERSION = "c2-prompt-diet-replay-fixture/2"
_HEX40 = re.compile(r"^[0-9a-f]{40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")

TASKS = (
    "solar-witness-test-package",
    "data-hall-mep-routing-offset",
    "wind-diaphragm-shear",
)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_fixture(path: str) -> tuple[dict, str]:
    if not path or not os.path.isfile(path):
        return {}, ""
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        data = json.loads(raw.decode("utf-8"))
        return (data if isinstance(data, dict) else {}), hashlib.sha256(raw).hexdigest()
    except Exception:
        return {}, ""


def _check_source_log(item: dict, c1_root: str) -> tuple[bool, str]:
    rel = str(item.get("source_log") or "").strip()
    want = str(item.get("source_log_sha256") or "").strip().lower()
    if not rel or not _HEX64.match(want):
        return False, "missing source_log/source_log_sha256"
    if os.path.isabs(rel) or ".." in rel.replace("\\", "/").split("/"):
        return False, "source_log must be relative to c1_root"
    path = os.path.join(c1_root, rel)
    if not os.path.isfile(path):
        return False, "source_log not found: %s" % rel
    got = _sha256_file(path)
    if got != want:
        return False, "source_log sha256 mismatch: %s" % rel
    return True, ""


def _profile_from_fixture(item: dict, c1_root: str) -> dict:
    reqs = item.get("requests") if isinstance(item, dict) else None
    if not isinstance(reqs, list) or not reqs:
        return {"ok": False, "reason": "missing per-request replay entries"}
    total = 0
    peak = 0
    for r in reqs:
        if not isinstance(r, dict):
            return {"ok": False, "reason": "malformed request entry"}
        tok = r.get("input_tokens_est", r.get("tokens"))
        if isinstance(tok, bool) or not isinstance(tok, (int, float)) or tok < 0:
            return {"ok": False, "reason": "missing input_tokens_est"}
        total += int(tok)
        peak = max(peak, int(tok))
    verifier = item.get("verifier_tokens") or 0
    if isinstance(verifier, bool) or not isinstance(verifier, (int, float)) or verifier < 0:
        return {"ok": False, "reason": "invalid verifier_tokens"}
    ok_log, why_log = _check_source_log(item, c1_root)
    if not ok_log:
        return {"ok": False, "reason": why_log}
    release_upper = (total * SAFETY_NUM // SAFETY_DEN) + int(verifier)
    return {
        "ok": True,
        "requests": len(reqs),
        "main_estimated_tokens": total,
        "peak_request": peak,
        "verifier_tokens": int(verifier),
        "release_upper": release_upper,
        "gate": GATE,
        "at_or_below_gate": release_upper <= GATE,
        "source_log_verified": True,
    }


def estimate(c1_root: str = C1_ROOT, fixture_path: str = "") -> dict:
    out = {
        "schema_version": "c2-prompt-diet-replay-gate/2",
        "mode": "require_per_request_replay_fixture",
        "live_run": False,
        "gate_per_task": GATE,
        "gate_lowered": False,
        "safety_factor": SAFETY_NUM / SAFETY_DEN,
        "pass": False,
        "status": "insufficient_evidence",
        "evidence_integrity": "unverified",
        "profiles": [],
    }
    if not fixture_path:
        fixture_path = os.path.join(c1_root, "replay_fixture.json")
    fx, fixture_sha = _load_fixture(fixture_path)
    if not fx:
        out["reason"] = (
            "no per-request replay_fixture.json; hard-coded f/g estimates are "
            "not accepted as condition-3 evidence")
        return out
    out["fixture_sha256"] = fixture_sha
    if fx.get("schema_version") != SCHEMA_VERSION:
        out["reason"] = "fixture schema_version must be %s" % SCHEMA_VERSION
        return out
    commit = str(fx.get("harness_commit") or "").lower()
    if not _HEX40.match(commit):
        out["reason"] = "fixture harness_commit must be a 40-hex commit"
        return out
    out["harness_commit"] = commit
    profiles = fx.get("profiles") if isinstance(fx.get("profiles"), dict) else {}
    p0 = profiles.get("P0_baseline_off") if isinstance(profiles.get("P0_baseline_off"), dict) else {}
    p1 = profiles.get("P1_abc_noE_noMainCap") if isinstance(profiles.get("P1_abc_noE_noMainCap"), dict) else {}
    p2 = profiles.get("P2_release_allowed") if isinstance(profiles.get("P2_release_allowed"), dict) else {}
    out["p0_passed"] = p0.get("passed")
    out["p1_passed"] = p1.get("passed")
    if p0.get("passed") is not True:
        out["reason"] = "P0 baseline_off control must be recorded as PASS"
        return out
    ok_p0, why_p0 = _check_source_log(p0, c1_root)
    if not ok_p0:
        out["reason"] = "P0 evidence: " + why_p0
        return out
    if p1.get("passed") is not False:
        out["reason"] = "P1 (no E, no main cap) must be recorded as FAIL"
        return out
    ok_p1, why_p1 = _check_source_log(p1, c1_root)
    if not ok_p1:
        out["reason"] = "P1 evidence: " + why_p1
        return out
    if p2.get("passed") is not True:
        out["reason"] = "P2 release_allowed must be recorded as PASS"
        return out
    tasks_in = p2.get("tasks") if isinstance(p2.get("tasks"), list) else []
    by_task = {str(r.get("task")): r for r in tasks_in if isinstance(r, dict)}
    rows = []
    for task in TASKS:
        item = by_task.get(task) or {}
        row = {"task": task, **_profile_from_fixture(item, c1_root)}
        rows.append(row)
    out["profiles"] = rows
    if not all(r.get("ok") for r in rows):
        bad = ["%s: %s" % (r["task"], r.get("reason")) for r in rows
               if not r.get("ok")]
        out["reason"] = "fixture incomplete or unverified: " + "; ".join(bad)
        return out
    out["evidence_integrity"] = "verified_source_logs"
    out["mean_after_est"] = int(round(sum(r["release_upper"] for r in rows) / len(rows)))
    out["peak_after_est"] = max(r["release_upper"] for r in rows)
    out["pass"] = bool(all(r["at_or_below_gate"] for r in rows)
                       and out["mean_after_est"] <= GATE)
    out["status"] = "pass" if out["pass"] else "fail"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="")
    ap.add_argument("--c1-root", default=C1_ROOT)
    ap.add_argument("--replay-fixture", default="")
    args = ap.parse_args(argv)
    data = estimate(args.c1_root, args.replay_fixture)
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(json.dumps({k: data.get(k) for k in (
        "status", "pass", "mean_after_est", "peak_after_est",
        "gate_per_task", "gate_lowered", "evidence_integrity", "reason")},
        ensure_ascii=False))
    return 0 if data["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
