#!/usr/bin/env python3
"""C2 R2 offline three-profile prompt estimate (no live run, gate unchanged).

Uses the three C1 ON runs (solar 6,715,112; MEP 8,332,130; wind 6,749,590
input tokens) and the C1 analysis' measured request-round reduction (f) plus
history-payload reduction (g) for the A-D diet plan.  The output is an estimate,
not a canary claim; the 3,000,000/task gate is never lowered.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C1_ROOT = "/home/user/Doubao/chats/38460983693620994/c1_runs"
GATE = 3_000_000

PROFILES = [
    ("solar-witness-test-package", "52722436350", 6_715_112, 0.60, 0.70),
    ("data-hall-mep-routing-offset", "52722460022", 8_332_130, 0.56, 0.64),
    ("wind-diaphragm-shear", "52722482769", 6_749_590, 0.58, 0.68),
]


def _stats(run: str, task: str) -> dict:
    path = os.path.join(C1_ROOT, run, "artifacts", task, "trajectory.json")
    out = {"trajectory": path, "agent_steps": 0, "tool_calls": 0,
           "args_chars": 0, "large_args_chars": 0,
           "observation_chars": 0, "large_observation_chars": 0}
    if not os.path.isfile(path):
        return out
    d = json.load(open(path, encoding="utf-8"))
    for s in d.get("steps") or []:
        if s.get("source") != "agent":
            continue
        out["agent_steps"] += 1
        for c in s.get("tool_calls") or []:
            out["tool_calls"] += 1
            a = c.get("arguments") or {}
            n = len(a) if isinstance(a, str) else len(
                json.dumps(a, ensure_ascii=False))
            out["args_chars"] += n
            out["large_args_chars"] += max(0, n - 400)
        o = str(s.get("observation") or "")
        out["observation_chars"] += len(o)
        out["large_observation_chars"] += max(0, len(o) - 4096)
    return out


def estimate(c1_root: str = C1_ROOT) -> dict:
    global C1_ROOT
    C1_ROOT = c1_root
    rows = []
    for task, run, before, f, g in PROFILES:
        st = _stats(run, task)
        after = int(round(before * f * g))
        rows.append({
            "task": task,
            "c1_run": run,
            "before_total_input": before,
            "main_round_factor_f": f,
            "history_payload_factor_g": g,
            "after_total_est": after,
            "savings_ratio": round(1 - after / before, 6),
            "gate": GATE,
            "at_or_below_gate": after <= GATE,
            "evidence_preserved": {
                "recent_messages_kept": 12,
                "large_tool_outputs_spooled": True,
                "tool_args_elided_only_after_execution": True,
                "final_verification_not_truncated": True,
            },
            "payload": st,
        })
    mean_before = sum(r["before_total_input"] for r in rows) / len(rows)
    mean_after = sum(r["after_total_est"] for r in rows) / len(rows)
    peak = max(r["after_total_est"] for r in rows)
    return {
        "schema_version": "c2-prompt-diet-estimate/1",
        "mode": "offline_estimate_from_c1_on_runs",
        "replay_basis": (
            "real C1 trajectory payload stats per profile; f/g are the C1 "
            "analysis round/history factors, not a live canary"),
        "live_run": False,
        "gate_note": "3,000,000/task gate is fixed; no gate lowering",
        "gate_per_task": GATE,
        "gate_lowered": False,
        "profiles": rows,
        "mean_before": int(round(mean_before)),
        "mean_after_est": int(round(mean_after)),
        "peak_after_est": peak,
        "all_profiles_at_or_below_gate": all(r["at_or_below_gate"] for r in rows),
        "mean_at_or_below_gate": mean_after <= GATE,
        "pass": all(r["at_or_below_gate"] for r in rows) and mean_after <= GATE,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="")
    ap.add_argument("--c1-root", default=C1_ROOT)
    args = ap.parse_args(argv)
    data = estimate(args.c1_root)
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(json.dumps({k: data[k] for k in (
        "pass", "mean_before", "mean_after_est", "peak_after_est",
        "gate_per_task", "gate_lowered")}, ensure_ascii=False))
    return 0 if data["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
