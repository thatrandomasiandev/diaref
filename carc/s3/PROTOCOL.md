# S3 protocol sketch, unsubmitted

Status: draft only. This tree is not registered, is not approved, and must not be submitted until the user approves S3 and R5 reports blocking 0. The sbatch files in this directory are guard templates, not S3 execution.

## Inputs

- Fresh query lists only: `Q`, `Q_1e4`, and `Q_1e3` from commit `f64577f5141e8f4b909ea0a16e0f2095cea281e2`.
- Query index paths:
  - `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q.json`
  - `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e4.json`
  - `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e3.json`
- UniRef50 2026_04 is on disk with md5 `0dd988dc772143255691f30c0fb9e396`. Job `14432989_0` counted \(n=41243524\) and \(L=12727386480\). The release-note cluster count is equal to that \(n\) on this file and is still not the definition of \(L\).
- UniRef50 2026_03 is unresolved: job `14396152` failed before extraction, and job `14432988` is the listing. Q4 cannot run until a second release exists. Q1, Q2, Q3, Q5, Q6, and Q7 need only 2026_04.
- \(L^\star\) is unknown. Arithmetic candidates, not confirmed values: \(m_D=8\) so \(L/m_D=1590923310\), and \(m_B=32\) so \(L/m_B=397730827.5\), with \(8\mid 32\). Both wait on \(L^\star\) and Q0. \(E^{(m_B)}\subseteq E^{(m_D)}\).

## Cells

Every DIAMOND S3 search uses \(\theta^{*}_{\mathrm{nr}}=\theta_{\mathrm{nr}}+\texttt{--algo 0}\), including stock, `--multiprocessing`, discovery, and replay. The driver appends `--algo 0`. `halo/contract.py` is not edited. Every such log must contain `Algorithm: Double-indexed`. \(L/m_D\) is above \(2^{28}\), so automatic `--algo` is not used.

Every result table must keep separate columns for measured values, arithmetic, and predictions. S3 cells are:

1. Q1 exactness: partitioned and incremental \(\theta^{*}_{\mathrm{nr}}\) against single-block \(\theta^{*}_{\mathrm{nr}}\) stock on \(E^{(m_D)}\). Prediction \(d=0\).
2. Q2 stock cut-dependence: \(\theta_{\mathrm{def}}\) multi-block against single-block on \(E^{(m_D)}\), reporting \(d\) and \(\phi\). This question does not use \(\theta^{*}_{\mathrm{nr}}\).
3. Q3 cost of exactness: sharded \(\theta^{*}_{\mathrm{nr}}\) against `--multiprocessing` under the same \(\theta^{*}_{\mathrm{nr}}\), on \(E^{(m_D)}\), at equal CPU-hours. No speedup claim.
4. Q4. On \(E^{(m_D)}\) the numerator is single-block stock \(\theta^{*}_{\mathrm{nr}}\), including every `makedb`. On the release pair the numerator is `--multiprocessing` \(\theta^{*}_{\mathrm{nr}}\), including every `makedb`, and exactness is conditional on \(A_{\mathrm{mp}}\). Q4 waits on a second release: fallback UniRef50 2026_04→2026_05 (2026_03 has no usable FASTA). The denominator is discovery, halo, replay, and bookkeeping, including every `makedb`. Value iff that scale's ratio is at least 1.5. Failing it triggers F3. Every Q4 update run **reports** (not gated): discovery and replay CPU-seconds and wall separately; \(\lvert A\rvert/\lvert Q\rvert\); \(\lvert W\rvert\); \(\lvert W\cup H(W)\rvert\) in records and letters as fractions of \(L(E_1)\); window-only share of \(W\). \(R\) is unchanged.
5. Q5 refusal: partition-unsafe commands refuse before search.
6. Q6 BLAST+ C0 and grid on \(E^{(m_B)}\) with \(Q_{10^3}\). Not on \(E^{(m_D)}\).
7. Q7a: random \(10^3\) edits from `random.Random(20261201)` on \(Q_{10^4}\), against \(E^{(m_D)}\), full rule only, prediction \(d=0\).
8. Q7b: targeted edits that make a line appear, against \(E^{(m_D)}\), controls `without_N` and `without_mod`, prediction \(d\ge 1\).

\(m_D\) and \(m_B\) are arithmetic candidates until \(L^\star\) and Q0 confirm them. See `research/phase2/S3_DESIGN.md`. No task wall exceeds 8 h. A stock run is never split by query. \(C_{\mathrm{S3}}\) is not an integer yet.

## Scheduler rules

- Use Slurm arrays only.
- `--time` must be at most `08:00:00`.
- Expected queue wall is unknown; 1 h tasks have started immediately and 48 h tasks have waited days.
- Every sbatch in this directory must exit 2 before any search unless `HALO_S3_SUBMIT` is exactly `APPROVED`.
- Do not run `sbatch` from this directory until the approval and R5 conditions are satisfied.

## CPU-hour formula

\[
C_{\mathrm{S3}} =
C_{Q1}(L^*, Q, Q_{10^4}, Q_{10^3})
+ C_{Q2}(L, L^*, Q, Q_{10^4}, Q_{10^3})
+ C_{Q3}(L, L^*)
+ C_{Q4}(|\Delta|, |\Delta^+_{\mathrm{rec}}|, \mathrm{halo\ cost})
+ C_{Q5}.
\]

The only numeric piece independent of sizing is \(C_{Q5}\le3\) CPU-hours, assuming three one-CPU, one-hour refusal checks and no search.
