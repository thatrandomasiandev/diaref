# S0 distance result

Job `14370249`. Commit `9650dfdc14b5a1a1b14dbc1b143103975ca89189`. Clone `/scratch1/jjt_373/halo-carc/exploratory/clone-s0-9650dfd`. Host `a03-04.hpc.usc.edu`, AMD EPYC 7513. Outcome `measured`. Elapsed `00:02:47`, ended `2026-11-19T09:29:49`. Exit 0. There is no pass/fail. Wall times below are descriptive single-run values, not a speed comparison.

`halo.update` was not called. O1 is open. O8 is open for this finite test. The global-dependency part of O6 is undischarged.

`-k K` is outside the exact contract by source (three KILL labels). The prefix agreement \(\operatorname{prefix}_{25}(\mathrm{Out}_{\theta_{\mathrm{nr}}})=\mathrm{Out}_{\theta_{\mathrm{nr},25}}\) held on 479 binding queries, which is a measurement, not a guarantee.

The 479 queries are the ones with at least 25 rows under \(\theta_{\mathrm{nr}}\): 374 of 1000 on `W1` (`1000 - 626`) and 105 of 300 on `T_E` (`300 - 195`). `T_Q` was not in this job. Prefix failures were 0 on both workloads, and the orphan-failure count was 0.

## Pins

| Object | Value |
|---|---|
| Binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` |
| Binary SHA-256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| Database | `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz` |
| Database md5 | `bc9d398533e6df582b563c6c03093bd0` |
| `W1` query md5 | `73885735a402007a416ddcc7ef8b694a` |
| `T_E` path | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` |
| `T_E` md5 | `a703200e3967517b57f8f7469bb1bd8c` |
| `T_E` SHA-256 | `93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8` |
| `T_E` bytes | `114470` |
| `W1` dmnd SHA-256 | `712f357e307299f6d7acc75b59ad1a4d2f2f483c6ccc05b635682f6ead26a814` |
| `T_E` dmnd SHA-256 | `712f357e307299f6d7acc75b59ad1a4d2f2f483c6ccc05b635682f6ead26a814` |
| dmnd bytes | `294217644` |

Both `makedb` commands returned 0. `W1` `makedb` took 6.513 s. `T_E` `makedb` took 2.762 s.

## Bodies

`check_log` did not raise on \(\theta_{\mathrm{nr}}\). It raised on the other three commands, and those bodies were still measured.

| Workload | Command | Lines | SHA-256 | Seconds |
|---|---|---:|---|---:|
| `W1` | \(\theta_{\mathrm{nr}}\) | 107092 | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` | 19.018 |
| `W1` | \(\theta_{\mathrm{nr},25}\) | 12616 | `32a0f5f052be95ec862392c99809348feadd279bb43abb1c721c282f97320975` | 18.367 |
| `W1` | \(\theta_{25}\) | 12616 | `d1556bf97e7230cd0a3de4bb238d6911fdcb17006d967a8b202abcc5985a8993` | 22.041 |
| `W1` | \(\theta_{\mathrm{def}}\) | 12510 | `184522dd4f50b63da0543f0dcff05fa6ad0554069af35c7a66f67b051d9786b0` | 19.544 |
| `T_E` | \(\theta_{\mathrm{nr}}\) | 31377 | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` | 17.925 |
| `T_E` | \(\theta_{\mathrm{nr},25}\) | 3637 | `5729be352ad20a0058c2142f6e0aef104961b229fafb75e0400386f11b894da1` | 17.738 |
| `T_E` | \(\theta_{25}\) | 3637 | `4eb0b3ac6b9fdd08255bafd9f00c1034094c51e93c0c7e1280834e9c9524963c` | 17.652 |
| `T_E` | \(\theta_{\mathrm{def}}\) | 3568 | `b24a34fda07aea0121e273e5b1ac31b89106fa15a5343756063f263c1ef942c8` | 18.877 |

The \(\theta_{\mathrm{nr}}\) bodies match the ablation stocks of the same workloads.

## Pairs

No pair had a value-changed row. None was reorder-only.

| Workload | Pair | Missing | Extra | Queries differing |
|---|---|---:|---:|---|
| `W1` | \(\theta_{\mathrm{nr}}\) vs \(\theta_{\mathrm{nr},25}\) | 94476 | 0 | 367 of 1000 |
| `W1` | \(\theta_{\mathrm{nr},25}\) vs \(\theta_{25}\) | 11 | 11 | 2 of 1000 |
| `W1` | \(\theta_{25}\) vs \(\theta_{\mathrm{def}}\) | 160 | 54 | 52 of 1000 |
| `T_E` | \(\theta_{\mathrm{nr}}\) vs \(\theta_{\mathrm{nr},25}\) | 27740 | 0 | 104 of 300 |
| `T_E` | \(\theta_{\mathrm{nr},25}\) vs \(\theta_{25}\) | 1 | 1 | 1 of 300 |
| `T_E` | \(\theta_{25}\) vs \(\theta_{\mathrm{def}}\) | 105 | 36 | 21 of 300 |

Output directory: `/scratch1/jjt_373/halo-carc/exploratory/distance-14370249`.
