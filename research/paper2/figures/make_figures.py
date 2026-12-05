#!/usr/bin/env python3
"""Draw the five DiaRef result figures from numbers.tex.

Every plotted value is a macro. The script stops if a macro is missing or a
recorded identity fails. It does not contain the measurement values.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
ROOT = Path(__file__).resolve().parents[1]
NUMBERS = ROOT / "draft" / "numbers.tex"
OUT = Path(__file__).resolve().parent / "out"

# Print size. PNG is twice a 72 pt screen raster of the same PDF.
FULL_W = 7.0
COL_W = 3.33
PNG_DPI = 144
FONT_PT = 8.5

GREY = "#8c8c8c"       # full re-search, and the uncut search
BLUE = "#257de0"       # DiaRef, the update, the second design
ORANGE = "#f47230"     # first design
AQUA = "#00b894"       # shortcuts: Swiss-Prot W1
VIOLET = "#6a4ce2"     # shortcuts: UniRef50 sample; also database build
PHASE_COLORS = [
    "#6a4ce2",  # database build
    "#00b894",  # discovery database
    "#f2a600",  # discovery search
    "#ee7fac",  # selection
    "#008a17",  # fallback
    "#ec4647",  # insert, including bookkeeping
]
PHASE_NAMES = [
    "database build",
    "discovery database",
    "discovery search",
    "selection",
    "fallback",
    "insert",
]
GRID = "#d9d9d9"
SPINE = "#4a4a4a"


def parse_numbers(path: Path) -> dict[str, float]:
    text = path.read_text()
    found: dict[str, float] = {}
    pattern = re.compile(
        r"\\newcommand\{\\([A-Za-z]+)\}\{(?:\\mbox\{)?([0-9][0-9,]*(?:\.[0-9]+)?)\}"
    )
    for name, raw in pattern.findall(text):
        found[name] = float(raw.replace(",", ""))
    return found


def need(macros: dict[str, float], name: str) -> float:
    if name not in macros:
        sys.exit(f"recorded value not in numbers.tex: {name}")
    return macros[name]


def assert_close(got: float, name: str, macros: dict[str, float], tol: float = 1e-9) -> None:
    exp = need(macros, name)
    if abs(got - exp) > tol:
        sys.exit(f"{name} mismatch: plotted {got} macro {exp}")


def median_index(values: list[float], index: int, name: str, macros: dict[str, float]) -> None:
    assert_close(sorted(values)[index], name, macros, tol=1e-6)


def libertine() -> font_manager.FontProperties:
    env = os.environ.get("DIAREF_LIBERTINE")
    candidates = []
    if env:
        candidates.append(Path(env))
    try:
        found = subprocess.check_output(
            ["kpsewhich", "LinLibertine_R.otf"], text=True
        ).strip()
        if found:
            candidates.append(Path(found))
    except (OSError, subprocess.CalledProcessError):
        pass
    for path in candidates:
        if path.is_file():
            font_manager.fontManager.addfont(str(path))
            return font_manager.FontProperties(fname=str(path))
    sys.exit("Linux Libertine (LinLibertine_R.otf) was not found")


def style_ax(ax, value: str) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(SPINE)
    ax.spines["bottom"].set_color(SPINE)
    ax.spines["left"].set_linewidth(0.6)
    ax.spines["bottom"].set_linewidth(0.6)
    ax.tick_params(length=3, width=0.6, labelsize=FONT_PT, colors=SPINE)
    if value == "x":
        ax.xaxis.grid(True, color=GRID, linewidth=0.4, zorder=0)
        ax.set_axisbelow(True)
    else:
        ax.yaxis.grid(True, color=GRID, linewidth=0.4, zorder=0)
        ax.set_axisbelow(True)


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=PNG_DPI)
    plt.close(fig)


def commas(n: float) -> str:
    return f"{int(round(n)):,}"


def gap_height(n_slots: int, fig_h: float, axes_frac: float = 0.72) -> float:
    """Bar height in data units so the PNG gap between neighbours is 2 px."""
    axes_px = fig_h * PNG_DPI * axes_frac
    slot_px = axes_px / n_slots
    gap_px = 2.0
    if slot_px <= gap_px + 1:
        return 0.8
    return (slot_px - gap_px) / slot_px


def figure_shortcuts(m: dict[str, float], font) -> None:
    zero = need(m, "VtwoD")
    rows = [
        ("Keep the old results", need(m, "CtlKeepW"), "bar", need(m, "EeightKeepD"), "bar"),
        ("Release database size", need(m, "CtlRelW"), "bar", need(m, "EeightRelL"), "bar"),
        ("Release's own order", zero, "wrong", need(m, "EeightRelO"), "bar"),
        ("Drop changed-region hits", zero, "zero", need(m, "EeightDropD"), "bar"),
        ("Merge by score", zero, "wrong", zero, "wrong"),
        ("Merge by printed E-value", zero, "wrong", zero, "wrong"),
    ]
    for _name, w1, wkind, sample, skind in rows:
        if wkind == "bar" and w1 <= 0:
            sys.exit("bar row has no positive W1 distance")
        if skind == "bar" and sample <= 0:
            sys.exit("bar row has no positive sample distance")
        if wkind != "bar" and w1 != 0:
            sys.exit("marker row is not the recorded zero")
        if skind != "bar" and sample != 0:
            sys.exit("marker row is not the recorded zero")

    fig_h = 3.6
    fig, ax = plt.subplots(figsize=(FULL_W, fig_h))
    n = len(rows) + 1
    bh = gap_height(n, fig_h) * 0.42
    ys = list(range(n - 1, -1, -1))
    positives = [v for _n, a, ak, b, bk in rows for v, k in ((a, ak), (b, bk)) if k == "bar"]
    ax.set_xscale("log")
    lo = 100.0
    hi = max(positives) * 5
    ax.set_xlim(lo, hi)
    ax.set_ylim(-0.6, n - 0.4)
    style_ax(ax, "x")
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows] + ["DiaRef"], fontproperties=font, fontsize=FONT_PT)
    ax.set_xlabel("lines different from a full re-search", fontproperties=font, fontsize=FONT_PT)
    for lab in ax.get_xticklabels():
        lab.set_fontproperties(font)
        lab.set_fontsize(FONT_PT)

    def one(y, value, kind, color, dy):
        if kind == "bar":
            ax.barh(
                y + dy,
                value - 1,
                left=1,
                height=bh,
                color=color,
                zorder=2,
                linewidth=0,
            )
            ax.text(
                value * 1.08,
                y + dy,
                commas(value),
                va="center",
                ha="left",
                fontproperties=font,
                fontsize=FONT_PT,
                color="#222",
                clip_on=False,
                zorder=5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.4},
            )
        else:
            ax.plot([lo * 1.15], [y + dy], marker="|", color=color, markersize=10, markeredgewidth=1.2, zorder=3)
            label = "same lines, wrong order" if kind == "wrong" else "0"
            ax.text(
                lo * 1.35,
                y + dy,
                label,
                va="center",
                ha="left",
                fontproperties=font,
                fontsize=7.5,
                color="#222",
                zorder=5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.3},
            )

    for y, (_name, w1, wk, sample, sk) in zip(ys, rows):
        one(y, w1, wk, AQUA, bh * 0.55)
        one(y, sample, sk, VIOLET, -bh * 0.55)
    ax.text(
        (lo * hi) ** 0.5,
        0,
        "identical at both scales",
        va="center",
        ha="center",
        fontproperties=font,
        fontsize=FONT_PT,
        color=BLUE,
        zorder=5,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2},
    )
    ax.plot([], [], color=AQUA, linewidth=6, label="Swiss-Prot W1")
    ax.plot([], [], color=VIOLET, linewidth=6, label="UniRef50 sample")
    leg = ax.legend(
        frameon=False,
        prop=font,
        loc="lower center",
        bbox_to_anchor=(0.55, 1.02),
        ncol=2,
    )
    for t in leg.get_texts():
        t.set_fontsize(FONT_PT)
    fig.subplots_adjust(left=0.30, right=0.98, top=0.84, bottom=0.14)
    save(fig, "shortcuts")


def figure_speed(m: dict[str, float], font) -> None:
    panels = [
        (
            "te",
            [need(m, n) for n in ("VtwoTeSzero", "VtwoTeSone", "VtwoTeStwo", "VtwoTeSthree", "VtwoTeSfour")],
            [need(m, n) for n in ("VtwoTeUzero", "VtwoTeUone", "VtwoTeUtwo", "VtwoTeUthree", "VtwoTeUfour")],
            "VtwoTeSmed",
            "VtwoTeUmed",
            "VtwoRteShort",
            2,
            False,
        ),
        (
            "W1",
            [need(m, n) for n in ("VtwoWSzero", "VtwoWSone", "VtwoWStwo", "VtwoWSthree", "VtwoWSfour")],
            [need(m, n) for n in ("VtwoWUzero", "VtwoWUone", "VtwoWUtwo", "VtwoWUthree", "VtwoWUfour")],
            "VtwoWSmed",
            "VtwoWUmed",
            "VtwoRwShort",
            2,
            False,
        ),
        (
            "UniRef50 sample",
            [need(m, n) for n in ("EeightScz", "EeightSco", "EeightSct")],
            [need(m, n) for n in ("EeightUcz", "EeightUco", "EeightUct")],
            "EeightSco",
            "EeightUcz",
            "EeightR",
            1,
            True,
        ),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(FULL_W, 2.55))
    for ax, (title, stock, update, smed, umed, ratio, mid, sample) in zip(axes, panels):
        median_index(stock, mid, smed, m)
        median_index(update, mid, umed, m)
        shown = need(m, ratio)
        if abs(round(need(m, smed) / need(m, umed), 2) - shown) > 0.02 and ratio != "EeightR":
            sys.exit(f"ratio label {ratio} is not the median quotient")
        if ratio == "EeightR":
            quot = need(m, "EeightSco") / need(m, "EeightUcz")
            if abs(round(quot, 2) - shown) > 1e-9:
                sys.exit("sample ratio label is not the recorded median quotient")
        style_ax(ax, "y")
        xs = [0, 1]
        for x, series, color in ((0, stock, GREY), (1, update, BLUE)):
            span = 0.05 * (len(series) - 1)
            xs_i = [x + (i - (len(series) - 1) / 2) * 0.07 for i in range(len(series))]
            ax.scatter(xs_i, series, s=18, color=color, zorder=3, linewidths=0)
            del span
            med = need(m, smed if x == 0 else umed)
            ax.plot([x - 0.18, x + 0.18], [med, med], color="#222", linewidth=1.1, zorder=4, solid_capstyle="butt")
        ax.set_xticks(xs)
        ax.set_xticklabels(["re-search", "update"], fontproperties=font, fontsize=FONT_PT)
        ax.set_xlim(-0.55, 1.55)
        ax.set_ylim(0, max(stock + update) * 1.12)
        ax.text(
            0.5,
            1.20,
            f"{shown:g}×",
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontproperties=font,
            fontsize=FONT_PT,
            color="#222",
            clip_on=False,
        )
        if title == "te":
            ax.text(0.46, 1.42, "T", transform=ax.transAxes, ha="right", va="bottom",
                    fontproperties=font, fontsize=FONT_PT, color="#222", clip_on=False)
            ax.text(0.47, 1.40, "E", transform=ax.transAxes, ha="left", va="bottom",
                    fontproperties=font, fontsize=FONT_PT * 0.62, color="#222", clip_on=False)
        else:
            ax.text(0.5, 1.42, title, transform=ax.transAxes, ha="center", va="bottom",
                    fontproperties=font, fontsize=FONT_PT, color="#222", clip_on=False)
        if sample:
            ax.text(
                0.5,
                1.02,
                f"target {need(m, 'PassRtwo'):g}×",
                transform=ax.transAxes,
                ha="center",
                va="bottom",
                fontproperties=font,
                fontsize=FONT_PT,
                color="#222",
                clip_on=False,
            )
        for lab in ax.get_yticklabels():
            lab.set_fontproperties(font)
            lab.set_fontsize(FONT_PT)
    axes[0].set_ylabel("CPU seconds", fontproperties=font, fontsize=FONT_PT)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.64, bottom=0.16, wspace=0.35)
    save(fig, "speed")


def figure_phases(m: dict[str, float], font) -> None:
    insert = need(m, "EeightUInsz") + need(m, "EeightUBkz")
    stock_parts = [
        (need(m, "EeightMbz"), PHASE_COLORS[0], "database build"),
        (need(m, "EeightSez"), GREY, "uncut search"),
    ]
    update_parts = [
        (need(m, "EeightUMbz"), PHASE_COLORS[0], "database build"),
        (need(m, "EeightUMdz"), PHASE_COLORS[1], "discovery database"),
        (need(m, "EeightDiz"), PHASE_COLORS[2], "discovery search"),
        (need(m, "EeightUSelz"), PHASE_COLORS[3], "selection"),
        (need(m, "EeightUFbz"), PHASE_COLORS[4], "fallback"),
        (insert, PHASE_COLORS[5], "insert"),
    ]
    if abs(sum(p for p, _, _ in stock_parts) - need(m, "EeightScz")) > 0.02:
        sys.exit("stock phase sum is not the recorded repetition-0 total")
    if abs(sum(p for p, _, _ in update_parts) - need(m, "EeightUcz")) > 0.02:
        sys.exit("update phase sum is not the recorded repetition-0 total")
    walls = [need(m, "EeightSwz"), need(m, "EeightUwz")]
    fig_h = 2.45
    fig, ax = plt.subplots(figsize=(FULL_W, fig_h))
    left_frac, right_frac = 0.16, 0.98
    axes_in = FULL_W * (right_frac - left_frac)
    xmax = max(sum(p for p, _, _ in stock_parts), sum(p for p, _, _ in update_parts)) * 1.04
    bh = 0.42
    style_ax(ax, "x")

    def fits(part: float, text: str, size: float = 7.5) -> bool:
        seg_pt = (part / xmax) * axes_in * 72
        text_pt = len(text) * size * 0.52
        return seg_pt >= text_pt + 8

    for y, parts, wall in ((1, stock_parts, walls[0]), (0, update_parts, walls[1])):
        left = 0.0
        for part, color, name in parts:
            ax.barh(y, part, left=left, height=bh, color=color, linewidth=0, zorder=2)
            # Keep the label off the wall tick when the tick falls inside the segment.
            if left < wall < left + part:
                span_l, span_r = wall - left, left + part - wall
                region = (left, wall) if span_l >= span_r else (wall, left + part)
            else:
                region = (left, left + part)
            if fits(region[1] - region[0], name):
                ink = "#222" if color in (GREY, "#f2a600", "#ee7fac", "#00b894") else "white"
                ax.text(
                    (region[0] + region[1]) / 2,
                    y,
                    name,
                    ha="center",
                    va="center",
                    fontproperties=font,
                    fontsize=7.5,
                    color=ink,
                    zorder=3,
                )
            left += part
        ax.plot(
            [wall, wall],
            [y - bh * 0.62, y + bh * 0.62],
            color="#111",
            linewidth=1.15,
            zorder=5,
            solid_capstyle="butt",
        )
    ax.set_ylim(-0.7, 1.55)
    ax.set_yticks([1, 0])
    ax.set_yticklabels(["full re-search", "update"], fontproperties=font, fontsize=FONT_PT)
    ax.set_xlabel("CPU seconds, repetition 0", fontproperties=font, fontsize=FONT_PT)
    ax.set_xlim(0, xmax)
    for lab in ax.get_xticklabels():
        lab.set_fontproperties(font)
        lab.set_fontsize(FONT_PT)
    handles = [plt.Line2D([0], [0], color=c, linewidth=6, label=n) for c, n in zip(PHASE_COLORS, PHASE_NAMES)]
    handles.append(plt.Line2D([0], [0], color=GREY, linewidth=6, label="uncut search"))
    handles.append(plt.Line2D([0], [0], color="#111", linewidth=1.15, label="wall time"))
    leg = ax.legend(
        handles=handles,
        frameon=False,
        prop=font,
        ncol=4,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.22),
    )
    for t in leg.get_texts():
        t.set_fontsize(7.5)
    fig.subplots_adjust(left=left_frac, right=right_frac, top=0.94, bottom=0.42)
    save(fig, "phases")


def figure_designs(m: dict[str, float], font) -> None:
    labels = ["first, sample", r"second, $T_E$", "second, W1", "second, sample"]
    keys = ["SiiiRmD", "VtwoRteShort", "VtwoRwShort", "EeightR"]
    values = [need(m, k) for k in keys]
    full = ["SiiiRm", "VtwoRte", "VtwoRw", "EeightR"]
    for disp, src in zip(keys, full):
        if disp == src:
            continue
        if abs(round(need(m, src), 2) - need(m, disp)) > 1e-9:
            sys.exit(f"{disp} is not the two-decimal form of {src}")
    colors = [ORANGE, BLUE, BLUE, BLUE]
    fig, ax = plt.subplots(figsize=(COL_W, 2.55))
    bh = gap_height(4, 2.55) * 0.72
    ys = [3, 2, 1, 0]
    style_ax(ax, "x")
    pass_line = need(m, "PassRtwo")
    right = max(values) * 1.55
    ax.barh(ys, values, height=bh, color=colors, linewidth=0, zorder=2)
    ax.axvline(1.0, color="#666", linewidth=0.7, zorder=1)
    ax.axvline(pass_line, color="#666", linewidth=0.7, linestyle=(0, (2, 2)), zorder=1)
    ax.set_xlim(0, right)
    ax.set_ylim(-0.55, 3.55)

    def axes_x(x: float) -> float:
        return x / right

    ax.text(axes_x(1.0), 1.03, "1×", transform=ax.transAxes, ha="center", va="bottom",
            fontproperties=font, fontsize=7.5, color="#333", clip_on=False)
    ax.text(axes_x(pass_line), 1.03, "1.5×", transform=ax.transAxes, ha="center", va="bottom",
            fontproperties=font, fontsize=7.5, color="#333", clip_on=False)
    for y, v in zip(ys, values):
        label = f"{v:g}×"
        x = v + 0.08
        if v < 1.0 <= x + 0.4:
            x = 1.0 + 0.12
        if v < pass_line <= x + 0.45:
            x = pass_line + 0.18
        ax.text(x, y, label, va="center", ha="left", fontproperties=font, fontsize=FONT_PT, color="#222")
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontproperties=font, fontsize=FONT_PT)
    ax.set_xlabel("re-search CPU / update CPU", fontproperties=font, fontsize=FONT_PT)
    for lab in ax.get_xticklabels():
        lab.set_fontproperties(font)
        lab.set_fontsize(FONT_PT)
    fig.subplots_adjust(left=0.32, right=0.97, top=0.86, bottom=0.18)
    save(fig, "designs")


def figure_window(m: dict[str, float], font) -> None:
    first = need(m, "EvLambda")
    sample = need(m, "EeightAppSeqLam")
    swiss = need(m, "SwAppSeqLam")
    pct = need(m, "EvLambdaPct")
    if abs(round(first * 100, 1) - pct) > 1e-9:
        sys.exit("99.3 percent is not EvLambda")
    if abs(round(first, 4) - 0.9934) > 5e-5:
        sys.exit("EvLambda is not the recorded 0.9934")
    if abs(round(sample, 3) - 0.309) > 5e-4:
        sys.exit("sample lambda is not the recorded 0.309")
    if abs(round(swiss, 3) - 0.025) > 5e-4:
        sys.exit("Swiss-Prot lambda is not the recorded 0.025")
    shares = [first * 100, sample * 100, swiss * 100]
    labels = ["first, sample", "second, sample", "second, Swiss-Prot"]
    colors = [ORANGE, BLUE, BLUE]
    fig, ax = plt.subplots(figsize=(COL_W, 2.15))
    bh = gap_height(3, 2.15) * 0.7
    ys = [2, 1, 0]
    style_ax(ax, "x")
    ax.barh(ys, shares, height=bh, color=colors, linewidth=0, zorder=2)
    ax.set_xlim(0, 100)
    for y, v, src in zip(ys, shares, (pct, sample * 100, swiss * 100)):
        label = f"{src:.1f}%"
        if v > 80:
            ax.text(v - 2, y, label, va="center", ha="right", fontproperties=font, fontsize=FONT_PT, color="white")
        else:
            ax.text(
                min(v + 1.2, 78),
                y,
                label,
                va="center",
                ha="left",
                fontproperties=font,
                fontsize=FONT_PT,
                color="#222",
                zorder=5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.2},
            )
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontproperties=font, fontsize=FONT_PT)
    ax.set_xlabel("percent of letters in the searched window", fontproperties=font, fontsize=FONT_PT)
    for lab in ax.get_xticklabels():
        lab.set_fontproperties(font)
        lab.set_fontsize(FONT_PT)
    fig.tight_layout()
    save(fig, "window")


def main() -> None:
    macros = parse_numbers(NUMBERS)
    font = libertine()
    plt.rcParams["font.size"] = FONT_PT
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["ps.fonttype"] = 42
    plt.rcParams["mathtext.fontset"] = "custom"
    plt.rcParams["mathtext.rm"] = font.get_name()
    plt.rcParams["mathtext.it"] = font.get_name()
    plt.rcParams["mathtext.bf"] = font.get_name()
    plt.rcParams["mathtext.default"] = "regular"
    chosen = sys.argv[1:] or ["shortcuts", "speed", "phases", "designs", "window"]
    dispatch = {
        "shortcuts": figure_shortcuts,
        "speed": figure_speed,
        "phases": figure_phases,
        "designs": figure_designs,
        "window": figure_window,
    }
    for name in chosen:
        dispatch[name](macros, font)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
