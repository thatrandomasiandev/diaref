# R2 review of S1 and S4

Commit `6dc57174369ba131d35a21db9735a48ac01e6610` (`v2.2.5`), tree `pilots/pilot1_halo/inputs/diamond-src`. No binary was built or run. The four notes were not edited. Text previously in this file is not evidence.

O1 stays open. The undischarged global-dependency part of O6 stays open. No shard run is started.

## Q1

**Draft claim.** Under `--no-ranking`, every finite `-k K`, including 25, still cuts the per-query target list before the second alignment, and again as a step when identity or coverage filters are on. `Out_K(q,E) = Top_K(κ, Out_∞(q,E))` does not hold, because the set that reaches the final comparator has already been reduced by an earlier key. Only `-k 0` avoids a finite `K`-capacity. The note then says only `-k 0` partitions.

**Re-opened.** `ranking_chunk_size` returns `target_count` when `config.no_ranking` is true (`src/align/extend.cpp:116–118`). The `K`-rounded chunk formula at `:127` is not evaluated. The call at `:341` is `culling(aligned_targets, !first_round_culling, cfg)`, and `first_round_culling` is true when the filters in `have_filters` are absent (`:286`, `:131–132`). `culling` then erases from `output_range` (`src/align/culling.cpp:187–191`). `output_range` advances by `min((ptrdiff_t)cfg.max_target_seqs, end - begin)` and walks back over a `DBL_MAX` tail (`:108–112`). The second alignment is the call at `src/align/extend.cpp:344`. With a filter on, `sort_only` is true at `:341`, and the step at `src/align/gapped_final.cpp:108–110` is sized from `cfg.max_target_seqs`, stopped by `goon` at `:104`. `init_output` stores the raw option, and stores `INT64_MAX` when that option is present and 0 (`src/output/output_format.cpp:242–244`), into `Search::Config::max_target_seqs` (`src/run/config.cpp:174`, `src/run/config.h:119`). The outer loop reads the raw option (`src/align/extend.cpp:346`), so `-k 0` makes `matches.size() < 0` false. The first-round order is `Target::comp_evalue` (`src/align/target.h:124–129`), filled by a strict score update (`:108–112`). The last within-block order is `Match::cmp_evalue` (`src/align/extend.h:70–75`).

**Agree** that a finite `K` is a capacity before the final truncation, and that `Out_K` is not `Top_K` of the unlimited output under the final key. **Disagree** that “only `-k 0` partitions” follows. The note’s own commutation paragraph already says unlimited output commuting with a partition is not this question. **Disagree** that the stable residue after `Hsp::operator<` (`src/basic/match.h:199–202`) is a missing component of the between-target order: tied HSPs on one target share a score, and `ScoreMatrix::evalue` is a function of that score and the two lengths, so `(filter_evalue, filter_score)` does not move. The residue can change coordinates. The equality already fails on the earlier prefix.

**What would settle the rest.** A reading of these lines does not settle whether `-k 0` output commutes with a partition. That is O1. A shard run is not the next step.

## Q2

**Draft claim.** For one query and a pinned `--dbsize`, `κ = (e, −s, p)` from `Match::cmp_evalue` is not `κ′ = (−s, position)` from the twelve columns plus a score column. The mechanism is a subject-length residual in the internal E-value after division by subject length. The sentence that this makes exact multi-shard assembly impossible is withdrawn. No runtime pair is claimed.

**Re-opened.** `Match::cmp_evalue` is `filter_evalue` ascending, then `filter_score` descending, then `target_block_id` ascending (`src/align/extend.h:70–75`). On the twelve-column path, `TabularFormat` sets more than coordinates (`src/output/blast_tab_format.cpp:647–652`), `first_round` stays `HspValues::NONE` (`src/align/extend.cpp:283–285`), and `copy_all` is false (`src/align/gapped_final.cpp:86`). The printed `(e, s)` are written by `Match::inner_culling` after the second swipe (`src/align/culling.cpp:79–85`). The constructor at `src/align/gapped_score.cpp:87–104` does the same three assignments on the `copy_all` path, which this output format does not take.

`ScoreMatrix::evalue` calls `evaluer.evalue(raw_score / scale, query_len, subject_len)` and, with `--symmetrize-evalue` off, multiplies by `db_letters / subject_len` (`src/stats/score_matrix.cpp:218–223`). `evalue` is `area * K * exp(−λ S)` (`src/lib/alp/sls_alignment_evaluer.hpp:136–161`). `area` passes the subject length as `m_` and the query length as `n_` (`src/lib/alp/sls_alignment_evaluer.cpp:1010–1015`). `get_appr_tail_prob_with_cov_without_errors` forces `blast_ = false` (`src/lib/alp/sls_pvalues.cpp:385`), so the block that zeros `sigma` and `tau` (`:413–422`) does not run. The subject piece is `m_li_y = m_ − (a_I S + b_I)` (`:425–429`). `p1` is the normal-tail smoothing of that piece (`:431–458`), not `m_li_y` itself. The area adds `c_y * P_m_F * P_n_F`, and `c_y` does not contain `m_` (`:497–507`). For BLOSUM62 gaps 11 and 1, alpha is 1.9 and sigma is 43.6362 (`src/stats/matrices/blosum62.h:37`, field order in `src/stats/standard_matrix.h:37–48`). `alp_params` places alpha in `d_a2` and `d_a1` (`src/stats/score_matrix.cpp:44–47`); `a_I = d_a2` (`src/lib/alp/sls_alignment_evaluer.cpp:678`). `compute_tmp_values` sets `c_y_thr` from `2 * sigma / lambda` (`src/lib/alp/sls_pvalues.cpp:48`, `:356`, called at `src/lib/alp/sls_alignment_evaluer.cpp:822`). Mode 1 does not build a per-target matrix (`src/stats/cbs.h:124–128`, `HAUSER = 1` at `:194`). `--dbsize` is applied once at `src/run/double_indexed.cpp:926`.

Dividing by subject length cancels the leading factor of `m_` in the product term. It does not cancel the finite-size correction. After the division the quotient still contains `(m_ − (a_I S + b_I)) / m_` and `c_y / m_`. At equal raw score, equal query length, and one pinned database size, those pieces still depend on subject length. `κ` then orders by that E-value. `κ′` orders by position only.

**Agree** with the comparison and with the withdrawal. The twelve columns do not contain the double or the subject length, so they do not determine `e`. A merger that recomputes the double from the raw score, both lengths, and a pinned `--dbsize`, and that sorts by a global position, is not ruled out by this formula, and it is not shown to match the binary. **Disagree** only with the citation that the printed `(e, s)` come from `gapped_score.cpp:95–104` on this path. The key at `extend.h:70–75` is unchanged.

**What would settle the rest.** A paired comparison of the recomputed double with the binary’s double, on a fixed query, two subject lengths, and one pinned `--dbsize`. That run is not started. O1 still sits underneath any claim that the score itself is the same on a shard.

## Q3

**Draft claim.** Under θ_nr, the listed per-block structures are inactive, per sequence, or left untraced. The 16/32 window is O1 and is not decided. Automatic `--algo` selection reads the database letter count and does not read `--dbsize`. The seed-index and hit-buffer capacity item is untraced. The note does not close O1 or the undischarged global-dependency part of O6.

**Re-opened.** `ranking_chunk_size` returns before the block letter count is used (`src/align/extend.cpp:116–118`). `cfg.db_letters = cfg.db->letters()` at `src/run/double_indexed.cpp:878`. The automatic choice at `:283–286` uses `options.db_letters` when that value is nonzero, otherwise `db_file.disk_size()`. It does not read `config.db_size`. The E-value pin at `:926` does. Hauser is built from the query alone (`src/align/extend.cpp:84–88`). `matrix_adjust(HAUSER)` is false (`src/stats/cbs.h:124–128`). With `-k 0`, `GlobalCulling` keeps a record while `n_ < max_target_seqs_` (`src/output/target_culling.h:83–84`), and that limit is `INT64_MAX`. The SIMD lane files named in the note were not re-opened. The note already marks the lane equality untraced.

**Agree.** The disk-size fallback at `:286` is the same conclusion: the selector does not read `--dbsize`. Nothing re-opened here discharges O1 or the global-dependency part of O6.

**What would settle the rest.** A trace of one seed-index or hit-buffer drop to a changed seed set, or a trace of one lane against that target run alone. Neither is started.

## S4 kill predicate

**Draft claim.** Nothing opened produces byte-identical, partition-invariant output from an unmodified DIAMOND. Byte-identical means the ordered bytes match one unpartitioned run of that binary. Partition-invariant means those bytes stay the same across shard counts and reference cuts. A new aligner does not count. The notes say the kill is not established.

**Re-opened, and the kill does not fire on these texts.**

- HAMOND, ScienceDirect HTML of *J. Biotechnol.* 257:58–60 (2017), DOI 10.1016/j.jbiotec.2017.02.020, sections 1–5. The map “split only the query sequence file.” Each slave “invokes DIAMOND in exactly the same way as if it was working in a single workstation,” which “guarantees that HAMOND produces the same results as standalone DIAMOND.” After nodes were taken offline, “all results” were “identical” to standalone DIAMOND 0.8.10 and to an undisturbed HAMOND run. On small-memory nodes HAMOND “will automatically adjust the DIAMOND alignment settings.” The EDGAR figure is “99.5% identical to previous EDGAR projects,” which are BLAST projects. Query chunks, one fault comparison, no stated byte criterion, and no reference cut.
- DIAMOND issue #913, Buchfink, 2025-11-28: “you can just split the query file and get the same results. You can also manually split the database file and merge the results. This will not produce identical results unless the block sizes are exactly the same as the aligner produces.” Set `--dbsize` for the E-values. The database sentence is the opposite of invariance to an arbitrary cut, and it is a comment, not a byte test.
- Wiki FAQ item 8, page “4. Support & FAQ,” as fetched with the command-line page: the same version, the same input, and the same parameters “produce identical results, regardless of the hardware, operating system, compiler, or number of CPU threads.” “Beyond that, no guarantees of consistency can be made.”
- Command-line `-b`: “this parameter affects the algorithm and results will not be completely identical for different values of the block size.”
- Wiki “6. Distributed computing”: chunk size is `--block-size`, and the run writes “one for each query chunk.” The page does not say that file matches a single-process run.
- iSeqSearch, PMC HTML PMC12045279 (PeerJ 13:e19171, 2025). The abstract says the incremental runs are “nearly identical,” with Pearson correlation over 0.9, and that some incremental runs return more hits. The database is Scope Astral, “divided into 10 batches”; the first batch is the query and the other nine grow the database. Figure 2’s caption gives Kendall τ 0.93 for iBlastp against Blastp and 0.85 for iDiamond against Diamond, and Pearson 0.97 and 1 for those pairs. The next body paragraph gives Kendall τ 0.57 and 0.48 for the same pairs. Table 1: Diamond with no limit averages 435.78 hits per query, iDiamond under default Diamond parameters averages 120.38, and Diamond at its default limit averages 22.14. Growth, a merge outside the tool, and correlation. Not one subject-shard compared as bytes with one unpartitioned DIAMOND run.

**Agree** that these texts do not meet all three clauses. **Disagree** with reading that as proof that no such system exists. Not re-opened here, and therefore not used as absence: the PASTIS proceedings PDF, the PASTIS arXiv HTML, mpiBLAST, ScalaBLAST 2006, ScalaBLAST 2.0, the DIAMOND CTest sources, the `--multiprocessing` implementation, Yi et al. 2003, Ding and He, both GeStore texts, Turcu et al. 2008, the 2018 ReComp article beyond the pages the incremental note already marked unread, and the iBLAST PDF.

**What would settle it.** A re-opened full text that shows all three clauses, or a byte comparison that does. An unopened PDF does not.

## Recommendation

The coordinator assigns the labels.

- Q1: **KILL.** Finite `-k` under `--no-ranking` is not `Top_K` of the unlimited output. Commutation of `-k 0` stays open.
- Q2: **UNRESOLVED.** `κ` is not `κ′`. That inequality does not show that a recomputed double fails to match the binary.
- S4: **UNRESOLVED.** The re-opened identity sentences do not fire the kill. The unopened PDFs are not a proof of absence.

## Assigned labels

These are the gate labels. They are not a shard result. O1 and the undischarged global-dependency part of O6 stay open.

\(K_{Q1} = \mathrm{KILL}\). A finite `-k` under `--no-ranking` is a capacity before the second alignment (`extend.cpp:341`, `culling.cpp:108–112`), and `Out_K` is not the top `K` of the unlimited output under the final key. The registered consequence holds: only `-k 0` is a partition candidate. That label does not say unlimited output commutes with a partition. R2’s disagreement on that wider sentence is accepted, and it does not reopen the capacity claim.

\(K_{Q2} = \mathrm{UNRESOLVED}\). `κ` is not `(−raw_score, position)`, because the finite-size correction in `area` still depends on subject length after the division by subject length (`score_matrix.cpp:218–223`). The hard kill, that exact multi-shard assembly is impossible without modifying the binary, stays withdrawn. A merger that recomputes the double is not ruled out and is not shown to match the binary.

\(K_{S4} = \mathrm{UNRESOLVED}\). None of the re-opened texts is byte-identical, partition-invariant output of an unmodified DIAMOND. HAMOND’s identity sentence is a query split of DIAMOND 0.8.10, and the author says a database split is not identical unless the block sizes match the aligner’s own. That does not fire the kill. The texts this pass did not reopen are not evidence that no such system exists.

## Re-opened two-pass and one-run

Commit `6dc57174369ba131d35a21db9735a48ac01e6610`. No binary was built or run. The sections above were not rewritten. O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open. No shard run is started. The capacity argument behind the assigned \(K_{Q1}\) and the recomputed-double argument behind the earlier \(K_{Q2}\) are left as they stand.

### Two-pass

**Draft claim.** With `-k` finite under θ_nr: (a) the first-round order is fixed once the database letter count is pinned; (b) equality of those scores on an order-preserving subset is not obtained, because that equality is O1; (c) the second swipe can drop a first-round top-\(K\) target through `report_cutoff`; (d) `--min-score` is also the first-swipe admission test, so no θ↓ changes only P. The note recommends \(K_{Q1}\) direct = KILL and \(K_{Q1}\) two-pass = KILL.

**Re-opened.** θ_nr is `THETA_NR` (`halo/contract.py:13–18`) with `-k` changed to a finite \(K\). `--no-ranking` makes `ranking_chunk_size` return the whole target list (`src/align/extend.cpp:117–118`). With the identity and coverage filters unset and `--top` absent, `have_filters` is false (`:131–132`) and `first_round_culling` is true (`:286`), so the cut at `:341` is `culling(aligned_targets, false, cfg)`. That sorts by `Target::comp_evalue` and erases from `output_range` (`src/align/culling.cpp:92–93`, `:187–191`, `:108–112`). The second alignment is the call at `extend.cpp:344`.

π is `filter_evalue` ascending, then `filter_score` descending, then `block_id` ascending (`src/align/target.h:124–130`). The first swipe writes those fields through `add_hit` (`src/align/gapped_score.cpp:233`, `src/align/target.h:105–112`): the update is `score > filter_score`, and `filter_score` starts at 0 (`target.h:87`). The swipe emits an HSP only when `score > 0` and `report_cutoff` holds (`src/dp/swipe/banded_swipe.h:337–344`). Under `--min-score 40` that cutoff is `bitscore(score) >= min_bit_score` (`src/stats/score_matrix.cpp:238–241`, `:254–258`). A target with no HSP keeps `filter_evalue == DBL_MAX` and is dropped (`gapped_score.cpp:238–239`). The stored e-value is `ScoreMatrix::evalue` (`banded_swipe.h:339–341`, `score_matrix.cpp:218–223`). `symmetrize_evalue` stays false: the global `Config config` (`src/basic/config.cpp:95`) is built by `Config() {}` (`src/basic/config.h:423`), and the flag is absent from `THETA_NR`. Hauser (`--comp-based-stats 1`, `HAUSER = 1` at `src/stats/cbs.h:194`) builds the correction from the query (`extend.cpp:84–88`) and `matrix_adjust` is false for that code (`cbs.h:124–128`). The diagonal-filter predicate needs `hamming_ext` or a present `diag-filter-*` option (`src/align/ungapped.cpp:71`); θ_nr sets neither. The default gapped-filter value is 0 (`src/search/setup.cpp:125`), so the test at `extend.cpp:238` does not run.

P is the same `report_cutoff`, on the score the second swipe computes (`src/align/gapped_final.cpp:140`, `banded_swipe.h:342`), over the band taken from the first HSP (`gapped_final.cpp:64–76`). A miss leaves the `Match` at `filter_evalue == DBL_MAX` (`src/align/extend.h:59–65`). `Match::add_hit` only splices (`:67–68`). `output_range` drops that tail (`culling.cpp:109–111`) from `culling(r)` at `gapped_final.cpp:149` and again at `extend.cpp:351`. With `first_round_culling`, the second alignment takes the already-cut vector in one step (`gapped_final.cpp:108–110`), so that vector has length at most \(K\), and a finite second-round e-value is not removed by a later \(K\) prefix. `generate_output` prints the remaining vector and does not test the score (`src/align/output.cpp:56–93`). While `min_bit_score != 0`, `report_cutoff` returns before `max_evalue` (`score_matrix.cpp:239–240`).

**Agree** with (a) on a fixed reference, the database letter count among the pinned globals. **Agree** that (b) is not obtained: this source does not show that the windows, and therefore `filter_score` and `filter_evalue`, stay the scores computed on \(E\). That equality stays O1. **Agree** with (c): a first-round top-\(K\) target can fail `report_cutoff` on the second score and leave the printed vector. **Agree** with (d): the same cutoff admits targets in the first swipe, so lowering `--min-score` changes the list π sorts. No flag in this source keeps this π and this \(K\) cut and relaxes only P. The two-pass condition is not obtained. \(K_{Q1}\) direct remains the assigned KILL; that capacity claim was not re-opened. \(K_{Q1}\) two-pass = KILL.

`apply_filters` is called at `gapped_final.cpp:93` and `:148`. The sentence that it is not called is false. Under θ_nr the guard at `culling.cpp:193–197` leaves the loop unentered, so the targets removed after the second alignment are still the ones the second swipe did not emit. (c) and (d) do not use that sentence.

### One-run

**Draft claim.** On the twelve-column path, κ is `(filter_evalue, −filter_score, target_block_id)`. `ReorderQueue` concatenates one run’s per-query buffers and does not merge separate runs. The group reference is bounded by the 256 MiB fence. The unresolved double does not block this rule. The note recommends \(K_{Q2}\) merge = KILL and \(K_{Q2}\) one-run = PASS, and it withholds any claim that the replay bytes equal an unpartitioned stock run.

**Re-opened.** One reference block with the flag false takes `generate_output` at `src/align/align.cpp:184`. That function walks the `Match` vector and does not sort (`src/align/output.cpp:56–93`). The order is the sort at `extend.cpp:351`, `Match::cmp_evalue` when `--top` is unset (`src/align/culling.cpp:199–201`, `src/align/extend.h:70–75`): `filter_evalue` ascending, `filter_score` descending, `target_block_id` ascending. `Match::inner_culling` copies the front HSP into the first two fields (`culling.cpp:79–85`). The swipe loop emits at most one HSP per target (`banded_swipe.h:336–344`); the overflow arm (`:347`) is retried in a later bin (`src/dp/swipe/swipe_wrapper.cpp:454–459`) and is the arm that did not emit. The printed e-value is that HSP’s double (`src/output/blast_tab_format.cpp:282`, `src/basic/match.h:383–386`). `load_hits` groups by subject before the push (`src/align/load_hits.h:45`, `:84`, `src/search/hit.h:113–118`), so distinct targets in the block carry distinct `target_block_id` values and κ is a total order on the matches. `src/data/block/block.cpp:75` is an unused local. The index that reaches the field is the one `load_hits` pushes. The triple is the comparator above.

`ReorderQueue` (`src/util/data_structures/reorder_queue.h:25`) is built on the run’s writer and the bin’s first query index (`align.cpp:245–246`). `push` writes when the index is `next_` and otherwise stores the buffer (`reorder_queue.h:51–63`); `flush` writes that buffer and the following indices (`:67–94`) and skips a null (`:82–83`). `OutputWriter` appends the bytes to that file (`src/output/output.h:103–109`). The tabular separator is `'\0'` (`src/output/blast_tab_format.cpp:644`), `--header` is absent so `header_format` returns `Header::NONE` (`:631–632`) and `print_header` writes nothing for this format (`:804–822`), and `report_unaligned()` is false (`src/output/output_format.h:140–141`; the twelve columns do not set `DEFAULT_REPORT_UNALIGNED`, and that flag does not occur in `blast_tab_format.cpp`). Default sensitivity and `--threads 2` give 16 query bins (`src/search/setup.cpp:127`, `:563–566`). `HitBuffer::load` starts `end` at `bins_processed_ + 1`, so `end - bins_processed_ == 0` is false and the loop adds no further bin (`src/search/hit_buffer.cpp:186–203`). Each queue appends to the same file in increasing query-index order (`align.cpp:219–262`). The queue does not open another run’s output.

The 256 MiB fence is the one that cuts. `check_preconditions` refuses `db_letters >= QUERY_INDEXED_MIN_DB` (`halo/contract.py:21`, `:77–79`), and `QUERY_INDEXED_MIN_DB = 256 * (1 << 20) = 268435456`. Every such \(L\) also satisfies `0 < L <= 2000000000` (`:20`, `:73–74`). The query-letter test is a separate bound, `0 < Q < 2000000000` (`:75–76`). `MIN_QUERY_INDEXED_DB_SIZE = 256 * MEGABYTES` (`src/run/double_indexed.cpp:65`, `src/util/io/file.h:32`). The selector uses `options.db_letters` when that optional is set, otherwise the file’s disk size (`:283–286`); `:878` assigns `cfg.db_letters = cfg.db->letters()`. It does not read `--dbsize`. `sequence_file.cpp:222–224` is the `letters < max_letters` test inside `load_twopass`. `load_seqs` is `:359` and dispatches; the same letter test is at `:182` and `:319`. The fence the label uses is the contract.

The unresolved pair, that κ is not `(−raw_score, position)` and that a recomputed double is not shown to equal the binary’s double, is the earlier \(K_{Q2}\). This rule prints the lines one `extend` wrote and concatenates buffers. It does not reorder the rows of \(q\) and it does not consult a recomputed double. That pair stays unresolved, and it does not block this rule. O1 stays open. The pass withholds any claim that the replay bytes equal an unpartitioned stock run.

**Blocking.**

1. `src/run/double_indexed.cpp:439–441` does not say that one reference block leaves `blocked_processing` false, and it does not say the flag is set when the database is not at EOF. On the first reference block of the non-multiprocessing arm, the assignment is `config.global_ranking_targets || !options.db->eof()`. The flag is false only when that first load reaches EOF and global ranking is off. θ_nr passes neither `--global-ranking` nor `--multiprocessing`. The global `Config` is zero-initialized and `Config() {}` does not assign the integer (`config.cpp:95`, `config.h:423`), so global ranking stays 0. A group reference the 256 MiB fence accepts is read in that first load and the file is at EOF, so the flag is false and `:184` calls `generate_output`.
2. `src/run/double_indexed.cpp:514` does not say that `run_query_chunk` enters `join_blocks` when `blocked_processing` is set. The condition is `blocked_processing || config.multiprocessing || options.iterated()`. The call is at `:549` in the multiprocessing arm and at `:574` when `tmp_file` is non-empty. `--multiprocessing` is absent, and `read_option<bool>` sets the flag true only when the option is present (`src/util/command_line_parser.h:112–113`). `iterated()` is `sensitivity.size() > 1` (`src/run/config.h:164–166`); without `--iterate`, `src/run/config.cpp:92–93` leaves one round. Both are off under θ_nr, so this path does not enter `join_blocks`. `ReorderQueue` still does not open another run.

**Agree** with the repaired reading. A cross-run row merge does not remain on this path: one block prints each query from one `extend`, and the queue concatenates those buffers inside that process. \(K_{Q2}\) merge = KILL. On one reference block under θ_nr, the rows of \(q\) are one buffer ordered by κ = `(e, −s, p)`, and the queue emits buffers in query-index order. The unresolved double does not enter. \(K_{Q2}\) one-run = PASS. That pass withholds byte equality with an unpartitioned stock run.

**What would settle the rest.** Nothing further in these two sections. A reading that put global ranking, `--multiprocessing`, or `--iterate` into θ_nr would reopen the one-run pass. They are absent. A shard run is not the next step.

### Recommendation

Blocking count: **2**, both in the one-run entry conditions. Neither changes the label once θ_nr is applied. The coordinator assigns the labels.

- \(K_{Q1}\) direct = **KILL.** Finite `-k` under `--no-ranking` stays the assigned capacity kill. That argument was not re-opened.
- \(K_{Q1}\) two-pass = **KILL.** (a) holds with the database letter count pinned. (b) is not obtained. (d) does not hold. The two-pass condition is not obtained.
- \(K_{Q2}\) merge = **KILL.** No cross-run row merge remains on the one-block path. The two extra entries of `join_blocks` are off under θ_nr.
- \(K_{Q2}\) one-run = **PASS.** The rows of \(q\) are one buffer ordered by κ, and the queue concatenates buffers inside that run. The pass withholds byte equality with an unpartitioned stock run.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open. No shard run is started.

## Assigned labels, two-pass and one-run

These are the gate labels for the two new sections. They are not a shard result, and they are not an S0 measurement.

The two blocking citations are accepted. `double_indexed.cpp:441` sets `blocked_processing` to global ranking or not-at-EOF, on the first block only. The flag is false when that load reaches EOF and global ranking is off. `double_indexed.cpp:514` enters the join for that flag or for `--multiprocessing` or an iterated search. θ_nr sets none of those three, and a group reference inside the 256 MiB fence reaches EOF on the first load. `apply_filters` is called at `gapped_final.cpp:148`; under θ_nr the guard at `culling.cpp:193–197` does not enter the loop. None of these repairs reopens a label.

\(K_{Q1}^{\mathrm{direct}}=\mathrm{KILL}\). Unchanged. Finite `-k` under `--no-ranking` remains the capacity kill. That argument was not re-opened.

\(K_{Q1}^{\mathrm{two\text{-}pass}}=\mathrm{KILL}\). (a) holds with the database letter count pinned. (b) is not obtained, because the scores on an order-preserving subset are O1. (d) does not hold: `--min-score` is also the first-swipe admission test. The two-pass condition is not obtained.

\(K_{Q2}^{\mathrm{merge}}=\mathrm{KILL}\). No cross-run row merge remains on the one-block path. The queue concatenates buffers inside one run. The extra join entries are off under θ_nr.

\(K_{Q2}^{\mathrm{one\text{-}run}}=\mathrm{PASS}\). On one reference block under θ_nr, the rows of \(q\) are one buffer ordered by κ = `(filter_evalue, −filter_score, target_block_id)`, and the queue emits those buffers in query-index order. This pass does not say those bytes equal an unpartitioned stock run. The earlier unresolved double stays unresolved and does not block this rule.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open.

## Re-opened k0 discovery

Commit `6dc57174369ba131d35a21db9735a48ac01e6610`. No binary was built or run. The sections above were not rewritten. O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open. No shard run is started.

**Draft claim.** θ^0 is `THETA_NR` (`halo/contract.py:13–18`), which already passes `-k 0`. (e) No. Under `-k 0`, `copy_all` is false on the twelve-column path, and the second swipe at `gapped_final.cpp:140` can fail `report_cutoff`, including the reverse recomputation when the band exceeds `max_swipe_dp`. The unprinted target stays in `Adm` and therefore in `Top_K` of `Adm`. The sandwich’s identification of the printed union with `Adm` is false. (f) π is `filter_evalue`, then `-filter_score`, then `block_id`. The precedence equivalence on an order-preserving subset is still not obtained. The missing piece is window equality, which remains O1. (g) No other per-query cap removes an admitted target. `--no-ranking` returns the whole target list before `--ext-chunk-size` is read. The note recommends \(K_{Q1}^{k0}\) = KILL. A source label, not a measurement.

**Re-opened.** `THETA` contains `-k 0` and `--min-score 40` (`halo/contract.py:13–15`); `THETA_NR` appends `--no-ranking` (`:18`). `init_output` sets its `max_target_seqs` reference to `INT64_MAX` when that option is present and 0 (`src/output/output_format.cpp:243–244`). The caller passes `Search::Config::max_target_seqs` (`src/run/config.cpp:174`). The advance at `src/align/culling.cpp:109` is then `end - begin`.

The twelve fields in `field_def` carry `QUERY_START`, `QUERY_END`, `TARGET_START`, `TARGET_END`, `IDENT | LENGTH`, `LENGTH`, `MISMATCHES`, and `GAP_OPENINGS` (`src/output/blast_tab_format.cpp:52–66`). θ^0 names those fields, so `f.size() > 1` and the constructor ORs them at `:687`. That union is `NO_TRACEBACK` (`src/dp/swipe/swipe_wrapper.cpp:73`). It is not `HspValues::COORDS` alone (`src/dp/flags.h:43–45`). `flag_only` of that set against `COORDS` is false, and `anchored_swipe` is absent, so the first round at `src/align/extend.cpp:283–285` is `HspValues::NONE`. `flag_all(NONE, hsp_values)` is false (`src/util/enum.h:77–81`). `copy_all` at `src/align/gapped_final.cpp:86` is false. The second swipe is the call at `:140`, on the band `hsp.d_begin`, `hsp.d_end` (`:69–75`).

`report_cutoff` is applied to the score that swipe has just computed (`src/dp/swipe/banded_swipe.h:338–342`). With `--min-score` set it is `bitscore(score) >= min_bit_score` (`src/stats/score_matrix.cpp:238–241`, option at `src/basic/config.cpp:301`). The predicate does not read `Target::filter_score`. A miss leaves the `Match` at the constructor default `filter_evalue == DBL_MAX` (`src/align/extend.h:59–65`). `Match::add_hit` only splices (`:67–68`). `Match::inner_culling` writes the two fields only when the HSP list is non-empty (`src/align/culling.cpp:79–85`). `output_range` walks back the `DBL_MAX` tail (`:109–111`); `culling` erases from that iterator (`:201`) at `src/align/gapped_final.cpp:149` and again at `src/align/extend.cpp:351`. `generate_output` then walks what remains and prints each HSP (`src/align/output.cpp:56–59`, `print_match` at `:75`).

When `dp_size > max_swipe_dp`, and the value set is only `NO_TRACEBACK`, `bin` adds `SCORE_BINS` (`src/dp/swipe/swipe_wrapper.cpp:90–94`). The default is `1000000` (`src/basic/config.cpp:608`); `SCORE_BINS` is 3 (`src/dp/dp.h:186`). Those forward HSPs are spliced into `out_tmp` and are not the list returned from the forward pass (`swipe_wrapper.cpp:460–468`). `recompute_reversed` cuts the target at `subject_range.end_` and builds the reversed band (`:377–387`), then calls `swipe_bin` (`:414`). That call is the same banded swipe, so it applies `report_cutoff` to the reverse score. Neither call reads `K`. Under `-k 0` the first-round vector that reaches `align` at `src/align/extend.cpp:344` is the admitted range: `ranking_chunk_size` has already returned the whole list, and the prefix does not stop early. A target the second swipe does not emit is still in `Adm`, and under this prefix it is in `Top_K(π, Adm)`. It is not in `Pr`. The printed union is not `Adm`.

π is `Target::comp_evalue` then `comp_score` (`src/align/target.h:124–130`): `filter_evalue` ascending, `filter_score` descending, `block_id` ascending. `Target::add_hit` on the list overload replaces the stored pair only when `score > filter_score` (`:105–112`); `filter_score` starts at 0 (`:87`). The first swipe uses that overload (`src/align/gapped_score.cpp:233`). `Target::inner_culling` does not write either field (`src/align/culling.cpp:58–67`). On one target the two lengths are fixed. With `symmetrize_evalue` off, equal scores give equal e-values (`src/stats/score_matrix.cpp:218–223`). `Hsp::operator<` (`src/basic/match.h:199–202`) orders HSPs by score, then diagonal, then query start. It does not write `filter_evalue` or `filter_score`. Distinct `block_id`s make π a total order on the targets it is given. `db_letters_` is a common factor in the return at `score_matrix.cpp:223`. For two fixed targets the inequality that remains is the comparison of the two scores, and those scores are the DP scores on the windows. This source does not show that the windows, and therefore `filter_score` and `filter_evalue`, are the values computed on \(E\). The precedence equivalence on an order-preserving subset is not obtained. That is the same missing piece as (b). It stays O1.

The frequent-seed cap is `mean + freq_sd * sd` (`src/data/frequent_seeds.cpp:105`). Default sensitivity’s `freq_sd` is 50 (`src/search/setup.cpp:121`), installed at `:558`, and `config.cpp:869` leaves sensitivity at `DEFAULT` when no mode flag is set. The erase of a seed over that cap is at `frequent_seeds.cpp:71–83`, before a first-round HSP exists. `ungapped_cutoff` (`src/search/stage2.h:43–54`) returns 0 when `ungapped_evalue` is 0 and otherwise a table entry; the table is built from that e-value at `src/search/setup.cpp:593`, and the same default sensitivity sets the e-value to `10000` (`setup.cpp:123`). The drop is the comparison at `stage2.h:123`. The gapped-filter trait is 0 (`setup.cpp:125`), so the test at `src/align/extend.cpp:238` does not run. Each of these acts before a first-round HSP exists. `--max-hsps` defaults to 1 (`src/basic/config.cpp:298`). `Target::inner_culling` keeps one HSP on `best_context` and clears the other frames (`src/align/culling.cpp:58–67`). The target stays in the vector. `recompute_alt_hsps` returns immediately when `max_hsps == 1` (`src/align/alt_hsp.cpp:126–127`).

`--no-ranking` makes `ranking_chunk_size` return `target_count` at `src/align/extend.cpp:117–118`, before `ext_chunk_size` at `:119` and before the `K`-sized formula at `:127`. θ^0 does not pass `--ext-chunk-size`. `load_hits` pushes a score when a target closes (`src/align/load_hits.h:77`) and once for the last target (`:118`), and pushes the block id when a target opens (`:84`), so the chunk end is `target_scores.cend()`. The `while` at `extend.cpp:280` is not entered. `i0` is that end before the test at `:336`, so `ranking_terminate`, where `target_hard_cap` is read (`:149`), is not called. The outer guard at `:346` uses `Option<int64_t>::get` (`src/util/options/option.h:155–156`), which returns the stored 0, so `matches.size() < 0` is false. One pass covers every target score. Extension chunking does not remove an admitted target.

**Agree** with (e). `copy_all` is false, the second swipe applies `report_cutoff` to a score the first cutoff does not decide, and the reverse recomputation applies that same predicate to the reverse score. The target that misses stays in `Adm` and in `Top_K(π, Adm)`. It is absent from `Pr`. The sandwich’s identification of the printed union with `Adm` is false on any reference where that second swipe emits nothing. **Agree** with (f). The comparator is the three-key order above. The precedence equivalence on an order-preserving subset is not obtained. Window equality remains O1. **Agree** with (g). No other per-query cap on this path removes a target that already has a passing first-round HSP. `--no-ranking` returns the whole target list before `--ext-chunk-size` is read.

**Blocking.**

1. `src/align/output.cpp:56–59` does not print. Those lines open the loop over the remaining vector and throw when `hsp` is empty. `print_match` is at `:75`. The vector printed is the one `culling` left.
2. `src/data/frequent_seeds.cpp:105` does not drop a seed. It computes `ref_max_n` and `query_max_n`. The erase of a count above that cap is at `:71–83`.
3. `src/search/stage2.h:43–54` does not, by itself, return a cutoff computed from a nonzero `ungapped_evalue`. The zero test returns 0. The other returns are table entries. `src/search/setup.cpp:593` builds `cutoff_table` from `cfg.ungapped_evalue`. The hit comparison is `stage2.h:123`.

**Agree** with the repaired reading. None of the three moves (e), (f), or (g). \(K_{Q1}^{k0}\) = KILL. θ^0 prints `Pr`, and `Pr` is the admitted set after a second cutoff the first cutoff does not decide. The sandwich’s identification of that printed union with `Adm(q, E)` is false, and the unprinted target remains inside `Top_K(π, Adm)`. This is a reading of the source. It is not a measurement.

Blocking count: **3**. The label to recommend is \(K_{Q1}^{k0} = \mathrm{KILL}\). The coordinator assigns it. O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open. No shard run is started.

## Assigned label, k0 discovery

\(K_{Q1}^{k0}=\mathrm{KILL}\). This is a source label. It is not a measurement.

The three blocking citations are accepted. `output.cpp:56–59` opens the remaining-vector loop and throws on an empty HSP list; `print_match` is at `:75`. `frequent_seeds.cpp:105` computes the cap; the erase is at `:71–83`. `stage2.h:43–54` returns 0 or a table entry; the hit comparison is at `:123`. None of these moves (e), (f), or (g).

(e) holds as a negative. Under `-k 0`, `copy_all` is false on the twelve-column path, and the second swipe can fail `report_cutoff`, including the reverse score when the band exceeds `max_swipe_dp`. The unprinted target stays in `Adm` and in `Top_K(π, Adm)`. The sandwich’s identification of the printed union with `Adm(q, E)` is false.

(f) is not obtained. π is `filter_evalue`, then `−filter_score`, then `block_id`. Window equality on an order-preserving subset remains O1.

(g) holds. No other per-query cap removes an admitted target. `--no-ranking` returns the whole target list before `--ext-chunk-size` is read.

The chain needs (e) and (f). (e) fails and (f) is not obtained, so the chain is not obtained.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open.

## Re-opened S4 primaries

Commit `6dc57174369ba131d35a21db9735a48ac01e6610`. No binary was built or run. The sections above were not rewritten. This section does not assign `K_S4`. O1 stays open. O8 stays open. The global-dependency part of O6 stays undischarged. No shard run is started. The coordinator assigns the label.

Each quotation below was read from the primary named in the row. A curl of the ScalaBLAST 2006 file URL returned HTTP 403; a fetch of that same URL then returned the article text, and that text is what was read. A later refetch of the HAMOND page timed out after an earlier fetch of the same URL had already returned the article.

### 1. PASTIS

Selvitopi, Ekanayake, Guidi, Awan, Pavlopoulos, Azad, Kyrpides, Oliker, Yelick, and Buluç, *Extreme-scale many-against-many protein similarity search.* The arXiv abstract page’s journal reference is `SC'22: Proceedings of the International Conference on High Performance Computing, Networking, Storage and Analysis, 2022`. The PDF is https://arxiv.org/pdf/2303.01845.pdf.

The quoted sentence is on PDF page 2, in the column under “IV. Current State of the Art.” It reads “this [block size] parameter affects the algorithm and results will not be completely identical for different values of the block size” and then “the PASTIS algorithm give identical results irrespective of the amount of parallelism utilized and the blocking size chosen.” That page has no printed proceedings page number.

The PDF does print `PASITS`, once, on that same page: “With our search tool PASITS (Protein Alignment via Sparse Matrices).” The identity sentence, and the other 25 occurrences, spell PASTIS. No mismatch in the quoted sentence.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The identity sentence is about the PASTIS algorithm.

### 2. mpiBLAST

Darling, Carey, and Feng, *The Design, Implementation, and Evaluation of mpiBLAST.* PDF page 1 prints “ClusterWorld Conference & Expo and the 4th International Conference on Linux Clusters: The HPC Revolution 2003” and “LA-UR 03-2862.”

The conclusion sentence is on PDF page 13, Section 7: “mpiBLAST directly interfaces with the NCBI development library to provide BLAST users with interface and output formats identical to NCBI-BLAST.” Section 3.3, on PDF page 3, says independent segments “are searched on each processor or node, and results are collated into a single output file.” The string `e-value` occurs once, as the name of the random-match measure. No mismatch in those sentences. The acknowledgements on PDF page 13 also print `LA-UR-03-2486`; the row cites the page-1 identifier, which is the one printed there.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The system is mpiBLAST, and the identity sentence is about NCBI-BLAST output formats.

### 3. ScalaBLAST (2006)

Oehmen and Nieplocha, *ScalaBLAST: A Scalable Implementation of BLAST for High-Performance Data-Intensive Bioinformatics Analysis.* The opened text of https://zenodo.org/records/1232261/files/article.pdf?download=1 prints “published online 26 June 2006” and the IEEECS log number `TPDSSI-0321-0705`. The running header and the printed page numbers are not in that text, so pages 742, 743, and 746 are unchecked. They are not contradicted.

The sentences are in the named sections. Section 2: “However, Piers relies on a heuristic to parse the database and does not give identical results to BLAST.” Section 4: “Database sharing (rather than prepartitioning) ensures that, even though each process may only handle half of a single query, they all see the same entire database,” followed by the E-value sentence about ScalaBLAST and early MPI-BLAST. Section 4.3 locates the “midpoint” residue and splits the subject list at the center sequence. Section 4.4: the partial results “are merged into a single results list and dispatched to the normal BLAST reporting routine.” Section 5: “The runtimes of ScalaBLAST using prefetching on MPP2 were nearly identical to those on the ALTIX, as illustrated in Fig. 5.”

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The “identical results” sentence says Piers does not match BLAST. “Nearly identical” compares runtimes on two machines. The system is ScalaBLAST over NCBI BLAST.

### 4. ScalaBLAST 2.0

Oehmen and Baxter, *ScalaBLAST 2.0: rapid and robust BLAST calculations on multiprocessor systems.* The PMC HTML at https://pmc.ncbi.nlm.nih.gov/articles/PMC3597145/ was re-opened. Its header prints “Bioinformatics. 2013 Jan 29;29(6):797–798.” The PDF was left unopened. Unopened is not absent.

The abstract contains “a portable, robust, fault-resilient design that introduces little to no overhead with respect to serial BLAST.” Section 2, Methods, contains “ScalaBLAST 2.0 is implemented using the NCBI BLAST C toolkit distribution version 2.2.13” and “Each query is considered to be an independent task and is processed by a single compute core. Each task contains the query sequence and the whole target database.” No mismatch.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The overhead sentence is about runtime. Each task holds the whole target database. The toolkit is NCBI BLAST 2.2.13.

### 5. DIAMOND source, `--multiprocessing`

Buchfink and Reuter, tree `pilots/pilot1_halo/inputs/diamond-src`, commit `6dc57174369ba131d35a21db9735a48ac01e6610`, subject `v2.2.5`.

The quoted lines are the lines named. `src/basic/basic.cpp:35` is `Const::version_string = "2.2.5"`. `src/basic/config.cpp:444–446` registers `--multiprocessing`, `--mp-init`, and `--mp-recover` with the help strings in the note. `src/basic/config.cpp:918–919` throws `--multiprocessing requires setting --parallel-tmpdir`. `src/run/double_indexed.cpp:637–639` calls `init` on `config.parallel_tmpdir` and `create_partition_balanced((size_t)(config.chunk_size*1e9))`. `src/util/parallel/multiprocessing.h:22` is the comment “various tools related to the multiprocessing parallelization, to be moved elsewhere.” A search of `src/` and `README.md` found no comment that multiprocessing output matches a single process. No mismatch.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The flag builds DIAMOND’s own balanced partition. This tree does not show a byte comparison with a single-process run.

### 6. DIAMOND command-line options

The wiki page https://github.com/bbuchfink/diamond/wiki/3.-Command-line-options, under “Memory & performance options,” prints: “Note that this parameter affects the algorithm and results will not be completely identical for different values of the block size.” The rendered page and its markdown source both contain that sentence and neither contains the string `multiprocessing`. No page number is printed. No mismatch.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The sentence says different block sizes do not leave results completely identical.

### 7. DIAMOND distributed-computing page

The wiki page https://github.com/bbuchfink/diamond/wiki/6.-Distributed-computing prints both quoted sentences. Under “Usage”: “multiple DIAMOND processes on different compute nodes work on chunks of the query and the reference database to perform alignments and joins.” Under “Parallel run”: “For the output not a single stream is used but rather multiple files are created, one for each query chunk.” No mismatch.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The page does not say those files match a single-process run.

### 8. DIAMOND FAQ item 8

https://github.com/bbuchfink/diamond/wiki/4.-Support-&-FAQ is dated May 28, 2026. Item 8, “Are results consistent for multiple calls of the program?”, prints the quoted guarantee and, after the sentence about the CTest unit tests, “Beyond that, no guarantees of consistency can be made.” The note’s ellipsis marks that omitted sentence. No mismatch.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The guarantee is the same version, the same input, and the same parameters, across hardware and CPU threads. The next sentence withholds any further guarantee.

### 9. DIAMOND issue #913

Benjamin Buchfink, 2025-11-28T11:15:08Z, on https://github.com/bbuchfink/diamond/issues/913. The issue title names DIAMOND v2.1.13. The comment is the sentence in the note, including “This will not produce identical results unless the block sizes are exactly the same as the aligner produces” and the `--dbsize` clause. No mismatch.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The database-split sentence says the merged results are not identical unless the blocks are the aligner’s own. That statement is the opposite of the kill. The comment reports no byte comparison.

### 10. HAMOND

Yu, Blom, Sczyrba, and Goesmann, *Rapid protein alignment in the cloud: HAMOND combines fast DIAMOND alignments with Hadoop parallelism.* The ScienceDirect page https://www.sciencedirect.com/science/article/pii/S0168165617300834 prints “Journal of Biotechnology, Volume 257, 10 September 2017, Pages 58-60” and DOI 10.1016/j.jbiotec.2017.02.020. The body has no page breaks.

Section 2 prints “we designed the map function to split only the query sequence file into chunks and distribute them across the cluster” and “This guarantees that HAMOND produces the same results as standalone DIAMOND and in the most optimized way.” Section 3 prints “For all tests we used DIAMOND version 0.8.10,” “HAMOND will automatically adjust the DIAMOND alignment settings,” and “found all results to be identical” after the comparison with standalone DIAMOND and an undisturbed HAMOND run. No mismatch in those sentences.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The split is the query file. “Identical” is not stated as a byte criterion.

### 11. Yi, Yu, Yang, Xia, and Chen

The opened file is https://www.cse.ust.hk/~yike/topk/icde03.pdf. It is not the 2003 ICDE paper as a printed object. The title is *Efficient Maintenance of Materialized Top-k Views.* The title page names the Duke authors and prints no ICDE banner. The word `ICDE` does not occur. The word `partition` does not occur. Reference [25] cites this title as “Technical report, Department of Computer Science, Duke University, June 2002.” The PDF’s creation date is 17 March 2004. No top-k-under-partition theorem appears. The requested partitioning result was not obtained from this file. That is a statement about this file. It is not a claim that a DIAMOND system is absent.

The abstract sentence is on printed page 1. Theorem 1 is on printed page 5, in Section 4, and its inequality is the one printed under the theorem heading. The note’s reconstruction of the exponent \(N^{1/2+\varepsilon}\) matches the split numerator on that page. The locator “immediately before subsection 4.6” does not. On printed page 5, Theorem 1 is in the left column, before subsection 4.4. Subsection 4.6 is in the right column, after subsection 4.5. The theorem sentence is unchanged.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. Theorem 1 bounds the refill interval of a materialized top-k view.

### 12. Ding and He

Ding and He, *A Ghost Cell Expansion Method for Reducing Communications in Solving PDE Problems.* The OSTI file https://www.osti.gov/servlets/purl/783746. The title page prints no year.

“Ghost cells contain most recent values of the corresponding active cells on neighboring processors” is on printed page 2, continuing Section 1. The identical-results sentence is in Section 1.1 and on printed page 3, whose footer is 3: “One can easily see that this will produce identical results for different expansion level e, because the active domain is reduced successively and and the field values are always updated using the most recent L layer ghost cells.” The doubled “and and” is printed. The note’s “different” and “field” are the ligatures that the text extractor splits. The page given for that second sentence is wrong: the note says printed page 2.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The identity sentence is about the PDE field across ghost-cell expansion levels.

### 13. Ghost Cell Pattern

Kjolstad and Snir, *Ghost Cell Pattern.* PDF page 1 prints “ParaPLoP ’10, March 30–31st, 2010, Carefree, AZ” and “ACM 978-1-4503-0127-5.” The PDF has no printed page numbers. Footnote markers are not page numbers.

The quoted sentence is on PDF page 3, Section 4, “Solution”: “The ghost cells form a halo around each chunk that contains replicates of the borders of all immediate neighbors.” No mismatch.

The row does not claim byte-identical output of unmodified DIAMOND under a database partition. The sentence defines a grid-stencil halo.

### Re-opened

- PASTIS, arXiv PDF https://arxiv.org/pdf/2303.01845.pdf, and the abstract page https://arxiv.org/abs/2303.01845.
- mpiBLAST, https://people.cs.vt.edu/~feng/pubs/papers/darling-cwce2002-mpiblast.pdf.
- ScalaBLAST 2006, the article text returned from https://zenodo.org/records/1232261/files/article.pdf?download=1. A direct download of the PDF bytes returned HTTP 403.
- ScalaBLAST 2.0, PMC HTML https://pmc.ncbi.nlm.nih.gov/articles/PMC3597145/.
- DIAMOND `v2.2.5` source at the commit above: `src/basic/basic.cpp`, `src/basic/config.cpp`, `src/run/double_indexed.cpp`, `src/util/parallel/multiprocessing.h`, plus a search of `src/` and `README.md`.
- DIAMOND wiki “3. Command line options,” the rendered page and its markdown source.
- DIAMOND wiki “6. Distributed computing,” the rendered page and its markdown source.
- DIAMOND wiki “4. Support & FAQ.”
- DIAMOND issue #913, including the comment of 2025-11-28T11:15:08Z.
- HAMOND, ScienceDirect HTML https://www.sciencedirect.com/science/article/pii/S0168165617300834.
- Yi et al., https://www.cse.ust.hk/~yike/topk/icde03.pdf.
- Ding and He, https://www.osti.gov/servlets/purl/783746.
- Kjolstad and Snir, https://fredrikbk.com/publications/ghost_cell_pattern.pdf.

### Not re-opened

- ScalaBLAST 2.0 PDF, https://europepmc.org/backend/ptpmcrender.fcgi?accid=PMC3597145&blobtype=pdf. Left unopened. Unopened is not absent.

No re-opened text claims and evidences `bytes(Out_part) = bytes(Out_stock)` for unmodified DIAMOND under a database partition. A query-file split, a new aligner, NCBI BLAST, a top-k view, and a stencil are not that claim. “Identical results” without a byte criterion is not the kill. Buchfink’s 2025-11-28 sentence, that a manual database split is not identical unless the blocks are the aligner’s own, is the opposite of the kill.

Blocking citation defects: **2**. Ding and He’s identical-results sentence is on printed page 3, and the note says printed page 2. Yi et al.’s Theorem 1 is on printed page 5 before subsection 4.4, and the note says it stands immediately before subsection 4.6. Neither changes the scientific sentence, and neither changes the recommended label.

Blocking count: **2**. The label to recommend is **PASS**. The coordinator assigns it. O1 stays open. O8 stays open. The global-dependency part of O6 stays undischarged. No shard run is started.

## Assigned label, S4

\(K_{S4}=\mathrm{PASS}\). This is a source label. It is not a measurement.

The two blocking citation defects are accepted. Ding and He’s identical-results sentence is on printed page 3, Section 1.1. Theorem 1 in the opened Yi file is on printed page 5 before subsection 4.4. Neither sentence is a claim about unmodified DIAMOND. The locators in `S4_PRIOR_ART.md` are corrected to those pages.

The opened Yi file is not identified as the 2003 ICDE paper. It has no ICDE banner, the word partition does not occur, and its reference [25] cites the title as a Duke technical report of June 2002. The requested top-k-under-partition result was not obtained from this file. That is not evidence that no such DIAMOND system exists, and it does not fire the kill.

The ScalaBLAST 2.0 PDF stayed unopened after HTTP 403. The PMC HTML of that article was opened. Unopened is not absent.

No re-opened text claims and evidences byte-identical output of unmodified DIAMOND under a database partition. PASTIS claims that identity for PASTIS. HAMOND’s sentence is a query-file split of DIAMOND 0.8.10. mpiBLAST and both ScalaBLAST texts are NCBI BLAST. The DIAMOND manual says block size changes results. The 2025-11-28 maintainer comment says a manual database split is not identical unless the blocks are the aligner’s own. `--multiprocessing` in `6dc5717` builds DIAMOND’s own balanced partition and does not claim equality with a single-process run. Ding and He, and Kjolstad and Snir, are stencil papers.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open. No shard run is started.
