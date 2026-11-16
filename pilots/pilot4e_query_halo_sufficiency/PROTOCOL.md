# Pilot 4e: query-halo sufficiency (pre-registered)

Registration is the git commit containing this file, `query_halo_sufficiency_pilot4e.py`, and
`test_protocol_logic.py`. Record it in `run_commit.txt` before the first search. All output is
`PILOT` / `not_a_result: true`. Named 4e because "4d" is reserved for the deferred Δ⁺ test.

**Pilot 4c's result and stated limits are unchanged.** 4c showed query-side context dependence
and restoration with a halo equal to the full query file. This pilot is a separate registration
testing whether a halo that is a *strict subset* of the file is sufficient.

## Not an independent draw
This pilot **reuses pilot 4b's ordered 1,000-query file Q**, already evaluated in pilots 4b and 4c.
It is another pre-specified intervention on the same queries, not an independent draw, and must
not be pooled with 4b or 4c as independent evidence.

## Fixed inputs (verified; mismatch → CONTROLS_FAILED)
Identical to pilot 4c:
| Input | Identity |
|---|---|
| DIAMOND 2.2.5 | md5 `f2671a9f9a3ab3e42c8e65bea223212b` |
| E′ = Swiss-Prot 2026_03 | FASTA md5 `bc9d398533e6df582b563c6c03093bd0`; rebuilt `.dmnd` md5 `efb59b8bd46494c4c1edf504b6a3bfc5` |
| Q | `../pilot4b_two_axis/work/q1000.faa`, md5 `73885735a402007a416ddcc7ef8b694a`; equals regeneration from pilot 4b's stored indices; 1,000 records; unique IDs |
| Options | `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2`, 12-column outfmt 6, **no `--dbsize`** |

**Every search uses the full reference database E′.**

## Subsets (fixed now; never changed after observing outputs)
- Q = (q₀, …, q₉₉₉) in file order.
- **A_j = {qᵢ : ⌊i/4⌋ mod 2 = j}** for j ∈ {0, 1}: keep four consecutive queries, skip four, repeat.
- **B_j = A_j ∪ H^Q₁₆,₃₂(A_j)**, where H^Q₁₆,₃₂ is the same whole-record halo rule as pilots 1/4/4b/4c
  (`halo()` in `../pilot1_halo/halo_pilot1.py`). It is computed on Q's original order, with one
  separator byte per record and traversal across short records. The searched file B_j is emitted
  in original Q order.
- Before any search, the runner records the exact index lists of A_j, H_j and B_j and checks
  **A_j ⊆ B_j ⊊ Q**. If B_0 = Q or B_1 = Q → **INCONCLUSIVE (design)** and stop without searching.

## Structural check (before any search)
For every retained query q ∈ A_j: **C₁₆,₃₂(q; B_j) = C₁₆,₃₂(q; Q)**. C is the raw
separator-joined context, meaning the 16 residues immediately before q and the 32 immediately after
q in the concatenated sequence stream, counting one separator byte per record boundary. It uses
the same `contexts()` definition as pilot 4. A mismatch is **CONTROLS_FAILED**.
*This checks raw sequence context, not DIAMOND's internal masked representation of the queries.*

## Search arms (full E′ throughout)
| Arm | Definition |
|---|---|
| S, S′ | P(Q, E′), twice |
| T_j | π_{A_j}(S), the expected output |
| N_j | P(A_j, E′): no halo |
| R_j | π_{A_j}(P(B_j, E′)): with halo, halo-only queries filtered after search |

π_A keeps rows whose qseqid ∈ A, preserving exact bytes (including line terminators), order and
multiplicity.

## Equality and diagnostics
Byte-for-byte equality of ordered output bodies, with no sorting or normalization. An order-only
mismatch counts as a mismatch. Report missing-line and extra-line multisets separately from
order-only differences. Save every complete output file.

## Outcomes, in precedence order
1. **CONTROLS_FAILED:** an identity or structural check fails, a command fails, or S ≠ S′.
2. **INCONCLUSIVE (design):** B_0 = Q or B_1 = Q. Checked before searching; no searches are run.
3. **KILL:** R_0 ≠ T_0 or R_1 ≠ T_1.
4. **INCONCLUSIVE:** N_0 = T_0 and N_1 = T_1 (coupling not exposed by this design).
5. **PASS:** R_0 = T_0, R_1 = T_1, and at least one of N_0 ≠ T_0, N_1 ≠ T_1.

No partition changes, redraws or radius escalation within this registration.

## Measurements
For each j: |A_j|, |B_j|, ρ_j = |B_j|/|A_j|, η_j = 1 − |B_j|/|Q|. Also: the number of affected
queries (distinct qseqids with any differing line) and the missing, extra and order-only
counts for N_j and R_j. Record each search's row count, output md5 and wall time, and the
boundary diagnostics (qstart/qend near the query's first 16 or last 32 residues) for differing
lines.

## Claim boundary
A PASS supports the **sufficiency of this whole-record 16/32 halo construction for these two
subsets in this pinned configuration** (DIAMOND 2.2.5, these options, this E′, this Q). It does
**not** establish a universal radius, minimality, or automatic radius inference, and makes no
speed or Δ⁺ claim.
