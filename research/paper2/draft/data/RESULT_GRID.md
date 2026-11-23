# S2 grid result

Development data. An EXACT pass is ordered equality with one pinned single-block stock. It is not O1. O1 stays open. O8 stays open. The global-dependency part of O6 stays undischarged. The stage clocks below are descriptive. They are not divided and they are not compared.

## Jobs

| Job | State | Exit | Elapsed | Commit | Directory |
|---|---|---:|---|---|---|
| `14373791` cuts | COMPLETED | 0 | `00:00:14` | clone `35ddd6d` | `/scratch1/jjt_373/halo-carc/exploratory/shard-cuts-14373791` |
| `14373825` grid | COMPLETED | 0 | `00:11:51` | `ebffc770989776100066f25c50b94816e127a4ad` | `/scratch1/jjt_373/halo-carc/exploratory/shard-grid-14373825` |
| `14373826` controls | FAILED | 1 | `00:00:45` | `ebffc77` | preserved; no `result.json` |
| `14374669` naive | COMPLETED | 0 | `00:04:02` | `ebffc77` | `/scratch1/jjt_373/halo-carc/exploratory/shard-controls-14374669/naive` |

Registration of the cuts is `553934f38d487195f4d27db6402d884094867f07`. Runtime of the grid is `ebffc77`. Shared checkout stayed `054358295926d25abcc8b1da680a65a32298d805`.

`result.json` of the grid has SHA-256 `f1c86411dd0af59b14bc35596e4a73dbce3b1cc71841333537f1d66ae581fcd5`.

## Reference count

`n = 575748` and `L = 209017843`. Both match the `carc/bench` makedb lines `Database sequences 575748` and `Database letters 209017843`, and both match the pinned `--dbsize 209017843` in `carc/batch`. `574627` is the 2026_01 record count. It is the old-release cache pin. It is not `n` for Swiss-Prot 2026_03.

## Cuts

Targeted `sum_h` is 6, 16, and 37 for `k = 2, 4, 8`.

| k | Natural boundaries | Targeted boundaries |
|---|---|---|
| 2 | 266811 | 259539 |
| 4 | 130897, 266811, 431110 | 135318, 259539, 444666 |
| 8 | 65382, 130897, 201251, 266811, 330723, 431110, 493577 | 65759, 135318, 204378, 259539, 326776, 444666, 491904 |

## Grid

Outcome `completed`. `stop_reason` is null. 36 of 36 cells are `exact = pass`. `miss = 0`, `spur = 0`, `φ = 0`, `τ = 0`. `used_g` equals `requested_g`. No cell is a refusal. No cell is a failure. Each `Fhat` body equals that workload's stock body. The three stock bodies were each written twice, and a mismatch would have stopped the job.

| Workload | Queries | Stock and `Fhat` SHA-256 |
|---|---:|---|
| `W1` | 1000 | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |
| `T_E` | 300 | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` |
| `T_Q` | 2000 | `1b07f06533c8f4c9bd1147ce17061913a1bce0625c79e42913358b9322626547` |

The 36 cells are `k` in {2, 4, 8}, cut in {natural, targeted}, `g` in {1, 4}, workload in {`W1`, `T_E`, `T_Q`}. Every one of those 36 has the outcome in the paragraph above and the body hash of its workload.

Recorded stage clocks, summed over cells, with a reused stage stored as 0: discovery 403.452828847 s, grouping 2.628021077 s, replay 167.887529069 s, stock 120.895292285 s. Reported at the requested precision: discovery 403 s, grouping 2.6 s, replay 168 s, stock 121 s. The job elapsed time is `00:11:51`. These are not a speed comparison.

## Job 14374669

Commit `ebffc770989776100066f25c50b94816e127a4ad`. The clone is `/scratch1/jjt_373/halo-carc/exploratory/clone-s2-ebffc77`. Slurm's work directory is `/home1/jjt_373`. The script changes to the clone. `split.py`, `execute.py`, `controls.py`, and `compare.py` match the hashes in `REGISTERED.json` at that commit. The commit is in {`553934f`, `ebffc77`} and the driver bytes are unchanged, so this run is registered.

It runs the naive merge only. The directory contains `naive/result.json` and no halo-off, unpinned, or multi-block output. The merge clock is 235.045875031 s. This run does not replace the later controls.

`d` is the multiset line distance. `φ` is the number of queries whose ordered lines differ, over the query-file count. Reorder-only means `d = 0` and the order differs. Missing, extra, and value-changed are row counts.

| Workload | k | Cut | d | φ | Missing | Extra | Value-changed | Reorder-only |
|---|---:|---|---:|---|---:|---:|---:|---|
| W1 | 2 | natural | 0 | 48/1000 | 0 | 0 | 0 | yes |
| TE | 2 | natural | 0 | 13/300 | 0 | 0 | 0 | yes |
| TQ | 2 | natural | 0 | 48/2000 | 0 | 0 | 0 | yes |
| W1 | 2 | targeted | 22 | 48/1000 | 0 | 22 | 0 | no |
| TE | 2 | targeted | 6 | 13/300 | 0 | 6 | 0 | no |
| TQ | 2 | targeted | 22 | 48/2000 | 0 | 22 | 0 | no |
| W1 | 4 | natural | 0 | 49/1000 | 0 | 0 | 0 | yes |
| TE | 4 | natural | 0 | 13/300 | 0 | 0 | 0 | yes |
| TQ | 4 | natural | 0 | 49/2000 | 0 | 0 | 0 | yes |
| W1 | 4 | targeted | 55 | 49/1000 | 0 | 55 | 0 | no |
| TE | 4 | targeted | 16 | 13/300 | 0 | 16 | 0 | no |
| TQ | 4 | targeted | 55 | 49/2000 | 0 | 55 | 0 | no |
| W1 | 8 | natural | 6 | 52/1000 | 0 | 6 | 0 | no |
| TE | 8 | natural | 0 | 13/300 | 0 | 0 | 0 | yes |
| TQ | 8 | natural | 6 | 52/2000 | 0 | 6 | 0 | no |
| W1 | 8 | targeted | 116 | 50/1000 | 0 | 116 | 0 | no |
| TE | 8 | targeted | 37 | 16/300 | 0 | 37 | 0 | no |
| TQ | 8 | targeted | 116 | 50/2000 | 0 | 116 | 0 | no |
