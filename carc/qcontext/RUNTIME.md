# Query-context runtime

This commit is the runtime. The measurement job clones it. This record does not submit the job.

| Item | Value |
|---|---|
| Registration | `b40c571eb0b22d57de32bebbd7dcb3276fe88d79` |
| R3 blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of registration | `8ff4cd4b2efb2310eb8234836c9c58917662f739` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| Reference | Swiss-Prot 2026_03, `n = 575748`, `L = 209017843` |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

The plan is 48 blastp runs before delta debugging. One pair stops at 64 delta-debugging runs. A replicate difference stops the job. The four pairs are `CAIB_SHIFL`, `ATP6_ARTS2`, `ATP6_CERS5`, and `COX3_MYTED`. This is development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
