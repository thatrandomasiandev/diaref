# ArXiv paper review

Non-author reading. No paper file was edited.

Sources: `main.tex` title, `sections/abstract.tex`, `sections/introduction.tex`, `sections/conclusion.tex`, the opening of `sections/first.tex`, the shortcut table and “How the evaluation was run” in `sections/evaluation.tex`, `sections/related.tex`, `sections/limits.tex`, `numbers.tex`, and `CLAIMS.md`. Limits was compared with `git show 0fcdc77:research/paper2/draft/sections/limits.tex`. The diff is empty.

## Checks

1. Title. The title in `main.tex` is “Halo Replay: Byte-Identical Incremental Updates for DIAMOND Search Results”.

2. Abstract attribution. The abstract does not call the UniRef50 sample a pass. Each speed sentence names Swiss-Prot or the sample. The wall-clock sentence is “On the sample, that run has no wall-clock gain, a higher peak memory, and a ratio below the `\PassRtwo{}` set in advance.”

3. Numbers in the abstract and the shortcut table. Every reported value is in `numbers.tex`, and the claim ratios are also in `CLAIMS.md`. Column widths were not scored.

| Place | Value | Record |
|---|---|---|
| Abstract, output lines | 37040045 | `\EeightN` |
| Abstract, keep-old | 11948798 | `\EeightKeepD`; C9 |
| Abstract, release database size | 73677316 | `\EeightRelL`; C9 |
| Abstract, sample drop | 1337 | `\EeightDropD`; C9 |
| Abstract, Swiss-Prot ratios | 2.19 and 2.28 | `\VtwoRteShort`, `\VtwoRwShort`; C7 |
| Abstract, percent CPU | 25.0 | `\EeightCpuPct`; C9 states 25.0 as \(1-\EeightUcz/\EeightSco\) |
| Abstract, the two CPU terms | 1633.756 and 2178.629 | `\EeightUcz`, `\EeightSco`; C9 |
| Abstract, threshold | 1.5 | `\PassRtwo`; C3 and C9 |
| Shortcuts, keep-old | 155; 536; 11948798 | `\CtlKeepTe`, `\CtlKeepW`, `\EeightKeepD` |
| Shortcuts, release database size | 61956; 208450; 73677316 | `\CtlRelTe`, `\CtlRelW`, `\EeightRelL` |
| Shortcuts, release order | 0; 21182 | `\VtwoD` and C9 distance 0; `\EeightRelO` |
| Shortcuts, drop-window | 0; 1337 | `\VtwoD`; `\EeightDropD` |
| Shortcuts, both merges | 0 and 0 | `\VtwoD`; C9 “distance 0” |

4. Shortcut table. The six rows are keep-old, the release’s own database size, the release’s own order, dropping records that touch only the changed region, merge by score, and merge by the printed E-value. The Swiss-Prot drop-window cell is “0 lines, order matches”. The caption says Swiss-Prot shows no difference for that drop. The sample drop-window cell is `\EeightDropD`, which is 1337.

5. Related work. It says “No timing against iBLAST or iSeqSearch is reported here” and that the Swiss-Prot ratios compare Halo Replay with a fresh DIAMOND search. It does not say Halo Replay is faster than iBLAST. The iBLAST multiples sit in the iBLAST evaluation cell. No sentence says Halo Replay is first.

6. Limits. The file matches `0fcdc77`. Nothing was dropped. The sentences that remain include node-local RAM, the killed requests and the two peaks, the sample wall ratio `\EeightRwall` against `\EeightR`, Swiss-Prot attempt 2 and its wall ratios, the neighbour query `NP_001307331.1`, and release order both as the first-design failure mode and as a failed ordered-equality control.

“How the evaluation was run” says the sample ratio is below `\PassRtwo{}`. The attempts caption says the completed sample run is exact and ordered and is not a pass. The opening of `sections/first.tex` is outside the sentence list below.

## Sentences that state a speed or a “first”

No sentence in the abstract, introduction, or conclusion says Halo Replay is first. “First” in those sections names the first design.

### Abstract

1. “On Swiss-Prot the ratio of median re-search CPU time to median update CPU time is `\VtwoRteShort{}` on one query set and `\VtwoRwShort{}` on the other.” Record: `\VtwoRteShort` (2.19), `\VtwoRwShort` (2.28), and C7 (`\VtwoRte` 2.193 on \(T_E\), `\VtwoRw` 2.280 on W1). C7 says the abstract prints those short forms. The sentence names Swiss-Prot and does not name \(T_E\) or W1.

2. “On the sample the update uses `\EeightCpuPct{}` percent less CPU time than the re-search, one minus `\EeightUcz{}` divided by `\EeightSco{}`.” Record: `\EeightCpuPct` (25.0), `\EeightUcz` (1633.756), `\EeightSco` (2178.629), and C9.

3. “On the sample, that run has no wall-clock gain, a higher peak memory, and a ratio below the `\PassRtwo{}` set in advance.” Record: `\EeightRwall` (1.01) and C9 for the wall ratio; `\EeightR` (1.33), `\PassRtwo` (1.5), and C9 (“Not a pass against `\PassRtwo`”) for the ratio. The sentence names the sample.

### Introduction

1. “On Swiss-Prot the CPU ratio is `\VtwoRte{}` on \(T_E\) and `\VtwoRw{}` on W1.” Record: `\VtwoRte`, `\VtwoRw`, C7.

2. “On the sample the update uses `\EeightCpuPct{}`% less CPU time than the re-search, with no wall-clock gain, a higher peak memory, and a ratio below `\PassRtwo{}`.” Record: `\EeightCpuPct`, `\EeightRwall`, `\EeightR`, `\PassRtwo`, C9.

3. “On the UniRef50 sample the first design meets the equality and misses the speed: \(d=\SiiiQfourd\), ordered, and \(R=\SiiiNumD/\SiiiDenD=\SiiiRmD\), which is below `\PassRtwo`.” Record: `\SiiiQfourd`, `\SiiiNumD`, `\SiiiDenD`, `\SiiiRmD`, `\PassRtwo`, C3.

4. “The wording for that outcome is exact, not faster.” Record: C3, which fixes that wording.

5. “On Swiss-Prot the second design meets both.” “Both” is the equality and the speed in the UniRef50 sentence above. Record: C7 and `\PassRtwo`.

6. “Every repetition has \(d=\VtwoD\) and is ordered, and \(R_2\) is `\VtwoRte{}` on \(T_E\) and `\VtwoRw{}` on W1.” Record: `\VtwoD`, `\VtwoRte`, `\VtwoRw`, C7.

7. “The first design on the UniRef50 sample is exact, not faster, at \(R=\SiiiRmD\) (C3).” Record: `\SiiiRmD`, C3.

8. “On Swiss-Prot that design is exact at \(R_2\in\{\VtwoRte,\VtwoRw\}\) (C7).” Record: `\VtwoRte`, `\VtwoRw`, C7.

### Conclusion

1. “On Swiss-Prot the CPU ratio is `\VtwoRte{}` and `\VtwoRw{}`.” Record: `\VtwoRte`, `\VtwoRw`, C7.

2. “On the sample the update uses `\EeightCpuPct{}`% less CPU time, with wall ratio `\EeightRwall{}`, a higher peak memory, and a ratio below `\PassRtwo{}`.” Record: `\EeightCpuPct`, `\EeightRwall`, `\EeightR`, `\PassRtwo`, C9.

3. “The first design on the UniRef50 sample is exact and slower than re-searching, at \(R=\SiiiRmD\).” Record: `\SiiiRmD`, C3. “First” names that design.

paper_blocking_total: 0
