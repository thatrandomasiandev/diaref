# Pilot 4c result: **PASS**: query-side context dependence shown, and restored by the query halo

Registration commit `dee17be`. Run 2026-11-16 on this Mac. Raw output: `results/pilot4c.json`.
**Reuses pilot 4b's 1,000-query file; not an independent draw.** Full 2026_03 database in every arm.
No speed or Δ⁺ claim.

## Controls
DIAMOND, 2026_03, and Q matched their md5s. Q matched its regeneration from pilot 4b's stored
indices. Database md5 `efb59b8b…` (same as pilots 1 and 4b). S and S′ were byte-identical:
107,092 rows, md5 `f113f1e4…`, identical to pilot 4b's S_new.

## Arms
| j | T_j (expected) | N_j: A_j alone | H_j: A_j + query halo, projected |
|---|---|---|---|
| 0 (even, 500 queries) | 54,423 lines | **differs:** 10 missing, 7 extra (not order-only) | **byte-identical** |
| 1 (odd, 500 queries) | 52,669 lines | **differs:** 12 missing, 3 extra (not order-only) | **byte-identical** |

ρ₀ = ρ₁ = 2.0, and each halo union is exactly Q, as predicted before any search from record
lengths alone.

## Diagnostics
- 32 differing lines across **11 distinct queries** (of 1,000).
- **All 32 involve an alignment touching the query's first 16 or last 32 residues**
  (30 touch the first 16, 18 touch the last 32). That's consistent with the 16-before / 32-after
  fingerprint window reading across query boundaries.
- Removing neighbors causes **both losses and gains** of hits (22 missing, 10 extra). A query's
  output isn't monotone in its context. Different neighbor bytes can pass or fail the stage-1
  filter either way.

## Required disclosure (registered before the run)
Because the partition alternates, each H_j searched the **entire original query file**.
Its output md5 equals S's. So H_j = T_j amounts to "projecting the full search gives the full
search's projection." That is a determinism and filter check, not a test of the 16/32 radius. This
pilot shows:
1. **Query-side context dependence:** DIAMOND's output for a query depends on which other
   queries surround it in the query file (N_j ≠ T_j for both halves, with full reference, so
   no reference subsetting or candidate selection is involved).
2. **Restoration:** putting the original neighbors back restores the exact output.

It does **not** show that a 16/32 query halo is minimal or sufficient in general. That needs a
partition whose halo union is a strict subset of Q, under a separate registration.

## Meaning for the paper
- Query coupling is now shown under pre-registration (pilot 4 was post hoc). Removing every other
  query perturbs 11 of 1,000 queries; pilot 4b's natural candidate-based dropping perturbed none.
- Assumption (I), record-subset invariance, is **false for DIAMOND 2.2.5** in this configuration.
  Any method that searches a query subset needs a query halo. That includes TARE v1's sample-only
  audit oracle.
- Together with pilots 1 and 4b, the two-axis halo story has pre-registered support on both axes. The
  reference axis comes from pilot 4b (the reference halo was necessary, and exact with it). The
  query axis comes from 4c (dependence plus restoration, with the radius-sufficiency gap above).
