# Letter-window diagnostic

Exploratory diagnostic on development data. Not O1, not S3, and not a speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. The driver records line equality. It does not name a mechanism.

`carc/window2/PREDICTION.md` was written before the procedure below. The driver refuses to search when that file lacks any of these three sentences:

- P_win2: if W_bar_E(e) appears contiguously in reference context C and W_bar_Q(q) appears contiguously in query context Q', then line_q,e of Out_theta_nr(Q', C; L) equals the stock line.
- Prediction: the stock line returns (4.32e-15, bitscore 67.8, query WP_001026276.1, subject sp|A9BCC5|CH10_PROM4).
- Prediction: P_win2 holds in all 510.

## Equality

`line_q,e` is the ordered list of twelve-field lines whose `qseqid` is q and whose `sseqid` is e. The twelve fields are the `theta_nr` outfmt: `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`.

A present line equals the recorded stock line only when those twelve fields match as bytes. Absence on both sides is equality. A present-versus-absent difference, or different bytes, is a counterexample.

Every pair that this driver searches has exactly one recorded stock line. The driver stops before DIAMOND when a pair has any other count.

Phase (a) asks whether that stock line is present. Equality with `relation` `twelve_fields` is the line returning. `absent_both` is equality under the rule above and is a miss for phase (a), because the line did not return.

## Letter window

`halo` is `engineering/fast_update.py` lines 75–84. The driver calls that function. It does not edit it and it does not reimplement the walk.

For a record `x` at index `i` in file `S`, one call `halo(S, {i}, before, after)` walks records outside the seed. Backward, the running sum starts at 0 and adds `len(sequence) + 1` while the sum is below `before`. Forward, the same walk uses `after`. The return value is the indices outside the seed.

`W_bar_S(x)` is those indices plus `i`, in stream order. Stream order is increasing file index.

`before` and `after` are letter radii passed to `halo`. In phases (a) and (b) they are 16 and 32. In phase (c) each axis uses one pair from `(0, 0)`, `(1, 1)`, `(4, 8)`, `(8, 16)`, `(16, 32)`. These radii are letters passed to halo, not record counts.

A 16-record flank and a 32-record flank are a different object. This driver does not build that object.

## Indices

The 11 pairs are the `REGISTERED` tuple in `carc/window/driver.py`. The driver loads that tuple. It does not copy a second list.

Each index is loaded from `carc/shard/cuts.json` `dependency.sides`. Where `research/phase2/EXPLAIN.md` states an index for that subject, the driver requires the same integer. A disagreement is written to `DISAGREEMENT.md` and the run stops before DIAMOND. Neither index is selected.

`CH10_PROM4` is index 64097. That is the subject index of the saved context below. Any other integer stops the run before DIAMOND.

The search order of the 11 is the registered order: `CH10_PROM4`, `CH10_WOLTR`, `FIMZ_SALTY`, `VHUA_METVO`, `RPAA_SYNE7`, `XYLL3_ARATH`, `NUOI2_GEOMG`, `CAIB_SHIFL`, `ATP6_ARTS2`, `ATP6_CERS5`, `COX3_MYTED`.

## Forty W1 pairs

The other 40 pairs are drawn from the recorded W1 `theta_nr` stock. A candidate is one `(q, e)` with exactly one stock line, whose subject is not one of the 11 target subjects. The population is sorted by `(q, e)`. A fresh `random.Random(20261121)` drives a partial Fisher–Yates through `randrange`, the same rule as `carc/window/PROTOCOL.md`. The written 40 are sorted again by `(q, e)`. A shortfall stops the search before DIAMOND.

This generator is a separate instance from the phase (a) generator and from the phase (b) generator. Each instance is constructed with seed 20261121.

## Pins

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

The driver does not recompile.

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`, `n = 575748`, `L = 209017843`.

| Workload | Query | md5 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |

| Workload | Stock | SHA-256 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8` | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |
| TE | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8` | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` |

The fresh-proteome workloads are not called. A path under `workloads-20261120` is refused. The reference is not downloaded again.

Saved phase (a) reference context:

`/scratch1/jjt_373/halo-carc/exploratory/window-14385119/embed/TE_WP_001026276.1_sp_A9BCC5_CH10_PROM4/c0/context.faa`

SHA-256: `d2a5d9660bafb8f8c449a81ab69bb3ee73e171ff69253a2227de5efd7c2c32ee`

The driver checks this hash before DIAMOND. A different hash refuses the run. The driver does not rewrite that file.

The CH10_PROM4 stock line loaded from the pinned TE stock must be the twelve-field line whose evalue field is `4.32e-15`, whose bitscore field is `67.8`, whose query is `WP_001026276.1`, and whose subject is `sp|A9BCC5|CH10_PROM4`. Any other bytes stop the run before DIAMOND.

## Command

`theta_nr` is the JSON list in `carc/mp/PROTOCOL.md`, including `--threads 2`, `-k 0`, `-b 2.0`, and `--no-ranking`. Every `blastp` appends `--dbsize 209017843`. The driver creates `--tmpdir` before that process. Each replicate has its own `--tmpdir`.

`makedb` is `--in` the reference context, `--db` the cell prefix, `--threads 2`. It does not carry `-b` or `--dbsize`. `makedb` is outside the blastp count.

## Embedding

An embedded context draws 200 records from the file indices outside the letter window. The draw is the partial Fisher–Yates in `carc/window/driver.py` `embed_window`: `randrange` on the remaining pool, once per outside record, then one `randrange(201)` for the insertion offset. The letter window is inserted at that offset as one block, in stream order. The outside records stay in the draw order.

200 is the outside count for phase (a) and for both axes of phase (b). A pool shorter than 200 stops the search. The driver does not shrink the draw.

## (a) CH10_PROM4

Phase (a) searches only `CH10_PROM4`.

The reference context is the saved file above. It is passed to `makedb` at that path. Phase (a) does not build `W_bar_E` and does not rewrite the saved bytes.

`Q'` is `W_bar` of `WP_001026276.1` in the TE workload, radii 16 and 32, embedded as one contiguous block inside 200 other TE queries. The embedding uses its own `random.Random(20261121)`.

The driver runs that search twice. A replicate difference stops the job before (b). The two outputs are not scored against stock.

When the replicates agree, the driver records whether the stock line returned. A miss is recorded and (b) starts. A hit is recorded and (b) starts. Do not repair the context.

## (b) Both axes

51 pairs: the 11, then the 40. Five contexts each. Both axes are embedded. Each context is searched twice. `51 * 5 * 2 = 510` blastp runs.

One `random.Random(20261121)` walks pairs, and within a pair walks contexts 0, 1, 2, 3, 4. It is not reseeded per context. Within a context the reference window is embedded first and the query window second. This instance is not the pair-draw instance and not the phase (a) instance.

The reference file is `W_bar_E(e)` among 200 other reference records. The query file is `W_bar_Q(q)` among 200 other records of that pair's workload. Radii are 16 and 32 letters.

Prediction: P_win2 holds in all 510. One counterexample with both windows matched falsifies it. Both windows matched means each letter window appears once, as a contiguous block, in the context that was searched. The driver saves both context FASTA files and stops (b). Do not repair. Do not start (c).

A broken embedding, one that does not contain its window as one contiguous block, stops as an embedding failure. It is not a falsification of P_win2, and (c) does not start.

A replicate difference stops before the stock comparison, before the next context, and before (c).

## (c) Letter-radius grid

Phase (c) starts only when (b) finishes with no counterexample and no replicate difference.

The pairs are the 11. The cells are the pairs

`(a_E, b_E), (a_Q, b_Q)` with each pair in `{(0, 0), (1, 1), (4, 8), (8, 16), (16, 32)}`.

That is 25 cells. Reference radius is the outer axis, in the order written above, and query radius is the inner axis. Each cell is searched twice. `25 * 11 * 2 = 550` blastp runs.

These radii are letters passed to halo, not record counts. The reference context is `W_bar` at `(a_E, b_E)` alone. The query context is `W_bar` at `(a_Q, b_Q)` alone. Phase (c) draws no outside records.

A cell equals stock under the equality rule above. The smallest windows of a pair are the cells that equal stock and for which no other equal cell is componentwise less than or equal on both letter radii. The driver reports that set for each pair whose 25 cells finished. An empty set is the report when no cell equals stock.

The grid continues through an unequal cell. A replicate difference stops before the next cell. The driver does not repair the cell.

## Budget

The authorized plan is `2 + 510 + 550 = 1062` single-query `blastp` runs. The driver aborts before DIAMOND when the plan is any other number. A later call that would be run 1063 aborts before that process starts.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, 32G, `12:00:00`. The job does not request the node exclusively. The time limit is the scheduler bound for this plan. It is not a measured duration.

`HALO_WINDOW2` is an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/window2-${SLURM_JOB_ID}/`.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true, `speed_claim` false.

## Self-check

`python3 -I carc/window2/driver.py --self-check` exits 0. It reads no FASTA and it does not run DIAMOND.

## Boundaries

The result has no speed field. Development queries do not close O1. The fresh-proteome workloads are not called. The reference is not downloaded again. This procedure does not submit the job.
