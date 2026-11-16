# Pilot 4d: does neighbor change require Δ⁺ discovery? (pre-registered)

Registration is the git commit containing this file, `delta_plus_pilot4d.py`, and
`test_protocol_logic.py`. Record it in `run_commit.txt` before the first search. All output is
`PILOT` / `not_a_result: true`. Performance optimization is deferred. **This is a controlled mechanism
test of candidate selection, not a representative release update, not a byte-exact replay test, and
not a speed benchmark.**

## Reused inputs (disclosed)
This pilot reuses inputs that earlier pilots already evaluated: pilot 4b's ordered 1,000-query file Q,
and Swiss-Prot 2026_03 as the reference source. It is not an independent query draw.
| Input | Identity (verified; mismatch → CONTROLS_FAILED) |
|---|---|
| DIAMOND 2.2.5 | md5 `f2671a9f9a3ab3e42c8e65bea223212b` |
| Reference source = E₀ | Swiss-Prot 2026_03 FASTA md5 `bc9d398533e6df582b563c6c03093bd0`; 575,748 entries, 209,017,843 letters; `.dmnd` md5 `efb59b8bd46494c4c1edf504b6a3bfc5` |
| Q | `../pilot4b_two_axis/work/q1000.faa` md5 `73885735a402007a416ddcc7ef8b694a`; equals regeneration from pilot 4b's indices; 1,000 records; unique IDs |
| Options | `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2`, 12-column outfmt 6 |

**The complete ordered Q is the query file in every search,** so query context is never changed.

## Fixed deletion-only update (defined before any search)
- E₀ = (e₀, …, e_{n−1}) is Swiss-Prot 2026_03 in file order.
- **E₁ = (eᵢ : i mod 8 ≠ 7)**, in order. Every eighth entry is removed: 71,968 deletions,
  503,780 retained.
- Every retained entry is byte-identical (header and sequence), so **Δ = ∅**. This is checked with
  pilot 4's registered `diff()` (strict header+sequence hash).
- The deletion pattern is never changed after inspecting outputs.

## Neighbor-changed set
N = {e ∈ E₁ : C₁₆,₃₂(e; E₀) ≠ C₁₆,₃₂(e; E₁)}. C is the registered raw separator-joined context
function from pilot 4 (`contexts()`): the 16 residues before and 32 after each entry, with one
separator per record boundary. N is computed by pilot 4's `diff(E₀, E₁, 16, 32)["nchanged"]`, so
**Δ⁺ = N**. Recorded: the deleted indices, a hash of the retained identities, |N|, |N|/|E₁|, and
for every subject in a diagnostic pair, its old and new context.

## Oracle
- S₀ = P(Q, E₀) and S₀′ (repeat); S₁ = P(Q, E₁) and S₁′ (repeat). Each repeat must be byte-identical
  (otherwise CONTROLS_FAILED). Stock searches use their full database with no `--dbsize`.
- pairs(S) = set of (qseqid, sseqid). K = pairs(S₀), T = pairs(S₁), **G = T \ K**: the newly
  appearing pairs. Every subject of T is in E₁, so G consists of pairs on retained subjects.
- **Pair identity is deliberate.** Changed E-values alone are not a candidate-selection failure.

## Selection rules compared
- **Δ-only:** C_Δ = {(q, e) ∈ K : e ∈ E₁}. Δ = ∅, so Δ-only discovery returns nothing, and the search
  is **skipped**; no empty database is built.
- **Δ⁺:** discovery searches all of Q against D = N ∪ H^{E₁}₁₆,₃₂(N). H is the whole-record reference
  halo rule from pilot 1 (`halo()`), on E₁'s order; D is emitted in E₁ order. Pin
  `--dbsize` = total letters of E₁. F = discovery pairs whose subject ∈ N.
  **C₊ = {(q, e) ∈ K : e ∈ E₁ \ N} ∪ F.**
- Omissions: **M_Δ = T \ C_Δ**, **M₊ = T \ C₊**.

## Outcomes, in precedence order
1. **CONTROLS_FAILED:** an identity, construction (Δ ≠ ∅, duplicate IDs, wrong counts), determinism
   (S₀ ≠ S₀′ or S₁ ≠ S₁′), or command check fails.
2. **KILL:** M₊ ≠ ∅.
3. **INCONCLUSIVE:** M₊ = ∅ and M_Δ = ∅.
4. **PASS:** M₊ = ∅ and M_Δ ≠ ∅.

A PASS shows that Δ-only selection misses required pairs and that the registered Δ⁺ discovery
recovers candidate completeness **for this update**.

## Diagnostics (saved in full)
For every pair in G, M_Δ and M₊: qseqid, sseqid, whether the subject ∈ N, the subject's old and new
context, its E₀/E₁ indices, and the alignment coordinates from S₁ (qstart, qend, sstart, send, slen).
Also: whether each G pair's alignment touches the subject's first 16 or last 32 residues, and
pairs that are in K but not in T (lost pairs), as a descriptive count.

**Candidate inflation is reported separately from correctness:** |C_Δ|, |C₊|, |F|, |F \ T| (discovered
pairs that aren't in T; expected 0), |D| entries and letters, and |N|/|E₁|.

## Limits
No byte-exact replay claim (pair identity only), no claim of universal sufficiency of Δ⁺ or of the
16/32 radius, and no speed claim. A deletion-only, every-eighth-entry update is a constructed
stress pattern, not a representative release. No deletion-pattern changes or retries chosen for
a favorable outcome.
