# Claim changes in the manuscript (2026-11-16 model revision)

| Before | After | Why |
|---|---|---|
| Model kept the predecessor's assumption (I), record-subset invariance | (I) **removed**; replaced by **bounded locality (L)** on both inputs, with asymmetric radii w_Q, w_E | Pilots 4 and 4c: DIAMOND's output for a query depends on neighboring queries even against the full reference |
| Coupling class "C2-b: reference neighbors only" | Coupling on **both** the query and reference streams | Pilot 4 diagnosis, pilot 4c, pilot 4e |
| Raw contexts implicitly treated as what the tool sees | **Raw vs internal** contexts kept distinct; assumption (R) states what links them; O2/O3 open | The implementation compares raw residues; masking and block layout are internal |
| "Radius inference: smallest exact ŵ from probes; ship 2ŵ" (design) and "infers the halo radius by probing" (abstract) | Radii are **declared** (from source). Probes only **falsify**; finite probes can't establish sufficiency | Rare coupling (0–2 per 1,000 queries) means agreement on finite runs proves nothing universal |
| Proposition: an exact merge under C2-b (stub) | **Proposition 1 (exact replay)** with a four-part proof (completeness, content fidelity, exclusion, serialization), plus **Lemma 1 (completeness)** | Requested formalization; matches the implemented filter `query ∈ A ∧ subject ∈ U` exactly |
| Filtering described as "keep rows of C_q" | Filter keeps A × U; the **tripwire** counts kept rows with subject ∉ C_q; such rows stay in the output and fail the run; τ = 0 is not evidence of completeness | It matches the implementation; violations are never silently filtered |
| Δ⁺ described informally (halo meets changed or removed) | N defined by raw-context inequality across releases; deleted entries dropped from candidates, with their effect on survivors carried through N and (G) | Pilot 4d showed Δ-only selection misses pairs when Δ = ∅ |
| Evaluation Q2: "Does radius inference find the true window?" | "Do probes falsify undersized bounds?" | Same as above |


## Revision after the raw-vs-internal diagnostic (2026-11-16)
| Before | After | Why |
|---|---|---|
| (R)(i) per-record representation: assumed, unverified (O2 open) | Established from source for the pinned configuration (tantan is per record); other θ not traced | `diagnostics/raw_vs_internal/REPORT.md` |
| O3 (raw ⇒ internal context) listed as an open obligation | **Falsified** for the pinned configuration on both axes; Lemma 1's hypothesis does not hold for the implemented raw-context N, so completeness of the implemented selection is no longer argued | Registered diagnostic: 20/214 and 22/214 cases; all controls passed |
| Deleted entries' effect on neighbors "falls into N" | Captured only if the context comparison detects it; raw comparison may not | Same |
| — | Proposed record-level N_rec, under which Lemma 1 holds without O3; explicitly **not evaluated** | Source argument |
| Abstract: "provably reproduces … byte for byte" | "… given complete candidates"; adds that raw-residue change detection is insufficient under default masking | Same |
| O6: dbsize plus bit-score only | Adds the source-found auto-`--algo` dependence on actual database size | Source |

Unchanged: no headline numbers or speed claims in the abstract or introduction (TODO placeholders remain). The
independent validation appears in the evidence table **only as a correctness outcome** (5/5 exact, τ = 0), with no timing.
Historical pilot documents and outcomes were not edited.
