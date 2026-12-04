Non-author reading of the DiaRef draft against the approved abstract, the title, `\sys`, the artifact sentence, and `CLAIMS.md`. No section, `main.tex`, `numbers.tex`, `CLAIMS.md`, or arXiv source was edited.

1. Title. `main.tex` titles the paper “DiaRef: exact and incremental DIAMOND searches across reference releases”.

2. Abstract. Joining `sections/abstract.tex` and reading `\%` as percent and `$\times$` as times reproduces the approved paragraph. No other token differs.

3. `\sys`. `\newcommand{\sys}{DiaRef}` prints DiaRef.

4. Halo Replay. The only reader-visible “Halo Replay” in `sections/*.tex` is the development sentence in the artifact appendix: “During development the method was called Halo Replay, and the code and records use the prefixes `halo` and `V2`.”

5. Abstract numbers.
- 11,948,798 is `\EeightKeepD`, the C9 keep-old distance.
- 73,677,316 is `\EeightRelL`, the C9 release-\(L\) distance.
- 37,040,045 is `\EeightN`, the recorded published line count on the UniRef50 sample, used with C9.
- 2.19 and 2.28 are `\VtwoRteShort` and `\VtwoRwShort`, the two-decimal forms C7 says the abstract prints (`\VtwoRte` 2.193 and `\VtwoRw` 2.280).
- 25% is C9’s 25.0 percent, \(1-\EeightUcz/\EeightSco\) (`\EeightCpuPct` 25.0).
- 1.5 is `\PassRtwo`, the C9 threshold the sample does not pass.

diaref_blocking_total: 0
