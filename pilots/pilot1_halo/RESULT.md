# Pilot 1 result: **PASS** (PILOT, not a result)

Run 2026-11-16 on this Mac, code frozen at commit `8356043` (protocol committed before the first
search). Raw output: `results/pilot1.json`.

## Inputs matched TARE v1
- Swiss-Prot 2026_03 md5 `bc9d398533e6df582b563c6c03093bd0`: same as v1's recorded checksum.
  575,748 entries, 209,017,843 letters.
- DIAMOND 2.2.5 built from source commit `6dc5717` (v1's commit). Binary md5 `f2671a9f…` differs
  from v1's Mac build, as expected.
- Stock database md5 `efb59b8b…` and **stock output md5 `9bb21f27…` (31,377 rows) are identical
  to v1's**, so this is v1's exact failing case.
- Query file md5 `a703200e…` ≠ v1's `3e5efa5c…`. The stock body is byte-identical to v1's, so the
  difference is almost certainly header formatting, not query content. Recorded, not fatal.
- Stock repeat (A2) was byte-identical to A.

## Arms
| Arm | Database | Entries | Rows vs stock | Wall (s) |
|---|---|---|---|---|
| A stock | full | 575,748 | 31,377 (reference) | 15.1 |
| B subset U | hit subjects only | 26,797 | **6 missing** (v1's exact 6) | 1.43 |
| **C halo (16 before, 32 after), filtered** | U + 7,240 halo | 34,037 | **byte-identical** | 1.61 |
| C0 same DB, unfiltered | U + 7,240 halo | 34,037 | 1 extra row (from a halo entry) | 1.67 |
| N random pad (same count, non-adjacent) | U + 7,240 random | 34,037 | 6 missing | 1.62 |
| BC full + `--hamming-dist-boundary-check` | full | 575,748 | 40 missing from default output | 15.2 |

## Radius sweep (halo before, after, in residues; rows filtered to U)
| (b, a) | Missing | Exact? |
|---|---|---|
| (0, 0) | 6 | no |
| (8, 0), (16, 0) | 2 (XYLL3_ARATH, NUOI2_GEOMG: successor-dependent) | no |
| (0, 16), (0, 32) | 2 (VHUA_METVO, RPAA_SYNE7: predecessor-dependent) | no |
| (16, 16) | 0 | **yes** |
| (16, 32) | 0 | **yes** |
| (48, 48) | 0 | **yes** |

Before-only halos also restored the two CH10 (GroES) rows that v1 attributed to successors. The
likely reason is that the successor in question is itself the predecessor of another U entry, so
a before-halo pulls it in. Worth confirming entry by entry before the paper describes it.

## What this shows
1. **Halo replay reproduces the default output byte for byte** on the case TARE v1 refused.
2. **Adjacency is the cause, not database size:** the same number of random non-adjacent
   entries (N) fixes nothing.
3. **Both sides matter.** Each one-sided halo leaves exactly the rows that depend on the other
   side, consistent with v1's neighbor table.
4. **Filtering halo rows is necessary, not cosmetic:** unfiltered, a halo entry
   (`sp|Q73I70|CH10_WOLPM`) produced a hit absent from stock, because its own outer neighbor
   was wrong. That directly validates the "keep only rows of C_r" rule in Proposition 2.
5. **Cost is small here:** the halo adds 27% entries (26,797 → 34,037) and 27% letters
   (9.87 M → 12.54 M), with +13% replay wall time. Replay is ~9× faster than the full search on
   this single-release test.
6. **The existing flag is not a free alternative:** `--hamming-dist-boundary-check` changes 40 of
   31,377 default rows (0.13%). Halo keeps them.

## Caveats (it's a pilot)
- One query draw (300 proteins), one release, one thread count, `-b 2.0`, default sensitivity.
- (16, 16) was already exact, so this sample doesn't exercise the 32-byte after-window. The
  32 setting comes from source code, not data. Radius inference (Q2) needs synthetic ground truth.
- Single-release subset replay is **not** cross-release replay. Δ⁺ selection and the cache step are
  pilot 4.
- Short entries: 2,772 entries (0.48%) are < 16 residues, 6,282 (1.1%) < 32, 12,362 (2.1%) < 48.
  Transitive halos stay rare at Swiss-Prot scale.
