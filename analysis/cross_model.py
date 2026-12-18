#!/usr/bin/env python3
"""Paired cross-model comparison on the tasks both models ran.

    python3 analysis/cross_model.py A/dev29_tasks.csv B/dev29_tasks.csv \
        --labels "gemma-4-26b (self-hosted)" "gpt-oss-20b (self-hosted)" \
        --out analysis/xmodel [--md FILE] [--figure FILE]

Inputs are `dev29_tasks.csv` files from `analysis/dev29_table.py` (one row per
task). Prints the paired table, the mean delta and a win/loss count, and writes
`cross_model.csv` + summary JSON. Tasks present in only one file are reported as
"unpaired" and excluded from the delta, so a subset comparison stays honest.
"""
import argparse
import csv
import json
import os


def load(path):
    rows = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        rows[r["task"]] = r
    return rows


def fnum(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--labels", nargs=2, default=["A", "B"])
    ap.add_argument("--out", default="analysis/xmodel")
    ap.add_argument("--md", default="")
    ap.add_argument("--figure", default="")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    A, B = load(args.a), load(args.b)
    la, lb = args.labels
    paired = sorted(set(A) & set(B))
    only_a = sorted(set(A) - set(B))
    only_b = sorted(set(B) - set(A))
    if not paired:
        raise SystemExit("no task appears in both inputs; nothing to pair")

    out = []
    for t in paired:
        sa, sb = fnum(A[t]["score"]), fnum(B[t]["score"])
        out.append(dict(task=t, grading=A[t].get("grading", ""),
                        score_a=round(sa, 6), score_b=round(sb, 6),
                        delta=round(sb - sa, 6),
                        steps_a=A[t].get("steps"), steps_b=B[t].get("steps"),
                        files_a=A[t].get("files"), files_b=B[t].get("files")))

    wins = sum(1 for r in out if r["delta"] > 0)
    losses = sum(1 for r in out if r["delta"] < 0)
    ties = len(out) - wins - losses
    summary = dict(
        label_a=la, label_b=lb,
        paired=len(paired), only_a=only_a, only_b=only_b,
        mean_a=round(sum(r["score_a"] for r in out) / len(out), 6),
        mean_b=round(sum(r["score_b"] for r in out) / len(out), 6),
        mean_delta=round(sum(r["delta"] for r in out) / len(out), 6),
        wins_b=wins, losses_b=losses, ties=ties,
        rows=out,
    )
    json.dump(summary, open(os.path.join(args.out, "cross_model_summary.json"), "w"),
              indent=1, ensure_ascii=False)

    with open(os.path.join(args.out, "cross_model.csv"), "w", newline="",
              encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

    print(json.dumps({k: v for k, v in summary.items() if k != "rows"},
                     ensure_ascii=False))
    if args.md:
        write_md(args.md, summary)
    if args.figure:
        write_figure(args.figure, summary)


def write_md(path, s):
    L = [f"# Cross-model check: {s['label_b']} vs {s['label_a']}", "",
         f"Paired tasks: **{s['paired']}** (unpaired A={len(s['only_a'])}, "
         f"B={len(s['only_b'])}). Mean {s['mean_a']:.3f} vs {s['mean_b']:.3f} "
         f"(Δ {s['mean_delta']:+.3f}); B wins {s['wins_b']}, loses {s['losses_b']}, "
         f"ties {s['ties']}.", "",
         "| task | grading | A | B | Δ (B−A) | files A/B |", "|---|---|---:|---:|---:|---|"]
    for r in s["rows"]:
        L.append(f"| {r['task']} | {r['grading']} | {r['score_a']:.3f} | "
                 f"{r['score_b']:.3f} | {r['delta']:+.3f} | {r['files_a']}/{r['files_b']} |")
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def write_figure(path, s):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = s["rows"]
    names = [r["task"][:32] for r in rows]
    fig, ax = plt.subplots(figsize=(9.5, max(3.8, 0.42 * len(rows) + 1.4)))
    ys = range(len(rows))
    for y, r in zip(ys, rows):
        ax.plot([r["score_a"], r["score_b"]], [y, y], color="#c8ced8", lw=2.4, zorder=1)
        ax.scatter([r["score_a"]], [y], s=52, color="#2f6db3", zorder=3,
                   label=None if y else s["label_a"])
        ax.scatter([r["score_b"]], [y], s=52, color="#b8453a", zorder=3,
                   label=None if y else s["label_b"])
    ax.set_yticks(list(ys))
    ax.set_yticklabels(names, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("dev score")
    ax.set_title(f"Paired dev scores, {len(rows)} tasks (Δ mean {s['mean_delta']:+.3f})")
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    print("figure ->", path)


if __name__ == "__main__":
    main()