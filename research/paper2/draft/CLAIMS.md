# Claims

One line per claim. A sentence in the paper is one of these, a definition, or related work.

| Id | Claim | Record |
|---|---|---|
| C1 | A published hit file depends on the cut and on release order. \(d\) is the size of the multiset difference of two hit files. | `sections/problem.tex`; distance definition carried from the background record in `data/SPEC.md` |
| C2 | Theorem 1. Under A1–A4 the keep-order insert equals the uncut file as ordered bytes. | `halo-s3-q4/research/phase3/V2_DESIGN.md:39-54` |
| C3 | v1 on the UniRef50 sample: \(d=0\), ordered, \(R=\SiiiNum/\SiiiDen=\SiiiRm\), below \(1.5\). Wording: exact, not faster. | `numbers.tex` `\SiiiQfourd`, `\SiiiNum`, `\SiiiDen`, `\SiiiRm` from `S3_Q4_RESULT.md` |
| C4 | v1 is slow because release order puts \(\lambda=\EvLambda\) of the letters in the searched window, and a per-release letter count forces replay when the release changes. | `numbers.tex` `\EvLambda` from the v1 instrumentation result |
| C5 | Q2 block distance is \(\SiiiQtwod\). That distance is DIAMOND's ranking step. With ranking off the distance is \(\EvQRankOff\). | `numbers.tex` `\SiiiQtwod`, `\EvQRankOff` |
| C6 | v2 fixes \(L^{*}=\Lstar\), orders the reference by \(\pi_{\mathrm{app}}\), and inserts by the key \((e,-\mathrm{score},\pi)\). An unchanged query with nothing in \(T\) keeps its original bytes and runs no search. Every registered search uses the whole query file. | `V2_DESIGN.md:9-47`; `V2_REGISTRATION.md` amendment A3 |
| C7 | v2 on Swiss-Prot, five repetitions: every repetition has \(d=0\) and is ordered. \(R_2=\VtwoRte\) on \(T_E\) and \(\VtwoRw\) on W1. The abstract prints those ratios as \VtwoRteShort{} and \VtwoRwShort{}. Wall ratios \(\VtwoRteWall\) and \(\VtwoRwWall\) are reported and do not decide the pass. The evaluation also reports the five controls that failed ordered equality. | `V2_RESULT.md:9`, `:43`, `:68`, `:74` |
| C8 | Window-only records cannot be dropped. The witness publishes \(d=0\) and ordered, and the drop-window edge has distance \(\VtwoWitnessDrop\) and is not ordered. | `V2_RESULT.md:85` |
| C9 | v2 on the UniRef50 sample, three repetitions: every repetition has \(d=0\) and is ordered. \(R_2=\EeightR\), stock CPU from \(\EeightSmin\) to \(\EeightSmax\), update CPU from \(\EeightUmin\) to \(\EeightUmax\). The abstract's 25.0 percent less CPU time is \(1-\EeightUcz/\EeightSco\). \(R_2^{\mathrm{wall}}=\EeightRwall\). Not a pass against \(\PassRtwo\). Keep-old fails ordered equality at distance \(\EeightKeepD\). Drop-window has distance \(\EeightDropD\) and is not ordered. Score-only and the printed key have distance 0 and are not ordered. Release \(L\) has distance \(\EeightRelL\) and is not ordered. Release order has distance \(\EeightRelO\) and is not ordered. | `halo-s3-q4` `V2_RESULT.md` at `b051b7d` for the ratio and the clocks, at `f6ac640` for keep-old, and `dbf190f` for the five remaining controls. |
| C10 | Observed, not explained: a query's hits can depend on its successor in the query file. The stage is not located. | `NEIGHBOUR_EXAMPLE.md`, discrimination section. No further mechanism. |

The Q1–Q7 table in the first-design section reports the registered v1 outcomes already stored as `\SiiiQfourd`, `\SiiiQtwod`, `\SiiiQthreed`, `\SiiiRm`, `\SiiiQsixDumps`, `\SiiiQsevend`, and `\SiiiQsevenSplice`. It adds no claim beyond C3–C5.
