# Figure review

Non-author check of the five PNGs in `research/paper2/figures/out` against `research/paper2/figures/make_figures.py` and `research/paper2/draft/numbers.tex`. The paper and the script were not edited. Bar ends, median lines, wall ticks, and scatter positions were read from the PDF written with each PNG, then checked on the PNG pixels.

## Values

Every drawn magnitude matches the macro the script names. `make_figures.py` loads `draft/numbers.tex` and plots through `need()`. Bar ends, median lines, and wall ticks sit within 0.01 pt of the macro. The reference strings `"1×"` and `"1.5×"` in `figure_designs` are literals; the dashed line is `\PassRtwo`, and the literal `1.5` equals that macro (`1.5`).

- `shortcuts.png`. Orange bars end at `\CtlKeepW` (536) and `\CtlRelW` (208,450). Blue bars end at `\EeightKeepD` (11,948,798), `\EeightRelL` (73,677,316), `\EeightRelO` (21,182), and `\EeightDropD` (1,337). Zero markers are `\VtwoD` (0): the label is "0" on the Swiss-Prot drop row and "same lines, wrong order" where the script's kind is `wrong`. The DiaRef row is the identity sentence and has no distance bar.
- `speed.png`. The Swiss-Prot dots are `\VtwoTeSzero`–`\VtwoTeSfour`, `\VtwoTeUzero`–`\VtwoTeUfour`, `\VtwoWSzero`–`\VtwoWSfour`, and `\VtwoWUzero`–`\VtwoWUfour`. The sample dots are `\EeightScz`, `\EeightSco`, `\EeightSct`, `\EeightUcz`, `\EeightUco`, and `\EeightUct`. Median lines are `\VtwoTeSmed` (50.134), `\VtwoTeUmed` (22.862), `\VtwoWSmed` (52.357), `\VtwoWUmed` (22.962), `\EeightSco` (2178.629), and `\EeightUcz` (1633.756). Printed ratios are `\VtwoRteShort` (2.19×), `\VtwoRwShort` (2.28×), and `\EeightR` (1.33×). The sample target is `\PassRtwo` (1.5×).
- `phases.png`. Stock segments are `\EeightMbz` (99.739) and `\EeightSez` (2060.069). Update segments are `\EeightUMbz` (101.616), `\EeightUMdz` (23.974), `\EeightDiz` (898.299), `\EeightUSelz` (56.707), `\EeightUFbz` (287.413), `\EeightUInsz` (263.655), and `\EeightUBkz` (2.091). Wall ticks are `\EeightSwz` (1146.417) and `\EeightUwz` (1149.684).
- `designs.png`. Bars are `\SiiiRmD` (0.43×), `\VtwoRteShort` (2.19×), `\VtwoRwShort` (2.28×), and `\EeightR` (1.33×). Rules are at 1 and `\PassRtwo` (1.5).
- `window.png`. Bars are `\EvLambda`×100 (99.338), `\EeightAppSeqLam`×100 (30.915), and `\SwAppSeqLam`×100 (2.519). Labels are `\EvLambdaPct` (99.3%), 30.9%, and 2.5%, the one-decimal forms the script prints.

## Legends

`shortcuts.png` names both series. `phases.png` names all seven phases and wall time. The re-search gray segment reads "uncut search". The update segment for other is `\EeightUBkz` (2.091) and carries no word; the legend calls that color "other". The caption calls it bookkeeping. `speed.png`, `designs.png`, and `window.png` carry the series names on the axes. The speed caption says each dot is a repetition and the short bar is the median. The designs caption says the lines are 1× and the `\PassRtwo` target. The window caption says each bar is the share of letters in the searched window.

## Defects

The two earlier crossings are clear. On `speed.png` the label "target 1.5×" ends 20.6 pt above the gridline at 3000, and the solid ink of "1.33×" ends 2.5 pt above that line. On `designs.png` the rule label "1.5×" starts 3.9 pt to the right of the dashed line, and "1×" ends 3.9 pt to the left of the solid line at 1.

Blocking. Label ink meets a line.

1. `designs.png`. The dashed line at `\PassRtwo` meets the first 3 of the bar label "1.33×". On the published PNG that row is a dash pixel against the glyph, with no white pixel between them.

Recorded, and short of an overlap. Solid ink of "selection" and the upper "wall" is 0.38 pt apart; on the 144 dpi PNG that gap falls inside one pixel, so the fringe row between the words is gray. Solid ink of the lower "wall" and "uncut search" is 1.1 pt apart. The "536" label is 1.3 pt from the \(10^3\) gridline. The "99.3%" label is 1.4 pt from the gridline at 100. Every text glyph lies inside the page. The closest ink to an edge is the "125" tick, 3.5 pt from the right edge. The label 73,677,316 ends 14.6 pt inside the page.

figures_blocking_total: 1
