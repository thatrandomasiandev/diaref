#!/usr/bin/env python3
"""Controls and ablation. Zero is a marker on the axis, not a fake bar height."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt

from style import FAIL, HALO_E, PIN, TEXT, TWO_COL, save

SERIES = json.loads((Path(__file__).resolve().parents[1] / "data" / "series.json").read_text())


def main() -> None:
    bars = SERIES["bars"]
    fig, ax = plt.subplots(figsize=(TWO_COL, 2.7))
    labels = [bar["label"] for bar in bars]
    y = list(range(len(bars)))
    for i, bar in enumerate(bars):
        color = HALO_E if bar["kind"] == "exact" else FAIL
        edge = PIN if bar["kind"] == "exact" else TEXT
        if bar["d"] == 0:
            ax.scatter(
                [0],
                [i],
                s=46,
                marker="s",
                facecolor=color,
                edgecolor=edge,
                hatch=bar["hatch"],
                linewidth=0.6,
                zorder=3,
            )
        else:
            ax.barh(
                i,
                bar["d"],
                color=color,
                edgecolor=edge,
                hatch=bar["hatch"],
                height=0.62,
                linewidth=0.4,
                zorder=2,
            )
        ax.text(
            bar["d"],
            i,
            f"  {bar['d']}",
            va="center",
            ha="left",
            color=TEXT,
            fontsize=7,
        )
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Distance $d$ (symlog)")
    ax.set_xscale("symlog", linthresh=1)
    ax.set_xlim(left=-0.2)
    ax.grid(axis="x", color=TEXT, alpha=0.15, linewidth=0.4)
    ax.set_axisbelow(True)
    ax.invert_yaxis()
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    save(fig, "fig5_controls.pdf")


if __name__ == "__main__":
    main()
