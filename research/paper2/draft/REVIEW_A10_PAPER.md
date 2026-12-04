# A10 paper review

Non-author reading of the Halo Replay draft after the sample-control revision. No section, `numbers.tex`, `CLAIMS.md`, or `main.tex` was edited. Nothing was committed or pushed.

Sources: `sections/abstract.tex`, the sample-control paragraphs in `sections/evaluation.tex` and `sections/limits.tex`, C9 in `CLAIMS.md`, the new macros in `numbers.tex`, and `halo-s3-q4` `research/phase3/V2_RESULT.md` at `dbf190f`. The working tree of that file matches the commit; the diff is empty. The ACM REP 2027 call is https://acm-rep.github.io/2027/cfp/.

## Checks

1. Abstract order and banned wording. Expanded, the abstract runs: the problem and what the user gets; Swiss-Prot, where the second design is exact and faster, with 5 repetitions, distance 0, \(R_2=2.193\) and \(R_2=2.280\); the UniRef50 sample, where the second design is exact and ordered, \(R_2=1.33\), stock CPU 2159.807 to 2193.437, update CPU 1576.029 to 1662.243, wall ratio 1.01, and not a pass against 1.5; then the first design in one clause; then the conditions, including the changed-window record at distance 1. The source contains none of \(\pi_{\mathrm{app}}\), \(L^{*}\), "the pin", "window-only record", or "the witness". `\Lstar` expands to \(10^{10}\). The first-design sentence is one clause: "On the UniRef50 sample the first design is exact, not faster, at distance \(\SiiiQfourd\) and \(R=\SiiiRmD\)."

2. Swiss-Prot and sample numbers in the abstract. Against `04927a1`, the abstract still uses `\RSwiss`, `\VtwoD`, `\VtwoRte`, `\VtwoRw`, `\UniRefSlot`, `\SiiiQfourd`, `\SiiiRmD`, and `\VtwoWitnessDrop`. None of those definitions changed. Swiss-Prot stays on the Swiss-Prot sentences. The sample ratio, clocks, and wall ratio stay inside `\UniRefSlot`. The first-design distance 0 and \(R=0.43\) stay on the UniRef50 sample.

3. The sample is described as exact and ordered and not a pass against 1.5. "Faster" is attached to Swiss-Prot. The sample paragraphs say the recorded run is not a pass.

4. The sample controls paragraph states keep-old distance 11948798, not ordered; drop-window distance 1337, not ordered, with the positive-distance prediction holding; score-only and the printed key at distance 0, not ordered; release \(L\) distance 73677316, not ordered; release order distance 21182, not ordered. It includes the sentence that the first controls job was stopped because a descriptive count scaled as queries times lines, and the verdicts do not use that count. Those distances match `V2_RESULT.md` at `dbf190f`: keep-old in the `15363305` table, and the other five in the `15420712` table. The new macros are `\EeightDropD` 1337, `\EeightRelL` 73677316, and `\EeightRelO` 21182. Score-only and the printed key use `\VtwoD`, which is 0.

5. Limits says keep-old, score-only, the printed key, release \(L\), and release order each fail ordered equality, and that drop-window has distance 1337. The sentence that keep-old is the only sample control with a result is gone.

6. C9 states the three-repetition sample result, the ratio and CPU ranges, the wall ratio, the failed pass, keep-old at `\EeightKeepD`, drop-window at `\EeightDropD` and not ordered, score-only and the printed key at distance 0 and not ordered, release \(L\) at `\EeightRelL` and not ordered, and release order at `\EeightRelO` and not ordered. It does not say five controls did not run.

The ACM REP 2027 call says the page limit is without references and/or appendices. The page count was not scored.

paper_blocking_total: 0
