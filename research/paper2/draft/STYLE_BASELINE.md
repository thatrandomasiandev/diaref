# Style baseline at c0 = 5cea5bc

Counted by `style_count.py` on the body sections at that commit. The same script is the c1 audit.

A word is a letter-or-digit token in the macro-expanded section after comments, citations, and labels are removed and display math is replaced by one token. A sentence ends at `.`, `!`, or `?`, ignoring decimals and `e.g.`, `i.e.`, `Fig.`, `Sec.`, `vs.`, `Dr.`, `Eq.`, `et al.`. A paragraph is a blank-line block that still contains a sentence after figures, tables, and lists are removed. `j` counts `\Job…`, `\Siii…Job`, `\SiiiExecBind`, and those macros' literal values, including the caption literal `14458824`. `h` counts the hedge phrases listed in `style_count.py`.

| Section | w | n | ell | p | j | h | n/p |
|---|---:|---:|---:|---:|---:|---:|---:|
| abstract | 386 | 18 | 21.4 | 1 | 1 | 2 | 18.00 |
| introduction | 1214 | 76 | 16.0 | 12 | 6 | 8 | 6.33 |
| background | 705 | 49 | 14.4 | 9 | 2 | 7 | 5.44 |
| model | 1563 | 121 | 12.9 | 18 | 4 | 5 | 6.72 |
| incremental | 949 | 61 | 15.6 | 10 | 5 | 1 | 6.10 |
| executor | 754 | 53 | 14.2 | 12 | 7 | 1 | 4.42 |
| correctness | 1090 | 78 | 14.0 | 16 | 13 | 3 | 4.88 |
| scale | 545 | 39 | 14.0 | 8 | 3 | 3 | 4.88 |
| limits | 572 | 47 | 12.2 | 12 | 6 | 5 | 3.92 |
| related | 740 | 46 | 16.1 | 9 | 0 | 10 | 5.11 |
| conclusion | 267 | 12 | 22.2 | 2 | 1 | 2 | 6.00 |
| body | 8785 | 600 |  | 109 | 48 | 47 |  |

Targets for c1, each body section: \(14\le\bar\ell\le 24\) and \(n/p\ge 3\). Abstract words in this counter: 150–250. Body job-ID occurrences: 0. Body hedges: at most \(47/3\), so at most 15, each one attached to a specific result except the single scope paragraph at the end of the introduction.

Sections already inside the length band are introduction, background, incremental, executor, correctness, scale, related, and conclusion. Model (12.9) and limits (12.2) are short of 14. The abstract is one paragraph of 386 words.

## After the prose pass

Same script. Every body section has \(14\le\bar\ell\le 24\) and \(n/p\ge 3\). Abstract words are 230. Body job occurrences are 0. Body hedges are 14, which is below \(47/3\).

| Section | w | n | ell | p | j | h | n/p |
|---|---:|---:|---:|---:|---:|---:|---:|
| abstract | 230 | 12 | 19.2 | 2 | 0 | 1 | 6.00 |
| introduction | 934 | 51 | 18.3 | 7 | 0 | 5 | 7.29 |
| background | 690 | 40 | 17.2 | 10 | 0 | 0 | 4.00 |
| model | 1563 | 96 | 16.3 | 20 | 0 | 2 | 4.80 |
| incremental | 977 | 44 | 22.2 | 10 | 0 | 0 | 4.40 |
| executor | 803 | 46 | 17.5 | 12 | 0 | 0 | 3.83 |
| correctness | 1117 | 60 | 18.6 | 12 | 0 | 1 | 5.00 |
| scale | 581 | 32 | 18.2 | 5 | 0 | 0 | 6.40 |
| limits | 580 | 28 | 20.7 | 7 | 0 | 2 | 4.00 |
| related | 728 | 46 | 15.8 | 12 | 0 | 1 | 3.83 |
| conclusion | 342 | 20 | 17.1 | 6 | 0 | 2 | 3.33 |
| body | 8545 | 475 |  | 103 | 0 | 14 |  |

The three introduction hedges are in the closing scope paragraph. The two model hedges are the conditional proposition and O9. The two limits hedges are the section title and the unmeasured executor cross-check. The one related hedge is the opening sentence. The conclusion hedge names O1, O6, O8, and O9.
