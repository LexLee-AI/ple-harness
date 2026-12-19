#!/usr/bin/env python3
"""Stage-2 sweep figures for the writeup (Table 1, Figure 2, Figure 3).

Data (all in this directory, numbers of record):
  sweep29.json                 per-task reward / steps / tokens, verbatim from
                               RESULTS_S2.md on master (2f4ff60)
  sweep_failure_buckets.json   six-bucket auto-classification of the failed rubric
                               criteria of the 14 rubric tasks, produced by
                               analysis/failure_buckets.py over the sweep's
                               verifier/grade.json logs (branch agent/assist-analysis)
  sweep_failure_buckets.csv    the per-criterion rows behind that summary

Usage:  python3 writeup/make_sweep_figures.py     (from the repo root)
Output: writeup/figures/run_table.png              (Table 1)
        writeup/figures/score_vs_cost.png          (Figure 3)
        writeup/figures/failure_decomposition.png  (Figure 2)
"""

from __future__ import annotations

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "figures")
os.makedirs(OUT, exist_ok=True)

INK = "#1b2430"
MUTED = "#5b6775"
GRID = "#dfe4ea"
BLUE = "#2f6db3"
BLUE_L = "#e8f0fa"
GREEN = "#2e8b57"
AMBER = "#c77c1a"
RED = "#b8453a"
GREY = "#7a8494"
PURPLE = "#6b4fa3"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": INK,
        "axes.edgecolor": MUTED,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "savefig.dpi": 200,
    }
)

ROWS = json.load(open(os.path.join(HERE, "sweep29.json"), encoding="utf-8"))
BUCKETS = json.load(open(os.path.join(HERE, "sweep_failure_buckets.json"), encoding="utf-8"))
GRAD_COL = {"rubric": BLUE, "checks": AMBER, "checks-judge": PURPLE}
GRAD_MARK = {"rubric": "o", "checks": "s", "checks-judge": "^"}


def fmt_m(x: float) -> str:
    return f"{x / 1e6:.2f}"


def fmt_k(x: float) -> str:
    return f"{x / 1e3:.0f}"


# ---------------------------------------------------------------------------
# Table 1 — the 29-task dev sweep
# ---------------------------------------------------------------------------
def fig_run_table() -> None:
    fig = plt.figure(figsize=(11.6, 14.2))
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    cols = [
        ("task", 1.2, "left"),
        ("grading", 56.0, "left"),
        ("reward", 67.4, "right"),
        ("steps", 75.6, "right"),
        ("prompt M", 84.2, "right"),
        ("cached", 90.6, "right"),
        ("compl. k", 98.8, "right"),
    ]
    top = 92.4
    n = len(ROWS) + 1  # + summary row
    row_h = 2.72

    ax.text(1.2, 98.3, "Table 1 — The 29-task dev sweep on the final harness (commit 5888e0a)",
            fontsize=13.2, fontweight="bold", va="top", ha="left", color=INK)
    ax.text(1.2, 95.4,
            "worker = judge = nvidia/nemotron-3.5-lightning-30b-a3b (NVIDIA Build, via the in-job LiteLLM aliases "
            "gemma-4-26b / gemma-4-26b-judge) · single trial · 6 h budget per task",
            fontsize=8.8, color=MUTED, va="top", ha="left")

    # header band
    ax.add_patch(Rectangle((0.6, top - row_h / 2), 98.8, row_h, fc=INK, ec="none", zorder=2))
    for name, x, ha in cols:
        ax.text(x, top, name, fontsize=9.6, fontweight="bold", color="white",
                ha=ha, va="center", zorder=5)

    for i, r in enumerate(ROWS):
        y = top - row_h * (i + 1.4)
        if i % 2 == 1:
            ax.add_patch(Rectangle((0.6, y - row_h / 2), 98.8, row_h, fc="#f2f4f7",
                                   ec="none", zorder=1))
        cells = [
            r["task"],
            r["grading"],
            f"{r['reward']:.4f}",
            f"{r['steps']}",
            fmt_m(r["prompt"]),
            f"{r['cached'] / r['prompt'] * 100:.1f}%",
            fmt_k(r["completion"]),
        ]
        for (name, x, ha), val in zip(cols, cells):
            c = INK
            w = "normal"
            if name == "task":
                c = GRAD_COL[r["grading"]]
                w = "bold" if r["reward"] > 0 else "normal"
            if name == "reward":
                w = "bold"
                if r["reward"] == 0:
                    c = RED
            ax.text(x, y, val, fontsize=8.4, color=c, ha=ha, va="center",
                    fontweight=w, zorder=4)

    # summary row
    ys = top - row_h * (len(ROWS) + 1.4)
    ax.plot([0.6, 99.4], [ys + row_h / 2, ys + row_h / 2], color=INK, lw=1.4, zorder=6)
    tot = {k: sum(r[k] for r in ROWS) for k in ("steps", "prompt", "cached", "completion")}
    summ = [
        "29 tasks · mean reward 0.1354 · 23 non-zero, 6 zero",
        "",
        "0.1354",
        f"{tot['steps']:,}",
        fmt_m(tot["prompt"]),
        f"{tot['cached'] / tot['prompt'] * 100:.1f}%",
        fmt_k(tot["completion"]),
    ]
    for (name, x, ha), val in zip(cols, summ):
        ax.text(x, ys, val, fontsize=8.4, color=INK, ha=ha, va="center", fontweight="bold",
                zorder=4)

    ax.text(1.2, 3.1,
            "Numbers verbatim from RESULTS_S2.md (master 2f4ff60). Tokens are trajectory final_metrics: prompt tokens "
            "include cached input (column cached = cached / prompt); steps = model calls; verifier rounds included.",
            fontsize=8.0, color=MUTED, ha="left", va="center")
    ax.text(1.2, 1.3,
            "reward = weighted rubric score or fraction of hard-check families passed, in [0, 1]. Grading split: rubric 14, checks 12, checks-judge 3. "
            "Artifacts: 29 of 29 dev tasks usable (kit artifacts), manifest model_api google-cloud/gemma-4-26b.",
            fontsize=8.0, color=MUTED, ha="left", va="center")
    fig.savefig(os.path.join(OUT, "run_table.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figure 3 — score vs cost on the 29-task sweep
# ---------------------------------------------------------------------------
def fig_score_vs_cost() -> None:
    fig = plt.figure(figsize=(16.6, 6.5))
    ax1 = fig.add_axes([0.050, 0.165, 0.270, 0.640])
    ax2 = fig.add_axes([0.395, 0.165, 0.235, 0.640])
    ax3 = fig.add_axes([0.725, 0.165, 0.255, 0.640])

    def scatter(ax, xs, logx=False):
        seen = set()
        for r, xv in zip(ROWS, xs):
            g = r["grading"]
            lab = g if g not in seen else None
            seen.add(g)
            ax.scatter(xv, r["reward"], s=62, marker=GRAD_MARK[g],
                       facecolors=GRAD_COL[g] if r["reward"] > 0 else "white",
                       edgecolors=GRAD_COL[g], linewidths=1.5, zorder=5, label=lab)
        if logx:
            ax.set_xscale("log")
        ax.set_ylim(-0.04, 1.02)
        ax.axhline(0, color=MUTED, lw=0.7)
        ax.grid(color=GRID, lw=0.7)
        ax.set_axisbelow(True)

    scatter(ax1, [r["prompt"] / 1e6 for r in ROWS], logx=True)
    ax1.set_xlim(0.40, 26)
    ax1.set_xticks([0.5, 1, 2, 5, 10, 20])
    ax1.set_xticklabels(["0.5", "1", "2", "5", "10", "20"])
    ax1.set_xlabel("prompt tokens per task (millions, log scale)")
    ax1.set_ylabel("dev-set reward")
    ax1.set_title("A \u00b7 Score vs prompt tokens", loc="left")
    ax1.axvline(2.5, color=GREY, lw=1.0, ls="--")
    ax1.text(2.75, 0.60, "beyond 2.5 M:\nmax reward 0.269", fontsize=8.2, color=MUTED, va="bottom")
    for name, tx, ty, ha in (
        ("fire-solve-convergence", 2.75, 0.93, "left"),
        ("pre-application-capacity-response", 0.55, 0.66, "left"),
        ("footing-settlement-verification", 2.30, 0.435, "left"),
        ("solar-witness-test-package", 6.4, 0.30, "left"),
        ("les-mesh-resolution", 2.70, 0.215, "left"),
    ):
        r = next(x for x in ROWS if x["task"] == name)
        ax1.annotate(f"{name}\n{r['reward']:.3f}", (r["prompt"] / 1e6, r["reward"]),
                     xytext=(tx, ty), fontsize=7.8, color=BLUE, fontweight="bold",
                     va="center", ha=ha, linespacing=1.05)
    ax1.text(10.5, 0.045, "6 \u00d7 0.000 (open markers):\nmean 14.6 M prompt, 177 steps\nvs 4.5 M / 89 for the 23 scorers",
             fontsize=7.8, color=RED, va="bottom", ha="left", linespacing=1.3)

    scatter(ax2, [r["steps"] for r in ROWS])
    ax2.set_xlim(15, 230)
    ax2.set_xlabel("steps (model calls per task)")
    ax2.set_title("B \u00b7 Score vs steps", loc="left")
    ax2.axvline(110, color=GREY, lw=1.0, ls="--")
    ax2.text(114, 0.60, "beyond 110 steps:\nmax reward 0.269", fontsize=8.2, color=MUTED, va="bottom")
    ax2.text(0.03, 0.97, "\u03c1(reward, steps) = \u22120.57", transform=ax2.transAxes,
             fontsize=8.2, color=INK, va="top", ha="left")

    # panel C — mean reward by prompt-token bin
    bins = [(0, 2, "< 2 M"), (2, 4, "2\u20134 M"), (4, 8, "4\u20138 M"), (8, 20, "8\u201320 M")]
    means, ns, xs = [], [], []
    for lo, hi, lab in bins:
        b = [r for r in ROWS if lo <= r["prompt"] / 1e6 < hi]
        xs.append(lab)
        means.append(sum(r["reward"] for r in b) / len(b))
        ns.append(len(b))
        ax3.scatter([lab] * len(b), [r["reward"] for r in b], s=16, color=MUTED, alpha=0.45,
                    zorder=3)
    ax3.bar(xs, means, width=0.62, color=BLUE, alpha=0.82, zorder=4, edgecolor="white")
    for i, (m, k) in enumerate(zip(means, ns)):
        ax3.text(i, m + 0.022, f"{m:.3f}", ha="center", va="bottom", fontsize=8.6,
                 fontweight="bold", color=INK)
    ax3.set_xticks(range(len(xs))) 
    ax3.set_xticklabels([f"{x}\nn={k}" for x, k in zip(xs, ns)], fontsize=8.6)
    ax3.set_ylim(-0.04, 1.02)
    ax3.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax3.set_ylabel("mean reward in bin")
    ax3.set_title("C \u00b7 Accuracy by token budget: no gain past 4 M", loc="left")
    ax3.grid(axis="y", color=GRID, lw=0.7)
    ax3.set_axisbelow(True)
    ax3.text(0.98, 0.97,
             "plateau: mean peaks at 2\u20134 M (0.364, n=5),\n"
             "then falls to 0.027 beyond 8 M (n=8)\n"
             "\u03c1(reward, prompt tokens) = \u22120.62\n"
             "headroom: mean 0.135; lift the six zeros to\n"
             "the 23-task mean (0.171) \u2192 0.171 (+26%);\n"
             "rubric mean 0.233 \u2192 best task 0.915",
             transform=ax3.transAxes, fontsize=7.8, color=INK, va="top", ha="right",
             linespacing=1.45)

    fig.suptitle("Score vs cost: the 29-task dev sweep (Nemotron-3.5-lightning worker and judge, single trial)",
                 fontsize=13.4, fontweight="bold", x=0.05, ha="left", y=0.962)
    fig.text(0.05, 0.900,
             "Numbers of record: RESULTS_S2.md (master 2f4ff60); tokens = prompt + completion from trajectory final_metrics, verifier rounds included. "
             "Markers: \u25cf rubric  \u25a0 checks  \u25b2 checks-judge; open = reward 0. Single trial per task: judge noise \u00b10.05\u20130.15.",
             fontsize=8.3, color=MUTED, ha="left")
    fig.savefig(os.path.join(OUT, "score_vs_cost.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figure 2 — failure breakdown on the 29 dev tasks
# ---------------------------------------------------------------------------
CLASS_LABEL = {
    "c": "c · required statement absent from the deliverable",
    "d": "d · wrong disposition / contrary claim",
    "b": "b · missed conflict or gap in the record",
    "a": "a · hard number / input selection",
}
CLASS_COL = {"a": RED, "b": AMBER, "c": BLUE, "d": PURPLE}


def fig_failure() -> None:
    tasks = BUCKETS["tasks"]
    tasks = sorted(tasks, key=lambda t: t["score"])
    fig = plt.figure(figsize=(16.6, 7.6))
    axL = fig.add_axes([0.165, 0.125, 0.475, 0.740])
    axR = fig.add_axes([0.700, 0.125, 0.285, 0.740])

    names = [t["task"] for t in tasks]
    left = [0.0] * len(tasks)
    for c in ("c", "d", "b", "a"):
        vals = [t["by_class"].get(c, 0.0) for t in tasks]
        axL.barh(names, vals, left=left, color=CLASS_COL[c], height=0.70,
                 label=CLASS_LABEL[c])
        left = [a + b for a, b in zip(left, vals)]
    for i, t in enumerate(tasks):
        axL.text(left[i] + 2.5, i, f"{t['score']:.3f}  ({t['n_pass']}/{t['criteria']} criteria)",
                 va="center", fontsize=8.0, color=INK)
    axL.set_xlim(0, 305)
    axL.set_xlabel("rubric weight lost (points) — 867 of 1,159 lost (74.8%); 198 of 323 criteria failed")
    axL.set_title("A · The 14 rubric-graded dev tasks: where the rubric points go", loc="left")
    axL.tick_params(axis="y", labelsize=8.3)
    for tick in axL.get_yticklabels():
        tick.set_color(BLUE)
    axL.legend(loc="upper right", fontsize=8.0, frameon=True, framealpha=0.95, edgecolor=GRID,
               bbox_to_anchor=(1.0, 0.99))
    axL.grid(axis="x", color=GRID, lw=0.7)
    axL.set_axisbelow(True)

    # panel B: the 15 hard-graded tasks
    hard = sorted([r for r in ROWS if r["grading"] != "rubric"], key=lambda r: r["reward"])
    hn = [r["task"] for r in hard]
    hv = [r["reward"] for r in hard]
    axR.barh(hn, hv, color=[GRAD_COL[r["grading"]] for r in hard], height=0.68)
    for i, r in enumerate(hard):
        axR.text(r["reward"] + 0.004, i,
                 f"{r['reward']:.3f}" if r["reward"] > 0 else "0.000 — zero",
                 va="center", fontsize=7.8, color=RED if r["reward"] == 0 else INK)
    axR.set_xlim(0, 0.26)
    axR.set_xlabel("reward (fraction of check families passed)")
    axR.set_title("B · The 15 hard-graded tasks: 9 non-zero, 6 zeros", loc="left")
    axR.tick_params(axis="y", labelsize=7.8)
    axR.grid(axis="x", color=GRID, lw=0.7)
    axR.set_axisbelow(True)

    fig.suptitle("Failure breakdown on the 29 dev tasks (29-task sweep, Nemotron-3.5-lightning worker = judge)",
                 fontsize=13.4, fontweight="bold", x=0.04, ha="left", y=0.968)
    fig.text(0.04, 0.905,
             "Left: every failed rubric criterion of the 14 rubric tasks auto-classified by its grader reason "
             "(analysis/failure_buckets.py; rows in writeup/sweep_failure_buckets.csv). "
             "Right: the 12 checks + 3 checks-judge tasks; the six 0.000 tasks of the sweep are all hard-graded.",
             fontsize=8.3, color=MUTED, ha="left")
    fig.savefig(os.path.join(OUT, "failure_decomposition.png"), facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fig_run_table()
    fig_score_vs_cost()
    fig_failure()
    for f in ("run_table.png", "score_vs_cost.png", "failure_decomposition.png"):
        p = os.path.join(OUT, f)
        print(f"{p}  {os.path.getsize(p) / 1024:.0f} KB")