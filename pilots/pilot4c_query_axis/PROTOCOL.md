# Pilot 4c: isolating query-side coupling (pre-registered)

Registration is the git commit containing this file, `query_axis_pilot4c.py`, and
`test_protocol_logic.py`. Record that commit in `run_commit.txt` before the first search. All output
is labeled `PILOT` / `not_a_result: true`. Δ⁺ testing and diff optimization are deferred. This pilot
makes **no speed claim and no Δ⁺ claim**.

## Not an independent draw
This pilot **reuses the ordered 1,000-query file Q from pilot 4b**, whose queries were already
evaluated there. It tests new, pre-specified interventions (query subsetting, with and without
query halo) on those queries. It is **not** an independent query draw, and its result must not be
pooled with pilot 4b as if it were.

## Fixed inputs (verified by checksum; mismatch → CONTROLS_FAILED)
| Input | Identity |
|---|---|
| DIAMOND 2.2.5 | `../pilot1_halo/inputs/diamond`, md5 `f2671a9f9a3ab3e42c8e65bea223212b` |
| E′ = Swiss-Prot 2026_03 | `../pilot1_halo/inputs/uniprot_sprot_2026_03.fasta.gz`, md5 `bc9d398533e6df582b563c6c03093bd0`. The database is rebuilt in a fresh work directory, and its `.dmnd` md5 must be `efb59b8bd46494c4c1edf504b6a3bfc5`, as in pilots 1 and 4b |
| Q | `../pilot4b_two_axis/work/q1000.faa`, md5 `73885735a402007a416ddcc7ef8b694a`, 1,000 records, no duplicate IDs. It must also equal the file regenerated from `../pilot4b_two_axis/results/query_indices.json` and the genome |
| Options | pilot 4b's: `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2`, 12-column outfmt 6. **No `--dbsize`**: every arm searches the full E′ |

The **full reference database is used in every arm.** No reference subsetting and no candidate
selection, so neither can explain a difference.

## Definitions
- Q = (q₀, …, q₉₉₉) in file order. **A₀ = {qᵢ : i mod 2 = 0}**, **A₁ = {qᵢ : i mod 2 = 1}**.
  Fixed now; never changed after observing results. File order is preserved everywhere.
- P(X, E′) is the ordered output body of searching query file X (records in Q order) against E′.
- π_A(·) keeps only output lines whose first field (qseqid) is in A, preserving order and every byte
  of every kept line, including its line terminator.
- H^Q₁₆,₃₂(A) is the set of whole records of Q, outside A, needed so that each member of A has ≥ 16
  residues before and ≥ 32 after it in the separator-joined stream of the searched file. Count one
  separator byte per record and traverse short records. This is the same rule as pilots 1, 4 and 4b
  (`halo()` in `../pilot1_halo/halo_pilot1.py`), computed on Q's order.

## Arms
| Arm | Definition |
|---|---|
| S, S′ | P(Q, E′), twice (determinism control) |
| T_j | π_{A_j}(S), the expected output, j ∈ {0, 1} |
| N_j | P(A_j, E′): subset, **no query halo** |
| H_j | π_{A_j}(P(A_j ∪ H^Q₁₆,₃₂(A_j), E′)): subset **with query halo**, halo-only queries filtered out after search |

## Predicted property (computed from Q's record lengths, before any search)
Every record of Q has ≥ 14 residues, and every member of A₁ (A₀) is adjacent to a member of A₀ (A₁).
So H^Q₁₆,₃₂(A_j) = Q \ A_j, and **A_j ∪ H^Q(A_j) = Q, giving ρ₀ = ρ₁ = 2.0.** The runner recomputes
this and records it. Consequence, **disclosed now:** with this partition, each H_j searches the
entire original query file. A PASS would show that DIAMOND's output for a query depends on its
query-file context (N_j ≠ T_j) and that restoring the context restores it (H_j = T_j). It would
**not** establish that the 16/32 radius is minimal or sufficient in general, because the halo
restores everything. Radius sufficiency needs a different partition and a separate registration.

## Equality
Byte-for-byte equality of the ordered output body: same lines, same order, same multiplicity, same
numeric formatting, same line endings. No sorting, parsing or normalization before comparison.
Diagnostics report separately:
- missing lines (multiset in expected, not in observed) and extra lines (the reverse);
- **order-only difference:** identical multisets, different order.

## Outcomes, in precedence order
1. **CONTROLS_FAILED:** any input check fails, any DIAMOND command fails, or S ≠ S′.
2. **KILL:** H₀ ≠ T₀ or H₁ ≠ T₁.
3. **INCONCLUSIVE:** N₀ = T₀ **and** N₁ = T₁ (query coupling not exposed).
4. **PASS:** H₀ = T₀ and H₁ = T₁, and at least one of N₀ ≠ T₀, N₁ ≠ T₁.

No redraws, no alternative partitions, no radius changes within this registration.

## Recorded for every arm
Query indices searched, halo indices, output md5, row count, elapsed time, and for comparisons,
the missing, extra and order-only diagnostics. Also ρ_j, and whether the halo union equals Q.
For each N_j line that differs, record the query's index and its neighbors' indices in Q. Record
the qstart/qend of the alignment and the query length, to show whether the alignment touches the
first 16 or last 32 residues of the query.
