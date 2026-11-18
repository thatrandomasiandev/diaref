# Grouped Halo replay

Question for a first experiment: if the primary queries are split into a fixed number of groups, and each group is searched with the halos the current replay already builds, do the published bytes and the tripwire stay the same, and does any split reduce replay build plus search plus merge.

This design does not answer that question. It specifies the partition, the sets, and the comparison. It does not predict a smaller wall.

The replay block this applies to is the one in `halo/ri_update.py`, transcribed from `halo/update.py`. Both call `fast_update.halo` and `fast_update.write_fasta`. P3 timed the indexed path. Discovery, candidate assembly, the index, and publication stay as they are.

## What `replay_batch` does

`tare/pipeline/acts/replay_batch.py` plans batches and merges tabular bodies. It names no search tool. The tests in `tare/pipeline/tests/test_replay_batch.py` lock the planner and the merge. The cost addendum in `tare/pipeline/docs/EXACT_REPLAY_PROTOCOL.md` is the same planner in prose.

A record with an empty candidate set is omitted. Among the rest, each candidate id is counted once per record that contains it. The record's rarest candidate is the id with the lowest count, and the id string breaks a tie. Records are sorted by that count, then by that id, then by input position. The planner cuts that order into contiguous chunks of one size. Each chunk is written back in input order.

The size is the minimum of a closed form on a grid: powers of two up to the record count, then a step through the neighborhood of that minimum. Ties keep the smaller size. The form, in pair-scan units, is

```
T = α·k + π·Σ_b |U_b| + Σ_b |B_b|·|U_b|
```

`U_b` is the union of the candidate sets in batch `b`. `α` and `π` are caller data. The protocol's HMMER baseline put `π` at 84 and `α` at 2000. The same addendum says exactness does not depend on those two numbers. The grid minimum is only inside this family of equal chunks, not over every partition.

`merge_bodies` takes the header from the first text and the tail from the last text. It groups non-header body lines by a whitespace column, emits those groups in the caller's record order, and keeps the order of lines inside a record. A line whose column is missing or unknown is appended after the known records. A header-only text does not erase a body from another text.

The protocol then searched each chunk against the union of its own candidates, in release order, and merged the bodies in input order. On the HMMER runs that shipped, the normalizer was HMMER's `-Z`, set to the full reference entry count.

DIAMOND was refused on that path because of neighbor coupling. The measured sample (`GCF_023657995.1`, seed `20261017`) is SAFE-REFUSE: the file-order neighbor pad hit, stock had 37,211 rows, the replay had 37,208, and the replay was not written. The pad is the predecessor and the successor of each candidate, searched with the candidates, under a `--dbsize` pin. That refusal stands for TARE. It is not a Halo result.

## What Halo's replay does now

Both maintained updates set `B, A = 16, 32` and pass that pair to every halo call. The two axes are the two files, not two different radii. The query walk and the reference walk each use before-radius 16 and after-radius 32.

`halo(entries, keep, before, after)` walks the original list. From each kept index it steps toward the start while the accumulated `len(sequence) + 1` is still below 16, and toward the end while that sum is still below 32. The record that crosses the radius is included. The `+1` is the separator. The walk also stops at the end of the list. The returned set excludes the kept indexes. The caller unions them back. The walk is not repeated on a compacted FASTA.

After the cache and discovery hits have been assembled, the current replay is one group:

- `U` is every subject that appears in any non-empty `C_q`.
- The reference FASTA is `U` union the reference halo of `U`, written in increasing original index by `write_fasta` (`>{header}\n{sequence}\n`).
- The query FASTA is the queries that have a non-empty `C_q`, union the query halo of those queries, written the same way.
- `makedb` uses `--threads 8`.
- `blastp` uses `θ`, which includes `--threads 2`, plus `--dbsize` equal to the letter count of the whole new release.
- The filter keeps a row only when the query is primary and the subject is in `U`.
- The tripwire counts the kept rows whose subject is not in that query's `C_q`. A non-zero count refuses publication. The kept rows, including any tripwire rows, are the body that refusal sees. Context rows are already gone and do not count.

P3's three minimal indexed runs, job 14328870, put the replay search at 4.611 s, 4.628 s, and 4.640 s. The replay builds on those runs were 0.325 s, 0.320 s, and 0.356 s. The result text splits the replay FASTA as 92,582 entries, of which 75,284 are candidate subjects and 17,298 are the halo. Those two parts add to 92,582. Most of that FASTA is candidate subjects. The same result records 869 queries with candidates, 107,092 candidate pairs, and tripwire 0. The node was shared. None of these numbers is a grouped-replay measurement.

P3 does not print the query-halo size. On the same W1 sizes (replay 92,582, `U` 75,284, 869 queries), P0 records query halo 123.

The one frontier qualification run did not reduce the complete wall. On that run the frontier indexed update took 17.035 s and the full indexed update took 16.457 s. Grouping was not part of the run.

## Sets for one primary group

Let `A` be the queries with non-empty `C_q`, in original query-file order. A partition of `A` assigns each of those queries to one group `G`. `C_q` is not split.

For each `G`:

```
U_G = union over q in G of C_q
D_G = U_G ∪ H_E(U_G)
Q_G = G ∪ H_Q(G)
```

`H_E` is `halo` on the original new-release list with `(before, after) = (16, 32)`. `H_Q` is `halo` on the original query list with the same radii. Both are index sets. `U_G` is the set of subject ids in the union, mapped back to new-release indexes through the same id-to-index map the current replay uses. `D_G` and `Q_G` are written in increasing original index.

A query outside `A` stays out of every `G`. It can still appear in `H_Q(G)` and be searched as context. A subject can lie in more than one `U_G` when queries that share it are placed in different groups. The partition forbids the opposite mistake: part of one `C_q` in one group and the rest in another.

`k = 1` is the partition with one group, `G = A`. Then `U_G`, `D_G`, and `Q_G` are the sets the current replay writes. That arm is the fallback, and it has to reproduce the current replay bytes.

## Partition that the first experiment runs

The experiment's `k` is an input in `{1, 2, 4, 8}`. It is not chosen by `_best_chunk_size`.

The order of `A` is the order `plan_batches` sorts by, and nothing else:

1. Count each subject once for each query in `A` whose `C_q` contains it.
2. A query's rarest subject is the member of `C_q` with the smallest count. The subject id, compared as a string the way that function compares ids, breaks a tie.
3. Sort queries by that count, then by that subject id, then by original index.

Cut the sorted list into `k` contiguous slices. Slice `i` is the half-open range of ranks

```
[(i · n) // k,  ((i + 1) · n) // k)
```

where `n = |A|`. Sizes differ by at most one. An empty slice is not searched. On the P3 count `n = 869` every slice for these four `k` is non-empty: 869; then 434 and 435; then 217, 217, 217, 218; then 108, 109, 108, 109, 109, 108, 109, 109. Those sizes are arithmetic on 869. A later run with a different `n` uses the same formula.

Inside a slice, membership is what matters for the sets. The FASTA order is original index order, which is the re-sort `plan_batches` already does inside a chunk.

This is a deterministic rule. It uses no seed and no move loop. It equalizes the number of primary queries, not the letter count of `D_G`.

`plan_batches` itself is the wrong call. It picks the chunk size by minimizing `T`, and a constant chunk size does not always yield a requested `k` (six records and a chunk of two produce three chunks, not four). The reusable piece is the sort key above, not the grid.

A planner that minimized Halo's build and search is unspecified. The missing facts are the ones that planner would need and that these files do not contain: the overlap among the 869 sets beyond the aggregate 107,092 pairs and 75,284 subjects, and the letter cost of `H_E` and `H_Q` after one more query is added. `T` does not price either halo. The protocol's `α` and `π` are HMMER pair scans. No DIAMOND coefficients for a marginal-cost assignment were measured in the files read for this design. Until those facts exist, the experiment runs the slices above and does not fit a surrogate.

## Search, filter, tripwire, merge

Discovery is unchanged and runs once. It still searches every original query against the discovery halo. The candidate map is the current one: stable cache subjects plus discovery subjects. Every `k` replays that same map.

Groups run one after another. `θ` stays as it is, including `--threads 2`. Each `makedb` uses `--threads 8`. Nothing in this design adds threads, processes, or concurrent groups.

Each non-empty group:

1. Build `U_G`, `D_G`, and `Q_G` from the original lists.
2. Write the two FASTA files in original index order with `write_fasta`.
3. Run the existing precondition check on the letter counts of those two files.
4. `makedb --threads 8`.
5. `blastp` with `θ`, `--threads 2` included, and `--dbsize` equal to the full new-release letter count. The pin is the same integer on every group. It is not the letter count of `D_G`, and it is not HMMER `-Z`.
6. Run the existing log check on that search.

For `k = 1` the paths are the current ones: `P_q.faa`, `P_rep.faa`, `P_rep`, `P_rep.m8`, and the current tmpdir. For `k > 1` each group gets its own FASTA, database, output, and tmpdir so a later group does not reuse an earlier group's temp files.

Context-only rows are removed before the tripwire. A row is context-only when its query is not in `G`, or its subject is not in `U_G`. Query-halo rows go, including a primary query of another group that was pulled in by `H_Q`. Reference-halo rows go.

The tripwire then counts the remaining rows whose subject is not in that query's `C_q`. Those rows are not deleted to make the count zero. They stay in the body the current refusal already inspects. The update refuses when the total count is not zero, as it does now.

At `k = 1`, `U_G` is `U`, so this filter and this count are the current ones. At `k > 1`, a subject outside `U_G` is context for that group even if some query in another group has it in `C_q`. A hit to that subject is removed and does not increment the tripwire. A hit to a subject that is in `U_G` but not in this query's `C_q` does increment it. If that distinction changes the count or the published bytes, that `k` fails the comparison below.

Merge, for `k > 1`: take the rows that survived the context filter, group them by query id, and emit the groups in increasing original query index. Inside one query the row order is the order of that group's m8. The merge does not sort by score or e-value. A primary query id in two group outputs is a broken partition and refuses. For `k = 1` there is no second ordering pass: the filtered list stays in the tool's order, which is how the current replay writes it.

The body that reaches the existing provisional write is that merged list. This design does not change publication, the completion marker, or the index.

## What is reused, and what stays out

Reused:

- The batching idea: queries that have candidates are partitioned, each part is searched as its own database, and the bodies come back in primary-query order. Halo's database for a part is `D_G` and its query file is `Q_G`. TARE's batch database was the bare candidate union.
- The sort key inside `plan_batches`: rarest candidate by frequency, then id, then input position; empty candidate sets omitted; each slice restored to input order before it is used as a set.
- The grouping rule inside `merge_bodies`: lines for one record stay in the order they appeared, and records are emitted in a caller-supplied order. For Halo that record column is `qseqid`, and the order is original query index.

Stays out:

- HMMER `-Z` and the entry-count pin. Halo's replay pin is the `--dbsize` already on the `blastp` argv.
- `_best_chunk_size`, `batch_cost`, and the pair-scan form `T`. They select a `k` and they price `|U_b|` without either halo.
- The neighbor pad that refused TARE's DIAMOND sample. Halo already searches `H_Q` and `H_E` and then removes context rows. That is a different contract. It is not evidence that a smaller group database preserves rows.
- `merge_bodies` as a function call on raw output. Its unknown-line bucket would append context rows, and its header and tail logic is for comment-delimited tables. Halo's replay m8 has no such header.
- Any extra CPU. Threads stay 2 on `blastp` and 8 on `makedb`. Groups are sequential.

Open assumptions stay open. In particular, dependence of a row on records outside the declared window is still the open locality question. Including the halo does not close it. Byte identity is the gate.

## Costs the experiment has to record

For each `k`, time these separately. The groups are sequential, so the walls add.

- Each `blastp` start, and the sum. The current replay pays one start. P3's three search walls were 4.611–4.640 s for that one start. A second start is a cost even when the database is smaller. TARE's `α` is not the conversion used here.
- Each `makedb`, and the sum. P3's three replay builds were 0.320–0.356 s for the 92,582-entry FASTA. `k` builds replace that one build. Smaller inputs do not by themselves make the sum smaller.
- Duplicated sequences. Report `|D_G|` and `|Q_G|` per group, the sum of those sizes, how many reference indexes fall in more than one `U_G`, how many fall in more than one reference halo, and how many query indexes fall in more than one query halo. Shared candidates are duplicated as database sequences, not only halo sequences. The single-search halo is 17,298 of 92,582 reference entries, so the halo is the smaller part of today's file, but the same halo index can be rebuilt once per group that touches it.
- Planning. On this rule that is one frequency count, one sort of the primary queries, and the slices. Record the wall. There is no iterative assignment.
- Filtering each group output, and the merge.

`S(k)` is the sum of the replay `makedb` walls, the replay `blastp` walls, and the merge wall. Filter time is reported beside `S(k)`. Discovery is outside `S(k)`; it runs once, ungrouped. Planning is outside `S(k)` and is reported next to it. A comparison that drops a larger filter or planning wall is not a smaller replay.

## First experiment, and what rejects grouping

Run `k = 1, 2, 4, 8` on one candidate map from the current discovery and cache assembly. Same binary, same `θ`, same full-release `--dbsize`, same radii, same threads. No other `k`.

`k = 1` has to match the current single replay byte for byte: `P_q.faa`, `P_rep.faa`, the raw replay m8, the filtered body, and the tripwire integer. If it does not, stop. The other values of `k` are not interpreted against an old file.

For `k` in `{2, 4, 8}`, compare the merged filtered body and the tripwire integer to the `k = 1` body and tripwire. The per-group FASTA files and raw m8 files are expected to differ from the single-search files.

Grouping is rejected when any of these is true:

- `k = 1` has the smallest `S`, or `S` ties it. The fallback is `k = 1`.
- No `k` in `{2, 4, 8}` reduces `S` enough to matter. The ungrouped replay search already moved between 4.611 s and 4.640 s across P3's three minimal runs, and the ungrouped replay build moved between 0.320 s and 0.356 s, on a shared node. A reduction inside that movement is not a reduction that matters on the evidence already in hand. Those three runs are not a variance estimate.
- Any `k`, including `k = 1`, changes the output bytes or the tripwire.

No result from this design is a claim that grouping is faster, and none is a factor-of-three claim.

The next action is to implement this partition and these four replays, and to apply the rejection rules to the measured bytes, tripwire, and `S(k)`. No job starts with this document.
