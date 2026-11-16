# Pilot 4e result: **PASS**: a strict-subset 16/32 query halo was sufficient for these subsets

Registration commit `a3d8186`. Run 2026-11-16 on this Mac. Raw output: `results/pilot4e.json`,
design indices `results/design_indices.json`.
**Reuses pilot 4b's 1,000-query file**, already evaluated in 4b and 4c. Another intervention, not
an independent draw. Full 2026_03 database in every arm. Pilot 4c's result and limits stand
unchanged.

## Controls
All identities matched (DIAMOND `f2671a9f…`, 2026_03 `bc9d3985…`, `.dmnd` `efb59b8b…`, Q
`73885735…` and its regeneration). S = S′: 107,092 rows, md5 `f113f1e4…`, the same as 4b and 4c.
Before any search, the design check found B_j ⊊ Q for both j, with **0 raw-context mismatches**.

## Design
| j | \|A_j\| | \|B_j\| | ρ_j | η_j (fraction of Q left out) |
|---|---|---|---|---|
| 0 | 500 | 750 | 1.500 | 0.250 |
| 1 | 500 | 752 | 1.504 | 0.248 |

## Arms (exact ordered byte comparison against T_j = π_{A_j}(S))
| j | T_j | N_j (no halo) | R_j (halo, projected) |
|---|---|---|---|
| 0 | 50,979 lines | **differs:** 5 missing, 1 extra; 2 queries affected | **byte-identical** |
| 1 | 56,113 lines | **differs:** 1 missing, 2 extra; 2 queries affected | **byte-identical** |

No order-only differences.

## Diagnostics
All 9 differing lines touch the window region of their query, and every affected query sits at
a **block edge**. Its dropped neighbor is on exactly the side the 16-before / 32-after window
predicts:
| Query index | Position in block of 4 | Dropped neighbor | Lines | Alignment touches |
|---|---|---|---|---|
| 680 (`WP_001226604.1`) | first | predecessor 679 | 5 missing | first 16 (all 5) |
| 712 (`WP_001264352.1`) | first | predecessor 711 | 1 extra | first 16 |
| 964 (`WP_101968873.1`) | first | predecessor 963 | 1 missing, 1 extra | first 16 |
| 335 (`WP_000568943.1`) | last | successor 336 | 1 extra | last 32 |

Query 680 was also affected in pilot 4c (it is the same query file).

## What this supports (and doesn't)
- **Supports:** sufficiency of the whole-record 16/32 query-halo construction for **these two
  subsets** in this pinned configuration (DIAMOND 2.2.5, these options, this E′, this Q). A halo
  that leaves out ~25% of the file restored exact output where dropping neighbors broke it.
  Unlike 4c, the halo here is a strict subset.
- **Does not establish:** a universal radius, minimality (a smaller halo might also suffice), or
  automatic radius inference. It makes no speed or Δ⁺ claim. The structural check covers raw
  residues, not DIAMOND's internal masked query representation.
