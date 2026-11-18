# EXPLORATORY_INDEXED_PROFILE

Job 14327132, commit `006b086`, completed in 3:02 on `a01-09` (EPYC 7513, 8 CPUs, 16 GB, not exclusive). Exit 0. Machine-readable record: `carc/perf/results/p3-14327132.json`. This is a profile of the qualified indexed update. It is not a speedup and not an optimization.

The node was shared. At the start of the run `squeue -w a01-09` showed eleven other jobs, including two 8-CPU jobs and one 4-CPU job. The driver's own `shared_node` field is empty because `squeue -w` was given the FQDN and rejected it. The queue listing above is the one taken while the job was running.

The three minimal repetitions are the timing set. Their walls are 17.151 s, 18.977 s, and 16.991 s. The median is the middle one, 17.151 s. Component medians are not added up. The uninstrumented run and the two diagnostic passes are outside that median.

## The 1.439 s figure

On job 14322894, `T_U` was 16.158741315826774 s. load + scan + selection + search + publish = 14.719497957267 s. The difference, 1.439243358560 s, is the six recorded buckets that sum left out (query, select, halo, write, build, filter = 1.240477661602 s) plus the 0.198765696958 s that sits inside `total_s` and outside every stage. This run assigns those intervals. It does not have to reproduce 6.525 s or 16.159 s.

## Closure

`epsilon = T_U - sum(categories)` is 0 on all three minimal repetitions and on the detailed pass. `unassigned_s` is 0. The same-clock check of each stage interval against `stages_s` is 0. `|delta_s|` and `|delta_b|` are about 0.1 ms, inside the 0.020 s tolerance fixed before the run. `delta_s` and `delta_b` are the subprocess walls minus `stages_s["search"]` and `stages_s["build"]`. They are not the stage clock minus itself.

DIAMOND printed `Total time = ` for the two searches and not for the two `makedb` calls. On the median repetition the printed discovery search is 1.649 s and the subprocess wall is 1.657 s; the printed replay search is 4.753 s and the subprocess wall is 4.762 s. Those are different clocks. The subprocess walls are not added into `T_U`.

`outside_T_U_s` is 0.175–0.235 s. That is the outer call minus `total_s`: directory creation before the internal timer, and `status.json` after it. It is not epsilon.

| Category | min1 (median wall) | min2 | min3 |
|---|---:|---:|---:|
| validation/load | 1.020 | 1.021 | 1.027 |
| scan | 3.000 | 2.975 | 2.938 |
| selection | 1.768 | 1.739 | 1.760 |
| prepare | 0.581 | 0.597 | 0.593 |
| b_d | 0.191 | 0.183 | 0.161 |
| s_d | 1.657 | 1.659 | 1.697 |
| b_r | 0.337 | 0.332 | 0.375 |
| s_r | 4.762 | 4.687 | 4.708 |
| filter/output | 1.572 | 2.468 | 1.156 |
| next index | 1.677 | 1.518 | 1.705 |
| commit | 0.587 | 1.798 | 0.870 |
| T_U | 17.151 | 18.977 | 16.991 |
| epsilon | 0 | 0 | 0 |
| delta_s | −0.00011 | −0.00012 | −0.00011 |
| delta_b | −0.00011 | −0.00010 | −0.00010 |

Subprocess walls on those three, in the same order: discovery build 0.191 / 0.183 / 0.161 s, discovery search 1.657 / 1.659 / 1.697 s, replay build 0.337 / 0.332 / 0.375 s, replay search 4.762 / 4.687 / 4.708 s.

The m8 slice inside filter/output, from the start of `publish` to `encode_index`, is 1.445 / 2.341 / 1.029 s. Commit is 0.389 / 1.515 / 0.668 s inside the publish block, and the category then adds the status dict. Those two slices move by about a second on the shared disk. The next-index slice, from `encode_index` through the provisional `load_index` and the identity comparison, stays at 1.677 / 1.518 / 1.705 s. The identity comparison after `load_index` returns is 0.011 s on every repetition.

## Scan and publication

The counting pass, not the median, saw one update do:

- 1,131,018 `sigma` calls and 575,748 `entry_hash` calls
- 2 parses, 1 gzip decompress (the new release; the query snapshot is `.faa`)
- 1 index serialization, 2 `load_index` calls, 3 fsyncs, 3 renames, 1 `load_completed`
- the new release read twice, 93,801,562 bytes each time: the capture, then the snapshot `new.gz`
- the new index read three times: `release_index.provisional` twice (73,801,734 bytes, the readback and `load_index`) and `release_index.idx` once (36,900,867 bytes)
- the m8 hashed in memory, read back as `update_output.provisional.m8`, and hashed again as `update_output.m8`
- the cache `S0.m8` read twice (the metadata hash and the candidate scan)

The detailed pass timed the file readbacks at 0.0063 s (provisional m8), 0.0261 s (provisional index), 0.0004 s (provisional marker), 0.0067 s (completed m8), and 0.0257 s (completed index). The body hash inside the provisional `load_index` was 0.0204 s. Those six are the repeated hashes. Their sum is 0.086 s. The in-memory hashes of the three payloads are the copies that have to stay if a readback is dropped; dropping a readback drops the check that the bytes just written match that hash.

`provisional_load_index` on the detailed pass was 3.859 s. The entire minimal next-index slice is 1.52–1.70 s and already includes serialization, the write, and that load. The 3.859 s figure is the profiler, not a cost on the timing repetitions. The pre-registered subtraction of 3.924 s from each minimal wall is stored in the JSON and is not a saving. It is larger than the slice it was meant to describe.

## Budget arithmetic

`T* = 21.924 / 3 = 7.308` s. These are per repetition. They are not a predicted runtime.

| | min1 | min2 | min3 |
|---|---:|---:|---:|
| current T_U | 17.151 | 18.977 | 16.991 |
| selection set to zero | 15.383 | 17.238 | 15.231 |
| replay search required if every other measured second stayed | −5.081 | −6.982 | −4.975 |

A negative required replay means the rest of that repetition is already above 7.308 s. On the median repetition the rest is 12.389 s.

What that rest contains, and what a later change cannot treat as free: validation/load (the live old-file hash and the old index load, 1.020 s), the new-release scan (2.938–3.000 s, one parse and one entry hash per new record), prepare (the candidate assembly, both halos, and the subset FASTAs, about 0.59 s), discovery build and search, replay build, the filter of the replay rows (the filter stage itself is 0.110 s), one serialization and one write of the next index, and the completion marker.

## Correctness

Every indexed update, the uninstrumented run, and the maintained update matched the qualified outputs: m8 SHA-256 `4a2dc9c1…`, the three subset FASTAs, and `release_index.idx` byte for byte; `delta`, `removed`, and `n_rec` equal to one `selection()` of the same releases and to the qualified cardinalities 10239, 9118, 16855; 1,131,018 signature calls; tripwire 0; `load_completed` accepted the marker. The candidate-set digest is `65deddf0…` on all six indexed runs and on `halo.update`. The qualified job did not keep the candidate list; the maintained run is the check that the set matches the contract. Protected source hashes were unchanged before and after.

`min1/status.json` records the set sizes for that same output: discovery FASTA 42,417 entries, replay FASTA 92,582, of which `U` is 75,284 and the replay halo is the other 17,298. Queries with candidates: 869. Query halo: 123. Candidate pairs: 107,092.

## Observer

The uninstrumented wall was 17.824 s. The minimal median minus that wall is −0.673 s, which crosses the 0.50 s materiality line because the first run was slower, not because the wrappers added time. The three minimal walls stay the timing set.

The counting pass took 39.952 s and the detailed pass 39.748 s, 22.596 s above the minimal median. `setprofile` on `sigma` and `entry_hash` is that gap. Both passes are diagnostic. Their stage walls, including the 3.859 s provisional load and the 9.017 s of profiled `sigma`, are not mixed into the median.

## Rank

No candidate below has a measured saving. The rank is the measured size of the term that candidate would have to shrink.

1. Query grouping. Replay search is 4.69–4.76 s, the largest stable term. Of the 92,582 replay entries, 75,284 are the candidate subjects and 17,298 are the halo. Grouping is the named candidate aimed at that search. Discovery search is a separate 1.66–1.70 s.

2. Frontier invalidation. The replay halo is 17,298 of 92,582 entries, so it is not most of replay search. Selection is a stable 1.74–1.77 s and is 1,131,018 signature calls, two per retained entry. Setting selection to zero still leaves every repetition above 15 s.

3. Efficient index publication. The stable slice is 1.52–1.70 s. The repeated file and body hashes are 0.086 s on the diagnostic pass. The second walk of the index is inside the slice and was not timed on the minimal clock; the diagnostic walk is larger than the slice and is not a cost to remove.

4. Fused scanning. The scan is 2.94–3.00 s. It is one parse and 575,748 entry hashes of the new release, which the next index is built from. The extra work visible here is the second read of those same 93,801,562 bytes.

Removing replay search entirely leaves 12.4 s on the median repetition. None of the four, taken as the whole of the term it can touch, is an account of a wall at 7.308 s.
