# UniRef50 order follow-up: letters and the (8,8) set

exploratory. s3=false. speed_claim=false. Not S3. Not O1.

`ORDER_PAIR_UNIREF.md` and `INTERPRET_PAIR_UNIREF.md` are not edited.
The phrase "\(f_L \ge 0.954\)" is not used as a bound: 0.954 counts records.

## §1. What was already on disk

Order OUT `/scratch1/jjt_373/halo-carc/exploratory/order-uniref-14954459/work/`
keeps, per record, digest, ordinal and length (`raw0.tsv`, `raw1.tsv`) and the
neighbour fields used to recompute \(C_0/C_\Delta/C_R\) (`u_by_o1.tsv`,
`delta64.txt`, `rm64.txt`). Labels were not stored as a column. They were
recomputed with `order_stream.classify_reasons`. `order_stream.py` was not
rerun and was not edited.

### Verify jobs, quoted, not reconciled

`INPUTS_PAIR_STREAM.md`:

> Slurm verify job **14873619** (`halo_pair_hash`, COMPLETED 00:00:32, Exit 0:0): all five fields matched.

`RESULTS_PAIR_STREAM_FULL.md`, job 14874900, `input_verify=PASS`:

> fa_size_B=16956977217
> fa_sha256=75b84190495cfa2585767c6e09e001cf9cd18b5200d921b0fbbbcdd0d0c3d6bc
> xml_size_B=20587679812
> gz_size_B=9182717121
> gz_md5=0dd988dc772143255691f30c0fb9e396

Same five fields. 14873619 is the §6-era verify. 14874900 is the full-run verify.

## Inclusion

From `nrec.sigma` (lines 39–47 and 49–57): the first letter of a non-edge side
is the separator `S`. The neighbour identity is written only if budget remains.
So \(B=1\) (and \(A=1\)) does **not** put `R<id-hex>` in \(\sigma\). The claim
for every \(B,A\ge 1\) is false. Nothing is subtracted for that hole, because
the radii here are \((48,36)\) and \((8,8)\).

For \(B\ge 2\) and \(A\ge 2\), a changed left neighbour puts a different
`R<id-hex>` on that side, or replaces `E<B>` with `S` when only one index is
at the edge. The right side is the same with \(A\). So \(N_0\ne N_1\) implies
\(\sigma\) differs, the record is retained, and it lies in \(W\). With
\(\Delta\subseteq W\),

\[
W_{(B,A)}\supseteq R_1\setminus C_0.
\]

Hence \(\underline{f}_L = 1 - L(C_0)/L_1\) is a lower bound on
\(L(W)/L_1\) and on \(L(W\cup H)/L_1\) at those radii. \(C_*\) uses 64-bit
prefixes. T2 is the check against full-identity \(\sigma\).

## T1 (*measured*, job 14961500)

| Set | Letters | / \(L_1\) |
|---|---:|---:|
| \(\Delta\) | 2,939,063,076 | 0.2309 |
| \(C_\Delta\) | 3,925,928,237 | 0.3085 |
| \(C_R\) | 5,382,566,370 | 0.4229 |
| \(C_0\) | 479,828,797 | 0.03770 |
| \(L_1\) | 12,727,386,480 | 1 |

Partition: the four letter masses sum to \(L_1\). Class counts match
14954459. \(\underline{f}_L = 0.96230\). The exact ratio
\(1/\underline{f}_L = 1.03918\). Ceiling to 4 significant figures: **1.040**.
\(L(C_0) < L_1/3\), so \(1/\underline{f}_L < 1.5\). F3 holds. 1.040 is also
\(< 1.05\).

## T2 (*measured*, job 14961501)

\((8,8)\), `pair_stream.compute_delta_nrec` on the stored digests.

\[
|W^{\mathrm{wo}}_{(8,8)}\,\triangle\,(C_\Delta\cup C_R)| = 0.
\]

Both directions are 0. The short/long split is 0/0. \(|W^{\mathrm{wo}}|=|C_\Delta\cup C_R|=30{,}435{,}959\) and \(|\Delta|=8{,}910{,}702\).

This is a set equality, not only a count match.

## Predictions

| Prediction | Outcome |
|---|---|
| \(L(C_0)/L_1 \le 0.10\) | 0.03770, holds |
| \(1/\underline{f}_L < 1.12\) | 1.03918, holds |
| symmetric difference \(\le 1{,}600{,}451\) | 0, holds |

## Paper-ready sentence

Between UniRef50 2026_03 and 2026_04, 60.3% of unchanged records gain new neighbours by reordering alone; at least 0.9623 of letters must be recomputed, so incremental replay can save at most a factor 1.040.
