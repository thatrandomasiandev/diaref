# Pilot 4d result: **PASS**: Δ-only selection misses required pairs; Δ⁺ recovers them

Registration commit `f53bcd0`. Run 2026-11-16 on this Mac. Raw output: `results/pilot4d.json`.
**Controlled mechanism test** (deletion-only, every eighth entry) of candidate selection, judged by
query–subject pair identity. Not a representative release update, not a byte-exact replay test,
and not a speed benchmark. Reuses pilot 4b's query file and Swiss-Prot 2026_03; not an
independent draw.

## Controls
All identities matched; E₀ `.dmnd` md5 `efb59b8b…`. Stock searches were deterministic (S₀ = S₀′,
S₁ = S₁′). S₀ md5 `f113f1e4…`, identical to pilots 4b, 4c and 4e. Construction checks passed:
E₁ = 503,780 entries (71,968 deleted), Δ = ∅, removed count = deletions.

## Sets
| Quantity | Value |
|---|---|
| \|N\| = \|Δ⁺\| (retained entries whose raw 16/32 context changed) | 113,628 (22.6% of E₁) |
| K = pairs(P(Q, E₀)) | 107,092 |
| T = pairs(P(Q, E₁)) | 93,618 |
| **G = T \ K** (newly appearing pairs) | **2**, both on subjects in N |
| Pairs lost (K \ T) | 13,476, nearly all on deleted subjects |

## Selection
| Rule | \|C\| | Omissions M = T \ C | Stale (C \ T) |
|---|---|---|---|
| Δ-only (discovery skipped, Δ = ∅) | 93,618 | **2** | 2 |
| **Δ⁺** (discovery on N + halo, `--dbsize` pinned) | 93,618 | **0** | 0 |

Δ⁺'s candidate set equals T exactly. Discovery found F = 19,555 pairs on N subjects, all of them
in T (F \ T = 0).

## The pairs
**Missed by Δ-only (G = M_Δ), recovered by Δ⁺:**
| Query | Subject | Subject in N | Alignment on subject | Touches |
|---|---|---|---|---|
| `WP_000587749.1` | `sp\|Q45291\|GALE_CORGL` (329 aa) | yes | 3–259 | first 16 |
| `WP_001146509.1` | `sp\|Q2P3E1\|LOLD_XANOM` (244 aa) | yes | 41–237 | last 32 |

Both new hits sit at the boundary the window predicts. A deleted neighbor changed the bytes the
stage-1 fingerprint reads, and that let a previously filtered seed pass.

**Stale under Δ-only (cached, but gone in E₁):** `WP_000135625.1` × `sp|A4WNY6|ATP6_CERS5` and
`WP_101968873.1` × `sp|Q9WY74|MURG_THEMA`. Neighbor change also removes hits. Under Δ⁺ these
subjects are re-discovered rather than trusted from the cache, so they drop out. (These two queries
were also affected by query-side changes in pilots 4b and 4e.)

## Candidate inflation (reported separately from correctness)
| | Δ-only | Δ⁺ |
|---|---|---|
| Discovery database | none (skipped) | 242,386 entries, 89.2 M letters (48% of E₁ entries) |
| Discovery work | none | makedb 0.83 s + search 7.31 s (vs 14.9 s for a full E₁ search) |

This deletion pattern is a stress case: one deletion every eight entries makes 22.6% of E₁
neighbor-changed. Real releases are far milder (pilot 4: 6,046 neighbor-changed of 575,748 = 1.05%).

## What this supports (and doesn't)
- **Supports:** neighbor changes alone (Δ = ∅) can create required query–subject pairs that Δ-only
  selection never discovers. The registered Δ⁺ discovery recovered every such pair **for this
  update**, with no omissions.
- **Doesn't establish:** byte-exact replay (pair identity only), universal sufficiency of Δ⁺ or of
  the 16/32 radius, Δ⁺'s necessity in real releases (pilots 4 and 4b found no case), or any
  speed result.
