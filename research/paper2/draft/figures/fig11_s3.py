#!/usr/bin/env python3
"""Empty frames. S3 has not been run, so these axes have no data."""

from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from style import FAIL, TEXT, TWO_COL, save


def panel(ax, title: str) -> None:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.add_patch(
        FancyBboxPatch(
            (0.04, 0.08),
            0.92,
            0.84,
            boxstyle="round,pad=0.02,rounding_size=0.04",
            fill=False,
            edgecolor=TEXT,
            linestyle=(0, (4, 2)),
            linewidth=0.8,
        )
    )
    ax.text(0.5, 0.62, "S3 PENDING", ha="center", va="center", color=FAIL, fontsize=11)
    ax.text(0.5, 0.38, title, ha="center", va="center", color=TEXT, fontsize=8)
    ax.axis("off")


def main() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(TWO_COL, 2.05))
    panel(axes[0], "scaling with $m$")
    panel(axes[1], "incremental value $R$")
    save(fig, "fig11_s3.pdf")


if __name__ == "__main__":
    main()
