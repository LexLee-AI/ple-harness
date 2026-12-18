#!/usr/bin/env python3
"""One command between "the sweep landed" and the six-bucket table.

    python3 analysis/after_sweep_buckets.py --run-id 50301704972 --label nemotron-lightning-30b

What it does, in order:
  1. lists every artifact named ``ple-logs-<run_id>`` on that Actions run.  A
     5-shard matrix uploads *five* artifacts that share this one name, so
     ``gh run download -n ple-logs-<id>`` refuses; this script fetches each one
     by artifact id instead.
  2. downloads each zip and extracts it under ``<work>/<run_id>/`` (one
     directory per artifact id).
  3. runs ``analysis/failure_buckets.py`` over every extracted tree, plus any
     ``--extra-dir`` given after them (an earlier single-task run such as the
     footing smoke run ``50300299707``).  ``--first-wins`` makes the sweep's
     own copy of a task win over an extra dir's copy.
  4. prints coverage against the 29 dev tasks and writes, under ``--out``:
       failure_buckets.csv / failure_buckets_summary.json / failure_buckets.md
       failure_buckets.png            the stacked-bar six-bucket figure
       six_bucket_table.md            the class x weight x share x criteria table
       coverage.json                  graded / missing task ids

``--skip-download --extra-dir TREE`` runs the same pipeline on trees already on
disk (no network).  Exit code 0 only when at least one task was graded.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "ijok86037-cyber/ple-harness"

# The 29 public dev tasks, grading type as published in the ple kit's
# eval/dev_set.yaml (tasks_revision b3857a3f).  `--dev-set PATH` overrides.
DEV29 = {
    "data-hall-mep-routing": "checks",
    "fire-test-validation-memo": "rubric",
    "data-hall-mep-routing-offset": "checks",
    "eor-review-corrections": "checks-judge",
    "foundation-strategy": "checks-judge",
    "landscape-sheet-revision": "rubric",
    "data-center-site-model": "checks",
    "engineers-estimate-check": "rubric",
    "footing-settlement-verification": "rubric",
    "solar-supplemental-review": "rubric",
    "solar-witness-test-package": "rubric",
    "frame-extension-method": "checks",
    "fire-solve-convergence": "rubric",
    "les-mesh-resolution": "rubric",
    "mv-conveyance-study": "checks",
    "data-hall-device-takeoff": "checks",
    "division-26-specifications": "checks",
    "heat-rejection-life-cycle-cost": "checks",
    "cooling-water-flush-plan": "checks",
    "wind-diaphragm-shear": "checks",
    "seismic-diaphragm-shear": "checks",
    "roof-deck-design": "checks",
    "fill-compaction-acceptance": "rubric",
    "shoring-design-verification": "rubric",
    "emergency-spillway-check": "rubric",
    "pre-application-capacity-response": "rubric",
    "permission-to-operate-memo": "rubric",
    "backfeed-energization-reply": "rubric",
    "lv-cable-sizing": "checks-judge",
}

NAMES = {
    "a": "a hard-number / input selection",
    "b": "b missed planted conflict or missing-information gap",
    "c": "c missing required statement",
    "d": "d wrong disposition / over-claimed conclusion",
    "e": "e verifier-induced or deliverable not captured",
    "f": "f judge noise",
}


def gh(*args: str) -> bytes:
    r = subprocess.run(["gh", *args], capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"gh {' '.join(args[:4])} failed: {r.stderr.decode(errors='replace')[:400]}")
    return r.stdout


def dev_set_ids(path: str) -> dict[str, str]:
    """Tiny reader for eval/dev_set.yaml: '- id: x' / '  grading: y' pairs."""
    out: dict[str, str] = {}
    cur = None
    for line in open(path, encoding="utf-8"):
        s = line.rstrip("\n")
        if s.startswith("- id: "):
            cur = s[6:].strip()
            out[cur] = "?"
        elif cur and s.strip().startswith("grading: "):
            out[cur] = s.strip().split(":", 1)[1].strip()
    return out


def download_logs(run_id: str, repo: str, work: str) -> list[str]:
    """Every artifact named ple-logs-<run_id>, by artifact id. Returns tree dirs."""
    meta = json.loads(gh("api", f"repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100"))
    arts = [a for a in meta.get("artifacts", []) if a["name"] == f"ple-logs-{run_id}"]
    if not arts:
        raise SystemExit(f"no artifact named ple-logs-{run_id} on run {run_id} yet "
                         f"(artifacts seen: {sorted({a['name'] for a in meta.get('artifacts', [])})[:6]})")
    dest = os.path.join(work, str(run_id))
    os.makedirs(dest, exist_ok=True)
    trees = []
    for a in sorted(arts, key=lambda x: -x["size_in_bytes"]):
        d = os.path.join(dest, f"a{a['id']}")
        z = d + ".zip"
        if not os.path.exists(z) or os.path.getsize(z) != a["size_in_bytes"]:
            with open(z, "wb") as f:
                f.write(gh("api", f"repos/{repo}/actions/artifacts/{a['id']}/zip"))
        os.makedirs(d, exist_ok=True)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(d)
        trees.append(d)
        print(f"artifact {a['id']}: {a['size_in_bytes']} B -> {d}")
    return trees


def six_bucket_md(csv_path: str, summary: dict, out_path: str) -> None:
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    L = ["# Six-bucket decomposition (auto-classified, fill the prose by hand)", "",
         "Source: `analysis/after_sweep_buckets.py` -> `failure_buckets.py`. "
         "Every row of `failure_buckets.csv` carries the `rule` that fired; "
         "check those before quoting a class.", "",
         "| class | meaning | failed weight | share of failed weight | failed criteria | tasks |",
         "|---|---|---:|---:|---:|---|"]
    for k in "abcdef":
        sub = [r for r in rows if r["category"] == k]
        w = summary["class_weight"].get(k, 0.0)
        share = summary["class_share"].get(k, 0.0) * 100
        tasks = sorted({f"{r['task']} ({r['run']})" for r in sub})
        L.append(f"| {k} | {NAMES[k].split(' ', 1)[1]} | {w:.0f} | {share:.1f}% | {len(sub)} | "
                 + (", ".join(tasks) if tasks else "—") + " |")
    t = summary["totals"]
    L += ["", f"Graded tasks: {t['tasks']} · criteria {t['criteria']} · passed weight {t['w_pass']:.0f}/{t['w_total']:.0f}"
              f" · mean score {t['mean_score']:.4f} · zero-deliverable tasks {t['zero_deliverable']}", ""]
    open(out_path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--out", default="")
    ap.add_argument("--work", default="", help="where log trees are extracted (default /tmp/ple_logs)")
    ap.add_argument("--extra-dir", action="append", default=[],
                    help="extra log tree(s) appended after the sweep trees (first-wins)")
    ap.add_argument("--dev-set", default="", help="path to the kit's eval/dev_set.yaml")
    ap.add_argument("--skip-download", action="store_true")
    a = ap.parse_args()

    label = a.label or f"run{a.run_id}"
    out = a.out or os.path.join("analysis", "out", label)
    work = a.work or os.path.join(tempfile.gettempdir(), "ple_logs")
    os.makedirs(out, exist_ok=True)

    trees = [] if a.skip_download else download_logs(a.run_id, a.repo, work)
    trees += list(a.extra_dir)
    if not trees:
        raise SystemExit("nothing to read: pass --extra-dir or drop --skip-download")

    for t in trees:
        n = sum(1 for dp, _, fs in os.walk(t) for f in fs
                if f == "grade.json" and os.path.basename(dp) == "verifier")
        print(f"tree {t}: {n} grade.json")

    cmd = [sys.executable, os.path.join(HERE, "failure_buckets.py"), *trees,
           "--out", out, "--md", os.path.join(out, "failure_buckets.md"),
           "--figure", os.path.join(out, "failure_buckets.png"),
           "--label", label, "--overrides", os.path.join(HERE, "overrides.csv"), "--first-wins"]
    rc = subprocess.run(cmd).returncode
    if rc != 0:
        raise SystemExit(f"failure_buckets.py exited {rc}")

    s = json.load(open(os.path.join(out, "failure_buckets_summary.json"), encoding="utf-8"))
    tasks = sorted({t["task"] for t in s["tasks"]})
    dev = dev_set_ids(a.dev_set) if a.dev_set and os.path.exists(a.dev_set) else DEV29
    missing = sorted(set(dev) - set(tasks))
    cov = {"run_id": a.run_id, "label": label, "graded": len(tasks), "expected": len(dev),
           "seen": tasks, "missing": missing}
    json.dump(cov, open(os.path.join(out, "coverage.json"), "w"), indent=1)
    six_bucket_md(os.path.join(out, "failure_buckets.csv"), s, os.path.join(out, "six_bucket_table.md"))

    print(f"\ncoverage: {len(tasks)}/{len(dev)} dev tasks graded" + (f"; missing {missing}" if missing else ""))
    print("class_share:", json.dumps(s["class_share"]))
    print("class_weight:", json.dumps(s["class_weight"]))
    print(f"wrote {out}/{{failure_buckets.csv,failure_buckets_summary.json,failure_buckets.md,"
          f"failure_buckets.png,six_bucket_table.md,coverage.json}}")


if __name__ == "__main__":
    main()