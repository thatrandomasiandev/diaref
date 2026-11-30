# Setup facts

Each fact is the file that states it. This note does not change a registered result.

## Nodes

| Fact | Value | Source |
|---|---|---|
| Constraint | `epyc-7513` | `carc/s3/campaign/q2.sbatch` lines 5–9; `carc/s3/q4/q4_update.sbatch` uses the same account, partition, and constraint through the relaunch wrapper |
| Cores on that feature | 64 | `sinfo -p main` on discovery, 2026-11-30: `CPUS 64`, feature `epyc-7513` |
| Memory on that feature | 256000 MB | same `sinfo` line |
| Q2 request | 2 CPUs, 47G, 8 h | `carc/s3/campaign/q2.sbatch` (`--cpus-per-task=2`); launch line `--mem=47G` in `research/phase2/S3_LAUNCH_PACKAGE_v2.md` |
| Q4 request | 2 CPUs, 48128 MB | `research/phase2/S3_Q4_RESULT.md` request and the v3.1 sbatch lines |

## Programs

| Fact | Value | Source |
|---|---|---|
| DIAMOND version | 2.2.5 | `diamond version` on the binary below, gcc/13.3.0 loaded, 2026-11-30 |
| DIAMOND commit | `6dc57174369ba131d35a21db9735a48ac01e6610` | `research/paper2/draft/data/CONTEXT_SOURCE.md` first paragraph |
| DIAMOND binary | `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond` | `carc/s3/q4/driver.py` `DIAMOND_PATH` |
| DIAMOND sha256 | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` | `carc/s3/q4/driver.py` `DIAMOND_SHA256` |
| BLAST+ | 2.14.1, module `blast-plus/2.14.1` | `carc/blast_shard/REVIEW.md`; `research/paper2/draft/numbers.tex` `\BlastVersion` |
| MMseqs2 | tag `18-8cc5c`, commit `8cc5ce367b5638c4306c2d7cfc652dd099a4643f` | `research/paper2/draft/data/MMSEQS_CONTRACT.md` |

## Commands

`θ_def` is `halo/contract.py` `THETA`. `θ_nr` is `THETA_NR`, which is `THETA` plus `--no-ranking`. `θ*_nr` appends `--algo 0` (`carc/s3/q4/driver.py` `theta_star`). Q2 calls `theta_def()` (`carc/s3/runtime.py`), which refuses `--algo` and `--no-ranking`.

`θ_def`:

```
blastp --min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2 --outfmt 6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore
```

`θ_nr` is that argv plus `--no-ranking`.

`-k 0` is already in `θ_def`. An arm that only adds unlimited targets does not change the argv.

## Query sets

| Set | n | Letters | Path | Source |
|---|---:|---:|---|---|
| W1 | 1000 | not in the registry | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `carc/s3/q4/RELEASE_PAIRS.json` pair `swissprot_2026_03_2026_04_dev` workload W1; `numbers.tex` `\NqW` |
| \(T_E\) | 300 | not in the registry | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | same registry, workload TE; `\NqTe` |
| \(T_Q\) | 2000 |  | development query set named in the draft | `numbers.tex` `\NqTq` |
| \(Q\) on \(E^{(8)}\) | 100000 | 69693739 | `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/Q.faa` | registry pair `uniref50_2026_03_2026_04` queries; Q4 `update.json` field `q` (job 15107171) |

## Sample rule and sizes

\(E^{(m)}\) keeps a record when the SHA-256 of the UTF-8 accession, read as a big-endian integer, is 0 modulo \(m\), in stream order. \(E^{(32)}\subseteq E^{(8)}\) because \(8\mid 32\). Source: `research/phase2/S3_INVENTORY.md` and `carc/s3/q4/driver.py` `SAMPLE_RULE`.

| File | n | L | Source |
|---|---:|---:|---|
| \(E_0^{(8)}\) UniRef50 2026_03 | 4855094 | 1523433613 | Q4 `update.json` field `e0`, job 15107171; same pair in `RELEASE_PAIRS.json` |
| \(E_1^{(8)}\) UniRef50 2026_04 | 5153834 | 1590332395 | Q4 `update.json` field `e1`; `result.json` instrumentation `n_E1`, `L_E1`, job 15107172 |

## Source audit

Pinned commit `6dc57174369ba131d35a21db9735a48ac01e6610`. Rows are the cross-record reads opened in `research/paper2/draft/data/CONTEXT_SOURCE.md`. Direction is before or after the record. Letters are the distances that note computes.

| File | Function | Line | Side | Direction | Letters |
|---|---|---|---|---|---:|
| `src/search/stage2.h` | subject pointer, ungapped window | 111 | reference | before | 48 |
| `src/dp/ungapped_align.cpp` | `ungapped_window` 16-lane load | 243–255 | reference | after | 36 |
| `src/dp/ungapped_simd.cpp` | AVX2 load of the same window | 44–45, transpose | reference | after | 67 |
| `src/search/left_most.h` | `WINDOW_LEFT` / `WINDOW_RIGHT` | 73 | reference | before / after | 16 / 32 |
| `src/search/hamming/finger_print.h` | `FingerPrint::load` | 47, 76, 119 | reference | before / after | 16 / 20 past the end for a span-12 seed |
| `src/search/left_most.h` | `verify_hit` load | 44–45, 109 | reference | after | 31 |

The query-side pair the paper uses, \((16, 31)\), is `WINDOW_LEFT` 16 and the `verify_hit` distance 31. The reference pair \((48, 36)\) is the ungapped window's left extent and the 16-lane load. The opened AVX2 load is 67 letters past the last residue, which is greater than 36. So

\[
\max_{\text{rows on } Q}=(16,31)
\]

holds for the left-most and `verify_hit` rows in that note, and

\[
\max_{\text{rows on } E}=(48,36)
\]

does not hold for every opened reference row. The maximum after-distance in the note is 67.
