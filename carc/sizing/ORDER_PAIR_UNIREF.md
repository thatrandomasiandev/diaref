# UniRef50 order: 2026_03 → 2026_04

exploratory. s3=false. speed_claim=false. Not S3. Not O1. No speed claim.

Does not edit `INTERPRET_PAIR_UNIREF.md`. The density claim stays suspended there.
This file is the measurement.

Job 14954459. Clone `/scratch1/jjt_373/halo-carc/clones/order-ae775c98a706`
at `ae775c98a706c6e091d743498611bc6d2ff6e1d0` (`clone_dirty=no`).
Elapsed 00:40:34. MaxRSS 2254800K (2.15 GiB). Exit 0.
OUT `/scratch1/jjt_373/halo-carc/exploratory/order-uniref-14954459/`.
`pair_stream.py` sha256 `8d420ee4…df55` (imported, not edited).

Inputs matched `INPUTS_PAIR_STREAM.md`: fa03 size 16956977217 sha256
`75b84190…d6bc`; fa04 size 9182717121 md5 `0dd988dc…e396`.

Neighbour comparisons use the first 8 bytes of the identity. Expected
colliding pairs among \(\sim 8\times 10^7\) ids: \(\approx 1.7\times 10^{-4}\).

## §1 (*measured*)

| Check | Value | Gate |
|---|---:|---|
| \(n_0\) | 38,840,027 | equal |
| \(n_1\) | 41,243,524 | equal |
| \(\|U\|\) | 32,332,822 | equal |
| \(\|\Delta\|\) | 8,910,702 | equal |
| \(\|\mathrm{Rm}\|\) | 6,507,205 | equal |
| \(\|U\|+\|\Delta\|=n_1\) | true | |
| \(\|U\|+\|\mathrm{Rm}\|=n_0\) | true | |
| duplicate digest | none | |

\(L_0=12{,}182{,}780{,}325\), so \(\bar L_0=313.6656\) (the brief's 313.7).
\(L_0\) matches PAIR 14874901.

Short records (\(|s|<48\)): \(q_0=682{,}520/n_0=0.01757\),
\(q_1=875{,}695/n_1=0.02123\).

## T1 (*measured*)

\[
a_U=0.10523,\qquad \ell=0.04986,\qquad |\mathrm{LIS}|=1{,}612{,}010.
\]

Adjacent induced pairs: 3,402,502 of \(|U|-1\).

## T2 (*measured*)

| Set | Count | / \(\|U\|\) |
|---|---:|---:|
| \(C_0\) | 1,896,863 | 0.0587 |
| \(C_\Delta\) | 10,932,656 | 0.3381 |
| \(C_R\) | 19,503,303 | 0.6032 |

Partition: \(1{,}896{,}863+10{,}932{,}656+19{,}503{,}303=32{,}332{,}822\).

Of \(C_\Delta\): via Δ only 3,869,072; via Rm only 4,015,951; via both 3,047,633.

\[
|C_\Delta\cup C_R|=30{,}435{,}959,\qquad
\big|30{,}435{,}959-30{,}437{,}034\big|=1{,}075
\le n_1(q_0+q_1)=1{,}600{,}451.
\]

The one-hop check **holds**. The count \(30{,}435{,}959\) is also the frozen
B2 `W_window_only` at \((8,8)\). The sets were not joined; the cardinalities
match. \((48,36)\) window-only is 1,075 larger. No U record is a left-edge
record of either release (`left_edge=0`); one U record is a right-edge record.

## T3 (*measured*; \(a_U<0.99\))

| | \(s\) (non-increasing \(n=\)) | \(s^{\mathrm{tie}}\) under \(K=(-n,-\mathrm{length},\mathrm{acc})\) |
|---|---:|---:|
| 2026_03 | 0.8517 | 0.5419 |
| 2026_04 | 0.8534 | 0.5520 |

No missing `n=`. Fraction of \(U\) whose `n=` differs: 0
(\(u\_n\_mismatch=0\)), as required when the digest covers the header.

Accessions in both releases: 36,334,328, which equals
\(n_0-\texttt{AC\_removed}\). Of those, `n=` differs for 3,125,115.
B1's \(c_n\) on header-only records is 3,125,107. The difference is 8.
Shared accessions are \(U\) plus header-only plus the 10 sequence-changed
records. \(U\) contributes 0 n-differences, so the extra 8 sit among those
10. That is arithmetic on the counts, not a per-record join.

## Verdict

**H_R holds.** \(a_U=0.105<0.5\) and \(|C_R|/|U|=0.603\ge 0.30\).

**H_D does not.** \(a_U\) and \(\ell\) are far below 0.99,
\(|C_R|/|U|\) is far above 0.01, and \(|C_\Delta|/|U|=0.338<0.90\).

Not mixed.

The guess that \(s_1\) is near 1 is false: \(s_1=0.853\), and the
tie-broken key is only 0.552. The file is not sorted by decreasing `n=`.

## Paper-ready sentence

Releases reorder unchanged records (\(a_U=0.105\), \(|C_R|/|U|=0.603\)).
\(C_R\) is 0.473 of \(n_1\) and \(C_\Delta\) is 0.265 of \(n_1\); neither is the
whole of \(f_L=0.954\). Their union has the same count as `W_window_only`
at \((8,8)\) (sets not joined). Consequently
\(R_m\le 1/f_L=1.04818<1.5\), so F3. The F3 bound uses the frozen PAIR
\(f_L\) and does not depend on which neighbour class is larger.

\(f_L=39{,}347{,}736/41{,}243{,}524\) is the frozen PAIR value, not a new \(W\).
The brief's "\(\le 1.048\)" is a three-decimal rounding; the quotient is
1.04818, which is still \(<1.5\).
