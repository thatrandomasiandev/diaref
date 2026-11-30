#!/usr/bin/env python3
"""Measured S3 distances and CPU-hours. Values are parsed from the records."""

from __future__ import annotations

import os
import re
import subprocess
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib.pyplot as plt

from style import EXACT, FAIL, HALO_E, HALO_Q, PIN, TEXT, TINT, TWO_COL, save

RECORDS = {
    "q4": "research/phase2/S3_Q4_RESULT.md",
    "raw": "research/phase2/S3_RESULTS_RAW.md",
    "q7": "research/phase2/S3_V3_SUBMITTED.md",
}


def repo_root():
    for parent in Path(__file__).resolve().parents:
        git = parent / ".git"
        if git.is_dir() or git.is_file():
            return parent
    return None


def load(rel: str) -> str:
    root = repo_root()
    if root is not None:
        try:
            return subprocess.check_output(
                ["git", "show", f"s3-results:{rel}"],
                cwd=root,
                text=True,
            )
        except subprocess.CalledProcessError:
            pass
    record_dir = os.environ.get("S3_RECORD_DIR")
    if not record_dir:
        raise SystemExit(f"cannot read {rel}")
    return (Path(record_dir) / Path(rel).name).read_text()


def must(pattern: str, text: str, label: str) -> str:
    match = re.search(pattern, text)
    if match is None:
        raise SystemExit(f"record field missing: {label}")
    return match.group(1)


def q3_distance(text: str) -> int:
    marker = '"cell": "Q3"'
    start = text.find(marker)
    if start < 0:
        raise SystemExit("Q3 cell missing")
    block = text[start : start + 500]
    return int(must(r'"d":\s*(\d+)', block, "Q3.d"))


def measured() -> dict[str, float]:
    q4 = load(RECORDS["q4"])
    raw = load(RECORDS["raw"])
    q7 = load(RECORDS["q7"])
    d_q4 = int(must(r"\| `d` in `d_vs_stock_zero` \| measured \| (\d+) \|", q4, "Q4.d"))
    numerator = float(must(r"\| numerator CPU-h, phase 2 \| measured \| ([0-9.]+) \|", q4, "numerator"))
    denominator = float(
        must(r"\| denominator CPU-h, phases 3.7 excluding `verify_\*` \| measured \| ([0-9.]+) \|", q4, "denominator")
    )
    discovery = float(must(r"discovery ([0-9.]+), replay", q4, "discovery"))
    replay = float(must(r"replay ([0-9.]+), bookkeeping", q4, "replay"))
    bookkeeping = float(must(r"bookkeeping ([0-9.]+), halo", q4, "bookkeeping"))
    halo = float(must(r"halo ([0-9.]+)\.", q4, "halo"))
    parts = discovery + replay + halo + bookkeeping
    if abs(parts - denominator) > 1e-9:
        raise SystemExit(f"split {parts} does not equal denominator {denominator}")
    ratio = float(must(r"\| `R_m_measured_cpu` \|[^|]*\| ([0-9.]+) \|", q4, "R"))
    if abs(ratio - numerator / denominator) > 1e-12:
        raise SystemExit("recorded ratio disagrees with the CPU-hour quotient")
    d_q7 = int(must(r"d_full=(\d+)", q7, "d_full"))
    d_splice = int(must(r"splice_d=(\d+)", q7, "splice_d"))
    d_q3 = q3_distance(raw)
    return {
        "d_q4": d_q4,
        "d_q3": d_q3,
        "d_q7": d_q7,
        "d_splice": d_splice,
        "numerator": numerator,
        "denominator": denominator,
        "discovery": discovery,
        "replay": replay,
        "halo": halo,
        "bookkeeping": bookkeeping,
    }


def round_sig(text: str, k: int) -> str:
    """Same significant-figure rule as figures/extract.py."""
    value = Decimal(text)
    quantum = Decimal(f"1e{value.adjusted() - (k - 1)}")
    shown = format(value.quantize(quantum, rounding=ROUND_HALF_UP), "f")
    if "." in shown:
        shown = shown.rstrip("0").rstrip(".")
    return shown


def annotate(ax, x: float, y: float, text: str) -> None:
    ax.text(x, y, text, ha="center", va="bottom", color=TEXT, fontsize=7)


def main() -> None:
    row = measured()
    fig, axes = plt.subplots(1, 2, figsize=(TWO_COL, 2.35))

    distances = [row["d_q4"], row["d_q3"], row["d_q7"], row["d_splice"]]
    labels = ["Q1/Q4", "Q3", "Q7 full", "splice"]
    colors = [EXACT, EXACT, EXACT, FAIL]
    left = axes[0]
    left.bar(labels, distances, color=colors, width=0.62, edgecolor=TEXT, linewidth=0.4)
    for x, value in enumerate(distances):
        annotate(left, x, value + 1.5, str(int(value)))
    left.set_ylabel("distance $d$")
    left.set_ylim(0, max(distances) * 1.18)
    left.spines["top"].set_visible(False)
    left.spines["right"].set_visible(False)

    right = axes[1]
    right.bar(
        ["stock"],
        [row["numerator"]],
        color=TINT,
        edgecolor=PIN,
        hatch="///",
        linewidth=0.6,
        width=0.55,
    )
    stack = [
        ("discovery", row["discovery"], PIN),
        ("replay", row["replay"], HALO_Q),
        ("halo", row["halo"], HALO_E),
        ("bookkeeping", row["bookkeeping"], TINT),
    ]
    bottom = 0.0
    for name, height, color in stack:
        right.bar(
            ["update"],
            [height],
            bottom=bottom,
            color=color,
            edgecolor=TEXT,
            linewidth=0.4,
            width=0.55,
            label=name,
        )
        bottom += height
    budget = row["numerator"] / 1.5
    if round_sig(str(Decimal(str(row["numerator"])) / Decimal("1.5")), 3) != "0.431":
        raise SystemExit("update budget does not round to the display macro 0.431")
    right.plot(
        [1 - 0.36, 1 + 0.36],
        [budget, budget],
        color=FAIL,
        linewidth=0.8,
        linestyle=(0, (3, 2)),
    )
    right.text(
        1.42,
        budget,
        "update budget\nfor $R=1.5$",
        color=FAIL,
        fontsize=6.5,
        va="center",
        ha="left",
    )
    right.set_ylabel("CPU-hours")
    right.set_xlim(-0.55, 2.25)
    right.set_ylim(0, row["denominator"] * 1.28)
    right.legend(frameon=False, fontsize=6, loc="upper left")
    right.spines["top"].set_visible(False)
    right.spines["right"].set_visible(False)

    save(fig, "fig11_s3.pdf")


if __name__ == "__main__":
    main()
