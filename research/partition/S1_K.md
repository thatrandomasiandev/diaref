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
