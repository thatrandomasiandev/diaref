"""Shared figure style. Halo Replay palette, Libertine, fixed widths."""

from __future__ import annotations

from pathlib import Path

import matplotlib

# PDF backend: same palette and Libertine embedding without PGF hatch blow-ups.
matplotlib.use("pdf")
import matplotlib.pyplot as plt
from matplotlib import font_manager

DRAFT = Path(__file__).resolve().parents[1]
FIGDIR = Path(__file__).resolve().parent

# Paper-wide meanings. Coral is never a halo.
PIN = "#1E3A5F"  # HaloNavy: pins, system path
EXACT = "#1E3A5F"  # HaloNavy: exact / pass
HALO_E = "#A5B0BF"  # ~40% navy tint: reference halo ρ_E
HALO_Q = "#4A5568"  # HaloSlate: query halo ρ_Q
FAIL = "#C84B31"  # HaloCoral: failure, refusal, d>0 only
REF = "#4A5568"  # HaloSlate: secondary / unexercised annotations
CHANGED = "#F4F6F9"  # HaloTint: Δ / W fills (pair with navy edge + hatch)
TINT = "#F4F6F9"
TEXT = "#1E3A5F"

ONE_COL = 3.33
TWO_COL = 7.0

_LIBERTINE_CANDIDATES = (
    Path("/usr/local/texlive/2026basic/texmf-dist/fonts/opentype/public/libertine"),
    Path(__file__).resolve().parent / "fonts",
)
_LIBERTINE = next((p for p in _LIBERTINE_CANDIDATES if p.is_dir()), _LIBERTINE_CANDIDATES[0])
for _name in (
    "LinLibertine_R.otf",
    "LinLibertine_RI.otf",
    "LinLibertine_RB.otf",
    "LinLibertine_RBI.otf",
):
    _path = _LIBERTINE / _name
    if _path.is_file():
        font_manager.fontManager.addfont(str(_path))

plt.rcParams.update(
    {
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": "Linux Libertine O",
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
    }
)


def save(fig: plt.Figure, name: str) -> Path:
    path = FIGDIR / name
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    return path
