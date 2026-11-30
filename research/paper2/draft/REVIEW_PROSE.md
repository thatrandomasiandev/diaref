# Independent review

## Summary

Halo Replay wraps an unmodified aligner so that a sharded search and a release update either publish the ordered bytes of one uncut run of a restricted command, or refuse. The checked partition is exact on 36 of 36 cells of the Swiss-Prot files used to build the checker, and on the UniRef50 sample \(E^{(8)}\), with distance 0 and matching ordered bytes. The splice control has distance 87 on that sample and 15 on the Swiss-Prot development run. The measured ratio on the sample is 0.43, below 1.5. The abstract, introduction claim (5), and the conclusion name the registered outcome F3 as exact always, value release-dependent. O1, O6, O8, and O9 remain open in the abstract, the introduction, the model, the limits section, and the conclusion. The introduction says there is no speed claim, Section 6 says none of its cells is a speed result, and Section 8 says nothing in the paper is a wall-clock claim. Section 1 and Section 7 state the 2026_04 UniRef50 release size as a size and state that the measurements use \(E^{(8)}\), not that release. This matches the thesis.

The qualifiers from the last review are in the PDF: claim (5) names F3 as exact always, value release-dependent; the conclusion says “On the Swiss-Prot development runs” for the 36-of-36 match; claim (1) says “development cells”; claim (3) says “the development run of Swiss-Prot 2026_03 to 2026_04”; the abstract says O1, O6, O8, and O9 remain open; the splice distance 15 is on the Swiss-Prot development run; and related work no longer says which texts were opened.

## Weakest passages

1. Section 8 (Limits and open obligations), with the same limit in Section 3. “O1 is open: we claim that every cross-record read under \(\theta_{\mathrm{nr}}\) at commit 6dc57174369ba131d35a21db9735a48ac01e6610 stays inside \(\rho_Q\) and \(\rho_E\). The development matches, including the two-axis window test, do not establish that claim.” Section 3 says a missed pair whose subject never entered \(U_G\) produces no kept row and cannot trip \(\tau\), and that the byte-identity sentence is a conditional proposition, not a completed argument. Exact cells are reported while the hypotheses that would make a cut exact stay open, and the gate cannot see an omission.

2. Section 6.4 (Query-edit cell on the sample). “\(H_Q\) was predicted true and is false; that failure stands, and we do not call it a bug.” The same paragraph says 9 of 18 unedited queries lie from 676 to 16613 letters outside the edit halo and are in \(G^{*}\) because a neighbor window changed. A pre-registered neighborhood claim on the sample is false, and the text leaves it without a consequence for the exactness result.

3. Section 8, after the same statement in Section 5. “Until that function is the same code as those runs, a caller of the package update entry point is not running the rule this paper reports.” The deletion-neighborhood function still implements the mapped interval that dropped WP_000107384.1 against VHUA_METVO. The exact incremental cells used the maintained window instead.

## Blocking items

None remain.

No claim in the body is stronger or weaker than at 5cea5bc. The diff replaces job pointers with artifact labels, joins sentences, and moves hedges that the paper still states: Section 6 still says that none of its cells closes the four obligations and that none of them is a speed result, and the introduction still says there is no speed claim. Section 2.1 no longer says in that subsection that an exact cell is not a discharge of the open obligations. That is the same limit Section 6 states, not a stronger exactness claim. Section 8 says “paired stocks matched” where 5cea5bc said “paired stocks in the development jobs matched,” and Section 3 still says “Paired development stocks matched,” with O8 left open. The BLAST+ comparison is still only on the Swiss-Prot files used to build the checker, at distance 0. The sentence that a review finished after submission is in the appendix.

No raw job number and no Job macro appear before the appendix. No sentence in the body is a process note about opening a file or a PDF. Those notes are in the appendix. No sentence makes the release of 41243524 sequences the database that was searched. The stock split of distance 14 is named as stock DIAMOND on Swiss-Prot, and Section 7 says the search used \(E^{(8)}\).

paper_blocking_total: 0
