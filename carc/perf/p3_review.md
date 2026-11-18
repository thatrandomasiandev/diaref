# Independent review: qualified indexed-update accounting

Read-only review of the qualified Halo indexed update, job 14322894. Accounting sources: `halo/ri_update.py` `update` (the whole function), `engineering/fast_update.py` `Stages` (lines 158–168), `halo/update.py` `sha256` and `run_diamond` (lines 34–44), `carc/ri/RESULT.md`, and the W1 stage record in `carc/ri/results/qualify-14322894.json`. The driver review uses `carc/perf/p3_profile.py` and `carc/perf/P3_SPEC.md`. No code was run. No job was submitted.

## Published identity

`T_U` is `status["total_s"]` on the published W1 update: 16.158741315826774 s (`qualify-14322894.json`, `w1.T_U_s`; `RESULT.md`).

`Stages` keeps one float per name and adds on every exit (`st.t[stage] += …`). The qualified record has the eleven names below. Repeated visits are already summed into those names: two `select`, two `halo`, two `write`, two `build`, two `search`, two `filter`, and one each of `load`, `scan`, `query`, `selection`, and `publish`. On the path with a non-empty `rep_idx` that is seventeen `with S(...)` entries and eleven buckets. This run took that path: `RESULT.md` states that `search` adds discovery and replay.

| Stage | Seconds | In the five-term sum |
|---|---:|---|
| load | 1.0083560729399323 | yes |
| scan | 2.9565890515223145 | yes |
| query | 0.017542026937007904 | no |
| selection | 1.717920608818531 | yes |
| select | 0.37155475188046694 | no |
| halo | 0.0587493721395731 | no |
| write | 0.13229046389460564 | no |
| build | 0.5476760286837816 | no |
| search | 6.52512576803565 | yes |
| filter | 0.11266501806676388 | no |
| publish | 2.511506455950439 | yes |

The eleven buckets sum to 15.959975618869 s. The remainder of `T_U` is 0.198765696958 s. That remainder is inside `total_s` and outside every `with S(...)` body.

load + scan + selection + search + publish = 14.719497957267 s. `T_U` minus that sum is 1.439243358560 s. The six omitted buckets (query, select, halo, write, build, filter) sum to 1.240477661602 s. Omitted buckets plus the 0.198765696958 s gap equal 1.439243358560 s. That is the timer identity already stored. It is not a second measurement, and it is not a cause.

## What sits in the six omitted buckets

Each name below is the accumulated bucket, both visits where the function enters twice.

**query** (lines 148–152). `ri_format.capture` of the query, the cache `query_sha256` comparison, and `check_records(..., hashes=False)`. The query is not entry-hashed. The snapshot path `query_snap` is built after this block exits.

**select** (lines 157–162, then 182–197). First visit: `sel`, `sel_names`, `pos`, the new-release letter sum, and `q_letters`. Second visit: `delta_names`, `stable_ok`, the cache-file read, candidate assembly from the cache and from `discovered`, `used`, `used_names`, `qnames`, and `keep_q`.

**halo** (lines 163–164, then 198–200). First visit: discovery halo over the new release (`disc_idx`). Second visit: query halo and replay halo (`qh`, `rep_idx`).

**write** (lines 166–167, then 201–204). First visit: `P_disc.faa`. Second visit: `P_q.faa` and `P_rep.faa`.

**build** (lines 169–170, then 209–210). Both `makedb` calls, `U.run_diamond` on `P_disc` and, because `rep_idx` is non-empty, on `P_rep`. The child, the stderr write when a log path is passed, and the stderr decode are inside this bucket. These two calls pass no log path. Their stderr is still produced and decoded inside `run_diamond`, and then discarded by the caller, still inside the bucket.

**filter** (lines 179–181, then 224–228). First visit: the discovery m8 is read here (`P_disc.m8`) and kept when the subject is in `sel_names`. Second visit: the in-memory `raw_rows` are filtered to `keep_q` and `used_names`, and the tripwire and dropped-row counts are computed. The replay m8 file is not read in this bucket.

## What sits in the gap

`t0` is line 120, after `work.mkdir`, `Stages()`, and the initial status dict. `total_s` is line 322, `time.perf_counter() - t0`. The qualified run published, so the `except` at lines 312–320 did not run. Everything below is on that success path, after `t0`, and outside every stage body.

`Stages.__call__` builds a new context-manager class and returns it before `__enter__` starts the bucket clock ( `fast_update.py` lines 162–167). That construction sits in the gap before each of the seventeen entries. `__enter__` and `__exit__` themselves are the bucket boundaries.

Ungrouped statements in the same window:

- Line 122, before `load`: `snap = work / "snap"`.
- Lines 153–154, between `query` and `selection`: `query_snap`, and `P["I"] = True`.
- Line 165, between the first `halo` and the first `write`: `layouts = {}`.
- Line 223, between the replay m8 read and the second `filter`: `P["A"] = P["K"] = True`.

The operations that account for the gap as a real interval, rather than as clock noise, are the four below.

**`check_preconditions`, both call sites.** Discovery is unconditional at line 168, between the first `write` and the first `build`. Replay is lines 206–208, between the second `write` and the second `build`, inside `if rep_idx`. The function body (`halo/contract.py` lines 68–79) is three integer comparisons against the block bound and the 256 MiB algorithm bound. The letter sums in the argument lists are evaluated at these lines, before the call, and they are outside every bucket. Discovery walks `disc_idx`. Replay walks `rep_idx` and `rq_idx`. `q_letters` for discovery was already computed inside the first `select` visit.

**`check_log`, both call sites.** Discovery is line 178, between the first `search` and the first `filter`. Replay is line 218, between the second `search` and the `raw_rows` read. `check_log` (`contract.py` lines 85–110) splits the stderr string `run_diamond` already returned and checks block, algorithm, block size, and target-limit lines. It does not re-read the log file. The log-file write for the two blastp calls happened inside `run_diamond`, inside `search`.

**The replay m8 read.** Line 219, still inside `if rep_idx`, after replay `check_log` and before the second `filter`: `P_rep.m8` is read and split into `raw_rows`. That read is in the gap. The discovery m8 read is in `filter`, as stated above. The two m8 reads are not the same bucket.

**The status dict after `publish` and before `total_s`.** The `publish` block ends at line 275 with `load_completed`. Lines 276–311 then build the `PUBLISHED` status dict: the sorted `delta`, `n_rec`, and `removed` sets, the sorted candidate-pair list, sizes, layouts, and the operation counts. Line 321 then sets `status["stages_s"]`. Line 322 then reads `total_s`. Those two assignments are inside `T_U` and outside every stage. `load_completed`, the provisional read-back hashes, `encode_index`, and the renames are inside `publish`, not in this gap.

## Outside `T_U`

`work.mkdir` (line 113), the `Stages()` object, and the initial `REFUSED` status dict are before `t0`.

`status.json` is written at line 325, after `total_s` is stored at line 322. The bulk-key filter and that write are outside `T_U`. A failure of the write sets `status_json_error` on the returned dict and does not revise `total_s`. The qualified `T_U` does not contain the status-file write. An adjacent diagnostic may time that write on its own clock.

`RESULT.md` also places three other walls outside this `T_U`: building `I(E_0)` (3.6518376702442765 s), the pre-search `sigma` agreement check (4.586563415825367 s), stock of `E_0` (24.124494390562177 s), and the from-scratch rebuild used only to check the next index (3.998302960768342 s). Writing the next index is inside `publish`.

## Nested Diamond time

`sha256` (`update.py` lines 34–35) is `hashlib.sha256` of `Path.read_bytes()`. Inside this update it runs in `load` (binary, cache, live old file) and in `publish` (provisional m8, provisional index, provisional marker, and the two artifacts re-read by `load_completed`). Those reads are inside the five-term buckets. The in-memory hashes of the m8 payload, the index blob, and the marker bytes are also inside `publish`.

`run_diamond` (`update.py` lines 38–44) is one blocking `subprocess.run`. It has no timer of its own. The caller’s stage clock is already running. After the child exits, the function writes stderr to `log_path` when one was passed, then decodes stderr and returns that string. Both `makedb` calls are the `build` bucket. Both `blastp` calls are the `search` bucket. `check_log` runs only after `search` has exited.

DIAMOND’s `Total time = ` line is text on that stderr. For the two searches it is inside `P_disc.log` and `P_rep.log`, written before `run_diamond` returns, so it is already inside `search`. For the two `makedb` calls the same line, when DIAMOND prints it, is on the stderr `run_diamond` decodes inside `build`. Parsing the line after `update` returns observes a figure the stage wall already contains.

`T_U` already contains `build` and `search`, and those buckets already contain the four children. A breakdown may set an independent child clock beside the stage wall. Adding the four child walls, or the printed totals, into a sum that already contains the stage wall counts the children a second time. This review does not approve that addition.

The qualified search bucket, 6.52512576803565 s, is discovery blastp plus replay blastp on this run. It is the stage sum. It is not a pass threshold for another run, and it is not a term still missing from `T_U`.

The 0.198765696958 s gap is larger than a 0.050 s closure tolerance. It is the unstaged work listed above. A later partition of `total_s` has to assign that interval to categories. Closing the 0.199 s by adding subprocess walls or printed totals would double-count `build` and `search`. The production `entry_hash` loop is `bind_records`, inside `scan` (`ri_format.py` lines 118–136). The production `sigma` calls are `select_sets`, inside `selection` (`ri_format.py` lines 350–374): two calls on each retained entry, 1131018 on this run, and 575748 entry hashes. Those calls are already inside the five-term sum.

## Driver

`P3_SPEC.md` asks the new run to assign the eleven stage buckets and the outside-stage gap to disjoint categories whose sum is `T_U`, with `|epsilon|` at most 0.050 s, and to keep subprocess walls and DIAMOND’s `Total time = ` line out of that sum. `delta_s` and `delta_b` use the stage clocks. A closure miss is reported and does not by itself discard a correct output. The three minimal `T_U` values are the timing set. The preserved index and cache are reused.

### 1. Categories partition `total_s`, and the child clocks stay out

`partition` (`p3_profile.py` lines 168–217) fills `categories_s` from the stage intervals, the gaps between them, and one tail. `close_run` sets `epsilon_s = total_s - sum(categories_s)` (line 470). With every gap assigned and a non-negative tail, that sum is `total_s`: the staged pieces telescope to `last_exit - first_enter`, and the tail is `first_enter + total_s - last_exit`, which is the time before the first stage plus the time after `publish` until `total_s` is read.

The seventeen-entry W1 order is covered. `check_preconditions` sits in the `write`→`build` gap and goes to `prepare` (lines 67, 130–143). Both `check_log` calls and the replay `P_rep.m8` read sit in the `search`→`filter` gap and go to `filter_output` (line 68). The discovery m8 read stays inside the `filter` stage, which is also `filter_output`. `b_d`, `s_d`, `b_r`, and `s_r` receive the four stage intervals in call order (lines 186–191). The short gap after each `build`, before the following `search`, is filed with that build. It is the next context-manager construction, not a second copy of the child.

`subprocess_s` and `diamond_reported_s` are separate fields (lines 505–506). `diamond_internal` (lines 104–113) parses `Total time = ` from the stderr string in `close_run`, after `update` has returned. Neither field is added into `categories_s`.

`delta_s` is `(subprocess s_d + subprocess s_r) - stages_s["search"]`, and `delta_b` is the same subtraction against `stages_s["build"]` (lines 474–479). The basis string on line 509 says the same thing. The subtraction is the wrapper clock around `run_diamond` (lines 296–305), which starts after the stage `__enter__` and stops before the result dict is appended. That append is inside the stage and outside the subprocess interval, so the delta is not the stage clock minus itself. `same_clock_stage_minus_bucket_s` is a separate identity of the replaced `Stages` clock against `stages_s`. It is not `delta_s` or `delta_b`.

`closure_ok` requires `|epsilon_s| <= 0.050`, `|delta_s| <= 0.020`, and `|delta_b| <= 0.020` (lines 485–488), matching the spec’s “at most” tolerances. The qualified 0.198765696958 s gap is inside the categories above, not left as epsilon and not closed by adding the children.

The tail also contains the snap path before `load`. That slice is added to `commit` along with the status dict. It is the statement `snap = work / "snap"` and the first context-manager construction. The category sum still equals `total_s`.

### 2. Minimal repetitions, median, and the tracer

`Observe.install` (lines 250–261) on mode `minimal` installs the stage clock, the `run_diamond` wrapper, and the publish markers. It does not install `_io` or `_trace`. `sys.setprofile` is called only from `_trace` (line 459), and `_trace` runs only for modes `count` and `detailed`. On `count` the profiler increments call counts. The per-call `perf_counter` around `sigma`, `entry_hash`, and `read_fasta_fast` is gated on `mode == "detailed"` (lines 450–457).

The timing set is `min1`, `min2`, and `min3` (line 770). `median_T_U_s` is `statistics.median` of those three `T_U_s` values (lines 790–791). The bare run is the overhead control: `overhead_minimal_minus_bare_s = median - bare T_U` (line 792). Bare, count, and detailed are outside the median. No sum of component medians is formed. The per-repetition scenarios stay on that repetition’s own `T_U`.

### 3. Preserved index and cache

`main` reads `I0.idx`, `stock/S0.m8`, and `stock/S0.log` under `$HALO_ROOT/exploratory/ri-14322894/w1/` (lines 723–729). The indexed calls pass that index and that cache into `ri_update.update`. `meta_for` reads `S0.log` with `check_log` and does not call `stock`. The driver does not call `stock` or `build_index`. The pre-pass `read_fasta_fast` plus `nrec.selection` builds the set oracle the spec requires. The later `update.update` call is the maintained comparison on the same cache. Neither rebuilds the index.

### 4. Closure is recorded; output mismatches abort

`closure_ok` is stored on the minimal and detailed rows and summarized as `all_minimal_closures_ok` and `detailed_closure_ok` (lines 515, 815–816). Nothing raises because it is false. A correct output with a closure miss still finishes and is written.

`check_update` (lines 584–615) appends a problem for a non-`PUBLISHED` status, a non-zero tripwire, a `delta`, `n_rec`, or `removed` mismatch, a `sigma_calls` or entry-hash mismatch, an m8 digest or byte mismatch, a subset-FASTA or next-index byte mismatch, and a `load_completed` refusal. `one` raises on any problem (lines 701–702), `main` writes the partial payload, and the work directory is left in place. On `minimal` and `detailed`, a diamond-role sequence other than `b_d`, `s_d`, `b_r`, `s_r` is one of those problems (lines 692–695).

### 5. Publish split, and `status.json`

`split_publish` (lines 146–165) cuts the `publish` interval at three recorded instants: `encode_index`’s start, `load_index`’s return, and the `update_output.m8` rename’s start. The only `load_index` inside `publish` is the provisional index. The earlier load of `I0.idx` is outside that window.

- `filter_output` receives `encode_start - publish_start`: the m8 payload, its in-memory hash, the provisional m8 write, and the read-back hash. `encode_index` has not started.
- `next_index` receives `m8_rename_start - encode_start`. That includes `encode_index`, the provisional index write and read-back, `load_index`, and the identity and length comparison, the `if trip` branch, and the predicate assignments that sit between `load_index`’s return and the m8 rename. The tripwire count itself remains in the second `filter` stage.
- `commit` receives `publish_end - m8_rename_start`, which is the m8 rename, the index rename, the marker, and `load_completed`, and then the tail after `publish`, which is the in-timer status dict through the `total_s` read.

`outside_T_U_s` is the outer wall around the call minus `total_s` (line 499). `status.json` is written inside `update` after `total_s` and before the return, so it is outside `total_s` and inside that difference. The same difference also contains `work.mkdir` and the initial status object, which sit before the internal `t0`. Those setup statements are outside `total_s` as well. The category sum stops at `total_s` and does not include the status-file write.

### 6. The pinned functions are not replaced

`source_pins` (`ri_format.py` lines 75–90) is the SHA-256 of `inspect.getsource` for `read_fasta_fast`, `entry_hash`, `diamond_id`, `check_records`, and `nrec.sigma`. `encode_index` stores those pins (line 199). `_check_preamble` refuses a load when the header pin differs from the running function (lines 257–259). A wrapper installed in place of `ri_format.entry_hash`, `fast_update.read_fasta_fast`, or `nrec.sigma` would change `getsource` and make `load_index` of `I0.idx` refuse.

The driver’s replacements are `Stages.__call__`, `update.run_diamond`, `ri_format.encode_index`, `ri_format.load_index`, `os.replace`, `ri_update.load_completed`, and, on `count` and `detailed` only, `ri_update._fsync_write`, `Path.read_bytes`, `Path.read_text`, `update.sha256`, `hashlib.sha256`, and `gzip.decompress`. `entry_hash`, `read_fasta_fast`, and `nrec.sigma` are not among them. On `count` and `detailed` the profiler reads their `__code__` objects (lines 79–83, 441–442) and does not assign over the functions. `hashlib.sha256` is wrapped on those two modes; `source_pins` still hashes the original function source, and the wrapper returns the original digest, so the pin comparison is the comparison of the unwrapped functions.

## Blocking defects

No blocking defect.
