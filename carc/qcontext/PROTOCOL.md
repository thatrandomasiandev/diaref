# Query context

Exploratory. Development data. Not O1. Not S3. No speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. The driver records presence, absence, replicate agreement, and a ddmin witness or `incomplete`. It does not name a mechanism.

`carc/qcontext/PREDICTION.md` was written before this search. The driver refuses to search when that file lacks any of these sentences:

- A replicate difference is nondeterminism under --threads 2.
- The driver writes that difference and stops before any later cell.
- A loss only under W_cell is the trigger for ddmin.

## Pairs

These four pairs were lost in the halo-off reference cell and present when `q` alone was searched against every reference context in job `14381799`. This experiment does not rerun `14381799`.

| Pair | Workload | `q` | `e` | Index |
|---|---|---|---|---:|
| `CAIB_SHIFL` | W1 | `WP_000106759.1` | `sp\|P59394\|CAIB_SHIFL` | 52798 |
| `ATP6_ARTS2` | W1 | `WP_000135625.1` | `sp\|A0JY70\|ATP6_ARTS2` | 34442 |
| `ATP6_CERS5` | W1 | `WP_000135625.1` | `sp\|A4WNY6\|ATP6_CERS5` | 34510 |
| `COX3_MYTED` | W1 | `WP_000179819.1` | `sp\|P41775\|COX3_MYTED` | 79092 |

`S(e)` is loaded from `carc/shard/cuts.json` `dependency.ranges`. The ranges are half-open. `S(e)` is the unique dependency range that contains the subject index in `dependency.sides`. The natural `k = 8` shard is not `S(e)`. The driver does not switch to it.

| Pair | `S(e)` | `|S(e)|` | Place of `e` |
|---|---|---:|---|
| `CAIB_SHIFL` | `[34511, 52799)` | 18288 | last record |
| `ATP6_ARTS2` | `[34442, 34443)` | 1 | the only record |
| `ATP6_CERS5` | `[34510, 34511)` | 1 | the only record |
| `COX3_MYTED` | `[64317, 79093)` | 14776 | last record |

A cuts index or range that disagrees with this table stops the run before DIAMOND.

## H_E and H_Q

`H_E` is one call of `engineering/fast_update.py` `halo`, radii 16 and 32 letters, on the index set `S(e)`. The return value is the out-keep set. The walk adds `len(sequence) + 1` while the running sum is below the radius. The driver does not edit that function, and it does not call it once per record.

`H_Q` is the record window of 16 records before and 32 records after. It is not that letter walk. For a seed set `S` in a file of `n` records, `H_Q(S)` is the set of indices `k ∉ S` such that, for some `i ∈ S`, `i - 16 ≤ k < i` or `i < k ≤ i + 32`, clipped to `[0, n)`. Those are record counts. `H_Q({q})` is the 16 records before `q` and the 32 records after `q`. `H_Q` does not call `halo`.

## G and W_cell

`W_cell` is the workload file in its original order. All four pairs use W1. The path and md5 are in `carc/mp/PROTOCOL.md`:

`/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`

md5 `73885735a402007a416ddcc7ef8b694a`.

The original U-E cell's query file was the full workload. It had no query group. G is not read from that cell, and this experiment does not invent a group.

`G` is `q`'s group under `group_ranges` in `carc/shard/split.py`. The driver calls that function and does not edit it. `carc/shard/REGISTERED.json` registers `g` as 1 and 4. `group_ranges(n, 1)` is the single interval `[0, n)`, which is the full workload, already named `W_cell`. `G` is the interval of `group_ranges(n, 4)` that contains `q`'s index in W1. `n` is the record count of that file. The index is the parse order of `engineering/fast_update.py` `read_fasta_fast`. Groups are contiguous, cover `[0, n)`, differ in length by at most one, and the earlier groups are the larger ones.

`halo/update.py` writes the U-E replay query to `W1/arms/U-E/P_q.faa`. U-E turns off halo call 3 and leaves call 2 on. The published body is filtered from that replay. `P_q.faa` is not `G`. When the cross does not reproduce the loss, the recorded command line is read from the job logs rather than reconstructed from this paragraph.

## Cross

For each pair, in the table order:

`R ∈ {S(e), S(e) ∪ H_E(S(e))}` and `Q ∈ {{q}, G ∪ H_Q(G), W_cell}`.

| Order | `R` | `Q` |
|---|---|---|
| 1 | `S(e)` | `{q}` |
| 2 | `S(e)` | `G ∪ H_Q(G)` |
| 3 | `S(e)` | `W_cell` |
| 4 | `S(e) ∪ H_E(S(e))` | `{q}` |
| 5 | `S(e) ∪ H_E(S(e))` | `G ∪ H_Q(G)` |
| 6 | `S(e) ∪ H_E(S(e))` | `W_cell` |

Six cells per pair, each twice. `4 × 6 × 2 = 48` `blastp` runs. `makedb` is not in that count. A reference FASTA is indexed once and reused by the two replicates and by any later cell with the same reference members.

Subset FASTA files are written in increasing index, as `>{header}\n{sequence}\n`. `W_cell` is the original W1 path, not a rewrite.

A replicate difference is nondeterminism under `--threads 2`. The comparison is the raw bytes of the two m8 files. The driver writes the cell, the two SHA-256 values, and stops before any later cell. Later pairs do not start. ddmin does not start. The recorded halo-off cell is not read on this stop.

## ddmin

The committed trigger is: a loss only under `W_cell` is the trigger for ddmin.

Operationally, ddmin starts only when both replicates of `(S(e), W_cell)` agree that `(q, e)` is absent and both replicates of `(S(e), {q})` agree that `(q, e)` is present. The group cell is recorded. It does not have to keep the pair. A loss on `S(e) ∪ H_E(S(e))` does not start ddmin. A loss on `{q}` does not start ddmin.

`J` is a set of workload indices other than `q`. The universe is every other index in W1. The empty set is cached from `(S(e), {q})` as keeping the pair. The full complement is cached from `(S(e), W_cell)` as losing it. Those two caches are not new DIAMOND runs.

The witness is

`(q, e) ∉ Pairs(Out({q} ∪ J, S(e)))`,

and for every `j ∈ J`, `(q, e)` is present in `Out({q} ∪ J \ {j}, S(e))`.

Membership in the query file is increasing workload index. The reference is `S(e)`, not `S(e) ∪ H_E(S(e))`. The cap is 64 `blastp` runs for that pair. The 65th run is refused before the process starts, and the pair is `incomplete`. A later pair still runs. The report of a witness gives `J`, the position of `q` relative to each `j` (`before` or `after`, and the absolute index distance in the workload), and whether `J ⊆ H_Q({q})`.

## No reproduced loss

If every finished cell keeps `(q, e)`, no query context reproduced the loss. The driver does not rerun the original job and does not resubmit `14370248`. It reads the recorded halo-off cell from `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248` and the logs `/scratch1/jjt_373/halo-carc/logs/ablation-14370248.out` and `.err`: the command lines those logs actually contain, the input hashes in `result.json` and on the U-E files that are present, and the node line if one was written. A blastp argv that is not in the logs is left null. The discrepancy is `unexplained`.

## Command

Every `blastp` is `theta_nr` plus `--dbsize 209017843`. `theta_nr` is the JSON list in `carc/mp/PROTOCOL.md`. `--tmpdir` is omitted. Each replicate has its own directory, so the default temporary directory is that directory. `makedb` uses `--threads 2` and does not carry `--dbsize`. The binary is not recompiled.

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`, `n = 575748`, `L = 209017843`. The driver checks the md5, then compares the parsed record count and the parsed letter total with those two integers. A mismatch stops the run before DIAMOND.

The stock line is the twelve-field line in the recorded `theta_nr` stock m8. No new full-database stock is run.

| Workload | Stock | SHA-256 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8` | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |

A cell records whether `(q, e)` is present and whether the printed twelve-field line equals that stock line.

## Budget

The authorized maximum is 48 replicate `blastp` runs plus at most `4 × 64` ddmin `blastp` runs. The driver aborts before DIAMOND if a plan exceeds that, including a plan that reserves 65 ddmin runs for one pair. `makedb` is outside the count.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, `16G`, `04:00:00`. The job does not request the node exclusively.

Output is `/scratch1/jjt_373/halo-carc/exploratory/qcontext-${SLURM_JOB_ID}/`. The submitter sets `HALO_QCONTEXT` to an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`. The driver applies the same refusal before DIAMOND.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true, `speed_claim` false.

`python3 -I carc/qcontext/driver.py --self-check` passes without a FASTA read and without DIAMOND. It checks that `H_Q` is records and `H_E` is not, that ddmin does not start unless `W_cell` loses and `{q}` keeps, that a replicate difference stops the job, and that the cap refuses a 65th ddmin run on one pair.
