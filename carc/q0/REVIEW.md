# R1 Review

Unsubmitted qualification pilot review. I did not submit a job and did not run DIAMOND.

## Checklist

- `theta*_nr` is constructed in `carc/q0/driver.py` as `halo.contract.THETA_NR` plus `--algo 0`; `halo/contract.py` does not add `--algo` to `THETA` or `THETA_NR`. The pinned DIAMOND source at commit `6dc57174369ba131d35a21db9735a48ac01e6610` has `enum class Algo { AUTO = -1, DOUBLE_INDEXED = 0, QUERY_INDEXED = 1, CTG_SEED };`.
- `PREDICTION.md` predicts `d=0` for the `theta*_nr` comparison and for `theta_nr` at threads 8 and 24 against threads 2, on W1 and TE. `driver.py` runs each arm twice, requires byte-identical replicates, records `kill_theta_star` for a nonzero algo distance, records `finding_threads` for a nonzero thread distance while the outcome is still pass, and does not rerun or alter the command after a nonzero distance.
- Shared checkout use is refused by both `q0.sbatch` and `driver.py`. `q0.sbatch` does not request `--exclusive`, requests `--cpus-per-task=24`, sets `--time=04:00:00`, and contains no speed-ratio computation. `driver.py` records wall times only as descriptive fields and does not divide them.
- Required self-check was run from the repository root with `python3 -I carc/q0/driver.py --self-check`; it exited 0 and printed `q0 self-check ok`.
- Binary, reference, W1, and TE paths and checksums in `carc/q0/driver.py` match `carc/mp/PROTOCOL.md`.

## Defects

None.

q0_blocking_total: 0
