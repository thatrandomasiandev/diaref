# EXPLORATORY_INDEXED_PROFILE

Reviewed driver `67d934e9f7200179266b008ab909eda95c9c726720152a35c206cbdae2a92b19` and spec `875363ac0ebe43fc96e53a0d42d28bde932500f081bdb45ef7bc0b3252738925` are commit `006b086`, the run of job 14327132. That driver added a constructed tail onto `commit`, so `epsilon` was identically zero. This file removes that tail. The hashes of the files that actually run are written into the result.

Profile of the qualified indexed update. Not a speedup and not an optimization run. Frozen files and `halo/ri_update.py` stay as they are. The driver only observes.

Checkpoint: job 14322894, result `carc/ri/results/qualify-14322894.json`, implementation hashes in `carc/ri/REGISTERED.json`. The old index, stock cache, stock log, m8, three subset FASTAs, and next index are the files still under `/scratch1/jjt_373/halo-carc/exploratory/ri-14322894/w1/`. This run reuses that index and that cache. It does not rebuild them.

## What the 1.439 s figure is

`T_U` is 16.158741315826774 s. The eleven recorded stage buckets sum to 15.959975618869 s. The difference, 0.198765696958 s, is time inside `total_s` and outside every `with S(...)` block.

load + scan + selection + search + publish = 14.719497957267 s. `T_U` minus that sum is 1.439243358560 s. The six buckets omitted from that sum are query, select, halo, write, build, and filter, and they sum to 1.240477661602 s. Adding the outside-bucket gap returns 1.439243358560 s. That is the arithmetic of the timers already stored. It is not a measured cause. The new run assigns every one of those intervals, and the gaps, to the categories below.

From the source, the gaps are `check_preconditions` (between `write` and `build`), `check_log` and the replay-m8 read (between `search` and `filter`), and the status dict built after `publish` returns and before `total_s` is read (`halo/ri_update.py` after the publish block). `status.json` is written after `total_s` and is outside `T_U`. It is timed only as an adjacent diagnostic.

## Partition

Top-level categories, disjoint, covering the window from the first stage entry through that instant plus `T_U`:

- `validation_load`: load stage, query stage, and the gaps around them
- `scan`: scan stage
- `selection`: selection stage
- `prepare`: both select, halo, and write stages, and both `check_preconditions` gaps
- `b_d`, `s_d`, `b_r`, `s_r`: the four stage intervals, identified by argv (`makedb`/`blastp` and `P_disc`/`P_rep`)
- `filter_output`: both filter stages, both search-to-filter gaps (both `check_log` calls and the replay m8 read), and the m8 work inside publish up to `encode_index`
- `next_index`: from `encode_index` through the provisional `load_index`, then the identity and length comparison that follows it. The `if trip` branch and the predicate assignments sit in that same slice; the tripwire count itself is computed in the second filter stage. Those few lines are not a separate clock
- `commit`: from the m8 rename through `load_completed`. The status dict built after `publish` and before `total_s` is not given a span.

`epsilon = T_U - sum(categories)`, where the categories are only spans read off `perf_counter` boundaries. The time before the first stage and the time after the last stage stay in `epsilon`. Adding `epsilon` back onto the category sum recovers `T_U` by subtraction. That identity is not evidence that the remainder has been attributed. A value above 0.050 s is recorded as a missed closure check and the run is kept.

`T_complete` is the wall around the `update()` call. It includes directory creation before `t0` and the `status.json` write after `total_s`. `T*` is scored on `T_complete`. P0 scored `T*` on the outer wall of `halo.update`, which includes that status write. The indexed `total_s` stops before the write.

Subprocess walls around `run_diamond`, and DIAMOND's `Total time = ` line, are nested. They are not added to `T_U`.

`delta_s = (subprocess s_d + subprocess s_r) - T_search` and `delta_b` the same way for builds. `T_search` and `T_build` are `stages_s["search"]` and `stages_s["build"]`, the stage clocks, not the subprocess clocks. Tolerance: `|delta_s|` and `|delta_b|` at most 0.020 s. DIAMOND's `Total time = ` line is parsed after `update` returns and is not part of either clock. The qualified 6.525 s search wall is not a threshold for this run.

## Passes, in order

1. One uninstrumented update. Overhead control. Not in the median.
2. Three minimally instrumented updates (stage trace, diamond subprocess timer, publish markers). Their `T_U` values are the timing set. Medians are of those three only. Component medians are not added to make a total.
3. One counting pass: full-file reads, bytes hashed, entry-hash calls, signature calls, index serializations, completion checks. No per-call timers on `sigma`.
4. One detailed pass: nested read, decompress, parse, hash, signature, and publication timers. Diagnostic. If its `T_U` differs from the minimal median by more than 0.50 s or 5 percent, it stays diagnostic.

Observer overhead is `median(minimal T_U) - uninstrumented T_U`. The same 0.50 s / 5 percent rule says whether that overhead is material. The three minimal repetitions stay the timing set either way.

## Correctness

Every update, including diagnostic ones: set equality of `delta`, `removed`, and `n_rec` with one `selection()` of the same releases (the oracle job 14322894 already matched), cardinalities 10239, 9118, 16855, signature calls 1131018, entry hashes 575748, byte-identical m8, three FASTAs, and next index against the preserved qualified directory, tripwire 0, and `load_completed` accepting the marker. A failure stops the job and keeps the directory.

## Counterfactual arithmetic, per minimal repetition

`T* = 21.924 / 3 = 7.308` s.

- current `T_complete`
- `T_complete - selection`, selection set to zero, an unattainable lower bound
- `T_complete` minus the detailed-pass time of these duplicate publication reads only: readback hash of the provisional m8, readback hash of the provisional index, readback hash of the provisional marker, provisional `load_index`, and the two `load_completed` rehashes. What remains is the live validation, the scan, selection, prepare, both searches, one filter, the in-memory hashes of the three payloads, the writes, the renames, the marker, and the `status.json` write. This subtraction is not a predicted runtime.
- replay required if every other measured second stayed: `T* - (T_complete - s_r)`. A negative value means the non-replay part is already above `T*`.

## Resources

One shared EPYC 7513, 8 CPUs, 16 GB, 45 minutes, account `biyik_1165`, partition `main`, no exclusive request. The job records whatever else is on the node.
