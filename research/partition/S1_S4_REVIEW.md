# R2 review of S1 and S4

Read against `pilots/pilot1_halo/inputs/diamond-src` at `6dc57174369ba131d35a21db9735a48ac01e6610` (`v2.2.5`). No binary was built. No DIAMOND run. No Python tests. The four notes were not edited.

Blocking means a cited line that does not say what the note says, a kill the text does not support, or a paper that cannot be found. A wording disagreement is not blocking. The notes were checked against the source and the opened papers, not against one another.

## Blocking

**1. S1_MERGE’s hard kill is not supported.** The source supports a narrower fact: at equal raw score, `Match::cmp_evalue` is not `(-raw_score, position)`, because `ScoreMatrix::evalue` still depends on subject length after the finite-size correction. The note’s kill says that this makes exact multi-shard assembly impossible and is a hard kill for sharding. That conclusion is not in the formula. The same note writes E as a function of score, query length, subject length, and one pinned database size, and it says `sseqid` plus database order recovers file position. A merger that recomputes that function and re-sorts by global position is not ruled out. Shard-local `target_block_id` changes the order a one-block shard prints; it does not show that no assembly can recover the unpartitioned order. O1 and the undischarged global-dependency part of O6 stay open inside the same note, which is the opposite of a hard kill of sharding.

No other blocking finding. The papers named below were found. ScalaBLAST 2.0 and the SC 2022 PDF stayed unopened, as the notes say. Those gaps are not a kill and are not proof of absence.

## Q1. Finite `-k` is not the top K of the unlimited output

The note’s “no” holds.

Under `--no-ranking`, the chunk is the whole target list. `ranking_chunk_size` returns before it uses `K`:

```117:118:pilots/pilot1_halo/inputs/diamond-src/src/align/extend.cpp
	if (config.no_ranking || config.global_ranking_targets > 0)
		return target_count;
```

With filters absent, `first_round_culling` is true, so the cull before the second alignment erases rather than only sorting:

```341:344:pilots/pilot1_halo/inputs/diamond-src/src/align/extend.cpp
		culling(aligned_targets, !first_round_culling, cfg);
		stat.inc(Statistics::TARGET_HITS5, aligned_targets.size());
		
		vector<Match> round_matches = align(aligned_targets, matches.size(), query, flags, first_round_hspv, first_round_culling, stat, cfg);
```

The kept prefix has length `max_target_seqs`, then a walk back over a `DBL_MAX` tail:

```108:111:pilots/pilot1_halo/inputs/diamond-src/src/align/culling.cpp
	else {
		i += std::min((ptrdiff_t)cfg.max_target_seqs, end - begin);
		while (--i > begin && i->filter_evalue == DBL_MAX);
		++i;
```

That prefix is ordered by `Target::comp_evalue` (`src/align/target.h:124–129`). The value it orders was stored when a new HSP’s score was strictly greater (`src/align/target.h:108–112`, the comment on that line is `should be evalue`). `Target::inner_culling` with `--max-hsps 1` keeps one HSP and does not rewrite `filter_evalue` (`src/align/culling.cpp:58–67`). The second alignment then builds new `Match` objects. The final within-block order is `Match::cmp_evalue` on those objects only. Targets the prefix already erased never receive that key. After the one full chunk, `i0` is at the end, so the outer loop at `src/align/extend.cpp:346` does not backfill. If the second round then drops a survivor, the list stays short of `K`.

So `Out_K` is not `Top_K` of the unlimited output under the final key. The two procedures do not compute the top `K` of one common order. That is a reading of the control flow. It is not a measured output, and the note does not claim one.

`-k 0` does not create that finite prefix. When the option is present and the value is 0, the copied limit is unlimited:

```242:244:pilots/pilot1_halo/inputs/diamond-src/src/output/output_format.cpp
		max_target_seqs = config.max_target_seqs_.get(DEFAULT_MAX_TARGET_SEQS);
		if (config.max_target_seqs_.present() && config.max_target_seqs_ == 0)
			max_target_seqs = INT64_MAX;
```

`output_range` then takes `min(INT64_MAX, end - begin)`, which is the whole range, and the `DBL_MAX` walk is not a count cap. The raw option at `src/align/extend.cpp:346` remains 0, so `matches.size() < 0` does not start another outer iteration. The iteration that already ran covered every target score. On the filter path, `make_multiple` returns `INT64_MAX` when padding would overflow (`src/util/util.h:211–218`), and the step then collapses to the remaining count.

**“Only `-k 0`” survives** as this capacity claim: every finite `K` installs a `K`-capacity before the final truncation (`src/align/extend.cpp:341` with `src/align/culling.cpp:109` when filters are absent; `src/align/gapped_final.cpp:104–110` when filters are present), and `-k 0` does not. It does not survive as a claim that unlimited output commutes with a partition. The note already says that commutation is not this question (`S1_K.md`, the paragraph under “Partition commutation”). The kill sentence “Only `-k 0` partitions” is wider than that paragraph. The width is not blocking, because the paragraph refuses the wider reading. O1 stays open.

Non-blocking on Q1: the stable-sort residue after `Hsp::operator<` (`src/basic/match.h:199–202`) does not change `(filter_evalue, filter_score)` for one target when the tied HSPs share a score. `ScoreMatrix::evalue` depends on that score and the two lengths. The residue can change which coordinates are printed. It is not a missing component of the between-target order, and the note does not use it as the reason the equality fails.

## Q2. The third component, the division, and the kill

`Match::cmp_evalue` is the printed within-block key when `--top` is unset:

```70:75:pilots/pilot1_halo/inputs/diamond-src/src/align/extend.h
	static bool cmp_evalue(const Match& m, const Match& n) {
		return m.filter_evalue < n.filter_evalue || (m.filter_evalue == n.filter_evalue && cmp_score(m, n));
	}
	static bool cmp_score(const Match& m, const Match& n) {
		return m.filter_score > n.filter_score || (m.filter_score == n.filter_score && m.target_block_id < n.target_block_id);
	}
```

**`target_block_id` is the target’s index in the loaded block, not a block identifier and not the file oid.** The value that reaches the comparator is the sequence index stored by `load_hits`: `local_position` / the limits walk yields `t`, and that `t` is pushed onto `target_block_ids` (`src/align/load_hits.h:69–84` and `:92–106`). `Match` is then built with `Target::block_id` (`src/align/gapped_final.cpp:120`). The reference-chunk number is `current_ref_block`, a different variable. The file oid is stored beside the index: `load_twopass` pushes `database_id` into `block2oid_` (`src/data/sequence_file.cpp:243`) and fills sequence `i` at `src/data/sequence_file.cpp:273–280`. On the onepass path, `Block::push_back` computes the same index as `block2oid_.size()` before the push (`src/data/block/block.cpp:75`) and then appends the sequence. That local is not stored; the index used later is the sequence-set position. The note’s meaning is right. Its construction citations are one step upstream of `load_hits.h:84`. That is not blocking.

The join, when the database does not fit in one block, is a different last key. `JoinRecord::cmp_evalue` is a heap order: smaller stored e-value, then larger stored score, then smaller `target_oid` (`src/output/join_blocks.cpp:128–141`). `target_oid` is assigned from `db.oid(dict_id, ref_block)` (`:149`), one integer. The reprint copies the stored e-value and raw score (`src/basic/hssp.cpp:299–300`). It recomputes bit score from that raw score (`:309`). Bit score does not use subject length, so that recomputation does not change the note’s claim about the stored double.

**Dividing by `subject_len` does not, by itself, make κ differ from `(-raw_score, position)` at equal raw score.**

```218:223:pilots/pilot1_halo/inputs/diamond-src/src/stats/score_matrix.cpp
double ScoreMatrix::evalue(int raw_score, unsigned query_len, unsigned subject_len) const
{
	const double e = evaluer.evalue((double)raw_score / scale_, query_len, subject_len);
	if (config.symmetrize_evalue && query_len < subject_len)
		return  e * (double)db_letters_ / (double)query_len;
	return e * (double)db_letters_ / (double)subject_len;
}
```

`evaluer.evalue` is `area(score, query_len, subject_len) * K * exp(-λ · score)` (`src/lib/alp/sls_alignment_evaluer.hpp:136–141`). If `area` were proportional to subject length, the division would cancel that factor. At equal raw score, equal query, and equal database size, both keys would then order by position. The division is what removes the leading length term. It is not what creates the disagreement.

The residual is real, and it is the note’s residual, not the division alone. `area` passes subject length as `m_` and query length as `n_` (`src/lib/alp/sls_alignment_evaluer.cpp:1010–1015`). `m_li_y = m_ - (a_I · S + b_I)` (`src/lib/alp/sls_pvalues.cpp:425–429`), and `c_y` does not carry `m_` (`:497–507`). The `blast_` argument is forced false at the start of that function (`src/lib/alp/sls_pvalues.cpp:385`), so those terms are not zeroed on this path. For BLOSUM62 gaps 11 and 1, the loaded row is `src/stats/matrices/blosum62.h:37`: alpha `1.9`, sigma `43.636200`. `AlignmentEvaluerParameters` places the second `p.alpha` in `d_a2` (`src/lib/alp/sls_basic.hpp:67–79` and `src/stats/score_matrix.cpp:47`), and `a_I = d_a2` (`src/lib/alp/sls_alignment_evaluer.cpp:678`). Both alpha and sigma are nonzero. At a positive equal raw score, `area / subject_len` still depends on subject length, so the internal E-value does too. κ then orders by that E-value. `(-raw_score, position)` orders by position only. They disagree when the smaller E-value belongs to the later position. No numeric pair was run, and the note does not claim one. Comp-based-stats mode 1 does not build a per-target matrix (`src/stats/cbs.h:124–128`, `HAUSER = 1`; `src/stats/cbs.cpp:94–96`). That part of the note holds. The printed `%.2e` (`src/util/text_buffer.h:244`) is a separate fact: it is why the e-value column is not the compared double. It is not the length mechanism.

**The hard kill does not survive.** See the blocking finding. κ ≠ κ′ survives. “Exact multi-shard assembly is impossible” does not.

Non-blocking on Q2: the ordinary twelve-column blastp path does not take `(e, s)` from the `Match` constructor at `src/align/gapped_score.cpp:95–104`. Default `--outfmt 6` sets more than coordinates (`src/output/blast_tab_format.cpp:647–652`), so `first_round` stays `HspValues::NONE` (`src/align/extend.cpp:283–285`) and `copy_all` is false. The printed fields are set by `Match::inner_culling` after the second swipe (`src/align/culling.cpp:79–85`). The constructor does the same three assignments when it runs. The key named in the note is still the key at `extend.h:70–75`.

## Q3. Which couplings are traced

A row is traced when the cited line shows the dependence the note states. “Inactive” counts only when the line shows the gate.

| Item | Verdict |
| --- | --- |
| `--freq-masking` gate | Traced as inactive. `src/search/stage0.cpp:168–170` calls `build` only when the flag is set and passes the current hit arrays. |
| “counts seeds in the current reference block’s hit lists” | Called traced. The cited `src/data/frequent_seeds.h:31` is the signature. It does not count. The count is `src/data/frequent_seeds.cpp:94–110`, which the note does not cite. The claim is true at that uncited function. |
| `FREQUENCY_MASKING` in `Shape::set_seed` | Traced as inactive in the cited block. `src/basic/shape.h:72–91` sums `background_freq` of the seed’s own letters, and only inside the macro. |
| `mask_seeds` | Traced for the stated predicate. `seed_is_complex` (`src/search/seed_complexity.cpp:37–50`) reads the query seed’s letters. The call at `:94–98` takes that pointer from the query side of the join. It does not read another target’s sequence. The function returns immediately unless the seed encoding is `SPACED_FACTOR` (`:80–81`); the note does not say that. |
| Motif masking 0 | Traced as inactive under θ_nr. `src/search/setup.cpp:542–543` returns `MaskingAlgo::NONE` when the option is `"0"`. |
| Tantan | Traced as a per-sequence call. Mode 1 selects `MaskingMode::TANTAN` (`src/stats/cbs.h:177–181`). The search sets both sides to tantan (`src/run/config.cpp:138–140`) and masks `seqs.ptr(i)` for length `seqs.length(i)` (`src/masking/masking.cpp:241–243`). The note correctly leaves `tantan::mask`’s window untraced. |
| Hauser | Traced as built from the query sequence. `src/align/extend.cpp:86–88` constructs the correction from each query context. |
| Ranking chunk | Traced as inactive under `--no-ranking`. `src/align/extend.cpp:117–118`, quoted above. |
| Gapped-filter cutoffs | Traced. `evalue_norm` uses `1e9 / subject_len` and not `db_letters_` (`src/stats/score_matrix.cpp:226–228`). The table is filled from that (`src/util/scores/cutoff_table.h:63–78`). The comparison uses this pair’s lengths (`src/align/gapped_filter.cpp:46–52`). |
| Report cutoff and database size | Traced. The lane score and the double E-value are at `src/dp/swipe/banded_swipe.h:338–343`. `report_cutoff` is `src/stats/score_matrix.cpp:238–242`. `db_letters` is set once from `--dbsize` when that is nonzero, otherwise from the whole database (`src/run/double_indexed.cpp:926`). |
| Seed-index chunks, histogram, hit buffer | Left untraced, as the note says. |
| SIMD composition | The cited geometry is in the source: bin inputs `src/dp/swipe/swipe_wrapper.cpp:75–102`; a round appends the previous overflow `:454–456`; the banded sort key is `(band / band_bin, cols / col_bin, left row)` with defaults 24 and 400 (`src/dp/dp.h:105–109`, `src/basic/config.cpp:576–577`); the cut is `CHANNELS` (`src/dp/swipe/swipe_wrapper.cpp:140–146`); the band is the max and the start row is the min of `d_end - 1` (`src/dp/swipe/banded_swipe.h:202–219`); `STRICT_BAND` applies a per-lane mask (`:277–297`). Lane-equality is left untraced, as the note says. |
| int8 / int16 / int32 widths | int8 is 32 (`src/dp/score_vector_int8.h:403`) and int32 is 1 (`src/dp/score_vector.h:43`). int16 is 16 only when `ARCH_ID == 2` (`src/dp/score_vector_int16.h:539–540`). The `#else` is 8 (`:557`). The note states 16. |
| Join | Traced for one process. `blocked_processing` is set from `!db->eof()` after the first reference load (`src/run/double_indexed.cpp:439–441`). The join condition also includes multiprocessing and an iterated search (`:514`); both are off under the θ_nr the note lists. `-k 0` makes `GlobalCulling` compare against `INT64_MAX` (`src/output/target_culling.h:84`). The join reprints stored records and does not call swipe. “A separate process per shard does not enter this join” is an inference from that in-process call, not a line about two processes. |

The note does not discharge automatic `--algo` selection. That selection reads `options.db_letters`, which was set from `db->letters()` (`src/run/double_indexed.cpp:878`, then `:283–291`), and the condition does not read `--dbsize`. Leaving it open is correct.

## S4. The kill is not fired

The predicate in both notes is byte-identical, partition-invariant output of an unmodified DIAMOND. Both notes say the predicate is unmet. Nothing in either note treats a neighbor as meeting all three clauses.

- PASTIS is a new aligner. The arXiv HTML contains the sentence the note uses: the DIAMOND guide says block size changes results, and “the PASTIS algorithm give identical results irrespective of the amount of parallelism utilized and the blocking size chosen.” Sections VI–VIII, as rendered, measure scaling and one Summit run. They do not show a byte comparison. PASTIS does not meet the predicate.
- mpiBLAST, ScalaBLAST 2006, Yi et al. 2003, Ding and He, both GeStore papers, both ReComp texts, and iBLAST are not unmodified DIAMOND. The notes say so. Yi et al., ICDE 2003, pp. 189–200, DOI `10.1109/icde.2003.1260792`, matches the authors’ PDF: Ke Yi, Hai Yu, Jun Yang, Gangqiang Xia, and Yuguo Chen, and the top-k′ refill claim.
- DIAMOND’s own distributed mode, FAQ item 8, and issue #913 are stock DIAMOND and stop short of an arbitrary reference cut. The notes do not convert “the same results” for a query-file split, or identical results only for the aligner’s own blocks, into the kill.
- HAMOND is stock DIAMOND 0.8.10 on query pieces, with one identity comparison whose criterion is unstated. The note does not treat that as invariance to a reference cut.
- iSeqSearch names DIAMOND and reports correlation under database growth, including a figure/body disagreement on Kendall τ that the note records. The note does not treat that merge as byte-identical output of one unpartitioned invocation.

**Citation flags, not kills.** The venue or year is not in the text the note says it opened:

- PASTIS. The arXiv HTML that was opened for this review (arXiv:2303.01845, through §IX) contains the identity sentence and a section headed “Justification for ACM Gordon Bell Prize.” It does not contain “SC 2022” or DOI `10.5555/3571885.3571887`. The note says the proceedings PDF did not open and that the arXiv HTML states that venue. The venue label is not in the opened body checked here. The paper was found. This is not absence of an SC paper, and it is not the kill.
- Ding and He. The note already says the SC ’01 venue is the Crossref record, not a header in the OSTI manuscript that was opened.
- GeStore 2017. The note already says the FGCS volume and pages come from Crossref and the arXiv record, and that the publisher PDF was not opened.

ScalaBLAST 2.0 was not opened. The SC 2022 PDF was not opened. Neither gap is used as a kill, and neither is used as proof that those texts lack the predicate.

## Still open

O1 stays open. The undischarged global-dependency part of O6 stays open, including automatic `--algo` selection and the seed-index and hit-buffer item Q3 left untraced. No shard run is recommended.

Blocking count: **1**. Q1’s “only `-k 0`” **survives** as the capacity claim and does not show partition commutation. Q2’s hard kill **does not survive**.

## Coordinator resolution

Adopted. This is the resolution of the one blocking finding. It is not a second reading of the source and it does not start a shard run.

Q1 stands as a capacity claim. Under `--no-ranking`, every finite `K` keeps a prefix of length `max_target_seqs` before the second alignment, and `-k 0` stores `INT64_MAX`. `Out_K` is not `Top_K` of the unlimited output under the final key. The registered consequence holds: only `-k 0` is a partition candidate. Commutation of that unlimited output with a partition is not shown.

Q2’s comparison stands, and its kill sentence does not. `Match::cmp_evalue` is the internal double, then raw score descending, then the index in the loaded block. At equal raw score that double still depends on subject length through the finite-size correction in `area`, after the division by `subject_len` has removed the leading length term. So κ is not `(−raw_score, position)`. The printed `%.2e` column is not that double. The twelve θ_nr columns do not contain subject length, so printed columns plus a `score` column do not determine κ.

That does not make exact assembly impossible without modifying the binary. A merger that has the sequences can recompute the double from the raw score, both lengths, and one pinned `--dbsize`, then sort by that double and the global file position rather than the shard-local index. The formula does not rule that merger out, and it does not show that the recomputed double equals the binary’s double. The hard-kill sentence in `S1_MERGE.md` is withdrawn.

What stays closed is narrower. Finite `K` does not partition. Order recovery from the printed e-value and `(−raw_score, position)` fails. What stays open is whether a recomputed double matches, and whether scores themselves are partition-invariant. The SIMD lane comparison is still untraced. O1 and the undischarged global-dependency part of O6 stay open. S4’s kill stays unmet: nothing opened is byte-identical, partition-invariant output of an unmodified DIAMOND.
