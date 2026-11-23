#!/usr/bin/env python3
"""Real-release window. Two traced self-check counts; the cause split is absent."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt

from style import CHANGED, FAIL, HALO_E, PIN, TEXT, TWO_COL, save

SERIES = json.loads((Path(__file__).resolve().parents[1] / "data" / "series.json").read_text())


def main() -> None:
    window = SERIES["window_self_check"]
    labels = [r"self-check $|W|$", r"self-check $|W\cup H(W)|$"]
    values = [window["abs_W"], window["abs_W_union_H"]]
    # |W|: tint + hatch + navy edge (changed set). |W∪H|: navy-tint ρ_E fill.
    colors = [CHANGED, HALO_E]
    hatches = ["xx", "///"]
    fig, axes = plt.subplots(
        1,
        2,
        figsize=(TWO_COL, 2.35),
        gridspec_kw={"width_ratios": [1.15, 1]},
    )
    axes[0].bar(
        labels,
        values,
        color=colors,
        edgecolor=PIN,
        hatch=hatches,
        width=0.62,
        linewidth=0.8,
    )
    for label, value in zip(labels, values):
        axes[0].text(label, value, f"{value}", ha="center", va="bottom", fontsize=7, color=TEXT)
    axes[0].set_ylabel("Records")
    axes[0].set_ylim(0, max(values) * 1.18)
    axes[0].grid(axis="y", color=TEXT, alpha=0.15, linewidth=0.4)
    axes[0].set_axisbelow(True)
    axes[1].set_xlim(0, 1)
    axes[1].set_ylim(0, 1)
    axes[1].axis("off")
    axes[1].text(
        0.5,
        0.62,
        "Cause split and letter share\nnot in the checkout",
        ha="center",
        va="center",
        color=FAIL,
        fontsize=9,
    )
    axes[1].text(
        0.5,
        0.28,
        "No stacked causes.\nNo share of $L(E_1)$.",
        ha="center",
        va="center",
        color=TEXT,
        fontsize=8,
    )
    for ax in axes[:1]:
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
    save(fig, "fig8_window.pdf")


if __name__ == "__main__":
    main()
