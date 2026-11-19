# S1 Q2 and Q3, from DIAMOND 2.2.5 source

B2. Source tree `pilots/pilot1_halo/inputs/diamond-src`, commit `6dc57174369ba131d35a21db9735a48ac01e6610`. Line numbers are that tree. No binary was built or run. `carc/batch/SOURCE_TRACE.md` was read as a map and was not used in place of the source.

θ_nr in `halo/contract.py` is `--min-score 40`, `-k 0`, `--motif-masking 0`, `-b 2.0`, `--comp-based-stats 1`, `--threads 2`, the twelve-column `--outfmt 6`, plus `--no-ranking`. The questions name motif masking 0, comp-based-stats 1, `-b 2.0`, and `--no-ranking`. Defaults that θ_nr does not set and that the key uses: `--max-hsps` is 1 (`src/basic/config.cpp:298`), `--top` is unset, `--matrix` is BLOSUM62 (`src/basic/config.cpp:260`), gap open/extend stay −1 and become the matrix defaults 11 and 1 (`src/stats/matrices/blosum62.h:26`, `src/stats/score_matrix.cpp:52–53`), `--cbs-matrix-scale` is 1 (`src/basic/config.cpp:602`). The namespace-scope `Config config` (`src/basic/config.cpp:95`) zero-initializes bare bool flags, so `--freq-masking` and `--symmetrize-evalue` are off unless passed.

## Q2. Per-query sort key

### The key that is printed

One reference block, which is the path when the first load reaches EOF (`src/run/double_indexed.cpp:439–441`). `-b 2.0` makes the block capacity `chunk_size * 1e9` letters (`src/basic/config.h:447–448`). Output walks the `Match` vector in order (`src/align/output.cpp:56–93`). That vector was sorted by `culling` (`src/align/extend.cpp:351`, `src/align/culling.cpp:199–201`). With `--top` unset the comparator is `Match::cmp_evalue` (`src/align/extend.h:70–75`):

```
κ(r) = (e(r), −s(r), p(r))
```

lexicographic, ascending. The three components, and nothing after them:

| Component | Source | Meaning |
|---|---|---|
| `e(r)` | `filter_evalue`, ascending | internal double E-value of the kept HSP |
| `s(r)` | `filter_score`, descending | integer raw score of that same HSP |
| `p(r)` | `target_block_id`, ascending | index of the target in the loaded block |

`e` and `s` are taken after the HSP list is sorted and cut to one HSP (`src/align/gapped_score.cpp:95–104`). The HSP order is `Hsp::operator<` (`src/basic/match.h:199–201`): higher `score`, then smaller `d_begin`, then smaller `query_source_range.begin_`. With the default `--max-hsps 1` that selection keeps one HSP, and the output has one row per target. Those diagonal fields are how the row’s `(e, s)` is chosen. They are not a further key among targets.

`target_block_id` is the push index in the block (`src/data/block/block.cpp:73–81`). `load_twopass` pushes `database_id` in increasing file order (`src/data/sequence_file.cpp:229–243`). So `p` is the position of the target inside that block, in file-oid order. The comparator does not read a block number and does not read the oid. Distinct loaded targets have distinct indices, so the three-component key is total on them. `std::sort` is unstable, and that instability has no distinct pair left to reorder.

There is no fourth tie-break.

### The key the join prints, when the database does not fit in one block

`blocked_processing` is set when the database is not at EOF after the first reference block (`src/run/double_indexed.cpp:439–441`). The join then runs (`src/run/double_indexed.cpp:514`). `JoinRecord::cmp_evalue` is a max-heap comparator (`src/output/join_blocks.cpp:128–141`, used at `:177` and `:190`). The record that comes out first is:

1. a continuation of the subject currently being emitted (`same_subject_`: same block and same `target_dict_id`, `:147` and `:193`), which under `--max-hsps 1` does not arise between distinct subjects;
2. otherwise the smaller `info_.evalue`;
3. otherwise the larger `info_.score`;
4. otherwise the smaller `info_.target_oid` (`db_precedence`, `:138–141`).

`target_oid` is the file oid (`src/output/join_blocks.cpp:149`). It is one integer, not a separate block number plus a position. Because `database_id` increases through the file, oid order is block order and then position in the block. The stored double and the stored score are reprinted (`src/output/join_blocks.cpp:249–267`). The join does not recompute them.

For a database that fits in one `-b 2.0` block, the printed order is κ, and the last component is the block-local index. For a database that does not, the printed order is the join key, and the last component is the global oid.

### What a partitioned run can recover

The twelve θ columns print `evalue` with `%.2e` (`src/util/text_buffer.h:238–244`, called from `src/output/blast_tab_format.cpp:281–282`). That is three significant digits. The internal comparison uses the double. A side run that adds the `score` column prints `Hsp.score` (`src/output/blast_tab_format.cpp:295–296`), which is `filter_score`. `sseqid` identifies the target, and the database order gives its file position.

Those fields determine

```
κ'(r) = (−s(r), position(r))
```

They do not determine `e(r)`.

### κ versus κ′

For a fixed query and a pinned `--dbsize`, κ(r) < κ(r′) is not equivalent to κ′(r) < κ′(r′).

The primary component is `ScoreMatrix::evalue` (`src/stats/score_matrix.cpp:218–223`). `--symmetrize-evalue` is off, so

```
E = area(S / scale, qlen, tlen) · K · exp(−λ · S / scale) · db_letters / tlen
```

`db_letters` is `--dbsize` when that option is set, once, not per block (`src/run/double_indexed.cpp:926`). `scale` is `--cbs-matrix-scale`, default 1, and the matrix is built with that scale (`src/basic/config.cpp:839`). Under comp-based-stats 1 the DP score passed into `evalue` is multiplied by that same scale only when the target has no adjusted matrix (`src/dp/swipe/banded_swipe.h:338–341`). Mode 1 does not adjust the matrix: `CBS::matrix_adjust(HAUSER)` is false (`src/stats/cbs.h:124–128`, `HAUSER = 1` at `:194`), and `adjust_matrix` returns `eDontAdjustMatrix` before it looks at the target (`src/stats/cbs.cpp:94–96`). `Hsp.score` is the unscaled lane score (`src/dp/swipe/banded_swipe.h:50`). With scale 1, the integer in κ and in the `score` column is the integer `evalue` receives.

`area` is not proportional to target length. `AlignmentEvaluer::evalue` multiplies `area(score, seqlen1, seqlen2)` by `K exp(−λ score)` (`src/lib/alp/sls_alignment_evaluer.hpp:136–161`). `area` passes the subject length as `m_` and the query length as `n_` (`src/lib/alp/sls_alignment_evaluer.cpp:1010–1015`). The subject term is `m_li_y = m_ − (a_I · S + b_I)` (`src/lib/alp/sls_pvalues.cpp:425–429`), and the area adds a `c_y` term that does not carry `m_` (`:497–507`). Dividing by `tlen` leaves both.

For the default BLOSUM62 gaps (11, 1), the loaded row is `src/stats/matrices/blosum62.h:37`: alpha = 1.9, sigma = 43.6362. `alp_params` places alpha in `d_a2` (`src/stats/score_matrix.cpp:44–47`), and `a_I = d_a2` (`src/lib/alp/sls_alignment_evaluer.cpp:678–679`). sigma is `d_sigma` (`:685`). Both are nonzero. At equal raw score, `E` still depends on subject length. κ orders those two rows by `E`, then by position. κ′ orders them by position only. The comparisons disagree when the smaller `E` belongs to the later position.

The counterexample mechanism is target-length in the E-value.

Comp-based-stats is not the mechanism. Mode 1 is Hauser on the query (`src/align/extend.cpp:86–88`) and does not build a per-target matrix, so it does not give each target its own λ or K.

Rounding is not the mechanism of the κ/κ′ disagreement. κ compares the double `evalue` produced above, not the printed text. Rounding is why the printed `evalue` column cannot be substituted for that double.

No runtime pair is claimed.

## Q3. Per-block structures under θ_nr, beyond the 16/32 window

Each item is either traced in this tree or left untraced. The 16/32 residue window itself is O1 and is not decided here.

### Seed frequency and other masking

| Structure | Status | Where |
|---|---|---|
| `--freq-masking` / `FrequentSeeds::build` | Traced, inactive. The flag is off under θ_nr. The build runs only when the flag is set, and it counts seeds in the current reference block’s hit lists. | `src/search/stage0.cpp:168–170`, `src/data/frequent_seeds.h:31` |
| `FREQUENCY_MASKING` in `Shape::set_seed` | Traced, inactive in this tree. The block is compiled only under that macro, and the tree does not define the macro. The quantity inside it is a sum of background frequencies of the seed’s own letters, not an occurrence count. | `src/basic/shape.h:72–91` |
| Low-complexity seed mask (`mask_seeds`) | Traced. The predicate is the entropy of the query seed (`seed_is_complex`). It does not read another target. | `src/search/seed_complexity.cpp:37–50`, `:78–110`, called from `src/search/stage0.cpp:173` |
| Motif masking | Traced, inactive. `--motif-masking 0` returns `MaskingAlgo::NONE`. | `src/search/setup.cpp:538–543` |
| Tantan, selected by comp-based-stats 1 | Traced as per sequence. Mode 1 selects `MaskingMode::TANTAN` (`src/stats/cbs.h:177–181`). The search sets query and target masking to tantan (`src/run/config.cpp:128–140`) and, on the double-indexed path, masks each sequence with that sequence’s pointer and length (`src/masking/masking.cpp:241–243`, `src/run/double_indexed.cpp:126–128`). `lazy_masking` is false for double-indexed (`src/run/double_indexed.cpp:316`). Whether `tantan::mask` stays inside the length it is given is not traced; that is the window question. | as cited |
| Hauser bias | Traced. It is built from the query sequence alone. | `src/align/extend.cpp:86–88` |

### Per-block thresholds

| Structure | Status | Where |
|---|---|---|
| Ranking chunk size | Traced, inactive under `--no-ranking`. The function returns the whole target count before it uses the block’s letter count. | `src/align/extend.cpp:116–118` |
| Gapped-filter cutoffs | Traced. `CutoffTable2D` is filled from `evalue_norm`, which uses a fixed factor `1e9 / subject_len` and does not use `db_letters`. The tables are built from the configured e-value constants. The comparison uses the pair’s own query and target lengths. | `src/util/scores/cutoff_table.h:57–79`, `src/stats/score_matrix.cpp:226–228`, `src/run/double_indexed.cpp:317–321`, `src/align/gapped_filter.cpp:43–60` |
| Report cutoff and the E-value’s database size | Traced. `report_cutoff` uses the lane score and the double E-value (`src/dp/swipe/banded_swipe.h:338–343`, `src/stats/score_matrix.cpp:238–242`). `db_letters` is set once from `--dbsize` when that is nonzero, otherwise from the whole database, not from the current block (`src/run/double_indexed.cpp:926`). | as cited |
| Seed-index chunks, seed-histogram partitions, and the seed-hit buffer | Untraced as result-changing. The reference histogram is built per block (`src/run/double_indexed.cpp:171–175`). The hit buffer flushes (`src/search/hit_buffer.h:180–186`). This note does not follow those paths to a drop or to a change in which seeds are kept. | as cited |

### SIMD batching

Traced composition, from the source, not from the batch note:

- A task’s bin is its own band, ungapped score, DP size, and matrix width (`src/dp/swipe/swipe_wrapper.cpp:75–102`). Width is 0 when there is no adjusted matrix, which is the mode-1 case.
- A round for a bin is that bin’s tasks plus tasks that overflowed from the previous precision (`src/dp/swipe/swipe_wrapper.cpp:446–465`).
- Banded rounds are `std::sort`ed by `(band / band_bin, cols / col_bin, left row)` with `band_bin = 24` and `col_bin = 400` (`src/dp/swipe/swipe_wrapper.cpp:323–324`, `src/dp/dp.h:105–111`, `src/basic/config.cpp:576–577`). The tie on that key is not a total order.
- The sorted range is cut into `CHANNELS`: int8 = 32, int16 = 16, int32 = 1 (`src/dp/swipe/swipe_wrapper.cpp:140–146`, `src/dp/score_vector_int8.h:403`, `src/dp/score_vector_int16.h:540`, `src/dp/score_vector.h:43`).
- Inside a call, the band is the maximum over the lanes present, and the start row is the minimum of `d_end − 1` (`src/dp/swipe/banded_swipe.h:202–219`). Companion tasks change that geometry.
- `STRICT_BAND` adds a per-lane mask from `RangePartition` (`src/dp/swipe/banded_swipe.h:277–297`).

Untraced: whether a lane’s masked DP equals the DP of that target run alone. Overflow changes which tasks share a later round (`src/dp/swipe/swipe_wrapper.cpp:450–465`); any effect of that on the HSP depends on the same untraced lane claim. This note does not upgrade that claim.

### Join path

Traced.

- With one reference block, `blocked_processing` stays false and `join_blocks` is not called (`src/run/double_indexed.cpp:439–441`, `:514`).
- With more than one reference block, the join orders targets by the key in Q2. It groups HSPs of one subject and then reprints the stored intermediate record. It does not rerun DP.
- `-k 0` sets `max_target_seqs` to `INT64_MAX` (`src/output/output_format.cpp:241–244`). `GlobalCulling::cull` keeps a target while `n_ < max_target_seqs_` (`src/output/target_culling.h:83–84`), so the join does not drop targets by count under `-k 0`.

A separate process per shard does not enter this join. Each shard that fits in one block prints with κ, whose last component is the shard-local index.

## Kill

Q2’s comparison fails on the unmodified binary. The printed columns plus a `score` column determine κ′, and κ is not κ′, because the internal E-value retains a subject-length residual. The sentence that this makes exact multi-shard assembly impossible is withdrawn. The resolution is in `research/partition/S1_S4_REVIEW.md`: a merger that recomputes the double from the raw score, both lengths, and a pinned `--dbsize` is not ruled out, and it is not shown to match the binary. No runtime result is claimed.

O1 stays open. The undischarged global-dependency part of O6 stays open. This note does not close either. In particular it does not discharge automatic `--algo` selection, which reads `db->letters()` (`src/run/double_indexed.cpp:878`, then `:283–291`) and does not read `--dbsize`, and it does not discharge the untraced seed-index and hit-buffer capacity item above.

## One-run replay

The rule under test: for every query \(q\), the rows of \(q\) in the final output come from exactly one replay. Reference shards discover pair identities. The final rows come from query-group replays, and each replay is a single reference block. No binary was built or run. The Q2 section above is unchanged. The E-value formula and the κ/κ′ comparison are not re-derived here.

### κ on the twelve-column path

One reference block leaves `blocked_processing` false (`src/run/double_indexed.cpp:439–441`). `align_worker` then calls `generate_output` (`src/align/align.cpp:184`). That function walks the `Match` vector and, inside each match, the HSP list (`src/align/output.cpp:56–93`). It does not sort. The vector’s order is the sort at the end of `extend` (`src/align/extend.cpp:351`), `culling` on matches (`src/align/culling.cpp:199–201`). `--top` is unset, so the comparator is `Match::cmp_evalue` (`src/align/extend.h:70–75`):

```
κ(r) = (e(r), −s(r), p(r))
```

lexicographic, ascending.

| Component | Field | Order | Where it is written |
|---|---|---|---|
| `e(r)` | `filter_evalue` | ascending | `hsp.front().evalue` after `Match::inner_culling` (`src/align/culling.cpp:79–85`) |
| `s(r)` | `filter_score` | descending | `hsp.front().score`, same assignment |
| `p(r)` | `target_block_id` | ascending | push index in the loaded block (`src/data/block/block.cpp:75`) |

`e` is the double `ScoreMatrix::evalue` computed in the second swipe and stored on that HSP (`src/dp/swipe/banded_swipe.h:339–343`). The call is `evalue(score, qlen, true_target_len)` with `score` multiplied by `cbs_matrix_scale` when the target has no adjusted matrix (`:339–341`). The definition is `src/stats/score_matrix.cpp:218–223`. The traceback copies that double onto `Hsp.evalue` and sets `Hsp.score` from the same lane score, with the same scale factor on the stats traceback (`src/dp/swipe/banded_swipe.h:93–96`). `bit_score` is computed beside them (`:97`) and is not a component of κ. The twelve-column printer writes `r.evalue()` (`src/output/blast_tab_format.cpp:282`). The sort has already used the double.

The swipe loop emits one HSP per target (`src/dp/swipe/banded_swipe.h:336–344`). `add_hit` splices that HSP onto the match (`src/align/gapped_final.cpp:140–142`). `inner_culling` returns before `hsps.sort()` when the list length is at most one (`src/align/culling.cpp:39–41`), then still copies the front HSP into `filter_evalue` and `filter_score`. `Hsp::operator<` (`src/basic/match.h:199–201`) is that sort: higher `score`, then smaller `d_begin`, then smaller `query_source_range.begin_`. `std::list::sort` is stable, so a tie on those three fields would keep the list order, and `--max-hsps 1` (`src/basic/config.cpp:298`) would then keep the front HSP (`src/align/culling.cpp:43–44`). This emission does not give the sort a second HSP. `recompute_alt_hsps` returns immediately when `max_hsps == 1` (`src/align/alt_hsp.cpp:126–127`). `Hsp::cmp_evalue` (`src/basic/match.h:204–206`) has no caller.

`load_hits` sorts the query’s hits with `Hit::CmpSubject` before it groups them (`src/align/load_hits.h:45`, `src/search/hit.h:113–118`). The subject is the primary key, so one target is one contiguous group and is pushed once. Distinct targets in the block receive distinct `target_block_id` values. κ is a total order on those matches. `std::sort` is unstable, and that instability has no equivalent pair left. `CmpSubject`’s remaining fields, query and `seed_offset_`, regroup seed hits. They are not components of κ. `--add-self-aln` is off under θ_nr (`src/basic/config.cpp:630`, `src/align/extend.cpp:170–171`), so `self_match` does not insert another row with a repeated index.

There is no fourth between-target component. The comparator does not read a reference-block number, an oid, or `bit_score`.

### (a) Cross-run rows

No cross-run row merge remains on this path. The rows of one query are one `TextBuffer`, produced by one `extend` against the one loaded reference block, already ordered by κ.

The reorder queue is `ReorderQueue` (`src/util/data_structures/reorder_queue.h:25`). `align_queries` constructs it with `OutputWriter` and the first query index of the current seed-hit bin (`src/align/align.cpp:245–246`). `align_worker` pushes `(h->query, buf)` (`src/align/align.cpp:192`). A query with no hits pushes `nullptr` (`src/align/align.cpp:174–176`, `src/align/align.cpp:97–110`). `push` writes the buffer immediately when its index is `next_`, and otherwise stores it in `backlog_` (`src/util/data_structures/reorder_queue.h:51–63`). `flush` writes that buffer and every following buffered index (`:67–94`). A null buffer is skipped (`:82–83`). `OutputWriter` appends the buffer bytes to the run’s file (`src/output/output.h:103–109`).

θ_nr’s tabular format sets `query_separator` to `'\0'` (`src/output/blast_tab_format.cpp:644`). The writer inserts a separator only when that byte is not `'\0'` (`src/output/output.h:104–107`), so nothing is written between query buffers. `--header` is absent, so `header_format` returns `Header::NONE` (`src/output/blast_tab_format.cpp:631–632`) and `print_header` writes no header (`:804–822`). `report_unaligned()` is false for this format: the option stays −1 and the twelve columns do not set `DEFAULT_REPORT_UNALIGNED` (`src/output/output_format.h:140–141`, `src/output/blast_tab_format.cpp:643–688`). An empty query adds no line. The file of one queue is the concatenation of the non-empty per-query buffers in query-index order.

Default sensitivity uses 16 query bins. θ_nr does not pass `--bin`, and `--threads 2` gives `max(round(2/8), 16) = 16` (`src/search/setup.cpp:127`, `:563–566`). `SequenceSet::partition` cuts the loaded query block into contiguous index intervals (`src/data/sequence_set.cpp:57–74`). `HitBuffer::load` takes one bin: `end` starts at `bins_processed_ + 1`, so the condition `end - bins_processed_ == 0` is false and the loop that would add another bin does not run (`src/search/hit_buffer.cpp:186–203`). The next iteration of `align_queries` builds a new queue for the next interval and appends to the same file (`src/align/align.cpp:219–262`). The intervals increase. Inside one run, that append is still query order. It is concatenation of per-query buffers. It does not interleave rows of one query.

The source does not show concatenation of separate replay runs. The queue is a map from a query index in this process to a buffer pointer. It does not open another run’s output. `join_blocks` is the within-process merge of reference-block intermediate files, and `run_query_chunk` enters it when `blocked_processing` is set (`src/run/double_indexed.cpp:514`). One reference block leaves that flag false and does not join. A second process does not enter this queue.

If several group replays must become one file, that splice is outside this source. Under the rule it is concatenation, by query order, of intact per-query buffers, each buffer coming from the one replay that owns that query. The queue’s index is `h->query` in the query file of that replay, not an index in a parent file.

### (b) Group size

Let \(L\) be the letter count of \(U_G \cup\) the reference halo of \(U_G\). That union is the reference of the group’s replay. `check_preconditions` accepts it only when both of these hold (`halo/contract.py:68–79`):

- single-block fence: \(0 < L \le 2\,000\,000\,000\), with `BLOCK_LETTERS = 2_000_000_000` (`halo/contract.py:20`, `:73–74`);
- 256 MiB fence: \(L < 256 \times (1 \ll 20) = 268\,435\,456\), because `db_letters >= QUERY_INDEXED_MIN_DB` is refused (`halo/contract.py:21`, `:77–79`).

The 256 MiB fence is the one that cuts. Every \(L\) it accepts also satisfies the single-block upper bound. The source of the single-block test is `load_seqs`, which keeps reading while `letters < max_letters` (`src/data/sequence_file.cpp:222–224`). `max_letters` is `block_size()`, `chunk_size * 1e9` (`src/basic/config.h:447–448`). After the first reference load, `blocked_processing` is set when the database is not at EOF (`src/run/double_indexed.cpp:439–441`). The source of the 256 MiB test is `MIN_QUERY_INDEXED_DB_SIZE = 256 * MEGABYTES` (`src/run/double_indexed.cpp:65`, `src/util/io/file.h:32`). The selector compares `db->letters()` when that optional is set, otherwise the file’s disk size (`src/run/double_indexed.cpp:878`, `:283–286`). It does not read `--dbsize`.

The same function also requires \(0 < Q < 2\,000\,000\,000\) for the query-letter argument (`halo/contract.py:75–76`). \(Q\) is the letter count of the replay’s query file. It is not \(L\).

### (c) Does unresolved \(K_{Q2}\) still block?

No. The unresolved pair is that κ is not \((-\mathrm{raw\_score}, \mathrm{position})\), and that a double recomputed from the raw score, both lengths, and a pinned `--dbsize` is not shown to equal the binary’s double. That pair blocks a merger which reorders rows. This rule does not reorder the rows of \(q\). They are the lines one replay wrote after `Match::cmp_evalue`, and the reorder queue concatenates those lines with the lines of other queries. The printed `evalue` text and the absent block index are not read again. The recomputed double is not consulted.

The pair still blocks a thesis that rebuilds κ from the twelve columns, or from a recomputed double. This note does not run that comparison. O1 stays open. The undischarged global-dependency part of O6 stays open. No shard run is started.

### Recommended labels

The coordinator assigns these. They are not a shard result.

- \(K_{Q2}\) merge = **KILL**. A cross-run row merge does not remain. The one-block path prints each query from one `extend`, and `ReorderQueue` concatenates those buffers inside that process. The source does not show the queue concatenating separate runs. This label does not say that a recomputed double mismatches the binary. That comparison is not the operation.
- \(K_{Q2}\) one-run = **PASS**. On one reference block, the rows of \(q\) are one buffer ordered by κ = `(e, −s, p)`, and the queue emits buffers in query-index order. The unresolved double does not enter. This pass does not say that the replay’s bytes equal an unpartitioned stock run.

O1 stays open. The undischarged global-dependency part of O6 stays open.
