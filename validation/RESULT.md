# Independent validation result: **VALIDATED**

Registration `e2ee1af` (protocol `PROTOCOL.md`). Run 2026-11-16 on the benchmark laptop. Raw output:
`results/validation.json`, `results/pair_*_update.json`, and query indices in `results/query_indices.json`.

## Controls
- Implementation SHA-256 equal to the frozen values (`fast_update.py` `1f67af0e…`, `run_update.py` `73349a0e…`).
- Inputs matched. The exclusion procedure reproduced pilot 4b's query md5.
- New draw: md5 `696269204269639baa2617bacfb6088f`, as registered. 1,000 queries, disjoint from pilots 1, 4 and 4b, and
  therefore from every query used in development, the pilots and the benchmark.
- Oracle S_new_v = S_new_v′: 105,798 rows, md5 `3bee366dfadc4118facaf62646d02689`.
- Cache fill (prerequisite, outside the update): old build 2.08 s + search 16.96 s; 105,691 rows, md5 `46708e19…`.

## Correctness (all runs)
All **5/5 update outputs equal stock** byte for byte, **tripwire 0** on every update run, and all 5/5 full-rerun
outputs equal stock.

## Timing (benchmark accounting; every measurement kept)
| Pair | Order | T_F (s) [build / search] | T_U (s) | T_M (s) | s_warm | s_cold |
|---|---|---|---|---|---|---|
| 0 | F, U | 19.27 [2.35 / 16.93] | 9.98 | 2.45 | 1.932 | 1.551 |
| 1 | F, U | 18.98 [2.09 / 16.89] | 10.22 | 2.32 | 1.857 | 1.514 |
| 2 | F, U | 19.15 [2.25 / 16.90] | 10.22 | 2.33 | 1.873 | 1.526 |
| 3 | U, F | 19.10 [2.14 / 16.95] | 10.36 | 2.30 | 1.843 | 1.509 |
| 4 | U, F | 19.30 [2.36 / 16.94] | 9.95 | 2.34 | 1.939 | 1.570 |
| **Median** | | | | | **1.873** | **1.526** |

Update stages (in-process, typical): manifest 0.37, parse new ≈ 1.5, diff ≈ 1.0, select ≈ 0.28, halo 0.05,
writes ≈ 0.08, build 0.32–0.58, search ≈ 6.05, filter 0.11.

## Comparison with the development benchmark (same accounting)
Benchmark on the development queries: median s_warm 1.882, s_cold 1.534. Independent queries: 1.873 and 1.526.
On this machine and this release pair, the development workload did not materially inflate the
measured overhead removal.

## Scope and disclosures
- Independent in the queries only. The release pair (2026_01 → 2026_03), the genome, machine, DIAMOND build and
  options are shared with development. The diff, Δ⁺ and manifest are the same as in development.
- Page cache not purged. Shared laptop. During the run, the only other activity in this session was brief text
  editing and one `grep` over the paper sources. No other experiment ran concurrently.
- No claim for other release pairs, databases (UniRef or nr), hardware, or DIAMOND versions.
