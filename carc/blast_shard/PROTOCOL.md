# BLAST+ sharding pilot

This registration is a development-data pilot of sharded `blastp` under the restricted BLAST+ 2.14.1 command. It is not O1. It is not a speed claim. An ordered-equal body on these workloads does not discharge O1, O8, or the undischarged global-dependency part of O6.

The parent is `24d7858459338cd67475be91c34058f4cdc62b9e` on branch `p2-pilots`. The coordinator submits `carc/blast_shard/blast.sbatch` only after the reviewer reports a blocking count of 0. This registration does not submit the job.

`carc/blast_shard/REVIEW.md` is not part of this registration.

## Label

\(K^{\mathrm{blast}}=\mathrm{RESTRICTED}(\theta^{\mathrm{blast}}_{\mathrm{safe}})\). The safe command, from `research/phase2/BLAST_CONTRACT.md` and `research/phase2/REVIEW_TOOLS.md`, is

```text
blastp -dbsize L -max_target_seqs M
```

with \(M \ge |E|\). The alias the database is opened through carries `STATS_NSEQ` equal to \(n(E)\) and `MIN_SEQ_LENGTH` equal to the minimum sequence length of \(E\).

For Swiss-Prot 2026_03, \(n = 575748\) and \(L = 209017843\). Every safe `blastp`, on the full reference and on every subset, passes `-dbsize 209017843` and `-max_target_seqs 575748`. Every safe alias, including every subset alias, contains the line `STATS_NSEQ 575748`.

`MIN_SEQ_LENGTH` is the minimum sequence length of the full reference \(E\), not the minimum of the subset. The driver computes that integer from the reference FASTA after the md5 check. The self-check fixture uses length 7. The Swiss-Prot run does not. The computed integer is written into every safe alias: the single-database alias, every safe shard alias, every safe replay alias, and the multi-volume alias. The unpinned control's alias is `DBLIST` only.

The opened label does not cover `-num_threads` greater than 1, a query batch larger than one, or `-comp_based_stats` other than the default `2`. The driver passes `-num_threads 1`. It does not pass `-comp_based_stats`. The default string is already `2` (`cmdline_flags.cpp:144`), and `2` selects `eCompositionMatrixAdjust` (`blast_args.cpp:849–850`). The advanced protein options handle sets the same mode (`blast_advprot_options.cpp:57`). The driver does not pass `-searchsp` (`cmdline_flags.cpp:111`). A stored search space returns before `-dbsize` is applied (`blast_args.cpp:2525–2527`). `-dbsize` is `kArgDbSize` (`cmdline_flags.cpp:53`) and calls `SetDbLength` (`blast_args.cpp:2530–2531`).

There is no DIAMOND 256 MiB letter fence. The driver does not import `carc/shard/execute.py` and does not fall forward. Requested \(g\) is the \(g\) that is run.

## Alias keys

Source tree: `/tmp/haloT/ncbi-blast-2.14.1+-src`. Protein alias files are `<name>.pal`. A line whose first non-space character is `#` is a comment (`alias_files.txt:17`; `seqdbalias.cpp:406–408`). A key is the leading non-space token, then spaces or tabs, then the value (`seqdbalias.cpp:411–427`; `alias_files.txt:20–21`). Each key is written once (`alias_files.txt:27`).

| Key | Written | Reader |
|---|---|---|
| `DBLIST` | yes, on every alias | `seqdbalias.cpp:114`; required, `alias_files.txt:116–127` |
| `STATS_NSEQ` | `575748` on every safe alias | `seqdbalias.cpp:1244`; the walker adds the alias integer and does not add volume OID counts (`seqdbalias.cpp:1255–1258`). If the key is present, `WalkNodes` returns without reading volumes (`seqdbalias.cpp:1576–1581`) |
| `MIN_SEQ_LENGTH` | minimum length of full \(E\), on every safe alias. The unpinned control omits it | `seqdbalias.cpp:1113`. `AddString` keeps the minimum (`seqdbalias.cpp:1139–1145`). Present key returns before volumes (`seqdbalias.cpp:1576–1581`) |
| `STATS_TOTLEN` | not written | `seqdbalias.cpp:1345` |
| `NSEQ`, `LENGTH` | not written | `seqdbalias.cpp:1177`, `seqdbalias.cpp:1278` |

`alias_files.txt:279–287` describes `STATS_NSEQ` as a total of sequence lengths, and `alias_files.txt:289–297` describes `STATS_TOTLEN` as a sequence count. Those two sentences are swapped relative to the walkers. The driver follows the walkers. `MIN_SEQ_LENGTH` is not listed in `alias_files.txt`. The reader accepts it.

`DBLIST` names are the volume basenames in ascending numeric suffix order. `alias_files.txt:120` says that order is not significant. The reader appends volumes in list order (`seqdbalias.cpp:753–870`). The alias is `<stem>.pal` in the volume directory. `s_SeqDB_DBExists` tests the `.pal` before the `.pin` (`seqdbcommon.cpp:248–260`). A `DBLIST` entry whose basename equals the alias basename is the volume of that name (`seqdbalias.cpp:771–796`).

`makeblastdb` is `-in <fasta> -dbtype prot -out <stem> -max_file_sz <cap>`. `-parse_seqids` is not passed (`makeblastdb.cpp:244`). The single-volume cap is `3GB`, the source default (`makeblastdb.cpp:299–300`). The multi-volume control uses `100MB`. `100MB` is below \(L\) bytes, so one sequence volume cannot hold \(E\). A single-volume build that returns a volume count other than 1, or a multi-volume build that returns fewer than 2 volumes, stops as execution. That stop is not a scientific \(d\).

The driver does not pass `-num_threads` to `makeblastdb`. `makeblastdb.cpp` has no thread argument. Shard databases are built one at a time. The eight CPUs are the allocation. `-num_threads 1` on `blastp` stays 1.

## Kept output

The default format is pairwise (`format_flags.cpp:37`). The default tabular field list is `qaccver saccver ...` (`format_flags.cpp:38–40`). The kept body is one `-outfmt` argument:

```text
6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore
```

`qseqid` is printed by `tabular.cpp:199–201`. A local id is printed as its content, without an `lcl|` prefix (`showdefline.cpp:173–176`). A database built without `-parse_seqids` stores `gnl|BL_ORD_ID`, and the printer replaces that with the first title token (`showdefline.cpp:217–234`). The record id is that first whitespace-delimited token. `-parse_deflines` defaults to false (`cmdline_flags.cpp:121–122`).

`Out` is the `blastp` file of the first safe single-database run. A kept body is the concatenation, in group order, of the replay lines whose query id is in the group and whose subject id is in \(U_G\), each line terminated by `\n`. An empty group adds nothing. `compare.ordered_equal` is the byte test. `compare.lines_of`, `compare.multiset_delta`, `compare.phi`, `compare.miss_spur`, and `compare.cell_outcome` are the other predicates. Those functions live in `carc/shard/compare.py`. There is no `carc/bench/compare.py` in this tree. The driver imports `carc.shard.compare` and does not edit it.

A `blastp` file that is not exactly `compare.lines_of` rejoined with `\n` stops as execution. That is a format failure, not an EXACT result.

## Query batch and one-run

`GetQueryBatchSize` for `eBlastp` returns 10000 letters when `BATCH_SIZE` is unset (`blast_input_aux.cpp:126–128`). The environment variable overrides that return (`blast_input_aux.cpp:85–89`). The batch is whole sequences whose combined length exceeds the letter budget (`blast_input.hpp:332–336`; `blast_input.cpp:140–170`). The first sequence is always taken. `BATCH_SIZE=1` therefore admits one sequence and then stops. `blastp_app.cpp:155` passes that size to `CBlastInput`. The loop at `blastp_app.cpp:195–224` runs one batch and prints it before reading the next, in file order.

Every `blastp` subprocess sets `BATCH_SIZE=1` and unsets `ADAPTIVE_CBS` (`blast_hits.c:47`), `OLD_FSC` (`blast_stat.c:922`), and `BLAST_MT_QUERY_BATCH_SIZE` (`blast_app_util.cpp:980`). With `-num_threads 1`, `blastp_app.cpp:97–101` does not take the split-by-queries path.

Discovery is one `blastp` process per shard. The query file is the workload, and the letter batch is one sequence. Replay is one `blastp` process per group. The query file is that group, in index order, and the letter batch is one sequence. The process prints the one-query bodies in file order. The driver does not sort lines and does not merge separate processes by e-value. There is no query-side halo.

## Reference, workloads, and cuts

\(E\) is `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`, md5 `bc9d398533e6df582b563c6c03093bd0`. After that check the driver requires \(n = 575748\) and \(L = 209017843\), with \(L\) the sum of sequence lengths and no separators. A mismatch is `invalid_input`. No search starts.

| Name | Path | md5 | SHA-256 | Bytes |
|---|---|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` | `b8b053fac41849b65542804de4d1ae45396211498300c42e01d9140a11ef8643` | |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` | `93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8` | 114470 |

Both are development data. A missing file or a digest mismatch is `invalid_input`.

Natural boundaries are copied from `carc/shard/cuts.json`. The driver reads that file and does not compute a new partition. The registered indices are:

| \(k\) | Boundaries |
|---|---|
| 2 | 266811 |
| 4 | 130897, 266811, 431110 |
| 8 | 65382, 130897, 201251, 266811, 330723, 431110, 493577 |

The file's `ranges` must be the partitions of those indices on \([0, n)\). A disagreement is `invalid_input`. Targeted cuts are not read.

\(g\) comes from `carc.shard.split.group_ranges`. Groups are contiguous, cover \([0, n_q)\), sizes differ by at most one, and earlier groups are the larger ones. \(g = 1\) is one group of all queries.

## Subject halo

The letter rule is `fast_update.halo(records, keep, 16, 32)`. The driver imports that function and does not edit `engineering/fast_update.py`. The walk takes indices outside the seed: backward while the accumulated `(length + 1)` is still short of 16, and forward while it is still short of 32 (`engineering/fast_update.py:75–84`).

Discovery's subset is the shard range union that halo, written in increasing reference index. Replay's subset is \(U_G\) union `halo(E, U_G)`, in increasing reference index. \(U_q\) is the set of reference indices printed as subjects of that query across the shard searches. \(U_G\) is the union of \(U_q\) over the group. The subset alias still carries `STATS_NSEQ 575748` and the full-\(E\) `MIN_SEQ_LENGTH`. The `blastp` line still passes `-dbsize 209017843` and `-max_target_seqs 575748`.

The H_E-empty control uses the same pipeline with the discovery subject halo and the replay subject halo both empty. The discovery subset is the shard range alone. The replay subset is \(U_G\) alone. The replay query file is the group \(G\). This pilot does not add a query halo.

A kept replay line has its query in the group and its subject in \(U_G\). \(\tau\) counts kept lines whose subject is not in that query's own \(U_q\). \(\tau\) is recorded. \(\tau\) does not stop a cell.

## EXACT

\(\mathrm{EXACT}^{\mathrm{blast}}_{k,g,W}\) holds when the ordered bytes of the concatenated kept output equal the bytes of `Out`. The grid is \(k \in \{2, 4, 8\}\), \(g \in \{1, 4\}\), and workloads TE and W1, natural cuts only: 12 cells.

\(d\) is `compare.multiset_delta`. It is the size of the multiset symmetric difference of full lines. Ordered equality is a separate predicate. A reorder has \(d = 0\) and fails EXACT.

An EXACT failure whose row evidence matches a named mechanism is recorded and the next cell starts. An EXACT failure that matches none of them writes `stop_reason` and does not start another cell. The names, and the evidence required for each, are:

| Name | Evidence required |
|---|---|
| `C0 neighbor` | \(d > 0\), and every subject in the symmetric difference resolves to an index in the letter-radius of a natural cut for that \(k\). For each registered boundary \(b\), the radius is one call `halo(E, {b-1, b})`. That call excludes both cut records. On a grid cell, this name also requires that the H_E-empty cell for the same workload and the same \(k\) already recorded `C0 neighbor` |
| `unpinned` | the unpinned cell, and \(d > 0\). The cell does not separate `-dbsize`, `STATS_NSEQ`, `STATS_TOTLEN`, and `MIN_SEQ_LENGTH` |
| `default max_target_seqs heap cut` | the default-heap cell, and \(d > 0\) and \(\nu \ge 1\) |
| `multi-volume ordinal order` | the multi-volume cell, and \(d = 0\) and `reorder_only` |

A grid cell is not named `unpinned`, `default max_target_seqs heap cut`, or `multi-volume ordinal order`. Those pins are present on the grid, and the shard cap is one volume. A reorder on the grid, or a \(d > 0\) whose subjects are not all in the letter-radius, is `unexplained`.

A printed id that is neither the record id nor `lcl|` plus the record id stops with `id_unresolved`. A nonzero `makeblastdb` or `blastp` status stops with `execution`.

## Controls

The controls use TE and W1. They are registered here, before any run. A failed expectation is written into the result. The command is not edited and the cell is not rerun. The cell order below is the order of the job. A stop does not start the next cell.

1. **Determinism.** Two runs of the safe single-database stock, TE then W1. The safe alias and `-dbsize 209017843`, `-max_target_seqs 575748`, `-num_threads 1`, `BATCH_SIZE=1`. \(d = 0\) and ordered byte equality are both required. A nonzero \(d\) stops with `determinism`. An ordered difference with \(d = 0\) also stops with `determinism`, because there is then no single `Out`. The first run is `Out`.

2. **H_E empty.** Natural \(k \in \{2, 4, 8\}\), \(g = 1\), TE then W1 within each \(k\). The safe pins stay. Both subject halos are empty.

   Registered prediction: If BLAST has no neighbor coupling (class C0), the H_E-empty control has d = 0.

   \(d = 0\) and ordered equality means the prediction holds. \(d > 0\) with every differing subject in the letter-radius is a finding named `C0 neighbor`, and the job continues. Any other EXACT failure stops with `unexplained`.

3. **Unpinned.** Natural \(k = 4\), \(g = 1\), TE then W1. The subject halo stays. The alias is `DBLIST` only: it omits `STATS_NSEQ`, `STATS_TOTLEN`, and `MIN_SEQ_LENGTH`. `blastp` omits `-dbsize` and still passes `-max_target_seqs 575748` and `-num_threads 1`. The comparison stock is the pinned `Out`. The expectation is \(d > 0\) on each workload. \(d > 0\) is named `unpinned`. Ordered equality records `expectation_failed` on that cell and continues. \(d = 0\) with an ordered difference stops with `unexplained`.

4. **Default `-max_target_seqs`.** The single-volume stock and its safe alias, TE then W1. `-dbsize` stays. `-max_target_seqs` is omitted. The protein default hit list is 500 (`blast_prot_options.cpp:136`; `blast_options.h:160`). The formatter reads that value (`blast_args.cpp:2838–2839`) and, for a format above 4, leaves it when the flag is absent (`blast_args.cpp:2904–2922`). The expectation is \(d > 0\) and \(\nu \ge 1\) on some query. A cell with that evidence is named `default max_target_seqs heap cut`. If both workloads are ordered-equal to `Out`, the result records `default_max_target_seqs_expectation_failed`. That finding does not stop the job. An ordered difference with \(d = 0\) stops with `unexplained`.

5. **Multi-volume stock.** TE then W1. One multi-volume database of the full reference and the single-volume stock. Both use the safe alias keys, the same full-\(E\) `MIN_SEQ_LENGTH`, `-dbsize 209017843`, and `-max_target_seqs 575748`. The cell reports \(d\). Ordered equality is \(d = 0\). \(d = 0\) and `reorder_only` is named `multi-volume ordinal order`. \(d > 0\) stops with `unexplained`. With \(M = |E|\) the heaps are unfilled, so an ordinal tie-break is not evidence for a dropped row.

6. **Grid.** \(k = 2, 4, 8\). For each \(k\), \(g = 1\) then \(g = 4\). For each pair, TE then W1. Discovery is shared across the two values of \(g\). Halo on, safe pins, one `blastp` per group. EXACT is the byte test against `Out`. `miss` and `spur` are `compare.miss_spur` of `Out` against the discovery bodies. `phi` uses \(n_q\) as the denominator.

## Resources

`blast.sbatch` requests one node, 8 CPUs, 64 GB, and 48 hours, non-exclusive, on account `biyik_1165`, partition `main`, constraint `epyc-7513`. It loads `python/3.11.9` and `blast-plus/2.14.1`. It aborts when the checkout realpath is `/scratch1/jjt_373/halo-carc/checkout`. Output is `/scratch1/jjt_373/halo-carc/exploratory/blast-shard-${SLURM_JOB_ID}/`.

The 48 hours is a planning bound for the wall clock, not a measurement and not a comparison. The job's search inventory, counting a shard pass of all \(k\) volumes as one full-database pass of the query file, is about 21 full passes per workload. TE has 300 queries and W1 has 1000, so the two workloads weigh about 27 passes of the W1 file. A full Swiss-Prot `blastp` of 1000 queries at `-num_threads 1` is hours, not minutes. Forty-eight hours is that inventory at under two hours per 1000-query pass, plus one-at-a-time `makeblastdb`. A pass that is several times slower than that does not fit. The driver writes `result.json` after every cell and fsyncs it. A wall-clock kill leaves `outcome` `in_progress`. That is not an EXACT result. The stdout lines name the cell, EXACT, \(d\), and the mechanism. They do not print a timing ratio.

The result object carries `label` `BLAST_SHARD`, `development_data` true, `exact_is_not_O1` true, `speed_claim` false, the parent, \(n\), \(L\), the computed `min_seq_length`, the registered boundaries, the C0 prediction sentence, `cells`, `outcome`, and `stop_reason`.

Exit 0 is a completed grid or a registered scientific stop (`determinism` or `unexplained`) with `result.json` written. Exit 1 is `execution` or `id_unresolved`. Exit 2 is `invalid_input`, before any search.

`python3 -I carc/blast_shard/driver.py --self-check` checks the alias keys, the copied boundaries, `group_ranges`, the halo import, and the mechanism classifier. It does not run BLAST and it is not a cell. The sbatch command does not pass `--self-check`.
