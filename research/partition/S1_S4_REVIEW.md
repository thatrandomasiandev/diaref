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
