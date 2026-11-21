# R5 review of revised unregistered S3 design

Reviewer: R5.

Scope read: `research/phase2/S3_DESIGN.md` revision 2026-11-21, `carc/s3/PROTOCOL.md`, and every `carc/s3/*.sbatch`.

This review replaced only `research/phase2/REVIEW_S3.md`. It did not edit `S3_DESIGN.md`, `carc/s3`, `paper/`, or `halo/`. It did not submit a job and did not set `HALO_S3_SUBMIT`.

## Blocking defects

None found in the requested substance list.

The two previously reported defects are fixed:

1. **Q4's `E^(m)` numerator is now single-block stock.** The draft defines `R_m` with `CPUh(single-block stock theta_nr on E^(m))`, repeats that `--multiprocessing` is not the value baseline on `E^(m)`, and the protocol states the same.
2. **The DIAMOND arithmetic is corrected.** The draft now computes `t_diamond(100000, 5.09e8)` as about `4650 s`, or about `1.29 h`, and about `2.6 CPU-hours` at 2 CPUs.

## Checked substance

- **Each question is answerable by its cells.** Q1 and Q2 name the stock comparisons and scale moves; Q3 is an equal-CPU-hour cost comparison; Q4 names numerator, denominator, scales, and pass line; Q5 is refusal before search; Q6 is BLAST+ on `E^(m)`; Q7 names the query-churn construction and expected outcomes.
- **Q4's `E^(m)` baseline is single-block stock.** `--multiprocessing` appears there only as the `A_mp` check against stock, not as the `E^(m)` value numerator.
- **Full-UniRef50 exactness is explicitly conditional on `A_mp`.** The draft says failure of the `E^(m)` multiprocessing-vs-stock check removes the full-UniRef50 exactness claim, and that Swiss-Prot evidence alone does not establish `A_mp` on UniRef50.
- **No unavailable stock run is required.** Runs that cannot fit in 8 h are moved to `E^(m)` or, for full UniRef50, use `--multiprocessing` only under the stated `A_mp` assumption. The draft says such stock runs are not split by query.
- **No task exceeds 8 h.** The protocol caps `--time` at `08:00:00`; the design chooses `m` so the binding stock work fits within the 8 h wall cap.
- **No query-split of stock is introduced.** Both the design and protocol say stock is never split by query.
- **No invented UniRef sizing values were found.** UniRef `n`, `L`, `L*`, `m`, and `|Delta|` remain unknown; the 2026_04 release-note cluster count is explicitly not used as `n` or `L`, and arithmetic columns are labeled as calibration arithmetic rather than UniRef measurements.
- **The `carc/s3` sbatch guard still passes.** `refusal_array.sbatch`, `incremental_value_array.sbatch`, and `exactness_cost_array.sbatch` each exit 2 before any search unless `HALO_S3_SUBMIT` is exactly `APPROVED`.
- **W1 and `T_E` are calibration only.** The draft labels them as calibration workloads only, not S3 data or UniRef measurements.

s3_design_blocking_total: 0
verdict: do not submit.
