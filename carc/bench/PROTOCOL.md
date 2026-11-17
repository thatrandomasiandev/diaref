# CARC benchmark: maintained N_rec + `--no-ranking` update vs matching θ_nr stock (registered)

Registration is the git commit containing this file, `run_bench.py`, `update_cli.py` and `carc/jobs/bench.sbatch`,
and `run_commit.txt` names it. One Slurm job, without `HALO_BENCH_SMOKE`, into a fresh directory. No reruns, no
discarded measurements, no new optimizations, no method changes. **A speedup below one is a valid result.** All
historical results stand unchanged, **including the Mac 1.88×, which belongs to a different method (raw-context N
with a warm manifest), a different configuration (θ, with ranking) and a different machine. It is not compared with
or pooled into this result.**

This experiment measures correctness on its workloads, and performance. It does **not** discharge O1 (bounded
locality), O8 (determinism) or the remaining O6 limitations; the batching item, for example, is supported only by
finite tests. Replay exactness stays *conditional exactness under θ_nr*.

## Frozen identities and configuration
- **Executable:** `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` (build 14307442), DIAMOND v2.2.5 `6dc5717`,
  gcc 13.3.0, Release.
- **Configuration θ_nr** (`halo/contract.py: THETA_NR`): `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1
  --threads 2 --outfmt 6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore
  --no-ranking`. The update's subset searches add `--dbsize <letters of 2026_03>`. `makedb` uses `--threads 8`, both in the
  F arm and inside the update.
- **Method:** the maintained `halo/update.py` (`update(..., theta=THETA_NR)`): record-level Δ⁺ (N_rec), two-axis halos
  (16/32), discovery and replay searches, filter, tripwire, and contract guards (I, A, K, τ = 0, completed). No manifest.
- **Releases:** Swiss-Prot 2026_01 (md5 `5245b194…`) → 2026_03 (`bc9d3985…`), as compressed `.fasta.gz`.
- **Workloads,** run in this order:
  1. **W1_dev:** pilot 4b's queries (`q1000.faa`, md5 `73885735…`);
  2. **W2_heldout:** the validation queries (`qv1000.faa`, md5 `69626920…`).
  
  **Both query sets have now been evaluated repeatedly** (pilots, the independent validation, the CARC suite and the
  θ_nr qualification), so neither is held out any longer.
- **Allocation:** one `epyc-7513` node, **`--exclusive`**, 1 task, `--cpus-per-task=8` (the widest subprocess is
  `makedb --threads 8`), 32 GB, account `biyik_1165`, partition `main`. Modules: gcc/13.3.0, cmake/3.29.4, python/3.11.9,
  sqlite/3.43.2. The job log records node facts.
- **Storage:** `/scratch1/jjt_373/halo-carc` (Lustre). The inputs are read from the same filesystem in every arm.
  **The filesystem and page caches are not purged**, and no cold-cache claim is made; every arm sees whatever the
  preceding arms left cached.

## Implementation hashes at registration
| File | SHA-256 |
|---|---|
| `carc/bench/run_bench.py` | `a2d197467bf59970bd712c16d79e3a4e5a123ab6938f2b7333f7102548ecd398` |
| `carc/bench/update_cli.py` | `af4cca8347fa9bc36d6051b4d800d9dfefb696a77a08c1540462270a9073ee8a` |
| `carc/jobs/bench.sbatch` | `718c9d13c22a14aa87677f57dd8c8dd260dff841a8723355925327d128c40cd1` |
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |
| `carc/env.sh` | `c29b55412651e2e6f5bde63196410156d57ddb56ec28b23a91dc2eca194bc303` |

## Timing boundaries
- **T_F** (full arm, fresh directory): wall clock from the start of `diamond makedb --in 2026_03.fasta.gz` to completion of
  `diamond blastp` writing its output (θ_nr, no `--dbsize`). The log contract check is done after T_F stops.
- **T_U** (update arm, fresh directory): wall clock of **one process**, `python3 -I carc/bench/update_cli.py`, from launch
  to exit. It includes:
  - interpreter start;
  - loading the cache metadata and checking the cache and binary hashes, the configuration, and the cache's recorded
    stock layout;
  - parsing **both** release FASTAs (the maintained method needs the old release; there is no manifest);
  - identity checks (I);
  - diff and selection (Δ ∪ N_rec);
  - halos;
  - writing the subsets;
  - two `makedb` runs and two searches, with pre-search bounds and post-search log checks (A, K);
  - filtering, the tripwire, and publication (renaming to `update_output.m8`).
- **Persistent state at U start:**
  - `uniprot_sprot_2026_01.fasta.gz`, `uniprot_sprot_2026_03.fasta.gz`;
  - the query FASTA;
  - `cache_fill/S0.m8` and `cache_fill/cache_meta.json` (per workload);
  - the DIAMOND binary.
  
  Nothing else: no database, no manifest, no subset files.
- **Outside timing:**
  - *Common setup:* identity checks, and the **cache fill**, which is a θ_nr stock search of the queries against 2026_01
    whose output becomes the cache. It is reported separately per workload, with its wall time and search time.
  - *Post-pair oracle comparisons:* output bytes, candidate completeness, and stock determinism against pair 0.
  - Writing the result JSON.
- **s_i** = T_F,i / T_U,i. **s_workload** = median over i = 1..5. Each workload is reported separately; nothing is pooled.

## Order (frozen)
- The order within each pair comes from `random.Random(20261203)`: one shuffle of `["F","U"]` per pair, W1's five pairs
  then W2's. The runner records it in `order`.
- Everything runs sequentially: one subprocess at a time, and no other experimental work in the allocation.

## Correctness (every pair; stop at the first failure)
- **Required:** the update is PUBLISHED, with every predicate (I, A, K, τ = 0, completed) true.
  - O_U,i = O_F,i in exact ordered bytes;
  - τ_i = 0;
  - M_i = pairs(O_F,i) \ C_i = ∅;
  - O_F,i = O_F,0 (stock determinism).
- **Labels:**
  - CORRECTNESS_FAILURE: any of the above fails, or the update is refused;
  - INFRASTRUCTURE_FAILURE: a command fails or crashes. In both cases every artifact and attempted measurement is kept;
  - INVALID: identities don't match. Nothing is run.

## Reported
- **Per pair:** T_F (with `makedb` and search walls, user and sys CPU), T_U, the update's internal stage times, s_i,
  the correctness checks, and the order.
- **Per workload:** the cache-fill cost, all five pairs, and the median s.
- **Sizes:** the update's Δ, N_rec, N_raw, discovery and replay entries, U, queries with candidates, and the query halo.
- **Memory**, clearly scoped:
  - for each arm process, `os.wait4`'s `ru_maxrss` (the **largest single process** in that process tree; **not** a
    simultaneous whole-job peak);
  - inside the update process, `RUSAGE_SELF` (Python) and `RUSAGE_CHILDREN` (the largest DIAMOND child);
  - the job's Slurm MaxRSS, from `sacct` after the job.
- **Scheduler accounting** from `sacct`.

## Development before registration (disclosed)
- **Job 14308964:** the first smoke submission, using this script with `--exclusive`. It was cancelled while still
  pending, so it never ran.
- **Job 14309102:** the smoke run, on the same script with the `--exclusive` line removed, a shared node, and
  `HALO_BENCH_SMOKE=1` (one pair per workload). It was written to `exploratory/bench-smoke-*`, labeled
  EXPLORATORY_SMOKE, and COMPLETED.
  - Both single pairs were correct.
  - Its timings were seen (T_F ≈ 21.8 s, T_U ≈ 18 s, s ≈ 1.2) but are **not** reported as results. They changed
    nothing in this protocol or the driver.

## Limits
- One release pair (Swiss-Prot, about 209 M letters), one node type (AMD EPYC 7513, AVX2), one binary, one configuration,
  two query sets of 1,000. Nothing generalizes to larger databases (the ≥ 256 MiB algorithm switch and multi-block
  layouts are outside the contract), to other releases, or to other architectures.
- Warm, shared Lustre caches.
