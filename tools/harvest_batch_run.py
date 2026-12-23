#!/usr/bin/env python3
"""Harvest batch run artifacts: download all ple-logs-* artifacts, print per-task scores and key harness lines."""
import json, os, re, subprocess, sys, zipfile, glob, shutil

RUN = sys.argv[1] if len(sys.argv) > 1 else "51417078227"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/batch_harvest"
R = "LexLee-AI/ple-harness"
os.makedirs(OUT, exist_ok=True)
arts = json.loads(subprocess.run(["gh", "api", f"repos/{R}/actions/runs/{RUN}/artifacts", "--paginate"], capture_output=True, text=True).stdout)["artifacts"]
print("artifacts:", len(arts))
for a in arts:
    print(" ", a["id"], a["name"], a["size_in_bytes"], a["created_at"])
for a in arts:
    if not a["name"].startswith("ple-logs-"):
        continue
    d = os.path.join(OUT, f"a{a['id']}")
    os.makedirs(d, exist_ok=True)
    zp = os.path.join(d, "l.zip")
    if not os.path.exists(zp):
        with open(zp, "wb") as f:
            subprocess.run(["gh", "api", f"repos/{R}/actions/artifacts/{a['id']}/zip"], stdout=f)
    try:
        with zipfile.ZipFile(zp) as z:
            z.extractall(os.path.join(d, "x"))
    except Exception as e:
        print("zip err", a["id"], e)
        continue
    x = os.path.join(d, "x")
    for g in sorted(glob.glob(x + "/**/verifier/grade.json", recursive=True)):
        try:
            gj = json.load(open(g))
        except Exception as e:
            print("bad grade", g, e); continue
        task = g.split("/jobs/dev/")[-1].split("__")[0] if "/jobs/dev/" in g else g
        s = gj.get("score")
        if s is None:
            s = gj.get("reward")
        print(f"GRADE art={a['id']} task={task} score={s} keys={list(gj)[:8]}")
    for h in sorted(glob.glob(x + "/**/lex-ple-harness.txt", recursive=True)):
        txt = open(h, errors="ignore").read()
        lines = [l for l in txt.splitlines() if any(k in l for k in ("harness: v4 hc", "convergence", "bounce", "verifier:", "C_IFC", "C_BAD", "CANDIDATE", "ifs_issues", "bad_ifc"))]
        print("----", h.replace(x, ""), len(txt))
        for l in lines[:25]:
            print("   ", l[:220])
    for rj in sorted(glob.glob(x + "/**/ple/runs/*/results.json", recursive=True)):
        try:
            d2 = json.load(open(rj))
            print("RESULTS", rj.replace(x, ""), json.dumps(d2, ensure_ascii=False)[:600])
        except Exception as e:
            print("bad results", rj, e)