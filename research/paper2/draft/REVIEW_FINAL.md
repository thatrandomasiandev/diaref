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
