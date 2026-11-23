#!/usr/bin/env python3
"""Synthetic and real incremental cells. Unexercised is not drawn as a pass."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from style import FAIL, HALO_E, TEXT, TINT, TWO_COL, save

SERIES = json.loads((Path(__file__).resolve().parents[1] / "data" / "series.json").read_text())


def pretty(release: str) -> str:
    return {
        "R^ins": r"$R^{\mathrm{ins}}$",
        "R^mod": r"$R^{\mathrm{mod}}$",
        "R^del": r"$R^{\mathrm{del}}$",
        "2026_03→2026_04": "pair",
    }[release]


def face(row: dict) -> tuple[str, str, str]:
    if row["status"] == "UNEXERCISED":
        return TINT, "...", "unexercised"
    if row["status"] == "EXERCISED":
        if row["d"] is None:
            raise SystemExit("exercised cell has no d")
        return FAIL, "xx", str(row["d"])
    if row["status"] in {"EXACT", "development-exact"}:
        word = "0" if row["status"] == "EXACT" else "exact"
        return HALO_E, "///", word
    raise SystemExit(row["status"])


def main() -> None:
    rows = SERIES["incremental"]
    families = ["synthetic", "real"]
    fig, axes = plt.subplots(1, 2, figsize=(TWO_COL, 2.55), gridspec_kw={"width_ratios": [1.35, 1]})
    for ax, family in zip(axes, families):
        subset = [row for row in rows if row["family"] == family]
        releases = []
        for row in subset:
            if row["release"] not in releases:
                releases.append(row["release"])
        workloads = []
        for row in subset:
            if row["workload"] not in workloads:
                workloads.append(row["workload"])
        cells = ["full", "control"]
        col_index = {
            (workload, cell): i
            for i, (workload, cell) in enumerate((w, c) for w in workloads for c in cells)
        }
        for r, release in enumerate(releases):
            for row in subset:
                if row["release"] != release:
                    continue
                c = col_index[(row["workload"], row["cell"])]
                color, hatch, label = face(row)
                ax.add_patch(
                    Rectangle(
                        (c, r),
                        1,
                        1,
                        facecolor=color,
                        edgecolor=TEXT,
                        hatch=hatch,
                        linewidth=0.4,
                    )
                )
                ax.text(c + 0.5, r + 0.5, label, ha="center", va="center", fontsize=7, color=TEXT)
        ax.set_xlim(0, len(col_index))
        ax.set_ylim(0, len(releases))
        ax.set_xticks([i + 0.5 for i in range(len(col_index))])
        ax.set_xticklabels(
            [f"{w}\n{cell}" for w in workloads for cell in cells],
            fontsize=7,
        )
        ax.set_yticks([i + 0.5 for i in range(len(releases))])
        ax.set_yticklabels([pretty(release) for release in releases])
        ax.tick_params(length=0)
        ax.invert_yaxis()
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title("Synthetic" if family == "synthetic" else "Real release", color=TEXT, fontsize=8)
    fig.subplots_adjust(wspace=0.55)
    save(fig, "fig9_incremental.pdf")


if __name__ == "__main__":
    main()
