# Window runtime

This commit is the runtime. The measurement job clones it. This record does not submit the job.

| Item | Value |
|---|---|
| Registration | `5351269f4d947b30e1fc470ef9ea7fdeebabd2a7` |
| R3 blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of registration | `4e46398d890a219720d00595feac1cc4e2889629` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| Reference | Swiss-Prot 2026_03, `n = 575748`, `L = 209017843` |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

The plan is 1179 single-query runs: 255 embeddings and two replicates of each of 462 radius cells. `P_win` holds in all 255 embeddings. `(16, 32)` equals stock for all 11 targets. One counterexample stops the embeddings. A replicate difference stops before the next cell. This is development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
