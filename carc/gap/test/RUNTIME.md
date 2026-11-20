# Gap counterexample runtime

This commit is the runtime. The job clones it. This record does not submit the job. A self-check is not a pass. A finished rho half is not a pass.

| Item | Value |
|---|---|
| Test tree | `2fa3cd2e1ca575a64ff17c0a775ea61604fe17e2` |
| Test tree object | `947a0b9f3f81b3f4bac796213677fcd0c98e8e65` |
| R3 blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of the test tree | `0d3f9a765330f4eaf8c87fd6ac6b77158bab4d94` |
| PREDICTION SHA-256 | `8cf6a09d0d81f5e3d48571d126bad15e86533ee229781163c257ee4008028d66` |
| PROTOCOL SHA-256 | `29d477a3e3a74446de474f5aaa6691122a3e95a207a5bd4aa7c81a2e2f512ff3` |
| driver SHA-256 | `99893455ec81b551a39affcfdb4742405945c221747818da7be49e3a250896c3` |
| sbatch SHA-256 | `d11b6d352aee1f65431cea3070bca693776f9256db8496312a79e67380b4a551` |
| CONTEXT_SOURCE SHA-256 | `58cadea842cddea19fcd91cca793c16b36f7b34000e163c1ce5c85a1e1685048` |
| REVIEW_CONTEXT SHA-256 | `c1dff98f70bf3fb4c78eb535feeecc1b86cfc17b0c6a5adb09861ee5bc6835fd` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| E0 | Swiss-Prot 2026_03, md5 `bc9d398533e6df582b563c6c03093bd0` |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

The plan is 2,400 `blastp` runs in the gap half and 2,400 in the rho half. A control-pair change does not start the rho half. A replicate difference stops the job. If no gap pair changes, the outcome is `gap not exercised`, and that outcome is not a pass. Phase (c) of job 14387477 is not a sufficiency result. This is development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
