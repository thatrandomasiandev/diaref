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
