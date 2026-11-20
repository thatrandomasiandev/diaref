# Query-change verification runtime

This commit is the runtime. The verification job clones it. This record does not submit the job, and it does not register the main cells. The main cells wait for a verification result.

| Item | Value |
|---|---|
| Verification tree | `b470ae0f595d065b0fe8fa6d3c87338c37895b30` |
| Verification tree object | `38c25adea73313e8c688b418b07b1956cc2d1c86` |
| R1 blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of the verification tree | `6b1a8f4b6aa6e3393ad5759c8749e289d6e904bd` |
| PREDICTION SHA-256 | `10bf44eae1c1bd21587cdc1f8119867b9614e72de6d5c17ff42763bd4828f64b` |
| PROTOCOL SHA-256 | `3fb2cf8332a9aefe029c1d3298f4a75906eb86a32f1951fea149a174bc22b83a` |
| driver SHA-256 | `99e34a88f2749cc923a0f2c2794a51dd3c15de34917d7c29666bf223f937cb4c` |
| sbatch SHA-256 | `503ba4a8fa44025567c5a79385e59c2a77a6fa870639fe4163adc30e935ac125` |
| REVIEW SHA-256 | `5559960b6db70c5a67c173d4f9d0dcac1bb9f241f03d53718d8a36e88adcef36` |
| CONTEXT_SOURCE SHA-256 | `58cadea842cddea19fcd91cca793c16b36f7b34000e163c1ce5c85a1e1685048` |
| REVIEW_CONTEXT SHA-256 | `c1dff98f70bf3fb4c78eb535feeecc1b86cfc17b0c6a5adb09861ee5bc6835fd` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| E0 | Swiss-Prot 2026_03, md5 `bc9d398533e6df582b563c6c03093bd0` |
| Query length | 271 |
| Neighbor index | 272 |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

The job sets `HALO_S2B_QUERY_VERIFY=1` and does not set `HALO_S2B_QUERY_VERIFIED`. It searches full W1 and each full edited Q1 against full Swiss-Prot. The budget is 12 `blastp` runs. If no edit changes the pair line, the outcome is `UNCONSTRUCTIBLE` and the untargeted file is not built. This is development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
