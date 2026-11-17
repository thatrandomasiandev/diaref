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


## Revision after the N_rec evaluation (2026-11-16)
| Before | After | Why |
|---|---|---|
| N_rec proposed, "not evaluated"; Lemma 1 "holds with N_rec" asserted informally | N_rec defined via an exact dependency signature σ_w; **Lemma 2 (signature sufficiency)** with proof, under (R)(i) and a new explicit layout condition (K); N ⊆ N_rec stated | `nrec/PROTOCOL.md` §1–2 |
| O3 open/falsified with no replacement evaluated | O3 replaced: N_rec evaluated. Complete candidates and exact output on 4/4 workloads; all observed internal-context changes covered (by construction) | `nrec/RESULT.md` |
| O4 = replay block layout only | O4 also carries (K) for selection; logs confirm one block in every evaluated run; not proven | Same |
| — | Cost of the repair on the real update: \|Δ⁺\| +66%, discovery letters +27%, no new candidate pairs; timing descriptive, no speed claim | Same |
| Abstract: "A record-level rule follows from the source" | "...justified from the source under a stated layout condition, selected complete candidates, with byte-identical output, on four registered workloads" | Same |

Explicitly not claimed: that the raw rule ever lost a pair in practice (its defect was not exercised at the output level; this is not evidence the repair is unnecessary), or that the 1.88× benchmark transfers to the repaired method.

## Revision after the CARC investigation (2026-11-16)
| Before | After | Why |
|---|---|---|
| O4 "runs used one block, logs confirm" | O4 **enforced** as a contract restriction (bounds, all progress lines, provisional output); multi-block outside the contract | `halo/contract.py`; P2 detector control |
| O5 "assumed from observed byte equality" | **Discharged within the contract, given content fidelity**, from DIAMOND's sort and output code; registered tie case | `carc/O_REPORT.md`; P4 |
| O6 "other quantities not enumerated" | Enumerated (table in `carc/O_REPORT.md`). The algorithm switch is enforced. **Adaptive ranking with early termination is a newly identified, non-local dependence: OPEN.** `--no-ranking` is a separately identified configuration | source `align/extend.cpp:116–156, 273–336`; P3 |
| O7 "rejected by runners" | **Enforced** in maintained code before any indexed structure, search or cache use, including the printed-id rule | P1 7/7 |
| O1 open | Still **OPEN**, now with a concrete non-local mechanism (O6 ranking) named | source |
| Evidence from one machine | Adds a second platform (x86 AVX2, CARC), with stock and update compared under the same configuration; Mac equality reported only as an observation | CARC suite |

Not claimed: exactness beyond θ_CARC on the qualified binary and layout; any speed result on CARC (no benchmark rerun).

## Revision after the θ_nr qualification (2026-11-16)
| Before | After | Why |
|---|---|---|
| Replay "provably reproduces the stock output" of the original command, given complete candidates | The conditional guarantee targets **θ_nr = θ + `--no-ranking`** stock. For the original command, byte equality is an **observation** on the tested inputs (W1–W5), not a guarantee | θ's adaptive ranking stops extension early depending on the database's target set; it executed in W1 |
| O6 ranking item OPEN, with a claimed signed overflow | Overflow claim **retracted** (guarded; chunk = 400). Ranking item discharged within θ_nr; still OPEN under θ | source; production probe 14307997 |
| — | θ and θ_nr stock outputs byte-identical on all five tested workloads (observation) | comparison 2 |
| — | Targeted W5 control UNEXERCISED (no early stop); the mechanism was exercised only in W1 | mechanism controls |

Unchanged: original-configuration results and their status as observations; no speed claims; no benchmark rerun.

## Revision after the SIMD batching investigation (2026-11-16)
| Before | After | Why |
|---|---|---|
| "provably reproduces the stock output" | "conditional exactness under θ_nr, not an unconditional guarantee" | O1 and part of O6 remain open |
| O6: "SIMD batching untraced" | Traced. Lane isolation argued from source; no difference observed in 177 registered variants; classified **supported by finite tests only** | `carc/batch/` |

## Revision after the CARC benchmark (2026-11-17)
| Before | After | Why |
|---|---|---|
| Q3 placeholder; only the historical Mac 1.88× (raw-context N, warm manifest, θ) | Observed and scoped: median 1.224× and 1.238× for N_rec + θ_nr vs θ_nr stock on Swiss-Prot 2026_01→03, exclusive EPYC node; 10/10 pairs exact; 1.88× kept separate | `carc/bench/RESULT.md` (job 14309142) |
| — | Limiting factor: whole-release Python processing (about 9.8 s) versus 6.3 s of search; no memory claim for DIAMOND children (a measurement defect) | Same |
