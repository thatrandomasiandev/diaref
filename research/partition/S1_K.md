# S1 Q1 — `-k` under `--no-ranking` (DIAMOND 2.2.5 source)

Source tree: `pilots/pilot1_halo/inputs/diamond-src`. Commit `6dc57174369ba131d35a21db9735a48ac01e6610`, tag `v2.2.5`. No binary was built or run. O1 stays open.

θ_nr here is `--no-ranking` together with `-k K`, including `K = 0` and `K = 25`. The path is protein `blastp`: `frame_shift == 0` is required (`src/basic/config.cpp:834–835`), and that guard selects `Extension::extend` (`src/align/align.cpp:169–183`). Frameshift search uses the legacy pipeline (`src/align/align.cpp:169–172`) and is outside this trace. `--top` cannot be combined with `-k` (`src/basic/config.cpp:688–689`).

## Verdict

Q1 fails for every finite `K`, including `K = 25`. Under `--no-ranking`, `-k K` still cuts the per-query target list before the second alignment, and again as a step size when identity or coverage filters are on. That cut is a capacity before the final truncation. Only `-k 0` avoids a finite `K`-capacity. Only `-k 0` is a candidate for partitioning. This is a reading of the source. It is not a measured output.

`Out_K(q,E) = Top_K(κ, Out_∞(q,E))` does not hold by source for finite `K`. The final within-block comparator can be named, and one tie in it cannot. The equality fails before that naming matters: the set that reaches the final comparator has already been reduced by a different, earlier key. Partition commutation is not obtained. The assumption that fails is “no earlier pruning.”

## What the two flags store

`-k` / `--max-target-seqs` binds `config.max_target_seqs_` (`src/basic/config.cpp:272`). The default, used when the option is absent, is 25 (`src/basic/config.h:55`, `src/util/options/option.h:155–156`).

`init_output` copies that value into `cfg.max_target_seqs` (`src/output/output_format.cpp:242`). If the option is present and the value is 0, `cfg.max_target_seqs` becomes `INT64_MAX` (`src/output/output_format.cpp:243–244`). The raw option stays 0. Later reads do not all use the same variable.

`--no-ranking` binds `config.no_ranking` (`src/basic/config.cpp:404`, `src/basic/config.h:234`).

## Every read of the target limit

“Reached” means the expression is evaluated on the `blastp` path with `--no-ranking` and `-k`, `--top` absent, and `--min-score` absent (`min_bit_score` is a plain `double` defaulted to 0; `src/basic/config.h:87`, `src/util/command_line_parser.cpp:95–96`, `src/util/command_line_parser.h:158–160`).

| Site | What it reads | Reached under `--no-ranking` | Effect |
|---|---|---|---|
| `src/output/output_format.cpp:242` | `max_target_seqs_.get(25)` | Yes | Stores `K`, or 25 if `-k` was omitted |
| `src/output/output_format.cpp:243–244` | raw option `== 0` | Yes, when `-k 0` | Stores `INT64_MAX` in `cfg.max_target_seqs`. Raw option remains 0 |
| `src/output/output_format.cpp:248–251` | `cfg.max_target_seqs` | Yes | Log text only |
| `src/align/extend.cpp:273` | loads `cfg.max_target_seqs` as an argument | Yes | Callee returns before using it |
| `src/align/extend.cpp:381` | same load | Yes | Same |
| `src/align/extend.cpp:117–118` | `config.no_ranking` | Yes | Returns `target_count`. Does not read the `K` parameter |
| `src/align/extend.cpp:127` | `max_target_seqs` in the chunk formula | No | Dead when `no_ranking` is true. This is the formula that sizes the ranking chunk by `K` |
| `src/align/extend.cpp:276` | `(i1 - i0) < cfg.max_target_seqs` | Yes | See below. Does not change the target set |
| `src/align/extend.cpp:284` | `(size_t)cfg.max_target_seqs >= target_scores.size()` | Only if every earlier conjunct is true | Short-circuit. Default 12-field tabular sets more than `COORDS` (`src/output/blast_tab_format.cpp:647–652`), so `flag_only` (`src/util/enum.h:92–95`) is false and this load does not run |
| `src/align/extend.cpp:341` → `src/align/culling.cpp:187–191` → `src/align/culling.cpp:109` | prefix of length `cfg.max_target_seqs` | Yes, when `first_round_culling` is true | **Capacity. Erases targets before the second alignment** |
| `src/align/culling.cpp:119` | `targets.size() < cfg.max_target_seqs` | No | `append_hits` runs only for a partial chunk (`src/align/extend.cpp:300`, `326–329`). Under `--no-ranking` the chunk is the whole list |
| `src/align/gapped_final.cpp:104` | `r.size() + previous_matches < cfg.max_target_seqs` | Only if a step leaves targets unprocessed | Continuation guard for the second alignment |
| `src/align/gapped_final.cpp:108–110` | step length from `cfg.max_target_seqs` | Only when `first_round_culling` is false | **Capacity. Second-alignment batch sized from `K`** |
| `src/align/gapped_final.cpp:149` → `src/align/culling.cpp:199–201` → `src/align/culling.cpp:109` | prefix `K` | Yes | Truncation after the second alignment, still before `generate_output` |
| `src/align/extend.cpp:346` | **raw** `config.max_target_seqs_.get(25)` | Yes | Outer-loop guard. For `-k 0` this value is 0, not `INT64_MAX` |
| `src/align/extend.cpp:351` → `src/align/culling.cpp:109` | prefix `K` | Yes | Last within-block truncation, before `generate_output` (`src/align/output.cpp:56–93`), which does not read `K` |
| `src/output/join_blocks.cpp:222` → `src/output/target_culling.h:84` | `n_ < max_target_seqs_` | Only when blocks are joined | Stop count on the join heap. The heap itself is not sized by `K` (`src/output/join_blocks.cpp:177`) |
| `src/output/target_culling.h:63` | same counter, in-memory `Target` | No on this path | Used by legacy score-only culling |
| `src/output/target_culling.h:114–115` | `IntervalPartition(K)` | No on `blastp` | `query_range_culling` with `frame_shift == 0` is rejected (`src/basic/config.cpp:836–837`) |
| `src/align/legacy/query_mapper.cpp:177`, `:181`, `:194` | `K` and `K * factor` | No | Legacy pipeline, frameshift only |
| `src/align/legacy/banded_swipe_pipeline.cpp:198–200`, `:207`, `:252` | `cfg.max_target_seqs` | No | Same |
| `src/legacy/daa/view.cpp:100` | `cfg.max_target_seqs` via `output_range` | No | `diamond view`, not search |
| `src/basic/config.h:439–444` | `n_target_seq < max_target_seqs` | Only through `view.cpp:100` | Not the search path |
| `src/cluster/search.cpp:114`, `reassign.cpp:76`, `recluster.cpp:85`, `src/contrib/mcl/mcl.cpp:193` | writes the option | No | Other commands |

`ranking_terminate` (`src/align/extend.cpp:148–156`) does not read `K`. Callers: `src/align/extend.cpp:336`.

No heap on the `--no-ranking` `blastp` path is allocated with size `K`. The capacities that are sized by `K` are the prefix erase at `src/align/culling.cpp:109` and, when filters are on, the second-alignment step at `src/align/gapped_final.cpp:108–110`.

## `--no-ranking` and the chunk

`ranking_chunk_size` returns `target_count` as soon as `config.no_ranking` is true (`src/align/extend.cpp:117–118`). The chunk formula that multiplies a `K`-rounded size by the block multiplier (`src/align/extend.cpp:123–128`) is not evaluated. Both call sites still load `cfg.max_target_seqs` (`src/align/extend.cpp:273`, `:381`) and pass it into a parameter the callee does not use.

`load_hits` pushes one `TargetScore` per target block id (`src/align/load_hits.h:72–78`, `:96–101`, `:114–119`). After the Hamming-boundary rebuild the two vectors are rebuilt together (`src/align/load_hits.h:149–170`). So `|target_scores| = |target_block_ids| = target_count`. The chunk end is `i0 + min(chunk_size, |target_scores|)`, which is `cend` (`src/align/extend.cpp:274`).

Because `chunk_size < target_count` is false, the score sort is skipped (`src/align/extend.cpp:383–386`). The inner loop’s next-chunk test is `i0 < cend` before `ranking_terminate` (`src/align/extend.cpp:336`). After the one full chunk, `i0 == cend`, so `ranking_terminate` is not called. The score-drop and bitscore stops do not run. `--no-ranking` removes that early stop by making the chunk exhaustive. It does not remove the `K` erases below.

The read at `src/align/extend.cpp:276` is real: with `--top` absent and `min_bit_score == 0`, it compares the full chunk length with `cfg.max_target_seqs`. `ext_chunk_size` defaults to 0 (`src/basic/config.h:220`), so the last conjunct is true. If the target count is greater than or equal to `K`, the following `while` is not entered. If the count is smaller, the `while` is entered and stops on `i1 < cend` (`src/align/extend.cpp:280`). `i1` is already `cend`. The chunk does not grow and does not shrink.

## Where finite `K` cuts before the final truncation

`first_round_culling` is `!have_filters(cfg) || toppercent` (`src/align/extend.cpp:286`). `have_filters` is minimum identity, approximate identity, query coverage, subject coverage, or query-or-target coverage (`src/align/extend.cpp:131–132`). `--top` is absent whenever `-k` is legal. With those filters absent, `first_round_culling` is true.

Then `extend` calls `culling(aligned_targets, sort_only=false)` (`src/align/extend.cpp:341`) **before** the second alignment (`src/align/extend.cpp:344`). `culling` sorts by `Target::comp_evalue` and erases from `output_range` to the end (`src/align/culling.cpp:187–191`). `output_range` advances by `min((ptrdiff_t)cfg.max_target_seqs, end - begin)` and then walks back over a `DBL_MAX` tail (`src/align/culling.cpp:108–112`). For `K = 25` that prefix is 25. Targets beyond it never enter `gapped_final.cpp`.

The first alignment has already dropped targets whose `filter_evalue` stayed `DBL_MAX` (`src/align/gapped_score.cpp:238–239`). The `K` prefix is applied to whoever survived that, ordered by the first-round key below. The second alignment (`src/align/gapped_final.cpp:80`) builds new `Match` objects with `filter_evalue` defaulting to `DBL_MAX` (`src/align/extend.h:59–65`, call at `src/align/gapped_final.cpp:120`) and fills them from a second swipe (`src/align/gapped_final.cpp:140–142`). `Match::add_hit` does not update `filter_evalue` (`src/align/extend.h:67–68`). `Match::inner_culling` then sets it from the front HSP (`src/align/culling.cpp:79–85`). That value does not exist for a target the prefix already erased.

With filters absent, the second-alignment step uses `targets.size()` and does not read `K` (`src/align/gapped_final.cpp:108–110`, the `!first_round_culling` conjunct is false). `goon` (`src/align/gapped_final.cpp:104`) is not called when that single step consumes the already-cut vector (`src/align/gapped_final.cpp:154`, `it < end` fails first). `culling(r)` at `src/align/gapped_final.cpp:149` still truncates by `K` on the second-round key. Then the outer `while` (`src/align/extend.cpp:346`) and `culling(matches)` (`src/align/extend.cpp:351`) truncate again.

The outer guard cannot put the erased targets back. Under `--no-ranking`, `i0` is already `cend`, so `i0 < cend` fails. There is no backfill from the first-round tail. If the second round drops one of the `K` survivors, the reported list is shorter than `K` and the next first-round target is not substituted.

With a filter on, `first_round_culling` is false, so the erase at line 341 is skipped (`sort_only` true). The second-alignment step then becomes `make_multiple(max(K - r.size(), 16), 16)`, capped by the targets still waiting (`src/align/gapped_final.cpp:108–110`). `culling(r)` keeps at most `K` (`src/align/gapped_final.cpp:149`). `goon` stops the loop once `r.size() + previous_matches >= K` (`src/align/gapped_final.cpp:104`, `:154`). Targets still waiting do not receive the second swipe. That is a `K`-capacity before the final truncation, on the filter path as well.

### `-k 0`

`cfg.max_target_seqs` is `INT64_MAX` (`src/output/output_format.cpp:243–244`). The prefix length is `min((ptrdiff_t)INT64_MAX, end - begin)`. `end - begin` is a `ptrdiff_t` and is the length of an existing vector, so it is representable as `ptrdiff_t`. On the LP64 model this Darwin tree uses, `ptrdiff_t` is 64-bit signed and the conversion of `INT64_MAX` stays `INT64_MAX`, which is at least that length. The prefix is the whole range. This is the conversion in the expression. It was not executed.

The `DBL_MAX` walk in `output_range` still drops a trailing invalid tail. That walk is not a finite `K`.

The raw option at `src/align/extend.cpp:346` is 0, so `matches.size() < 0` is false and a further outer iteration does not start. The iteration that already ran covered every target score, and the `INT64_MAX` prefix did not erase finite-e-value targets. The raw 0 does not empty the match list.

If filters are on, the step formula is evaluated with `INT64_MAX`. `make_multiple` returns its argument when `max - d < x` (`src/util/util.h:211–218`). `INT64_MAX` is not a multiple of 16, the padding would overflow, and the function returns `INT64_MAX`. `min` with the remaining count then selects the remaining count. The step is not a reduced capacity. `goon` continues while the match count is below `INT64_MAX`.

So `-k 0` does not install a finite target-limit capacity before or at the final truncation. `-k 25` does.

### More than one block

`blocked_processing` is set when the database is not exhausted in the first block (`src/run/double_indexed.cpp:441`). The join gate is `src/run/double_indexed.cpp:514`. The non-multiprocessing call is `join_blocks` at `src/run/double_indexed.cpp:572–574`, defined at `src/output/join_blocks.cpp:337`, which reaches `join_query` at `src/output/join_blocks.cpp:319`. `GlobalCulling` then stops after `K` targets in join-heap order (`src/output/join_blocks.cpp:222`, `src/output/target_culling.cpp:26–27`, `src/output/target_culling.h:84`). That heap is one record per block cursor, not a heap of size `K` (`src/output/join_blocks.cpp:177`). The stop is a final-output truncation of records that per-block culling has already reduced. A single block that reaches `db->eof()` does not join; its last truncation is `src/align/extend.cpp:351`.

## The keys

The cut at `src/align/extend.cpp:341` sorts with `Target::comp_evalue` (`src/align/target.h:124–130`, selected at `src/align/culling.cpp:92–93`):

1. `filter_evalue` ascending
2. `filter_score` descending
3. `block_id` ascending

`filter_evalue` / `filter_score` on that object come from `Target::add_hit` (`src/align/target.h:105–112`), called from the first swipe (`src/align/gapped_score.cpp:233`). The update condition is `l.back().score > filter_score`. The source comment on that line is `should be evalue`. An equal score does not replace the stored e-value. `Target::inner_culling` with the default `max_hsps == 1` (`src/basic/config.cpp:298`) sorts and keeps one HSP and does not recompute `filter_evalue` (`src/align/culling.cpp:58–67`). Distinct `block_id`s make this comparator a total order on the targets it is given. The value it orders is the e-value stored by the strict score update, not the minimum e-value, and not the e-value of the HSP that `Hsp::operator<` would place first.

The last within-block truncation sorts with `Match::cmp_evalue` (`src/align/extend.h:70–75`, `src/align/culling.cpp:199–200`):

1. `filter_evalue` ascending
2. `filter_score` descending
3. `target_block_id` ascending

Those two fields are taken from `hsp.front()` after `Match::inner_culling` (`src/align/culling.cpp:79–85`). The HSP list is ordered by `Hsp::operator<` (`src/basic/match.h:199–202`):

1. `score` descending
2. `d_begin` ascending
3. `query_source_range.begin_` ascending

`std::list::sort` is stable. Two HSPs that tie on all three fields stay in swipe emission order. That residual order is not a named field. κ for the printed within-block list is therefore not fully named. The missing key is the tie-break after `(score, d_begin, query_source_range.begin_)`.

`generate_output` prints the match vector in that already-sorted order and does not sort again (`src/align/output.cpp:56–93`).

When blocks are joined, the order consumed by the final `K` stop is `JoinRecord::cmp_evalue` (`src/output/join_blocks.cpp:128–141`, used at `:177` and `:190`): worse e-value is less, then lower score is less, then the record with the larger `target_oid` is less (`db_precedence`, `src/output/join_blocks.cpp:138–141`). `same_subject_` forces same-subject records together. This is a different last key from `target_block_id`.

## Equality

`Out_K(q,E) = Top_K(κ, Out_∞(q,E))` does not hold by source for finite `K`.

`-k 0` is the source’s unlimited limit: `cfg.max_target_seqs = INT64_MAX`. Call that output `Out_∞` for this question. Its per-query membership is every seeded target that survives the first swipe’s `DBL_MAX` drop, the second swipe, the filters, and the `DBL_MAX` tail walk, with no finite count cap.

For finite `K` the membership decision is the prefix under `Target::comp_evalue` on the first-round `filter_evalue`, taken before the second swipe writes the `Match` key. The final comparator, `Match::cmp_evalue`, is applied only to that prefix (no-filter path), or the second swipe is stopped once `K` survivors exist (filter path). A target outside the prefix never receives the final key. The outer loop does not backfill. If the second round then invalidates one of the `K`, the reported list stays short of `K`.

That is enough. The two procedures do not compute the top `K` of one common key. Naming κ completely would not repair it. The HSP tie above means κ is not fully named either; the missing piece is the stable-sort residue after `src/basic/match.h:199–202`.

## Partition commutation

`Top_K(κ, ∪_i S_i) = Top_K(κ, ∪_i Top_K(κ, S_i))` is not obtained.

The identity needs a total order κ, no pruning before the final top-`K`, and a stated tie rule. The no-earlier-pruning assumption is false for finite `K` under `--no-ranking`: each block’s reported set is a `K`-prefix of the first-round key, not `Top_K` of that block’s unlimited output under the final key. A shard’s `-k K` output therefore does not contain every member of the global top `K` that lies in that shard. κ is also not fully named, because of the HSP tie above, and the join key’s last component is `target_oid` rather than `target_block_id`.

`-k 0` does not take that prefix. Whether unlimited output commutes with partitioning is not this question. Merge order is untouched here.

## Kill

`-k K` reaches a capacity before the final truncation under `--no-ranking`. The sites are `src/align/extend.cpp:341` with `src/align/culling.cpp:109` (filters absent) and `src/align/gapped_final.cpp:104–110` (filters present). Q1 fails. Only `-k 0` partitions. O1 stays open.

## Two-pass under θ_nr

θ_nr here is `THETA_NR` (`halo/contract.py:13–18`) with `-k` set to a finite `K`. The other flags stay: `--min-score 40`, `--motif-masking 0`, `-b 2.0`, `--comp-based-stats 1`, `--threads 2`, the twelve-column `--outfmt 6`, and `--no-ranking`. No binary was built or run. The section above left `--min-score` unset. This section does not replace it.

### Pipeline

For one query, the per-query path is

seeded targets —first swipe, report cutoff→ scored targets —π→ `Top_K(π, ·)` —second alignment→ —P→ print.

`--no-ranking` makes the ranking chunk the whole target list (`src/align/extend.cpp:117–118`), so the score sort at `:383–386` does not run. `have_filters` does not read `min_bit_score` (`src/align/extend.cpp:131–132`). With the identity and coverage filters unset and `--top` absent, `first_round_culling` is true (`:286`). The cut before the second alignment is `culling(aligned_targets, sort_only=false)` (`:341`). That sorts by `Target::comp_evalue` and erases from `output_range` (`src/align/culling.cpp:92–93`, `:187–191`, `:108–112`). The second alignment is the call at `:344`.

π is `Target::comp_evalue` (`src/align/target.h:124–130`):

1. `filter_evalue` ascending
2. `filter_score` descending
3. `block_id` ascending

The two fields are written by `Target::add_hit` from the first swipe (`src/align/gapped_score.cpp:233`, `src/align/target.h:105–112`). The update keeps the HSP with the strictly greater score. `filter_score` starts at 0 (`target.h:87`). The swipe emits an HSP only when `score > 0` and `report_cutoff` holds (`src/dp/swipe/banded_swipe.h:337–344`). Under `--min-score 40`, `report_cutoff` is `bitscore(score) >= 40` (`src/stats/score_matrix.cpp:238–241`, `:254–258`). A target that receives no HSP keeps `filter_evalue == DBL_MAX` and is removed before the sort (`src/align/gapped_score.cpp:238–239`). `Target::inner_culling` does not rewrite the two fields (`src/align/culling.cpp:58–67`). The diagonal-filter shortcut is off: `with_diag_filter` needs `hamming_ext` or a present `diag-filter-*` option (`src/align/ungapped.cpp:71`), and θ_nr sets neither. The default gapped-filter threshold is 0 (`src/search/setup.cpp:125`), so the test at `extend.cpp:238` does not run.

The e-value stored with that score is `ScoreMatrix::evalue(score, qlen, true_target_len)` (`banded_swipe.h:339–341`), which is `evaluer.evalue(...) * db_letters_ / subject_len` (`score_matrix.cpp:218–223`). `symmetrize_evalue` is false (`src/basic/config.cpp:319`; absent from `THETA_NR`). On one target the query length and the subject length are the same for every HSP, so equal scores give equal e-values. Emission order among tied scores does not change `(filter_evalue, filter_score)`. Distinct `block_id`s make π a total order. π has no unnamed residue.

P is that same `report_cutoff`, applied to the score the second swipe computes (`src/align/gapped_final.cpp:140`, `banded_swipe.h:342`). A target with no second-round HSP keeps `filter_evalue == DBL_MAX` (`src/align/extend.h:59–65`). `Match::add_hit` only splices the list (`:67–68`). `Match::inner_culling` writes the two fields only when the HSP list is non-empty (`src/align/culling.cpp:79–85`). `output_range` then drops the `DBL_MAX` tail (`culling.cpp:109–111`), from `culling(r)` at `gapped_final.cpp:149` and again at `extend.cpp:351`. `apply_filters` is not called. Its guard is an identity, coverage, self-hit, or cluster threshold (`culling.cpp:193–197`), and θ_nr sets none of those. `generate_output` prints the remaining vector and does not test the score (`src/align/output.cpp:56–93`).

`first_round_culling` makes the second alignment take the whole already-cut vector in one step (`gapped_final.cpp:108–110`). That vector has length at most `K`. The later `K` prefix does not remove a target whose second-round e-value is finite. The targets removed after the second alignment are the ones the second swipe did not emit.

### (a)

Yes, on a fixed reference, with the database letter count among the pinned globals. Given the windows that form the band, `filter_score` is the score of that band on `(q, e)`. `--comp-based-stats 1` is Hauser and does not adjust a target matrix (`src/stats/cbs.h:108–138`). The Hauser vector is built from the query sequence (`src/align/extend.cpp:84–88`). `filter_evalue` adds the two lengths and `db_letters_` (`score_matrix.cpp:223`). `block_id` is that target's index in the reference block (`target.h:129`, `:135`). The comparator does not read another target's sequence. In one search `db_letters_` is a common positive factor, so it cancels in every e-value comparison. The numeric value still uses the pin.

### (b)

Not obtained. An order-preserving reindexing preserves the `block_id` comparison, because the new indices keep the old relative order. This source does not show that `filter_score` and `filter_evalue` stay fixed when the reference is replaced by that subset. Both are the DP score on the windows, and equality of those windows is O1. This section does not decide O1.

### (c)

Yes. Membership in `Top_K(π, E)` is decided by the first-round score. The second swipe computes another score, on the band taken from the first HSP (`gapped_final.cpp:64–76`), and applies `report_cutoff` to that score (`banded_swipe.h:342`). A failure leaves `filter_evalue == DBL_MAX`, and `output_range` erases the target. The second alignment does not copy the first-round score forward. The target is then absent from the vector `generate_output` prints.

### (d)

No. `--min-score` is not a print-only switch. `report_cutoff` admits targets in the first swipe (`gapped_score.cpp:231–239`) and emits them in the second (`gapped_final.cpp:140`). Lowering it admits targets whose first-round bitscore was below 40. Those targets enter the list π sorts, so the input of the `K` cut changes. While `--min-score` is set, `report_cutoff` ignores `max_evalue` (`score_matrix.cpp:239–240`), so widening `--evalue` does not relax P. No later stage applies a separate score gate (`output.cpp:56–93`). No configuration keeps this π and this `K` cut and prints every target the second alignment was given.

### The condition

(a) holds on the reading above. (b) is not obtained. (d) does not hold. The two-pass condition is not obtained.

Beyond halo containment (L) and the pinned globals, the condition needs three premises that this source does not supply.

1. A θ↓ that changes only P, keeps π and the `K` cut, and returns every target that was handed to the second alignment. `--min-score` moves the first-round admission set. No other flag is a second-pass-only gate.
2. Equality of the windows, and therefore of `filter_score`, when π is recomputed on an order-preserving subset. That equality is O1.
3. For the second arrow, the second-round HSP of each recovered target has to be the HSP computed on `E`. That is the same window premise. The print order would then be `Match::cmp_evalue` (`src/align/extend.h:70–75`), whose last component is `target_block_id`. The block-id comparison is the part this source does show an order-preserving reindexing preserves.

The set identity that would have been available, had (b) and (d) held, is the ordinary one. If `C ⊆ E`, π is the same total order on both, and `Top_K(π, E) ⊆ C`, then `Top_K(π, C) = Top_K(π, E)`. A global top-`K` target that sits in a subset cannot be pushed out of that subset's top `K`: every target ranked ahead of it there is ranked ahead of it in `E`, and there are fewer than `K` of those. That identity is not reached. θ↓ is not in the source, and the recomputed scores are not shown to be the scores on `E`.

### Labels

`K_Q1` direct = KILL. `K_Q1` two-pass = KILL. O1 stays open. No shard was run.

## Discovery under θ^0

θ here is `THETA_NR` (`halo/contract.py:13–18`). That list already passes `-k 0`. θ^0 is the same list. `--min-score` stays 40. This route leaves P where it is and changes the cut. No binary was built or run. The sections above were not rewritten.

`Adm(q, E')` is the set of targets that receive a first-round HSP for which `report_cutoff` holds. `Pr_θ(q, E')` is the set `generate_output` prints. `Out_θ(q, E') = P(align_2(Top_K(π, Adm(q, E'))))`. Under `-k 0`, `cfg.max_target_seqs` is `INT64_MAX` (`src/output/output_format.cpp:243–244`), and the prefix at `src/align/culling.cpp:109` is the whole range. `Top_K` is that prefix.

### (e)

No. `Pr` under θ^0 is not `Adm` for every `E'`. An admitted target can fail the second-round cutoff.

The twelve columns set `QUERY_START | QUERY_END | TARGET_START | TARGET_END | IDENT | LENGTH | MISMATCHES | GAP_OPENINGS` (`src/output/blast_tab_format.cpp:47–66`). That is not `HspValues::COORDS` alone, so `flag_only` at `src/align/extend.cpp:283–285` is false and the first round is `HspValues::NONE`. `flag_all(NONE, hsp_values)` is false (`src/util/enum.h:77–81`), so `copy_all` is false (`src/align/gapped_final.cpp:86`). The first-round HSP is not returned in place of the second swipe.

The second swipe is the call at `src/align/gapped_final.cpp:140`. Its band is `hsp.d_begin`, `hsp.d_end` (`src/align/gapped_final.cpp:69–75`). `report_cutoff` is applied to the score that swipe has just computed (`src/dp/swipe/banded_swipe.h:338–342`), which is `bitscore(score) >= 40` while `--min-score` is set (`src/stats/score_matrix.cpp:238–241`). The test does not read `Target::filter_score`. A miss leaves the `Match` at `filter_evalue == DBL_MAX` (`src/align/extend.h:59–65`). `Match::add_hit` only splices the list (`:67–68`). `Match::inner_culling` writes the two fields only when the HSP list is non-empty (`src/align/culling.cpp:79–85`). `output_range` then erases the `DBL_MAX` tail (`src/align/culling.cpp:109–111`), from `culling(r)` at `src/align/gapped_final.cpp:149` and again at `src/align/extend.cpp:351`. `generate_output` prints what remains (`src/align/output.cpp:56–59`).

The same cutoff is reached on a different DP when the band’s cell count exceeds `max_swipe_dp`, whose default is `1000000` (`src/basic/config.cpp:608`). The twelve-column value set equals `NO_TRACEBACK` (`src/dp/swipe/swipe_wrapper.cpp:73`). `bin` then adds `SCORE_BINS` (`:90–94`). Those HSPs are collected in `out_tmp` and are not returned from the forward pass (`:460–468`). `recompute_reversed` builds a target cut at `subject_range.end_` and a reversed band (`:377–387`) and calls `swipe` again. That call applies `report_cutoff` to the reverse score. `-k 0` does not skip either call. The cutoff does not read `K`.

The target that misses is still in `Adm`. Under θ^0 the first-round prefix is the whole admitted range, so `align` at `src/align/extend.cpp:344` receives it. It occupies a place in `Top_K(π, Adm)`. It is not in `Pr`. There is no scarce seat inside θ^0 and no backfill to perform: the prefix was already everyone. The place it occupies is membership of the set the sandwich’s `Top_K` is applied to.

That membership is what the sandwich uses. The first sentence sets `C_q` equal to `Adm(q, E)`, and defines `C_q` as the union of `Pr` under θ^0. The missed target is on the right-hand side and on neither side of any shard’s `Pr`. The equality is false for any reference on which the second swipe emits nothing. The middle sentence then takes `Top_K` of `Adm` on `C_q` union the halo of `C_q`. Under θ^0 that `Top_K` is the admitted set of the replay reference. The missed target is not in `C_q`, and the halo named there is the halo of the printed set. `Adm(q, E)` contains the target. The two prefixes differ by that target. The last sentence, equality of the two `Out`s, is not reached.

### (f)

π is `Target::comp_evalue` (`src/align/target.h:124–130`):

1. `filter_evalue` ascending
2. `filter_score` descending
3. `block_id` ascending

That is the whole tie-break. `Target::add_hit` replaces the stored pair only when `score > filter_score` (`src/align/target.h:105–112`), and `filter_score` starts at 0 (`:87`). `Target::inner_culling` does not write either field (`src/align/culling.cpp:58–67`). On one target the query length and the subject length are fixed, so equal scores give equal e-values (`src/stats/score_matrix.cpp:218–223`, `symmetrize_evalue` off). The stable residue after `Hsp::operator<` (`src/basic/match.h:199–202`) does not move this key. Distinct `block_id`s make π a total order on the targets it is given.

For an order-preserving subset `C` of `E`, the equivalence

`e ≺_{π,E} e'  iff  e ≺_{π,C} e'` for all `e, e'` in `C`

is not obtained.

An order-preserving reindex preserves the `block_id` comparison. Inside one search `db_letters_` is a common positive factor (`src/stats/score_matrix.cpp:223`) and cancels in every e-value comparison, so a different letter count on `C` does not by itself change the inequality. The comparison that remains is the comparison of the two scores. Those scores are the DP scores on the windows. This source does not show that the windows, and therefore `filter_score` and `filter_evalue`, are the values computed on `E`.

That window equality is what was missing when (b) was not obtained. The comparator was already fully named. This source still does not show the windows. The equality stays O1.

### (g)

No other per-query cap removes an admitted target under θ^0.

The frequent-seed mask drops seeds whose count exceeds `mean + freq_sd * sd` (`src/data/frequent_seeds.cpp:105`). Default sensitivity uses `freq_sd` 50 (`src/search/setup.cpp:121`, installed at `:558`). The ungapped gate returns a score cutoff from `ungapped_evalue` (`src/search/stage2.h:43–54`); the same sensitivity sets that value to `10000` (`src/search/setup.cpp:123`). The gapped filter stays off: its threshold is 0 (`src/search/setup.cpp:125`) and the test at `src/align/extend.cpp:238` does not run. Each of these acts before a first-round HSP exists. A target they remove is not in `Adm`. None of them deletes a target that already has a passing first-round HSP.

`--max-hsps` defaults to 1 (`src/basic/config.cpp:298`). `Target::inner_culling` keeps one HSP on `best_context` and clears the other frames (`src/align/culling.cpp:58–67`). The target stays in the admitted vector.

`--no-ranking` makes `ranking_chunk_size` return `target_count` at `src/align/extend.cpp:117–118`, before the read of `ext_chunk_size` at `:119` and before the `K`-sized formula at `:127`. θ^0 does not pass `--ext-chunk-size`. The chunk end is `cend`. The `while` at `:280` is not entered. `ranking_terminate`, which is where `target_hard_cap` is read (`:149`), is not called, because the next-chunk test is `i0 < cend` (`:336`) and `i0` is already `cend`. The outer guard at `:346` compares against the raw option, which is 0, so `matches.size() < 0` is false. One pass covers every target score. Extension chunking does not remove an admitted target, and `--ext-chunk-size` is not a cap on this path.

### The chain

(a) stands as already read: on one fixed reference, with the database letter count among the pinned globals. (e) does not hold. (f) is not obtained. (g) holds. The hypothesis that all four hold is false. The chain is not obtained.

Beyond halo containment (L) and the pinned globals, the chain needs four further premises.

1. `Pr` under θ^0 of `(q, E_s ∪ halo(E_s))` equals `Adm` of that same reference, for each shard, so the union of the printed sets can equal `Adm(q, E)`. The second cutoff removes admitted targets. This premise is not in the source.
2. The precedence equivalence in (f): the windows, and therefore `filter_score` and `filter_evalue`, stay the values computed on `E` when π is evaluated on an order-preserving subset. This premise is O1. It is not in the source.
3. `Top_K(π, Adm(q, E))` is contained in the admitted set of `C_q` union the halo of `C_q`. The unprinted target is a member of the left-hand side and is not a member of `C_q`. The halo in the formula is the halo of the printed set. (L) does not put the unprinted target back. This premise is not in the source.
4. For each target that both sides print, the second-round HSP on the replay reference is the HSP computed on `E`. That is the same window premise. The assigned `K_Q2` one-run pass says that one run prints the rows of `q` from one `extend`, in `Match::cmp_evalue` order, and it withholds byte equality with an unpartitioned stock run. It does not supply this premise.

(g) is the premise that is in the source. It does not supply (1)–(4). The replay of the final rows stays one run per query group, under that one-run pass. No shard was run.

### Label

`K_Q1^{k0}` = KILL. θ^0 prints `Pr`, and `Pr` is the admitted set after a second cutoff the first cutoff does not decide. The sandwich’s identification of that printed union with `Adm(q, E)` is false, and the unprinted target remains inside `Top_K(π, Adm)`. This is a reading of the source. It is not a measurement. O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open.
