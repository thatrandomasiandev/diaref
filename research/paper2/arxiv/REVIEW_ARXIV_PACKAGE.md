# arXiv package review

Reviewer role: non-author. Sources under `research/paper2/` were not edited. The archive `research/paper2/arxiv/halo-replay-arxiv.tar.gz` was listed and unpacked into the empty directory `/tmp/halo-replay-arxiv.KH8E89`. It was built there with `pdflatex -interaction=nonstopmode main.tex` three times and no BibTeX. Engine: pdfTeX 3.141592653-2.6-1.40.29 (TeX Live 2026), `/Library/TeX/texbin/pdflatex`.

`package_blocking_total: 0`

## Blocking checks

1. **Unpack, exit status, citations, references, overfull boxes.** Unpack succeeded. Pass exits were 0, 0, and 0. The pass-3 log (`main.log`, 11 pages, 535819 bytes) contains no undefined citation and no undefined reference. It contains no `Overfull \hbox`. The same is true of the pass-2 transcript. Pass 1 reported undefined citations and references because `main.aux` did not yet exist; pass 2 and pass 3 do not. Nine citation keys (`ding2001`, `iblast`, `iseqsearch`, `kjolstad2010`, `mpiblast`, `scalablast`, `scalablast2`, `tare`, `yi2003`) match the nine `\bibitem` keys in `main.bbl`. Every `\ref` target is defined in the unpacked tree.

2. **Forbidden archive members.** The archive has 19 members: `main.tex`, `main.bbl`, `format.tex`, `numbers.tex`, `._numbers.tex`, ten files under `sections/`, and `figures/colors.tex`. It contains no `.bib`, no review file, no `.log`, and no `.aux`.

3. **`pdfoutput` and document class.** `main.tex` lines 1–5 are `\pdfoutput=1`, `\PassOptionsToPackage{table}{xcolor}`, `\input{format.tex}`, `\documentclass[sigconf,nonacm]{acmart}`, and `\settopmatter{printfolios=true,printccs=false,printacmref=false}`. `\pdfoutput=1` is line 1. The class is `acmart` with both `sigconf` and `nonacm`.

4. **Authors.** The unpacked author block is Joshua Terranova and Jiapeng Zhang. Each affiliation is Thomas Lord Department of Computer Science, University of Southern California, Los Angeles, CA, USA. The emails are `jjt\_373@usc.edu` and `jiapengz@usc.edu`. Those names, affiliations, and emails match the `acmart` author block in `research/paper2/draft/main.tex`.

5. **Path macros.** No member of the archive contains the byte strings `/Users/` or `/scratch`. No macro replacement text in the unpacked tree expands to either string.

## Non-blocking notes

- `._numbers.tex` is a 163-byte AppleDouble provenance record (`com.apple.provenance`). The system `tar` used for the build did not extract it. It is not a bibliography, review, log, or aux file, and it does not contain `/Users/` or `/scratch`.
- Pass 2 asked for one more run so outlines would settle. Pass 3 reports that `main.out` has not changed.
- The pass-3 log has 13 underfull `\hbox` warnings and 5 underfull `\vbox` warnings, and one `balance` warning (`\balance` in the second column). None of these is an overfull box wider than 5pt.
- `numbers.tex` defines `\TodoVerify`, `\TodoFetch`, and `\TodoSthree` in terms of `\drafttodo`, which is not defined in this package. Those three commands are not used, so the build does not expand them.
