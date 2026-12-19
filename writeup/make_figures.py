#!/usr/bin/env python3
"""Generate the three writeup figures for lex-ple-harness.

All numbers are traceable to the repository's numbers of record (RESULTS.md on
master) or to the raw dev-run logs (`runs/<name>/.../verifier/grade.json` and the
task rubric JSON) on the MainAgent VM; the per-criterion classification used by
figure 3 is written out explicitly in FAILURE_CLASSES below so it can be audited.

Usage:  python3 writeup/make_figures.py   (from the repo root)
Output: writeup/figures/architecture.png
        writeup/figures/score_vs_cost.png
        writeup/figures/failure_decomposition.png
"""

from __future__ import annotations

import os
from collections import OrderedDict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "figures")
os.makedirs(OUT, exist_ok=True)

INK = "#1b2430"
MUTED = "#5b6775"
GRID = "#dfe4ea"
BLUE = "#2f6db3"
BLUE_L = "#e8f0fa"
GREEN = "#2e8b57"
GREEN_L = "#e7f4ec"
AMBER = "#c77c1a"
AMBER_L = "#fbf1e0"
RED = "#b8453a"
RED_L = "#f9e9e6"
GREY = "#7a8494"
GREY_L = "#f1f3f6"
PURPLE = "#6b4fa3"
PURPLE_L = "#efeaf8"
TEAL = "#1f7a8c"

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


# ---------------------------------------------------------------------------
# Figure 1 — architecture of one task attempt (harness v3.6, commit e18045c)
# ---------------------------------------------------------------------------
def fig_architecture() -> None:
    fig, ax = plt.subplots(figsize=(16.0, 12.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def box(x0, y0, x1, y1, title, lines, fc, ec, tsize=11.0, bsize=8.7, lw=1.7,
            step=2.15, title_color=None):
        ax.add_patch(
            FancyBboxPatch(
                (x0 + 0.5, y0 + 0.5), x1 - x0 - 1, y1 - y0 - 1,
                boxstyle="round,pad=0,rounding_size=1.1",
                fc=fc, ec=ec, lw=lw, zorder=2,
            )
        )
        ax.text(x0 + 1.7, y1 - 1.4, title, fontsize=tsize, fontweight="bold",
                va="top", ha="left", color=title_color or ec, zorder=3)
        ty = y1 - 4.5
        for ln in lines:
            ax.text(x0 + 1.9, ty, ln, fontsize=bsize, va="top", ha="left",
                    color=INK, zorder=3)
            ty -= step

    def arrow(p0, p1, color=MUTED, lw=1.9):
        ax.add_patch(
            FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=15,
                            lw=lw, color=color, zorder=5, shrinkA=0, shrinkB=0)
        )

    def poly(pts, color, lw=1.9, ls="-"):
        xs, ys = zip(*pts[:-1])
        ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=4, solid_capstyle="butt")
        arrow(pts[-2], pts[-1], color=color, lw=lw)

    ax.text(50, 99.0, "lex-ple-harness v3.6 — what happens inside one task attempt",
            ha="center", va="top", fontsize=16.0, fontweight="bold")

    # --- task ---------------------------------------------------------------
    box(5, 86.6, 95, 96.2,
        "Task in the container: instruction + files (PDF / DOCX / XLSX / CSV / DXF / IFC); the grading contract is hidden from the worker",
        ["grader = hard checks (wind-diaphragm-shear) or a weighted LLM rubric judge (portable_weighted_rubric_equivalent)",
         "the worker sees the instruction only; the verifier sees the instruction too and re-derives its grading contract",
         "v3.6 route: MODEL_API = google-cloud/glm-5.2 \u2192 in-job LiteLLM proxy :4000 \u2192 SiliconFlow zai-org/GLM-5.2  (dev judge: DeepSeek-V3.2)"],
        GREY_L, GREY, tsize=10.8, bsize=8.6, step=1.95)

    # --- worker -------------------------------------------------------------
    box(5, 56.0, 55, 84.4, "Worker agent — ReAct loop (OpenAI-compatible model)",
        ["tools: bash · read_file · write_file · edit_file  +  the task's own MCP tools",
         "worker prompt: compute with code; write every deliverable where / as the task",
         "  asks, early; copy source numbers exactly (same digits, unit, file + page);",
         "  review / verification tasks must cross-check documents against each other,",
         "  name every conflict, and never write \u201ccan close\u201d with one unresolved",
         "context: tool results clipped; at ~48 k tokens old turns are replaced by",
         "  model-written notes — collapse guard re-injects dropped paths & facts",
         "bit ledger (outside the context, echoed as [state]): deliverable · verified ·",
         "  compacted · gate_rejected · nudged",
         "time left is echoed after every tool result"],
        BLUE_L, BLUE, tsize=11.3, bsize=8.7)

    # --- injections ---------------------------------------------------------
    box(60, 63.6, 95, 84.4, "Harness injections into the worker",
        ["deliverable nudge at tool rounds 8 / 20 / 40 / 80:",
         "  if no deliverable exists yet, a reminder is appended",
         "  to the newest tool result",
         "[state] line appended to every harness message",
         "  (gate / verifier / nudge) so progress survives",
         "  compaction",
         "cut off at the output-token limit? continue prompt"],
        AMBER_L, AMBER, tsize=10.8, bsize=8.5)
    arrow((60, 76.0), (55.3, 76.0), color=AMBER, lw=1.9)
    ax.text(57.65, 77.4, "inject", fontsize=7.4, color=AMBER, ha="center", va="bottom")

    # --- gate ---------------------------------------------------------------
    box(5, 39.3, 55, 53.8, "Deliverable gate — checks the worker's final answer",
        ["usable deliverable at a parsed path?  exists · non-empty · zip opens",
         "v3.3: a relative output/ resolves against the session workdir; a directory",
         "  counts when it holds a non-empty file · gate names the absolute path",
         "no → reject the final answer (at most 2 rejections), quote the expected",
         "  paths + container state;  yes → set bit deliverable → verifier"],
        PURPLE_L, PURPLE, tsize=10.8, bsize=8.7)
    arrow((30, 56.0), (30, 53.9), color=BLUE, lw=2.2)
    ax.text(31.2, 54.9, "final answer (no tool call)", fontsize=7.8, color=BLUE,
            va="center", ha="left")
    poly([(5.0, 46.5), (2.3, 46.5), (2.3, 70.0), (4.8, 70.0)], PURPLE, lw=1.9)
    ax.text(1.25, 58.2, "reject → revise (≤2)", rotation=90, fontsize=8.0, color=PURPLE,
            ha="center", va="center")

    # --- verifier -----------------------------------------------------------
    box(60, 17.8, 95, 55.4, "Independent verifier — fresh loop, read-only",
        ["tools: bash + read_file ONLY (no write, no MCP)",
         "sees: task instruction (≤14 k chars), harness state,",
         "  deliverable state",
         "budget: ≤24 tool steps · 600 s · wrap-up prompt at",
         "  budget − 4 telling it to output the verdict now",
         "method (VERIFIER_SYSTEM):",
         "  1 extract the grading contract from the instruction",
         "  2 open every deliverable with python3 and compare",
         "  3 recompute key numbers from RAW inputs, digit by digit",
         "  4 look for fabricated citations / contradictions",
         "rules: PASS only after inspection AND a non-empty",
         "  `recomputed` list; when in doubt FAIL; ≤8 issues",
         "re-asks once each: PASS with no inspection; PASS with",
         "  no recomputed number; no verdict at budget end → PASS",
         "FAIL → ≤8 numbered defects → worker revises (≤2 rounds)"],
        GREEN_L, GREEN, tsize=10.8, bsize=8.5)
    arrow((55.0, 46.5), (59.7, 46.5), color=PURPLE, lw=2.2)
    ax.text(57.35, 49.4, "deliverable\nOK", fontsize=7.2, color=PURPLE,
            ha="center", va="bottom", linespacing=1.05)
    poly([(62.0, 55.4), (62.0, 62.6), (55.3, 62.6)], RED, lw=2.0)
    ax.text(58.65, 63.6, "FAIL", fontsize=8.4, color=RED, fontweight="bold",
            ha="center", va="bottom")
    arrow((59.7, 26.0), (55.3, 26.0), color=GREEN, lw=2.2)
    ax.text(57.5, 26.8, "PASS", fontsize=7.8, color=GREEN, fontweight="bold",
            ha="center", va="bottom")

    # --- accept / grade -----------------------------------------------------
    box(5, 12.4, 55, 27.0, "Accepted final answer → grader",
        ["entered when the verifier PASSes, or its rounds / time are used up",
         "grader: checks (36 families, 22 hard)  |  LLM rubric judge (weighted points)",
         "the harness never edits the deliverable itself — it only gates, injects",
         "and hands defect lists back to the same worker"],
        GREY_L, GREY, tsize=10.8, bsize=8.7)

    # --- version ladder -----------------------------------------------------
    ax.add_patch(Rectangle((5, 0.8), 90, 9.0, fc="#f7f8fa", ec=GRID, lw=1.0, zorder=1))
    ax.text(6.6, 8.5, "Harness evolution (ablation ladder in RESULTS.md):", fontsize=9.2,
            fontweight="bold", color=INK, va="center")
    ladder = [
        ("v1", "minimal sample:\nbare ReAct loop", GREY),
        ("v2", "nudge + gate\n+ time-left echo", AMBER),
        ("v3", "verifier + collapse\nguard + bit ledger", GREEN),
        ("v3.1", "ruthless verifier,\ninspect-first re-ask", GREEN),
        ("v3.2", "PASS needs\nrecomputed numbers", BLUE),
        ("v3.2.1", "wrap-up prompt,\n24-step budget", BLUE),
        ("v3.2.2", "exact numbers +\ncross-check conflicts", PURPLE),
        ("v3.3", "output contract:\nworkdir + dir gate", TEAL),
        ("v3.4", "429 ladder:\nwait, don't crash", TEAL),
        ("v3.5", "10 review fixes:\n29/29 deliverables", RED),
        ("v3.6", "google-cloud/glm-5.2\nvia in-job proxy", RED),
    ]
    n = len(ladder)
    bw = 7.65
    gap = (89.4 - n * bw) / (n - 1)
    x = 5.5
    for i, (name, desc, col) in enumerate(ladder):
        ax.add_patch(FancyBboxPatch((x, 1.7), bw, 5.4, boxstyle="round,pad=0,rounding_size=0.6",
                                    fc="white", ec=col, lw=1.5, zorder=3))
        ax.text(x + bw / 2, 5.95, name, ha="center", va="center", fontsize=8.6,
                fontweight="bold", color=col, zorder=4)
        ax.text(x + bw / 2, 3.55, desc, ha="center", va="center", fontsize=5.3,
                color=INK, zorder=4, linespacing=1.15)
        if i < n - 1:
            arrow((x + bw + 0.05, 4.4), (x + bw + gap - 0.05, 4.4), color=MUTED, lw=1.0)
        x += bw + gap

    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(os.path.join(OUT, "architecture.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figure 2 — score vs cost (numbers of record: RESULTS.md runs 2-10)
# ---------------------------------------------------------------------------
# (label, harness, grading, task, score, steps, seconds, input, cached, output)
RUNS = [
    ("v2 · wind (checks)", "v2", "checks", "wind-diaphragm-shear", 0.000, 69, 2760,
     1396454, 1219968, 55590),
    ("v3 · wind (checks)", "v3", "checks", "wind-diaphragm-shear", 0.000, 97, 2956,
     2252442, 2038784, 58309),
    ("v3.1 · les", "v3.1", "rubric", "les-mesh-resolution", 0.304878, 53, 1730,
     1148754, 1043584, 29708),
    ("v3.2 · foot", "v3.2", "rubric", "footing-settlement-verification", 0.096774, 61, 1254,
     766317, 709504, 25125),
    ("v3.2 · fire", "v3.2", "rubric", "fire-test-validation-memo", 0.216346, 101, 3233,
     2349848, 2146176, 69033),
    ("v3.2.2 · les", "v3.2.2", "rubric", "les-mesh-resolution", 0.146341, 82, 2011,
     1210605, 1118976, 37229),
    ("v3.2.2 · foot", "v3.2.2", "rubric", "footing-settlement-verification", 0.241935, 58, 1041,
     1102661, 1035648, 19521),
    ("v3.2.2 · eng", "v3.2.2", "rubric", "engineers-estimate-check", 0.065217, 160, 5065,
     3708593, 3416448, 69296),
    ("v3.3 · fire", "v3.3", "rubric", "fire-test-validation-memo", 0.235577, 46, 1415,
     976332, 925696, 19331),
]
VER_COL = {"v3.1": AMBER, "v3.2": BLUE, "v3.2.2": GREEN, "v3.3": RED}


def fig_score_vs_cost() -> None:
    fig = plt.figure(figsize=(16.5, 6.2))
    ax1 = fig.add_axes([0.048, 0.165, 0.225, 0.655])
    ax2 = fig.add_axes([0.335, 0.165, 0.225, 0.655])
    ax3 = fig.add_axes([0.745, 0.165, 0.238, 0.655])

    # --- panels A and B: score vs token spend / wall-clock -------------------
    notes_a = {
        "v3.1 · les": (0.045, 0.016, "left"),
        "v3.2 · foot": (0.045, 0.013, "left"),
        "v3.2 · fire": (0.045, -0.030, "left"),
        "v3.2.2 · les": (0.045, 0.020, "left"),
        "v3.2.2 · foot": (0.045, 0.012, "left"),
        "v3.2.2 · eng": (-0.10, 0.030, "right"),
        "v3.3 · fire": (-0.045, 0.028, "right"),
    }
    notes_b = {
        "v3.1 · les": (0.75, 0.012, "left"),
        "v3.2 · foot": (0.75, -0.045, "left"),
        "v3.2 · fire": (-0.85, -0.045, "right"),
        "v3.2.2 · les": (0.75, -0.034, "left"),
        "v3.2.2 · foot": (0.75, 0.010, "left"),
        "v3.2.2 · eng": (-1.2, 0.030, "right"),
        "v3.3 · fire": (0.6, -0.045, "left"),
    }
    for ax, xkey, notes, xlabel, xlim, title in (
        (ax1, 0, notes_a, "total billed tokens, input + output (millions)",
         (0.55, 4.20), "A · Score vs token spend"),
        (ax2, 1, notes_b, "wall-clock time (minutes)", (15, 92),
         "B · Score vs wall-clock"),
    ):
        for lab, ver, grading, task, score, steps, sec, tin, tc, tout in RUNS:
            x = (tin + tout) / 1e6 if xkey == 0 else sec / 60.0
            if grading == "checks":
                ax.scatter(x, score, s=95, facecolors="white", edgecolors=GREY,
                           linewidths=1.8, marker="D", zorder=4)
            else:
                ax.scatter(x, score, s=110, facecolors=VER_COL[ver],
                           edgecolors="white", linewidths=1.2, zorder=5)
        for lab, ver, grading, task, score, steps, sec, tin, tc, tout in RUNS:
            if grading != "rubric":
                continue
            x = (tin + tout) / 1e6 if xkey == 0 else sec / 60.0
            dx, dy, ha = notes[lab]
            ax.annotate(f"{lab}\n{score:.3f}", (x, score), xytext=(x + dx, score + dy),
                        fontsize=8.2, color=VER_COL[ver], fontweight="bold",
                        va="center", ha=ha, linespacing=1.05)
        ax.set_xlim(*xlim)
        ax.set_ylim(-0.03, 0.38)
        ax.set_xlabel(xlabel)
        ax.set_title(title, loc="left")
        ax.grid(color=GRID, lw=0.8)
        ax.axhline(0, color=MUTED, lw=0.8)

    ax1.set_ylabel("dev-set score (weighted rubric / 36-family checks)")
    # checks-graded points: one shared annotation (they sit at score 0)
    ax1.annotate("v2 · wind", (1.452, 0.0), xytext=(1.452, 0.038), fontsize=8.0,
                 color=MUTED, ha="center")
    ax1.annotate("v3 · wind", (2.311, 0.0), xytext=(2.311, 0.038), fontsize=8.0,
                 color=MUTED, ha="center")
    ax1.text(0.98, 0.96, "● rubric-graded tasks (colour = version)\n"
                          "◇ checks-graded wind task (not comparable)",
             transform=ax1.transAxes, ha="right", va="top", fontsize=7.7, color=MUTED,
             linespacing=1.5)
    ax2.annotate("v2 · wind", (46.0, 0.0), xytext=(46.0, 0.070), fontsize=8.0,
                 color=MUTED, ha="center")
    ax2.annotate("v3 · wind", (49.27, 0.0), xytext=(49.27, 0.026), fontsize=8.0,
                 color=MUTED, ha="center")

    # --- panel C: where the tokens go (per run, horizontal stacked bars) -----
    labels, cached_m, uncached_m, out_m, cols = [], [], [], [], []
    for lab, ver, grading, task, score, steps, sec, tin, tc, tout in RUNS:
        labels.append(f"{lab}  [{score:.3f}]")
        cached_m.append(tc / 1e6)
        uncached_m.append((tin - tc) / 1e6)
        out_m.append(tout / 1e6)
        cols.append(GREY if grading == "checks" else VER_COL[ver])
    y = list(range(len(labels)))[::-1]
    ax3.barh(y, cached_m, color="#c9d6ea", edgecolor="white", height=0.62,
             label="cached input")
    ax3.barh(y, uncached_m, left=cached_m, color="#7fa3d1", edgecolor="white",
             height=0.62, label="uncached input")
    ax3.barh(y, out_m, left=[a + b for a, b in zip(cached_m, uncached_m)],
             color="#f0b45a", edgecolor="white", height=0.62, label="output")
    for yi in y:
        j = len(labels) - 1 - yi
        total = cached_m[j] + uncached_m[j] + out_m[j]
        ax3.text(total + 0.04, yi, f"{total:.2f} M", va="center", fontsize=8.2, color=INK)
    ax3.set_yticks(y)
    ax3.set_yticklabels(labels, fontsize=8.4)
    for tick, c in zip(ax3.get_yticklabels(), cols):
        tick.set_color(c)
    ax3.set_xlim(0, 4.3)
    ax3.set_xlabel("tokens (millions)")
    ax3.set_title("C · Token composition (cache ≥ 87% of input)", loc="left")
    ax3.grid(axis="x", color=GRID, lw=0.8)
    ax3.set_axisbelow(True)
    ax3.legend(loc="upper right", fontsize=8.0, frameon=True, framealpha=0.95,
               edgecolor=GRID)

    fig.suptitle("Dev-set score vs cost: the 9 logged runs with token records, one harness version per colour",
                 fontsize=13.5, fontweight="bold", x=0.048, ha="left", y=0.965)
    fig.text(0.048, 0.905,
             "Numbers of record: RESULTS.md (runs 50075617872 … 50224144294), worker and judge DeepSeek-V3.2 via SiliconFlow. "
             "Single trial per cell: judge noise ±0.05–0.15. Token counts include verifier rounds; API price is not recorded.",
             fontsize=8.4, color=MUTED, ha="left")
    fig.savefig(os.path.join(OUT, "ablation_score_vs_cost.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figure 3 — dev failure decomposition (rubric-graded runs 4-10)
# ---------------------------------------------------------------------------
# Per-criterion classification of the 74 failed rubric criteria. Key = (run, index).
# Categories:
#   MISSING  : required procedural / clause / record-gap statement absent
#              (incl. mis-stating which criterion acceptance rests on)
#   CONFLICT : planted document conflict missed (elevations, dates, lab vs narrative,
#              transmittal routing, hold point)
#   OVERCLAIM: wrong disposition / over-claimed from an incomplete record
#   HARD     : hard-number or input-selection error
#   NOISE    : judge verdict contradicts its own reason
#   UNCAPTURED: deliverable never reached the grader's candidate set
FAILURE_CLASSES = {
    "UNCAPTURED": [("fire1", i) for i in range(48) if i not in
                   (5, 11, 17, 18, 20, 22, 27, 30, 32, 33, 36, 46, 47)],
    "MISSING": [
        ("les1", 3), ("les1", 5), ("les1", 9), ("les1", 12),
        ("les2", 3), ("les2", 4), ("les2", 5), ("les2", 9), ("les2", 11), ("les2", 12),
        ("foot1", 8), ("foot1", 13), ("foot1", 14),
        ("foot2", 7), ("foot2", 8),
        # fire2 (v3.3): 21 criteria the memo never states (index 24 is an opposite
        # conclusion -> OVERCLAIM)
        ("fire2", 0), ("fire2", 1), ("fire2", 2), ("fire2", 3), ("fire2", 4), ("fire2", 5),
        ("fire2", 6), ("fire2", 7), ("fire2", 8), ("fire2", 9), ("fire2", 10), ("fire2", 11),
        ("fire2", 12), ("fire2", 13), ("fire2", 15), ("fire2", 22), ("fire2", 23),
        ("fire2", 30), ("fire2", 37), ("fire2", 38), ("fire2", 40),
        # eng1 (v3.2.2): schedule items 2.36, 2.38, 2.03, 2.30, basin access ramp absent
        ("eng1", 2), ("eng1", 3), ("eng1", 4), ("eng1", 5), ("eng1", 9),
    ],
    "CONFLICT": [
        ("foot1", 0), ("foot1", 1), ("foot1", 2), ("foot1", 3), ("foot1", 4), ("foot1", 5),
        ("foot2", 0), ("foot2", 1), ("foot2", 2), ("foot2", 3), ("foot2", 4), ("foot2", 5),
    ],
    "OVERCLAIM": [
        ("les1", 7), ("les1", 8), ("les2", 7), ("les2", 8), ("foot1", 7), ("foot1", 12),
        ("fire2", 24),   # "NO MATCH" where the rubric expects a parameter-by-parameter match
    ],
    "HARD": [
        ("les1", 0), ("les1", 1), ("les1", 13), ("les2", 0), ("les2", 1),
        ("eng1", 0), ("eng1", 1),   # bond $5,360,000 vs $5,384,000; subtotal $1,280,102.75 vs $1,303,717.70
    ],
    "NOISE": [("foot1", 6)],
}

# Weights of each criterion (les: 82 total, foot: 62 total, fire: 208 total,
# eng: 46 total), read from the task rubric JSON in the run logs (grade.json).
W_LES = [7, 1, 7, 9, 8, 8, 1, 6, 7, 8, 1, 8, 8, 3]
W_FOOT = [5, 10, 9, 5, 4, 10, 3, 2, 2, 2, 1, 1, 1, 1, 4, 1, 1]
W_FIRE = [10, 10, 10, 10, 10, 10, 10, 4, 2, 2, 7, 10, 10, 10, 6, 2, 3, 1, 1, 1, 1, 1,
          10, 10, 4, 1, 3, 1, 3, 1, 2, 1, 3, 1, 3, 3, 1, 6, 8, 2, 2, 2, 3, 1, 1, 1, 2, 2]
W_ENG = [10, 10, 10, 10, 1, 1, 1, 1, 1, 1]
WEIGHTS = {}
for i, w in enumerate(W_LES):
    WEIGHTS[("les1", i)] = w
    WEIGHTS[("les2", i)] = w
for i, w in enumerate(W_FOOT):
    WEIGHTS[("foot1", i)] = w
    WEIGHTS[("foot2", i)] = w
for i, w in enumerate(W_FIRE):
    WEIGHTS[("fire1", i)] = w
    WEIGHTS[("fire2", i)] = w
for i, w in enumerate(W_ENG):
    WEIGHTS[("eng1", i)] = w

# Sanity checks: every failed criterion is classified exactly once, and the
# weighted losses equal the rubric totals minus the scores of record.
FAILED = {
    "les1": {0, 1, 3, 5, 7, 8, 9, 12, 13},
    "les2": {0, 1, 3, 4, 5, 7, 8, 9, 11, 12},
    "foot1": {0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 13, 14},
    "foot2": {0, 1, 2, 3, 4, 5, 7, 8},
    "fire1": set(FAILURE_CLASSES["UNCAPTURED"] and [i for (r, i) in FAILURE_CLASSES["UNCAPTURED"]]),
    "fire2": {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 22, 23, 24, 30, 37, 38, 40},
    "eng1": {0, 1, 2, 3, 4, 5, 9},
}
CLASS_OF = {}
for cat, members in FAILURE_CLASSES.items():
    for key in members:
        assert key not in CLASS_OF, f"duplicate classification {key}"
        CLASS_OF[key] = cat
for run, idxs in FAILED.items():
    got = {i for (r, i), c in CLASS_OF.items() if r == run}
    assert got == idxs, (run, sorted(got ^ idxs))

CAT_ORDER = ["UNCAPTURED", "MISSING", "CONFLICT", "OVERCLAIM", "HARD", "NOISE"]
CAT_LABEL = {
    "UNCAPTURED": "Deliverable not captured\n(wrong output root)",
    "MISSING": "Missing required clause /\nrecord-gap statement",
    "CONFLICT": "Missed planted\ndocument conflict",
    "OVERCLAIM": "Wrong disposition /\nover-claimed from record",
    "HARD": "Hard-number / input-\nselection error",
    "NOISE": "Judge verdict vs\nown reason",
}
CAT_COLOR = {
    "UNCAPTURED": "#5c6b80",
    "MISSING": "#c77c1a",
    "CONFLICT": "#b8453a",
    "OVERCLAIM": "#6b4fa3",
    "HARD": "#2f6db3",
    "NOISE": "#8b98a8",
}
RUN_ORDER = ["fire1", "fire2", "les1", "les2", "foot1", "foot2", "eng1"]
RUN_LABEL = {
    "fire1": "fire-test-validation-memo · v3.2",
    "fire2": "fire-test-validation-memo · v3.3",
    "les1": "les-mesh-resolution · v3.1",
    "les2": "les-mesh-resolution · v3.2.2",
    "foot1": "footing-settlement · v3.2",
    "foot2": "footing-settlement · v3.2.2",
    "eng1": "engineers-estimate-check · v3.2.2",
}
RUN_SCORE = {"fire1": 0.216, "fire2": 0.236, "les1": 0.305, "les2": 0.146, "foot1": 0.097,
             "foot2": 0.242, "eng1": 0.065}


def fig_failure_decomposition() -> None:
    # counts and weighted losses per run/category
    cnt = {r: {c: 0 for c in CAT_ORDER} for r in RUN_ORDER}
    wgt = {r: {c: 0 for c in CAT_ORDER} for r in RUN_ORDER}
    for (run, idx), cat in CLASS_OF.items():
        cnt[run][cat] += 1
        wgt[run][cat] += WEIGHTS[(run, idx)]

    tot_cnt = {c: sum(cnt[r][c] for r in RUN_ORDER) for c in CAT_ORDER}
    tot_wgt = {c: sum(wgt[r][c] for r in RUN_ORDER) for c in CAT_ORDER}
    assert sum(tot_cnt.values()) == 103, tot_cnt
    assert sum(tot_wgt.values()) == 595, tot_wgt
    # per-run lost weight must equal rubric total minus weighted points earned
    assert {r: sum(wgt[r].values()) for r in RUN_ORDER} == {
        "les1": 57, "les2": 70, "foot1": 56, "foot2": 47, "fire1": 163, "fire2": 159, "eng1": 43}
    assert all(sum(W_LES) == 82 and sum(W_FOOT) == 62 and sum(W_FIRE) == 208
               and sum(W_ENG) == 46 for _ in [0])

    fig = plt.figure(figsize=(16.5, 8.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1.0], wspace=0.30,
                          left=0.155, right=0.985, top=0.765, bottom=0.20)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    # --- left: stacked horizontal bars per run (weighted lost points) --------
    y = list(range(len(RUN_ORDER)))[::-1]
    left = [0.0] * len(y)
    for c in CAT_ORDER:
        vals = [wgt[r][c] for r in RUN_ORDER]
        bars = ax1.barh(y, vals, left=left, color=CAT_COLOR[c], edgecolor="white",
                        height=0.62, label=CAT_LABEL[c].replace("\n", " "))
        for yi, v, l in zip(y, vals, left):
            if v >= 9:  # skip labels on slivers narrower than the text
                ax1.text(l + v / 2, yi, f"{v:.0f}", ha="center", va="center", fontsize=8.4,
                         color="white", fontweight="bold")
        left = [a + b for a, b in zip(left, vals)]
    max_w = {"fire1": 208, "fire2": 208, "les1": 82, "les2": 82, "foot1": 62, "foot2": 62,
              "eng1": 46}
    for yi, r in zip(y, RUN_ORDER):
        lost = sum(wgt[r].values())
        possible = max_w[r]
        ax1.text(left[y.index(yi)] + 4.5, yi,
                 f"−{lost} of {possible}  (score {RUN_SCORE[r]:.3f})",
                 va="center", ha="left", fontsize=8.6, color=INK)
    ax1.set_yticks(y)
    ax1.set_yticklabels([RUN_LABEL[r] for r in RUN_ORDER], fontsize=9.0)
    ax1.set_xlim(0, 208 + 78)
    ax1.set_xlabel("rubric weight lost (points)")
    ax1.set_title("A · Weighted points lost per dev run, split by failure cause", loc="left")
    ax1.grid(axis="x", color=GRID, lw=0.8)
    ax1.set_axisbelow(True)

    # --- right: total weighted loss by cause + counts ------------------------
    cats = sorted(CAT_ORDER, key=lambda c: tot_wgt[c])
    yy = list(range(len(cats)))
    vals = [tot_wgt[c] for c in cats]
    ax2.barh(yy, vals, color=[CAT_COLOR[c] for c in cats], height=0.64)
    for yi, c in zip(yy, cats):
        ax2.text(tot_wgt[c] + 4.5, yi,
                 f"{tot_wgt[c]} pts · {tot_cnt[c]} criteria · {100 * tot_wgt[c] / 595:.0f}%",
                 va="center", ha="left", fontsize=8.8, color=INK, fontweight="bold")
    ax2.set_yticks(yy)
    ax2.set_yticklabels([CAT_LABEL[c] for c in cats], fontsize=9.0)
    for tick, c in zip(ax2.get_yticklabels(), [CAT_COLOR[c] for c in cats]):
        tick.set_color(c)
    ax2.set_xlim(0, 430)
    ax2.set_xlabel("rubric weight lost across 7 runs (points)")
    ax2.set_title("B · All 595 lost weight points by cause", loc="left")
    ax2.grid(axis="x", color=GRID, lw=0.8)
    ax2.set_axisbelow(True)

    fig.suptitle("Dev-set failure decomposition — 7 rubric-graded runs, 103 of 168 criteria failed, 595 of 750 weight points lost",
                 fontsize=13.5, fontweight="bold", x=0.045, ha="left", y=0.972)
    fig.text(0.045, 0.915,
             "Per-criterion classification of the rubric judge's FAIL verdicts (runs 50107075662, 50120703522, 50120664302, 50132880475, 50132921251, 50210141168, 50224144294); weights from each task's rubric JSON.\n"
             "fire1's 35 failures are one cause: the candidate set held only FINAL_MESSAGE.md (2,181 chars), no memo — 163 of 208 points unreachable. fire2 (v3.3) fixed the contract: 0 uncaptured,\n"
             "155 points now lost to statements the memo does not make; eng1 (v3.2.2) loses 20 to two hard numbers and 23 to five absent schedule items.",
             fontsize=8.4, color=MUTED, ha="left", va="top", linespacing=1.25)

    handles = [plt.Line2D([0], [0], marker="s", color="none", markerfacecolor=CAT_COLOR[c],
                          markersize=9, label=CAT_LABEL[c].replace("\n", " ")) for c in CAT_ORDER]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=8.4, frameon=False,
               bbox_to_anchor=(0.5, 0.005))
    fig.savefig(os.path.join(OUT, "ablation_failure_decomposition.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Table 1 as an image (run_table.png) — numbers verbatim from RESULTS.md
# Kept as a figure so the writeup's prose word count does not depend on how a
# rich-text editor counts table cells.
# ---------------------------------------------------------------------------
TABLE1_HEADER = ["#", "harness", "task", "grading", "score", "criteria / weight",
                 "steps", "total tokens", "wall s"]
TABLE1_ROWS = [
    ("1", "v1 (bailian v4-pro)", "wind", "checks", "0.000", "—", "25", "—", "1328"),
    ("2", "v2 2874a57", "wind", "checks", "0.000", "—", "69", "1,452,044", "2760"),
    ("3", "v3 f48a732", "wind", "checks", "0.000", "—", "97", "2,310,751", "2956"),
    ("4", "v3.1 61108f3", "les-mesh", "rubric", "0.3049", "5/14 · 25/82", "53", "1,178,462", "1730"),
    ("5", "v3.2 fad1e3e", "footing", "rubric", "0.0968", "5/17 · 6/62", "61", "791,442", "1254"),
    ("6", "v3.2 fad1e3e", "fire-test", "rubric", "0.2163", "13/48 · 45/208", "101", "2,418,881", "3233"),
    ("7", "v3.2.2 fba8a43", "les-mesh", "rubric", "0.1463", "4/14 · 12/82", "82", "1,247,834", "2011"),
    ("8", "v3.2.2 fba8a43", "footing", "rubric", "0.2419", "9/17 · 15/62", "58", "1,122,182", "1041"),
    ("9", "v3.2.2 fba8a43", "eng-estimate", "rubric", "0.0652", "3/10 · 3/46", "160", "3,777,889", "5065"),
    ("10", "v3.3 635316c", "fire-test", "rubric", "0.2356", "26/48 · 49/208", "46", "995,663", "1415"),
    ("11", "v3.2.2 +disk fba8a43", "solar", "rubric", "0.000", "— (429 at req 4)", "4", "11,104", "252"),
    ("12", "v3.4 b22c8ed", "solar", "rubric", "0.0909", "4/22 · 7/77", "75", "1,182,701", "1590"),
    ("13", "v3.6 e18045c + guard", "footing", "rubric", "0.000", "— (guard at 21 steps)", "21", "528,425", "444"),
]
RUN_VER_COL = {"v1": GREY, "v2": AMBER, "v3": GREEN, "v3.1": AMBER, "v3.2": BLUE,
               "v3.2.2": GREEN, "v3.3": RED, "v3.4": PURPLE, "v3.6": TEAL}


def fig_run_table() -> None:
    fig = plt.figure(figsize=(16.4, 8.6))
    ax = fig.add_axes([0.012, 0.0, 0.976, 1.0])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(0.6, 96.2, "Table 1 — Dev runs of record (numbers verbatim from RESULTS.md)",
            fontsize=15.5, fontweight="bold", va="top", ha="left", color=INK)

    n_rows = len(TABLE1_ROWS) + 1
    # column x anchors (left or right aligned per column)
    cols = [
        ("#", 3.2, "right"),
        ("harness", 5.6, "left"),
        ("task", 26.5, "left"),
        ("grading", 37.6, "left"),
        ("score", 50.0, "right"),
        ("criteria / weight", 60.4, "center"),
        ("steps", 76.8, "right"),
        ("total tokens", 87.6, "right"),
        ("wall s", 95.4, "right"),
    ]
    top = 88.0
    row_h = min(6.6, 78.0 / (n_rows + 0.4))
    # header band, then header labels on top of it
    ax.add_patch(Rectangle((0.8, top - row_h / 2), 98.4, row_h, fc=INK, ec="none", zorder=2))
    for name, x, ha in cols:
        ax.text(x, top, name, fontsize=11.5, fontweight="bold", color="white",
                ha=ha, va="center", zorder=5)
    for i, row in enumerate(TABLE1_ROWS):
        y = top - row_h * (i + 1.45)
        if i % 2 == 1:
            ax.add_patch(Rectangle((0.8, y - row_h / 2), 98.4, row_h,
                                   fc="#f2f4f7", ec="none", zorder=1))
        ver = row[1].split()[0]
        col = RUN_VER_COL.get(ver, INK)
        for (name, x, ha), val in zip(cols, row):
            c = col if name == "harness" else INK
            weight = "bold" if name in ("score", "harness") else "normal"
            ax.text(x, y, val, fontsize=11.2, color=c, ha=ha, va="center",
                    fontweight=weight, zorder=4)
    ax.plot([0.8, 99.2], [top - row_h / 2, top - row_h / 2], color=INK, lw=1.6, zorder=6)

    ax.text(0.6, 5.4,
            "Runs 1–3 graded by hard checks (wind-diaphragm-shear); runs 4–13 by the weighted LLM rubric (portable_weighted_rubric_equivalent).  "
            "criteria / weight = passed/total · points/total.  Total tokens = input + output, verifier rounds included.",
            fontsize=9.6, color=MUTED, ha="left", va="center")
    ax.text(0.6, 2.2,
            "Run IDs are listed in RESULTS.md.  A further dispatch (solar3, v3.2.2) crashed on the TPM limit at request 4 (0.000), concurrent with run 10.",
            fontsize=9.6, color=MUTED, ha="left", va="center")
    fig.savefig(os.path.join(OUT, "ablation_run_table.png"), facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fig_architecture()
    fig_score_vs_cost()
    fig_failure_decomposition()
    fig_run_table()
    for f in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, f)
        print(f"{p}  {os.path.getsize(p) / 1024:.0f} KB")