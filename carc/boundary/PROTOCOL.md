# Boundary factorial

Exploratory factorial on development data. Not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open. No mechanism is claimed. No hypothesis is selected before the runs.

`carc/boundary/PREDICTION.md` states the decision rules. The driver refuses to search when any required sentence is missing. It does not choose a winner in that file.

## Outcome

The outcome of a cell is whether the stock line is present. The stock line is the twelve-field line of `(q, e)` in the recorded `theta_nr` stock for that pair's workload. The twelve fields are `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`.

Absence is a recorded outcome. An empty body, or a body whose twelve-field lines do not include that exact line, is present = false. It is not an error and it is not retried. A line that does not have twelve fields stops the job. The driver does not run a new full-database stock.

## Pairs

The 11 pairs are the `REGISTERED` tuple in `carc/window/driver.py`, in that order. Subject indices are loaded from `carc/shard/cuts.json` `dependency.sides`. The driver matches `(workload, q, e)` and keeps the `REGISTERED` order. `EXPLAIN.md` is not consulted.

## Sets

Each cell puts nothing else in either set. The query file is the query layout only. The reference file is the reference layout only.

For `x` in `{q, e}` the four layouts, in this order, are:

1. `{x}` — `x` is first and last.
2. `x` then `r_after` — `x` is first and not last.
3. `r_before` then `x` — `x` is not first and is last.
4. `r_before` then `x` then `r_after` — `x` is neither first nor last.

The 16 cells are the cross of the four query layouts with the four reference layouts, query layout outer, reference layout inner.

## Random proteins

The alphabet is the 20 standard amino acids, `ARNDCQEGHILKMFPSTWYV`. Each `r` has length 100. Each letter is `random.Random.choice` on that alphabet.

One `random.Random(20261123)` supplies every random protein. For each pair in `REGISTERED` order, draw 0 takes four proteins, then draw 1 takes the next four from that same generator. The four proteins, in order, are query `r_before`, query `r_after`, reference `r_before`, reference `r_after`. All 16 cells of that pair and draw use those four. A layout that does not place `r_before` or `r_after` omits that record. It does not draw a replacement. The driver refuses the plan when any pair's draw 0 proteins equal its draw 1 proteins.

`H_win` stays the rule for the case in which the two draws' outcomes disagree.

After all 11 pairs have taken both draws, the same generator draws the 32-letter shift record. `r_before` and `r_after` do not change with `ell`. The prepended record of length `ell` is the first `ell` letters of those 32.

## Factorial

Loop order is `REGISTERED` pair, draw 0 then draw 1, query layout, reference layout, replicate 1 then replicate 2. Each cell runs twice. The budget is `11 * 16 * 2 * 2 = 704` `blastp` runs. `makedb` is not in that count.

A pair is boundary-sensitive when two layout cells that use the same r draw disagree on whether the stock line is present.

## Alignment sweep

The sweep runs after the factorial unless a replicate difference has already stopped the job. It uses the first 5 boundary-sensitive pairs in `REGISTERED` order. If fewer than 5 pairs are sensitive, it uses the first 5 `REGISTERED` pairs.

For `ell` in `1..32`, one record of length `ell` is prepended before `r_before`. The query axis and the reference axis are separate. On the query axis the prefix is on the query only, and the reference stays `r_before`, `e`, `r_after`. On the reference axis the prefix is on the reference only, and the query stays `r_before`, `q`, `r_after`. Proteins are draw 0 of that pair.

In the separator-joined letter stream used by this driver, one `\x00` sits between records, none sits before the first record, and none sits after the last. Prepending a record of length `ell` shifts the letter offset of `x` by `ell + 1`. It does not change whether `x` is first or last. `x` stays neither first nor last. It does not change `r_before` or `r_after`.

Two replicates. The budget is `5 * 32 * 2 * 2 = 640` `blastp` runs.

## Replicates

The two replicates of a cell are the raw bytes of the two m8 files. A replicate difference stops the job before any hypothesis call. It also stops before any later cell. The sweep does not start if the difference is in the factorial. The driver does not retry and does not change `--threads`.

## Decision

These are the rules in `PREDICTION.md`. The driver applies them only after both stages finish with agreeing replicates.

`H_end` survives when, for every pair, `(first_q, last_q, first_e, last_e)` determines the bit across both r draws and all `ell`. The key is `(pair_id, first_q, last_q, first_e, last_e)`. Pair identity stays in the function.

On these 32 values, a period is an integer `p` with `0 < p < 32`. The series at one pair and one axis is periodic with period `p` when the value at `ell` equals the value at `ell'` whenever `ell ≡ ell' (mod p)`. `p = 32` and `p = 64` are not periods of this series: the second cycle is not in `ell = 1..32`. The divisors that can repeat here are 2, 4, 8, and 16.

`H_align` survives if and only if at least one ell series is not constant and there exists `w` in `{8, 16, 32, 64}` such that every pair-and-axis series is periodic with a period that divides `w`. A constant series is periodic with period 1. Variation across pairs, with every ell series constant, is not a period. One `w` has to cover every series. The recorded `w` is the smallest such value.

`H_win` is reported only when `H_align` does not survive and `H_end` fails because the two r draws disagree. It is not a third statistical test.

If `H_align` survives, the outcome is `H_align`. The driver writes that and stops. It does not start another experiment. The result includes the full `(first, last)` truth table on both axes, per pair, for each draw: 16 cells, query layout by reference layout.

If `H_align` does not survive and `H_end` does, the outcome is `H_end`. If neither survives and the draws agree, the outcome is `none`. That name is not a hypothesis.

## Command

`theta_nr` is the JSON list in `carc/mp/PROTOCOL.md`. Every `blastp` is that list plus `--dbsize 209017843` and one `--tmpdir`. `--threads 2` is the single `--threads` entry inside `theta_nr`. `-b` stays `2.0`. The driver creates `--tmpdir` before the process starts. Replicates use `tmp1` and `tmp2`.

`makedb` is `--in` the cell reference FASTA, `--db` the cell prefix, `--threads 2`. It does not carry `-b` or `--dbsize`. `makedb` is not one of the 1344 `blastp` runs.

The authorized plan is `704 + 640 = 1344`. The driver aborts before DIAMOND when the plan is above 1344. Run 1345 aborts before that process starts.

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

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, 32G, `06:00:00`. The job does not request the node exclusively. `32G` is the envelope for parsing the pinned reference. The time bound covers 1344 `blastp` processes and one `makedb` per cell. These are scheduling bounds, not a speed measurement.

`HALO_BOUNDARY` is an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/boundary-${SLURM_JOB_ID}/`.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true, `speed_claim` false.

## Self-check

`python3 -I carc/boundary/driver.py --self-check` exits 0. It reads no FASTA and it does not run DIAMOND. It checks the decision rules, the layout cross, the `ell + 1` shift, the sweep selection, that a replicate difference stops before the sweep and before a hypothesis call, and that a plan above `704 + 640` is refused.
