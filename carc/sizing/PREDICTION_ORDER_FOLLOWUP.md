# Predictions: letter bound and set join (before the UniRef jobs)

exploratory. s3=false. speed_claim=false.

Committed before the UniRef-scale T1 and T2 jobs. Thresholds are not fit to them.
"\(f_L \ge 0.954\)" stays suspended: 0.954 is a record fraction.

## Inclusion, from frozen `nrec.sigma`

The before-loop emits `S` and only then `R<id-hex>/…`, and it stops when the
budget hits 0. So \(B=1\) is a separator alone and does **not** contain the
left neighbour's identity. The same is true of \(A=1\) on the right. The claim
as written for every \(B,A\ge 1\) is false. No UniRef letter is subtracted for
that hole: the radii in use are \((48,36)\) and \((8,8)\), both at least 2.

Corrected statement. If \(B\ge 2\) and \(A\ge 2\), and the left neighbour
identities differ:

- both indices have a left neighbour: both signatures contain `R<id-hex>` of
  that neighbour, and the hex strings differ;
- exactly one index is at the file edge: that side is `E<B>` and the other
  begins with `S`.

The right neighbour is the same argument with \(A\ge 2\). So \(N_0\ne N_1\)
implies \(\sigma\) differs. Those records are retained, hence in \(W\).
\(\Delta\subseteq W\) by definition. Therefore

\[
W_{(B,A)}\supseteq R_1\setminus C_0
\qquad(B\ge 2,\ A\ge 2).
\]

No edge-case letters are subtracted at these radii. \(C_*\) is labelled with
64-bit prefixes; the proof is for the full identity. T2 measures that gap.
It is not used to change this statement.

## T1

\[
L(C_0)/L_1 \le 0.10,
\qquad
1/\underline{f}_L < 1.12,
\qquad
\underline{f}_L = 1 - L(C_0)/L_1.
\]

The record fraction \(|C_0|/n_1 = 1{,}896{,}863/41{,}243{,}524 = 0.046\) is why
0.10 is the letter prediction, not a measurement. The second inequality
follows from the first when the first holds, since \(1/0.90 = 1.111\ldots\).

F3 at this scale, pre-registered: \(1/\underline{f}_L < 1.5\) iff
\(\underline{f}_L > 2/3\) iff \(L(C_0) < L_1/3\). The reported
\(1/\underline{f}_L\) is the exact ratio, and also that ratio ceilinged to
4 significant figures. It is not written as \(\le 1.048\).

## T2

At \((8,8)\),

\[
|W^{\mathrm{wo}}_{(8,8)}\,\triangle\,(C_\Delta\cup C_R)| \le 1{,}600{,}451,
\]

which is \(n_1(q_0+q_1)\) from the order job. A miss is a finding. It does not
move this number. Set equality is claimed only if the difference is 0.
