# Final review of `arxiv/diaref.pdf`

Checked `research/paper2/arxiv/diaref.pdf` with `pdftotext -raw` and `pdftotext -layout`. `pdfinfo` reports 13 pages, letter, produced by pdfTeX (TeX Live 2025). Compared the abstract, introduction, and conclusion with `research/paper2/draft/numbers.tex`, and the comments line in `research/paper2/arxiv/ARXIV_METADATA.md`. I rechecked the PDF. I did not recheck the PNG files.

The PDF text has no `^`, no “not opened”, and no decimal with 10 or more digits after the point, so no 17-digit decimal. “E-value” occurs 35 times, including the iBLAST title “automated E-value correction.” There is no lowercase “e-value”. The unhyphenated field `evalue` occurs twice: the output-field list, and “(5) evalue is \(f\)”.

\(R = 0.432\) is printed in the first-design paragraph and in Table 1. Table 8’s caption prints \(\lambda = 0.993\). The strings 0.43236098642946896 and 0.9933810252290056 do not appear. The window table keeps 0.309146, and that same fraction is printed for append order at the sequence rule.

Section 9, the references, and Appendix A (Proof of Theorem 3.1) are on page 10, so the conclusion is inside the first 10 pages. The references start under the conclusion in the left column, continue at the top of the right column, and end before the proof.

Figures 1–9 and Tables 1–8, 10, 13, and 14 each have a body sentence besides the caption. The sentences that were previously missing are present: “Figure 1 draws that path.”, “Figure 7 puts the four ratios on one scale.”, “Figure 8 is where those seconds go.”, “Table 3 is that setup.”, “Table 5 lists every registered attempt.”, “Table 7 is that comparison.”, and “Table 14 names the record for each result.” The PDF has 9 figure captions and 14 table captions.

After “C Recorded values” at the bottom of page 12’s left column, the right column is Table 8, then Table 9, then Table 10. Page 13’s left column is Table 11, then Table 12, then Table 13, then “Table 14 names the record for each result.” Table 14’s caption is at the top of the right column, after that sentence in column order.

Page 9’s right column has no ink. Related work ends in the left column, and full-width Table 7 is at the top of page 10. Page 13’s right column stops after the AI disclosure, the last column of the last page. On page 12 the left column has a 131 pt gap above “C Recorded values”, about 21% of the text column, under a quarter. Every other measured column is filled to the usual bottom.

Figure 7, the designs figure, labels the second Swiss-Prot series “second,” followed by a capital T and a smaller capital E set lower than that T. At 400 dpi the T is 31 px tall and the E is 21 px tall, lower, with the three bars of a capital E. The two boxes meet, with no underscore. The string `T_e` does not appear.

Abstract numerals are 11,948,798 of 37,040,045, 73,677,316, 2.19 to 2.28, 25% (the value of `\EeightCpuPct`, 25.0), and 1.5. Introduction numerals are 11,948,798, 73,677,316, \(L^{*}\) as a base 10 with a smaller raised 10, 2.19 to 2.28, 25.0%, 1.33, 1.5, and \(R=0.43\). Conclusion numerals are that same raised \(10^{10}\), 2.19 to 2.28, and wall-clock ratio 1.01. These match `\EeightKeepD`, `\EeightN`, `\EeightRelL`, `\Lstar`, `\VtwoRteShort`, `\VtwoRwShort`, `\EeightCpuPct`, `\EeightR`, `\PassRtwo`, `\SiiiRmD`, and `\EeightRwall`.

The comments line is exactly “13 pages, 9 figures, 14 tables.” That matches the PDF: 13 pages, 9 figure captions, 14 table captions.

4. Tables 9, 11, and 12 have no body sentence: “The repetitions are Table 9 and Table 11.” is only in the Figure 6 caption, and “The seconds are Table 12.” is only in the Figure 8 caption.
6. Page 9’s left column ends near y=512 and is about 32% empty down to the column bottom near y=710; the allowed short columns are page 9’s right column and page 13’s right column.

final_blocking_total: 2

## Recheck 2026-12-05

Checked `research/paper2/arxiv/diaref.pdf` again with `pdftotext -raw` and `pdftotext -layout`, and measured column ink on the rendered pages. `pdfinfo` reports 13 pages, letter, produced by pdfTeX (TeX Live 2025) on 2026-12-05. The text column used for the quarter test runs from y=84.5 to y=710, about 626 pt, so a quarter is 156 pt. The same bottom, y=710, is the one the previous section used. The paper, the PDF, and the metadata were left unchanged.

(4) The body contains the three sentences, each outside a caption. On page 5, in the speed section: “Figure 6 is every repetition. The Swiss-Prot repetitions are Table 9.” `pdftotext` breaks that as “Ta- ble 9”. Figure 6’s caption is on page 6 and still says “The repetitions are Table 9 and Table 11.” On page 6, in section 6.3: “Figure 8 is where those seconds go. The sample phases are Table 12.” and “The sample repetitions are Table 11.” `pdftotext` breaks the first as “Ta- ble 12”. Figure 8’s caption is on page 8 and still says “The seconds are Table 12.”

(6) Page 9 has Table 7 across the top. The left column continues related work through “Table 7 is that comparison.” The right column has the end of related work, the conclusion, and references [1]–[4]. Left-column ink ends near y=702, 8 pt short of y=710, about 1% of the column. Right-column ink ends at y=710. Both columns are within the quarter.

Figures 1–9 and Tables 1–14 each have a caption and a running-text reference. The running-text lines are “Figure 1 draws that path.”, “Figure 2 is that window.”, “Figure 3 is that order and that insert.”, “Figure 4 is the letter share.”, “Figure 5 is the window that reaches the next record.”, “Figure 6 is every repetition.”, “Figure 7 puts the four ratios on one scale.”, “Figure 8 is where those seconds go.”, “Figure 9 (Section 6.3) shows every shortcut.”, “Table 1 is the registered campaign on that sample.”, “Table 2 is the cut example at line level.”, “Table 3 is that setup.”, “Table 4 records one control for each assumption the ratio depends on.”, “Table 5 lists every registered attempt.”, “Table 6 is the eight files that were searched.”, “Table 7 is that comparison.”, “Table 8 separates the two orders.”, “The Swiss-Prot repetitions are Table 9.”, “The phase seconds are Table 10.”, “The sample repetitions are Table 11.”, “The sample phases are Table 12.”, “including the shortcuts in Table 13.”, and “Table 14 names the record for each result.” The PDF has 9 figure captions and 14 table captions. `pdftotext -raw` glues the Table 2 caption and the Table 6 sentence; the layout text has both with spaces.

On pages 1–12 every column’s last ink is within 8 pt of y=710. The largest internal gap on those pages is page 12’s right column, 144 pt from y=227 to y=372, between Table 12 and Table 13, about 23% of the text column. Page 12’s left column’s largest gap is 70 pt, about 11%. Page 11’s right column has a 104 pt gap above Table 8, about 17%. Full-width Table 1, Table 4, Figure 6, Figures 8 and 9, and Table 7 sit at the tops of their pages, and the columns under them reach y=710. Page 13’s right column ends near y=296, after the artifact paragraph and the AI disclosure. That column is the final column of the last page.

Section 9 starts and ends on page 9. The references begin on that page, under the conclusion, and continue on page 10. Counted body through the conclusion is 9 pages.

The comments line in `research/paper2/arxiv/ARXIV_METADATA.md` is exactly “13 pages, 9 figures, 14 tables.” That matches the PDF: 13 pages, 9 figure captions, 14 table captions.

Page 13’s left column ends near y=278 and is about 69% empty down to the column bottom near y=710.

final_blocking_total: 1

## Recheck 2026-12-05, after the last-page correction

Checked `research/paper2/arxiv/diaref.pdf` again with `pdftotext -raw` and `pdftotext -layout`, and measured column ink on the rendered pages. `pdfinfo` reports 13 pages, letter, produced by pdfTeX (TeX Live 2025), created 2026-12-05 15:24:08 PST. The text column used for the quarter test runs from y=84.5 to y=710, 625.5 pt, so a quarter is 156.4 pt. The same bottom, y=710, is the one the previous sections used. The paper, the PDF, and the metadata were left unchanged.

(1) The body contains the three sentences, each outside a caption. On page 5, in section 6.2: “Figure 6 is every repetition. The Swiss-Prot repetitions are Table 9.” `pdftotext` breaks that as “Ta-” and “ble 9.” Figure 6’s caption is on page 6 and says “The repetitions are Table 9 and Table 11.” On page 6: “Figure 8 is where those seconds go. The sample phases are Table 12.” and “The sample repetitions are Table 11.” `pdftotext` breaks the first as “Ta-” and “ble 12.” Figure 8’s caption is on page 8 and says “The seconds are Table 12.”

(2) Page 9 has Table 7 across the top. The caption starts at y=84.5 and spans the full text width. The left column continues related work through “Table 7 is that comparison.” The right column has the end of related work, the conclusion, and references [1]–[4]. Left-column ink ends near y=701.5, 8.5 pt short of y=710, about 1% of the column. Right-column ink ends at y=709. Both columns are within the quarter.

(3) Figures 1–9 and Tables 1–14 each have a caption and a running-text reference. The running-text lines are “Figure 1 draws that path.”, “Figure 2 is that window.”, “Figure 3 is that order and that insert.”, “Figure 4 is the letter share.”, “Figure 5 is the window that reaches the next record.”, “Figure 6 is every repetition.”, “Figure 7 puts the four ratios on one scale.”, “Figure 8 is where those seconds go.”, “Figure 9 (Section 6.3) shows every shortcut.”, “Table 1 is the registered campaign on that sample.”, “Table 2 is the cut example at line level.”, “Table 3 is that setup.”, “Table 4 records one control for each assumption the ratio depends on.”, “Table 5 lists every registered attempt.”, “Table 6 is the eight files that were searched.”, “Table 7 is that comparison.”, “Table 8 separates the two orders.”, “The Swiss-Prot repetitions are Table 9.”, “The phase seconds are Table 10.”, “The sample repetitions are Table 11.”, “The sample phases are Table 12.”, “including the shortcuts in Table 13.”, and “Table 14 names the record for each result.” The PDF has 9 figure captions and 14 table captions.

(4) On pages 1–12 every column’s last ink is within 8.5 pt of y=710. The largest internal gap on those pages is page 12’s right column, 145 pt from y=227 to y=372, between Table 12 and Table 13, 23.2% of the text column, under a quarter. Page 12’s left column’s largest gaps are 72 pt and 71 pt, about 11%. Page 11’s right column has a 104 pt gap above Table 8, about 17%. Full-width floats, including Table 7, have columns under them that reach y=710. Page 13’s left column is Table 14, with its bottom rule at y=276.7, then 116 pt of vertical space, then the artifact paragraph and the AI disclosure. Last ink is y=601. The trailing empty region is 109 pt, 17.4% of the column. The internal gap is 116 pt, 18.6%. Both are under a quarter. Page 13’s right column has no body ink. That column is the final column of the last page.

(5) Section 9 starts and ends on page 9. The conclusion heading is at y=300.9 in the right column, and the conclusion text ends on that page before References at y=592.8. Counted body through the conclusion is 9 pages.

(6) The comments line in `research/paper2/arxiv/ARXIV_METADATA.md` is exactly “13 pages, 9 figures, 14 tables.” That matches the PDF: 13 pages, 9 figure captions, 14 table captions.

final_blocking_total: 0

## Coordinator note, 2026-12-05

The rebuild in `53a63c2` added `\vspace{0.16\textheight}` after Table 14, which left a blank band of about a sixth of the page in the left column of page 13. That line is removed from both `appendix.tex` copies. `\nobalance` stays, so page 13 is Table 14, the closing paragraph and Appendix E in the left column, with the right column empty, as the last page of the paper. The package was rebuilt from the tarball alone with `texlive/2025` on discovery: 13 pages, 0 errors, no undefined references, 9 figure and 14 table captions. Pages 1–12 render pixel-identical to the `53a63c2` PDF at 50 dpi. The tarball now carries no macOS extended attributes.

final_blocking_total: 0
