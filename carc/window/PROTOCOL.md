# Window diagnostic

This is an exploratory diagnostic on development data. It is not O1, not S3, and not a speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. The driver records line equality, a radius grid, and replicate bytes. It does not name a mechanism.

`carc/window/PREDICTION.md` was written before the procedure below. The driver refuses to search when that file lacks any of these three sentences:

- P_win: if W_16,32(e) appears contiguously in context C, then line_q,e(Out_theta_nr(q, C; L)) equals line_q,e(Out_theta_nr(q, E)).
- P_win holds in all 51*5=255 runs.
- (16,32) equals stock for all 11.

## Equality

`line_q,e` is the ordered list of twelve-field lines whose `qseqid` is q and whose `sseqid` is e. The twelve fields are the `theta_nr` outfmt: `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`.

A present line equals the recorded stock line only when those twelve fields match as bytes. Absence on both sides is equality. A present-versus-absent difference, or different bytes, is a counterexample. The comparator is this byte match. It is not `compare.py`.

Every pair that this driver searches has exactly one recorded stock line. The driver stops before DIAMOND when a target has any other count.

## Window

E is the pinned Swiss-Prot reference, in file order, with the pinned `n = 575748`. For target e at index i,

`W_a,b(e) = (E_{i-a}, ..., E_{i-1}, e, E_{i+1}, ..., E_{i+b})`,

with `(a, b) <= (16, 32)`, in stock order. The left end is `max(0, i-a)`. The right end is `min(n-1, i+b)`. The tuple is that inclusive index range. These are record offsets. A letter radius is a different object, and the driver does not call the letter halo to build `W_a,b`.

`(16, 32)` is the full window when the tuple is `range(i-16, i+33)`, 49 records. Truncation at either end of E means it is shorter.

## Indices

The 11 pairs are dependency `M`. The driver loads each index from `carc/shard/cuts.json` `dependency.sides`. Where `research/phase2/EXPLAIN.md` states an index for that subject, the driver requires the same integer. A disagreement is written to `DISAGREEMENT.md` and the run stops. Neither index is selected.

`EXPLAIN.md` states an index for `CH10_PROM4`, `CH10_WOLTR`, `FIMZ_SALTY`, `VHUA_METVO`, `NUOI2_GEOMG`, `ATP6_ARTS2`, and `ATP6_CERS5`. The other four indices, `RPAA_SYNE7`, `XYLL3_ARATH`, `CAIB_SHIFL`, and `COX3_MYTED`, come only from `cuts.json`.

The search order of the 11 is `CH10_PROM4`, `CH10_WOLTR`, `FIMZ_SALTY`, `VHUA_METVO`, `RPAA_SYNE7`, `XYLL3_ARATH`, `NUOI2_GEOMG`, `CAIB_SHIFL`, `ATP6_ARTS2`, `ATP6_CERS5`, `COX3_MYTED`. The 40 drawn pairs follow them, sorted by `(q, e)`.

## Forty W1 pairs

The other 40 pairs are drawn from the recorded W1 `theta_nr` stock. A candidate is one `(q, e)` with exactly one stock line, whose subject is not one of the 11 target subjects. The population is sorted by `(q, e)`. `random.Random(20261121)` drives a partial Fisher–Yates through `randrange`. The written 40 are sorted again by `(q, e)`. A shortfall stops the search. This generator is a separate instance from the embedding generator.

`--list-pairs OUT` writes `OUT/pairs.json`, including the 40 ids, and returns before any DIAMOND call. The id is `q` + space + `e`.

## Stock and pins

Stock lines come from the recorded `theta_nr` stock m8. There is no new full-database search. Paths and md5 values for the reference and the two query files are the values in `carc/mp/PROTOCOL.md`.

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

The fresh-proteome workloads are not called. A path under `workloads-20261120` is refused.

## Command

`theta_nr` is the JSON list in `carc/mp/PROTOCOL.md`. Every `blastp` appends `--dbsize 209017843`, including a one-record database. `-b` stays `2.0`. `--threads 2` stays. The driver does not drop `--threads`.

`makedb` is `--in` the cell FASTA, `--db` the cell prefix, `--threads 2`. It does not carry `-b` or `--dbsize`. `makedb` is not one of the 1179 single-query runs.

The query file is the one record `q`. Each replicate gets its own `--tmpdir`. Both replicates read the same context FASTA bytes.

## (a) Embedding

For each of the 51 pairs, the driver builds 5 contexts. One `random.Random(20261121)` advances through the 11 targets in registration order, then the 40 drawn pairs, and within a pair through contexts 0, 1, 2, 3, 4. It is not reseeded per context.

Each context draws 2000 records from `E \ W_16,32(e)` by the same partial Fisher–Yates, then draws an insertion offset with `randrange(2001)`. The window is inserted at that offset as one block. The window stays in stock order and contiguous. The records outside the window stay in the draw order.

The prediction is that `P_win` holds in all `51 * 5 = 255` runs. One counterexample falsifies it. The driver writes that context and stops. It does not repair the context, does not change a flag, and does not start another embedding.

## (b) Radius sweep

For each of the 11 pairs only, the driver runs `q` on `W_a,b(e)` alone. The grid is `{0,1,2,4,8,16} × {0,1,2,4,8,16,32}`, 42 cells, in that axis order. Every completed cell is recorded.

A cell equals stock under the equality rule above. The minimal set is the grid points that equal stock and for which no other grid point `(a', b')` with `a' <= a`, `b' <= b`, and `(a', b') != (a, b)` also equals stock. Points off the grid are not in this comparison.

The driver also records whether any grid point fails while `(16, 32)` was the full window. The prediction is that `(16, 32)` equals stock for all 11. A failing cell stays in the record. The sweep continues through the remaining grid unless a replicate differs.

## (c) Replicates

Every radius cell runs twice, on the same context bytes. Any difference between the two output files is nondeterminism under `--threads 2`. The driver writes it and stops before the next cell. This outranks `P_win`: the two outputs are not scored as a window counterexample. The driver does not retry and does not change `--threads`.

Embedding cells are not replicated. The budget counts them once.

## Budget

The authorized plan is `255 + 2 * 11 * 42 = 1179` single-query `blastp` runs. The driver aborts before DIAMOND when the plan exceeds 1179. A later call that would be run 1180 aborts before that process starts.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, 32G, `12:00:00`. The job does not request the node exclusively.

`HALO_WINDOW` is an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/window-${SLURM_JOB_ID}/`.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true, `speed_claim` false.

## Self-check

`python3 -I carc/window/driver.py --self-check` passes with no reference FASTA and no DIAMOND. It checks that the window is records, that `W_16,32` truncates at index 0 and at index `n-1`, that an embedding keeps the window contiguous and in order, that a replicate difference stops before the next cell, that a plan of 1180 runs is refused, and that `--list-pairs` does not search.

## Boundaries

The result has no speed field. Development queries do not close O1. The fresh-proteome workloads are not called. The reference is not downloaded again.
