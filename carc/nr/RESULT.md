# θ_nr qualification: result

**Registration.** `e135676`, then Amendment 1 at `c8e9747` (`run_commit.txt`).

**Production binary.** `598df3d1…` (unmodified) for all behavioral conclusions. The diagnostic ranking build
`8a5f80db…` was used only for the mechanism controls, and its outputs agreed with production byte for byte.

## Attempts
| Attempt | Job | State | Outcome |
|---|---|---|---|
| 1 | 14308010 (registration `e135676`) | COMPLETED, 11 min 11 s, 18.8 CPU-min, MaxRSS 1.73 GB | **INVALID**. All three mechanism controls failed: `/usr/bin/time` does not exist on the compute nodes (infrastructure). Build agreement was therefore never evaluated. Its comparison-1, comparison-2 and W5 observations matched attempt 2 and are kept in `results/attempt1/`. They were not used to decide anything |
| 2 | 14308291 (Amendment 1 `c8e9747`: measurement via `os.wait4`; nothing else changed) | COMPLETED, 13 min 39 s, 26.3 CPU-min, MaxRSS 1.69 GB | **QUALIFIED** |

## Comparison 1: update vs stock under θ_nr (attempt 2)
| Workload | stock rows | N_rec | candidate pairs | replay entries | query halo | rows dropped by filter | update wall (s) | EXACT |
|---|---|---|---|---|---|---|---|---|
| W1 dev | 107,092 | 16,855 | 107,092 | 92,582 | 123 | 2 | 19.3 | yes |
| W2 held-out | 105,798 | 16,855 | 105,798 | 86,594 | 116 | 1 | 18.8 | yes |
| W3 deletion | 93,618 | 145,099 | 93,618 | 81,492 | 135 | 3 | 26.2 | yes |
| W4 diag ref | 317 | 459 | 317 | 692 | 249 | 0 | 0.3 | yes |
| W5 targeted (60 queries) | 58,168 | 16,855 | 58,168 | 12,328 | 0 | 0 | 13.8 | yes |

On every workload:
- the two θ_nr stock runs were byte-identical, and the θ_nr cache was produced fresh;
- the update was PUBLISHED, with I, A, K, τ = 0 and completed all true;
- the update output was byte-identical to θ_nr stock, with M = ∅.

## Comparison 2: θ_CARC stock vs θ_nr stock on E1
**All five workloads byte-identical**: the same rows, no pairs found under only one configuration, no changed lines,
and the same order. On these inputs, `--no-ranking` did not change the original command's output.

## Mechanism controls (diagnostic build; 2026_03 as reference)
| Input | config | queries | chunk | queries > chunk (multi-chunk) | max seeded targets | early stops | targets not extended |
|---|---|---|---|---|---|---|---|
| W5 targeted | θ_CARC | 60 | 400 | 38 | 3,189 | **0** | 0 |
| W5 targeted | θ_nr | 60 | = target count | 0 | 3,189 | 0 | 0 |
| W1 dev | θ_CARC | 960 | 400 | 82 | 3,189 | **1** (WP_097506036.1) | 288 |
| W1 dev | θ_nr | 960 | = target count | 0 | 3,189 | 0 | 0 |
| W2 held-out | θ_CARC | 955 | 400 | 78 | 3,418 | 0 | 0 |
| W2 held-out | θ_nr | 955 | = target count | 0 | 3,418 | 0 | 0 |

- **W5 control: UNEXERCISED.** The targeted queries did reach the ranked, multi-chunk path (38 of 60), but none
  met the early-stop condition. Ranking was therefore **not** tested through W5.
- **The early-stop mechanism does execute under the original command.** In W1's stock search on 2026_03, query
  WP_097506036.1 stopped with 288 of its seeded targets unextended. On that input, the stock output was nevertheless
  byte-identical to θ_nr (comparison 2), so those targets produced no reportable row.
- Under θ_nr, every query took exactly one chunk and nothing stopped early, as the source argument predicts. The
  chunk equals the target count, matching the production probe 14307997.

## Original-configuration observation (W5)
The θ_CARC update against θ_CARC stock on W5 was EXACT: PUBLISHED, τ = 0, M = ∅, update wall 13.9 s. W5 did not
exercise the early stop, so this says nothing about replay under an executed early stop.

## Costs (descriptive, single runs)
- *Stock search wall time, θ_CARC vs θ_nr:* W1 20.7 vs 20.8 s; W2 20.6 vs 20.5 s; W3 16.7 vs 17.9 s; W4 0.2 vs
  0.2 s; W5 18.1 vs 17.9 s. There is no measurable difference at this resolution.
- *θ_nr update wall time:* listed in the comparison-1 table.
- *Memory:* the scheduler recorded a job MaxRSS of 1.69 GB. The runner discarded the per-search peak RSS it
  measured in the mechanism controls (an omission in `mechanism()`), so no per-search memory is reported.
- *Storage:* the run directory is on `/scratch1`, under `experiments/nr-qualify-14308291`.
- No benchmark was run.

## Decision
- **Guarantee:** within the stated contract, replay guarantees are only conditional on the remaining
  obligations, and they now require **θ_nr**. Under θ_nr the adaptive-ranking dependence is removed by source.
  Under θ_CARC it is not neutralized: it executes (1 early stop in 960 W1 queries) and, in source, depends on which
  targets are in the database.
- **Original command:** exactness against `diamond … θ_CARC` stays an **observation** on the tested inputs. Original
  replay was exact on W1–W5. θ_CARC stock equals θ_nr stock on W1–W5, so on these inputs the θ_nr guarantee target
  coincides with the original output. That equality is not guaranteed in general.
- **O6 under θ_nr:** the ranking item is DISCHARGED WITHIN THE STATED CONTRACT, by source and the production probe.
  The enumerated globals are discharged or enforced as before. The enumeration is not proven complete (for example,
  DP batching in SIMD lanes is untraced), so **O6 is not declared fully discharged**.
- **O1 stays OPEN. O8 stays SUPPORTED BY FINITE TESTS ONLY.**
