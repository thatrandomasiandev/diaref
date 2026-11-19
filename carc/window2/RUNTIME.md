# Two-axis window runtime

This commit is the runtime. The measurement job clones it. This record does not submit the job.

| Item | Value |
|---|---|
| Registration | `39b1693c6ad23a14cefdf04f836e8409c9247005` |
| R3 blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of registration | `11774232ca3ce32a6bfa56e243f26a6ed87b3d4a` |
| PREDICTION SHA-256 | `20909917d090ab47dea98cdf3d5f5a9db4ab3284` |
| PROTOCOL SHA-256 | `87cfd469f3368f59400057c4be0921b70ef768cd` |
| driver SHA-256 | `21edd8ab16ea01f3e4c00e116afd14ec08d04fc8` |
| sbatch SHA-256 | `6264a89b0c8f18674c7c52a92ff3860bd57d1238` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| Reference | Swiss-Prot 2026_03, `n = 575748`, `L = 209017843` |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

The plan is 1062 single-query `blastp` runs: 2 for the saved CH10 context, 510 with both letter windows embedded, and 550 radius cells only if those 510 contain no counterexample. A replicate difference stops the job. One counterexample with both windows matched stops phase (b) and does not start phase (c). This is development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
