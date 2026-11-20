# Gap test

Exploratory test on development data. Not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open. The result has no speed field. Development equality is not O1.

`carc/gap/test/PREDICTION.md` was written before this procedure. The driver refuses to search when any required sentence is missing. It does not choose a winner in that file.

Phase (c) of job 14387477 is not a sufficiency result. The driver does not open that job. A radius grid from that job is not treated as sufficient.

## Radii

The driver reads the four integers from the Radii sentence in `research/phase2/CONTEXT_SOURCE.md`, the one sentence that names `rho_before_Q`, `rho_after_Q`, `rho_before_E`, and `rho_after_E`. A missing sentence, or two such sentences, exits 2. The driver does not store those integers as the rho source.

The review gate is the last line in `research/phase2/REVIEW_CONTEXT.md` that starts with `rho_blocking_total:`. That line must be `rho_blocking_total: 0`. An earlier `rho_blocking_total: 1` does not close the gate. A missing line, or a last line that is not zero, exits 2 before any fasta is opened.

The search stops unless that sentence parses to query 16 and 31, reference 48 and 36.

## G_E

`G_E` is computed on the reference stream only. For one record the driver calls `engineering/fast_update.py` `halo` with `before=16` and `after=32`. It does not reimplement that walk. `cov_before` is the sum of `len(sequence)+1` over the indices `halo` returns that are less than the record. `cov_after` is the same sum over indices greater than the record. The seed is excluded.

A record is in `G_E` when `cov_before` is below `rho_before_E` or `cov_after` is below `rho_after_E`. Coverage equal to rho is outside `G_E`. The record id is the first whitespace-delimited token of the FASTA header. A repeated id exits 2 before the draw. The comparison does not split on `|`.

Query rho is not this threshold. Query rho is the letter window of q, below.

## P and the controls

Stock files are read. They are not searched again as a full database. No new full-database stock is run.

| Workload | Stock | SHA-256 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8` | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |
| TE | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8` | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` |

A row has the twelve qualified columns. `sstart` and `send` are the stock fields, read as integers and compared as written. `|e|` is the number of letters in the reference FASTA record of the subject. A row reaches when `sstart <= rho_before_E` or `send >= |e| - rho_after_E`. With the reviewed sentence those cuts are 48 and `|e| - 36`.

P is the stock rows of W1 and TE whose subject is in `G_E` and whose alignment reaches. The control rows are the stock rows whose subject is not in `G_E` and whose alignment reaches the same way. W1 and TE are one population, W1 before TE.

A draw item is one `(workload, q, e)` that has exactly one stock row and that row is in the population. A key with any other row count is not drawn. The exclusion is counted. It is not a pad.

The draw is a partial Fisher–Yates. One `random.Random(20261125)` is constructed. The gap population is sorted by `(workload, q, e)`, then `randrange` pops 30 items. The same generator, not reseeded, then pops 30 controls from the sorted control population. Fewer than 30 in either population exits 2 before DIAMOND. The short list is not returned and is not padded. The 30 gap items are sorted again for the search, and so are the 30 controls. `pick_rank` keeps the Fisher–Yates order.

## Embedding

The query file is the letter window of q at query rho. That window is `halo(workload, {q}, rho_before_Q, rho_after_Q)` plus q, in increasing file index. With the reviewed sentence the call is 16 before and 31 after. These are letters passed to `halo`, not a record count.

The reference file in the gap half is the records from e out through reference rho: `halo(E, {e}, rho_before_E, rho_after_E)` plus e, in stream order. With the reviewed sentence the call is 48 before and 36 after.

No outside records are drawn. The window is the whole file, in stream order. This is not the 200-record embedding.

A replaced record in the gap half is an index in the reference-rho neighbor set and not in the `(16, 32)` neighbor set. The seed is neither, and it is not replaced. Headers stay. Every record that is not replaced keeps its sequence bytes. A replaced sequence keeps the same length.

The rho half uses the same query window. Its reference file is the reference-rho window plus one record: the first record beyond that window. The window is a contiguous index range. The first record beyond it is the predecessor of its leftmost record when that predecessor exists, and otherwise the successor of its rightmost record. That one record is the replacement. The records inside reference rho keep their original bytes.

## Proteins and replicates

The alphabet is `ARNDCQEGHILKMFPSTWYV`. One `random.Random(20261126)` supplies every replacement. It is not the draw generator. Gap half first, in search order, draw 0 through 19, replaced indices in stream order, letters left to right by `choice`. The rho half then continues that generator: same pair order, draw 0 through 19, the one beyond record, letters left to right. An empty replacement set consumes no letters. The 20 gap-half strings are not copied onto the beyond record, because that record has its own length.

Each draw is written once. Both replicates read those bytes. The two replicates are two `blastp` processes. A difference in the raw m8 bytes stops the job before the line comparison, before the next draw, and before the rho half when the difference is in the gap half. The driver does not retry and does not change `--threads`.

The unreplaced embedding of that half is searched twice and is the comparator. Those runs are not part of the 2400. A replacement whose line list differs from that comparator is a changed line. A pair changes when at least one of its 20 draws changes.

## Halves

The gap half runs the 30 gap pairs, then the 30 controls. A control-pair change stops the job before the rho half and before any later control draw. The outcome of that stop is not a pass.

If no control changed, the rho half runs. This includes the case in which no gap pair changed. That outcome is `gap not exercised`. It is not a pass. P_rho is still judged when the rho half finishes.

P_rho holds when the rho half's changed-line count is 0. A changed line is one draw, gap or control, whose twelve-field list differs from the unreplaced rho embedding. The pass is all three predictions: at least one gap pair changed, no control pair changed, and P_rho holds. `p_rho_failed` is a finished rho half whose changed-line count is not 0. It is not a pass.

A replicate difference outranks the prediction. P_rho is not called.

## Command

`theta_nr` is the JSON list in `carc/mp/PROTOCOL.md`. Every `blastp` is that list plus `--dbsize 209017843` and one `--tmpdir`. `--threads 2` is the single `--threads` entry inside `theta_nr`. `-b` stays `2.0`. `-k` stays `0`. `--no-ranking` stays.

`create_tmpdir` creates the `--tmpdir` directory, including its parents, and returns only after the path is a directory. `subprocess.run` is after that call, for every `makedb` and every `blastp`. Replicates use `tmp1` and `tmp2`. `makedb` uses its own directory.

`makedb` is `--in` the cell reference FASTA, `--db` the cell prefix, `--threads 2`, and `--tmpdir`. It does not carry `-b` or `--dbsize`. `makedb` is not one of the 2400 `blastp` runs.

The replacement plan is `60 x 20 x 2 = 2400` `blastp` runs in the gap half and the same 2400 in the rho half. The driver aborts before DIAMOND when a replacement `blastp` would be run 2401 of that half. The comparator is `60 x 2 = 120` `blastp` runs in a half that finishes, and it does not increment the 2400.

## Pins

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

The driver does not recompile.

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`, `n = 575748`, `L = 209017843`. The driver checks the md5, then compares the parsed record count and the parsed letter total with those two integers.

| Workload | Query | md5 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |

The parse is `engineering/fast_update.py` `read_fasta_fast`. A path under `workloads-20261120`, and a `GCF_` `protein.faa` name, is refused. The fresh-proteome workloads are not called as a search. Q is not opened. The reference is not downloaded again.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, 32G, `24:00:00`. The job does not request the node exclusively. `32G` is the envelope for parsing the pinned reference. The time bound is the scheduler bound for this plan. It is not a measured duration.

`HALO_GAP_TEST` is an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the clone is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/gap-test-${SLURM_JOB_ID}/`.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true. The result has no speed field.

Exit 2 is a stop before the procedure finishes: the gate, a short draw, a pin failure, a replicate difference, or a control change. Exit 0 is a finished rho half, including `gap not exercised` and a failed P_rho. Those two are results. They are not a pass.

## Self-check

`python3 -I carc/gap/test/driver.py --self-check` exits 0. It uses a synthetic stream, reads no CARC fasta, and does not run DIAMOND. It checks the gap annulus, the empty control annulus, the first record beyond reference rho, the reach cut, the unpadded draw, the rho gate, the 2400 cap, and the live Radii sentence.

This procedure does not submit the job.
