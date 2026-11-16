# Unresolved proof obligations (model of 2026-11-16)

Proposition 1 (exact replay) and Lemma 1 (completeness) in `sections/model.tex` are **conditional**. These
obligations are open. Each lists what would discharge it and what evidence exists so far. No pilot
discharges any of them universally.

| ID | Obligation | Needed for | Current evidence | Would discharge it |
|---|---|---|---|---|
| O1 | **Bounded locality (L)** with w_Q = w_E = (16, 32) on the *internal* representation, for all inputs | Prop. 1 (2), Lemma 1 | Pilots 1, 4b (reference), 4c (query dependence), 4e (query-halo sufficiency on two subsets), independent validation (5/5 exact). All finite | A source-level argument over DIAMOND 2.2.5: every code path that reads residue bytes for a seed stays within (16, 32) of the seed across record boundaries, on both query and reference, for this option set |
| O2 | **Per-record internal representation (R i):** encoding and masking of a record don't depend on its neighbors | Prop. 1 (2), Lemma 1 | None direct. Whole-record halos make it plausible but don't test it | Source inspection of the masking (tantan or seg) and alphabet-reduction paths; or a test that changes a neighbor and compares the encoded bytes of a record |
| O3 | **Raw-context sufficiency for N:** equal raw 16/32 contexts imply equal internal contexts across releases | Lemma 1 (the case e ∉ Δ⁺) | Pilot 4d (deletion-only) found no miss; pilot 4's protocol flagged the risk | O2 plus showing that masking inside the window depends only on residues inside the window; or the conservative rule "mark e if any record overlapping its window changed" (a different N, needing new equivalence checks) |
| O4 | **Block layout (R ii):** full and subset runs have the same reference and query block structure and perimeter padding | Prop. 1 (2) | All runs used `-b 2.0` with one reference block; queries ≤ 1,000 | Prove that the single-block assumption holds for the configuration, or extend the halo to block boundaries; this is open at UniRef/nr scale |
| O5 | **Output order (O):** row order depends only on row content and relative input order | Prop. 1 (4) | Byte-equal outputs in every exact run (ordering never differed) | Derive from DIAMOND's output sort and tie-break code |
| O6 | **Global pinning (G) is complete:** `--dbsize` plus bit-score thresholding covers every reference-wide quantity | Prop. 1 (2), Lemma 1 | E-values matched after pinning; row existence is independent of database size under `--min-score` | Enumerate reference-wide quantities read by DIAMOND 2.2.5 (database letters, sequence count, statistics parameters) from source |
| O7 | **Identity edge cases:** duplicate identical entries (equal SHA-256) and non-unique identifiers | Δ and N definitions (old_pos keeps the last index for a duplicated hash) | Runners reject duplicate identifiers; duplicate hashes were not checked separately | Define Δ and N over multisets with positions, or reject duplicate hashes explicitly |
| O8 | **Determinism (D)** beyond the tested configuration | All | Repeated stock searches byte-identical in every pilot (threads = 2) | Source argument, or tests at other thread counts (thread count is part of θ) |

Notes:
- The tripwire τ can falsify (CC) or (L) for pairs inside A × U. τ = 0 does not discharge any obligation.
- Probes (escalation pads, halo sweeps, neighbor restoration) can falsify O1 at a given radius. They cannot discharge it.
