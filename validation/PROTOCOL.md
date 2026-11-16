# Independent validation of the optimized update (pre-registered)

Registration is the git commit containing this file and `run_validation.py`. Record it in
`run_commit.txt` before the first search. **No redraws. Every measurement is kept. No speedup
target.**

## Purpose
The benchmark (`../benchmark/RESULT.md`) measured the optimized update on the same workload it was
developed and profiled on. This run validates **correctness** and **re-measures complete update time**
on a query draw that no development, pilot, or benchmark step has seen.

## Frozen implementation (unchanged since benchmark registration `997aa81`)
| File | SHA-256 |
|---|---|
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |
| `benchmark/run_update.py` | `73349a0e0c4e14739c53d8c0c849be400e587189b8ac747a84de1e205dbd4506` |

The runner aborts (CONTROLS_FAILED) if either file differs.

## What is and isn't independent (disclosed)
- **Independent:** the queries. A fresh draw of 1,000 proteins from GCF_002853805.1, disjoint from pilots 1, 4,
  and 4b. Pilots 4c, 4d, 4e and the benchmark reused 4b's queries, so the draw is disjoint from every query
  used so far. Procedure: reconstruct pilot 1 (`Random(20261017)`, 300), pilot 4 (`Random(20261202)`,
  1,000 from the rest) and pilot 4b (`Random(20261117)`, 1,000 from what remains). This procedure
  reproduces 4b's query md5 `73885735…`. From the remaining 2,817, take
  `sorted(Random(20261119).sample(remaining, 1000))`. Expected query-file md5
  **`696269204269639baa2617bacfb6088f`**, computed from sequences only, before any search.
- **Not independent:** the release pair (Swiss-Prot 2026_01 → 2026_03), the genome, the machine, the DIAMOND build
  and its options. The diff, Δ⁺ and manifest are the same as in development. Only the query-dependent
  parts are new: cache, candidates, replay sets, query halos and output.

## Inputs (md5-verified; mismatch → CONTROLS_FAILED)
DIAMOND `f2671a9f…`, 2026_03 `bc9d3985…`, 2026_01 `5245b194…`, genome `b170d133…`, query file `69626920…`.

## Procedure
1. **Cache fill (prerequisite; timed and reported, not part of the update):** `makedb` from the old
   `.fasta.gz`, then search the query file against it → S_old_v. Its md5 goes into the cache metadata
   that the update checks.
2. **Oracle:** `makedb` from the new `.fasta.gz`, then search the query file twice → S_new_v, S_new_v′.
   They must be byte-identical (else CONTROLS_FAILED).
3. **Five timed pairs**, run sequentially. The within-pair order is frozen from `random.Random(20261120)`
   (shuffle `["F","U"]` once per pair): **pair 0: F, U · pair 1: F, U · pair 2: F, U · pair 3: U, F · pair 4: U, F.**
   Accounting is identical to the benchmark:
   - **T_M:** fresh old-release manifest per pair, built before that pair's arms; timed separately.
   - **F:** wall of `diamond makedb --in new.fasta.gz` (fresh directory) plus the full `blastp` writing output.
   - **U:** wall of one process, `python3 -I benchmark/run_update.py` (frozen), from the new `.fasta.gz` to final
     output with the warm manifest. It covers interpreter start, the cache md5 check, manifest
     validation, parse, diff, selection, halos, subset writes, two `makedb`s, two searches, filtering
     and the output write.
   - Fresh directories, and no database reused between timed runs.
   Options identical to the benchmark and all pilots.

## Correctness requirements (every run; stop on first failure)
- **output_optimized = output_stock:** every U output equals S_new_v byte for byte (ordered, exact).
- **tripwire = 0** on every U run.
- Every F output equals S_new_v.

## Outcomes
- **CONTROLS_FAILED:** an identity check fails, the implementation checksum differs, the draw md5 differs, a
  command fails, or S_new_v ≠ S_new_v′.
- **FAIL:** any correctness requirement fails. The run stops, and the partial record is kept.
- **VALIDATED:** all 5 U and 5 F runs are exact, with tripwire 0 throughout.

Timing is reported whatever the outcome: per pair, T_F, T_U, T_M, s_warm = T_F/T_U, s_cold = T_F/(T_M+T_U),
plus their medians and the cache-fill prerequisite time. No timing threshold affects the outcome.

## Conditions
Same Apple M4 Pro laptop and macOS as the benchmark. Local APFS SSD. Page cache not purged. Shared machine.
