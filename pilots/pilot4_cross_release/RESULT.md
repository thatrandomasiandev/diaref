# Pilot 4 result: **KILL** as pre-registered. Cause found: query-side neighbor coupling.

Run 2026-11-16 on this Mac, frozen code at commit `2c3413f`. Raw: `results/pilot4.json`.
The exploratory follow-up (post hoc, not pre-registered) is in `results/exploratory_query_halo.json`.

## Inputs and controls
- 2026_01 md5 `5245b194…` and 2026_03 md5 `bc9d3985…` match v1. Entry and letter counts match.
- 1,000 queries from GCF_002853805.1, disjoint from pilot 1.
- S_new was byte-identical across two runs. Stock rows: old 105,805, new 105,900.

## Release diff (2026_01 → 2026_03)
| | Count | Fraction of new |
|---|---|---|
| Δ (new or edited, strict header+sequence hash) | 10,239 | f_Δ = 1.78% |
| Removed | 9,118 | |
| Neighbor-changed (16 before / 32 after) | 6,046 | |
| Δ⁺ | 16,285 | f_Δ⁺ = 2.83% (+59% over Δ) |
| Neighbor-changed at 48/48 | 6,274 | |

Causes of neighbor change: 3,859 next to an inserted or edited entry, 2,148 next to a removed or
moved entry, 39 via short entries.

## Arms
| Arm | Missing | Extra | Tripwire | Notes |
|---|---|---|---|---|
| **P** (main) | **2** | 0 | 0 | KILL |
| P_Δ (no neighbor-changed) | 2 (same two) | 0 | 0 | Δ⁺ not exercised by this draw |
| P_nohalo | 3 | 1 | 1 | reference-side coupling *was* exercised, so not blind |
| P_48 | 2 (same two) | 0 | 0 | radius isn't the problem |
| Naive (no replay) | 0 pairs | — | — | 73,023 of 105,900 lines differ (stale E-values) |

Indicative speedup for P: **2.77×** on searches only, 2.63× including `makedb`
(17.2 s stock vs 1.19 s discovery + 5.02 s replay). These are single laptop runs.

## Diagnosis of the 2 lost rows
Both lost rows (`WP_000631384.1` × `sp|Q6YR39|ECFA_ONYPE`, `WP_001257000.1` × `sp|B6JNX2|KTHY_HELP2`)
are on **stable subjects with byte-identical reference context**, present in the cache, in C_q,
and in the replay database. So reference-side selection was correct. The loss comes from the
query file:
| Test (same replay database) | Both rows present? |
|---|---|
| All 1,000 queries | **yes** |
| Only the 871 replayed queries (as in P) | **no** |
| Single query alone, vs replay database | no |
| Single query alone, vs the **full** 2026_03 database | **no** |

In both cases, the query's **file-order predecessor in the query file** had no candidates and was
dropped from the replay. DIAMOND's output for a query therefore depends on its neighbors in the
*query* stream. That is the same boundary-window coupling, on the other input. It violates TARE's
assumption **(I) record-subset invariance** for DIAMOND.

## Exploratory fix (post hoc; does not change the KILL)
The same halo rule applied to the query file: replay queries = queries with candidates plus their
file-order neighbors covering 16 before / 32 after; rows of halo queries are dropped.
| Radius | Query halo | Result vs stock |
|---|---|---|
| 16/32 | 121 queries | **byte-identical** (105,900 lines), tripwire 0 |
| 48/48 | 122 queries | **byte-identical**, tripwire 0 |

## What this means for the paper
1. **Halo must be two-sided across inputs:** reference halo and query halo. DIAMOND couples both
   inputs through the same window. That's a stronger, cleaner story (one mechanism, two axes),
   and a new failure of (I) that TARE v1 didn't report.
2. **TARE v1's audit oracle is affected for DIAMOND.** "Sample-only stock" is exactly a query
   subset, so a sampled audit without a query halo would itself be wrong. Any DIAMOND audit
   must carry the query halo.
3. **Even a plain stock run on one query differs from that query inside a larger file.**
   "Stock" output for DIAMOND is defined by the full query file, not by each query. The paper
   must define the reference output that way.
4. **Δ⁺ was not exercised here.** P_Δ lost only the same two query-side rows. 6,046
   neighbor-changed entries produced no hit change for these 1,000 queries. We have no evidence
   yet that Δ⁺ is needed, and no evidence it isn't. That needs a targeted test (synthetic
   or adversarial draw).
5. **Speed survives:** ~2.8× at f_Δ⁺ = 2.8% with an unbatched replay on the laptop. Replay
   dominates (5.0 s of 6.2 s), so batching is the lever, as in v1.

## Next
**Pilot 4b** (pre-registered, fresh query draw): two-sided halo (reference and query), plus
a must-fail arm with no query halo. Optionally, **pilot 4c**: an adversarial draw that targets
neighbor-changed entries so Δ⁺ is actually exercised.
