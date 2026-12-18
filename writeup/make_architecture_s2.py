#!/usr/bin/env python3
"""Figure 1 for the Stage-2 writeup: one attempt, end to end.

Draws the NVIDIA Build hosted model, the in-job LiteLLM proxy, the serve container the
grader owns, the three harness mechanisms, and the budget strip. Numbers are the
ones the repo and the kit check actually use: Docker 29.4.2, host.docker.internal
:4000, 120 s to bind, 21,600 s task, 600 s verifier round, 180 s finish margin,
1,440 s first-draft target.

Usage: python3 writeup/make_architecture_s2.py
Out:   writeup/figures/architecture_s2.svg / .png
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "figures")
os.makedirs(OUT, exist_ok=True)

INK = "#1b2430"
MUTED = "#5b6775"
BLUE, BLUE_L = "#2f6db3", "#e8f0fa"
GREEN, GREEN_L = "#2e8b57", "#e7f4ec"
AMBER, AMBER_L = "#c77c1a", "#fbf1e0"
PURPLE, PURPLE_L = "#6b4fa3", "#efeaf8"
GREY, GREY_L = "#7a8494", "#f1f3f6"
RED, RED_L = "#b8453a", "#f9e9e6"

plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})


def rounded(ax, x0, y0, x1, y1, fc, ec, lw=1.6, r=1.0, z=2):
    ax.add_patch(
        FancyBboxPatch(
            (x0, y0), x1 - x0, y1 - y0,
            boxstyle=f"round,pad=0,rounding_size={r}",
            fc=fc, ec=ec, lw=lw, zorder=z,
        )
    )


def label(ax, x, y, text, size=9.0, color=INK, weight="normal", ha="left", va="center", z=5):
    ax.text(x, y, text, fontsize=size, color=color, fontweight=weight,
            ha=ha, va=va, zorder=z)


def arrow(ax, p0, p1, color=MUTED, style="-|>", lw=1.7, rad=0.0, ls="-"):
    ax.add_patch(
        FancyArrowPatch(
            p0, p1, arrowstyle=style, mutation_scale=14, lw=lw, color=color,
            connectionstyle=f"arc3,rad={rad}", linestyle=ls, zorder=6,
            shrinkA=2, shrinkB=2,
        )
    )


def main() -> None:
    fig, ax = plt.subplots(figsize=(16.0, 9.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")

    # ----------------------------------------------------------- NVIDIA Build
    rounded(ax, 2.0, 36.0, 34.0, 58.6, GREEN_L, GREEN, lw=1.9, r=1.4)
    label(ax, 3.2, 56.9, "NVIDIA Build · hosted API (free tier)", 10.4, GREEN, "bold")
    rounded(ax, 3.6, 37.8, 32.4, 55.2, "white", GREEN, lw=1.3)
    label(ax, 4.6, 52.9, "nvidia/nemotron-3.5-lightning-30b-a3b", 8.8, INK, "bold")
    label(ax, 4.6, 50.9, "integrate.api.nvidia.com/v1", 8.2, MUTED)
    label(ax, 4.6, 48.9, "OpenAI-compatible · personal key", 8.2, MUTED)
    label(ax, 4.6, 46.9, "worker and judge: same model", 8.2, MUTED)
    label(ax, 4.6, 44.9, "one hosted model answers both aliases;", 8.0, MUTED)
    label(ax, 4.6, 43.1, "the declared gemma-4-26b is served", 8.0, MUTED)
    label(ax, 4.6, 41.3, "by the official Stage-2 server only", 8.0, MUTED)
    label(ax, 4.6, 39.2, "no Kaggle, no GPU, no local weights", 7.8, MUTED)

    # ---------------------------------------------------------------- runner
    rounded(ax, 38.0, 36.0, 98.0, 58.6, BLUE_L, BLUE, lw=1.9, r=1.4)
    label(ax, 39.2, 56.9, "GitHub Actions runner · ubuntu-latest · Docker 29.4.2",
          10.6, BLUE, "bold")
    rounded(ax, 39.6, 44.6, 66.0, 54.6, "white", BLUE, lw=1.3)
    label(ax, 40.6, 52.7, "in-job LiteLLM proxy", 9.8, INK, "bold")
    label(ax, 40.6, 50.6, "0.0.0.0:4000 · MODEL_PROXY_KEY", 8.2, MUTED)
    label(ax, 40.6, 48.6, "aliases: gemma-4-26b / …-judge", 8.2, MUTED)
    label(ax, 40.6, 46.6, "both → nvidia/nemotron-3.5-lightning-30b-a3b", 7.4, MUTED)
    rounded(ax, 39.6, 37.0, 65.6, 43.6, AMBER_L, AMBER, lw=1.3, r=0.8)
    label(ax, 40.6, 42.2, "egress allowlist: one exception, nothing else", 8.4, AMBER, "bold")
    label(ax, 40.6, 40.4, "allow [] · exceptions [host.docker.internal:4000]", 7.6, INK)
    label(ax, 40.6, 38.6, "25 allowed / 25 closed, 0 blocked (run 50279656136)", 7.4, MUTED)
    label(ax, 67.4, 50.4,
          "why a proxy: the kit container and the\n"
          "grader's judge must reach one allowlisted\n"
          "port, not the open internet",
          8.4, MUTED, va="center")
    arrow(ax, (33.0, 45.0), (39.2, 47.4), GREEN, lw=2.0, rad=-0.12)
    label(ax, 36.3, 43.9, "https + key", 7.2, GREEN, ha="center")

    # ------------------------------------------------------------- container
    rounded(ax, 38.0, 12.2, 98.0, 33.4, GREY_L, GREY, lw=1.9, r=1.4)
    label(ax, 39.2, 31.8, "serve container · /opt/harness read-only · binds 0.0.0.0:$PORT "
                          "within 120 s", 10.2, INK, "bold")

    rounded(ax, 39.6, 17.4, 62.0, 29.8, "white", BLUE, lw=1.3)
    label(ax, 40.6, 27.9, "worker loop", 9.6, INK, "bold")
    for i, s in enumerate(("ReAct: bash · read_file · write_file",
                           "edit_file · MCP tools",
                           "nudge at rounds 8/20/40/80",
                           "bit ledger + collapse guard")):
        label(ax, 40.6, 26.0 - i * 1.85, s, 7.9, MUTED)

    rounded(ax, 64.4, 17.4, 78.2, 29.8, "white", AMBER, lw=1.3)
    label(ax, 65.3, 27.9, "final gate", 9.6, INK, "bold")
    for i, s in enumerate(("parses paths", "exists / non-empty", "zip opens", "reject ≤ 2×")):
        label(ax, 65.3, 26.0 - i * 1.9, s, 7.8, MUTED)

    rounded(ax, 80.6, 17.4, 96.4, 29.8, "white", PURPLE, lw=1.3)
    label(ax, 81.5, 27.9, "verifier (read-only)", 9.6, INK, "bold")
    for i, s in enumerate(("≤24 steps · 600 s", "wrap-up at budget−4",
                           "PASS needs recomputed", "FAIL ≤ 8 defects × 2")):
        label(ax, 81.5, 26.0 - i * 1.9, s, 7.8, MUTED)

    arrow(ax, (62.2, 23.6), (64.2, 23.6), AMBER)
    arrow(ax, (78.4, 23.6), (80.4, 23.6), PURPLE)
    arrow(ax, (88.5, 29.9), (88.5, 35.8), PURPLE, lw=1.9)
    label(ax, 96.0, 31.0, "judge via bridge gateway", 7.8, PURPLE, ha="right")
    arrow(ax, (58.0, 17.2), (44.0, 15.2), BLUE, lw=1.6, ls="--", style="-")
    label(ax, 45.0, 14.4, "done → candidate files the grader reads", 7.8, BLUE)

    arrow(ax, (68.0, 44.4), (68.0, 33.6), BLUE, lw=2.0, style="<|-|>")
    label(ax, 68.6, 39.6, "host.docker.internal:4000", 8.6, BLUE, "bold")
    label(ax, 68.6, 37.6, "(MODEL_BASE_URL in Stage 2 · both directions)", 7.8, MUTED)

    # ----------------------------------------------------------------- budget
    label(ax, 2.0, 8.9, "One attempt = 21,600 s  (schematic, not to scale)", 9.4, INK, "bold")
    segs = [
        (2.0, 20.0, BLUE_L, BLUE, "first complete draft", "target 1,440 s"),
        (22.3, 52.0, BLUE_L, BLUE, "worker improves in place", "remaining time"),
        (54.3, 68.0, PURPLE_L, PURPLE, "verifier round 1", "≤ 600 s"),
        (70.3, 84.0, PURPLE_L, PURPLE, "verifier round 2", "≤ 600 s"),
        (86.3, 98.0, GREY_L, GREY, "finish", "180 s"),
    ]
    for x0, x1, fc, ec, t1, t2 in segs:
        rounded(ax, x0, 3.0, x1, 8.0, fc, ec, lw=1.4, r=0.8)
        label(ax, (x0 + x1) / 2, 6.2, t1, 8.2, INK, "bold", ha="center")
        label(ax, (x0 + x1) / 2, 4.4, t2, 7.8, MUTED, ha="center")
    label(ax, 2.0, 1.2,
          "Every model call is clipped to deadline − reserve; a verifier round starts only with ≥600 s left.",
          8.2, MUTED)

    fig.savefig(os.path.join(OUT, "architecture_s2.svg"), facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    fig.savefig(os.path.join(OUT, "architecture_s2.png"), facecolor="white", dpi=200,
                bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print("wrote", os.path.join(OUT, "architecture_s2.svg"), "and .png")


if __name__ == "__main__":
    main()