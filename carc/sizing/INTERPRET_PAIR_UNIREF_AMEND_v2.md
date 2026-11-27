# Amendment v2 (not applied)

exploratory. s3=false. speed_claim=false.

Draft only. v1 (`INTERPRET_PAIR_UNIREF_AMEND.md`) stays as it was.
`INTERPRET_PAIR_UNIREF.md`, `CLAIMS.md`, and `paper/main.tex` are not edited.
`CLAIMS.md` and `main.tex` live on `paper2-draft`, not in this repo.

The bound is in letters. The record fraction 0.954 is not this bound.

## What would replace claim (b), if approved

H_R still holds on records: \(a_U=0.105\) and \(|C_R|/|U|=0.603\).
That is 60.3% of unchanged records, not 60.3% of letters.
\(C_R\) is 0.4229 of \(L_1\) and \(C_\Delta\) is 0.3085 of \(L_1\).

For every radius with \(B\ge 2\) and \(A\ge 2\), including \((48,36)\) and \((8,8)\),

\[
\underline{f}_L = 1 - L(C_0)/L_1 = 0.9622995.
\]

A four-decimal lower bound is 0.9622, not 0.9623. So \(L(W)/L_1 \ge 0.9622\)
under the \(N_{\mathrm{rec}}\) rule at every radius with \(B\ge 2\) and \(A\ge 2\),
including \((48,36)\) and \((8,8)\), and the same is true of \(L(W\cup H)/L_1\).
The exact \(1/\underline{f}_L\) is 1.03918. Ceiling to 4 significant figures
is 1.040, which is \(< 1.05\) and \(< 1.5\). F3 holds. This is not \(\le 1.048\).
At \((8,8)\) the letter mass of \(W\) equals \(L_1-L(C_0)\), because T2 is a set
equality. At \((48,36)\) the same quantity is only a lower bound.

T2 ran. At \((8,8)\),

\[
W^{\mathrm{wo}}_{(8,8)} = C_\Delta \cup C_R
\]

as sets: the symmetric difference is 0, with nothing on either the short
(\(|s|<8\)) side or the long side. The \(B=1\) hole in the inclusion does not
apply at this radius.

Sequence change remains 10 records. Claim (c), the header counterfactual,
is unchanged.

## Claims this draft would touch

| Place | What | If approved |
|---|---|---|
| Frozen memo claim (b) and the "density saturation" sentence | cause and the bound | replace the cause with the reorder share and the bound with \(\underline{f}_L\) |
| "\(f_L \ge 0.954\)" used as a letter bound | records, not letters | drop it |
| Claim (a), the recompute set is large | letter lower bound 0.9622 under \(N_{\mathrm{rec}}\) | the size claim survives in letters |
| Claim (c) | header metadata | unchanged |
| `paper/main.tex`, `CLAIMS.md` | not in this repo / not edited | still not edited |

## Sentence

Between UniRef50 2026_03 and 2026_04, 60.3% of unchanged records gain new neighbours by reordering alone; under the \(N_{\mathrm{rec}}\) window rule at least 0.9622 of letters are recomputed, so replay under that rule saves at most a factor 1.040.
