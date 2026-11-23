"""Shared figure style. Eight Okabe–Ito colors, Libertine via pgf, fixed widths."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("pgf")
import matplotlib.pyplot as plt

DRAFT = Path(__file__).resolve().parents[1]
FIGDIR = Path(__file__).resolve().parent

# One meaning per color, everywhere.
PIN = "#0072B2"
HALO_E = "#E69F00"
HALO_Q = "#CC79A7"
EXACT = "#009E73"
FAIL = "#D55E00"
REF = "#56B4E9"
CHANGED = "#F0E442"
TEXT = "#222222"

ONE_COL = 3.33
TWO_COL = 7.0

plt.rcParams.update(
    {
        "pgf.texsystem": "pdflatex",
        "pgf.rcfonts": False,
        "font.family": "serif",
        "font.size": 8,
        "axes.labelsize": 8,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "axes.linewidth": 0.6,
        "axes.unicode_minus": False,
        "text.color": TEXT,
        "axes.labelcolor": TEXT,
        "axes.edgecolor": TEXT,
        "xtick.color": TEXT,
        "ytick.color": TEXT,
        "pgf.preamble": "\n".join(
            [
                r"\usepackage[T1]{fontenc}",
                r"\usepackage{libertine}",
                r"\usepackage{amsmath,amssymb}",
            ]
        ),
    }
)


def save(fig: plt.Figure, name: str) -> Path:
    path = FIGDIR / name
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    return path
