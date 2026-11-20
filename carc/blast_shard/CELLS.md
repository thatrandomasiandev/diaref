# BLAST+ registered cells (array index = cell index)

The array task set is exactly this list. Predictions and cell definitions are unchanged from `PROTOCOL.md`. Index order matches `driver.py` `run()`.

| Index | Kind | Workload | k | g |
|---:|---|---|---:|---:|
| 0 | determinism | TE | — | — |
| 1 | determinism | W1 | — | — |
| 2 | halo_empty | TE | 2 | 1 |
| 3 | halo_empty | W1 | 2 | 1 |
| 4 | halo_empty | TE | 4 | 1 |
| 5 | halo_empty | W1 | 4 | 1 |
| 6 | halo_empty | TE | 8 | 1 |
| 7 | halo_empty | W1 | 8 | 1 |
| 8 | unpinned | TE | 4 | 1 |
| 9 | unpinned | W1 | 4 | 1 |
| 10 | default_max_target_seqs | TE | — | — |
| 11 | default_max_target_seqs | W1 | — | — |
| 12 | multivolume | TE | — | — |
| 13 | multivolume | W1 | — | — |
| 14 | grid | TE | 2 | 1 |
| 15 | grid | W1 | 2 | 1 |
| 16 | grid | TE | 2 | 4 |
| 17 | grid | W1 | 2 | 4 |
| 18 | grid | TE | 4 | 1 |
| 19 | grid | W1 | 4 | 1 |
| 20 | grid | TE | 4 | 4 |
| 21 | grid | W1 | 4 | 4 |
| 22 | grid | TE | 8 | 1 |
| 23 | grid | W1 | 8 | 1 |
| 24 | grid | TE | 8 | 4 |
| 25 | grid | W1 | 8 | 4 |

`|{array tasks}| = |{registered cells}| = 26`.
