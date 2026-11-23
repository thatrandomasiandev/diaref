#!/usr/bin/env python3
"""Exactness grid: every registered shard cell is byte-identical."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from style import HALO_E, PIN, TEXT, TWO_COL, save

SERIES = json.loads((Path(__file__).resolve().parents[1] / "data" / "series.json").read_text())


def main() -> None:
    cells = SERIES["grid"]
    if len(cells) != 36 or any(cell["d"] != 0 or not cell["exact"] for cell in cells):
        raise SystemExit("grid series is not 36 exact cells")
    workloads = ["W1", "T_E", "T_Q"]
    layouts = ["natural", "targeted"]
    ks = [2, 4, 8]
    gs = [1, 4]
    rows = [(w, layout) for w in workloads for layout in layouts]
    cols = [(k, g) for k in ks for g in gs]
    fig, ax = plt.subplots(figsize=(TWO_COL, 2.55))
    for r, (w, layout) in enumerate(rows):
        for c, (k, g) in enumerate(cols):
            match = [
                cell
                for cell in cells
                if cell["workload"] == w
                and cell["layout"] == layout
                and cell["k"] == k
                and cell["g"] == g
            ]
            if len(match) != 1:
                raise SystemExit(f"missing cell {w} {layout} {k} {g}")
            ax.add_patch(
                Rectangle(
                    (c, r),
                    1,
                    1,
                    facecolor=HALO_E,
                    edgecolor=PIN,
                    hatch="///",
                    linewidth=0.4,
                )
            )
            ax.text(c + 0.5, r + 0.5, "0", ha="center", va="center", color=TEXT, fontsize=7)
    ax.set_xlim(0, len(cols))
    ax.set_ylim(0, len(rows))
    ax.set_aspect("equal")
    ax.set_xticks([i + 0.5 for i in range(len(cols))])
    ax.set_xticklabels([f"$k={k}$, $g={g}$" for k, g in cols])
    ax.set_yticks([i + 0.5 for i in range(len(rows))])
    ax.set_yticklabels([f"{w}, {layout}" for w, layout in rows])
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.invert_yaxis()
    ax.set_xlabel("Shard count and query groups")
    ax.set_ylabel("Workload and cut layout")
    save(fig, "fig4_grid.pdf")


if __name__ == "__main__":
    main()
