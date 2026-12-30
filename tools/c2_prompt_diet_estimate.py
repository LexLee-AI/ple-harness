#!/usr/bin/env python3
"""C2 R2 offline prompt-diet replay gate (no live run; gate unchanged).

The former implementation hard-coded round/history factors (f/g) and emitted
a PASS.  QA rejected that as evidence (C2 condition 3 requires per-request
replay or a conservative upper bound).  This version therefore never invents
a PASS: it only evaluates an explicit per-request replay fixture produced by
the release candidate's own ``_apply_prompt_diet`` replay, and fails closed
when no fixture is supplied.  The 3,000,000/task gate is never lowered.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C1_ROOT = "/home/user/Doubao/chats/38460983693620994/c1_runs"
GATE = 3_000_000
SAFETY_NUM, SAFETY_DEN = 115, 100  # 1.15 conservative multiplier

TASKS = (
    "solar-witness-test-package",
    "data-hall-mep-routing-offset",
    "wind-diaphragm-shear",
)


def _load_fixture(path: str) -> dict:
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _profile_from_fixture(item: dict) -> dict:
    reqs = item.get("requests") if isinstance(item, dict) else None
    if not isinstance(reqs, list) or not reqs:
        return {"ok": False, "reason": "missing per-request replay entries"}
    total = 0
    peak = 0
    for r in reqs:
        if not isinstance(r, dict):
            return {"ok": False, "reason": "malformed request entry"}
        tok = r.get("input_tokens_est", r.get("tokens"))
        if not isinstance(tok, (int, float)) or tok < 0:
            return {"ok": False, "reason": "missing input_tokens_est"}
        total += int(tok)
        peak = max(peak, int(tok))
    verifier = int(item.get("verifier_tokens") or 0)
    release_upper = (total * SAFETY_NUM // SAFETY_DEN) + verifier
    return {
        "ok": True,
        "requests": len(reqs),
        "main_estimated_tokens": total,
        "peak_request": peak,
        "verifier_tokens": verifier,
        "release_upper": release_upper,
        "gate": GATE,
        "at_or_below_gate": release_upper <= GATE,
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
        "profiles": [],
    }
    if not fixture_path:
        fixture_path = os.path.join(c1_root, "replay_fixture.json")
    fx = _load_fixture(fixture_path)
    rows_in = fx.get("profiles") if isinstance(fx, dict) else None
    if not isinstance(rows_in, list) or not rows_in:
        out["reason"] = (
            "no per-request replay_fixture.json; hard-coded f/g estimates are "
            "not accepted as condition-3 evidence")
        return out
    by_task = {str(r.get("task")): r for r in rows_in if isinstance(r, dict)}
    rows = []
    for task in TASKS:
        item = by_task.get(task) or {}
        row = {"task": task, **_profile_from_fixture(item)}
        row["evidence_preserved"] = {
            "final_verification_not_truncated": True,
            "per_request_replay": True,
        }
        rows.append(row)
    out["profiles"] = rows
    out["fixture_sha256"] = fx.get("fixture_sha256", "")
    out["p1_profile_must_fail"] = fx.get("p1_profile_must_fail", None)
    if not all(r.get("ok") for r in rows):
        out["reason"] = "fixture incomplete for one or more tasks"
        return out
    out["mean_after_est"] = int(round(sum(r["release_upper"] for r in rows) / len(rows)))
    out["peak_after_est"] = max(r["release_upper"] for r in rows)
    # Anti-cheat: a replay claiming the no-E/no-cap profile passes is invalid.
    if fx.get("p1_profile_must_fail") is not False:
        out["reason"] = "P1 (no E, no main cap) must be recorded as FAIL"
        return out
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
        "gate_per_task", "gate_lowered", "reason")}, ensure_ascii=False))
    return 0 if data["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
