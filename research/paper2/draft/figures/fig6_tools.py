#!/usr/bin/env python3
"""Cross-tool contract matrix. MMseqs2 is a refusal row."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from style import EXACT, FAIL, HALO_E, PIN, REF, TEXT, TINT, TWO_COL, save

SERIES = json.loads((Path(__file__).resolve().parents[1] / "data" / "series.json").read_text())

COLUMNS = ("pins", "halos", "rank", "verdict")
HEADERS = ("Pins", "Halos", "Ranking cap", "Verdict")
# Coral only for refusal / d>0. Halos use navy or slate, never coral.
FACE = {
    ("DIAMOND", "pins"): (PIN, "..."),
    ("DIAMOND", "halos"): (HALO_E, "///"),
    ("DIAMOND", "rank"): (FAIL, "\\\\"),
    ("DIAMOND", "verdict"): (EXACT, "///"),
    ("BLAST+", "pins"): (PIN, "..."),
    ("BLAST+", "halos"): (HALO_E, "///"),
    ("BLAST+", "rank"): (FAIL, "\\\\"),
    ("BLAST+", "verdict"): (PIN, "..."),
    ("MMseqs2", "pins"): (FAIL, "xx"),
    ("MMseqs2", "halos"): (REF, "++"),
    ("MMseqs2", "rank"): (REF, "++"),
    ("MMseqs2", "verdict"): (FAIL, "xx"),
}


def main() -> None:
    tools = SERIES["tools"]
    fig, ax = plt.subplots(figsize=(TWO_COL, 2.45))
    for c, header in enumerate(HEADERS):
        ax.text(c + 0.5, len(tools) + 0.35, header, ha="center", va="center", fontsize=8)
    for r, row in enumerate(tools):
        ax.text(-0.08, len(tools) - r - 0.5, row["tool"], ha="right", va="center", fontsize=8)
        for c, key in enumerate(COLUMNS):
            face, hatch = FACE[(row["tool"], key)]
            y = len(tools) - r - 1
            ax.add_patch(
                Rectangle((c, y), 1, 1, facecolor=TINT, edgecolor=TEXT, linewidth=0.5)
            )
            ax.add_patch(
                Rectangle(
                    (c, y),
                    0.14,
                    1,
                    facecolor=face,
                    edgecolor=TEXT,
                    hatch=hatch,
                    linewidth=0.4,
                )
            )
            ax.text(
                c + 0.57,
                y + 0.5,
                row[key],
                ha="center",
                va="center",
                fontsize=6.5,
                color=TEXT,
            )
    ax.set_xlim(0, len(COLUMNS))
    ax.set_ylim(0, len(tools) + 0.7)
    ax.axis("off")
    save(fig, "fig6_tools.pdf")


if __name__ == "__main__":
    main()
