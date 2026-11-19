# Window counterexample, two more searches

This confirms one saved embedding from job `14385119`. It is an exploratory check on development data. Not O1, not S3, and not a speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. No mechanism is claimed.

The driver does not rerun the 255 embeddings and does not run the radius sweep.

## Already checked

The coordinator checked the saved context. This driver does not open the Swiss-Prot reference and does not repeat that comparison. The SHA-256 pin is the identity of those bytes.

File: `/scratch1/jjt_373/halo-carc/exploratory/window-14385119/embed/TE_WP_001026276.1_sp_A9BCC5_CH10_PROM4/c0/context.faa`

SHA-256: `d2a5d9660bafb8f8c449a81ab69bb3ee73e171ff69253a2227de5efd7c2c32ee`

The file has 2049 records. Context indices 1795 through 1843, slice `[1795:1844]`, match Swiss-Prot 2026_03 indices 64081 through 64129 in header and sequence, with 0 mismatches. That serialization is present in the file. Record 16 of that window is `sp|A9BCC5|CH10_PROM4`, reference index 64097. The saved `out.m8` is in that same directory.

## Record

The driver pins that context file by SHA-256 and refuses to start DIAMOND when the hash differs. It then reads the saved `out.m8` and records whether that file contains the stock line for `WP_001026276.1` against `sp|A9BCC5|CH10_PROM4`.

`line_q,e` is the ordered list of twelve-field lines whose `qseqid` is `WP_001026276.1` and whose `sseqid` is `sp|A9BCC5|CH10_PROM4`. The twelve fields are the `theta_nr` outfmt: `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`. The stock line is the single such line in the pinned TE stock. Containment is membership of that exact line. Equality is list equality with that one line. No pair line is `present_versus_absent`. Any other list is `different_bytes`.

P_win is recorded false only when the two new outputs match the saved out.m8 and line_q,e of that file is not the one stock line.

A reproduced file whose pair line is the one stock line retracts the saved absence. `P_win` is not recorded true from that cell.

## Two searches

The query is the one record `WP_001026276.1` from the pinned TE file. The driver writes that record under the output directory and runs `blastp` on the pinned `context.faa` twice more.

`makedb` of the context runs once, with `--threads 2`, and without `--dbsize`. Both searches use that database. The driver does not edit the context, does not change a flag, and does not start another embedding.

A difference between the two new outputs is nondeterminism and stops before any other conclusion. The driver writes the two outputs and does not compare them with the saved `out.m8`. `P_win` stays unrecorded. The driver does not retry and does not change `--threads`.

When the two new outputs are the same bytes and those bytes differ from the saved `out.m8`, the outcome is `not_reproduced`. `P_win` stays unrecorded.

## Pins

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

The driver does not recompile.

TE query: `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa`

md5 `a703200e3967517b57f8f7469bb1bd8c`

TE stock: `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8`

SHA-256 `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a`

`theta_nr` is `THETA_NR` in `carc/window/driver.py`. The driver loads that list. It refuses to run when the list differs from the JSON list in `carc/mp/PROTOCOL.md`:

```json
["--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0", "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore", "--no-ranking"]
```

## Command

Every `blastp` is that list plus `--dbsize 209017843` and one `--tmpdir`. `--threads 2` remains the single `--threads` entry from `THETA_NR`. `-b` stays `2.0`. The driver creates each `--tmpdir` before that process. The two replicates use `tmp1` and `tmp2`.

`makedb` is `--in` the pinned context, `--db` the output prefix, `--threads 2`. It does not carry `-b` or `--dbsize`. `makedb` is not one of the two searches.

A path under `workloads-20261120` is refused. The reference is not downloaded again.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, 16G, `01:00:00`. The job does not request the node exclusively.

`HALO_WINDOW_CONFIRM` is an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/window-confirm-${SLURM_JOB_ID}/`.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true, `speed_claim` false.

## Self-check

`python3 -I carc/window/confirm/driver.py --self-check` exits 0. It does not read the context FASTA and it does not run DIAMOND.

## Boundaries

The result has no speed measurement. Development queries do not close O1. This procedure does not submit the job.
