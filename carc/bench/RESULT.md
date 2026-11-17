# CARC benchmark: N_rec + `--no-ranking` update vs θ_nr stock (result)

**Run identity.**
- *Registration:* `3c3566e` (`run_commit.txt`), committed 21:23:32.
- *Job 14309142:* submitted 2026-11-16 21:23:35 with `--export=NONE`. It started 2026-11-17 02:01:33 after about
  4 h 38 min in the queue and ended 02:09:06, COMPLETED with exit 0.
- *Allocation:* `a04-08` (AMD EPYC 7513, `epyc-7513,hdr100`), **exclusive**. Slurm allocated all 64 CPUs of the node
  (`--exclusive`; the task requested 8), 32 GB.
- *Accounting (`sacct`):* elapsed 7 min 33 s, TotalCPU 14 min 03 s, batch-step MaxRSS 2.09 GB.
- *Run conditions:* the checkout ran `3c3566e`, all source hashes equal the registration table, and identities match.
  `HALO_BENCH_SMOKE` was unset; modules gcc/13.3.0, cmake/3.29.4, python/3.11.9, sqlite/3.43.2.
- *Record:* `results/result.json`, `results/job-14309142.out` and `.err`, `results/sacct.txt`. The run directory
  (5.9 GB) is on `/scratch1`.
- No retries; every measurement is kept. The background watcher on the Mac reported completion late (connection
  interruptions); the job itself was unaffected.

## Correctness: every registered check passed, 10/10 pairs
For each pair:
- the update was PUBLISHED with I, A, K, τ = 0 and completed all true;
- **O_U = O_F in exact ordered bytes**;
- τ = 0 and M = ∅;
- O_F is byte-identical to the workload's pair 0 (stock determinism).

Every discovery and replay search logged double-indexed, a single block (query block 1, reference block 1/1),
block size 2×10⁹, and unlimited targets. The pair order reproduces seed 20261203 exactly.

## Timing (every pair; T_F and T_U as registered)
| Workload | Pair | Order | T_F (s) | of which makedb / search | T_U (s) | s_i = T_F / T_U |
|---|---|---|---|---|---|---|
| W1_dev | 0 | U, F | 22.281 | 3.13 / 19.15 | 18.001 | 1.2378 |
| W1_dev | 1 | U, F | 21.891 | 2.75 / 19.14 | 17.887 | 1.2239 |
| W1_dev | 2 | U, F | 21.924 | 2.78 / 19.14 | 17.912 | 1.2240 |
| W1_dev | 3 | F, U | 21.940 | 2.78 / 19.16 | 17.947 | 1.2225 |
| W1_dev | 4 | F, U | 21.896 | 2.76 / 19.14 | 17.892 | 1.2238 |
| W2_heldout | 0 | F, U | 21.872 | 2.74 / 19.13 | 17.676 | 1.2374 |
| W2_heldout | 1 | U, F | 21.877 | 2.78 / 19.09 | 17.667 | 1.2383 |
| W2_heldout | 2 | F, U | 21.947 | 2.79 / 19.15 | 17.640 | 1.2442 |
| W2_heldout | 3 | U, F | 21.888 | 2.78 / 19.11 | 17.764 | 1.2322 |
| W2_heldout | 4 | U, F | 21.916 | 2.81 / 19.11 | 17.590 | 1.2459 |

- **s_W1_dev = 1.224** (median; range 1.223–1.238).
- **s_W2_heldout = 1.238** (median; range 1.232–1.246).

Each workload is reported separately; nothing is pooled. **On these two workloads the repaired configuration is
about 1.22–1.25× faster than matching θ_nr stock.** This does not generalize to larger databases (which are outside
the contract), other releases, or other machines.

**Cache fill** (untimed for s_i; one θ_nr stock search of the queries against 2026_01):
- W1: 24.4 s wall (search 19.1 s, 107,025 rows);
- W2: 24.1 s wall (search 19.1 s, 105,691 rows).

**The historical Mac 1.88× is not comparable.** It measured a different method (raw-context N, warm manifest), a
different configuration (θ, with ranking) and a different machine.

## Where the update's time goes (in-process stages, pair 0)
| Stage | W1 (s) | W2 (s) |
|---|---|---|
| parse both release FASTAs (gz) and queries | 3.16 | 3.11 |
| identity checks (O7) | 2.53 | 2.52 |
| diff and selection (Δ, N_raw, N_rec signatures) | 4.08 | 4.08 |
| select / halo / write | 0.54 | 0.53 |
| two `makedb` runs | 0.52 | 0.49 |
| two searches (discovery + replay) | 6.37 | 6.19 |
| filter, tripwire, publish | 0.11 | 0.11 |
| **in-process total** | 17.61 | 17.31 |

Process start-up and other overhead outside the stages add about 0.3–0.4 s per run (T_U − in-process total).

**Searches are now only ~36 % of T_U**: 6.3 s against 19.1 s for stock. About 9.8 s goes to Python work on the
**full** releases (parsing, identity checks, signature diff). The update's searches cover about a third of the full
search time; the wrapper's whole-release Python processing is what limits the speedup. This is an engineering
observation, not a claimed result.

## Sizes (both workloads share the release pair)
- Δ = 10,239; N_raw = 6,046; N_rec = 16,855; Δ⁺_rec = 27,094.
- Discovery database: 42,417 entries.
- **W1:** replay database 92,582 entries; U = 75,284; 869 queries with candidates; query halo 123; 107,092 candidate
  pairs; 2 halo or non-A rows dropped by the filter.
- **W2:** replay database 86,594 entries; U = 70,245; 869 queries with candidates; query halo 116; 105,798 candidate
  pairs; 1 row dropped.

## Memory (scoped; with a measurement defect disclosed)
- **Whole job:** Slurm batch-step MaxRSS 2.09 GB (sampled).
- **Update process (Python):** `RUSAGE_SELF` ≈ 1.74 GB in every pair. It holds both releases in memory.
- **DIAMOND children: not reliably measured.**
  - The registered measurement (`os.wait4` `ru_maxrss` per arm process, and `RUSAGE_CHILDREN` inside the update)
    reports **exactly the parent's own peak** for every child: 1,139,460 KB for both F commands in all W1 pairs,
    1,209,308 KB in W2, and 1,738,6xx KB for the update's children.
  - On Linux a child's recorded maxima include memory inherited at fork, so these figures are **upper bounds on the
    DIAMOND processes' peaks, not their actual peaks**.
  - **No DIAMOND peak-memory claim is made from this run.**
- **Storage:** per pair the F directory is 1.2 GB (the full `.dmnd` and output) and the U directory 226 MB (subset
  databases, logs, output). Each cache fill is 296 MB, including its own full old-release database; the cache itself
  is one `.m8` file plus metadata.

Note (2026-11-17): the workload key `W2_heldout` is a frozen identifier; under `PROTOCOL.md` both query sets are development data, not held out.
