# Multiprocessing pilot

This pilot measures DIAMOND 2.2.5 `--multiprocessing` against one single-block `blastp` of the same command and the same workload. The registration parent will be `24d7858459338cd67475be91c34058f4cdc62b9e` (`24d7858`) on branch `p2-pilots`. The coordinator submits `carc/mp/mp.sbatch` only after a reviewer reports blocking count 0. This directory does not submit. `carc/mp/REVIEW.md` belongs to that reviewer.

S4 is the prior-art record (`research/partition/S4_PRIOR_ART.md`, commit `b6b07a8`, source commit `6dc5717`). This protocol does not restate it. The measurement is the comparator output of the pinned binary.

The source tree for the procedure is `pilots/pilot1_halo/inputs/diamond-src` at `6dc57174369ba131d35a21db9735a48ac01e6610`. The job uses the pinned binary of that commit. It does not compile DIAMOND.

## Binary and inputs

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`. Pinned counts for this file: \(n = 575748\), \(L = 209017843\). The driver checks the md5. It does not recompute \(n\) or \(L\).

| Workload | Path | md5 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |

`n_query` is the number of FASTA records in that file, counted as lines whose first byte is `>`. It is the denominator `compare.phi` requires. A zero count stops the job before any search.

## Argument lists

The lists are copied from `halo/contract.py`. The driver does not import that module and does not edit it.

`theta_nr` is `THETA_NR` (`THETA` plus `--no-ranking`), lines 13–18:

```json
["--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0", "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore", "--no-ranking"]
```

`theta_def` is `--threads 2` plus the `THETA` `--outfmt` arguments only. It has no `--min-score`, `-k`, `--motif-masking`, `-b`, `--comp-based-stats`, or `--no-ranking`:

```json
["--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore"]
```

The twelve field names are twelve arguments. `--threads 2` stays on every `blastp`, at every `P`. A different thread count would confound the comparison with the multiprocessing path.

`$BIN` is the pinned binary. `$DB` is the `makedb --db` prefix. `$QUERY` is the workload. `$OUT` is the `--out` path. `$PAR` is that run's `--parallel-tmpdir`.

`makedb`, once, before any `blastp`. Both commands and both workloads search this database. `makedb` uses `--threads 2`, the same width as the searches, so the job's widest launch remains the `P = 8` cell. `config.cpp` lines 718–720 reject `-b` on `makedb`, so this command does not carry `-b`.

```json
["$BIN", "makedb", "--in", "/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz", "--db", "$DB", "--threads", "2"]
```

Single-block stock. One `blastp`. No `--multiprocessing`, no `--mp-init`, no `--parallel-tmpdir`.

```json
["$BIN", "blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "<command flags>"]
```

Init, one process. It is not one of the `P` workers. The flags are the command flags plus the two flags the source requires together (`double_indexed.cpp` line 667 is `multiprocessing && mp_init`).

```json
["$BIN", "blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "<command flags>", "--multiprocessing", "--mp-init", "--parallel-tmpdir", "$PAR"]
```

Worker, `P` processes, identical argv, started together after init has exited:

```json
["$BIN", "blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "<command flags>", "--multiprocessing", "--parallel-tmpdir", "$PAR"]
```

The worker argv has no `--mp-init`, no `--mp-recover`, and no `--mp-query-chunk`. `--tmpdir` is omitted on every `blastp`. An empty `--tmpdir` becomes the directory of `--out` (`config.cpp` lines 861–862). Workers share `--out`, so they share that directory. Temporary names come from `mkstemp`.

For `theta_nr`, `-b 2.0` is in the command, and \(L < 2 \times 10^9\), so the stock search forms one reference block. For `theta_def`, `-b` is omitted. `chunk_size` stays 0 until `double_indexed.cpp` lines 818–821 set it to 2.0, because the sensitivity is not very-sensitive. The multiprocessing side uses that same command. It does not add `-b`, and it does not pass a smaller block size.

## Database file type

`double_indexed.cpp` lines 872–873 throw when `--multiprocessing` is used with a FASTA database. `BlastDB::create_partition_balanced` throws `OperationNotSupported` (`blastdb.cpp` lines 331–333). The implemented partition is `DatabaseFile::create_partition_balanced` (`dmnd.cpp` lines 421–425), which calls `create_partition(max_letters)` with `max_letters = (size_t)(chunk_size * 1e9)` (`double_indexed.cpp` line 639). A DMND file also carries `FormatFlags::LENGTH_LOOKUP` (`dmnd.cpp` line 139), which is the flag `load_seqs` uses when a worker passes a chunk (`sequence_file.cpp` lines 361–373).

The stock search uses the same DMND prefix. A FASTA stock against a DMND multiprocessing run would change the database path as well as the parallel path.

## Init, then workers

`P` in `{2, 4, 8}` is the number of worker processes. There are twelve cells: `{theta_nr, theta_def}` × `{W1, TE}` × `{2, 4, 8}`.

For each multiprocessing run the driver does the following, and then waits.

1. Create the run directory. Diamond creates `$PAR` (`config.cpp` line 926). `system.cpp` lines 288–289 ignore `EEXIST`. The commented `SLURM_JOBID` subdirectory at `config.cpp` lines 922–925 is not compiled into the run. The driver passes `$PAR` itself and does not append a job id.
2. Run the init argv. `Parallelizer::init` and `create_partition_balanced` run for this process (`double_indexed.cpp` lines 637–639). The init branch then counts query blocks and writes one `align_todo_NNNNNN` file per query chunk (`double_indexed.cpp` lines 667–693). Line 695 returns. Init does not search.
3. Read the `align_todo_` files whose suffix is six digits. The line count of each file is the reference-chunk count `save_partition` wrote (`dmnd.cpp` lines 470–479). `create_partition` reverses the chunk vector before that write (`dmnd.cpp` line 460). The driver does not reverse it again and does not build its own partition.
4. Start `P` worker processes with the worker argv and the same `$PAR`. `FileStack::pop` returns a zero size on an empty stack (`filestack.cpp` lines 205–247), and the worker loop treats that as false (`double_indexed.cpp` line 375). The workers are started together. Starting the next worker after the previous one has exited would let the first process empty the stack before the others see it.
5. Wait until all `P` processes have exited.

The source contains no `mpi.h` and no `MPI_Init`. `Parallelizer` coordinates processes with files and `fcntl` locks (`filestack.cpp` lines 102–129). The driver does not call `mpirun` or `srun`. The help string "distributed-memory" is the flag description at `config.cpp` line 444. It is not an MPI call.

Each worker also executes lines 637–639, so each worker builds the in-memory partition with the same `chunk_size` as init. The same command flags are what keep those partitions on the same rule.

`file_exists("stop")` at `double_indexed.cpp` line 375 is a path relative to the process working directory. The working directory is the run directory. The driver does not create a file named `stop`.

A worker that pops a reference chunk sets `blocked_processing` (`double_indexed.cpp` line 384). The join condition includes `config.multiprocessing` (line 514), so one reference chunk still goes through the temporary-file join. The stock loop sets `blocked_processing` from `!db->eof()` (line 441). With this \(L\) and block size 2.0, the partition condition at `dmnd.cpp` line 449 fires once, at the end of the file, and the partition has one reference chunk. `P` is still the number of processes. The driver does not change `-b` to produce `P` chunks.

## Body

The join writes `append_label(output_file + "_", query_block)` (`double_indexed.cpp` line 543), a six-digit index. For `--out` `$OUT` the file is `$OUT_000000`, then `$OUT_000001`, and so on, one file per query chunk init recorded.

The multiprocessing body is the byte concatenation of those files in ascending index order. The driver inserts no bytes between them and does not sort lines. The master `$OUT` file is not the body. Every worker opens it (`double_indexed.cpp` line 700), and the tabular header on that path is off when `--header` is omitted (`blast_tab_format.cpp` lines 631–632). The header write on the chunk file is commented out (`double_indexed.cpp` lines 545–547).

The stock body is the bytes of that run's `--out` file.

`compare.phi` groups lines by `qseqid` and compares those lines in order. The denominator is `n_query`, the record count of the query file. A reorder that moves whole queries, and leaves each query's own lines unchanged, has `reorder_only` true and a `phi` numerator of 0. That is `compare.py` lines 173–204.

## Cells and repeats

Order is `theta_nr` then `theta_def`, and inside each command `W1` then `TE`, and inside each workload `P` of 2, then 4, then 8.

For each command and workload the stock `blastp` runs twice. `stock_vs_stock` is `compare.multiset_delta(stock_run1, stock_run2)` and `compare.phi(stock_run1, stock_run2, n_query)`. Stock run 1 is the reference body for every `P` of that command and workload. Stock run 2 is the determinism check. A later cell does not replace the reference. A nonzero `d` on `stock_vs_stock` is `DETERMINISM_FAILURE`. It is not coupling class C4.

Each cell runs the init-and-workers procedure twice, in a fresh run directory and a fresh `$PAR`. `versus_stock` compares multiprocessing run 1 with stock run 1. `versus_stock_run2` compares multiprocessing run 2 with the same stock run 1. `run_to_run` is `compare.multiset_delta(mp_run1, mp_run2)` and `compare.phi(mp_run1, mp_run2, n_query)`.

The reported fields are `missing`, `extra`, `value_changed`, `reorder_only`, `d`, and `phi`. `nu` and `ordered_equal` are the rest of that comparator and are stored beside them. `missing` counts lines only in the left body. Left is stock run 1 for a stock comparison, and multiprocessing run 1 for `run_to_run`. `phi` is the float from `compare.phi`. `phi_numerator` and `phi_denominator` are the other two keys of that dict.

A nonzero `d` on `run_to_run` is coupling class C4. The result records `"coupling_class": "C4"` on that object only. That is a finding. The driver does not retry the run, does not drop the cell, and does not change a flag. A zero `d` leaves `coupling_class` null. A nonzero `d` against stock is the cell measurement. It is not relabeled, and it is not C4.

If init returns nonzero, the workers are not started. If a query-chunk file is missing, or init wrote no `align_todo_` file, `compared` is false and the comparator is not called. The return codes and the file list stay in the result. The driver does not substitute an empty body.

Exit 2 is a refusal before the grid: shared checkout, usage, a pin mismatch, a query with no records, or a `makedb` that does not produce the DMND file. Exit 0 means every cell was recorded, including a nonzero diamond status, including C4, and including `DETERMINISM_FAILURE`. Exit 1 is a driver exception, with `outcome` `DRIVER_ERROR` when the output directory was accepted.

## Wall time

`wall_s` is the driver's monotonic duration of one invocation. For stock it is that `blastp`. For a multiprocessing run it starts before init and stops after every worker has exited. Each process record has its own `wall_s`. These are descriptive fields. The driver subtracts the two timestamps of one invocation to form that duration. It does not divide one duration by another, it does not print a speedup, and it does not compare speeds. Diamond's own `Total time` line stays in the process log and is not copied into the result.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`. The job does not request the node exclusively.

`P = 8` workers, each with `--threads 2`, is 16 threads. `cpus-per-task` is 16. `load_threads` defaults to 16 and is then capped by `--threads` (`sequence_file.cpp` line 105, `hit_buffer.cpp` line 223), so the job does not launch a second pool of 16.

Memory is `128G`. The node has 256 GB. Eight processes do not share an address space. Each opens the DMND database, and the process that pops the reference chunk loads that chunk. Single-search jobs for this database requested 16 GB. `128G` is that envelope for each of the eight processes while they overlap at startup. The other half of the node stays outside the request.

Time is `04:00:00`. A single-block stock search of these workloads was about 2 minutes. The grid is 8 stock searches, 24 multiprocessing rounds, and one `makedb`. One reference chunk means each multiprocessing round still contains one search of about that length, plus init. That is about 90 minutes. Four hours is the margin on a shared node, including a partition that emits more than one chunk. The bound is not 24 hours.

Output is `/scratch1/jjt_373/halo-carc/exploratory/mp-${SLURM_JOB_ID}/`. The submitter sets `HALO_MP` to an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`.

## Comparator

The assignment named `carc/bench/compare.py`. That file is not in this tree. The module that defines `multiset_delta`, `phi`, and `ordered_equal` is `carc/shard/compare.py`. The driver imports it and does not edit it. At the time this protocol was written, its SHA-256 was `290023dbc046c5ace03a724b26bc9b4bea72674e652a27ff0ee4c5bf347a6206`. The result records the hash observed when the job starts.

`d`, `missing`, `extra`, `value_changed`, `reorder_only`, and `nu` are `compare.multiset_delta`. `phi` is `compare.phi`. The identity `d = missing + extra + 2 * value_changed` is the check inside `multiset_delta` (`compare.py` lines 147–148).

## Source lines that fix the procedure

A first reading of `config.cpp` lines 444–446 and `double_indexed.cpp` lines 637–639 is: turn on `--multiprocessing`, call init, and let workers run. These lines decide the rest.

| Line | What the driver does because of it |
|---|---|
| `double_indexed.cpp:872-873` | FASTA is refused. The searches use one DMND from `makedb`. |
| `blastdb.cpp:331-333` | A BLAST database cannot build the partition. The file is a DMND. |
| `dmnd.cpp:421-425`, `428-455`; `double_indexed.cpp:639` | The only chunk rule is `create_partition(chunk_size * 1e9)`. |
| `dmnd.cpp:449` with \(L = 209017843\) | The partition condition yields one reference chunk. `P` stays the process count. |
| `dmnd.cpp:460` | The source reverses the chunk list. The driver does not. |
| `double_indexed.cpp:667-695` | `--mp-init` writes the work stacks and returns. The `P` workers are a second launch. |
| `double_indexed.cpp:637-639` | Init and every worker both call `create_partition_balanced`. |
| `filestack.cpp:205-247`, `double_indexed.cpp:375` | An empty pop does not wait. The `P` workers start together. |
| `double_indexed.cpp:543` | The body is `$OUT_` plus the six-digit query index, concatenated in order. |
| `config.cpp:922-925` | The job-id subdirectory is commented out. The driver passes `$PAR` and does not append a job id. Diamond creates that directory. |
| no `MPI_Init` in the tree | Workers are ordinary processes. |
| `double_indexed.cpp:818-821` | Omitted `-b` becomes 2.0. `theta_def` does not gain an `-b` argument. |
| `double_indexed.cpp:384`, `514`, `441` | Multiprocessing joins even for one chunk. Stock uses the eof test. |
| `sequence_file.cpp:105`, `hit_buffer.cpp:223` | I/O pools are capped by `--threads 2`. The CPU request is 16. |

## Boundaries

`wall_s` is a duration. The result has no speedup field. `--threads 2` is unchanged across `P`. The chunk rule is the source's `create_partition_balanced`. The pilot does not call `halo.update`. Development queries do not close O1.
