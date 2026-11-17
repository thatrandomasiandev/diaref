# SIMD alignment batching under θ_nr: source trace (DIAMOND v2.2.5, `6dc5717`)

**Scope.**
- Production executable `598df3d1…` (build 14307442): gcc 13.3.0, Release `-O3`, `STRICT_BAND` on, AVX2 dispatch.
  The AVX2 path was observed at run time (`carc/QUALIFICATION.md`).
- θ_nr = θ_CARC + `--no-ranking`, with `--threads 2`, CBS mode 1 (Hauser) and the default extension mode `banded-fast`.
- The output fields are qseqid, sseqid, pident, length, mismatch, gapopen, qstart, qend, sstart, send, evalue and
  bitscore. The HSP values requested are coordinates, IDENT, LENGTH, MISMATCHES and GAP_OPENINGS, with no
  TRANSCRIPT (`output/blast_tab_format.cpp:47–66`).

Line numbers refer to the pinned tree. **Source-established** marks behavior read from code. **Hypothesis**
marks what the code suggests but this trace does not prove. Observations are in `RESULT.md`.

## The property
`R(q,e | B, θ_nr)` is the content of the output row(s) for the pair (q, e) when e's DP task is processed in the
alignment batch B. The question is whether `R(q,e | B₁) = R(q,e | B₂)`, given equal focal records, transformed
contexts, initial per-pair alignment state and pinned globals.

## Batching layers (source-established)
| Layer | Where | Definition |
|---|---|---|
| L0 per-query target set | `align/extend.cpp:116–118, 270–346` | Under θ_nr, every seeded target of q is extended in **one** chunk (no ranking, no early stop) |
| L1 per-target stages | `align/gapped_filter.cpp:43–101`, `align/ungapped.cpp:65–190` | The gapped filter and the ungapped/chaining stage run **one target at a time**. SIMD in `scan_diags` is across diagonals of one target. `max_target_len` passed to `WorkTarget` is the constant 0 (`ungapped.cpp:164–168`) |
| L2 DP tasks and bins | `align/gapped_score.cpp:107–180, 182–234`; `dp/swipe/swipe_wrapper.cpp:75–102` | Each target becomes one or more DP tasks (one per band group of its approximate HSPs). Each task's bin is `bin(v, band, score, 0, dp_size, score_width, 0)` from **its own** band, chaining score, DP size and matrix width (0 under CBS 1). Bin = precision (`int8` < 255 ≤ `int16` < 65535 ≤ `int32`) + 3 × [dp_size > `max_swipe_dp` = 10⁶] |
| L3 rounds | `swipe_wrapper.cpp:446–470` | For each algorithm bin, score bins run in order 0, 1, 2. Round targets for bin k = the bin's own tasks **plus the tasks that overflowed at bin k−1** |
| L4 sort and lane batch | `swipe_wrapper.cpp:316–325, 137–149, 194–225`; `dp/dp.h:105–111` | Round targets are `std::sort`ed by (band / 24, cols / 400, left row) with no total order, then cut into consecutive groups of `CHANNELS` (AVX2: **int8 = 32, int16 = 16, int32 = 1**; `dp/score_vector_int8.h:403`, `score_vector_int16.h:540`, `score_vector.h:43`). Each group is one call of the lane kernel |
| L5 tasks | `swipe_wrapper.cpp:256–314`; `align/align.cpp:253` | With the alignment thread pool present, a round is split into tasks of ≥ `swipe_task_size` = 10⁸ DP cells (cut at multiples of CHANNELS). Task outputs are spliced in completion order |
| L6 reversed recomputation | `swipe_wrapper.cpp:364–444` | Bins 3–5 (big DP) report HSPs without coordinates in round 0, then recompute coordinates on reversed sequences in their own bins and batches. `STRICT_BAND` turns any overflow here into an exception (`:417–421`) |

## Dependency table
| Mechanism | Source | Inputs | Possible cross-target effect | Conclusion |
|---|---|---|---|---|
| Extension chunking / early stop | `extend.cpp:116–118, 336` | target count (θ_nr) | none under θ_nr | **Source-established** (θ_nr): a single chunk |
| Gapped filter | `gapped_filter.cpp:43–62` | the pair's seed hits, query profile, target sequence | none: per target | **Source-established**. Reads only the target's own residues in `[j0, j1)`. Whether `scan_diags` loads bytes beyond the target end is **not traced** (an O1 question, not batching) |
| Ungapped/chaining | `ungapped.cpp:65–147` | the pair's seed hits, sequences | none: per target; `max_target_len` = 0 | **Source-established** |
| Bin selection (precision, algorithm) | `swipe_wrapper.cpp:75–102`; `gapped_score.cpp:116–178` | the task's own band, chaining score, DP size, matrix width (0) | none: per task | **Source-established** |
| Round merge of overflowed tasks | `swipe_wrapper.cpp:450–465` | which tasks overflowed | changes the composition of the next bin's batches | Composition only. Effect on the focal task depends on lane isolation (below) |
| Sort order (lane batch membership, focal lane) | `swipe_wrapper.cpp:324`; `dp.h:105–111` | every task in the round | **yes**: membership and lane position depend on other tasks; the tie order is unspecified | Composition only. Effect depends on lane isolation |
| Shared band width and start row in a batch | `banded_swipe.h:202–224` | max band over the batch; min of `d_end − 1` | **yes**: the matrix geometry depends on companions | With `STRICT_BAND`, each lane's cells outside its own band are masked by `RangePartition` (`:211–223, 277–297`). Before its target starts, a lane reads `SUPER_HARD_MASK` (`target_iterator.h:104–122`). Finished lanes stop updating (`banded_swipe.h:315–328`). **Hypothesis:** each lane's DP equals its solo DP. The masked cells floor at the local-alignment zero rather than −∞, and their equivalence to a solo band edge is argued, not proven |
| Row-counter limit | `banded_swipe.h:206–207`; `cell_update.h:50` | max band in the batch | a companion could raise the batch band above `MAX_LEN` and throw | Unreachable: `bin()` sends every task with band ≥ 255 to int16 or above (`swipe_wrapper.cpp:91`), and `MAX_LEN(int8)` = 255. **Source-established** |
| Per-lane precision saturation and overflow | `banded_swipe.h:336–348` | the lane's best score, overflow statistics | none: decided per lane | **Source-established** per lane. The overflowed task is recomputed at the next precision. **Hypothesis:** an int8 result without saturation equals the int16 result |
| CBS matrix lanes (`cbs_mask`, `custom_matrix_16bit`) | `target_iterator.h:82–85, 160–166`; `banded_swipe.h:229–265` | per-target adjusted matrices | batch-level flag | **Inactive under θ**: CBS 1 = Hauser, so `adjust_matrix` returns `eDontAdjustMatrix` (`stats/cbs.cpp:94–96`) and no target has a matrix |
| `target_max_len` | `swipe_wrapper.cpp:412, 457`; `full_swipe.h:162` | max length over the round | read only by the full-matrix kernel | **Inactive** under `banded-fast` |
| Traceback | `banded_swipe.h:128–187` | the lane's trace masks, `max_col`, `max_band_row` | none: per channel. Throws "Traceback error" on inconsistency | **Source-established** per lane. Coordinates are given in the lane's own frame |
| Report cutoff, E-value | `banded_swipe.h:338–344` | the lane's score, qlen, target length, pinned dbsize | none | **Source-established** |
| Task splitting and output order | `swipe_wrapper.cpp:286–313` | DP cells per round | output-list order depends on scheduling | HSPs are re-attached per target (`gapped_score.cpp:232–233`). One target's HSPs are ordered by (score, `d_begin`, query start) (`basic/match.h:199–202`). Distinct DP tasks of one target have distinct bands. **Source-established**: no content effect |
| Per-target HSP choice (`--max-hsps 1`) | `align/culling.cpp:58–67`; `gapped_score.cpp:236–244` | the target's own HSPs | none | **Source-established** |
| Final row order | `extend.h:70–75`; ReorderQueue | e-value, score, block id | none from batching | O5, already traced |

## What changing database membership changes besides batching (so not attributed to batching)
- The focal target's block id. It is used only for tie-breaking in the final order (O5) and for indexing.
- The seed index and hash-join partition contents (stage 0/1). Hypothesis: these are per-pair, but this is part of O1.
- Database letters: pinned with `--dbsize`.
- Which other targets survive the gapped filter. Each filter decision is per target, but which tasks exist depends on
  them.

## Mechanism boundaries for the registered tests (from source, not invented)
- **Lane batch width L** (AVX2): int8 **32**, int16 **16**, int32 **1**. Tests use per-bin task counts of L−1, L and
  L+1.
- **Precision thresholds:**
  - chaining score or band reaching 255 (`UCHAR_MAX`) moves the task to int16;
  - `ungapped_score > cutoff_score_8bit` = 240 moves it to int16;
  - reaching 65535 (`USHRT_MAX`) moves it to int32.
- **Algorithm threshold:** `dp_size > max_swipe_dp` = 1,000,000 cells selects bins 3–5 (forward, then reversed
  recomputation).
- **Sort-key bins:** band / 24 and cols / 400 (`band_bin`, `col_bin`, `config.cpp:576–577`).
- **Task split:** ≥ 10⁸ DP cells per round (`swipe_task_size`).
