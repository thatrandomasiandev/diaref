# Protocol: UniRef50 induced order (exploratory)

s3=false. speed_claim=false. Not S3. Not O1. No speed claim.

The suspended claim — "window-only dominance is explained by Δ density" — stays
suspended until `ORDER_PAIR_UNIREF.md`. This protocol does not edit
`INTERPRET_PAIR_UNIREF.md`, `RESULTS_PAIR_STREAM_FULL.md`, or the PAIR file.

Frozen, not edited: `nrec/nrec.py`, `carc/sizing/pair_stream.py`
(sha256 `8d420ee4df73e8066790e51f63a89f27e5fbccb2ee2dd0e8dc920f53b436df55`),
`carc/sizing/xml_to_fasta.py`, `halo/update.py`, `halo/contract.py`,
`engineering/fast_update.py`.

## What this is not inventing

\(a_U\) is the fraction of pairs that stay adjacent after deleting insertions and
deletions. \(\ell\) is the length of the longest increasing subsequence of the
induced rank permutation, computed by patience sorting. That algorithm is
Fredman, Discrete Mathematics 11:29–35 (1975), and the pile argument in
Aldous & Diaconis, Bulletin of the AMS 36(4):413–432 (1999). Applying it to
these two FASTA streams is a measurement, not a new method.

UniProt's UniRef README ranks *members inside a cluster* (annotation quality,
annotation score, organism, length). It does not state that the FASTA *file*
is sorted by `n=`. Whether \(s_t\) is near 1 is measured, not assumed.

## Identity and sets

\[
d(r)=\mathrm{sha256}(\mathrm{utf8}(h_r+\texttt{"\\n"}+s_r))
\]

as in `pair_stream.index_release`. \(U=D_0\cap D_1\), \(\Delta=D_1\setminus D_0\),
\(\mathrm{Rm}=D_0\setminus D_1\). Multiplicity must be 1. Neighbour identities
used only in the \(C\) partition are the first 8 bytes (64 bits). Expected
colliding pairs among \(\sim 8\times 10^7\) ids:
\(\binom{8\times 10^7}{2}/2^{64}\approx 1.7\times 10^{-4}\).

⊥ is the empty neighbour at a file edge. It is not a hash and is not a member
of \(\Delta\) or \(\mathrm{Rm}\).

## §1 stop (before T1)

On the UniRef gate, stop unless

\[
|U|=32{,}332{,}822,\quad |\Delta|=8{,}910{,}702,\quad |\mathrm{Rm}|=6{,}507{,}205,
\]

\[
|U|+|\Delta|=n_1=41{,}243{,}524,\quad |U|+|\mathrm{Rm}|=n_0=38{,}840{,}027,
\]

and no duplicate digest. Also stop on input mismatch against
`INPUTS_PAIR_STREAM.md`: `from_xml_2026_03.fasta` size `16956977217` sha256
`75b84190…d6bc`; `uniref50_current.fasta.gz` size `9182717121` md5
`0dd988dc…e396` (that file's registered digest is md5, not sha256).

\(q_t=|\{r:|s_r|<48\}|/n_t\) is reported. \(\bar L_0=L_0/n_0\) is reported.
\(L_0=12{,}182{,}780{,}325\) is checked and recorded; a mismatch is a finding
in the memo, not by itself a stop (the stop list is the set equalities and
the input digests).

\(|U|<2\): \(a_U=1\) and \(\ell=1\) by vacuity. The UniRef gate cannot hit this.

## T1, T2, T3

T1. \(a_U\) and \(\ell=|\mathrm{LIS}|/|U|\) on \(\rho_1\circ u_0\), LIS over
`array('I')`.

T2. For \(x\in U\), \(N_t(x)=(\lambda_t(x),\rho_t(x))\), with ⊥ at a file edge.

\[
\begin{align*}
C_0 &= \{x: N_0(x)=N_1(x)\},\\
C_\Delta &= \{x: N_0(x)\ne N_1(x)\ \wedge\ (N_1(x)\cap\Delta\ne\varnothing\ \vee\ N_0(x)\cap\mathrm{Rm}\ne\varnothing)\},\\
C_R &= U\setminus(C_0\cup C_\Delta).
\end{align*}
\]

\(C_R\) is the residual: every old and new neighbour is an unchanged identity
(or ⊥), but the neighbour pair differs. A record that touches \(\Delta\) or
\(\mathrm{Rm}\) is \(C_\Delta\), not \(C_R\). That makes \(|C_R|/|U|\ge 0.30\)
stricter than \(a_U\) alone. The rule is not changed after the run.
Require \(|C_0|+|C_\Delta|+|C_R|=|U|\) or stop (`PARTITION_FAIL`). One-hop check:

\[
\big||C_\Delta\cup C_R|-30{,}437{,}034\big|\le n_1(q_0+q_1).
\]

A miss is reported and the job continues. Definitions are not retuned.

T3 runs only if \(a_U<0.99\). \(s_t\) is the fraction of adjacent pairs with
\(m(r_j)\ge m(r_{j+1})\), \(m=\) the `n=` field from `parse_uniref_header`
(reused, not rewritten). Tie-break, registered here:

\[
K=(-m,-\mathrm{length},\mathrm{accession})
\]

and \(s_t^{\mathrm{tie}}\) is the fraction of adjacent pairs with
\(K(r_j)\le K(r_{j+1})\) in lexicographic order. Missing `n=` does not count
as ordered. Also report the fraction of \(U\) whose `n=` differs (same
digest: expected 0, because the digest covers the header) and the count of
accessions present in both releases whose `n=` differs (the B1 check against
\(c_n=3{,}125{,}107\)).

## Resources

2 CPUs, 16G, `epyc-7513`, `biyik_1165`, `main`. Test job requests 1 h.
Full job requests 8 h. Neither raises `--mem` or `--time` above 16G / 8 h.
External `sort -S 2G`. Target peak ≤ 12 GiB. Stop and report if MaxRSS > 14 GiB
(do not resubmit). Fresh OUT per job. `python3 -I`. Read-only inputs.

## Verdict rule (applied only after the full job)

- **H_D** iff \(a_U\ge 0.99\) and \(\ell\ge 0.99\) and \(|C_R|/|U|\le 0.01\) and
  \(|C_\Delta|/|U|\ge 0.90\).
  The last conjunct is required because, under an independence calculation
  with \(p=0.216\) and \(g=0.180\), order preservation alone gives
  \(|W|/n_1\approx 0.47\), which is not the measured 0.954.
- **H_R** iff \(a_U<0.5\) and \(|C_R|/|U|\ge 0.30\).
- Otherwise **mixed**. The two hypotheses are mutually exclusive on \(a_U\).

The expectation that UniRef50 is ordered by cluster size is a guess, not a
prediction and not a stop.

## Paper sentence (after the verdict; not paper text)

Name one cause only if its hypothesis holds: "releases reorder unchanged
records" under H_R, or "dense interleaved Δ" under H_D. Mixed does not pick
one. In every case state \(R_m\le 1/f_L\) with \(f_L=|W|/n_1=0.954\) from the
frozen PAIR, and that this quotient is \(<1.5\), so F3. Do not edit GATES,
`CLAIMS.md`, or `main.tex`.
