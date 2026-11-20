# Two-release S2b verification runtime

This commit is the runtime. The verification job clones it. This record does not submit the job, and it does not register the measurement. Registration waits for a verification result in which an edit changes its stock line.

| Item | Value |
|---|---|
| Verification tree | `c87fae77fe9bc350b85dfb40749cb6711ad0b715` |
| Verification tree object | `8057625ba2b2bcae7b22187583439ff6273fa9fb` |
| R1 two-release blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of the verification tree | `73216565cfca07362b7ba0802a2c47719de2ef17` |
| PREDICTION SHA-256 | `79aa85d085bca9d080a52e7d84dd0ec81133826274e072a953e557ab1783b85c` |
| PROTOCOL SHA-256 | `79f3422864acb9e706f9862c58a649cd2d42d4b5a6613840994d26f4dc981272` |
| driver SHA-256 | `108d4542221537640b778ff4996494a1b8147a0d738329f78be388f387c4c01b` |
| sbatch SHA-256 | `aba4fd5a656932b7e36337a5900ddb952cd40ee8efcb7f0e79f27402b68a7c19` |
| REVIEW SHA-256 | `ba767c02bfbfc43329b57f8d754e4ebfa01009e38ba37d01683b4c00af518546` |
| CONTEXT_SOURCE SHA-256 | `00560ba3690e0c65fa6f261a02db1a3bc2633aa66d4c75978b7a8488d70f7698` |
| REVIEW_CONTEXT SHA-256 | `1e5ede4f8830264ee629ac2cf6a6e68451823ba8e12494d7111c611ed2c909d5` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| E0 | Swiss-Prot 2026_03, md5 `bc9d398533e6df582b563c6c03093bd0` |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

The job is `HALO_S2B_FLIP_VERIFY=1`. `E1_del` deletes the preceding neighbor of `VHUA_METVO`. `E1_mod` keeps that accession and writes the flipping content. No extra-pairs file is passed. The job searches each one-edit database with the single query `q` and drops an edit whose pair line does not change. It does not run the main cells. If no edit survives, the outcome is `UNCONSTRUCTIBLE`. `Q0 = Q1`. This is development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
