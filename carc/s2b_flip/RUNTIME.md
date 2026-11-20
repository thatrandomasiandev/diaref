# S2b flip verification runtime

This commit is the runtime. The verification job clones it. This record does not submit the job, and it does not register the measurement. Registration waits for the verification result.

| Item | Value |
|---|---|
| Verification tree | `7bfc53a1a421d417a32f1a60a055d7cebb964a9e` |
| R1 blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of the verification tree | `293ee175c89f8cd0bd1d01365295cdf1f91ee762` |
| PREDICTION SHA-256 | `4562491c710eaea7825c1a061bff134caf1ed8885657b5a807af45e2bc7ff0f8` |
| PROTOCOL SHA-256 | `8a75b705234a3b97a3e6bc843f1f5b6ee2d58887ad8702c1bce0c1c483e5d5e0` |
| driver SHA-256 | `e49b77e5dde074afc2ef931a2a3aebd5da4c48c9e1f3c3327a958944096fbd6c` |
| sbatch SHA-256 | `5b460dedfcac625c598ac828fb8faf3b3e9805ba8acdb6b217bad233f7e08244` |
| REVIEW SHA-256 | `9bffc9cf4cc8daf758ea7a10e8beb0deffb7e77fbc2ae776b787e29e4a3d3553` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| E0 | Swiss-Prot 2026_03, md5 `bc9d398533e6df582b563c6c03093bd0` |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

The job is `HALO_S2B_FLIP_VERIFY=1`. It searches each one-edit database with the single query `q` and drops an edit whose pair line does not change. It does not run the main cells. If no edit survives, the outcome is `UNCONSTRUCTIBLE`. `Q0 = Q1`. This is development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
