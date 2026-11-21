# Q0: qualify theta*_nr and thread invariance

Development calibration on Swiss-Prot. Not S3. Not O1. Not a speed claim. The coordinator submits `q0.sbatch` only after R1 reports blocking 0. This directory does not edit `halo/contract.py`.

## Configuration

`theta_nr` is `halo.contract.THETA_NR`, copied at runtime by import. `theta*_nr` is that list plus `--algo` `0`. `Algo::DOUBLE_INDEXED` is 0 (`config.h:402`). The maintained `check_preconditions` is not changed. Swiss-Prot \(L=209017843\) is below \(2^{28}\), so both commands are inside the current automatic-algorithm region. The question is whether the explicit flag, and whether `--threads` in `{8, 24}`, change ordered bytes relative to `--threads 2`.

## Cells

Each arm is run twice. The two replicates must be byte-identical or the job stops. Distances are `compare.multiset_delta` on the ordered bytes; the pass line is ordered equality, so `d=0` and the bytes match.

| Workload | Comparison | Prediction |
|---|---|---|
| W1, TE | `Out(theta*_nr, threads 2)` vs `Out(theta_nr, threads 2)` | `d=0` |
| W1, TE | `Out(theta_nr, threads t)` vs `Out(theta_nr, threads 2)`, `t` in `{8, 24}` | `d=0` |

A nonzero `--algo 0` distance sets `outcome` to `kill_theta_star` and does not continue into S3. A nonzero thread distance sets `outcome` to `finding_threads`. The driver does not rerun the cell and does not change the command. The consequence, recorded in `S3_DESIGN.md`, is that stock stays at `--threads 2` and `m_D` is resized to the 2-thread 8 h arithmetic.

Every `theta*_nr` log must contain `Algorithm: Double-indexed`. Wall times are stored and are not divided.

## Inputs

The binary, reference, and workload paths and checksums are the ones in `carc/mp/PROTOCOL.md`.
