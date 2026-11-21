# Reversed S2b verification runtime

| Item | Value |
|---|---|
| Registration (makedb) | `803eb705015cbbb7843787f093a83a9a7550d3f9` |
| Registration (blastp argv) | `03fa92e49cabf236cc1ff353c6bb148a458ad8de` |
| PREDICTION.md | `54de35e4fc0b98871e9eb783866b1306a82459f562b699521225e70822afe0d7` |
| PROTOCOL.md | `d7c20441e0306e2de32c9a740371d5448bbb087d0d8d9db710a848c8994675d4` |
| driver.py | `0f72595228fe055aa4eb93662fcacdaad6fe117adc595f80c19d173f5c5530f1` |
| s2b_rev.sbatch | `1a616b3e69775abc2e9c2a4bee813bda0bc53bc7880e87725e95dc1d40d68f77` |
| Independent R1-B | `independent_r1_blocking_total: 0` on `803eb70` (missed options-only THETA_NR) |
| Mode | `--verify` |
| Prior failures | 14396278 (`db/` parent); 14396462 (`blastp` missing from argv) |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

Verification only. Main cells are not registered. Development data. Not O1.

## Path-parent resubmit

| Item | Value |
|---|---|
| Runtime commit | `441df3db040cce35a70fe05aed7e32988af5d866` |
| Review | `s2b_rev_path_blocking_total: 0` |
| Mode | `--verify` (`HALO_S2B_REV_VERIFY=1`) |
| Job | `14432706` |
| Isolated clone | `/scratch1/jjt_373/halo-carc/clones/s2b-rev-441df3db040cce35a70fe05aed7e32988af5d866` |
| Shared checkout | left at `0543582` |
| Main cells | not submitted |
