# S0 ablation result

Job `14370248`. Commit `9650dfdc14b5a1a1b14dbc1b143103975ca89189`. Clone `/scratch1/jjt_373/halo-carc/exploratory/clone-s0-9650dfd`. Outcome `COMPLETED`. Elapsed `00:08:03`, ended `2026-11-19T09:35:05`. Exit 0. This is a measurement of the registered arms. It is not a speed claim.

Shared checkout stayed `054358295926d25abcc8b1da680a65a32298d805`. Failed attempts `14366580` and `14366581` were not reused. Maintenance `14366582` was not rerun.

The new reference counted in every stock is Swiss-Prot 2026_03, `n_ref = 575748`. The constant `574627` in the driver is the old-release cache pin, not this file's record count.

## Pins

| Object | Value |
|---|---|
| Binary SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |
| `W1` query md5 | `73885735a402007a416ddcc7ef8b694a` |
| `W1` query SHA-256 | `b8b053fac41849b65542804de4d1ae45396211498300c42e01d9140a11ef8643` |
| `T_E` md5 | `a703200e3967517b57f8f7469bb1bd8c` |
| `T_E` SHA-256 | `93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8` |
| `T_E` bytes | `114470` |
| `T_Q` md5 | `32d2d414cc393336a9f1d05aff3f51c9` |
| `T_Q` SHA-256 | `e3f8bed805c2de85e20a8b380d909be6a7da37d2b50598087bcac289a4e71847` |
| Old release SHA-256 | `5ba5cb332fc7794ab1c02075a79c8b3d95b573f9b244a38bb53558172e1f9b7b` |
| Qualified `W1` cache SHA-256 | `eaa303ec2f30a898d16e79979768adc19766f4473cc25ea2092e161a8b548a93` |
| Qualified `W1` log SHA-256 | `f39b5dd74f8cb254ca8fadb4ebb3f2e2e7a976352805f45e6d79f09315677b5e` |

Frozen hashes matched at start, after import, and at the end. `invalid_workloads` is empty. O1 is open. O8 is open. The global-dependency part of O6 is undischarged.

`W1` is development data. `T_E` and `T_Q` are the targeted files. θ is `contract.THETA_NR`.

## Stocks

Each stock was run twice. `F1` bytes equal `F2` bytes on every workload.

| Workload | Queries | `F1` = `F2` SHA-256 |
|---|---:|---|
| `W1` | 1000 | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |
| `T_E` | 300 | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` |
| `T_Q` | 2000 | `1b07f06533c8f4c9bd1147ce17061913a1bce0625c79e42913358b9322626547` |

The full-on arm published with tripwire 0 and the same body as stock on `W1`, `T_E`, and `T_Q`. Each full-on arm made three halo calls, in order, and the original function was the callee. No value-changed rows and no reorder-only differences occurred in any arm.

## Arms

`d` is the multiset symmetric difference of full m8 lines. `ν` is the number of distinct queries in that difference. The two `T_Q` query-off arms refused with `ContractError: tripwire 2`. The distances on those rows are the captured bodies.

| Workload | Arm | `d` | `ν` | Missing | Extra | Status | Tripwire |
|---|---|---:|---:|---:|---:|---|---:|
| `W1` | U | 0 | 0 | 0 | 0 | published | 0 |
| `W1` | U-E | 5 | 4 | 5 | 0 | published | 0 |
| `W1` | U-Q | 0 | 0 | 0 | 0 | published | 0 |
| `W1` | U-EQ | 5 | 4 | 5 | 0 | published | 0 |
| `W1` | U-D | 0 | 0 | 0 | 0 | published | 0 |
| `T_E` | U | 0 | 0 | 0 | 0 | published | 0 |
| `T_E` | U-E | 6 | 5 | 6 | 0 | published | 0 |
| `T_E` | U-Q | 0 | 0 | 0 | 0 | published | 0 |
| `T_E` | U-EQ | 6 | 5 | 6 | 0 | published | 0 |
| `T_E` | U-D | 0 | 0 | 0 | 0 | published | 0 |
| `T_Q` | U | 0 | 0 | 0 | 0 | published | 0 |
| `T_Q` | U-E | 6 | 5 | 6 | 0 | published | 0 |
| `T_Q` | U-Q | 44 | 9 | 42 | 2 | refused | 2 |
| `T_Q` | U-EQ | 42 | 9 | 40 | 2 | refused | 2 |
| `T_Q` | U-D | 0 | 0 | 0 | 0 | published | 0 |

On `W1`, the driver records U-Q and U-D as not exercised naturally. That note is not attached to `T_E` or `T_Q`.

## Axes

| Axis | Result |
|---|---|
| E | `LOAD_BEARING` on `T_E`, arm U-E, `d = 6`, `ν = 5` |
| Q | `LOAD_BEARING` on `T_Q`, arm U-Q, `d = 44`, `ν = 9`, `χ_Q = 869`, `n_A = 869`, `z_hit = 0`, decoy identifiers empty. Not unexercised by construction. |
| D | `d = 0` on `T_E`, `T_Q`, and `W1`. The `W1` zero is marked not exercised naturally. |
| KILL | Evaluable and false. `d^{-EQ}_{T_E} = 6`, `d^{-EQ}_{T_Q} = 42`. |

`χ_Q = 869` is at least 100, so the unexercised-by-construction rule does not apply to `T_Q`.

Output directory: `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248`.
