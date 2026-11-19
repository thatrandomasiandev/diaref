# Context diagnostic

This is a diagnostic on development data. It is not O1, not S3, and not a speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. The driver records present, absent, and line equality. It does not name a mechanism. The coordinator applies the stop after the matrix.

`carc/context/PREDICTION.md` was written before the index and shard resolution below. The driver refuses to start when that file lacks any of these three sentences:

- H1 neighbor residues. C1 loses the 8 lost pairs, and C2 or C3 restores them.
- H2 co-resident interference. C1 keeps the 8, and C4 loses them. Some I subset of S(e) minus {e}, not necessarily adjacent to e, suppresses (q, e).
- H3 edge position. The outcome changes between C8, C9, and an interior placement of the same members.

## Indices

Every index is loaded from `carc/shard/cuts.json` `dependency.sides`. Where `research/phase2/EXPLAIN.md` states an index for the same subject, the driver requires the same integer. A disagreement is written to `DISAGREEMENT.md` and the run stops. Neither file is preferred.

`dependency.ranges` are half-open. `S(e)` is the unique dependency range that contains `e`. The natural `k = 8` ranges are not `S(e)`.

| Pair | Workload | `q` | Index | `S(e)` | `|S(e)|` | Place of `e` | Role |
|---|---|---|---:|---|---:|---|---|
| `CH10_PROM4` | TE | `WP_001026276.1` | 64097 | `[64097, 64098)` | 1 | the only record | present in job `14379673`; prediction failed |
| `CH10_WOLTR` | TE | `WP_001026276.1` | 64316 | `[64316, 64317)` | 1 | the only record | present in job `14379673`; prediction failed |
| `FIMZ_SALTY` | W1 | `WP_000070491.1` | 138420 | `[138420, 138421)` | 1 | the only record | present in job `14379673`; prediction failed |
| `VHUA_METVO` | TE | `WP_000107384.1` | 526587 | `[526587, 526588)` | 1 | the only record | lost from the LB / U-E body |
| `RPAA_SYNE7` | TE | `WP_000137873.1` | 408817 | `[408817, 526587)` | 117770 | first record | lost from the LB / U-E body |
| `XYLL3_ARATH` | TE | `WP_000256438.1` | 534605 | `[526588, 534606)` | 8018 | last record | lost from the LB / U-E body |
| `NUOI2_GEOMG` | TE | `WP_000493792.1` | 293939 | `[293939, 293940)` | 1 | the only record | lost from the LB / U-E body |
| `CAIB_SHIFL` | W1 | `WP_000106759.1` | 52798 | `[34511, 52799)` | 18288 | last record | lost from the LB / U-E body |
| `ATP6_ARTS2` | W1 | `WP_000135625.1` | 34442 | `[34442, 34443)` | 1 | the only record | lost from the LB / U-E body |
| `ATP6_CERS5` | W1 | `WP_000135625.1` | 34510 | `[34510, 34511)` | 1 | the only record | lost from the LB / U-E body |
| `COX3_MYTED` | W1 | `WP_000179819.1` | 79092 | `[64317, 79093)` | 14776 | last record | lost from the LB / U-E body |

Seven shards are `{e}`: the three subjects job `14379673` found present, and `VHUA_METVO`, `NUOI2_GEOMG`, `ATP6_ARTS2`, `ATP6_CERS5`. For each of those, C1 and C4 are the same member set. The driver still emits both rows. `EXPLAIN.md` states indices for those seven and for no other pair in this list. The four remaining indices are only in `cuts.json`.

`RPAA_SYNE7`, `XYLL3_ARATH`, `CAIB_SHIFL`, and `COX3_MYTED` are the four shards with `|S(e)| >= 3`. In the dependency order, `e` is the first record of `RPAA_SYNE7` and the last record of the other three. C8 is that first-record order. C9 is that last-record order. One of C8 or C9 is therefore the same order as C4. The other moves `e` to the opposite end. The rest of `S(e)` keeps increasing-index order.

## Contexts

`N-(e)` is the 16 reference records immediately before `e`. `N+(e)` is the 32 reference records immediately after `e`. Both counts are records. Every registered index has 16 records before it and 32 after it inside `n = 575748`.

`H_E` is one call of `engineering/fast_update.py` `halo(entries, seed, 16, 32)`. The return value is the out-keep set. The walk adds `len(sequence) + 1` while the running sum is below the radius. The radii are letter radii. A 16-record or 32-record window is a different set, and the driver does not build that window.

`U_q` is the S0 candidate subject set. `halo/update.py` builds a per-query map and then writes `status.json` without the `candidates` field, so no file stores a per-query set. Arm U-E ablates halo call 3, and `P_rep.faa` for that arm is the sorted member set `U` of that workload. The same set is used for every query in the workload.

| Workload | Path |
|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/arms/U-E/P_rep.faa` |
| TE | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/arms/U-E/P_rep.faa` |

C1 = `{e}`.

C2 = `{e} ∪ N-(e)`.

C3 = `{e} ∪ N+(e)`.

C4 = `S(e)`, increasing index.

C5 = `S(e) ∪ H_E(S(e))`, increasing index.

C6 = `U_q`, increasing index.

C7 = `U_q ∪ H_E(U_q)`, increasing index.

C8 = `S(e)` with `e` moved to the first record.

C9 = `S(e)` with `e` moved to the last record.

C8 and C9 have the same members as C4.

The interior placement, used only when `|S(e)| >= 3`, is the increasing order of `S(e) \ {e}` with `e` inserted at slot `|S(e)| // 2`. That slot is neither end. No record is added. When `|S(e)| < 3`, H3 is not testable and the interior row is omitted. The four large shards each receive one interior row. It is part of the matrix phase, after that pair's C9 and before the controls.

An ordered member list that was already searched for the same query is not searched again. The later row is emitted and points at the earlier context. Job `14379673` already searched `{e}` for the three present pairs and recorded each stock line as present. Those three `{e}` orders are filled from that job. They are not a new claim and they are not a new DIAMOND call. C4, C8, and C9 of those three pairs are that same order.

## Command

Each search is `q` alone against that context FASTA.

`theta_nr` is the `THETA_NR` JSON list in `carc/mp/PROTOCOL.md`, plus `--dbsize 209017843` on every `blastp`, including a one-record database. `makedb` uses `--threads 2` and does not carry `--dbsize`. The binary is not recompiled.

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`, `n = 575748`, `L = 209017843`.

| Workload | Query | md5 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |

The stock line is the twelve-field line in the recorded `theta_nr` stock m8. No new full-database stock is run.

| Workload | Stock | SHA-256 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8` | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |
| TE | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8` | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` |

A row records whether `(q, e)` is present and whether the printed twelve-field line equals that stock line.

## Order of work

1. All 11 pairs, contexts C1 through C9, in the table order. An interior row follows C9 when `|S(e)| >= 3`.
2. The 20 edge controls. Each control runs C1, C4, and C8 only. `S(e)` is still the dependency shard that contains the subject.
3. ddmin, one lost pair at a time, and only when that pair's C1 keeps `(q, e)` and its C4 loses it.

The matrix is finished even when a pair fits none of H1–H3. ddmin does not start during the matrix or during the controls.

A pair supports the H2 pattern only when C1 keeps `(q, e)` and C4 loses it. The witness is a set `I ⊆ S(e) \ {e}` such that `(q, e)` is absent from `Out(q, {e} ∪ I)` and, for every `i ∈ I`, `(q, e)` is present in `Out(q, {e} ∪ I \ {i})`. The search is Zeller's ddmin on `S(e) \ {e}`, with the C4 result cached as the first failing set and not counted again. Membership is written in increasing index. The cap is 64 DIAMOND runs for that pair. A smaller failing set that is not yet one-minimal is `incomplete`. The next pair starts only after this pair is complete or incomplete. The cap stays 64.

`|S(e)| < 3` cannot show the H2 pattern when C1 and C4 share one result. The reserve below still holds 64 runs for each of the eight lost pairs.

## Edge control

Natural `k = 8` boundaries in `carc/shard/cuts.json` are `65382, 130897, 201251, 266811, 330723, 431110, 493577`. An eligible pair is a line of the W1 or TE stock m8 whose subject index is `b - 1` or `b` for one of those boundaries.

The population is sorted by workload, query id, subject id, and index. `random.Random(20261121)` drives a partial Fisher–Yates through `randrange`. The draw is 20 pairs. A shorter population is kept whole and the shortfall is recorded. The written list is sorted again.

`--list-edges OUT` writes `OUT/edges.json` and exits before any DIAMOND call.

## Budget

The authorized maximum is `11 × 9 + 8 × 64 = 611` main single-query searches, plus `20 × 3` control searches. `makedb` is not a search in this count. Repeated rows of an identical ordered member list share one `blastp`. The three recorded `{e}` searches are not repeated. The worst-case plan under those rules is 75 matrix and interior searches plus 512 ddmin searches, which is 587. The driver aborts before DIAMOND when a plan exceeds 611 main searches or 60 control searches. A later call that would be search 612 on the main counter aborts before the process starts.

## Labels

`exploratory`. `development_data` true. `exact_is_not_O1` true. `speed_claim` false. The fresh-proteome workloads are not called. The reference is not downloaded again.

`python3 -I carc/context/driver.py --self-check` passes without DIAMOND and without the reference FASTA. It checks the record flanks, the singleton identity of C1 and C4, the letter halo, the ddmin gate, the refusal of 612 main searches, and that `--list-edges` does not search.
