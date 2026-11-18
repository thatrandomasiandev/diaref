# EXPLORATORY_INDEXED_PROFILE

Job 14328870, commit `0543582`, completed in 3:03 on `a02-03` (EPYC 7513, 8 CPUs, 16 GB, not exclusive). Exit 0. Record: `carc/perf/results/p3-14328870.json`. Driver SHA-256 `d8318a42…`, spec SHA-256 `87d895fd…`. This is not a speedup.

Job 14327132 added a constructed tail onto `commit`, so its residual was identically zero. That figure is not used here.

The node was shared. At the start of the run the queue on `a02-03` included eight 1-CPU jobs, one 4-CPU job, one 16-CPU job, and two other 8-CPU jobs.

## Elapsed times

The timing set is the three minimal runs. Bare, count, and detailed are separate.

| Run | T_U (s) | T_complete (s) |
|---|---:|---:|
| bare | 20.725 | 20.899 |
| min1 | 16.059 | 16.229 |
| min2 | 20.361 | 20.532 |
| min3 | 15.938 | 16.111 |
| median of min1–min3 | 16.059 | 16.229 |
| count | 39.105 | 39.276 |
| detailed | 41.160 | 41.336 |

`T_U` is the indexed `total_s`. It stops before `status.json`. `T_complete` is the wall around the `update()` call. The median elapsed time is 16.229 s, the middle of the three minimal complete walls. The median `T_U` is 16.059 s. Component medians are not added.

`T_complete − T_U` is 0.170, 0.172, and 0.173 s. That difference is the work outside `T_U`: directory creation before the internal timer, and the `status.json` write after it. The two were not timed apart.

P0 scored `T* = 21.924 / 3 = 7.308` s against the outer wall of `halo.update`, which includes the status write. The indexed `total_s` does not. The target below uses `T_complete`. On the median repetition the two boundaries differ by 0.170 s.

## Residual

`epsilon = T_U − sum(categories)`. The categories are spans taken from `perf_counter` boundaries. Nothing was added to force the sum up to `T_U`. `unassigned_s` is 0 on every minimal run: every inter-stage gap was assigned. The residual is the time inside `T_U` and outside the window from the first stage entry to the last stage exit.

| | min1 | min2 | min3 |
|---|---:|---:|---:|
| category sum | 15.855 | 20.070 | 15.732 |
| epsilon | 0.204 | 0.291 | 0.206 |
| T_U | 16.059 | 20.361 | 15.938 |

Adding epsilon to the category sum returns `T_U` by subtraction. That is an identity, not evidence that the remainder has been attributed. The pre-registered 0.050 s bound is missed on all three runs, and on the detailed pass (0.230 s). `delta_s` and `delta_b` are about −0.08 ms. The same-clock stage check is 0. Outputs were kept. `closure_ok` is false because of epsilon.

The source places the snap path before `load`, and the status dict after `publish` and before `total_s`, in that window. This run does not split those two.

## Categories

| Category | min1 | min2 | min3 |
|---|---:|---:|---:|
| validation/load | 1.017 | 1.015 | 1.021 |
| scan | 2.858 | 2.908 | 2.886 |
| selection | 1.725 | 1.713 | 1.750 |
| prepare | 0.569 | 0.572 | 0.585 |
| b_d | 0.154 | 0.154 | 0.156 |
| s_d | 1.673 | 1.637 | 1.634 |
| b_r | 0.325 | 0.320 | 0.356 |
| s_r | 4.611 | 4.628 | 4.640 |
| filter/output | 0.792 | 0.563 | 0.534 |
| next index | 1.844 | 5.448 | 1.671 |
| commit | 0.286 | 1.112 | 0.498 |

Subprocess walls match those four diamond rows to 0.1 ms. DIAMOND printed `Total time` for the searches only: discovery 1.666 / 1.630 / 1.627 s against subprocess 1.673 / 1.637 / 1.634 s, replay 4.604 / 4.619 / 4.632 s against 4.611 / 4.628 / 4.640 s. `makedb` printed no total. The subprocess walls are not in the category sum.

Replay search stays at 4.61–4.64 s on the repetition whose next-index slice jumps to 5.448 s. That jump, and min2's 1.112 s commit, sit on the shared disk. The other two next-index slices are 1.844 s and 1.671 s.

## Counts and repeated hashes

The counting pass, not the median, recorded 1,131,018 `sigma` calls, 575,748 `entry_hash` calls, 2 parses, 1 gzip decompress, 1 index serialization, 2 index loads, 3 fsyncs, 3 renames, and 1 completion check. The new release was read twice (93,801,562 bytes each time). The new index was read three times.

On the detailed pass the five file readbacks plus the body hash inside the provisional load sum to 0.084 s. The provisional `load_index` wall on that pass is 3.770 s. The detailed `T_U` is 41.160 s, 25.101 s above the minimal median, so those durations stay diagnostic. Subtracting 3.833 s from a minimal `T_complete` is stored in the JSON and is not a predicted runtime: 3.770 s is already larger than the 1.67–1.84 s next-index slices on min1 and min3.

## Budget, on T_complete

| | min1 | min2 | min3 |
|---|---:|---:|---:|
| current | 16.229 | 20.532 | 16.111 |
| selection set to zero | 14.504 | 18.819 | 14.361 |
| replay required if the rest stayed | −4.310 | −8.596 | −4.163 |

A negative required replay means the rest of that repetition is already above 7.308 s. On the median repetition the rest is 11.618 s.

## Correctness

Every indexed update and the maintained update matched the qualified m8, the three subset FASTAs, and the next index. `delta`, `removed`, and `n_rec` are 10239, 9118, and 16855. Tripwire is 0. The marker validated. Candidate pairs: 107,092, one digest across the indexed runs and `halo.update`. Discovery FASTA 42,417 entries. Replay FASTA 92,582, of which 75,284 are candidate subjects and 17,298 are the halo. Queries with candidates: 869. Protected source hashes were unchanged.

The minimal median is 4.665 s under the bare wall. The bare run is the first and the slow one; the wrappers are not a measured slowdown. The three minimal runs stay the timing set.

## Rank

No row below is a measured saving. Each ceiling is the stable size of the term that candidate would have to shrink. min2's publication spike is not one of those sizes.

1. Query grouping. Replay search is 4.61–4.64 s on all three runs, including the run whose index publication moved by several seconds. Of 92,582 replay entries, 75,284 are the candidate subjects.

2. Frontier invalidation. Selection is 1.71–1.75 s. Setting it to zero leaves every complete wall above 14 s. The replay halo is 17,298 of 92,582 entries.

3. Efficient index publication. The repeated file and body hashes are 0.084 s. The stable next-index slices are 1.671 s and 1.844 s. The 5.448 s slice is one repetition on a shared disk.

4. Fused scanning. The scan is 2.86–2.91 s of one parse and 575,748 entry hashes. The extra observation is the second read of the same 93,801,562 bytes.

Removing replay search on the median repetition leaves 11.618 s against 7.308 s.
