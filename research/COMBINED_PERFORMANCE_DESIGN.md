# Combined performance design

Planning document. No new profile, qualification, or benchmark is authorized by this file. Full selection stays the default. Frontier stays opt-in.

This is performance engineering on the qualified indexed update. It is not a novelty claim, and it does not discharge O1, O8, or the undischarged global-dependency part of O6. Grouping reuses one sort key from TARE’s `plan_batches`. It does not reuse HMMER’s `-Z` pin, and it does not reopen TARE’s DIAMOND refusal.

## Checkpoints

| Record | Identity |
|---|---|
| Main, after the fast-forward | `dcd624d1930889e8e96f622c8f8be1131cc682e1` |
| Implementation of the frontier selector | `700d18b2a31fae5353c31195781c7a886f25150d` |
| Corrected P3 report | `70824a807195d9a5362777cd111630c31f1daab8`, job 14328870 |
| Frontier registration | `91c464247dda567a133dac93f6efc7b27df2b5b3` |
| Frontier result | `dcd624d1930889e8e96f622c8f8be1131cc682e1`, job 14332666 |
| Isolated clone | `/scratch1/jjt_373/halo-carc/frontier-qualify` at `91c4642` when last inspected |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805`, not updated |

`700d18b`, `70824a8`, and `91c4642` are ancestors of `dcd624d`. The fast-forward onto main added the registration and the result files. Unrelated untracked notes were left untracked. `selection="full"` is still the default argument of `ri_update.update`.

Preparation job 14345272 ran after qualification. It imported `ri_format` from the isolated snapshot and recorded the same `select_sets` digest the qualification job had already checked, `c1baebbd8512cb8bd5c8b848afde8dc187848b5fcadf28439476620e5dad8e85`. That match corroborates the source identity of the snapshot. It is not evidence that the pin was frozen before the run. The registration claim is commit `91c4642`, which was the clone’s revision when job 14332666 started, together with the pin comparison that job performed.

## What the measurements already say

P3’s timing set is the three minimal runs of job 14328870. The median complete wall is the middle one, 16.229 s. Component medians are not added. The budget below uses that one repetition’s own category times. The other two repetitions are the spread, not a second total.

On that repetition (`carc/perf/P3_RESULT.md`):

| Term on this repetition | Seconds |
|---|---:|
| validation/load | 1.017 |
| scan | 2.858 |
| selection | 1.725 |
| prepare | 0.569 |
| discovery build | 0.154 |
| discovery search | 1.673 |
| replay build | 0.325 |
| replay search | 4.611 |
| filter/output | 0.792 |
| next index | 1.844 |
| commit | 0.286 |
| epsilon, unassigned | 0.204 |
| `T_U` | 16.059 |
| outside `T_U` (mkdir and `status.json`) | 0.170 |
| `T_complete` | 16.229 |

The historical planning reference is \(21.924/3 = 7.308\) s. The miss on this repetition is \(16.229 - 7.308 = 8.921\) s. A later benchmark has to use a contemporaneous paired stock wall. 7.308 s is not that wall.

Setting replay search to zero on this repetition leaves 11.618 s. Grouping alone cannot meet 7.308 s. That subtraction is the P3 arithmetic. It is not a new experiment.

Setting the three metadata ceilings above one second to zero on this same repetition (validation 1.017, scan 2.858, next index 1.844) leaves 10.510 s. Metadata fusion alone cannot meet 7.308 s. Those three zeros are also impossible: the scan still has to decompress and hash 575,748 records, and the next index still has to be written, fsynced, and checked by `load_completed`.

Frontier qualification, job 14332666, matched the registered sets and output bytes. On that one shared-node run the full selector took 1.813 s and the frontier selector took 0.484 s. The selector difference is 1.329 s. Time outside selection was larger on the frontier update by about 1.907 s. The complete walls were 17.035 s and 16.457 s, frontier first. Those two facts are the whole comparison. They are not an end-to-end benefit and not an end-to-end harm. They are not subtracted from the P3 wall.

## Review resolution

The proposals are `research/perf/METADATA_DESIGN.md` and `research/perf/GROUPING_DESIGN.md`. The audit is `research/perf/CORRECTNESS_REVIEW.md`. This section is the decision. The proposal files are not rewritten.

**B1, adopted as a prohibition.** C1 would edit `read_fasta_fast` and `entry_hash`. Those two functions are among the five `source_pins` stored in every schema-1 header. Changing their source changes every new index and makes the current `I0.idx` fail `load_index` before any grouped replay runs. Digest equality does not detect a pin change. C1 is not in the implementation. The path read inside `read_fasta_fast` and the concatenation inside `entry_hash` stay. A second parser or a second hasher that is not the pinned function, while the pin still names the old function, is a provenance break and is also not in the implementation. Schema stays 1. No native encoder.

What remains of the metadata proposal is C2 and C3, and only where they do not change the five pin strings or the bytes of today’s `encode_index`. `_pack_body` and the m8 join are not pinned. C2b is not adopted until a split shows the provisional walk above 0.30 s. C4 and C5 are explicit non-changes: the old-index load order stays, and `load_completed` still hashes both durable files after the marker rename.

**B2, adopted as a formula correction.** The reference set is every subject in `cand`, including a key that is not a query id. `k = 1` builds the reference halo from that set. If that set is non-empty and the primary-query set is empty, the update still takes the current `if rep_idx` precondition and refuses on a zero query-letter count. The plan does not add a refusal the qualified path lacks, and it does not publish the empty m8 that a query-file-only union would publish. The `k = 1` gate includes one cache row and one discovery row whose query id is absent from the query file.

**One publication gate.** A combined run is accepted only when the grouping files, the index bytes, `body_sha256`, `next_index_sha256`, the marker, the m8 bytes, and the tripwire all match the oracle for that arm. Grouping’s FASTA list alone cannot clear a header-pin change. `k = 1` is the only replay compared with today’s single build and search. `k > 1` is a separate arm. Metadata stage boundaries are read on the `k = 1` arm.

**`S(k)` is an experiment score, not the adoption number.** Adoption uses `T_complete`, which still contains planning, both filters, every `write_fasta`, both precondition checks, both log checks, discovery, and publication, all before `durable` becomes true. `S(k)` may be reported beside it. A smaller `S(k)` inside a larger complete wall is a rejection.

Filter membership uses query ids and subject ids. Halo and FASTA order use original indexes. Each `C_q` stays in one group. Context rows are removed before the tripwire, including a primary query brought in by another group’s query halo. The duplicate-primary-query check sees only rows that survived that filter. Tripwire rows stay in the body. `--dbsize` stays the full new-release letter count. Threads stay 2 on `blastp` and 8 on `makedb`. Groups run one at a time.

## Dataflow that implementation is allowed to change

Owners below are the current functions. A change that moves a check to a different function has to keep the check.

| Work | Owner today | Allowed change |
|---|---|---|
| Old-file hash, cache hash, binary hash, `load_index` of `I0.idx` | `ri_update.update` in `S("load")` | None. C4 stands. |
| New-release read, parse, `check_records`, `entry_hash` | `capture`, `read_fasta_fast`, `bind_records` | None that edits the five pinned sources. The second read of the new release stays until a design exists that removes it without changing those sources. No such design is in the two notes. |
| Selection | `select_sets` or, if requested, `select_sets_frontier` | The argument stays `selection="full"` unless the caller passes `frontier`. |
| Group planning | none today | New code beside the replay block. It does not call `plan_batches`. It uses that function’s sort key and the slice formula in the grouping note. |
| Reference set | the `cand` comprehension in `ri_update.update` | Must remain every subject in `cand`. Grouping partitions primary queries, then unions their `C_q`, and also keeps any `cand` subject whose query id is outside the query file inside the `k = 1` reference set. For `k > 1` those orphan subjects stay with the same rule the `k = 1` oracle uses; they are not dropped. |
| Halos, FASTA, `makedb`, `blastp` | `halo`, `write_fasta`, the current replay block | Repeated once per group, sequentially, with the same radii, the same `--dbsize`, and the same thread counts. |
| Filter, tripwire, merge | the current filter | Context rows first. Tripwire on what remains. `k = 1` keeps tool order. `k > 1` emits primary queries in original index order and does not reorder hits inside a query. |
| Index pack and m8 bytes | `encode_index`, the publish join | C2 and C3 only if the file bytes match today’s output, including the five pin strings. |
| Marker and `load_completed` | `ri_update.update` | None. |

`T_complete` remains the wall around `update()`, from the work-directory creation through `status.json`. Nothing required moves before that creation or after that write.

## Grouping algorithm

Reuse from `tare/pipeline/acts/replay_batch.py`: the sort key only. Records with candidates are ordered by rarest candidate, then candidate id, then input position. Do not call `plan_batches`, `_best_chunk_size`, or `batch_cost`. Those pick a chunk size from a pair-scan model that ignores both halos. Do not call `merge_bodies`.

`k` is an input in `{1, 2, 4, 8}`. `k = 1` is the fallback. Slice `i` of the sorted primary queries is the half-open rank range \([(i \cdot n)//k,\ ((i+1)\cdot n)//k)\). FASTA order inside a group is original index order.

For each primary group \(G\):

\[
U_G = \bigcup_{q \in G} C_q,
\qquad
D_G = U_G \cup H_E(U_G),
\qquad
Q_G = G \cup H_Q(G).
\]

\(H_E\) and \(H_Q\) are `halo` on the original new-release list and the original query list, radii 16 and 32. Subjects that sit in `cand` under a key that is not a query id are part of the reference set the qualified replay already searches. `k = 1` includes them. Dropping them is the bug B2 names.

## Runtime budget

Every row is either a time from the 16.229 s repetition, a time from the separate frontier run, or an unmeasured range. Nothing here is a predicted total. In particular, the frontier selector time is not inserted into the P3 sum.

| Term | Evidence | Mechanism under consideration | Unavoidable | Unmeasured target | What rejects it |
|---|---|---|---|---|---|
| validation/load | 1.017 s on this repetition; 1.015–1.021 s on the three | none (C4) | the three provenance hashes, the index read, the body hash, the walk, `pos` | none adopted | a future sub-span above 0.30 s that is a repeated copy rather than those required steps |
| scan | 2.858 s; 2.86–2.91 s on the three | C1, rejected by B1 | one decompress, one UTF-8 normalization, identifier checks, 575,748 entry hashes, the pinned parser’s path read | the second read and the concatenated string, bounded by the whole bucket, **unmeasured** | any edit of a pinned source; or a later split in which each removable piece is at or below 0.30 s |
| selection | 1.725 s on this repetition. Separate run: full 1.813 s, frontier 0.484 s | frontier, already qualified, still opt-in | the frontier construction, 0.415 s of that 0.484 s | a paired repeat of the complete wall, **unmeasured** | using the 1.329 s selector gap as an end-to-end credit |
| planning | not separated; inside prepare 0.569 s or epsilon 0.204 s | one frequency count and one sort | the sort if grouping is on | the sort wall, **unmeasured**, expected to be small and not a path to 7.308 s | a planning wall that exceeds the replay-search movement already seen, 4.611–4.640 s is the search, not the sort |
| builds | discovery 0.154 s, replay 0.325 s on this repetition | `k` sequential `makedb` calls replace the one replay build | at least one discovery build and one replay build | the sum over `k`, **unmeasured**; `k` builds can exceed 0.325 s | a sum of replay builds larger than the ungrouped build by more than the 0.320–0.356 s spread, with no larger drop in search |
| searches | discovery 1.673 s, replay 4.611 s | grouping can change only the replay search | discovery stays one search of the full query file | replay search under `k` in `{2,4,8}`, **unmeasured** | no `k` reduces `T_complete`; or the only reduction of `S(k)` sits inside the 4.611–4.640 s movement |
| filter/merge | filter/output 0.792 s on this repetition | per-group filter plus a merge | the current filter at `k = 1` | extra filter and merge walls, **unmeasured** | a merge that changes within-query order, or a complete wall that grows by more than `S(k)` shrinks |
| index/publication | next index 1.844 s, commit 0.286 s, plus 0.170 s outside `T_U` | C2 and C3, byte-identical | the fsynced write, the pre-rename file hash, the marker, `load_completed` | copies inside the stable 1.67–1.84 s next-index slices, **unmeasured** | output bytes differ from today’s `encode_index`, a pin string changes, or the stable slices do not move by more than 0.30 s |
| other | prepare 0.569 s, epsilon 0.204 s | none | epsilon stays unassigned | none | folding epsilon into a renamed bucket and calling it explained |

### Margin under 7.308 s

There is no credible margin.

The impossible arithmetic that zeros scan, next index, and replay search together on this repetition leaves \(16.229 - 2.858 - 1.844 - 4.611 = 6.916\) s. That figure is 0.392 s under 7.308 s, and it assumes three zeros the designs themselves forbid: the scan’s decompress and entry hashes, the index write and `load_completed`, and a replay search over the candidate subjects. Putting any of that work back, even a few tenths of a second in each bucket, crosses 7.308 s. The figure is an accounting bound, not a forecast, and it is not a sum of medians from different runs.

The measured selector gap of 1.329 s is from another run and was accompanied by a 1.907 s increase outside selection. It is not available as a credit against the 8.921 s miss.

So the combined method, as specified, does not have a path to 7.308 s on the evidence in hand. The shortfall on the median repetition is 8.921 s. The largest single term a later measurement might shrink is replay search at 4.611 s, and removing that entire term still leaves 11.618 s.

A different approach would have to shrink the candidate-subject search itself, discovery and replay together (6.284 s on this repetition), or replace the search, not rearrange the halo around those subjects. 75,284 of 92,582 replay entries are candidate subjects. Grouping does not delete them. It can only re-slice them, and it can duplicate the ones that are shared. That approach is not designed here. Adjusting the buckets will not create the missing seconds.

## Ablations

One update function. Strategies are arguments, not copied engines. The historical `halo/update.py` stays frozen and remains the maintained oracle.

| Arm | Selection | Metadata | Grouping |
|---|---|---|---|
| 1 | full, the default | qualified publication | `k = 1`, after the B2 formula |
| 2 | frontier, opt-in | qualified publication | `k = 1` |
| 3 | full | C2 and C3 only | `k = 1` |
| 4 | full | qualified publication | `k` in `{2, 4, 8}` |
| 5 | the selection the caller passed | C2 and C3 | the `k` that arm 4 did not reject |

Arm 5 is not started unless arms 3 and 4 each survive their own kill test. Arm 2 is not the default.

## Implementation order

1. State the B2 reference set in the grouping code path, with the orphan-key fixture, before any `k > 1` search.
2. Add the strategy arguments on `ri_update.update` without editing `halo/update.py`, `contract.py`, `nrec.py`, `fast_update.py`, or the five pinned functions.
3. Implement C2 and C3 behind the metadata strategy. Byte-compare `encode_index` and the m8 with the qualified files before any timing run.
4. Implement the slice planner and the sequential group loop behind the grouping strategy. `k = 1` is the first execution of that loop.
5. Run the differential matrix below on Slurm. Do not time `k > 1` until `k = 1` matches.
6. Arm 5 only after arms 3 and 4 have each been accepted or killed on their own measurements.

## Differential qualification

Oracle for arms 1–3 and for `k = 1`: the qualified indexed update’s m8 SHA-256 `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`, the three subset FASTAs, the next index (36,900,867 bytes on the qualified new release), tripwire 0, all five predicates, and `load_completed`. Counts 10239 / 9118 / 16855. `I0.idx` must still load. The five pin strings in the new index must equal `inspect.getsource` of the unmodified functions.

Additional `k = 1` gate: a fixture with a `cand` key that is not a query id. The reference FASTA contains its subjects. An empty primary-query set with a non-empty reference set refuses, and does not publish.

Additional metadata gate: a body-hash mismatch on the provisional read still raises before either rename. A packer that matches itself and not today’s `encode_index` fails.

For `k` in `{2, 4, 8}`: the merged body and the tripwire match `k = 1`. Per-group FASTA files may differ. The index and the m8 bytes still match `k = 1`. A `k` that changes either fails that `k` only.

Frontier arm: the same output bytes as arm 1, `sigma_calls` 33730 against 1131018, and `selection` absent from the full status.

## Later benchmark

Not this task. When a run is separately authorized: three paired repetitions of stock and of the arm under test, same node class, same binary, same \(\theta_{nr}\), contemporaneous stock wall. The historical 21.924 s is context. Report `T_complete` for every arm. Report `S(k)` only as a component. Single runs stay descriptive.

## Stop or pivot

Stop C2/C3 if the stable next-index slices do not move by more than 0.30 s, or if any output byte or pin string changes.

Stop grouping if `k = 1` differs from the qualified replay, if the orphan-key fixture fails, if `k = 1` has the smallest `T_complete`, or if no `k` in `{2, 4, 8}` reduces `T_complete` by more than the replay-search movement already seen across the three P3 runs (4.611 s to 4.640 s). That movement is not a variance estimate. It is the bar already in the data for calling a change noise.

Do not continue to arm 5 after either kill.

If both ablations survive and the best paired `T_complete` is still above 7.308 s, stop this family. The remaining gap is the candidate-subject search plus the work the publication contract cannot drop. A later design has to attack that search directly. Another fusion of the same buckets is not that design.

## Recommendation

Implement the strategy seam, the B2 reference set, and the `k = 1` byte gate first. Implement C2 and C3 only as a byte-identical publication change with the five pinned sources untouched. Do not implement C1. Do not enable frontier by default. Do not treat arm 5 as the thing to build before arms 3 and 4 have been measured.

Do not expect the combination to reach 7.308 s. The median repetition is 8.921 s above that reference after a qualified index already exists, and the ceilings that grouping and metadata are allowed to touch do not cover that gap once the work those designs must keep is counted.
