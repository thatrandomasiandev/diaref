# Benchmark: full rerun vs optimized two-axis halo update (frozen)

Registration is the git commit containing this file, `run_benchmark.py`, `run_update.py`, and
`../engineering/fast_update.py`. Record it in `run_commit.txt` before the first timed run. No speedup
target is a success criterion. The goal is to measure how much overhead can be removed
without weakening correctness.

## Workload (reused development workload, disclosed)
The real Swiss-Prot **2026_01 → 2026_03** update, with **pilot 4b's fixed 1,000-query file**. This is
the same workload used to profile and optimize the code (`../engineering/`), so it is a
development workload, not a held-out one. Results may be optimistic for unseen workloads.
| Input | md5 |
|---|---|
| DIAMOND 2.2.5 | `f2671a9f9a3ab3e42c8e65bea223212b` |
| New release (2026_03, `.fasta.gz`) | `bc9d398533e6df582b563c6c03093bd0` |
| Old release (2026_01, `.fasta.gz`), manifest source only | `5245b19456d9a063b13c46602269bc5f` |
| Query file Q | `73885735a402007a416ddcc7ef8b694a` |
| Cache S_old (prerequisite) | `8464ceb4167e9435c070fe12c8e5fbe1` |
| Stock oracle S_new | `f113f1e4a6582c978df5d1a15e536fd3` |

Search options are identical in both arms (`--min-score 40 -k 0 --motif-masking 0 -b 2.0
--comp-based-stats 1 --threads 2`, 12-column outfmt 6). Every `makedb` uses `--threads 8`. Update
searches pin `--dbsize` to the new release's letters, as in all pilots.

## Arms (both start from the same input: the new release's `.fasta.gz`)
- **F, the full rerun.** T_F = wall of `diamond makedb --in new.fasta.gz` (this covers read/prepare and
  the full build; DIAMOND reads gzip directly, with no Python preparation) + `diamond blastp` over the
  full database, writing its output (search + write). An engineering check showed this database
  has md5 `efb59b8b…` and its output equals S_new.
- **U, the optimized update (warm).** T_U = wall of one process, `python3 -I benchmark/run_update.py`,
  covering interpreter start; cache-metadata check (md5 of the cache); manifest load and validation
  (source md5, schema, identity rule, context representation, radii, body checksum); new-release
  parse; diff; selection; reference and query halos; subset FASTA writes; two `makedb`s; two searches;
  filtering; and the final output write.
- **Manifest M₀:** built fresh in each pair, before that pair's timed arms, and timed separately
  as T_M. Its bytes are recorded. "Warm" means a valid manifest exists. Its construction cost is
  reported as **T_cold = T_M + T_U** and **s_cold = T_F / T_cold**, next to **s_warm = T_F / T_U**.
- **Prerequisite, not timed in either arm:** the cache fill (searching Q against the full old
  release). Its search took 16.9 s in pilot 4b (`pilot4b.json` `stock.old_wall_s`); the old build is
  extra. This cost is paid once per cache and is reported, not hidden.

## Repetitions and order (frozen before timing)
Five pairs, run sequentially. The within-pair order comes from `random.Random(20261118)`, shuffling
`["F", "U"]` once per pair:
**pair 0: U, F · pair 1: F, U · pair 2: U, F · pair 3: U, F · pair 4: U, F.**
The runner recomputes this and aborts on mismatch. Every pair uses fresh directories, and no database
is reused between timed runs: each F builds its own full database, and each U builds its own subset
databases. Every measurement is retained, with no retries and no outlier removal.

## Correctness (checked on every run; stop on failure)
Each U output must equal S_new byte for byte with tripwire = 0. Each F output must equal S_new
byte for byte. Any failure stops the benchmark, and the partial record is kept.

## Reported
For each pair i: T_F,i (build/search split), T_U,i (in-process stage split), T_M,i, manifest
bytes, s_i = T_F,i / T_U,i (warm), and s_cold,i. Also the median of s_i (warm) and the median of s_cold,i.

## Conditions
Apple M4 Pro laptop, macOS, local APFS SSD. Shared machine; other user processes aren't
controlled. **Filesystem cache:** not purged (purging needs root). Inputs are re-read across runs
and are likely resident in the unified buffer cache for both arms after the first access. The first
timed arm may run partly cold, and alternating order spreads that effect. Timings are wall
clock (`time.perf_counter`) around whole processes.

## Not claimed
No claim for unseen workloads, other release pairs, UniRef or nr scale, cluster hardware, or
DIAMOND versions other than 2.2.5. The workload is the one the optimization was developed on.
