# Seed attribution

Exploratory. Development data. Not O1. Not S3. No speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. No mechanism is claimed.

`carc/attrib/PREDICTION.md` states the decision rules. The driver refuses to search when any required sentence is missing. No hypothesis is selected in this file.

The phase-(c) minimal windows from job 14387477 are not a sufficiency result. The driver does not open that job. A radius of `(0, 0)` is not treated as sufficient.

## Pairs

The 11 pairs are the `REGISTERED` tuple in `carc/window/driver.py`, in that order. The driver parses that assignment. It does not keep a second copy of the accessions. Subject indices are loaded from `carc/shard/cuts.json` `dependency.sides`. A factorial index that disagrees with `cuts.json` stops the job. Neither index is selected.

## Flipping cells

A flipping cell is a layout cell in job 14387494 whose two r draws disagree on whether the stock line is present. The file is `/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json`. The driver groups `factorial` by `(name, q_layout, e_layout)`. Draw 0 and draw 1 must both be present. A cell is a flip when the two `present` bits differ. There are 16.

| Pair | Query layout | Reference layout | Draw 0 | Draw 1 |
|---|---|---|---|---|
| `CH10_WOLTR` | `after` | `after` | present | absent |
| `CH10_WOLTR` | `after` | `both` | present | absent |
| `CH10_WOLTR` | `both` | `after` | present | absent |
| `CH10_WOLTR` | `both` | `both` | present | absent |
| `VHUA_METVO` | `only` | `before` | absent | present |
| `VHUA_METVO` | `only` | `both` | absent | present |
| `VHUA_METVO` | `after` | `before` | absent | present |
| `VHUA_METVO` | `after` | `both` | absent | present |
| `VHUA_METVO` | `before` | `before` | absent | present |
| `VHUA_METVO` | `before` | `both` | absent | present |
| `VHUA_METVO` | `both` | `before` | absent | present |
| `VHUA_METVO` | `both` | `both` | absent | present |
| `ATP6_CERS5` | `after` | `after` | absent | present |
| `ATP6_CERS5` | `after` | `both` | absent | present |
| `ATP6_CERS5` | `both` | `after` | absent | present |
| `ATP6_CERS5` | `both` | `both` | absent | present |

The driver stops when the file's flips are not this table. The other eight pairs have no flipping cell. They are recorded as `no_flip`. They do not spend a `blastp` run.

The layouts are the boundary layouts. `only` means the focal record is first and last. `after` means it is first and not last. `before` means it is not first and is last. `both` means it is neither. The query file is the query layout only. The reference file is the reference layout only.

The proteins are `random.Random(20261123)` in `REGISTERED` order: for each pair, draw 0 then draw 1, and each draw is query `r_before`, query `r_after`, reference `r_before`, reference `r_after`, length 100, alphabet `ARNDCQEGHILKMFPSTWYV`. The driver replays that stream and stops when it disagrees with `proteins` in the result file. The keeping draw is the draw whose `present` bit is true. That draw is the one that is mutated.

## Neighbor

A slot is occupied when the layout places that random record. The slots are `q_before`, `q_after`, `e_before`, `e_after`. The neighbor that changes the line, for a pair, is every slot occupied in every flipping cell of that pair. The two draws put different sequences in each of those slots. On the registered 16 this is:

- `CH10_WOLTR`: `q_after` and `e_after`
- `VHUA_METVO`: `e_before`
- `ATP6_CERS5`: `q_after` and `e_after`

A pair whose flipping cells share no slot stops the job. The driver does not pick a different neighbor.

## Seeds

Default shapes are the backtick strings of length at least 8 in `research/phase2/CONTEXT_SOURCE.md`, in order of first appearance. The driver requires those unique strings to be `111101110111` and `111011010010111`. It stops when the file says something else.

The reduction is DIAMOND's `murphy10` at commit `6dc57174369ba131d35a21db9735a48ac01e6610`, `src/stats/stats.cpp:48`: `A KR EDNQ C G H ILVM FYW P ST`. `Reduction::Reduction` zeros the map before it writes those tokens (`src/basic/basic.cpp`). A residue in `ARNDCQEGHILKMFPSTWYVBJZX*_` that is not in a token stays in bucket 0 with `A`. `X` is in that bucket. A candidate is a placement of one shape on `q` and on `e` whose reduced letters match on every `1`, and whose span overlaps the stock alignment on both sequences. Stock coordinates are the twelve-field line. Query coordinates are forward. Subject coordinates use the inclusive span between `sstart` and `send`.

Mutate one candidate seed position to X at a time. The position is one `1` in the shape, on the side of the nearest common neighbor, the `1` closest to that neighbor whose residue is not already in the `X` bucket. A position whose residue reduces with `X` is not run. The length does not change. One run mutates one index. When several seeds contain that index, the result records the position as joint.

The search is the keeping draw's layout. Before mutations, that layout is run twice with no mutation. The two m8 bodies must be identical, and the stock line must be present. A miss stops the job. It is not a carrying seed.

A seed carries the stock line when the mutated run's agreed body does not contain that exact twelve-field line. Absence is a recorded outcome. A line that is not twelve fields stops the job.

## Distances

For a seed whose 0-based start is `s` and whose shape length is `w` on a record of length `L`:

- letters before the seed are `s`
- letters after the seed are `L - (s + w)`

Those two numbers are the distances to the two record ends, reported for `q` and for `e`. They are not the cover test.

## Cover

The counted distances in `research/phase2/CONTEXT_SOURCE.md`, section `Counted distance around one record`, are letters past the record or before its first residue. They are not a reach measured from the nearer edge of a seed. The four rho maxima are not a per-seed threshold. It does not invent distances. The driver does not fill in 20, 31, 36, 48, 51, or 67. There is no column named `letters` in that test.

A stage covers a carrying seed only when that seed's own load includes the neighbor residue the section names. The neighbor after the record is at local index `L + 1`. The neighbor before it is the last residue of the preceding record, at local index `-2`. The byte at `L` and the byte at `-1` are the one-letter delimiters.

The section states the stage-1 load `[p - 16, p + 32)` on the query and on the reference. `p` is that seed's start. The load is that half-open interval. If the section does not state a stage's geometry, that stage does not cover the seed.

`verify_hit` uses the left-most window, and that window is not itself the load. The `seed_offset` argument of `left_most_filter` is not the record offset. The caller passes `window_left - interval_overhang`. `interval_mod` is the query record offset modulo 32. For a seed whose only delimiter is the record boundary, the anchors before the subject clip are `[seed - (seed % 32), seed + 33)` when `seed % 32 < 16`, and `[seed - 16, seed + 33)` when `seed % 32 >= 16`. Both ends then stop at the record boundary. A seed at index 40 in a record of length 100 has anchors `[32, 73)`. Subject anchors are not built from the subject seed's own offset. They are the query anchors translated so the two seeds coincide, then clipped to the subject record. A query seed at index 0 and a subject seed at index 20, each in a record of length 100, give subject anchors `[20, 53)`. The load is `[anchor - 16, anchor + 32)` at an anchor in that window. The load at anchor 20 is `[4, 52)` and does not contain the preceding residue at `-2`. A query-side test of the query seed at index 0 uses the query anchors `[0, 33)`. Hit anchors are a subset of the window. The cover test uses the window.

The ungapped query span is `clip` on `[seed - 48, seed + 48)`. Clip stops at the delimiter and does not include it. The scored query letters stay inside the record, 0 before it and 0 after it. The subject pointer is the seed minus `window_left` and is not clipped. It scores that clipped window. `window_left` and the right extent are the letters clip kept on the query, each at most the stated 48. The 67-letter load is not a counted distance.

The driver refuses to start while `research/phase2/REVIEW_CONTEXT.md` lacks the line `rho_blocking_total: 0`. A nonzero total is the same refusal. When that file has more than one `rho_blocking_total` line, the last line is the total. Another section's `blocking_total` is not this line.

A carrying seed is covered when one common neighbor's first residue falls in a stated load. A pair is unexplained when it has a carrying seed and no stated load includes that residue. A pair with no carrying seed is not unexplained. A pair that exhausts 40 runs with candidates still untested is `incomplete`, unless a carrying seed already found is uncovered.

## Command

`theta_nr` is the JSON list in `carc/mp/PROTOCOL.md`. Every `blastp` is that list plus `--dbsize 209017843`. `--threads 2` is the single `--threads` entry inside that list. `-b` stays `2.0`. The driver creates `--tmpdir` before the blastp process. Replicates use `tmp1` and `tmp2`.

`makedb` is `--in` the cell reference FASTA, `--db` the cell prefix, `--threads 2`. It does not carry `-b` or `--dbsize`. `makedb` is not one of the blastp runs.

No argv contains `--log`, `--verbose`, `-v`, `--output-hits`, `--log-extend`, `--log-query`, `--log-subject`, or a `--trace` flag. The driver does not pass a trace flag.

## Replicates and the cap

The two replicates of a run are the raw bytes of the two m8 files. A replicate difference stops the job. It stops before any later run and before the unexplained call. The driver does not retry and does not change `--threads`.

The cap is 40 blastp runs per pair, 440 in total. A pair that still has candidates when fewer than two slots remain is `incomplete`, and the next pair still runs. The driver aborts before run 441. That abort happens before the process starts. The authorized plan is `11 * 40 = 440`.

## Pins

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

The driver does not recompile.

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`, `n = 575748`, `L = 209017843`. The driver checks the md5, then compares the parsed record count and the parsed letter total with those two integers. Subject `e` must be the record at the loaded index.

| Workload | Query | md5 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |

| Workload | Stock | SHA-256 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8` | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |
| TE | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8` | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` |

The parse is `engineering/fast_update.py` `read_fasta_fast`. A path under `workloads-20261120`, and a `GCF_` `protein.faa` name, is refused. The fresh-proteome workloads are not called. The reference is not downloaded again.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, 32G, `04:00:00`. The job does not request the node exclusively. `32G` is the envelope for parsing the pinned reference. The time bound covers at most 440 `blastp` processes. These are scheduling bounds, not a speed measurement.

`HALO_ATTRIB` is an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/attrib-${SLURM_JOB_ID}/`.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true, `speed_claim` false.

## Self-check

`python3 -I carc/attrib/driver.py --self-check` exits 0. It reads no FASTA and it does not run DIAMOND. It checks the flip rule, the neighbor slots, the `X` mutation, that a seed is covered only when its own load includes the neighbor's first residue, that `rho_blocking_total: 0` is required and another section's total is not, that a replicate difference stops before a later run, that a pair stops at 40 `blastp` runs, and that run 441 is refused before the process.
