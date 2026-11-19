# Chunked multiprocessing pilot

This pilot measures DIAMOND 2.2.5 `--multiprocessing` when the reference partition has more than one chunk. It is a measurement of that flag. It is not a novelty claim, not O1, not S3, and not a speed claim. The chunk rule remains DIAMOND's `create_partition`. Development queries do not close O1. S3, the UniRef50 sizing note and its speed campaign, does not start here.

Job `14380066` used `-b 2.0` and wrote one reference chunk (`reference_chunk_lines` had `lines = 1` on query chunk 0). \(c(2.0) = 1\) under the formula below. This pilot does not rerun that block size as a cell. The coordinator submits `carc/mp_chunked/mp_chunked.sbatch` only after a reviewer reports blocking count 0. This directory does not submit. It does not contain `REVIEW.md`.

`carc/mp/PROTOCOL.md` is the procedure for init, the worker argv, the shared `--parallel-tmpdir`, the FASTA refusal, the DMND database, and the body. This file states the block size, the chunk gate, and the three distances. The driver copies the argument lists. It does not import `halo/contract.py`. It does not edit `carc/shard/compare.py`. It does not recompile DIAMOND.

`python3 -I carc/mp_chunked/driver.py --self-check` reads no query FASTA, no reference FASTA, and does not call DIAMOND. It checks \(c(0.1)=3\), \(c(0.05)=5\), \(c(0.025)=9\) for \(L = 209017843\); a reference-chunk count of 1 at \(b = 0.1\) does not start workers; theta_nr keeps the three-zero prediction; theta_def does not predict run-to-run.

## Block size

\(L = 209017843\). \(c(b) = \lceil L / (b \times 10^9) \rceil\).

| \(P\) | \(b\) | letters \(b \times 10^9\) | \(c(b)\) |
|---:|---:|---:|---:|
| 2 | 0.1 | 100000000 | 3 |
| 4 | 0.05 | 50000000 | 5 |
| 8 | 0.025 | 25000000 | 9 |

These pairs put at least \(P\) chunks in the ceiling: 3 with \(P = 2\), 5 with \(P = 4\), 9 with \(P = 8\). The gate requires equality with \(c(b)\). A count that is at least \(P\), and is not \(c(b)\), stops the job. The driver does not change \(b\) to force a match.

\(c(b)\) is the registered ceiling. The driver does not build a second partition from the FASTA. The count that must match is the count DIAMOND wrote.

## Pins

Binary, reference, workloads, and hashes are the pins in `carc/mp/PROTOCOL.md`.

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`. Pinned counts: \(n = 575748\), \(L = 209017843\). The driver checks the md5. It does not recompute \(n\) or \(L\).

| Workload | Path | md5 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |

`n_query` is the number of FASTA records in that file, counted as lines whose first byte is `>`. It is the denominator `compare.phi` requires. A zero count stops the job before any search.

The source commit of the pinned binary is `6dc57174369ba131d35a21db9735a48ac01e6610`. The job uses that binary. It does not compile DIAMOND.

## Commands

`theta_nr` is the copied `THETA_NR` list. Out_single keeps `-b 2.0`.

```json
["--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0", "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore", "--no-ranking"]
```

`theta_def` is the copied list. Out_single has no `-b`.

```json
["--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore"]
```

Out_multi and Out_mp use that same command with the cell \(b\). For `theta_nr` the driver replaces the value after `-b`. For `theta_def` the driver inserts `-b` and the cell value immediately before `--threads`. `--threads 2` stays on every `blastp`, including Out_single, Out_multi, init, and every worker.

`makedb` runs once, before any `blastp`, and does not carry `-b`.

```json
["$BIN", "makedb", "--in", "/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz", "--db", "$DB", "--threads", "2"]
```

Every `blastp` uses the DMND prefix from that `makedb`. A FASTA database is refused. The reference path is `--in` on `makedb` and is not `--db` on `blastp`.

Out_single and Out_multi are one `blastp`. They have no `--multiprocessing`, no `--mp-init`, and no `--parallel-tmpdir`.

```json
["$BIN", "blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "<command flags>"]
```

Out_mp follows `carc/mp/PROTOCOL.md`. Init is one process and is not one of the \(P\) workers.

```json
["$BIN", "blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "<command flags>", "--multiprocessing", "--mp-init", "--parallel-tmpdir", "$PAR"]
```

The \(P\) workers start together after the chunk gate, with one shared `--parallel-tmpdir` and no `--mp-init`:

```json
["$BIN", "blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "<command flags>", "--multiprocessing", "--parallel-tmpdir", "$PAR"]
```

The worker argv has no `--mp-recover` and no `--mp-query-chunk`. `--tmpdir` is omitted. The driver passes `$PAR` and does not append a job id. Diamond creates that directory. Each multiprocessing run has a fresh run directory and a fresh `$PAR`.

## Chunk gate

Init is not a search. The driver runs init, then reads the reference-chunk count, then decides whether to start workers.

The files are the `align_todo_NNNNNN` names selected by `carc/mp/driver.py` `align_todo`: a six-digit suffix. The count is the nonempty line count of each such file, the value that driver stored as `reference_chunk_lines[].lines`. It is not the number of `align_todo_` files. Those files are query chunks. Job `14380066` had one query chunk and `lines = 1`.

Every selected file must have the same line count, and that count must equal \(c(b)\), and no other name beginning with `align_todo` may be present. The driver then starts the \(P\) workers. If the count does not equal \(c(b)\), the driver writes the observed count and \(c(b)\), does not start the workers, does not start a later cell, and does not change \(b\).

Init nonzero does not start workers. The driver writes the observed count and \(c(b)\) and stops before any later cell.

## Cells and distances

Order is `theta_nr` then `theta_def`, inside each command `W1` then `TE`, and inside each workload \(P\) of 2, then 4, then 8, with \(b\) of 0.1, then 0.05, then 0.025.

Out_single does not depend on \(P\). The driver runs it once for each command and workload. Every \(P\) of that pair uses that body. Out_multi depends on \(b\), so it runs once per cell. Out_mp runs twice per cell, after the gate.

The three distances use `carc/shard/compare.py` `multiset_delta`. Left is the first output named below. `missing` counts lines only in the left body.

- \(d(\mathrm{Out\_mp}, \mathrm{Out\_single})\): multiprocessing run 1 against Out_single
- \(d(\mathrm{Out\_mp}, \mathrm{Out\_multi})\): multiprocessing run 1 against Out_multi
- \(d(\mathrm{Out\_mp\ run\ 1}, \mathrm{Out\_mp\ run\ 2})\)

The reported fields on each comparison are `missing`, `extra`, `value_changed`, `reorder_only`, `d`, and `phi`. `nu` and `ordered_equal` are stored beside them. `phi` uses `n_query`.

A nonzero run-to-run \(d\) stays on that comparison. It is not copied onto the distance against single or the distance against multi. The driver does not attach a coupling class to it.

`carc/mp_chunked/PREDICTION.md` holds the registered lines. The driver reads that file before `makedb` and exits 2 if any line is absent. Under theta_nr the three distances are 0. Under theta_def the distance against single may be greater than 0, and the distance against multi is 0. The theta_def run-to-run distance is recorded and is not predicted.

A failed prediction is a finding. The driver does not edit the command and does not rerun the cell. Later cells still run. A chunk-count mismatch stops before any later cell.

The multiprocessing body is the byte concatenation of `$OUT_000000`, `$OUT_000001`, and so on, in ascending query-chunk index, with no bytes inserted. The master `$OUT` file is not the body. The stock body, for Out_single and for Out_multi, is the bytes of that run's `--out` file. A missing body sets `compared` false. The driver does not substitute an empty body and does not call the prediction a failure when a body is missing.

## Exit

Exit 2 is a refusal before the grid, a `makedb` that does not produce the DMND file, init nonzero, or a chunk count that is not \(c(b)\). The chunk-count result contains `observed_reference_chunks` and `c_b`. Exit 0 means every cell was recorded, including a nonzero DIAMOND status and including a failed prediction. Exit 1 is a driver exception, with `outcome` `DRIVER_ERROR` when the output directory was accepted.

## Wall time

`wall_s` is the driver's monotonic duration of one invocation. For Out_single and Out_multi it is that `blastp`. For Out_mp it starts before init and stops after every worker has exited, or at the gate when the workers do not start. Each process record has its own `wall_s`. The driver subtracts the two timestamps of one invocation to form that duration. It does not divide one duration by another, and it does not print a speedup. Diamond's own `Total time` line stays in the process log and is not copied into the result.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`. The job does not request the node exclusively.

`P = 8` workers, each with `--threads 2`, is 16 threads. `cpus-per-task` is 16. Memory is `128G`. Time is `08:00:00`.

The inventory, when every gate passes, is one `makedb`, 4 Out_single searches, 12 Out_multi searches, and 24 Out_mp rounds. Each round is one init and \(P\) workers. `08:00:00` is the registered bound for that inventory. `wall_s` remains a duration.

Output is `/scratch1/jjt_373/halo-carc/exploratory/mp-chunked-${SLURM_JOB_ID}/`. The submitter sets `HALO_MP_CHUNKED` to an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`.

## Comparator

The driver imports `carc/shard/compare.py` and does not edit it. At the time this protocol was written, its SHA-256 was `290023dbc046c5ace03a724b26bc9b4bea72674e652a27ff0ee4c5bf347a6206`. The result records the hash observed when the job starts.

## Boundaries

The result has no speedup field. `--threads 2` is unchanged across \(P\). The pilot does not call `halo.update`. A distance on these workloads is not O1. The measurement is not S3.
