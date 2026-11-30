#!/usr/bin/env python3
"""Two reference layouts for the VHUA hit. Recorded layouts, not a new search.

Job 14455793 missed WP_000107384.1 x VHUA_METVO because the driver searched
{VHTJ, VHUA}. The development stock prints that line on {METJA, VHUA} and
prints nothing on {VHTJ, VHUA} (incremental.tex, the throwaway theta_nr search).
"""

from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from style import FAIL, HALO_E, HALO_Q, PIN, TEXT, TINT, TWO_COL, save

QUERY = "WP_000107384.1"
SUBJECT = "VHUA_METVO"


def record(ax, x: float, y: float, label: str, face: str) -> None:
    box = FancyBboxPatch(
        (x, y),
        1.35,
        0.42,
        boxstyle="round,pad=0.02,rounding_size=0.04",
        facecolor=face,
        edgecolor=PIN,
        linewidth=0.8,
    )
    ax.add_patch(box)
    ax.text(x + 0.675, y + 0.21, label, ha="center", va="center", color=TEXT, fontsize=8)


def layout(ax, title: str, left: str, left_face: str, verdict: str, verdict_color: str) -> None:
    ax.set_xlim(0, 4.2)
    ax.set_ylim(0, 2.15)
    ax.set_title(title, color=TEXT, fontsize=9, pad=2)
    record(ax, 0.25, 1.15, left, left_face)
    record(ax, 1.85, 1.15, "VHUA", TINT)
    ax.annotate(
        "",
        xy=(1.85, 1.36),
        xytext=(1.60, 1.36),
        arrowprops={"arrowstyle": "-", "color": PIN, "lw": 0.8},
    )
    ax.text(2.05, 0.72, f"{QUERY}", ha="left", va="center", color=TEXT, fontsize=7)
    ax.text(2.05, 0.48, rf"$\times$ {SUBJECT}", ha="left", va="center", color=TEXT, fontsize=7)
    ax.text(0.25, 0.55, verdict, ha="left", va="center", color=verdict_color, fontsize=8)
    ax.axis("off")


def main() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(TWO_COL, 2.15))
    layout(axes[0], "neighbor METJA", "METJA", HALO_E, "hit printed", PIN)
    layout(axes[1], "neighbor VHTJ", "VHTJ", HALO_Q, "hit absent", FAIL)
    save(fig, "fig1_example.pdf")


if __name__ == "__main__":
    main()
