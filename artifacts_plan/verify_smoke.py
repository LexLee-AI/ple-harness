#!/usr/bin/env python3
"""verify_smoke.py — check a downloaded ple-logs artifact of the first
google-cloud/glm-5.2 (v3.6) smoke run against ARTIFACT_RUN_PLAN.md section 5.3.

Usage:
    python3 artifacts_plan/verify_smoke.py <dir> [--hostport host.docker.internal:4000]

<dir> may be any of:
    - the downloaded artifact folder      (contains ple/runs/...)
    - a ple-logs-<id> folder              (same layout)
    - runs/<name>                         (contains ple-logs-*/ple/runs/...)
    - a single task dir                   (.../attempt1/jobs/dev/<task>__<id>)

Exit code 0 = all checks pass; 1 = at least one check failed.
No network, no writes.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_HOSTPORT = "host.docker.internal:4000"
EXPECTED_MODEL_ID = "google-cloud/glm-5.2"
MODEL_NAME = "glm-5.2"
REASON = "the evaluator's model server"


def find_python_files(root: Path) -> list[Path]:
    return sorted(root.rglob("results.json"))


def locate(root: Path) -> tuple[Path | None, Path | None, Path | None]:
    """Returns (egress_log, serve_log, results_json) for the newest run."""
    if not root.is_dir():
        root = root.parent
    results = [p for p in root.rglob("results.json") if "attempt1" not in p.parts]
    if not results:
        results = list(root.rglob("results.json"))
    if not results:
        return None, None, None
    # pick the newest / deepest run-level results.json (one per ple/runs/<run>/)
    rj = sorted(results, key=lambda p: p.stat().st_mtime)[-1]
    run_dir = rj.parent
    egress = next((p for p in run_dir.rglob("agent/egress.log")), None)
    serve = next((p for p in run_dir.rglob("agent/serve.log")), None)
    if egress is None:
        # a task dir passed directly
        egress = next((p for p in run_dir.rglob("egress.log")), None)
    if serve is None:
        serve = next((p for p in run_dir.rglob("serve.log")), None)
    return egress, serve, rj


def parse_jsonl(path: Path) -> list[dict]:
    rows = []
    for i, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            rows.append({"_unparsed": line[:200], "_line": i})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--hostport", default=DEFAULT_HOSTPORT)
    args = ap.parse_args()

    host, _, port_s = args.hostport.partition(":")
    port = int(port_s or 4000)

    egress_path, serve_path, results_path = locate(args.dir)
    print(f"egress.log  : {egress_path}")
    print(f"serve.log   : {serve_path}")
    print(f"results.json: {results_path}")
    if egress_path is None or serve_path is None or results_path is None:
        print("FAIL: could not find egress.log / serve.log / results.json under", args.dir)
        return 1

    ok = True

    # ---------- egress.log ----------
    rows = parse_jsonl(egress_path)
    start = next((r for r in rows if r.get("kind") == "start"), None)
    if start is None:
        print("FAIL [1/5] egress.log: no 'start' line")
        ok = False
    else:
        exc = start.get("exceptions", [])
        allow = start.get("allow", [])
        print(f"[1/5] start: allow={allow} exceptions={exc} forward={start.get('forward')}")
        if args.hostport in exc:
            print(f"      PASS: exception {args.hostport} present")
        else:
            print(f"      FAIL: exception {args.hostport} NOT in {exc}")
            ok = False
            if allow and not exc:
                print("      note: looks like a pre-v3.6 run (direct allowed host) — not a glm smoke")

    allowed = [r for r in rows
               if r.get("kind") == "allowed" and r.get("host") == host and r.get("port") == port]
    good = [r for r in allowed if r.get("reason") == REASON]
    if good:
        print(f"[2/5] PASS: {len(good)} allowed line(s) host={host} port={port} reason={REASON!r}")
    else:
        print(f"[2/5] FAIL: no 'allowed' line with host={host} port={port} reason={REASON!r}"
              f" (saw {len(allowed)} allowed for that host)")
        ok = False

    bad = [r for r in rows if r.get("kind") in ("refused", "failed")]
    if not bad:
        print("[3/5] PASS: no refused / failed lines")
    else:
        print(f"[3/5] FAIL: {len(bad)} refused/failed line(s):")
        for r in bad[:5]:
            print("       ", {k: r.get(k) for k in ("kind", "host", "port", "reason", "error")})
        ok = False

    closed = [r for r in rows if r.get("kind") == "closed" and r.get("host") == host and r.get("port") == port]
    down = sum(int(r.get("bytes_down") or 0) for r in closed)
    up = sum(int(r.get("bytes_up") or 0) for r in closed)
    if closed and down > 0:
        print(f"[4/5] PASS: {len(closed)} closed line(s) host={host}:{port} bytes_up={up} bytes_down={down}")
    else:
        print(f"[4/5] FAIL: no closed line with bytes_down>0 for {host}:{port} (closed={len(closed)})")
        ok = False

    unparsed = [r for r in rows if "_unparsed" in r]
    if unparsed:
        print(f"      note: {len(unparsed)} unparsed egress.log line(s), first: {unparsed[0]['_unparsed'][:120]}")

    # ---------- serve.log ----------
    stext = serve_path.read_text(errors="replace")
    first = stext.splitlines()[:3]
    print("      serve.log:", first)
    if f"model {MODEL_NAME}," in stext or f"model {MODEL_NAME}\n" in stext:
        print(f"[5/5] PASS: serve.log says model {MODEL_NAME}")
    else:
        print(f"[5/5] FAIL: serve.log does not say 'model {MODEL_NAME}'")
        ok = False

    # ---------- results.json ----------
    d = json.loads(results_path.read_text())
    print(f"results: model={d.get('model')!r} score={d.get('score')} complete={d.get('complete')}")
    if d.get("model") == EXPECTED_MODEL_ID:
        print(f"      PASS: results.json model == {EXPECTED_MODEL_ID}")
    else:
        print(f"      FAIL: results.json model != {EXPECTED_MODEL_ID}")
        ok = False
    total_cny = 0.0
    for t in d.get("tasks", []):
        tok = t.get("tokens") or {}
        inp, cache, out = tok.get("input") or 0, tok.get("cache") or 0, tok.get("output") or 0
        cny = max(inp - cache, 0) * 8 / 1e6 + cache * 2 / 1e6 + out * 28 / 1e6
        total_cny += cny
        print(f"      task {t.get('id')}: status={t.get('status')} score={t.get('score')} "
              f"tokens={inp}/{cache}/{out}  est_GLM-5.2=¥{cny:.2f} (x1.3 ¥{cny * 1.3:.2f})")
        if t.get("status") not in ("ok",):
            print(f"      WARN: task status {t.get('status')!r}")
        if not out > 0:
            print("      WARN: output tokens == 0 (did the worker actually run?)")
    if total_cny:
        print(f"      total worker est ¥{total_cny:.2f} (x1.3 ¥{total_cny * 1.3:.2f}); judge not included")

    print("VERDICT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())