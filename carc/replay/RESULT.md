# Replay k = 1 qualification

Job **14350433** completed on `a02-07` with exit 0. Slurm elapsed time was 00:00:22. The node was shared with other jobs. That elapsed time is the whole script, not `T_complete`, and it is not a speedup.

The snapshot is `/scratch1/jjt_373/halo-carc/replay-k1` at `25c98988489ea32eabaa25219735a1573e9f7479`. The shared checkout stayed `main` at `054358295926d25abcc8b1da680a65a32298d805`. The output directory is `/scratch1/jjt_373/halo-carc/exploratory/replay-k1-14350433/`. The machine-readable record is `carc/replay/results/replay-k1-14350433.json`, SHA-256 `f80710ddb2ee0a6d5ef5a2407c1663856442610f718811304a6eb37d3009bd5c`.

Phase 0 ran `halo/test_replay_k1.py`. Seven tests reported OK. The report is on stderr; stdout is empty.

Phase 1 ran one full-selection update at `k=1`. `passed` is true. Status is `PUBLISHED`, tripwire is 0, and the status object has no `selection` key. `load_completed` accepted the marker. The m8 SHA-256 is `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`. The driver also required byte equality of `P_disc.faa`, `P_q.faa`, `P_rep.faa`, and `release_index.idx` with `exploratory/ri-14322894/w1/diff/indexed/`. Four DIAMOND argument vectors were recorded: `makedb` on `P_disc` with `--threads 8` and no `--dbsize`; `blastp` on `P_disc` with `--threads 2`, `--no-ranking`, and `--dbsize 209017843`; the same pair on `P_rep`, with the same `--dbsize`. `theta` is `contract.THETA_NR`. The binary SHA-256 is `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`.

`k>1` was not run. Frontier was not selected. This result does not establish a \(3\times\) speedup. O1, O8, and the undischarged global-dependency part of O6 stay open.
