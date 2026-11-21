# Three measurements

This note explains measurements that already exist. It is not a new claim and it is not S3. For the thesis, DIAMOND stays on `θ_nr` (`-k 0`). O1 stays open. O8 stays open. The global-dependency part of O6 stays undischarged.

S2 controls are commit `24d7858`, jobs `14375515` and `14375516`, registration `17d82ad`, runtime `f8a6408`. The runs that were read are `/scratch1/jjt_373/halo-carc/exploratory/shard-controls-14375515` and `...14375516`. The S0 ablation root is `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248`. DIAMOND source is commit `6dc57174369ba131d35a21db9735a48ac01e6610` in `pilots/pilot1_halo/inputs/diamond-src`. The binary SHA-256 is `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`. Swiss-Prot 2026_03 has `n = 575748` and `L = 209017843`. BLAST+ 2.14.1 was read at `/tmp/haloT/ncbi-blast-2.14.1+-src`.

`θ_nr` is `halo/contract.py` `THETA_NR`: `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2`, the twelve outfmt fields, and `--no-ranking`. `θ_def` is `--threads 2` plus the `THETA` outfmt, with no `--no-ranking`, no `-k`, and no `-b` on the single-block side. `compare.py` `d` is the multiset symmetric difference of full lines. The same coordinate key (columns 0, 1, 6, 7, 8, 9) with different bytes is one `value_changed` and contributes 2 to `d`. `d = 0` with a different line sequence is `reorder_only`. `κ = (filter_evalue, -filter_score, target_block_id)`.

## (a) The three unlost pairs

`M` has 11 pairs. LB discovery, with the cut halo empty, misses 8. The same 8 are missing from `Fhat` at `g = 1` and `g = 4`. The three that remain are:

| Workload | `q` | `e` | Index | Sides |
|---|---|---|---:|---|
| TE | `WP_001026276.1` | `sp\|A9BCC5\|CH10_PROM4` | 64097 | L+R |
| TE | `WP_001026276.1` | `sp\|Q5GST6\|CH10_WOLTR` | 64316 | L+R |
| W1 | `WP_000070491.1` | `sp\|P26319\|FIMZ_SALTY` | 138420 | L+R |

The S0 `HaloCalls` log does not store keep indices. Each call records `n`, `n_entries`, `n_keep`, `before`, `after`, `ablated`, and `original_called`. On U-E, call 3 is the ablated replay-reference halo: `original_called` is false, `before` is 16, and `after` is 32. `n_keep` is 26797 on TE and 75284 on W1. Those are lengths. The neighbor identity is not in the log.

The neighbor names are in the replay FASTA. A restored id is a header of the full-on `P_rep.faa` that is absent from the U-E `P_rep.faa`. The subject itself is in both files. The immediate neighbors are restored on both sides:

| Subject | Left, restored | Right, restored |
|---|---|---|
| `CH10_PROM4` | `sp\|A8G6T7\|CH10_PROM2` | `sp\|A2BYG2\|CH10_PROM5` |
| `CH10_WOLTR` | `sp\|Q7MAE2\|CH10_WOLSU` | `sp\|C0R2V4\|CH10_WOLWR` |
| `FIMZ_SALTY` | `sp\|P0AEL8\|FIMZ_ECOLI` | `sp\|O13839\|FIN1_SCHPO` |

Both-sides-restored does not separate these three from four lost pairs that have the same pattern: `VHUA_METVO` (526587, `VHUA_METJA` and `VHUB_METJA`), `NUOI2_GEOMG` (293939, `NUOI2_CERS4` and `NUOI2_GEOSL`), `ATP6_ARTS2` (34442, `ATP6_AQUAE` and `ATP6_ARTSF`), and `ATP6_CERS5` (34510, `ATP6_CERS4` and `ATP6_CERSI`). The dependency cut placed both boundaries, so each of those seven subjects is its own shard. `H_E` empty makes that shard the one record `e`.

On that one-header database the three unlost lines are already the stock lines. LB discovery `s6`, `s8`, and `s11` each have one header. The lines, identical in LB discovery, EXACT discovery, the LB `Fhat`, and the `θ_nr` stock, are:

```text
WP_001026276.1  sp|A9BCC5|CH10_PROM4  43.0  93  52  1  3  95  11  102  4.32e-15  67.8
WP_001026276.1  sp|Q5GST6|CH10_WOLTR  42.2  90  49  2  6  95   9   95  2.36e-13  63.2
WP_000070491.1  sp|P26319|FIMZ_SALTY  26.5 204 141  3  5 205   2  199  2.56e-18  82.8
```

The four lost L+R singletons are absent from those LB discovery files. Their EXACT discovery lines match the stock. For the three unlost pairs, the printed row does not need either immediate neighbor. The log cannot name another keep index, and both-sides-restored does not pick one.

The prediction in `carc/explain/PREDICTION.md` was written before any one-record result. It says the dependency needs both neighbors, or the side recovered in S2 was not the binding one. The operational prediction is that `(q, e)` is absent from `Pairs(Out_θ_nr(q, {e}))` for all three, where the query file is `{q}` rather than the full workload. S2 did not run that query file. `use_single_indexed` (`src/search/setup.cpp:527–535`) does not take the single-indexed branch for either query-file size against these references. Their lengths are 103, 96, and 210, and `query_letters * 2000 < ref_letters` is false for a query of one protein. The job records whichever outcome occurs. A present pair fails the prediction and is a finding.

The job is exploratory. `carc/explain/one_record.sbatch` and `carc/explain/one_record.py` build `{e}` with `H_E` empty, search `{q}` under `THETA_NR` plus `--dbsize 209017843`, and write the three outcomes. Absence does not change the exit code. The coordinator submitted that script as job `14379673`.

Job `14379673` completed with exit 0 in 6 seconds. The result is `recorded`, `n_absent = 0`, `n_present = 3`, and `prediction_holds` is false. Each search printed one line, and the twelve fields of each line are the stock line quoted above:

| Pair | Outcome | Prediction |
|---|---|---|
| `CH10_PROM4` | present | failed |
| `CH10_WOLTR` | present | failed |
| `FIMZ_SALTY` | present | failed |

The one-record database `{e}` and the one-record query `{q}` are sufficient for these three pairs. The absence prediction is a finding. It is not a bug, and the command was not changed.

## (b) One `.dmnd`, and a FASTA cut

`θ_nr` at `B` in {2, 4, 8}, on W1 and on TE, has `d = 0`. A halo-free FASTA cut is a new `makedb`. LB on the dependency cut is that kind of file, and it drops 8 pairs.

A search block of one `.dmnd` is a contiguous OID range. `load_twopass` keeps including the next record while the letters already accumulated are below `max_letters`, and the record that crosses the threshold stays in the block (`src/data/sequence_file.cpp:222–256`). `database_id` is `tell_seq()` (`sequence_file.cpp:212`). `block2oid_` stores that OID (`sequence_file.cpp:243`). The sequences stay in file order.

What that boundary keeps, and what a new `makedb` of a cut FASTA replaces:

**Stored masking.** `make_db` calls `mask_seqs` with `hard_mask` false (`src/legacy/dmnd/dmnd.cpp:276–278`). That branch calls `mask_bit` (`src/masking/masking.cpp:241–245`), which runs tantan in mode 2 and sets the bit on masked letters (`masking.cpp:205–207`, `src/masking/tantan.cpp:193–197`). `push_seq` writes those bytes between `0xff` delimiters (`dmnd.cpp:217–226`). Every search block loaded from that file then clears the bits (`sequence_file.cpp:285–286`, `masking.cpp:219–223`). CBS mode 1 selects tantan (`src/stats/cbs.h:177–181`), `config.cpp:127–140` sets `target_masking` to tantan, and the search hard-masks each loaded sequence again (`src/run/double_indexed.cpp:126–128`, `masking.cpp:168–174`, tantan mode 1). The stored bits are a property of the `.dmnd` record. A new `makedb` recomputes `mask_bit`. The call receives one sequence pointer and its length, so a neighbor is not an argument. The search does not align the stored bits: it strips them first.

**Sequence padding.** A loaded block is a `SequenceSet`, which is `StringSetBase` with delimiter padding of length 1 (`src/data/sequence_set.h:25`). The constructor puts 256 delimiter letters at the perimeter (`src/data/string_set.h:36–43`). Each record reserves one delimiter after its letters (`string_set.h:57–59`). That padding is rebuilt for whatever sequences were loaded. It is the delimiter, not the next sequence's residues. A cut FASTA gets the same padding around its own records.

**Neighbor layout.** The block contains the OID-contiguous neighbors that fall inside its letter budget, in file order, including the crossing record. `SeedHistogram` is built on that loaded block (`double_indexed.cpp:171–183`, `src/search/seed_array/seed_histogram.cpp:46–60`). The histogram callback increments a partition count and returns true. `enum_seeds` walks each sequence from its own start to its own length (`src/search/seed_array/enum_seeds.h:63–74`). A neighbor's letters are not read as part of `e`. A cut FASTA simply does not contain the records that were on the other side of the cut.

**Positions.** `block2oid_` is the OID in the original file. The join resolves `target_oid` with `db.oid(dict_id, ref_block)` (`src/output/join_blocks.cpp:143–149`) and breaks a score tie by that OID (`join_blocks.cpp:133–140`). `push_seq` stores the running byte offset of the record (`dmnd.cpp:217–219`). That offset begins at `out->tell()` after both headers (`dmnd.cpp:250–254`). The sequence index of a new file starts at 0 in `DatabaseFile::tell_seq()` (`dmnd.cpp:372–373`). A cut FASTA gets a new position array and those indices start again at 0.

Under `θ_nr` the internal partition does not drop a target that passes the score cutoff. `-k 0` sets `max_target_seqs` to `INT64_MAX` (`src/output/output_format.cpp:241–244`). `--no-ranking` makes `ranking_chunk_size` return the whole target list (`src/align/extend.cpp:116–118`). `output_range` then keeps every target whose `filter_evalue` is finite (`src/align/culling.cpp:108–111`), and the join's culling keeps a target while `n_ < max_target_seqs` (`src/output/target_culling.h:83–84`). Seeds are per sequence. `--dbsize` is `L` on the single-block run and on each multi-block run. The measured `d = 0` is that partition.

The eight LB losses are not that partition. They are new `makedb` files whose sequence set is the shard with the halo left out. For the four lost L+R singletons the file is `{e}` and the pair is absent; adding the halo records brings the stock line back. No line opened here feeds a neighbor residue into the seed or the score of `e`. Tantan, `enum_seeds`, and the histogram callback do not. CBS mode 1 is Hauser, and `matrix_adjust` is false for Hauser (`cbs.h:108–128`). The line that would show a neighbor changing the hit on `e` was not found.

### `θ_def` multi-block

`θ_def` passes no `-k`. The default is 25 (`src/basic/config.h:55`), copied into `max_target_seqs` when the option is absent (`output_format.cpp:241–244`). Extension culls inside the reference block (`extend.cpp:341`, `:351`, `culling.cpp:187–190`) and can stop before every target in the block is aligned (`extend.cpp:273–274`, `:336`, `ranking_terminate` at `:148–156`). The join builds a `TargetCulling` with the same `max_target_seqs` and stops when the count reaches it (`join_blocks.cpp:222`, `:231`, `:271`, `target_culling.h:83–84`).

The measured differences are one query on each workload, and both sides of each difference have exactly 25 targets.

| Workload | `B` | Missing targets | Extra targets | Printed e-value |
|---|---:|---|---|---|
| W1 | 4 and 8 | six `IF2G_*`, query `WP_000582492.1` | six `EFTU_*` | extras are `4.63e-35` through `4.11e-34`; missing are `4.20e-24` through `2.70e-23` |
| W1 | 2 | none | none | `d = 0` |
| TE | 2, 4, and 8 | `sp\|Q8X6W1\|GSIA_ECO57`, query `WP_001285559.1` | `sp\|P24137\|OPPF_BACSU` | extra `9.98e-64`; missing `6.03e-60` |

The extra target has the better printed e-value. A single block that had aligned it would have kept it ahead of the missing target under `comp_evalue` (`src/align/target.h:124–129`). It is absent from the single-block output, so it was not in that aligned set.

The `-b` values recorded for these cells, converted as `int(float(text) * 1e9)`, are `104508921`, `52254460`, and `26127230`. Walking Swiss-Prot with the `load_twopass` rule yields 2, 4, and 8 blocks. `EFTU_*` and `IF2G_*` share block 0 at `B = 2`, which is the cell with `d = 0`. At `B = 4` they are in blocks 0 and 1. At `B = 8` they are in blocks 1 and 2. `GSIA_ECO57` and `OPPF_BACSU` are in different blocks at every `B` in {2, 4, 8}, and TE differs at every one of those.

This is per-block `-k 25` selection together with ranking. The quota is 25 on each block and again at the join. The better target enters the joined pool when its block is separate, and the join then prefers it. Ranking is why the large block can omit a target whose final e-value is better: extension may stop. The m8 does not record `ranking_terminate`'s return value for `WP_000582492.1` or `WP_001285559.1`. That decision is the missing observation. The predicate is `extend.cpp:148–156`, called from the loop at `:336`. Nothing opened here supports a third mechanism.

## (c) Naive-merge extras

Job `14375516` has finished. The counts below were recomputed from `/scratch1/jjt_373/halo-carc/exploratory/shard-controls-14375516/naive/result.json`, the discovery m8s that file names under `shard-grid-14373825`, and the two stock m8s named beside them. Reference indices are the header order of `uniprot_sprot_2026_03.fasta.gz`. That file has `n = 575748` and no duplicate header token. Shard membership is the `natural` and `targeted` ranges in `carc/shard/cuts.json`. Those ranges partition `[0, 575748)`. No new call to `halo` was made.

For each printed row of shard `s`, the subject is in `H_E(E_s) ∩ E_{s'}` when its reference index lies outside shard `s` and inside shard `s' ≠ s`.

`extra_naive = |{(q, e, row) : e ∈ H_E(E_s) ∩ E_{s'} for some s' ≠ s}|`.

The comparator extra is `delta.extra` in that result: the multiset excess of the concatenated shard lines over the stock. Rebuilding the excess from the named m8s gives the same integer. The multiset of these halo rows equals that excess. Each such line occurs once, the shard that owns the subject prints the same line, and no third shard prints it.

| Workload | Cut | `k` | `extra_naive` | Comparator extra |
|---|---|---:|---:|---:|
| W1 | natural | 2 | 0 | 0 |
| W1 | natural | 4 | 0 | 0 |
| W1 | natural | 8 | 6 | 6 |
| W1 | targeted | 2 | 22 | 22 |
| W1 | targeted | 4 | 55 | 55 |
| W1 | targeted | 8 | 116 | 116 |
| TE | natural | 2 | 0 | 0 |
| TE | natural | 4 | 0 | 0 |
| TE | natural | 8 | 0 | 0 |
| TE | targeted | 2 | 6 | 6 |
| TE | targeted | 4 | 16 | 16 |
| TE | targeted | 8 | 37 | 37 |

`extra_naive` equals the comparator extra on every cell, including TE targeted `k = 2, 4, 8` (`6, 16, 37`) and W1 targeted `k = 2, 4, 8` (`22, 55, 116`).

The naive-merge identity check is closed because `extra_naive` already equals the comparator extra, including TE targeted 6, 16, 37.

The reorder-only cells are the five with `d = 0`: W1 natural `k = 2` (`ν = 48`) and `k = 4` (`ν = 49`); TE natural `k = 2, 4, 8` (`ν = 13` each). Rebuilding the naive merge — printed e-value ascending, printed bit score descending, shard index, line index — moves that many queries. Along the stock, adjacent printed e-values are non-decreasing as floats. Every adjacent inversion between the naive order and the stock has the same printed e-value text.

`κ = (filter_evalue, -filter_score, target_block_id)` is the order of the returned matches: `cmp_evalue` then `cmp_score` (`src/align/extend.h:70–75`), applied by `culling` at `src/align/extend.cpp:351`. An earlier sort of the `Target` vector uses the field `block_id` (`src/align/target.h:124–129`, called at `extend.cpp:341`). That vector is not the printed order. The m8 does not contain the unrounded `filter_evalue` or the raw `filter_score`. That is why a printed-text sort does not reproduce the stock order. On `WP_000007283.1` in the W1 stock, `SODM_CALJA` is printed `1.06e-45` and bit score 152, and `SODM_MOUSE` is printed `1.06e-45` and bit score 153, with `CALJA` first. The printed bit score places `MOUSE` first. Other adjacent inversions share both printed fields, so those two columns do not separate the rows `κ` still orders.

## (d) `MIN_SEQ_LENGTH`

The alias key is `MIN_SEQ_LENGTH`, returned by `CSeqDB_MinLengthWalker::GetFileKey` (`c++/src/objtools/blast/seqdb_reader/seqdbalias.cpp:1110–1113`). The walker starts at `INT4_MAX` (`:1105–1108`). `WalkNodes` finds that key and calls `AddString` (`seqdbalias.cpp:1572–1581`). `AddString` keeps the smaller integer (`:1139–1145`). `CSeqDBAliasNode::GetMinLength` returns the walker (`:1628–1633`). `CSeqDBImpl::x_GetMinLength` calls the alias (`c++/src/objtools/blast/seqdb_reader/seqdbimpl.cpp:982–985`), and `CSeqDB::GetMinLength` returns that (`seqdb.cpp:710–712`).

`s_SeqDbGetMinLength` returns `seqdb.GetMinLength()` (`c++/src/algo/blast/api/seqsrc_seqdb.cpp:146–149`) and is installed as `GetMinSeqLen` (`:658`). `BlastSeqSrcGetMinSeqLen` calls that pointer (`c++/src/algo/blast/core/blast_seqsrc.c:201–207`).

`BLAST_GapAlignSetUp` (`c++/src/algo/blast/core/blast_setup.c:888`), when `sbp->gbp` is set, passes `BlastSeqSrcGetMinSeqLen(seq_src)` into `BlastHitSavingParametersNew` as the subject length (`blast_setup.c:969–980`). `BlastHitSavingParametersUpdate`, when `sbp->gbp` is filled, calls `BLAST_SpougeEtoS` with that length (`c++/src/algo/blast/core/blast_parameters.c:933–939`). `BLAST_SpougeEtoS` binary-searches the score whose `BLAST_SpougeStoE` meets the supplied expect value (`c++/src/algo/blast/core/blast_stat.c:5218–5251`).

The default composition mode uses that cutoff. `blastp` constructs `CCompositionBasedStatsArgs` with no override (`c++/src/algo/blast/blastinput/blastp_args.cpp:110`). The default string is `"2"` (`cmdline_flags.cpp:144`, `blast_args.hpp:405–410`). The string `"2"` sets `eCompositionMatrixAdjust`, which is 2 (`blast_args.cpp:849–850`, `c++/include/algo/blast/composition_adjustment/composition_constants.h:59–66`). In the cutoff, `compositionBasedStats > 1` sets `cbs_stretch` to 5, and `BLAST_SpougeEtoS` is called with `5 * evalue` (`blast_parameters.c:934–939`).

The Gumbel block is allocated unless `OLD_FSC` is set (`blast_stat.c:921–923`). The default matrix is `BLOSUM62` (`c++/include/algo/blast/core/blast_options.h:77`). The default protein gaps are open 11 and extend 1 (`blast_options.h:84–93`), assigned for a protein program at `blast_options.c:797–802`. That pair is a BLOSUM62 table row (`blast_stat.c:268`), and the loader sets `gbp->filled` (`blast_stat.c:3727–3741`). The filled block is the branch that calls `BLAST_SpougeEtoS`. The subject length on that call is the alias minimum.

The registered `θ_blast_safe` pins `MIN_SEQ_LENGTH`. The safe alias is `DBLIST`, `STATS_NSEQ 575748`, and `MIN_SEQ_LENGTH` equal to the minimum length of full `E`. `alias_text` writes those three keys whenever statistics are on, and that minimum is the shortest sequence of the reference FASTA after the md5 check (`carc/blast_shard/driver.py`; `carc/blast_shard/PROTOCOL.md`). The unpinned alias is `DBLIST` only. Job `14380067`'s safe controls and its grid pin this input. The unpinned control omits `MIN_SEQ_LENGTH` together with `-dbsize` and `STATS_NSEQ`, so a difference on that control is not attributed to `MIN_SEQ_LENGTH` alone.
