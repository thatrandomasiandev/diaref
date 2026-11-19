# J characterization

Exploratory. Development data. Not O1. Not S3. No speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. H_E is not this experiment. The driver records a sequence profile, presence of the stock line, and replicate agreement. It does not name a mechanism.

`carc/qcontext/jchar/PREDICTION.md` was written before this search. The driver refuses to search when that file lacks any of these sentences:

- Query position does not matter: J at index 0 suppresses the same line.
- The shuffled variant does not suppress.
- The random length-matched variant does not suppress.
- Mutating the most frequent seed's positions to X removes the suppression.
- A miss is a finding.
- The driver does not repair a failed prediction.
- A replicate difference is nondeterminism under --threads 2.
- The driver writes that difference and stops before any later variant.

Job `14385030` is the completed query-context run. This experiment does not rerun it and does not edit its files. That job found that `J = {WP_434006137.1}` at W1 query index 999 removes the stock line of the four pairs below when the reference is `S(e)`, and that `{q}` alone keeps the line. `J` is not a subset of the 16-before/32-after record window of `q`. The driver checks that statement on the parsed indices and stops before DIAMOND if it is false.

## Pairs

| Pair | `q` | `q` index | Subject | Subject index | Distance |
|---|---|---:|---|---:|---:|
| `CAIB_SHIFL` | `WP_000106759.1` | 89 | `sp\|P59394\|CAIB_SHIFL` | 52798 | 910 |
| `ATP6_ARTS2` | `WP_000135625.1` | 120 | `sp\|A0JY70\|ATP6_ARTS2` | 34442 | 879 |
| `ATP6_CERS5` | `WP_000135625.1` | 120 | `sp\|A4WNY6\|ATP6_CERS5` | 34510 | 879 |
| `COX3_MYTED` | `WP_000179819.1` | 150 | `sp\|P41775\|COX3_MYTED` | 79092 | 849 |

Distance is `999 - q index`. `J` is after `q` in W1.

`S(e)` is loaded from `carc/shard/cuts.json` `dependency.ranges`. The ranges are half-open. `S(e)` is the unique dependency range that contains the subject index in `dependency.sides`. The natural `k = 8` shard is not `S(e)`. The driver does not read it and does not switch to it.

| Pair | `S(e)` | `|S(e)|` | Place of `e` |
|---|---|---:|---|
| `CAIB_SHIFL` | `[34511, 52799)` | 18288 | last record |
| `ATP6_ARTS2` | `[34442, 34443)` | 1 | the only record |
| `ATP6_CERS5` | `[34510, 34511)` | 1 | the only record |
| `COX3_MYTED` | `[64317, 79093)` | 14776 | last record |

A cuts index or range that disagrees with this table stops the run before DIAMOND.

The record window of `q` is 16 records before `q` and 32 records after `q`, clipped to the query file, excluding `q`. It is not the letter-radius walk. That walk is not called.

## Profile

The profile is computed at run time from the pinned files, after the pin checks and before the 32 searches. It is the profile of `WP_434006137.1`.

The masker that still runs is tantan. `theta_nr` passes `--comp-based-stats 1` and `--motif-masking 0`, and it does not pass `--masking`. In `src/stats/cbs.h`, `HAUSER` is 1 and `masking_mode` of that code returns `MaskingMode::TANTAN` (lines 177–181 and 192–194). `src/run/config.cpp` lines 127–140 then set both `query_masking` and `target_masking` to `MaskingAlgo::TANTAN`. `src/search/setup.cpp` lines 542–543 return `MaskingAlgo::NONE` for soft masking when `--motif-masking` is `0`. `src/run/double_indexed.cpp` lines 756–760 hard-mask the queries with that algorithm. `src/masking/masking.cpp` lines 168–169 call `Util::tantan::mask`. The source comment in `src/masking/tantan.cpp` lines 20–22 attributes that algorithm to Martin C. Frith. This driver does not reimplement tantan and does not substitute SEG.

`src/run/tools.cpp` lines 100–112, the `mask` command, leaves the FASTA read commented out, so that command does not emit a mask. The driver does not call it.

The mask is read from one single-sequence self-`blastp` of `J`. The query and the database are that one record. The scoring flags are `theta_nr`, with the `--outfmt` list replaced by `qseqid sseqid full_qseq`, plus `--dbsize 209017843`. `--threads 2` stays. `--tmpdir` is created before the process. This probe is not one of the 32 runs. A second probe is refused.

`src/align/output.cpp` line 43 builds the printed query from `query->seqs()` for `blastp`. `src/data/sequence_set.cpp` lines 91–92 wrap that sequence. `src/output/blast_tab_format.cpp` lines 501–502 print it as `full_qseq`. The stderr line `Masked letters:` is `src/masking/def.h` lines 51–56, on `message_stream`, which verbosity 1 assigns to stderr (`src/basic/config.cpp` lines 668–669 and 757–759). The fraction's numerator is the first `tantan` field. `seg` and `motif` on that line must be 0. The denominator is the length of `J`.

`full_qseq` is the masked sequence used to enumerate seeds. Every edit relative to `J` must be a substitution to `X`. When `J` has no `X`, `U`, `O`, or `-`, the number of those edits must equal the `tantan` field and the number of `X` in `full_qseq`. A disagreement stops the job before the 32 runs. Tantan is not reimplemented to fill the gap. If the `tantan` field is 0 and `full_qseq` is absent, the unmasked sequence is the masked sequence.

The default shape configuration is the two `Sensitivity::DEFAULT` patterns. `theta_nr` sets no sensitivity flag. `src/basic/config.cpp` line 869 leaves `Sensitivity::DEFAULT`, and without `--iterate` there is one round (`src/run/config.cpp` lines 65–93). `src/search/setup.cpp` lines 298–300:

- `111101110111`
- `111011010010111`

Both have weight 10. The reduction is murphy10, `A KR EDNQ C G H ILVM FYW P ST` (`src/stats/stats.cpp` line 48). `B`, `J`, and `Z` stay in bucket 0 because the reduction map leaves them at 0. `U`, `O`, `-`, and `X` are not seed letters (`src/stats/stats.cpp` line 41 maps `UO-` to the mask character). A seed is one pattern together with the reduced letters at that pattern's `1` positions. A window with a mask letter on a `1` is not a seed. The distinct-seed count is the number of such pairs present in the masked sequence of `J`.

Seed encoding for this search is `SPACED_FACTOR` (`src/run/config.cpp` line 49). The driver counts those shape hits. It does not apply the join-time seed-complexity filter, because that filter sees a query seed only after it has joined a reference seed.

`--freq-masking is off. There is no frequency cutoff.` The flag defaults to false (`src/util/command_line_parser.h` line 211, `T def = T()`), `theta_nr` does not pass it, and `src/search/stage0.cpp` lines 168–173 call `frequent_seeds.build` only when the flag is on. The profile does not invent a cutoff. It reports the maximum multiplicity of `J`'s seeds in W1 and in each `S(e)`, and, for each of the four `q`, the maximum multiplicity of the seeds that occur in both masked `J` and that `q`. Multiplicity in W1 and in `S(e)` is counted on the parsed records. A window is dropped when a `1` position is `X`, `U`, `O`, or `-`. Tantan is not run on those records; the one probe is `J`.

The most frequent seed is the seed of masked `J` with the greatest W1 multiplicity. A tie is broken by the sum of the four `S(e)` multiplicities, then by the pattern string, then by the reduced word. The mutated variant sets every `1` position of every occurrence of that seed in `J` to `X`.

## Variants

For each pair, in the table order, and for each variant in the order below, `Out({q} ∪ J', S(e))` runs twice. `4 × 4 × 2 = 32` `blastp` runs. `makedb` is not in that count. Each `S(e)` is indexed once and reused.

| Order | Variant | Sequence | Query order |
|---|---|---|---|
| 1 | `index0` | `J` | `J`, then `q` |
| 2 | `shuffle` | residues of `J` shuffled by `random.Random(20261122)` | `q`, then the shuffled sequence |
| 3 | `mutate` | the most frequent seed's `1` positions set to `X` | `q`, then that sequence |
| 4 | `random` | a length-matched draw | `q`, then that sequence |

The index-0 file is the position test. The other three keep `q` before the added sequence, which is the W1 order in which `q` preceded index 999. The shuffle, the mutated sequence, and the draw are each built once and reused for all four pairs.

`random.Random(20261122).shuffle` is the standard-library in-place shuffle of the residue list. The draw is a separate `random.Random(20261122)` instance. Each position is `choice` on `ARNDCQEGHILKMFPSTWYV`, the twenty letters of the DIAMOND amino-acid alphabet before `B`. The draw is not a permutation of `J`.

Suppression means the recorded twelve-field stock line is absent. A different line for the same pair is still suppression of that line. The result also records whether any twelve-field line for `(q, e)` is present. The prediction is scored on the stock line:

- `index0` is a hit when the stock line is absent.
- `shuffle`, `mutate`, and `random` are hits when the stock line is present.

A miss is a finding. The driver writes it and continues. It does not rerun the variant, does not pick a different seed, and does not drop the cell.

A replicate difference stops the job before any later variant. The comparison is the raw bytes of the two m8 files. The driver writes the pair, the variant, and the two SHA-256 values. Later pairs do not start. The prediction is not scored for that cell.

## Command

Every experimental `blastp` is `theta_nr` plus `--dbsize 209017843` plus `--tmpdir`. `theta_nr` is the JSON list in `carc/mp/PROTOCOL.md`. `--threads 2` is inside that list. The driver creates the `--tmpdir` directory before the process starts. `makedb` uses `--threads 2` and does not carry `--dbsize` or `-b`. The binary is not recompiled.

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`, `n = 575748`, `L = 209017843`. The driver checks the md5, then compares the parsed record count and the parsed letter total with those two integers. A mismatch stops the run before DIAMOND.

W1: `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`

md5 `73885735a402007a416ddcc7ef8b694a`. The parse is `engineering/fast_update.py` `read_fasta_fast`. A path under `workloads-20261120`, and a `GCF_` `protein.faa` name, is refused. The fresh-proteome workloads are not called.

The stock line is the twelve-field line in the recorded `theta_nr` stock m8. No new full-database stock is run.

| Workload | Stock | SHA-256 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8` | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |

Subset FASTA files are written in increasing index, as `>{header}\n{sequence}\n`. Query files for the variants are written in the order in the table above.

## Budget

The authorized experimental maximum is 32 `blastp` runs. The mask probe is one further `blastp` and is not part of the 32. The driver aborts before the process if a plan exceeds either number. `makedb` is outside the count.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, `16G`, `04:00:00`. The job does not request the node exclusively.

Output is `/scratch1/jjt_373/halo-carc/exploratory/jchar-${SLURM_JOB_ID}/`. The submitter sets `HALO_JCHAR` to an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the checkout is `/scratch1/jjt_373/halo-carc/checkout`. The driver applies the same refusal before DIAMOND.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true, `speed_claim` false.

`python3 -I carc/qcontext/jchar/driver.py --self-check` passes without a FASTA read and without DIAMOND. It checks the prediction sentences, the tantan decision, the two default patterns, the absent frequency cutoff, the 32-run cap, the separate shuffle and draw, the query order, that a replicate difference stops before a later variant, and that a miss is not repaired.
