# Metadata and publication timing for the qualified indexed update

Exploratory partition of `total_s` in `halo/ri_update.update`. The qualified window is job 14322894, \(T_U = 16.158741315826774\,\mathrm{s}\) (`carc/ri/RESULT.md`). Its stage buckets are load, scan, query, selection, select, halo, write, build, search, filter, and publish. They sum to \(15.959975618869\,\mathrm{s}\). The other \(0.198765696958\,\mathrm{s}\) of \(T_U\) is outside every bucket.

## The five-term sum

load + scan + selection + search + publish omits query, select, halo, write, build, and filter. The profile reports the partition below, per repetition. It does not report that five-term sum as \(T_U\).

## Partition of `total_s`

\(T_U\) starts at `t0 = time.perf_counter()` and ends at the assignment of `total_s`. `work.mkdir`, `Stages()`, and the initial status dict are before `t0`. This partition is the published path. On a refusal, the handler and `_discard` run before the stamp; that path is outside this split.

Each term is the sum of its spans. Spans of different terms are disjoint. The window is these seven terms plus the qualified `build` bucket and the qualified `search` bucket:

\[
T_U = \text{validation/load} + \text{scan} + \text{selection} + \text{prepare} + \text{build} + \text{search} + \text{filter/output} + \text{next index} + \text{commit}.
\]

**validation/load.** The `load` stage and the `query` stage, then `query_snap` and `P["I"] = True`. Inside `load`: `U.sha256` of the binary, the cache, and the old FASTA; the θ and cache-metadata checks; `verify_facts`; `load_index` of the maintained index. Inside `query`: `capture` of the query, the query-digest check, and `check_records(..., hashes=False)`. The binary, cache, and old-file hashes are the first hashes of those files in the update.

**scan.** The `scan` stage: `capture` of the new release and `bind_records`. One read, one file hash, the snapshot, `read_fasta_fast`, `check_records(..., hashes=False)`, and one `entry_hash` per new record.

**selection.** The `selection` stage: `select_sets` only. Both `sigma` calls on every retained entry, the new-digest set, and `removed` are inside that one wall.

**prepare.** Both `select` stages, both `halo` stages, and both `write` stages. Also the empty `layouts` dict, discovery `check_preconditions` (between the discovery FASTA write and discovery `build`), and replay `check_preconditions` when `rep_idx` is non-empty (between the replay FASTA writes and replay `build`). The first `select` stage builds the retained names, the id-to-index map, and the letter totals. The second builds the stable names and the cache/discovery candidate map, including `cache.read_text()`. The halo stages are the discovery halo, then the query halo and the replay halo. The write stages are `P_disc.faa`, then `P_q.faa` and `P_rep.faa`.

**build.** Both `makedb` calls. This is the qualified `build` bucket, discovery plus replay.

**search.** Both `blastp` calls. This is the qualified `search` bucket, discovery plus replay. `run_diamond` writes the log inside the stage. `check_log` runs after the stage returns.

**filter/output.** Both `filter` stages. Both `check_log` calls. The replay read of `P_rep.m8` into `raw_rows`, or `raw_rows = []` when replay does not run. `P["A"] = P["K"] = True`. Inside `publish`, before `encode_index`: m8 serialization, the in-memory m8 SHA-256, the provisional m8 fsync, and `U.sha256` of that provisional file. The `if trip` check, which runs after the provisional index check and before the renames. The trip count is computed in the second `filter` stage. The discovery m8 is read inside the first `filter` stage.

**next index.** `encode_index` of the scan arrays, the in-memory blob hash, the provisional index fsync, `U.sha256` of that file, provisional `load_index`, and the identity and length comparison. `encode_index` packs arrays already in memory. Its body hash, header, and source pins stay inside this term.

**commit.** `P["tau0"]`, `P["completed"]`, and the predicate conjunction. The m8 rename and the index rename. The marker bytes, their in-memory hash, the provisional marker fsync and `U.sha256` readback, the marker rename, and `load_completed`. The status dict built after the `publish` block, then `status["stages_s"]`. Both sit before `total_s`. The dict builds the sorted id lists and the sorted candidate pairs. `status.json` omits `candidates`, `delta_set`, `n_rec_set`, and `removed_set`. Building the dict is still inside this term.

`status.json` is written after `total_s` is assigned. That write is outside \(T_U\). `status_json_error`, if the write fails, is attached after the stamp and is outside \(T_U\).

The qualified `publish` bucket is divided among filter/output, next index, and commit. The status dict is in commit and outside that bucket. The qualified between-bucket gap lands in validation/load, prepare, filter/output, and commit.

## Nested times stay out of the sum

The nine terms are the only addends of \(T_U\). A span timed inside a term is a component of that term. Adding it again, or adding the qualified bucket that contains it, counts the same seconds twice. Discovery and replay are already summed inside halo, write, build, search, and filter.

Closure for one repetition is `total_s` minus the nine terms. That residual is the seams between spans. A residual the size of an omitted bucket means a span is missing from the nine. The median of a column is its own summary. The sum of column medians is a different calculation, and it is not the closure.

## Three repetitions

The profile is three repetitions. Each records the nine terms, `total_s`, and `closure_s`, and keeps the update's `stages_s`. The published summary is the median of each column. Those three repetitions carry no per-sigma timer. On each of them, selection is the `select_sets` wall. `sigma_calls` remains the count the update already returns.

## Publication rereads, diagnostic pass

These calls read bytes this update already hashed:

- `U.sha256` of `update_output.provisional.m8` reads the payload already hashed in memory.
- `U.sha256` of `release_index.provisional` reads the blob already hashed in memory.
- Provisional `load_index` reads that file and hashes the body already hashed in `encode_index` as `body_sha256`.
- `U.sha256` of `completion.provisional` reads the marker bytes already hashed in memory.
- `load_completed` hashes the renamed `update_output.m8` and the renamed `release_index.idx`. Those are the same bytes as the two provisional file hashes.

The in-memory blob hash stays in the next-index term. It hashes a buffer that already contains the hashed body, and it does so before the file is read back.

A separate diagnostic pass times the six rereads: provisional m8, provisional index, provisional index body, provisional marker, completed m8, and completed index. Each is nested in filter/output, next index, or commit. The pass stores them under their own keys and their own repetition id. They are absent from the three medians, absent from the nine-term sum, and absent from any comparison with \(T_U\). The pass measures the rereads. It claims no saving from them.

## Keys

Per profile repetition: `validation_load_s`, `scan_s`, `selection_s`, `prepare_s`, `build_s`, `search_s`, `filter_output_s`, `next_index_s`, `commit_s`, `total_s`, `closure_s`, and `stages_s`. `scan_s`, `selection_s`, `build_s`, and `search_s` match those qualified buckets. `publish` does not have a key of its own.

Per diagnostic repetition: `reread_m8_provisional_s`, `reread_index_provisional_s`, `reread_index_body_s`, `reread_marker_provisional_s`, `reread_completed_m8_s`, `reread_completed_index_s`.
