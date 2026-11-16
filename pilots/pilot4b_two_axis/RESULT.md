# Pilot 4b result: **INCONCLUSIVE** (query axis not exposed by this draw)

Registration commit `1c2fd64` (extends Codex's `63dac2c`). Run 2026-11-16 on this Mac.
Raw: `results/pilot4b.json`. Per the protocol, the draw is **not** redrawn.

## Controls and inputs
- Both releases, the genome, and the DIAMOND binary matched their registered md5s.
- 1,000 queries (seed 20261117), disjoint from pilots 1 and 4.
- S_new byte-identical across two runs. Stock rows: old 107,025, new 107,092 (floor 10,000 met).
- Diff identical to pilot 4 (same releases): f_Δ = 1.78%, f_Δ⁺ = 2.83%.

## Halo matrix (Δ⁺ selection, 16/32)
| Arm | Reference halo | Query halo | vs stock | Tripwire |
|---|---|---|---|---|
| **P** | yes | yes | **byte-identical** (107,092 lines, ordered) | 0 |
| P_noquery | yes | no | byte-identical | 0 |
| P_nohalo | no | yes | 5 missing | 0 |
| P_neither | no | no | 5 missing (the same 5) | 0 |

**Outcome rule:** P passed every exactness criterion (byte-identical, tripwire 0). The reference
axis was exposed (5 rows lost without the reference halo). The **query axis was not exposed**: no
query in this draw lost a hit when its neighboring queries were dropped. Under the registered
rule, that makes the run INCONCLUSIVE, not PASS.

Descriptive arms: P_delta (Δ only) was byte-identical, so **Δ⁺ was not exercised by this draw**.
P_48 was byte-identical. Naive reuse got 74,620 of 107,092 lines wrong (stale E-values).

## What it does and doesn't show
- **Shows:** with halos on both axes, a real 2026_01 → 2026_03 update reproduced stock exactly on a
  fresh draw, with no candidate violations. The reference halo was necessary (5 rows).
  Adding the query halo never hurt.
- **Doesn't show:** that the query halo is necessary. The only evidence for query-side coupling
  is still pilot 4's two rows, which were diagnosed post hoc. Query-axis exposure depends on which
  queries lack candidates and sit next to a query with a boundary-region hit. That's rare in a
  random 1,000-query draw (2 of 1,000 in pilot 4, 0 here).
- **Doesn't test Δ⁺:** a separate, targeted pilot is needed.

## Timing (arm P vs stock, single laptop run, descriptive)
| | Update | Stock | Ratio |
|---|---|---|---|
| Search only | 6.22 s | 16.87 s | 2.71× |
| + database builds | 6.56 s | 19.00 s (full write + makedb + search) | 2.57× (vs search only) |
| **Full update** (parse new + diff + whole arm) | **13.44 s** | 19.00 s | **1.41×** |
| Full update incl. old parse | 15.31 s | 19.00 s | 1.24× |

Full update breakdown: parse new 1.88 s, **Δ/Δ⁺ diff 4.44 s**, arm 7.12 s (of which searches
6.22 s, builds 0.34 s, Python prep and filtering ≈ 0.56 s). The pure-Python diff and parse cost
more than all the searches saved over subset builds. Next targets: store hashes and contexts in
the cache, and compute contexts incrementally. At this database size (Swiss-Prot, a 17 s
search), fixed overheads dominate. The ratio should improve at UniRef scale, but that is
untested.

## Next (each needs its own registration)
1. **Query-axis test (pilot 4c):** a construction that exposes query coupling by design. For
   example, take the pilot-4-style replay and drop the file-order neighbors of queries whose hits
   lie within 16/32 residues of an alignment boundary. Or use a synthetic tool with a known
   query-side window. A random redraw is not allowed.
2. **Δ⁺ test (pilot 4d):** queries chosen to hit neighbor-changed entries near their boundaries.
3. **Diff cost:** an engineering fix before any speed claim.
