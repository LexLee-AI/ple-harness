#!/usr/bin/env python3
"""Figure 1 (v5 draft) for the writeup: one attempt, end to end.

Updates the v3.8 `architecture_s2` drawing to the v4 harness:
  * declared model / proxy aliases are gemini-4-neon / gemini-4-neon-judge;
  * the serve container shows the v4 rubric + hard-check layer between the
    worker loop / final gate and the verifier: requirements ledger (A1..An,
    <= 16 rows) -> direct answers block atop the memo -> blind auditor (<= 2
    rounds) -> hard checks M3-M7 -> convergence mode (soft 2.5M prompt / 90 min
    deferred to after the first audit; hard caps 12M prompt / nominal $45; at
    HC_CONVERGE_MAX_ROUNDS=30 the wrap-up gates are log-only).
  * the rest of the v3.8 drawing (NVIDIA Build, runner, egress, 21,600 s strip)
    is kept with the same numbers the repo and kit check.

Usage: python3 writeup/make_architecture_v5.py
Out:   writeup/figures/architecture_v5.svg / .png
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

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
    fig, ax = plt.subplots(figsize=(16.0, 10.9))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 68)
    ax.axis("off")

    # ----------------------------------------------------------- NVIDIA Build
    rounded(ax, 2.0, 45.0, 34.0, 67.6, GREEN_L, GREEN, lw=1.9, r=1.4)
    label(ax, 3.2, 65.9, "NVIDIA Build · hosted API (free tier)", 10.4, GREEN, "bold")
    rounded(ax, 3.6, 46.8, 32.4, 64.2, "white", GREEN, lw=1.3)
    label(ax, 4.6, 62.2, "nvidia/nemotron-3.5-lightning-30b-a3b", 8.8, INK, "bold")
    label(ax, 4.6, 60.3, "integrate.api.nvidia.com/v1", 8.2, MUTED)
    label(ax, 4.6, 58.4, "OpenAI-compatible · personal key", 8.2, MUTED)
    label(ax, 4.6, 56.5, "worker and judge: same model", 8.2, MUTED)
    label(ax, 4.6, 54.4, "aliases: gemini-4-neon / gemini-4-neon-judge", 8.2, INK, "bold")
    label(ax, 4.6, 52.2, "declared gemini-4-neon is served by the", 8.0, MUTED)
    label(ax, 4.6, 50.4, "official Stage-2 server only", 8.0, MUTED)
    label(ax, 4.6, 48.2, "no Kaggle, no GPU, no local weights", 7.8, MUTED)

    # ---------------------------------------------------------------- runner
    rounded(ax, 38.0, 45.0, 98.0, 67.6, BLUE_L, BLUE, lw=1.9, r=1.4)
    label(ax, 39.2, 65.9, "GitHub Actions runner · ubuntu-latest · Docker 29.4.2",
          10.6, BLUE, "bold")
    rounded(ax, 39.6, 51.4, 66.0, 63.8, "white", BLUE, lw=1.3)
    label(ax, 40.6, 61.9, "in-job LiteLLM proxy", 9.8, INK, "bold")
    label(ax, 40.6, 59.9, "0.0.0.0:4000 · MODEL_PROXY_KEY", 8.0, MUTED)
    label(ax, 40.6, 58.1, "aliases: gemini-4-neon / gemini-4-neon-judge", 8.0, MUTED)
    label(ax, 40.6, 56.3, "both → nvidia/nemotron-3.5-lightning-30b-a3b", 7.2, MUTED)
    label(ax, 40.6, 54.5, "declared model_api = google-cloud/gemini-4-neon", 7.6, INK)
    label(ax, 40.6, 52.7, "one hosted model answers worker and judge", 8.0, MUTED)
    rounded(ax, 39.6, 46.2, 65.6, 50.4, AMBER_L, AMBER, lw=1.3, r=0.8)
    label(ax, 40.6, 49.0, "egress allowlist: one exception, nothing else", 8.2, AMBER, "bold")
    label(ax, 40.6, 47.5, "allow [] · exceptions [host.docker.internal:4000]", 7.6, INK)
    label(ax, 67.8, 58.0,
          "why a proxy: the kit container and the\n"
          "grader's judge must reach one allowlisted\n"
          "port, not the open internet",
          8.4, MUTED, va="center")
    arrow(ax, (39.2, 55.2), (33.0, 52.0), GREEN, lw=2.0, rad=0.12)
    label(ax, 36.0, 50.8, "https + key", 7.2, GREEN, ha="center")

    # ------------------------------------------------------------- container
    rounded(ax, 38.0, 13.8, 98.0, 41.4, GREY_L, GREY, lw=1.9, r=1.4)
    label(ax, 39.2, 39.8, "serve container · /opt/harness read-only · binds 0.0.0.0:$PORT "
                          "within 120 s", 10.2, INK, "bold")

    # top row: worker loop, final gate, verifier (as in v3.8)
    rounded(ax, 39.6, 28.8, 62.0, 38.6, "white", BLUE, lw=1.3)
    label(ax, 40.6, 37.0, "worker loop", 9.6, INK, "bold")
    for i, s in enumerate(("ReAct: bash · read_file · write_file",
                           "edit_file · MCP tools",
                           "nudge at rounds 8/20/40/80",
                           "bit ledger + collapse guard",
                           "finish() → v4 layer below")):
        label(ax, 40.6, 35.3 - i * 1.42, s, 7.4, MUTED)

    rounded(ax, 64.4, 28.8, 78.2, 38.6, "white", AMBER, lw=1.3)
    label(ax, 65.3, 37.0, "final gate", 9.6, INK, "bold")
    for i, s in enumerate(("parses paths", "exists / non-empty", "zip opens", "reject ≤ 2×")):
        label(ax, 65.3, 35.1 - i * 1.75, s, 7.6, MUTED)

    rounded(ax, 80.6, 28.8, 96.4, 38.6, "white", PURPLE, lw=1.3)
    label(ax, 81.5, 37.0, "verifier (read-only)", 9.6, INK, "bold")
    for i, s in enumerate(("≤24 steps · 600 s", "wrap-up at budget−4",
                           "PASS must be recomputed", "FAIL: ≤8 defects × 2 rounds")):
        label(ax, 81.5, 35.1 - i * 1.75, s, 7.6, MUTED)

    arrow(ax, (78.4, 33.7), (80.4, 33.7), AMBER)
    arrow(ax, (88.5, 38.8), (88.5, 44.8), PURPLE, lw=1.9)
    label(ax, 96.0, 43.2, "judge via bridge gateway", 7.8, PURPLE, ha="right")

    arrow(ax, (68.0, 52.8), (68.0, 44.6), BLUE, lw=2.0, style="<|-|>")
    label(ax, 68.6, 48.8, "dev proxy endpoint", 8.6, BLUE, "bold")
    label(ax, 68.6, 46.8,
          "(Stage 2 injects the official MODEL_BASE_URL instead)", 7.2, MUTED)

    # ---- v4 rubric + hard-check layer (new in v5) ---------------------------
    rounded(ax, 39.6, 15.2, 96.4, 27.4, PURPLE_L, PURPLE, lw=1.5, r=1.0)
    label(ax, 40.8, 25.9,
          "v4 rubric layer · when the worker tries to finish, before the verifier",
          8.6, PURPLE, "bold")
    cards = [
        (40.4, 53.6, "1 · requirements ledger", [
            "LLM extracts A1..An (≤16)",
            "each row has a verbatim quote",
            "shown in state line every turn",
        ]),
        (54.4, 67.6, "2 · direct answers + audit", [
            "answer block A1..An atop memo",
            "blind auditor ≤2 rounds",
            "patches each quoted gap",
        ]),
        (68.4, 82.0, "3 · hard checks M3–M7", [
            "M6 contract · M4 register precision",
            "M5 truth grid · M3 conflict",
            "M7 budget; defects bounce ≤2×",
        ]),
        (82.8, 95.6, "4 · convergence mode", [
            "soft 2.5M prompt deferred",
            "hard caps 12M prompt / $45*",
            "cap 30 → log-only wrap-up",
        ]),
    ]
    for x0, x1, title, lines in cards:
        rounded(ax, x0, 16.0, x1, 24.6, "white", PURPLE, lw=1.1, r=0.6)
        label(ax, x0 + 0.8, 23.2, title, 7.7, PURPLE, "bold")
        for i, s in enumerate(lines):
            label(ax, x0 + 0.8, 21.4 - i * 1.75, s, 6.7, MUTED)

    arrow(ax, (50.8, 28.8), (50.8, 27.4), BLUE, lw=1.5)
    arrow(ax, (71.3, 27.4), (71.3, 28.8), AMBER, lw=1.5)

    # ----------------------------------------------------------------- budget
    label(ax, 2.0, 11.0, "One attempt = 21,600 s  (schematic, not to scale)", 9.4, INK, "bold")
    segs = [
        (2.0, 20.0, BLUE_L, BLUE, "first complete draft", "no fixed target"),
        (22.3, 52.0, BLUE_L, BLUE, "worker improves in place", "remaining time"),
        (54.3, 68.0, PURPLE_L, PURPLE, "verifier round 1", "≤ 600 s"),
        (70.3, 84.0, PURPLE_L, PURPLE, "verifier round 2", "≤ 600 s"),
        (86.3, 98.0, GREY_L, GREY, "finish", "180 s"),
    ]
    for x0, x1, fc, ec, t1, t2 in segs:
        rounded(ax, x0, 5.2, x1, 10.2, fc, ec, lw=1.4, r=0.8)
        label(ax, (x0 + x1) / 2, 8.4, t1, 8.2, INK, "bold", ha="center")
        label(ax, (x0 + x1) / 2, 6.6, t2, 7.8, MUTED, ha="center")
    label(ax, 2.0, 3.4,
          "Every model call is clipped to deadline − reserve; a verifier round starts only with ≥600 s left.  "
          "v4 layer is off when LEDGER_ENABLED=0 or AUDIT_ROUNDS=0 (v3.8).",
          8.0, MUTED)
    label(ax, 2.0, 1.9,
          "*cost is a nominal ledger at $3/$15 per M tokens (zero real spend: public GitHub Actions, free NVIDIA key, no paid API).",
          8.0, MUTED)

    fig.savefig(os.path.join(OUT, "architecture_v5.svg"), facecolor="white",
                bbox_inches="tight", pad_inches=0.12)
    fig.savefig(os.path.join(OUT, "architecture_v5.png"), facecolor="white", dpi=240,
                bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print("wrote", os.path.join(OUT, "architecture_v5.svg"), "and .png")


if __name__ == "__main__":
    main()