# Boundary factorial runtime

This commit is the runtime. The measurement job clones it. This record does not submit the job.

| Item | Value |
|---|---|
| Registration | `356b2e1ddba042a9a40b802d05dfce7a43e5b393` |
| R3 blocking count | 0 |
| Branch | `p2-pilots` |
| Parent of registration | `5652c293699d8041bed2ba3380e8a84aa2d4bd71` |
| PREDICTION SHA-256 | `19dbea28ee803574c7c06b3701acaa64f5b03fe1` |
| PROTOCOL SHA-256 | `c871645695523f254221ae74ccdccf66d5d5f5e1` |
| driver SHA-256 | `0acd98a91bd0dd4295a03a58373bb94b3bde35ff` |
| sbatch SHA-256 | `9a5c53e8c4f08d343ef370f86b421dad2a98d1fd` |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| DIAMOND SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Source commit | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| Reference | Swiss-Prot 2026_03, `n = 575748`, `L = 209017843` |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

The plan is 1344 single-query `blastp` runs: 704 layout cells, then 640 alignment cells. One `random.Random(20261123)` supplies draw 0, then draw 1, then the 32-letter shift. `H_end` is scored inside each pair. A replicate difference stops the job before any hypothesis call. If `H_align` survives, the outcome is `H_align` and the driver starts no later experiment. This is development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
