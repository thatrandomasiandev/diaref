# Figure review

Non-author check of the five PNGs in `research/paper2/figures/out` against `research/paper2/figures/make_figures.py` and `research/paper2/draft/numbers.tex`. Solid glyph ink was compared with the visible gridlines, spines, ticks, median strokes, wall ticks, and reference rules, and with the page edge. A white patch behind a label means a gridline covered by that patch does not count as crossing the glyphs. Zero differences on the shortcuts chart are markers.

Each assigned colour has only its assigned role: grey `#8c8c8c` is the full re-search and the uncut search, blue `#257de0` is DiaRef, the update, and the second design, orange `#f47230` is the first design, aqua `#00b894` is Swiss-Prot W1 and the discovery database, violet `#6a4ce2` is the UniRef50 sample and database build, and `#f2a600`, `#ee7fac`, `#008a17`, and `#ec4647` are discovery search, selection, fallback, and insert.

The CPU-seconds axes on speed and phases, the ratio axis on designs, and the percent axis on window start at 0, and the logarithmic shortcuts axis starts at 386.

## Values

Every drawn magnitude is the `numbers.tex` macro loaded with `need()`. Bookkeeping is added to the insert segment as `\EeightUInsz` + `\EeightUBkz` (263.655 + 2.091 = 265.746). The update parts, including that sum, differ from `\EeightUcz` (1633.756) by 0.001, inside the 0.02 tolerance. The stock parts `\EeightMbz` + `\EeightSez` differ from `\EeightScz` (2159.807) by 0.001. Gridlines, spines, median strokes, wall ticks, and reference rules are neutral ink.

- `shortcuts.png`. Bar ends are `\CtlKeepW` (536), `\EeightKeepD` (11,948,798), `\CtlRelW` (208,450), `\EeightRelL` (73,677,316), `\EeightRelO` (21,182), and `\EeightDropD` (1,337). Marker rows carry `\VtwoD` (0).
- `speed.png`. Median strokes are `\VtwoTeSmed` (50.134), `\VtwoTeUmed` (22.862), `\VtwoWSmed` (52.357), `\VtwoWUmed` (22.962), `\EeightSco` (2178.629), and `\EeightUcz` (1633.756). Printed ratios are `\VtwoRteShort` (2.19×), `\VtwoRwShort` (2.28×), and `\EeightR` (1.33×). The sample target is `\PassRtwo` (1.5×).
- `phases.png`. Stock segments are `\EeightMbz` (99.739) and `\EeightSez` (2060.069). Update segments are `\EeightUMbz` (101.616), `\EeightUMdz` (23.974), `\EeightDiz` (898.299), `\EeightUSelz` (56.707), `\EeightUFbz` (287.413), and the insert sum above. Wall ticks are `\EeightSwz` (1146.417) and `\EeightUwz` (1149.684).
- `designs.png`. Bars are `\SiiiRmD` (0.43×), `\VtwoRteShort` (2.19×), `\VtwoRwShort` (2.28×), and `\EeightR` (1.33×). The dashed rule is `\PassRtwo` (1.5), and the solid rule is the unit tick at 1.
- `window.png`. Bars are `\EvLambda` × 100 (99.338), `\EeightAppSeqLam` × 100 (30.915), and `\SwAppSeqLam` × 100 (2.519). Labels are `\EvLambdaPct` (99.3%) and the one-decimal forms 30.9% and 2.5%.

## Blocking

No label shares ink with a visible line, a tick, or another label, and no glyph is clipped by the page edge. The × of “1.33×” on `designs.png` stays 0.79 pt clear of the gridline at 2.

figures_blocking_total: 0
