# R3 citation review

Opened every file:line citation in `research/phase2/CONTEXT_SOURCE.md` against `pilots/pilot1_halo/inputs/diamond-src`. `git rev-parse HEAD` there is `6dc57174369ba131d35a21db9735a48ac01e6610` (`v2.2.5`). `carc/context/driver.py` is absent, so the experiment review is not started. `carc/context/PREDICTION.md` was not reviewed as a finished protocol. No job was submitted.

## Blocking

`research/phase2/CONTEXT_SOURCE.md:13`. The note says `--freq-sd` requires `--freq-masking` at `src/basic/config.cpp:158–159`. Line 158 is `throw runtime_error("Invalid compression algorithm: " + compression);`. Line 159 is the closing brace of `Config::compressor()`. The requirement is a different file: `src/run/config.cpp:158` is `if (config.freq_sd_ != 0.0 && !config.freq_masking)` and line 159 throws `"--freq-sd requires --freq-masking."`. The option registration at `src/basic/config.cpp:426` is the multiplier, default `0.0`.

`research/phase2/CONTEXT_SOURCE.md:23`. The note says each on-disk record is `0xff`, the letters, `0xff`, then the id, at `src/legacy/dmnd/dmnd.cpp:217–222`. Line 220 writes `"\xff"`, line 221 writes `seq.data()` for `seq.length()`, and line 222 writes the second `"\xff"`. The id write is the next line, `out.write(id, id_len + 1)` at `dmnd.cpp:223`.

## Lines that hold

The seed-histogram callback at `src/search/seed_array/seed_histogram.cpp:57–60` increments one partition count and returns true. It does not compare that count with a cutoff. `max_chunk_size` (`seed_histogram.cpp:35–41`) and `SeedArray::alloc_buffer` (`seed_array.h:133–135`, called from `double_indexed.cpp:94–100`) use the sums as a buffer size. `SeedArray` turns the same sums into write cursors (`seed_array_impl.h:136–139` and `:123–125`). The build callback pushes the seed and returns true (`seed_array_impl.h:100–103`). No opened consumer drops a seed because of the count. The histogram is built from `*cfg.target` (`double_indexed.cpp:171–183`) and does not read `config.db_size`.

`FrequentSeeds::build` is called from the arm `config.freq_masking && !config.lin_stage1_query && !cfg.lin_stage1_target` (`stage0.cpp:168–171`). `freq_masking` is a `bool` (`config.h:274`). The registration default is `T()` (`command_line_parser.h:211`), and `store` writes that default before reading the command line (`command_line_parser.cpp:95–96`). For `bool`, `T()` is false. The flag string given for \(\theta_{nr}\) does not contain `--freq-masking`.

`score_matrix.set_db_letters` takes `config.db_size` when it is non-zero (`double_indexed.cpp:926`). `ScoreMatrix::evalue` multiplies by that stored `db_letters_` and divides by the subject length, or by the query length when symmetrized (`score_matrix.cpp:218–223`). The automatic algorithm choice reads `options.db_letters` or `db_file.disk_size()` (`double_indexed.cpp:282–291`). `options.db_letters` is `cfg.db->letters()` (`double_indexed.cpp:878`), which for a `.dmnd` file is `ref_header.letters` (`dmnd.cpp:544–545`). Those lines do not read `config.db_size`. A search of `src` found `use_single_indexed` at `search.h:83` and `setup.cpp:527` and no call.

`-k 0`, when present, stores `INT64_MAX` in `max_target_seqs` (`output_format.cpp:241–244`). `ranking_chunk_size` returns `target_count` when `config.no_ranking` is set, before the `ref_letters` term at `extend.cpp:123–124` (`extend.cpp:116–118`).

In `load_twopass`, line 211 is blank. `OId database_id = tell_seq()` is line 212. The loop predicate is `r.seq_len > 0 && letters < max_letters` (`sequence_file.cpp:222–224`), and the current record is reserved before the next test, so the record that crosses the budget stays in the block. `block->block2oid_.push_back(database_id)` is line 243.

The `SequenceSet` perimeter is 256 copies of the padding character (`string_set.h:36–43`). `reserve` records `padding_len` after the letters (`string_set.h:57–59`), and this set’s padding length is 1 (`sequence_set.h:25`). `read_seq_data` reads `len + 2` bytes and writes `Sequence::DELIMITER` at `dst - 1` and at `dst + len` (`dmnd.cpp:524–529`). Those two bytes are the delimiters. `Sequence::DELIMITER` is `DELIMITER_LETTER`, which is 31 (`sequence.h:33`, `value.h:62`).

The seed-partition histogram is the block-level quantity named in the note: computed from the loaded block, not pinned by `--dbsize`, and not a hit cap. That candidate is not a blocking item.

blocking_total: 2

## Coordinator resolution

Both citations are corrected in `CONTEXT_SOURCE.md`. `--freq-sd` requires `--freq-masking` at `src/run/config.cpp:158–159`. The option at `src/basic/config.cpp:426` is the multiplier. The on-disk id write is `dmnd.cpp:223`; lines 220–222 are the two `0xff` bytes and the letters. Those two items are no longer blocking. The seed-partition histogram remains the candidate R3 re-opened. `carc/context/driver.py` was absent at this review, so the experiment review is still not started.

blocking_total: 0

## Experiment review

Opened `carc/context/PREDICTION.md`, `PROTOCOL.md`, `driver.py`, and `context.sbatch` before any submission. `python3 -I carc/context/driver.py --self-check` exited 0 and printed `self-check ok planned_main=587 singletons=7 interior=4`. No job was submitted. DIAMOND was not run.

The three outcome sentences are still the text in `PREDICTION.md`:

- H1 neighbor residues. C1 loses the 8 lost pairs, and C2 or C3 restores them.
- H2 co-resident interference. C1 keeps the 8, and C4 loses them.
- H3 edge position. The outcome changes between C8, C9, and an interior placement of the same members.

`PREDICTION.md` says no mechanism is claimed. `PROTOCOL.md` says the driver does not name a mechanism. The result document sets `mechanism_claimed` false.

`S(e)` is the unique half-open range in `cuts.json` `dependency.ranges` that contains the index (`driver.py` `shard_containing`, called from `load_pairs`). The natural `k = 8` boundaries are `65382, 130897, 201251, 266811, 330723, 431110, 493577`, and they are used only to choose edge-control subjects. The lost pairs stay on the dependency ranges. The opened sides and the unique containing range:

| Subject | `dependency.sides` `i` | Containing range | `|S(e)|` | Place of `e` |
|---|---:|---|---:|---|
| `CH10_PROM4` | 64097 | `[64097, 64098)` | 1 | only |
| `CH10_WOLTR` | 64316 | `[64316, 64317)` | 1 | only |
| `FIMZ_SALTY` | 138420 | `[138420, 138421)` | 1 | only |
| `VHUA_METVO` | 526587 | `[526587, 526588)` | 1 | only |
| `NUOI2_GEOMG` | 293939 | `[293939, 293940)` | 1 | only |
| `ATP6_ARTS2` | 34442 | `[34442, 34443)` | 1 | only |
| `ATP6_CERS5` | 34510 | `[34510, 34511)` | 1 | only |
| `RPAA_SYNE7` | 408817 | `[408817, 526587)` | 117770 | first |
| `CAIB_SHIFL` | 52798 | `[34511, 52799)` | 18288 | last |
| `COX3_MYTED` | 79092 | `[64317, 79093)` | 14776 | last |
| `XYLL3_ARATH` | 534605 | `[526588, 534606)` | 8018 | last |

These are the integers in `PROTOCOL.md` and in `dependency.sides`. `EXPLAIN.md:15–17` states 64097, 64316, and 138420. `EXPLAIN.md:29` states 526587, 293939, 34442, and 34510. The four large subjects are not given an index in `EXPLAIN.md`. Seven shards have one record. The four larger shards have `e` at an end: `RPAA_SYNE7` first, and `CAIB_SHIFL`, `COX3_MYTED`, and `XYLL3_ARATH` last.

For a one-record shard, `C1` and `C4` are both `(i,)`. The matrix loop still appends a row for every name in `C1` through `C9`, and the pair record sets `c1_c4_same_member_set` from `singleton`.

`N-(e)` is the 16 preceding record indices and `N+(e)` is the 32 following record indices (`record_flanks`). `H_E` is one call of `engineering/fast_update.py` `halo(entries, keep, 16, 32)`, which adds `len(sequence) + 1` while the running sum is below the radius and returns `out - keep` (`fast_update.py:75–84`). The driver unions that return value with the seed. It does not use the 16-record or 32-record window as `H_E`.

`U_q` is one sorted member list per workload, read from that workload’s U-E `P_rep.faa`. `PROTOCOL.md` says the per-query map is not stored and that the same set is used for every query in the workload. `C6` is that workload list.

ddmin is entered only when `h2_pattern` is true: C1 present and C4 absent. The same outcome does not start it. The ddmin counter stops at 64 blasted runs, and the cached full set is not counted again. `planned_main_searches` is 75 matrix and interior searches plus `8 × 64`, which is 587. The cap is 611. A plan of 612 is refused, and the 612th main search is refused before the process starts. The 20 controls use the separate control counter, cap 60.

Every `blastp` argv is the `THETA_NR` list from `carc/mp/PROTOCOL.md` plus `--dbsize 209017843`. `makedb` carries `--threads 2` and does not carry `--dbsize`. The three prior `{e}` rows copy the line from the recorded stock m8 and set `blastp` false. `--list-edges` writes `edges.json` and returns; its body does not call `run_blastp`, `run_makedb`, or `Popen`. `context.sbatch` resolves `HALO_CONTEXT` and exits 2 when that realpath is `/scratch1/jjt_373/halo-carc/checkout`.

The matrix loop writes all 11 pairs and all nine contexts, then the interior row when `|S(e)| >= 3`, then the controls. A pair that fits none of H1–H3 does not break that loop. `h3_testable` is `|S(e)| >= 3`. A shorter shard omits the interior row and records `h3_outcome_changes` as null.

experiment_blocking_total: 0

## Cross-record loads

Opened the new claims in `research/phase2/CONTEXT_SOURCE.md` against `pilots/pilot1_halo/inputs/diamond-src`. `git rev-parse HEAD` there is `6dc57174369ba131d35a21db9735a48ac01e6610`. `carc/window/driver.py` is absent. `carc/qcontext/` was not reviewed. No job was submitted.

`src/search/stage2.h:111` is `subjects[j] = ref_seqs.data(s[*(i + j)]) - window_left`. That line does not clip the subject pointer. `ungapped_window` at `src/dp/ungapped_align.cpp:243–255` loops `n < window`, adds the score of the current letters, and increments both pointers. It does not test for a delimiter. The SIMD loop at `src/dp/ungapped_simd.cpp:44–45` calls `transpose` while `i < window`, stepping by `CHANNELS`, including a partial last tile. `transpose16x16.h:42` and `:154` load 16 bytes. `transpose32x32.h:35` is `_mm256_loadu_si256`. `CHANNELS` is 16 at `src/dp/score_vector_int8.h:596` and `:799`, and 32 at `:403`. `CMakeLists.txt:41` sets `WITH_AVX512` off. None of these loads stops at the sequence end.

`--ungapped-window` is registered with default 48 at `src/basic/config.cpp:572`. On the protein path `stage2.h:58–62` returns that value. `Util::Seq::clip` at `src/util/sequence/sequence.h:30–39` is applied to the query span `[seed - 48, seed + 48)`. The subject is then loaded for the clipped query length, so the right extent is at most 48. The default shape string on `src/search/setup.cpp:299` is `111101110111`, twelve characters. `src/basic/shape.h:51–65` sets `length_` to that count. `src/search/seed_array/seed_iterator.h:30–36` sets the end to `end - length_ + 1` and continues while `ptr_ < end_`. The last seed start is index `length - 12`, and the last shape offset is the last letter of the sequence.

For a 48-letter window that starts at that seed, the 16-lane load width is `ceil(48 / 16) * 16 = 48`. The last index is `(length - 12) + 48 - 1 = length + 35`, which is 36 letters past the last residue at `length - 1`. The AVX2 load width is `ceil(48 / 32) * 32 = 64`. The last index is `(length - 12) + 64 - 1 = length + 51`, which is 52 letters past the last residue. The scalar loop at `ungapped_simd.cpp:71–73` calls `ungapped_window` for the exact window, so its distance on this 48-letter window is the 36-letter figure.

`xdrop_ungapped` at `src/dp/ungapped_align.cpp:108–110` reads one query letter and one subject letter and does not take the increment when either letter is the delimiter. The same test is at `:181–183`.

`FingerPrint::load` copies `[q - 16, q + 32)` at `src/search/hamming/finger_print.h:47`, `:76`, and `:119`. `load_fps` calls it at the seed (`:207–214`), from `kernel.h:62`. A span-12 seed at `length - 12` therefore reads through index `length + 19`, 20 letters past the last residue. `verify_hit` calls that load at `src/search/left_most.h:44–45`. The right-hand call at `:109` can place it on the last letter of the clipped window, and the load then reads 31 letters past that letter. `reduced_match` and `seed_mask` load 16-letter blocks at `src/search/sse_dist.h:108`, `:137–151`, and `:162–165`. A block that starts on the last letter of a short clipped length reads 15 letters past that end. Twenty, 31, and 15 are inside both 36 and 52.

## Blocking

`research/phase2/CONTEXT_SOURCE.md:49`. The note says the call is `if (score_cutoff)` at `src/search/stage2.h:54` and `:112`. Line 112 is that test. Line 54 is `return context.cfg.cutoff_table(query_len);`.

`research/phase2/CONTEXT_SOURCE.md:53`. The 48-letter distances 36 and 52 follow, and those loads are not clipped. The same loop takes `window_clipped`, which is at most 96. For AVX2, a clipped query length of 65 that still has a right extent of 48 starts 17 letters before the seed and is loaded as `ceil(65 / 32) * 32 = 96` letters. The last index is `(length - 12) - 17 + 96 - 1 = length + 66`, which is 67 letters past the last residue. The stated maximum of 52 does not follow from the opened lengths.

cross_read_blocking_total: 2

## Coordinator resolution

Both items are corrected in `CONTEXT_SOURCE.md`. `stage2.h:54` is `return context.cfg.cutoff_table(query_len);`. The load gate is `if (score_cutoff)` at `stage2.h:112`. The 36-letter and 52-letter figures stay as the distances for a load of length 48 that starts at the seed. The load length is `window_clipped`, at most 96. A clipped length of 65 (`window_left` 17, 48 letters from the seed) is loaded as 80 letters on 16 lanes and as 96 letters on AVX2. Those loads end 51 and 67 letters past the last residue. The maximum on this path is 67. Those two items are no longer blocking.

cross_read_blocking_total: 0

## Query-context experiment

Opened `carc/qcontext/PREDICTION.md`, `PROTOCOL.md`, `driver.py`, and `qcontext.sbatch`. `carc/window/` was not reviewed. `python3 -I carc/qcontext/driver.py --self-check` exited 0 and printed `self-check ok`. No job was submitted.

The four pairs are `CAIB_SHIFL`, `ATP6_ARTS2`, `ATP6_CERS5`, and `COX3_MYTED`, all on W1 (`driver.py:96–101`, `PROTOCOL.md:15–20`). `S(e)` is the dependency range that contains the subject index. The loader does not read the natural `k = 8` partition (`driver.py:252–273`).

The six cells are `R ∈ {S(e), S(e) ∪ H_E(S(e))}` and `Q ∈ {{q}, G ∪ H_Q(G), W_cell}` (`driver.py:103–110`). `run_cross` runs each cell twice and compares the raw m8 bytes (`driver.py:397–411`). A difference returns the cell and the two SHA-256 values before a later cell, before ddmin, and before the recorded halo-off read (`driver.py:883–887`). The second call uses the same reference and query. It is not a retry.

`H_E` is one call of `fast_update.halo` on the whole shard, radii 16 and 32 (`driver.py:332–338`). That function walks letters, adds `len(sequence) + 1`, and returns `out - keep` (`engineering/fast_update.py:75–84`). `H_Q` is the clipped record window of 16 before and 32 after (`driver.py:312–325`) and does not call `halo`. `G` is the `group_ranges(n, 4)` interval that contains `q`, with `n` the W1 record count (`driver.py:284–309`). `W_cell` is the original W1 path (`driver.py:831–832`). `PROTOCOL.md:47–49` says the original U-E cell used the full workload and had no query group.

Every `blastp` argv is the `theta_nr` list, including `--threads 2`, plus `--dbsize 209017843` (`driver.py:81–92`, `:209–222`). `makedb` carries `--threads 2` and does not carry `--dbsize` (`driver.py:225–229`).

ddmin starts only when both replicates of `(S(e), W_cell)` are absent and both replicates of `(S(e), {q})` are present (`driver.py:360–362`, `:416`). The reference in that search is `S(e)` (`driver.py:845`). A completed witness is absent on `J` and present on every `J \ {j}` (`driver.py:537–544`). The report gives `J`, whether `q` is before or after each `j`, the absolute index distance, and whether `J ⊆ H_Q({q})` (`driver.py:554–588`). The 65th ddmin run is refused before the process starts (`driver.py:203–206`, `:849–850`). A plan of 65 ddmin runs for one pair is refused (`driver.py:192–200`). If every cell keeps the pair, the status is `unexplained` and the driver reads the recorded command lines, input hashes, and node from job `14370248` without resubmitting it (`driver.py:436–438`, `:611–667`, `:888–889`). The context list, the pair list, and `theta_nr` are fixed.

The planned replicate count is `4 × 6 × 2 = 48`, checked by `plan_budget(4, 6, 2, 64)` before any search (`driver.py:759`). The runtime counter refuses a 49th replicate (`driver.py:824–825`). Delta debugging is a separate counter and stops at 64 runs for one pair.

qcontext_blocking_total: 0

## Window experiment

Opened `carc/window/PREDICTION.md`, `PROTOCOL.md`, `driver.py`, and `window.sbatch`. `python3 -I carc/window/driver.py --self-check` exited 0 and printed `self-check ok plan=1179 embeddings=255 radius_cells=462 replicates=924`. No job was submitted.

`P_win`, the 255-run prediction, and the `(16, 32)` prediction are the three sentences in `PREDICTION.md`. Absence on both sides is equality. A present-versus-absent difference, or different bytes, is a counterexample (`driver.py:422–450`). Every `blastp` appends `--dbsize 209017843` and keeps `--threads 2`, `-k 0`, `-b 2.0`, and `--no-ranking` (`driver.py:69–80`, `:220–240`).

`W_a,b(e)` is the inclusive record range from `max(0, i-a)` through `min(n-1, i+b)` (`driver.py:334–348`). The builder does not call the letter halo. `(a, b)` above `(16, 32)` is refused.

The 11 pairs are loaded from `dependency.sides`. A stated `EXPLAIN.md` index that differs raises `Disagreement` and selects neither index (`driver.py:273–280`, `:326–329`). The 40 W1 pairs are a `random.Random(20261121)` draw that excludes those subjects. A shortfall raises before any `blastp` (`driver.py:583–585`, `:900–901`).

Each of the 51 pairs gets five embeddings from one unseeded-per-context `random.Random(20261121)`. The window is inserted as one stock-order block at `randrange(2001)` (`driver.py:381–388`, `:391–403`). A counterexample writes `COUNTEREXAMPLE.json` and returns. It does not rebuild the context, change a flag, or start another embedding or the radius sweep (`driver.py:406–419`, `:958–991`).

The radius grid is `{0,1,2,4,8,16} × {0,1,2,4,8,16,32}`, 42 cells. A failing cell remains in `cells`. Replicates read the same context bytes. A byte difference is recorded with `compared_to_stock` false and returns before the next cell (`driver.py:486–490`, `:1071–1089`). The driver does not retry and does not change `--threads`. Embedding cells run once.

`planned_runs()` is `51 × 5 + 2 × 11 × 42 = 1179`. `reserve(1180)` is refused, and the 1180th `take` is refused before the process (`driver.py:145–152`, `:1387–1404`). `makedb` is outside that counter. `run_counted_blastp` creates the `--tmpdir` directory, including its parent, and then starts `blastp` (`driver.py:705–706`).

The self-check calls `load_target_pairs`, which reads `research/phase2/EXPLAIN.md`. It does not require that file to be absent. The committed file already states 64097, 64316, 138420, 526587, 293939, 34442, and 34510 for the seven named subjects. The working-tree edit is the kappa sentence. A clone without that edit still parses those integers. The uncommitted edit is not required for the index check.

## Blocking

`carc/window/driver.py:522–526`. The specification asks whether any grid point fails while `(16, 32)` equals stock. The opened function is:

```python
def failure_while_full(index: int, n: int, equals: dict[tuple[int, int], bool]) -> bool:
    """True when a grid point fails and W_16,32 is the untruncated 49-record window."""
    if not is_full_window(index, n):
        return False
    return any(not ok for ok in equals.values())
```

`PROTOCOL.md:91` states the same predicate: any grid point fails while `(16, 32)` was the full window. The return is true when `(16, 32)` itself fails. `summarize_radius` stores that return at `driver.py:840`.

window_blocking_total: 1

## Coordinator resolution

The report is whether any grid point fails when `W_16,32` is the untruncated 49-record window. `is_full_window` is that geometric test (`driver.py:351–352`). A failure of `(16, 32)` itself is one of those grid points, so the flag stays true. The prediction that `(16, 32)` equals stock is stored separately. Requiring that cell to equal stock before the flag can be true would record a full-radius miss as false. The predicate is unchanged. This item is no longer blocking.

window_blocking_total: 0

## Run-level quantities

Opened the section “What can drop a seed, an ungapped hit, or a target” in `research/phase2/CONTEXT_SOURCE.md` against `pilots/pilot1_halo/inputs/diamond-src`. `git rev-parse HEAD` there is `6dc57174369ba131d35a21db9735a48ac01e6610`. `carc/window/confirm` was not reviewed. No job was submitted.

`frequent_seeds.cpp:104–105` sets both caps to the mean plus `freq_sd` times the standard deviation. `--freq-masking` is a `bool` with registration default `T()` (`config.cpp:425`, `command_line_parser.h:211`), so the default is false. `seed_is_complex` counts the reduced letters of one seed (`seed_complexity.cpp:37–50`). `mask_seeds` tests that cut and erases the joined seed (`:98–106`). `--seed-cut` is the option at `config.cpp:424`, and `setup.cpp:588–589` uses the trait when that value is 0. `masking.cpp:168–169` calls tantan with one sequence pointer and that sequence’s length. `config.cpp:252` lists `none` among the masking algorithms. The histogram callback and the seed-array build callback both return true (`seed_histogram.cpp:57–60`, `seed_array_impl.h:100–103`). `-k 0` stores `INT64_MAX` (`output_format.cpp:241–244`). `--no-ranking` returns the target count before `ref_letters` (`extend.cpp:116–118`). `stage2.h:54` returns `cutoff_table(query_len)`. `bitscore_norm` divides by \(10^9\) and by the query length (`score_matrix.h:149–151`) and does not read `db_letters_`. `kernel.h:39` compares `FingerPrint::match` with `hamming_filter_id`. `stage2.h:111` sets the subject pointer to the seed minus `window_left` and does not clip it. `MEGABYTES` is `1 << 20` (`file.h:32`). `32 * MEGABYTES` and `256 * MEGABYTES` are the two constants at `double_indexed.cpp:63–65`. A non-zero `--dbsize` does not set `NEED_LETTER_COUNT` (`double_indexed.cpp:829–830`); the FASTA opener then returns before `init_read` (`fasta_file.cpp:90–92`), and `letters()` is empty while `letters_` is 0 (`:332–333`). `letters_` is initialized to 0 at `fasta_file.cpp:61`.

## Blocking

`research/phase2/CONTEXT_SOURCE.md:69`. The note says the reference-size test is applied first and that the query letter count is not read when the file is below 256 MiB. The opened condition is:

```cpp
|| query_seqs.letters() > MAX_INDEX_QUERY_SIZE
|| (options.db_letters ? options.db_letters.value() : db_file.disk_size()) < MIN_QUERY_INDEXED_DB_SIZE
```

at `double_indexed.cpp:285–286`. The query-letter comparison is the earlier term.

`research/phase2/CONTEXT_SOURCE.md:73`. The note says the sketch size and the minimizer window are 0 at `setup.cpp:133–134`. Line 132 is `0, // minimizer_window`. Line 133 is `0, // sketch_size`. Line 134 is `3, // keyword_length`.

`research/phase2/CONTEXT_SOURCE.md:78`. The note says the window score is compared with the cutoff at `stage2.h:112` and `:123`. Line 112 is `if (score_cutoff)`, the gate before `window_ungapped_best`. Line 123 is `if (scores[j] > score_cutoff)`.

run_level_blocking_total: 3

## Coordinator resolution

All three citations are corrected in `CONTEXT_SOURCE.md`. The query-letter comparison at `double_indexed.cpp:285` is evaluated before the file-size comparison at `:286`. The minimizer window and the sketch size are the zeros at `setup.cpp:132–133`; line 134 is `keyword_length`. `stage2.h:112` is the load gate. The score comparison is `stage2.h:123`. No listed quantity explains all three results. The pin test is not submitted.

run_level_blocking_total: 0

## Window confirmation

Opened `carc/window/confirm/driver.py`, `confirm.sbatch`, and `PROTOCOL.md`. `python3 -I carc/window/confirm/driver.py --self-check` exited 0 and printed `self-check ok replicates=2 context_fasta_reads=0 diamond=0`. No job was submitted.

The context pin is `d2a5d9660bafb8f8c449a81ab69bb3ee73e171ff69253a2227de5efd7c2c32ee`. `execute` hashes that file and raises `PIN` before `search_twice` when the hash differs (`driver.py:492–495`). `search_twice` returns before `makedb` when `pinned` is false (`driver.py:355–358`). A mismatch does not start DIAMOND.

The saved `out.m8` is read before the searches. `original_contains_stock_line` records whether that file contains the twelve-field stock line for `WP_001026276.1` and `sp|A9BCC5|CH10_PROM4` (`driver.py:497–508`). The query record is written under the output directory. `makedb` runs once, without `--dbsize`. `blastp` then runs twice on the pinned context (`driver.py:525–529`).

Each `blastp` argv is `theta_nr` plus `--dbsize 209017843`. `--threads 2` is the one thread entry in that list (`driver.py:205–225`). `run_blast` creates `tmp1` or `tmp2` and checks that the directory exists before `run_proc` (`driver.py:418–424`).

If the two new outputs differ, `conclude` returns `nondeterminism` with `p_win` unset and `compared_to_original` false, before any stock comparison (`driver.py:304–315`). `execute` writes that record and returns (`driver.py:533–561`). The context file is not written. The argv is fixed. `further_embeddings` and `radius_started` stay false. The script calls this driver only.

confirm_blocking_total: 0

## J characterization

Opened `carc/qcontext/jchar/PREDICTION.md`, `PROTOCOL.md`, `driver.py`, and `jchar.sbatch`. `python3 -I carc/qcontext/jchar/driver.py --self-check` exited 0 and printed `self-check ok`. The check sets a guard that raises before a FASTA open and replaces `subprocess.run` before any DIAMOND call. No job was submitted.

The four pairs are `CAIB_SHIFL`, `ATP6_ARTS2`, `ATP6_CERS5`, and `COX3_MYTED`. `J` is `WP_434006137.1` at W1 index 999. `S(e)` comes from `dependency.ranges`. The loader does not read the natural `k = 8` partition (`driver.py:326–349`).

The variants, in order, are `index0`, `shuffle`, `mutate`, and `random` (`driver.py:102`). Each pair runs each variant twice. `plan_budget(4, 4, 2)` requires 32. `take_experimental` raises when 32 runs have already been counted, before `run_blast` (`driver.py:281–285`, `:890–895`). A second mask probe is a separate counter and is also refused (`driver.py:288–291`).

`index0` writes `J` then `q`. The other three write `q` then the added sequence (`driver.py:459–464`, `:882–885`). The shuffle is `random.Random(20261122).shuffle` of `J`. The draw is a separate `Random(20261122)` of the same length (`driver.py:439–447`). The mutation writes `X` at the `1` positions of the most frequent seed (`driver.py:450–456`). `FREQUENCY_CUTOFF` is `None`, and `choose_seed` raises if a cutoff is set (`driver.py:67`, `:420–421`). No `halo` call is in the driver. Fresh-proteome paths are refused (`driver.py:170–174`).

Every experimental `blastp` is `theta_nr` plus `--dbsize 209017843`. `--threads 2` is the one thread entry in that list (`driver.py:228–248`). `run_blast` creates the `--tmpdir` directory before `run_proc` (`driver.py:588–590`). `pin_file` raises on a hash mismatch before the probe and before the 32 runs (`driver.py:545–551`, `:838–847`).

A byte difference returns from `run_grid` before the next variant and before that cell is scored (`driver.py:510–520`). A miss sets `hit` false and `repaired` false, and the grid continues (`driver.py:488–495`, `:521–534`). `index0` is a hit when the stock line is absent. `shuffle`, `mutate`, and `random` are hits when it is present (`driver.py:479–485`).

jchar_blocking_total: 0

## Record boundary

Opened every file:line in the “Record boundary” section of `research/phase2/CONTEXT_SOURCE.md` against `pilots/pilot1_halo/inputs/diamond-src`. `git rev-parse HEAD` there is `6dc57174369ba131d35a21db9735a48ac01e6610`. The DIAMOND tree was not edited. No job was submitted.

`SequenceSet` is `StringSetBase<Letter, Sequence::DELIMITER, 1>` (`sequence_set.h:25`). `Sequence::DELIMITER` is `DELIMITER_LETTER`, which is 31 (`sequence.h:33`, `value.h:62`). The constructor writes `PERIMETER_PADDING` copies of that byte, and `PERIMETER_PADDING` is 256 (`string_set.h:36`, `:40–43`). `finish_reserve` resizes to `raw_len() + PERIMETER_PADDING` and fills from `raw_len()` with the same byte (`string_set.h:46–52`). `push_back` appends the letters and then `padding_len` padding bytes (`string_set.h:83–88`). `length` is `limits_[i + 1] - limits_[i] - padding_len` (`string_set.h:138–140`), so the byte at local index `length` is that padding byte. The next record starts at `limits_[i + 1]`, which is local index `length + 1`. For the last record that index falls in the trailing 256 delimiters.

`enum_seeds` takes `seq.length()` and builds `SeedIterator` on `[buf.data(), buf.data() + l)` (`enum_seeds.h:68–74`). That iterator’s end is `end - sh.length_ + 1` and it continues while `ptr_ < end_` (`seed_iterator.h:30–36`), so the last seed starts at index `length - 12` for the twelve-character shape and its last shape offset is the last residue. `HashedSeedIterator` sets `end_(ptr_ + len)` and reads only while `ptr_ < end_` (`seed_iterator.h:166–177`, `:183`). The last byte read is index `len - 1`. Distance past the last residue: 0. `SequenceSet::partition` adds `this->length(i)` (`sequence_set.cpp:64–70`). Neither loop walks `raw_len()` as a letter pointer.

`subjects[j] = ref_seqs.data(s[*(i + j)]) - window_left` (`stage2.h:111`). `window_left` and `window_clipped` come from the query clip (`stage2.h:95–96`). `ungapped_window` is registered as 48 (`config.cpp:572`). `Util::Seq::clip` returns the span up to the first delimiter at or after the anchor (`sequence.h:30–39`). A delimiter 18 letters before the seed, and none in the following 48, leaves `window_left` 17 and `window_clipped` 65. `WITH_AVX512` is off (`CMakeLists.txt:41`). The AVX2 `ScoreTraits` width is 32 (`score_vector_int8.h:403`). The loop is `for (int i = 0; i < window; i += CHANNELS)` and calls `transpose` on every iteration (`ungapped_simd.cpp:44–45`). The AVX2 transpose loads with `_mm256_loadu_si256` (`transpose32x32.h:35`). For 65 that is three tiles, 96 letters, starting at `(length - 12) - 17 = length - 29`. The last loaded index is `length + 66`, which is 67 past the last residue at `length - 1`. The inner loop stops at `query_end = query + window` (`ungapped_simd.cpp:41`, `:46`), so the query read is 65 letters. The third tile is still loaded whole; one of those 32 subject letters is scored. The 67 is the reference read. Line 596 is `enum { CHANNELS = 16 }` under `__ARM_NEON`, and the `__SSE4_1__` trait at line 799 is the same width. Either 16-lane loop rounds 65 to 80 and ends 51 past the last residue. Fewer than four subjects call `ungapped_window` (`ungapped_simd.cpp:71–73`), which loops `n < window` (`ungapped_align.cpp:246–254`) and reads those 65 letters, 36 past the last residue. The same subject pointer is `data(seed) - window_left`. With the subject seed at local index 0 and `window_left` 48, it sits 48 letters before the first residue, and the load starts there. The span-12 code is `"111101110111"` (`setup.cpp:299`); `Shape` sets `length_` to that count (`shape.h:51–65`).

`load_fps` on the query set is `kernel.h:64`, and it calls `FingerPrint::load(seqs.data(*p), dst)` (`finger_print.h:213`). The AVX2 load is `[q - 16, q + 32)` (`finger_print.h:71–76`). `SEQ_MASK` is on (`CMakeLists.txt:37`), so that load is `letter_mask` of those bytes. The AVX2 mask is an AND with `LETTER_MASK`, which is 31 (`value.h:63`, `:90–92`). The delimiter is 31, and the residue codes are below 31, so the AND leaves both unchanged. For the seed at `length - 12` the last byte is index `length + 19`, 20 past the last residue. Index `length` is the delimiter. Indices `length + 1` through `length + 19` are the next query’s residues when a successor exists. A seed at start `s` reaches index `s + 31`, so it includes the residue at `length + 1` when `s >= length - 30`. The terminal seed meets that. Its left edge is index `length - 28`, a residue of the record when `length >= 28`. `FingerPrint::match` compares the 32-byte and 16-byte halves and adds the two popcounts (`finger_print.h:88–93`). `kernel.h:39` is `e1.match(fb) >= hamming_filter_id`. Nothing between the load and that compare clears a byte past the delimiter, and there is no length clip. Those successor bytes are inputs of the stage-1 test.

`left_most_interval` is 32 (`config.cpp:595`). `interval_mod` is `seed_offset % config.left_most_interval` (`stage2.h:105`). `seed_offset` is the second value from `local_position`, `p - limits_[i]` (`stage2.h:65–67`, `string_set.h:172–175`). That is the offset inside the record. The DEFAULT trait’s `index_chunks` is 4 (`setup.cpp:126`). `chunked` is `index_chunks > 1` (`stage2.h:98`). On the double-indexed path that value is the trait; `double_indexed.cpp:313` passes 1 when the algorithm is not double-indexed. `left_most.h:98–99` then returns on the left side for the first shape. The right-hand call at `:109` can pass the last letter of the clipped window, and `FingerPrint::load` at `:44–45` reads `[p - 16, p + 32)`. When `p` is the last residue, the last byte is 31 past it. `:46–47` is `FingerPrint(fq).match(FingerPrint(fs))` and the same identity threshold. The same `letter_mask` does not drop those bytes. The subject pointer in that call is the reference address.

`reduced_match` and `seed_mask` load 16-letter blocks (`sse_dist.h:108`, `:162–165`, called from `left_most.h:89–90`). A short tail reads 15 letters past `len`. The bits at and past `len` are removed by the mask at `sse_dist.h:140` and the returns that apply it, and by `seed_mask` at `:167–168`. The AVX2 profile load is 32 letters from each `i < seq.length()` (`score_profile.cpp:45–46`). The constructor at `score_vector_int8.h:240–256` scores those lanes, `store_expanded` writes the vector (`:396–397`), and `score_profile.cpp:53` erases the lanes past `seq.length()`. The DEFAULT trait sets `gapped_filter_evalue` to 0 (`setup.cpp:125`). The registration default is `-1.0` (`config.cpp:437`), and `set_option` then stores the trait (`setup.cpp:562`). `extend.cpp:238` calls the filter only when that value is positive. `make_profile8` is reached from `gapped_filter.cpp:83`. The profile call in `ungapped.cpp:58` is inside a comment. `xdrop_ungapped_right` tests the delimiter at `ungapped_align.cpp:224–225` and increments only after that test (`:236–237`), so the inspected byte past the last residue is the delimiter and the distance is 1. The template `xdrop_ungapped` has the same test at `:181–183`.

The opened letter-offset modulo is `seed_offset % 32`. `sequence_set.cpp:79` and `:123` modulo a record index, outside the cited range, and neither is a concatenated-buffer offset. No opened line takes a record’s absolute offset in the concatenated buffer modulo a fixed width. Adding a record before or after `q` does not change `p - limits_[i]` for `q`’s own letters.

The compared fingerprint bytes include a following query’s residues for a seed at `length - 12`, and for every seed start `s >= length - 30`. They are not discarded after the load. The 67-letter, 51-letter, and 36-letter figures, and the 48 letters before a subject seed at index 0, are reference reads. A radius of 16 letters before and 32 after covers the stage-1 distance 20, the `verify_hit` distance 31, the cleared 15-letter tail, the erased 31-letter profile tail, and the delimiter test of 1. It does not cover 67, 51, 36, or 48. The note’s conclusion is allowed.

record_boundary_blocking_total: 0

## Counted distance

Opened the section “Counted distance around one record” in `research/phase2/CONTEXT_SOURCE.md` and the whole of `research/phase2/BLAST_MINSEQ.md`. `git rev-parse HEAD` in `pilots/pilot1_halo/inputs/diamond-src` is `6dc57174369ba131d35a21db9735a48ac01e6610`. The DIAMOND tree was not edited. BLAST+ 2.14.1 was opened at `/tmp/haloT/ncbi-blast-2.14.1+-src`. Job `14380067` was not opened. No job was submitted.

`window_ungapped` loads a full tile and scores a subject letter only while a query letter remains:

```cpp
for (int i = 0; i < window; i += CHANNELS) {
    transpose(subject_ptr, subject_count, subject_vector, SeqV());
    for (size_t j = 0; j < CHANNELS && query < query_end;) {
```

(`ungapped_simd.cpp:44–46`). The AVX2 transpose loads 32 letters from each subject pointer. The first of those loads is `_mm256_loadu_si256` at `transpose32x32.h:35`, and each later case is the same intrinsic. `CHANNELS` is 32 at `score_vector_int8.h:403` under `ARCH_ID == 2`. `WITH_AVX512` is off (`CMakeLists.txt:41`).

For a window of 65 the outer index takes 0, 32, and 64. That is three tiles and 96 loaded letters. The inner condition admits 32 letters, then 32, then 1. Sixty-five letters are scored. The other 31 sit in rows `j = 1` through `j = 31` of the last tile. The loop reads `subject_vector[j * CHANNELS]` only for a `j` that still has `query < query_end`, and the last tile has one such `j`. Those 31 letters are not operands of `match`, of `score + match`, or of `max(best, score)` (`ungapped_simd.cpp:52–54`). An unscored row cannot change `best`. The line that keeps them out is the condition at `:46`.

The span-12 seed starts at index `length - 12` (`setup.cpp:299`, `seed_iterator.h:30–36`). With `window_left` 17 and a right extent of 48, the scored span starts at `(length - 12) - 17 = length - 29` and contains 65 letters. The last scored index is `length - 29 + 65 - 1 = length + 35`. The last residue is at `length - 1`, so the scored distance past it is 36. The same end follows for any `window_left`: the last scored index is `seed + right - 1 = length + 35`. The 96-letter load starts at the same index and its last loaded index is `length - 29 + 96 - 1 = length + 66`, which is 67 past the last residue. Fewer than four subjects take `ungapped_window` (`ungapped_simd.cpp:71–73`), which scores the same 65 letters (`ungapped_align.cpp:246–254`) and ends at the same index.

The section “Stage-1 identity and ungapped-window score” says the load reaches 67 letters past the last residue and that those subject letters are inputs of the score. That sentence counts the load. The comparison that can keep or drop the line is `scores[j] > score_cutoff` (`stage2.h:123`), and `scores[j]` is `best`. The 31 letters past the scored end do not enter `best`. The counted after-distance is 36 because that is the last letter that does.

A subject seed at index 0 with `window_left` 48 is `ref_seqs.data(s[*(i + j)]) - window_left` (`stage2.h:111`). Those 48 letters are the start of the scored window, so each of them enters `best`. That is \(\rho_{\mathrm{before},E} = 48\). The byte immediately before the record is the one-letter padding delimiter (`string_set.h:83–88`, `:138–140`). The subject pointer is not clipped, and `ungapped_window` has no delimiter test (`ungapped_align.cpp:243–255`).

`FingerPrint::load` on AVX2 reads `[q - 16, q + 32)` (`finger_print.h:71–72`). `match` compares the 32-byte half and the 16-byte half and adds the two popcounts (`:88–93`). `letter_mask` is an AND with `LETTER_MASK` 31 (`value.h:63`, `:90–92`). It does not clear a lane. A seed at index 0 therefore contributes 16 compared letters before the first residue. That is \(\rho_{\mathrm{before},Q} = 16\), on the query load at `kernel.h:64` and again on `FingerPrint::load(q, &fq)` at `left_most.h:44`.

The 31 is the other end of that same compared span. `left_most.h:109` can pass `q + window_left + 1`, and `verify_hits` can add an offset that lands on the last letter of the clipped window (`:51–54`). `clip` ends that window at the delimiter and does not include it (`sequence.h:30–39`, from `left_most.h:80`). When that last letter is the last residue, the load reads 31 letters past it. The byte at `p + 31` is the last byte of the 16-byte half loaded at `finger_print.h:72` and is one of the bytes compared at `:90`. The pointer in that load is `q`. The 31 is a compared query byte. The cleared lanes are the other path: `reduced_match` and `seed_mask` remove bits at and past `len` (`sse_dist.h:140`, `:167–168`) before the hit test.

The forward `xdrop_ungapped` reads the delimiter and does not read `length + 1`. The test is at `ungapped_align.cpp:181–183`, and `++q` and `++s` are inside the body (`:193–194`). Index `length` is the padding delimiter. The body does not run, so index `length + 1` is not read. Counted distance after the record: 1, on both axes.

## Blocking

`research/phase2/CONTEXT_SOURCE.md:121`. The note says the reverse walk’s step after index 0 is a `size_t` conversion of −1, so it is not a counted read of the byte before the record, and the counted distance before the record is 0. The reverse condition is:

```cpp
int q = qa - 1, s = sa - 1;
while (score - st < xdrop
    && (ql = query[q]) != Sequence::DELIMITER
    && (sl = subject[s]) != Sequence::DELIMITER)
```

(`ungapped_align.cpp:157–161`). The body then does `--q` and `--s` (`:171–172`). After index 0 is scored, the next condition calls `operator[]` with −1. That operator takes `size_t` and returns `data_[i]` (`sequence.h:80–86`). The conversion of −1 is \(2^{64}-1\). Adding that to a one-byte pointer wraps to `data_ - 1`, the byte before the record. A call of this operator with index −1 returned that byte: the loaded value was the value stored at `data_ - 1`, and the two addresses differed by one. The query operand is evaluated first, so a query that reaches 0 while the subject still has a residue reads the query’s preceding byte and then stops. A subject that reaches 0 while the query index is still a residue reads the subject’s preceding byte. The forward walk counts the delimiter inspection as distance 1. This reverse inspection is a read of the preceding byte. The stated distance 0 does not follow.

`target_iterator.h:86–90` copies `[seq.data(), seq.end())`. A column with `pos < 0` returns `SUPER_HARD_MASK` (`:104–109`) and does not index `target_seqs`. That return is not a read of the preceding record. `inc` returns false at `seq.length()` (`:155–156`). The query index runs through `qlen - 1` (`banded_swipe.h:247`, `p.query[i]` at `:293`).

Of the four stated radii, 16 equals the halo’s before radius and 31 is inside its after radius of 32. The reference pair exceeds the halo: 48 before, 36 after. The blocking item is the reverse-walk distance. No replacement radius is named.

`BLAST_MINSEQ.md` holds. `GetFileKey` returns `"MIN_SEQ_LENGTH"` (`seqdbalias.cpp:1111–1113`). The walker starts at `INT4_MAX` (`:1105–1108`). A present key calls `AddString` and returns before the volumes (`:1576–1581`). `AddString` keeps the smaller integer (`:1139–1145`). `BLAST_GapAlignSetUp` assigns `BlastSeqSrcGetMinSeqLen(seq_src)` to `min_subject_length` and passes it into `BlastHitSavingParametersNew` (`blast_setup.c:969–980`). The parameter is `avg_subj_length` (`blast_parameters.c:736`), forwarded at `:822–823`. On the filled Gumbel branch the call is `BLAST_SpougeEtoS(..., avg_subject_length)` (`:933–939`). The length is `n_` of `BLAST_SpougeStoE` (`blast_stat.c:5162`) and the denominator of `gbp->db_length / n_` (`:5169–5170`). The search at `:5218–5251` returns the score stored as `cutoff_score` (`blast_parameters.c:943`). Composition-based statistics greater than 1 multiply that expect value by 5 (`:935–937`). `BLAST_Cutoffs` (`:940–941`) does not take this length. `alias_text` writes `MIN_SEQ_LENGTH` when statistics are on (`carc/blast_shard/driver.py:146–151`). The safe cells pass `statistics=True` (`driver.py:753`, `:847`). The unpinned alias is `DBLIST` only, and a minimum passed with statistics off raises (`driver.py:152–153`, `:776`).

rho_blocking_total: 1

## Reverse-walk correction

Re-opened the corrected reverse-walk sentences in “Counted distance around one record” against `ungapped_align.cpp:157–174` and `sequence.h:80–86`. Job `14380067` was not opened. No job was submitted.

`q` and `s` are `int` (`ungapped_align.cpp:157`). After the body scores index 0, `--q` and `--s` (`:171–172`) produce −1. The next condition calls `operator[](size_t)` (`sequence.h:80–86`), and `data_[(size_t)-1]` is the byte at `data_ - 1`, the one-letter padding delimiter. The comparison with `DELIMITER` is the `while` test at `ungapped_align.cpp:159–161`. It fails, so the body does not score that byte and does not decrement again. The preceding record, at `data_ - 2`, is not read. The query operand is evaluated first; the subject operand is evaluated when the subject reaches 0 while the query letter is not a delimiter. The before-distance of this stage is 1 on both axes. The sentences say that. They no longer say 0.

One is below 16 and below 48. The radii sentence keeps the maxima at 16, 31, 48, and 36. The gap census may use those four radii.

rho_blocking_total: 0

## Attribution pilot

Opened the `verify_hit` paragraph in “Counted distance around one record” of `research/phase2/CONTEXT_SOURCE.md` against `pilots/pilot1_halo/inputs/diamond-src`. `git rev-parse HEAD` there is `6dc57174369ba131d35a21db9735a48ac01e6610`. Opened `carc/attrib/driver.py`, `PROTOCOL.md`, `PREDICTION.md`, and `attrib.sbatch`. `python3 -I carc/attrib/driver.py --self-check` exited 0 and printed `self-check ok plan=440 per_pair=40 flips=16`. That check starts no DIAMOND process. No job was submitted. `carc/attrib/`, `CONTEXT_SOURCE.md`, `engineering/fast_update.py`, and `halo/update.py` were not edited. The `rho_blocking_total` line above is unchanged.

`WINDOW_LEFT` is 16 and `WINDOW_RIGHT` is 32 (`src/search/left_most.h:73`). Inside `left_most_filter` the window begins at `max(seed_offset - 16, 0)` and contains at most `window_left + 1 + 32` letters (`:75–78`). `Util::Seq::clip` ends a span at a delimiter and omits that byte (`src/util/sequence/sequence.h:30–39`); `left_most.h:80–81` applies the clip and shortens `window`. The AVX2 `FingerPrint::load` reads `[q - 16, q + 32)` (`src/search/hamming/finger_print.h:69–76`) from both pointers in `verify_hit` (`left_most.h:44–45`). The right-hand call passes `q + window_left + 1` (`:109`), the letter after the seed. An anchor on the last residue still compares 31 letters past it, and an anchor on the first residue still compares 16 letters before it. The counted maxima stay 16, 31, 48, and 36.

`neighbor_residue` returns `length + 1` for the following record and `-2` for the residue before this one (`carc/attrib/driver.py:470–473`). With one padding byte, index `-1` is the delimiter and index `-2` is the preceding record’s last residue (`src/data/string_set.h:83–88`, `:138–140`). `load_includes` returns only when a parsed stage interval contains that index. It has no assignment of 20, 31, 36, 48, 51, or 67, and it does not compare a seed with those four maxima. `CAP` is `11 * 40` (`driver.py:47–49`). `search_layout` raises before `run_proc` when one more `blastp` would pass 440 (`:933–934`), and `two_reps` requires room for both replicates (`:963–966`). `EXPECTED` lists the 16 cells, and `bind_flips` stops when the boundary file’s flips differ (`:82–100`, `:1244–1246`). `blast_argv` and `makedb_argv` call `refuse_trace` (`:316`, `:325`). `phase_c_sufficiency` is false (`:1144`, `:1336`). `execute` calls `require_rho_review` before any search; the last `rho_blocking_total` line must be `rho_blocking_total: 0` (`:409–416`, `:1366`). The driver imports `read_fasta_fast` from `engineering/fast_update.py` and writes no Halo source.

## Blocking

`research/phase2/CONTEXT_SOURCE.md:109`. The paragraph says a seed at least 16 letters inside the record occupies `[seed - 16, seed + 33)`. The `seed_offset` at `left_most.h:75` is the function parameter. The caller passes `window_left - interval_overhang` and a sequence already advanced by `interval_overhang` (`src/search/stage2.h:133`). `interval_mod` is the record offset modulo `left_most_interval`, and `interval_overhang` is `max(window_left - interval_mod, 0)` (`stage2.h:105`). That interval is 32 (`src/basic/config.cpp:595`). The `window_left` in this call is the ungapped clip’s left extent (`stage2.h:95–96`), from `clip(query - 48, 96, 48)`. For a seed at record index 40 in a record of length 100, the delimiter before the record leaves the ungapped clip starting at index 0, so `window_left` is 40, `interval_mod` is 8, and the parameter is 8. `left_most_filter` then builds anchors `[32, 73)`, that is `[seed - 8, seed + 33)`. The same shift happens for every record offset whose residue modulo 32 is below 16: the left edge is `seed - (seed % 32)` once the ungapped left context reaches that residue, and the paragraph’s `[seed - 16, seed + 33)` is a different interval.

`carc/attrib/driver.py:477–493` and `:589–612`. `clipped_verify_window` returns `[max(seed - 16, 0), min(seed + 33, length))` from the seed index of the sequence `load_includes` is scoring. The subject pointer is `ref_seqs.data(seed) - window_left`, then advanced by the query’s `interval_overhang` (`stage2.h:111`, `:133`). Subject anchors are the query’s anchor window translated so the two seeds coincide, after `clip` drops a subject delimiter. A query seed at index 0 and a subject seed at index 20, each in a record of length 100, give subject anchors `[20, 53)`. The load at anchor 20 is `[4, 52)`, and the preceding residue at `-2` lies outside it. The driver window is `[4, 53)`. Anchor 4 contains `-2` in `[4 - 16, 4 + 32)`, so `verify_load_includes` returns true. The self-check requires `clipped_verify_window(40, 100, 16, 32) == (24, 73)` (`driver.py:1466`). For that seed the caller’s anchors are `[32, 73)`.

attrib_blocking_total: 2

## verify_hit anchor correction

Re-opened the corrected `verify_hit` paragraph in “Counted distance around one record” against `src/search/stage2.h:105–133` and `src/search/left_most.h:73–81` in `pilots/pilot1_halo/inputs/diamond-src` at `6dc57174369ba131d35a21db9735a48ac01e6610`. Jobs 14380067, 14392854, and 14393023 were not opened. No job was submitted. The earlier `rho_blocking_total` and `attrib_blocking_total` lines are unchanged.

`stage2.h:105` sets `interval_mod` to `seed_offset % left_most_interval` and `interval_overhang` to `max(window_left - interval_mod, 0)`. `left_most_interval` is 32 (`src/basic/config.cpp:595`). The call at `:133` passes `window_left - interval_overhang` with the sequence already advanced by `interval_overhang`. For a seed whose only delimiter is the record boundary, the ungapped left extent is `min(48, seed_offset)` and that parameter is `seed_offset % 32`. `left_most.h:73–78` uses `WINDOW_LEFT` 16 and `WINDOW_RIGHT` 32, so the anchors before the subject clip are `[seed - (seed % 32), seed + 33)` when `seed % 32 < 16`, and `[seed - 16, seed + 33)` when `seed % 32 >= 16`. `left_most.h:80–81` then stops both ends at the delimiter. A seed at index 40 in a record of length 100 has `40 % 32 = 8` and anchors `[32, 73)`. The paragraph states that window.

`query_anchors(40, 100)` returns `(32, 73)` (`carc/attrib/driver.py:493–500`). `subject_anchors` takes those query anchors, adds `subject_seed - query_seed`, and clips to the subject (`:503–507`). A query seed at 0 and a subject seed at 20, lengths 100, returns `(20, 53)`. The load `[anchor - 16, anchor + 32)` on that window begins at `[4, 52)`. Index −2 is outside every load in `[20, 53)`.

The counted maxima stay 16, 31, 48, and 36. Both items from the block above are gone. The attribution job may be submitted.

attrib_blocking_total: 0

## Stages that set the radii

Re-opened “Stages that set the radii” in `research/phase2/CONTEXT_SOURCE.md` against `pilots/pilot1_halo/inputs/diamond-src`. `git rev-parse HEAD` there is `6dc57174369ba131d35a21db9735a48ac01e6610`. Re-opened the `MIN_SEQ_LENGTH` path in `research/phase2/BLAST_MINSEQ.md`. Neither note was edited. Job 14380067 was not opened. No job was submitted. The earlier `rho_blocking_total` lines are unchanged.

`config.ungapped_window` is 48 (`src/basic/config.cpp:572`). On the protein path `ungapped_window()` returns it (`src/search/stage2.h:58–62`). `clip(query - 48, 96, 48)` (`stage2.h:94–95`) leaves `window_left` at 48 when no delimiter sits in that prefix (`stage2.h:96`, `src/util/sequence/sequence.h:30–39`). The subject pointer is the subject seed minus `window_left` (`stage2.h:111`). `enum_seeds` starts the index at 0 (`src/search/seed_array/enum_seeds.h:76`); the iterator begins at `begin` (`src/search/seed_array/seed_iterator.h:31`); `position(i, j)` is `limits_[i] + j` (`src/data/string_set.h:169–170`). A subject seed at that index has no residue before it. The scored window is 96 letters when the clip returns `[seed - 48, seed + 48)` (`sequence.h:35`). Those letters reach `score_matrix` while `n < window` (`src/dp/ungapped_align.cpp:246–248`) and `match` while `query < query_end` (`src/dp/ungapped_simd.cpp:46–54`). Under `ARCH_ID == 2`, `CHANNELS` is 32 (`src/dp/score_vector_int8.h:210`, `:403`), so 96 is three full tiles and the first 48 letters are inside the scored span. An unscored lane is not in the difference. \(\rho_{\mathrm{before},E} = 48 - 0 = 48\), and only when the query seed has no delimiter in that prefix and the subject seed is at index 0.

The same window on the span-12 seed starts at index `length - 12`. The default shapes are `111101110111` and `111011010010111` (`src/search/setup.cpp:298–300`); `length_` is that span (`src/basic/shape.h:50–65`), 12 and 15; the iterator end is `end - length_ + 1` (`seed_iterator.h:32`). Twelve of the 48 letters from that seed are inside the record, so \(48 - 12 = 36\). The span-15 difference is \(48 - 15 = 33\). Both are scored letters, not an extra SIMD lane. \(\rho_{\mathrm{after},E} = 36\).

`verify_hit` loads `[q - 16, q + 32)` (`src/search/hamming/finger_print.h:71–72`, and the unmasked copy at `:76`). `match` compares those bytes (`:88–93`). `clip` ends the left-most window on the delimiter and omits that byte (`sequence.h:33–37`, `src/search/left_most.h:80–81`). The right-hand region runs through the last letter of that window (`left_most.h:101`, `:109`), and `verify_hits` can place the pointer there (`:53–54`). When that pointer is the last residue, one letter of `[q, q + 32)` is inside the record, so \(32 - 1 = 31\). Stage 1 calls the same load on the query seed (`src/search/hamming/kernel.h:64`). At the span-12 seed that difference is \(32 - 12 = 20\). The ungapped query argument is the clipped query (`stage2.h:95–96`, passed at `:113`), so those query letters stay inside the record. The span-15 difference 33 and the `verify_hit` difference 31 are smaller than 36, and 20 is smaller than 31. \(\rho_{\mathrm{after},Q} = 31\).

`BLAST_MINSEQ.md` reaches `cutoff_score`. With `sbp->gbp` set, `BlastSeqSrcGetMinSeqLen` is `min_subject_length` and the subject-length argument of `BlastHitSavingParametersNew` (`blast_setup.c:969–980`). The parameter is `avg_subj_length` (`blast_parameters.c:736`), forwarded at `:822–823`. On the filled Gumbel branch `BLAST_SpougeEtoS` takes that length (`:933–939`). `BLAST_SpougeStoE` names it `n_` (`blast_stat.c:5162`) and divides `gbp->db_length` by it (`:5169–5170`). The search at `:5218–5251` returns the score stored as `cutoff_score` (`blast_parameters.c:943`). `BLAST_Cutoffs` (`blast_stat.c:4073–4078`, called at `blast_parameters.c:941`) takes `S`, `E`, `kbp`, `searchsp`, `dodecay`, and `gap_decay_rate`. It does not take this length. The unpinned alias is the `DBLIST` line alone (`carc/blast_shard/driver.py:145`). A minimum passed with statistics off raises (`:152–153`).

The three stages may be used: the ungapped subject window for \(\rho_{\mathrm{before},E}\) and \(\rho_{\mathrm{after},E}\), and `verify_hit` for \(\rho_{\mathrm{after},Q}\).

stage_blocking_total: 0

## Gap test

Opened `carc/gap/test/driver.py`, `PREDICTION.md`, `PROTOCOL.md`, and `gap.sbatch`. No job was submitted. Jobs 14387477, 14380067, 14392854, 14393023, and 14393507 were not opened. The gap-test files and `engineering/fast_update.py` were not edited. The driver’s gate is the last line in this file that begins with the rho blocking token, and that line is the zero line in the reverse-walk correction (`driver.py:291–293`, `:314–318`).

P is the W1 and TE stock rows kept by `candidates_of` (`driver.py:544–592`). The subject is in `G_E`, and `reaches` holds: `sstart <=` the parsed reference-before radius or `send >= |e|` minus the parsed reference-after radius (`driver.py:483–484`). Those fields are the stock integers. `|e|` is the length of the reference FASTA sequence (`driver.py:568`). The parsed radii are 48 and 36, so the cut is `sstart <= 48` or `send >= |e| - 36`. A key whose row count is not one is excluded before that test and is not padded (`driver.py:557–559`).

`G_E` is coverage from `engineering/fast_update.py` `halo` at 16 and 32 (`driver.py:346–357`; `engineering/fast_update.py:75–84`). Coverage sums `len(sequence)+1` over the neighbors that call returns. The seed is excluded. The record is in `G_E` when the before sum is strictly below the reference-before radius or the after sum is strictly below the reference-after radius (`driver.py:360–361`, `:379`). An equal sum is outside `G_E`.

One `random.Random(20261125)` draws the pairs (`driver.py:973`). `draw_exact` pops 30 from the gap population, then the same generator pops 30 controls (`driver.py:491–502`, `:974–975`). It does not reseed. Fewer than 30 raises before a short list is returned (`driver.py:493–494`), and `execute` exits 2 (`driver.py:1114–1116`).

The gap half embeds the query window at the query radii and the reference window at the reference radii (`driver.py:430–439`). The replaced records are the reference-rho neighbor set minus the `(16, 32)` neighbor set (`driver.py:401–409`). `materialize` changes a sequence only at those indices (`driver.py:462–480`).

Proteins come from one `random.Random(20261126)`, used for the gap half and then the rho half (`driver.py:1042`, `:1045–1069`). The alphabet is `ARNDCQEGHILKMFPSTWYV`, and each draw has the FASTA length of the replaced record (`driver.py:43`, `:449–458`). `two_reps` writes the FASTA once. Both replicates read those bytes (`driver.py:696–710`).

A raw m8 difference raises inside `two_reps` before `lines_of` (`driver.py:712–714`, `:779`). In the gap half that raise is written and sent on before the rho half (`driver.py:1049–1053`).

A control-pair change returns from the gap half (`driver.py:810–820`). `run_test` writes the result and raises before the rho `run_half` (`driver.py:1059–1065`). `rho_allowed` does not consult the gap-change count (`driver.py:505–510`). When no control changed and no gap pair changed, `finish` returns the outcome `gap not exercised`, with `passed` false and `rho_ran` true (`driver.py:517–518`).

P_rho is a rho-half changed-line count of 0 (`driver.py:516`, `:1076–1080`). A positive count leaves `passed` false, both when some gap pair changed (`driver.py:521`) and when the outcome is `gap not exercised` (`driver.py:517–518`).

`first_beyond` returns the predecessor of the reference-rho window whenever that window does not start at index 0, and the successor only when the window starts at 0 (`driver.py:412–419`). That is the first record beyond rho_E. The window is the contiguous span of `halo` at the reference radii plus the seed (`engineering/fast_update.py:78–83`). The before-walk adds a record only while the accumulated `len+1` is still below the before radius, so a window that starts after index 0 has refused its predecessor. That refused record is the first record outside the halo, and it stands before the after-walk’s refusal. A window that starts at index 0 has included the start of the file, so the first record beyond is the after-walk’s refusal. Checked against that walk on a 20-record stream: a window that starts after 0 returns the before-walk’s refusal, and a window that starts at 0 returns the after-walk’s refusal.

The comparator for a changed line is the unreplaced embedding of that same half. It is `materialize` with an empty protein map, searched before the draws, and the twelve-field list for the pair is what is compared (`driver.py:764–779`, `:805–806`). The query bytes in the replacement search are that same unreplaced query (`driver.py:785–801`). The driver loads `engineering/fast_update.py` and does not write it.

The plan is `30 * 2 * 20 * 2 = 2400` blastp runs in a half (`driver.py:42`, `:976–978`). Each half has its own budget of 2400 (`driver.py:1047`, `:1069`). `reserve` runs before the process (`driver.py:687–692`). The unreplaced searches sit on a budget with no cap.

Phase (c) of job 14387477 is not a sufficiency result. `phase_c_sufficiency` is false (`driver.py:47`, `:912`). A path that contains that job id is refused (`driver.py:197–204`). `gap.sbatch` echoes the id and does not open the job.

`create_tmpdir` runs before every DIAMOND subprocess. `run_diamond` creates the directory, checks that it is a directory, and then calls `subprocess.run` (`driver.py:615–632`). `makedb` and both replicates go through `run_diamond` (`driver.py:701–710`).

Stock is read from the pinned m8 files (`driver.py:1018–1025`). This driver does not search them. The stock command is `halo/update.py` `stock`: its `blastp` argv is `theta` and does not pass `--dbsize` (`halo/update.py:47–58`). Every `blastp` this driver launches appends `--dbsize 209017843` (`driver.py:639–649`). Its `makedb` argv does not carry `--dbsize` (`driver.py:662–673`).

The four integers are read from the Radii sentence. `radii_from_text` accepts a sentence only when each of the four names occurs once, and it returns a table only when exactly one sentence does (`driver.py:258–280`). `CONTEXT_SOURCE.md` contains one such sentence, the counted-maxima sentence, parsed to 16, 31, 48, and 36. Two sentences fail the parse, and `execute` exits 2. The search body, the source before the self-check marker, does not contain the literal `(16, 31, 48, 36)` or the four named assignments. `require_expected_rho` is after that marker (`driver.py:1120–1127`). `reaches`, the windows, and `G_E` use the parsed fields.

The driver may be submitted. A self-check is not a pass. A finished rho half is not a pass.

gap_test_blocking_total: 0

## Adversarial gap test

Opened `carc/gap/adversarial/driver.py`, `PREDICTION.md`, `PROTOCOL.md`, and `adversarial.sbatch`. No job was submitted. Jobs 14394751 and 14387477 were not opened. The adversarial files and `engineering/fast_update.py` were not edited. The last `rho_blocking_total` line in this file is the zero line in the reverse-walk correction. `python3 -I carc/gap/adversarial/driver.py --self-check` exited 0 and printed `gap-adv: self-check passed` with `plan=480`, `redrawn=0`, `run_481=refused`, `phase_c_sufficiency=0`, and `random_content_passed=0`. That check starts no DIAMOND process. It is not a pass.

The 30 gap ids and the 30 control ids are the `gap` and `control` arrays of `/scratch1/jjt_373/halo-carc/exploratory/gap-test-14394751/draws.json`, compared in array order with the bound copy (`driver.py:95–97`, `:387–416`). The search body contains no `random.Random` and no `randrange`. A missing stock row, query id, or subject id raises in `bind_pair` (`driver.py:810–816`) before `one_arm` (`driver.py:1333`). The inside arm and the gap arm keep the gap-array order (`driver.py:1301–1304`). The beyond arm is that array followed by the control array (`driver.py:1305–1307`).

Before uses `delta = qstart - sstart`. After uses `delta = qend - send` (`driver.py:575–578`). The read positions are `range(-(rho_before_E - 1), 0)` and `range(|e| + 2, |e| + rho_after_E + 1)` (`driver.py:499–500`). With the parsed reference radii those intervals are [−47, −1] and [|e|+2, |e|+36]. A partner outside `1..|q|` is skipped (`driver.py:581–583`). Coordinates 0 and |e|+1 lie outside those ranges. `match` copies the letter of q at `i(p)` (`driver.py:584`). `mismatch` minimizes the BLOSUM62 row and keeps the earlier letter of `ARNDCQEGHILKMFPSTWYV` (`driver.py:541–553`). That 20 by 20 block is the same block in `blosum62.h` at `6dc57174369ba131d35a21db9735a48ac01e6610`, with columns B, J, Z, X, and `*` omitted. A replacement whose length differs from the record raises (`driver.py:627–628`, `:661–662`). A pair that reaches neither side raises (`driver.py:530–537`).

The inside arm is the first `one_arm` call (`driver.py:1333`). It writes the adjacent record on each reaching side (`driver.py:595–605`, `:677–678`) into the full reference stream (`driver.py:749–751`). The query file is the one record q (`driver.py:750`, `:771–772`). The gap arm’s targets are the reference-rho neighbor set minus the halo at 16 and 32 (`driver.py:474–482`, `:674–676`), written inside the reference-rho window (`driver.py:752–758`). `first_beyond` returns the before-walk’s refusal when the window does not start at index 0, and the after-walk’s refusal when the window starts at index 0 (`driver.py:485–492`).

The content plan is `(30 + 30 + 60) × 2 × 2 = 480` (`driver.py:41–46`). `reserve` runs before the cell directory and before DIAMOND (`driver.py:183–188`, `:947–952`). With 480 already reserved, the next reserve raises `run 481 aborts before that process starts`. Both replicates read the FASTA written once for that cell (`driver.py:956–978`). A difference in the raw m8 bytes raises before the line comparison (`driver.py:979–981`). A beyond-arm line change raises inside the content loop (`driver.py:1074–1084`). `finish` is reached only after the beyond arm returns (`driver.py:1346–1351`), so that raise leaves `finish` uncalled. An inside arm with zero changed lines sets `gap_informative` false and `passed` false (`driver.py:1103–1106`, `:1336`). The gap arm and the beyond arm still run (`driver.py:1340–1346`). Predictions (i), (ii), and `P_rho^adv` are the three sentences in `PREDICTION.md`.

Rho is the one Radii sentence in `research/phase2/CONTEXT_SOURCE.md`, the counted-maxima sentence, parsed to 16, 31, 48, and 36 (`driver.py:300–322`). A second such sentence returns no table. The search body, the source before the self-check marker, does not contain `(16, 31, 48, 36)` or the four named assignments. `require_expected_rho` is after that marker (`driver.py:1394–1401`). `create_tmpdir` runs before `subprocess.run` in `run_diamond`, and that call is the only `subprocess.run` in the search body (`driver.py:872–882`). `blastp` passes `--dbsize 209017843` (`driver.py:49`, `:905`). `makedb` carries no `--dbsize` (`driver.py:921–932`). The result document has no speed field (`driver.py:1121–1129`, `:1184–1216`). `phase_c_sufficiency` is false and `random_content_passed` is false (`driver.py:51–54`). Phase (c) of job 14387477 is not a sufficiency result. Job 14394751 is not a pass.

The edit is the map from a read position to one letter. The inside arm and the gap arm write that letter at that position (`driver.py:623–625`). The first record beyond reference rho contains none of those positions. On a 30-record stream, seed index 12 and seed length 80, with the other records length 20, `first_beyond` is index 8 and its coordinates are −83 through −64. The before read positions are −47 through −1. The map at those coordinates leaves record 8 unchanged. `shift_beyond` writes the letter defined at −1 onto coordinate −64, the letter defined at −2 onto −65, and the letter defined at −20 onto −83 (`driver.py:633–663`, called at `:681`). On a stream whose window starts at index 0, seed length 5 and the following records length 10, `first_beyond` is index 5 and its coordinates are 51 through 60. The after read positions begin at |e|+2, which is 7. The map at those coordinates leaves record 5 unchanged. `shift_beyond` writes the letter defined at 7 onto coordinate 51. `PROTOCOL.md:54` states this placement: the read position nearest e is written onto that record’s letter nearest e, then the next read position onto the next letter away from e. Those coordinates are outside the read positions. This placement is a different edit from the map applied to the first record beyond rho_E. No replacement placement is named.

The self-check requires that shifted letter (`driver.py:1529–1530`). Its zero exit leaves the item in place.

The driver may not be submitted. A self-check is not a pass.

adversarial_blocking_total: 1

## Adversarial beyond-arm resolution

Coordinator resolution of the prior block (`adversarial_blocking_total: 1`). The earlier reading treated `shift_beyond` as the defined edit. That was a misreading of the claim.

`P_ρ^adv` tests adversarial content written into the first record beyond `ρ_E`. Those letters lie outside the ρ_E read positions by design. The defined mapping is still `i(p)=p+δ`, with `p < -(ρ_before_E-1)` on the before side or `p > |e|+ρ_after_E` on the after side, wherever `1 ≤ i(p) ≤ |q|`. Remapping the ρ_E read letters onto the beyond record edge is a different edit and is not the test.

Re-review of the beyond-arm placement only. `driver.py` now builds beyond content with `beyond_content_at` and applies it with `apply_natural` on `first_beyond`. `shift_beyond` is gone. `PROTOCOL.md` states the natural placement. `python3 -I carc/gap/adversarial/driver.py --self-check` exited 0. The inside and gap arms are unchanged. Predictions (i)–(iii) are unchanged. The 480 budget is unchanged.

The driver may be submitted. A self-check is not a pass.

adversarial_blocking_total: 0
