# Predictions: UniRef50 induced order

exploratory. s3=false. speed_claim=false.

Committed before the UniRef-scale job. Thresholds below are not fit to that job.
The synthetic gate may already have run; it does not observe UniRef.

## H_D (order preserved, and Δ anti-clustered)

\[
a_U \ge 0.99 \wedge \ell \ge 0.99 \wedge |C_R|/|U| \le 0.01 \wedge |C_\Delta|/|U| \ge 0.90 .
\]

The anti-cluster conjunct is part of H_D. Without it, an independence model

\[
|W|/n_1 \approx 1-(1-p)(1-g)^2 = 1-0.784\times 0.672 = 0.473,
\]

with \(p=|\Delta|/n_1=0.216\) and
\(g=(4{,}909{,}196+2{,}505{,}699)/41{,}243{,}524=0.180\), contradicts the frozen
\(|W|/n_1=0.954\). H_D is the hypothesis that would still attribute that 0.954
to dense interleaved \(\Delta\).

## H_R (reorder)

\[
a_U < 0.5 \wedge |C_R|/|U| \ge 0.30 .
\]

## Else

Mixed. Report the four numbers. Do not move a threshold after seeing them.

## Not a prediction

A guess, recorded so it is not later mistaken for evidence: the coordinator
expects H_R, and expects \(s_1\) near 1 if the FASTA is ordered by decreasing
`n=`. UniProt's README does not say the file is sorted that way. T3 is the
measurement. \(s_t\) has no registered numeric threshold.

## One-hop check

\[
\big||C_\Delta\cup C_R|-30{,}437{,}034\big| \le n_1(q_0+q_1).
\]

Failure is a finding. It does not flip H_D / H_R and it does not authorize a
new radius or a new neighbour definition.

## \(f_L\) consequence (uses the frozen PAIR, not this job's \(W\))

\(f_L=39{,}347{,}736/41{,}243{,}524=0.95403\). Then
\(1/f_L=1.04818\), which is \(<1.5\). The sentence may say
\(R_m\le 1/f_L<1.5\), so F3. It may not replace 1.04818 with a cutoff the
quotient does not satisfy.
