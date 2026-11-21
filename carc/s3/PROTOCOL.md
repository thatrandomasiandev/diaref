# S3 protocol sketch, unsubmitted

Status: draft only. This tree is not registered, is not approved, and must not be submitted until the user approves S3 and R5 reports blocking 0. The sbatch files in this directory are guard templates, not S3 execution.

## Inputs

- Fresh query lists only: `Q`, `Q_1e4`, and `Q_1e3` from commit `f64577f5141e8f4b909ea0a16e0f2095cea281e2`.
- Query index paths:
  - `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q.json`
  - `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e4.json`
  - `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e3.json`
- UniRef50 2026_04 is on disk with md5 `0dd988dc772143255691f30c0fb9e396` and release-note cluster count 41243524. The cluster count is not \(n\) and not \(L\).
- UniRef50 2026_03 is unresolved: job `14396152` failed before extraction. No release-pair cell can run until the path exists.
- \(n\), \(L\), \(L^*\), \(|\Delta|\), \(|\Delta^+_{\mathrm{rec}}|\), and halo-cost ratio are unknown until sizing completes.

## Cells

Every result table must keep separate columns for measured values, arithmetic, and predictions. S3 cells are:

1. Q1 exactness: partitioned and incremental \(\theta_{nr}\) against stock where stock is computable. Prediction \(d=0\).
2. Q2 stock cut-dependence: \(\theta_{def}\) multi-block against single-block, reporting \(d\) and \(\phi\). No numeric prediction until sizing.
3. Q3 cost of exactness: sharded \(\theta_{nr}\) against DIAMOND `--multiprocessing` at equal CPU-hours. No speedup claim.
4. Q4. On \(E^{(m_D)}\) the numerator is single-block stock \(\theta^{*}_{\mathrm{nr}}\), including every `makedb`. On the release pair the numerator is `--multiprocessing` \(\theta^{*}_{\mathrm{nr}}\), including every `makedb`, and exactness is conditional on \(A_{\mathrm{mp}}\). Q4 waits on a second release: 2026_03 if job `14432988` lists a usable FASTA, otherwise 2026_04 to the next release. The local notes do not date that release. The denominator is discovery, halo, replay, and bookkeeping, including every `makedb`. Value iff that scale's ratio is at least 1.5. Failing it triggers F3.
5. Q5 refusal: partition-unsafe commands refuse before search.
6. Q6 BLAST+ C0 and grid on \(E^{(m)}\) with \(Q_{10^3}\).
7. Q7 query churn of \(10^3\) edits from `random.Random(20261201)` on \(Q_{10^4}\), against \(E^{(m)}\). Full rule \(d=0\); `without_N` and `without_mod` have \(d\ge 1\).

The modulus \(m\) is unchosen until \(L\) is measured. See `research/phase2/S3_DESIGN.md` revision 2026-11-21. No task wall exceeds 8 h. A stock run is never split by query.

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
