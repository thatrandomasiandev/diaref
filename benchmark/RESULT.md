# Performance engineering and frozen benchmark: results

Benchmark registration `997aa81` (protocol `benchmark/PROTOCOL.md`). Engineering work `24b3d6c`.
Run 2026-11-16 on an Apple M4 Pro laptop. Raw output: `results/benchmark.json` and `results/pair_*_update.json`.
**Workload reuse, disclosed:** the real 2026_01 → 2026_03 update with pilot 4b's queries, which is the
same workload the optimization was profiled and developed on. No pilot code or result was modified.

## 1. Profile (engineering measurement, not a benchmark)
Frozen pilot 4b arm P path (`engineering/profile_4b.py`, `results/profile_frozen_path*.json` in
`../engineering/`). Stage timers sum to the directly measured total within 0.4 ms (timers are
contiguous; the gap is timer overhead).
| Stage | s |
|---|---|
| parse old | 1.87 |
| parse new | 1.85 |
| **diff** | **4.27** |
| select | 0.24 |
| halo | 0.06 |
| subset writes + final write | 0.11 |
| build (2× makedb) | 0.34 |
| search (2× DIAMOND) | 6.20 |
| filter | 0.12 |
| **Total (measured)** | **15.06** |

cProfile inside `diff()`: **4.0 s** came from one line, the diagnostic cause breakdown, which rebuilt
`{hash for each Δ entry}` (10,239 elements) once for each of the 6,046 neighbor-changed entries.
The rest: SHA-256 identity hashes for both releases ≈ 0.9 s, contexts ≈ 0.55 s. The suspicion was
confirmed by profiling before any change was made.

## 2. Optimizations (`engineering/fast_update.py`; frozen pilot runners untouched)
1. The invariant Δ-hash set is built once (diagnostic semantics unchanged).
2. Contexts are sliced from one separator-joined stream.
3. FASTA is parsed by whole-file decompress and split.
4. **Old-release manifest M₀:** ordered SHA-256 identities plus raw 16/32 contexts. It is bound to
   the old source md5, schema version, identity rule, context representation and radii, with a
   body checksum. Incompatible or corrupted manifests are rejected.

No change to options, radii, selection, ordering or output format.

## 3. Equivalence (`engineering/equivalence.py`, 27/27 pass; `results/equivalence.json`)
Parsers and contexts equal the frozen ones on both full releases and on Q. Δ, N, the cause breakdown,
and **C_q for every query** equal the frozen path's. The ordered query and reference subset
files (`P_disc.faa`, `P_q.faa`, `P_rep.faa`) are **byte-identical** to pilot 4b's. The final output
equals stock. The tripwire is 0. Both variants pass, with and without the manifest. The manifest is
rejected on wrong source, wrong radii, or a corrupted body.

## 4. Manifest cost
| | |
|---|---|
| T_M (build from old `.fasta.gz`: parse, hash, contexts, write) | 2.28–2.45 s (5 runs) |
| Storage | 48,268,983 bytes (48.3 MB) for 574,627 entries |
| Load + validate (inside T_U) | 0.36–0.37 s |

## 5. Frozen paired benchmark (5 pairs, order from seed 20261118, every run kept)
T_F: `makedb` from the new `.fasta.gz` plus full search and write. T_U: one update process from the
new `.fasta.gz` to final output (warm manifest). T_cold = T_M + T_U.
| Pair | Order | T_F (s) [build / search] | T_U (s) | T_M (s) | s_warm = T_F/T_U | s_cold = T_F/(T_M+T_U) | Output = stock | Tripwire |
|---|---|---|---|---|---|---|---|---|
| 0 | U, F | 19.01 [2.14 / 16.87] | 10.09 | 2.30 | 1.884 | 1.535 | F ✓ U ✓ | 0 |
| 1 | F, U | 18.95 [2.10 / 16.85] | 10.07 | 2.28 | 1.882 | 1.534 | F ✓ U ✓ | 0 |
| 2 | U, F | 19.28 [2.28 / 17.00] | 10.01 | 2.28 | 1.926 | 1.568 | F ✓ U ✓ | 0 |
| 3 | U, F | 18.72 [1.65 / 17.07] | 11.31 | 2.35 | 1.654 | 1.369 | F ✓ U ✓ | 0 |
| 4 | U, F | 19.22 [2.23 / 16.99] | 10.42 | 2.45 | 1.845 | 1.494 | F ✓ U ✓ | 0 |
| **Median** | | | | | **1.882** | **1.534** | | |

**Update stage split (median across pairs, in-process):** manifest 0.37, parse new 1.46, diff 0.93,
select 0.27, halo 0.05, writes 0.08, build 0.34, **search 6.20**, filter 0.12; in-process total ≈ 9.8 s.
Process start-up and the cache check add ≈ 0.3 s. Pair 3's diff took 1.88 s against ≈ 0.93 s in the
other pairs. That run is retained as measured; the cause wasn't diagnosed (shared laptop).

**Prerequisite, not in either arm:** cache fill, i.e. the old-release search of Q (16.9 s in pilot 4b)
plus the old full build. This is paid once per cache.

## 6. Reading the numbers
- On the same workload, the frozen pilot path took 15.06 s (profile). The optimized update takes
  ≈ 10.1 s, and the remaining overhead outside DIAMOND is ≈ 3.6 s, down from ≈ 8.9 s.
- **DIAMOND search now dominates** (6.2 s of ≈ 10.1 s). With the searches as they are, the ceiling is
  roughly T_F / 6.2 s ≈ 3×. Further gains need fewer or smaller searches (for example, batching the
  replay), not Python work.
- The **1.41×** figure in pilot 4b's write-up used a different baseline (it included a Python write of
  the full FASTA) and the unoptimized path. It is not directly comparable to 1.88×.
- Conditions: page cache not purged; shared laptop; development workload. The numbers are a
  measurement of overhead removed on this workload, not a general speed claim.
