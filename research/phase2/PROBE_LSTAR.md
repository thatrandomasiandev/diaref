# L* probe validity (collection round 3 addendum 2)

## Rung \(10^9\) (job 14433390)

Marked void in `D_LSTAR.txt`:

- `rung_1000000000_void: Query-indexed, not theta*_nr`
- Algorithm was Query-indexed; argv lacked `--algo 0`.
- Do not use any \(10^9\) MaxRSS number for \(L^\star\) or for \(m_D\).

## Job 14455568 (cancelled)

Submitted with W1 (`query_letters=308771`). Largest S3 query group is Q (`query_letters=69693739`).

**Verdict: `query_underscaled`.** Cancelled before start. No MaxRSS from this job is \(L^\star\).

## Replacement

`probe_2e9_Q.sbatch`: \(L'=2\times10^9\), \(\theta^{*}_{\mathrm{nr}}\) (`--algo 0`), query Q, `--mem=240G`.

Validity requires: `Algorithm: Double-indexed`, `--algo 0` in argv, reference block 1/1, query_role `largest_s3_query_group`. An OOM below 230.4 GB is "not observed", not a value of \(L^\star\).
