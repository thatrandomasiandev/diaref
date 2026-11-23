#!/usr/bin/env python3
"""Real-release window W(E0,E1) on Swiss-Prot 2026_03 -> 2026_04, by cause and by letter share.

Reads data/W_BREAKDOWN.json (maintained selection rerun on job 14458824's inputs)
and data/real_release_RESULT.json (job 14458824). No timing is plotted.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt

from style import CHANGED, HALO_E, HALO_Q, PIN, TEXT, TWO_COL, save

DATA = Path(__file__).resolve().parents[1] / "data"


def main() -> None:
    brk = json.loads((DATA / "W_BREAKDOWN.json").read_text())
    real = json.loads((DATA / "real_release_RESULT.json").read_text())
    causes = brk["causes"]
    total = brk["abs_W"]
    assert sum(causes.values()) == total == real["W"]["abs_W"]
    meas = real["workloads"]["TE"]["measurements"]
    share = meas["W_union_H_fraction_of_L"]

    # Edited records first (Δ), then the window-only records (n_rec).
    segs = [
        ("sequence changed", causes["sequence_changed"], PIN, ""),
        ("header only", causes["header_only"], HALO_Q, ""),
        ("renamed token", causes["added_renamed_token"], HALO_E, ""),
        ("new accession", causes["added_new_accession"], PIN, "...."),
        ("window only", causes["window_only"], CHANGED, "///"),
    ]

    fig, (ax, ax2) = plt.subplots(
        2, 1, figsize=(TWO_COL, 2.1), gridspec_kw={"height_ratios": [2.2, 0.8], "hspace": 0.15}
    )
    box = {"boxstyle": "round,pad=0.15", "facecolor": "white", "edgecolor": "none"}
    left = 0
    for name, value, color, hatch in segs:
        ax.barh(0, value, left=left, color=color, edgecolor=PIN, hatch=hatch, linewidth=0.7, height=0.9)
        mid = left + value / 2
        label = f"{name}\n{value:,}"
        if value / total > 0.09:
            dark = color in (PIN, HALO_Q)
            ax.text(mid, 0, label, ha="center", va="center", fontsize=7.5, linespacing=1.1,
                    color="white" if dark else TEXT, bbox=None if dark or color == HALO_E else box)
        else:
            ax.annotate(label, xy=(mid, 0.45), xytext=(max(mid, 0.03 * total), 1.05),
                        ha="left" if mid < 0.03 * total else "center", va="bottom",
                        fontsize=7, linespacing=1.1, color=TEXT,
                        arrowprops={"arrowstyle": "-", "color": TEXT, "lw": 0.5})
        left += value
    delta = brk["abs_delta"]
    for a, b, text in (
        (0, delta, rf"edited records $\Delta$: {delta:,}"),
        (delta, total, f"unchanged, but a neighbor in the window changed: "
                       f"{causes['window_only']:,} ({100 * causes['window_only'] / total:.1f}%)"),
    ):
        ax.annotate("", xy=(a, -0.7), xytext=(b, -0.7),
                    arrowprops={"arrowstyle": "<->", "color": TEXT, "lw": 0.6, "shrinkA": 0, "shrinkB": 0})
        ax.text((a + b) / 2, -0.82, text, ha="center", va="top", fontsize=7.5)
    ax.text(0, 1.75, f"|W| = {total:,} records selected by the window rule", ha="left", va="bottom",
            fontsize=8.5, color=TEXT)
    ax.set_xlim(0, total)
    ax.set_ylim(-1.35, 2.1)
    ax.axis("off")

    ax2.barh(0, 1.0, color="white", edgecolor=PIN, linewidth=0.7, height=0.7)
    ax2.barh(0, share, color=HALO_E, edgecolor=PIN, hatch="///", linewidth=0.7, height=0.7)
    ax2.text(share + 0.012, 0,
             rf"searched with its halo, $W\cup H_{{\rho_E}}(W)$: {meas['W_union_H_letters']:,} letters"
             rf" = {100 * share:.2f}% of $L(E_1)$ = {real['pair']['new']['L']:,}",
             ha="left", va="center", fontsize=7.5)
    ax2.set_xlim(0, 1)
    ax2.set_ylim(-0.6, 0.6)
    ax2.axis("off")
    save(fig, "fig8_window.pdf")


if __name__ == "__main__":
    main()
