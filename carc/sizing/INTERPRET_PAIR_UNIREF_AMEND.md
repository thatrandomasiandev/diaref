# Amendment draft: replace "density saturation" (not applied)

exploratory. s3=false. speed_claim=false.

Status: draft. `INTERPRET_PAIR_UNIREF.md` at `54fb6ba` is frozen and is not
edited. `CLAIMS.md` is not in this repo. `paper/main.tex` does not state
this claim and was not edited. Do not apply this draft until it is approved.

## What is withdrawn

In the frozen memo, claim (b) and the H2 verdict say the mid-radius plateau
is "density saturation": window-only dominance because \(\Delta\) is dense
inside \(\sigma\). Registered H_D required \(a_U\ge 0.99\), \(\ell\ge 0.99\),
\(|C_R|/|U|\le 0.01\), and \(|C_\Delta|/|U|\ge 0.90\). None of those hold
(job 14954459; see `ORDER_PAIR_UNIREF.md`).

## What replaces it

H_R holds: \(a_U=0.105\) and \(|C_R|/|U|=0.603\). Of the unchanged identities,
60.3% are \(C_R\) (neighbours differ, and every neighbour is unchanged or ⊥),
33.8% are \(C_\Delta\) (a neighbour lies in \(\Delta\) or \(\mathrm{Rm}\)),
and 5.9% are \(C_0\). \(C_R\) is 0.473 of \(n_1\); \(C_\Delta\) is 0.265 of \(n_1\).
Reorder is the larger neighbour class. It is not the whole of \(f_L\).

The one-hop check holds: \(|C_\Delta\cup C_R|=30{,}435{,}959\) and
\(|30{,}435{,}959-30{,}437{,}034|=1{,}075\), inside the short-record tolerance.
That count equals B2's `W_window_only` at \((8,8)\). The sets were not joined,
so this is consistent with immediate-neighbour change already being visible
to an 8-letter window, not a proof of that mechanism. H_D's requirement
\(|C_\Delta|/|U|\ge 0.90\) fails. That rejects the registered anti-cluster
story; it does not measure how \(\Delta\) is spaced.

Sequence change remains 10 records. That half of the old sentence stands.
Header-in-identity (claim (c), about 0.009 of \(n_1\)) is untouched.

## Claims affected

| Place | Claim | Action if approved |
|---|---|---|
| `INTERPRET_PAIR_UNIREF.md` claim (b) and the H2 "density saturation" sentence | cause of \(f_L\ge 0.954\) | this draft would replace that cause; the file is not edited |
| Suspended sentence "window-only dominance is explained by Δ density" | same | this draft would drop it |
| Claim (a), \(\|W\|/n_1=0.954\) | the size of the recompute set | unchanged; the cause sentence is (b) |
| Claim (c), header metadata \(\approx 0.009\) of \(n_1\) | counterfactual identity | unchanged |
| `paper/main.tex` | no such sentence present | not edited |
| `CLAIMS.md` | not in this repo | not edited |

## Sentence to use if the draft is approved

Releases reorder unchanged records (\(a_U=0.105\), \(|C_R|/|U|=0.603\)).
\(C_R\) is 0.473 of \(n_1\) and \(C_\Delta\) is 0.265 of \(n_1\); neither is the
whole of \(f_L=0.954\). The union has the same count as `W_window_only` at
\((8,8)\) (sets not joined). Consequently \(R_m\le 1/f_L=1.04818<1.5\), so F3.
