# S2b runtime

This commit is the runtime. The measurement job clones it. This record does not submit the job.

| Item | Value |
|---|---|
| Registration | `8227cdde770f5afbc26aa0ea1dca0c9589bd04a1` |
| R1 blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of registration | `3ae64c4da9b44e29ebeef2a68b8d295d2424c3c2` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| E0 | Swiss-Prot 2026_01, expected `n = 574627` |
| E1 | Swiss-Prot 2026_03, expected `n = 575748`, `L = 209017843` |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

`574627` is the 2026_01 count. It is not the 2026_03 count. The workloads are development data. Ordered equality on them is not O1. Wall times are descriptive. This record is not a speed claim. O1, O8, and the global-dependency part of O6 stay open. Job `14380067` was still pending when this runtime was recorded, so the sbatch is not submitted by this commit.

## Resubmission after job 14384614

`dbb6286` is unchanged. Job `14384614` failed because the `--tmpdir` directory did not exist. This later commit creates that directory in `run_diamond` before the process starts. R1 reports `s2b_fix_blocking_total: 0`. The command, `--dbsize`, the predictions, and `KILL_S2b` are the ones registered at `8227cdd`. The resubmission clones this commit, not `dbb6286`.
