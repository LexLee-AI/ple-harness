#!/usr/bin/env python3
"""One row per dev task across any number of run trees (multi-shard safe).

    python3 analysis/dev29_table.py ../runs/B0_<id> ../runs/B1_<id> ... \
        --out analysis/dev29 [--md FILE] [--figure FILE] [--expect 29]

Reads, per task directory (`jobs/<split>/<task>__<id>/`):
  result.json          tokens, requests, start/finish
  agent/trajectory.json  step count, model name
  verifier/grade.json  score and per-criterion grades (absent for checks tasks)

When the same task appears in more than one tree, the latest `finished_at`
wins (a retry supersedes an earlier attempt). Writes `dev29_tasks.csv`, a
summary JSON, an optional Markdown table and an optional bar figure.

This is the table the writeup needs for "29 dev tasks": one row per task with
score, criteria, points, steps, tokens and wall time, plus the coverage line.
"""
import argparse
import csv
import glob
import json
import os


RUBRIC_TASKS = {
    "fire-test-validation-memo", "landscape-sheet-revision", "engineers-estimate-check",
    "footing-settlement-verification", "solar-supplemental-review",
    "solar-witness-test-package", "fire-solve-convergence", "les-mesh-resolution",
    "fill-compaction-acceptance", "shoring-design-verification",
    "emergency-spillway-check", "pre-application-capacity-response",
    "permission-to-operate-memo", "backfeed-energization-reply",
}
CHECKS_JUDGE_TASKS = {"eor-review-corrections", "foundation-strategy", "lv-cable-sizing"}


def grading_of(task, gr):
    if task in RUBRIC_TASKS:
        return "rubric"
    if task in CHECKS_JUDGE_TASKS:
        return "checks-judge"
    return "checks"


def find_tasks(roots):
    seen = {}
    for root in roots:
        for rp in glob.glob(os.path.join(root, "**", "jobs", "*", "*", "result.json"),
                            recursive=True):
            task_dir = os.path.dirname(rp)
            parts = task_dir.split(os.sep)
            try:
                i = parts.index("jobs")
                split, raw = parts[i + 1], parts[i + 2]
            except (ValueError, IndexError):
                split, raw = "?", os.path.basename(task_dir)
            task = raw.split("__")[0]
            try:
                r = json.load(open(rp, encoding="utf-8"))
            except Exception:
                continue
            fin = r.get("finished_at") or ""
            rec = dict(task=task, split=split, dir=task_dir, result=r, finished=fin)
            if task not in seen or fin > seen[task]["finished"]:
                seen[task] = rec
    return list(seen.values())


def read_json(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return None


def row_for(rec):
    d = rec["result"]
    ar = d.get("agent_result") or {}
    ex = d.get("agent_execution") or {}
    ver = d.get("verifier") or {}
    tr = read_json(os.path.join(rec["dir"], "agent", "trajectory.json")) or {}
    gr = read_json(os.path.join(rec["dir"], "verifier", "grade.json")) or {}
    grades = gr.get("grades") or []
    w_tot = sum(float(g.get("weight", 0)) for g in grades)
    w_pass = sum(float(g.get("weight", 0)) for g in grades if g.get("passed"))
    wall = None
    try:
        from datetime import datetime
        t0 = datetime.fromisoformat((ex.get("started_at") or "").replace("Z", "+00:00"))
        t1 = datetime.fromisoformat((ex.get("finished_at") or "").replace("Z", "+00:00"))
        wall = round((t1 - t0).total_seconds())
    except Exception:
        pass
    return dict(
        task=rec["task"], split=rec["split"],
        grading=grading_of(rec["task"], gr),
        score=round(float(gr.get("score", d.get("verifier_result", {}).get("rewards", {}).get("reward", 0)) or 0), 6),
        criteria_pass=sum(1 for g in grades if g.get("passed")),
        criteria=len(grades),
        w_pass=round(w_pass, 2), w_total=round(w_tot, 2),
        steps=len(tr.get("steps") or []),
        model=(tr.get("agent") or {}).get("model_name") or "",
        tokens_in=int(ar.get("n_input_tokens") or 0),
        tokens_cached=int(ar.get("n_cache_tokens") or 0),
        tokens_out=int(ar.get("n_output_tokens") or 0),
        requests=int(((ar.get("metadata") or {}).get("serve_requests")) or 0),
        wall_s=wall,
        verifier_s=_seconds(ver),
        files=_count_files(os.path.join(rec["dir"], "deliverables", "files")),
        finished=rec["finished"],
    )


def _seconds(d):
    try:
        from datetime import datetime
        a = datetime.fromisoformat((d.get("started_at") or "").replace("Z", "+00:00"))
        b = datetime.fromisoformat((d.get("finished_at") or "").replace("Z", "+00:00"))
        return round((b - a).total_seconds())
    except Exception:
        return None


def _count_files(root):
    n = 0
    for _, _, fns in os.walk(root):
        n += len(fns)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--out", default="analysis/dev29")
    ap.add_argument("--md", default="")
    ap.add_argument("--figure", default="")
    ap.add_argument("--expect", type=int, default=29)
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    rows = [row_for(r) for r in find_tasks(a.roots)]
    rows.sort(key=lambda r: (r["grading"] != "rubric", r["task"]))
    if not rows:
        raise SystemExit("no result.json found under: " + ", ".join(a.roots))

    cols = ["task", "split", "grading", "score", "criteria_pass", "criteria",
            "w_pass", "w_total", "steps", "tokens_in", "tokens_cached",
            "tokens_out", "requests", "wall_s", "verifier_s", "files", "model"]
    with open(os.path.join(a.out, "dev29_tasks.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    scored = [r for r in rows if r["grading"] == "rubric"]
    summary = dict(
        label=a.label or os.path.basename(a.out),
        tasks=len(rows), expected=a.expect,
        missing=max(0, a.expect - len(rows)),
        rubric=len(scored), checks=len(rows) - len(scored),
        mean_score_all=round(sum(r["score"] for r in rows) / len(rows), 6),
        mean_score_rubric=round(sum(r["score"] for r in scored) / max(len(scored), 1), 6),
        zero_tasks=sum(1 for r in rows if r["score"] == 0),
        zero_file_tasks=sum(1 for r in rows if r["files"] == 0),
        tokens_in=sum(r["tokens_in"] for r in rows),
        tokens_out=sum(r["tokens_out"] for r in rows),
        wall_s=sum(r["wall_s"] or 0 for r in rows),
        rows=rows,
    )
    json.dump(summary, open(os.path.join(a.out, "dev29_summary.json"), "w"),
              indent=1, ensure_ascii=False)

    if a.md:
        write_md(a.md, summary)
    if a.figure:
        write_figure(a.figure, rows)
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, ensure_ascii=False))


def write_md(path, s):
    L = ["# Dev-set sweep", "",
         f"Tasks seen: **{s['tasks']}/{s['expected']}** "
         f"({s['rubric']} rubric, {s['checks']} checks); missing {s['missing']}. "
         f"Mean score {s['mean_score_all']:.3f} all / {s['mean_score_rubric']:.3f} rubric; "
         f"{s['zero_tasks']} zero-score tasks, {s['zero_file_tasks']} with no deliverable file; "
         f"{s['tokens_in']/1e6:.2f} M in / {s['tokens_out']/1e6:.2f} M out; "
         f"{s['wall_s']/3600:.1f} h wall.", "",
         "| task | grading | score | criteria | points | steps | in tok | out tok | wall s | files |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in s["rows"]:
        crit = f"{r['criteria_pass']}/{r['criteria']}" if r["criteria"] else "—"
        pts = f"{r['w_pass']:.0f}/{r['w_total']:.0f}" if r["w_total"] else "—"
        L.append(f"| {r['task']} | {r['grading']} | {r['score']:.3f} | {crit} | {pts} | "
                 f"{r['steps']} | {r['tokens_in']:,} | {r['tokens_out']:,} | "
                 f"{r['wall_s'] or '—'} | {r['files']} |")
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def write_figure(path, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = [r["task"][:34] for r in rows]
    vals = [r["score"] for r in rows]
    cols = ["#2f6db3" if r["grading"] == "rubric" else "#7a8494" for r in rows]
    fig, ax = plt.subplots(figsize=(10.5, max(4.5, 0.3 * len(rows) + 1.5)))
    ax.barh(names, vals, color=cols, height=0.72)
    for i, v in enumerate(vals):
        ax.text(v + 0.004, i, f"{v:.3f}", va="center", fontsize=7.2, color="#333")
    ax.set_xlabel("dev score")
    ax.set_title("Dev sweep — one bar per task (blue: rubric, grey: checks)")
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    print("figure ->", path)


if __name__ == "__main__":
    main()