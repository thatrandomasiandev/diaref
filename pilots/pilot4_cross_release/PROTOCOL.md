# Pilot 4: cross-release halo replay with neighbor-aware selection (Δ⁺)

Status: **DRAFT, not frozen.** Freeze by committing this file and `cross_release_pilot4.py` before
the first search. All output is labeled `PILOT` / `not_a_result: true`.

## Question
Pilot 1 showed halo replay is exact for one release. A real update starts from a cache computed
on the **old** release (Swiss-Prot 2026_01) and must reproduce a full search on the **new** one
(2026_03). In DIAMOND, an unchanged entry can gain or lose hits when its file-order neighbors
change. So selection must cover Δ⁺ = changed entries ∪ stable entries whose neighbor bytes
changed.

**Does cache + Δ⁺ discovery + halo replay reproduce the 2026_03 stock body byte for byte, and how
much of the speed survives Δ⁺ inflation?**

## Inputs
| Input | Identity |
|---|---|
| DIAMOND | 2.2.5 from pilot 1 (`../pilot1_halo/inputs/diamond`, md5 `f2671a9f9a3ab3e42c8e65bea223212b`) |
| Old: Swiss-Prot 2026_01 | 93,457,057 bytes, md5 `5245b19456d9a063b13c46602269bc5f`; 574,627 entries; 208,482,574 letters (v1 `reference_diamond_d0.json`) |
| New: Swiss-Prot 2026_03 | from pilot 1; md5 `bc9d398533e6df582b563c6c03093bd0`; 575,748 entries; 209,017,843 letters |
| Queries | GCF_002853805.1 (md5 `b170d133266427c46d87d99284e1fda3`); drop pilot 1's 300 indices (`Random(20261017)`), then `sorted(Random(20261202).sample(remaining, 1000))`. Disjoint from pilot 1. |

Command: identical to pilot 1 (`--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1
--threads 2`, outfmt 6 with 12 columns). Reporting is bit-score-thresholded (`--min-score`), so a
hit's existence doesn't depend on database size. All non-stock searches add
`--dbsize 209017843` (new release letters).

## Definitions
- **Entry identity:** SHA-256 of the full header line plus sequence. Any header edit counts as a
  change, which is conservative.
- **Δ:** new entries whose hash is absent from the old release. **Removed:** old hashes absent
  from new.
- **Context of an entry:** the B residues of the release byte stream immediately before it and
  the A residues immediately after it. Sequences are joined with one separator byte; the stream
  starts empty. Main setting: (B, A) = (16, 32), from the DIAMOND 2.2.5 source.
- **Neighbor-changed:** a stable entry whose (before, after) context differs between releases.
- **Δ⁺** = Δ ∪ neighbor-changed.
- **Halo H(X):** as in pilot 1 (whole file-order neighbors in the *new* release covering ≥ B
  before / ≥ A after; transitive over short entries). Subsets are written in new-release order.

## Procedure (arm P, main)
1. **Fill:** stock search of queries vs old release → cache rows.
2. **Discovery:** search all queries vs Δ⁺ ∪ H(Δ⁺); keep rows whose subject ∈ Δ⁺.
3. **Candidates:** C_q = {subjects of q's cached rows that are stable and not neighbor-changed}
   ∪ {discovered subjects for q}. U = ∪ C_q.
4. **Replay:** search queries with C_q ≠ ∅ vs U ∪ H(U); keep rows whose subject ∈ U.
   Tripwire (R4): count kept rows (q, s) with s ∉ C_q. Expected 0.
5. Compare the replay body with the new-release stock body.

## Arms
| Arm | Change from P | Purpose |
|---|---|---|
| **S_old** | stock vs 2026_01 | cache fill |
| **S_new**, **S_new2** | stock vs 2026_03, twice | reference + determinism control |
| **P** | — | main |
| **P_Δ** | selection uses Δ only (no neighbor-changed) | ablation: does Δ⁺ matter in this draw? |
| **P_nohalo** | Δ⁺ selection, no halo in discovery or replay | v1-style; expected to lose rows |
| **P_48** | (B, A) = (48, 48) for context and halo | margin sensitivity |
| **Naive** | cached stable rows reused unchanged + discovered rows, no replay | motivation: stale E-values |

## Outcomes (decided before running)
- **CONTROLS_FAILED:** an input check fails, or S_new ≠ S_new2.
- **INCONCLUSIVE:** S_new has < 10,000 rows; or **P_nohalo is exact** (the draw never exercises
  neighbor coupling, so halo isn't tested).
- **PASS:** P body equals S_new byte for byte **and** the tripwire is 0.
- **KILL:** otherwise. Record every differing row with its subject's status (Δ / neighbor-changed /
  stable), its boundary distances, and whether its old and new neighbors differ.
- P_Δ, P_48 and Naive are descriptive and don't change the outcome. If P_Δ is exact, say so
  plainly: "Δ⁺ was not exercised by this draw." That doesn't count as evidence Δ⁺ is unnecessary.

## Also recorded
- |Δ|, |removed|, |neighbor-changed|, f_Δ = |Δ|/|E′|, f_Δ⁺.
- Entries and letters of the discovery and replay databases.
- Wall time of every `makedb` and every search. Two speedup estimates against S_new search time:
  searches only, and searches plus makedb (prep cost).
- How neighbor-changed entries arise: next to an inserted entry, next to a removed entry, or next to
  an edited entry.

## Known risk this pilot can expose
Context is compared on **raw residues**. If DIAMOND masks target sequences (tantan, on by
default) and the masking of a neighbor's boundary residues depends on residues outside the window,
an edit far inside a neighbor could change the masked bytes inside the window. Raw-residue context
would miss that. A KILL whose differing rows sit next to an *edited* neighbor with an unchanged raw
context points here. P_48 partly probes it.

## Not decided by this pilot
- Batching (one replay per query group); here it's a single union replay.
- Timing quality: single runs on a shared laptop. Speedups are indicative only.
- Other release pairs, larger databases (UniRef), and other DIAMOND modes.
