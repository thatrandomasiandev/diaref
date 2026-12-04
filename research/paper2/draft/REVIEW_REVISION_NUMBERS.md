# Revision numbers review

Non-author check of the compiled DiaRef text against `CLAIMS.md` and `numbers.tex`. No paper file was edited. Sources: `sections/abstract.tex`, `introduction.tex`, `problem.tex`, `model.tex`, `first.tex`, `second.tex`, `evaluation.tex`, `limits.tex`, `related.tex`, `conclusion.tex`, `appendix.tex`, `main.tex` title, and `pdftotext -layout` of `research/paper2/arxiv/diaref.pdf`. The arxiv section sources match the draft sections. The title line matches.

## Passed

- Title is “DiaRef: exact and incremental DIAMOND searches across reference releases.” `sections/abstract.tex` is unchanged, and the PDF abstract is that wording, including 11,948,798 of 37,040,045, 73,677,316, 2.19 to 2.28, 25%, and 1.5×.
- PDF text has no claim label (C1)–(C10). Internal filenames (`V2_RESULT.md`, `S3_Q4_RESULT.md`, `S3_RESULTS_RAW.md`, `left_most.h`, `stage2.h`, `ungapped_align.cpp`, `ungapped_simd.cpp`, `CLAIMS.md`, `numbers.tex`) appear only in the artifact appendix table.
- C1, C2, C5, C6, C8, and C10 keep their meanings. C4 prose prints 99.3 percent and the window-table caption keeps `\EvLambda` (0.9933810252290056). C7 prints `\VtwoRte` 2.193 and `\VtwoRw` 2.280, with 2.19 and 2.28 only where the fuller values remain in the repetition figure; wall ratios 1.568 and 1.618 are reported and do not decide the pass. The five Swiss-Prot controls that must fail ordered equality do.
- C9’s traced displays match: \(R_2=\EeightR\) 1.33 from median CPU 2178.629/1633.756, wall 1.01 from 1158.785/1149.684, ranges 2159.807–2193.437 and 1576.029–1662.243, 25.0 percent from \(1-1633.756/2178.629=0.250099\), and the six control distances. The phase table is repetition 0. `\EeightStockCw` 1.88 is 2178.629/1158.785 (1.88010). `\EeightUpdateCw` 1.42 is 1633.756/1149.684 (1.42105). Every whole-second prose macro is half-up of the three-decimal clock named in the macro comments, and those tables keep the three-decimal values.
- The wall-meeting sentences stay with the phase clocks: stock-search wall is about half its CPU on all three sample repetitions, and selection, fallback, insert, and bookkeeping on repetition 0, plus fallback and insert on the other two, sit within 2 seconds. They do not name a cause inside the binary. The sentence that the records do not include a run extending an old DIAMOND database is the allowed stop-short.

## Blocking

C3 prints \(R=0.646/1.49=0.43\) and says discovery 0.684, replay 0.737, halo 0.00124, and bookkeeping 0.0723 sum to the denominator 1.49 (`introduction.tex` prints the 0.43; `first.tex` prints the chain, the four terms, and Table `tab:q`). CLAIMS traces `\SiiiNum`/`\SiiiDen`=`\SiiiRm` (0.6461493624999999/1.4944673149999999=0.43236098642946896). No table keeps those fuller values. At the printed digits, 0.646/1.49=0.433557, not 0.43, and the four printed terms sum to 1.49454, not 1.49.

revision_numbers_blocking_total: 1
