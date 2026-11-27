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
60.3% are a pure reorder (\(C_R\)), 33.8% touch a \(\Delta\) or \(\mathrm{Rm}\)
neighbour (\(C_\Delta\)), and 5.9% keep both immediate neighbours (\(C_0\)).

The one-hop check holds: \(|C_\Delta\cup C_R|=30{,}435{,}959\) and
\(|30{,}435{,}959-30{,}437{,}034|=1{,}075\), inside the short-record tolerance.
That same count is B2's `W_window_only` at \((8,8)\). Cardinalities match;
the sets were not joined. The \((48,36)\) window-only count is 1,075 larger.
The plateau from \((8,8)\) to \((48,36)\) is the immediate-neighbour change
already seen by an 8-letter window, not an anti-clustered \(\Delta\).

Sequence change remains 10 records. That half of the old sentence stands.
Header-in-identity (claim (c), about 0.009 of \(n_1\)) is untouched.

## Claims affected

| Place | Claim | Action |
|---|---|---|
| `INTERPRET_PAIR_UNIREF.md` claim (b) and the H2 "density saturation" sentence | cause of \(f_L\ge 0.954\) | superseded by this draft; file not edited |
| Suspended sentence "window-only dominance is explained by Δ density" | same | withdrawn |
| Claim (a), \(\|W\|/n_1=0.954\) | the size of the recompute set | unchanged; cause sentence is (b) |
| Claim (c), header metadata \(\approx 0.009\) of \(n_1\) | counterfactual identity | unchanged |
| `paper/main.tex` | no such sentence present | not edited |
| `CLAIMS.md` | not in this repo | not edited |

## Sentence to use if the draft is approved

Releases reorder unchanged records (\(a_U=0.105\), \(|C_R|/|U|=0.603\)),
and that reordering is what these measurements support for \(f_L=0.954\);
consequently \(R_m\le 1/f_L=1.04818<1.5\), so F3.
