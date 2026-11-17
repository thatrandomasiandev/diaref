# Unresolved proof obligations (model of 2026-11-16)

Proposition 1 (exact replay) and Lemma 1 (completeness) in `sections/model.tex` are **conditional**. These
obligations are open. Each lists what would discharge it and what evidence exists so far. No pilot
discharges any of them universally.

| ID | Obligation | Needed for | Current evidence | Would discharge it |
|---|---|---|---|---|
| O1 | **Bounded locality (L)** with w_Q = w_E = (16, 32) on the *internal* representation, for all inputs | Prop. 1 (2), Lemma 1 | Pilots 1, 4b (reference), 4c (query dependence), 4e (query-halo sufficiency on two subsets), independent validation (5/5 exact). All finite | A source-level argument over DIAMOND 2.2.5: every code path that reads residue bytes for a seed stays within (16, 32) of the seed across record boundaries, on both query and reference, for this option set |
| O2 | **Per-record internal representation (R i):** encoding and masking of a record don't depend on its neighbors | Prop. 1 (2), Lemma 1 | **Discharged for the pinned configuration by source analysis** (`diagnostics/raw_vs_internal/REPORT.md`): per-residue encoding; `mask_seqs` masks each record separately; tantan reads only `seq[0..len)`. Registered diagnostic: 0/428 focal records had their own bytes changed | Remaining: other θ (SEG, motif masking, query-indexed or lazy masking, other sensitivity modes), not traced |
| O3 | **Raw-context sufficiency for N** — *replaced* | Lemma 1 (the case e ∉ Δ⁺) | FALSIFIED for the pinned configuration (registered diagnostic, 20/214 and 22/214). **Replaced by N_rec** (`nrec/`): Lemma 2 (signature sufficiency) gives the hypothesis Lemma 1 needs, under (R)(i) and layout condition (K). Registered evaluation (`nrec/RESULT.md`, 33c3907): construction 15/15, N_raw ⊆ N_rec on 3 transitions, all observed internal-context changes covered (by construction), M_rec = ∅ and exact output on 4/4 workloads; raw rule also exact (defect not exercised) | Nothing further for O3 itself. Lemma 2 shifts the burden to (K) (see O4) |
| O4 | **Block layout (R ii) and condition (K):** full-release and subset runs use one reference and one query block, with perimeter padding ≥ max(b, a) | Prop. 1 (2); Lemma 2 (K) | All runs `-b 2.0`; DIAMOND logs in the N_rec evaluation show query block 1, reference block 1/1, double-indexed in every stock and subset run | Prove that the single-block assumption holds for the configuration, or extend halos and signatures to block boundaries; open at UniRef/nr scale |
| O5 | **Output order (O):** row order depends only on row content and relative input order | Prop. 1 (4) | Byte-equal outputs in every exact run (ordering never differed) | Derive from DIAMOND's output sort and tie-break code |
| O6 | **Global pinning (G) is complete:** `--dbsize` plus bit-score thresholding covers every reference-wide quantity | Prop. 1 (2), Lemma 1 | E-values matched after pinning; row existence is independent of database size under `--min-score` | Enumerate reference-wide quantities read by DIAMOND 2.2.5 (database letters, sequence count, statistics parameters) from source Also, source (`double_indexed.cpp:283–291`): automatic `--algo` depends on actual database letters (< 256 MiB → double-indexed), not `--dbsize`. Pin `--algo` for large databases |
| O7 | **Identity edge cases:** duplicate identical entries (equal SHA-256) and non-unique identifiers | Δ and N definitions (old_pos keeps the last index for a duplicated hash) | Runners reject duplicate identifiers; `nrec.selection` also rejects duplicate hashes (the frozen path does not check them) | Define Δ and N over multisets with positions, or reject duplicate hashes explicitly |
| O8 | **Determinism (D)** beyond the tested configuration | All | Repeated stock searches byte-identical in every pilot (threads = 2) | Source argument, or tests at other thread counts (thread count is part of θ) |

Notes:
- The tripwire τ can falsify (CC) or (L) for pairs inside A × U. τ = 0 does not discharge any obligation.
- Probes (escalation pads, halo sweeps, neighbor restoration) can falsify O1 at a given radius. They cannot discharge it.

## Status on CARC under θ_CARC (2026-11-16; `carc/osuite/RESULT.md`, `carc/O_REPORT.md`)
Scope: production binary `598df3d1…` (pinned source rebuilt with gcc 13.3 on AMD EPYC 7513; AVX2 path observed at run
time), θ options, 2 threads, a single block, databases under 256 MiB. Nothing below generalizes beyond that.

| ID | Classification | Source argument | Wrapper enforcement | Experimental evidence |
|---|---|---|---|---|
| O1 | **OPEN** | Fingerprint radius (16, 32) re-established for AVX2 (`finger_print.h:59–78`); other boundary reads untraced; O6's ranking heuristic is non-local | tripwire (falsification only) | none establishes it |
| O2 | **DISCHARGED WITHIN THE STATED CONTRACT** | per-residue encoding; per-record tantan (architecture-independent) | — | x86 layout dump agrees |
| O3 | **FALSIFIED** (raw rule); replaced by N_rec + Lemma 2 under (K) | — | — | Mac diagnostic |
| O4 | **ENFORCED AS A CONTRACT RESTRICTION** | single-block bound; delimiter and 256-byte padding layout | letter bounds before; all progress lines after; cache stock facts; provisional output | P2 detector (2 query blocks, 5 reference blocks: refused); x86 layout dump |
| O5 | **DISCHARGED WITHIN THE STATED CONTRACT, given content fidelity** | total order (e-value, score, block id); ReorderQueue by query index; no length sort; one HSP per pair | — | P4 exact, ties exercised (18 groups; 4 shifted) |
| O6 | **OPEN** (one item); the rest discharged or enforced | size → E-value pinned; algorithm switch on actual size; ranking chunk multiplier 1; ranking early termination per query is non-local | refuse ≥ 256 MiB; require `Algorithm: Double-indexed` | P3: query-indexed on 418 M letters even with `--dbsize`; `--no-ranking` equal to θ on one input (observation) |
| O7 | **ENFORCED AS A CONTRACT RESTRICTION** | DIAMOND enforces no uniqueness; printed id = title cut at the first delimiter | `check_records` per input, before any indexed structure, search or cache use | 14 unit tests; qualification rejections; P1 7/7 |
| O8 | **SUPPORTED BY FINITE TESTS ONLY** | — | — | repeated stock runs byte-identical in every CARC workload |

**Publication rule (maintained code):** publish ⇒ I ∧ A ∧ K ∧ (τ = 0) ∧ completed. These guards do not establish
candidate completeness or bounded locality.

## Update after the θ_nr qualification (2026-11-16; `carc/nr/RESULT.md`)
- **Configuration:** θ_nr = θ_CARC + `--no-ranking`, QUALIFIED on W1–W5 (attempt 2, job 14308291). Update = θ_nr stock in exact
  ordered bytes, τ = 0, M = ∅.
- **O6 under θ_nr:** the adaptive-ranking item is **DISCHARGED WITHIN THE STATED CONTRACT** (source `extend.cpp:117–118`; production
  probe; diagnostic controls). Enumerated globals: discharged or enforced. Completeness of the enumeration: **OPEN** (DP batching
  untraced). O6 is therefore not discharged as a whole.
- **O6 under θ_CARC:** the ranking item stays **OPEN**. The early stop executes (1 of 960 W1 queries; 288 targets unextended) with no
  output effect on the tested inputs.
- **Correction:** the earlier statement that `make_multiple(INT64_MAX, 32)` overflows was wrong. `util.h:216–217` guards it,
  and the chunk is 400.
- **Unchanged:** O1 OPEN; O8 SUPPORTED BY FINITE TESTS ONLY.

## Update after the SIMD batching investigation (2026-11-16; `carc/batch/`)
- **Batching under θ_nr:**
  - *Source* (`carc/batch/SOURCE_TRACE.md`): per-target gapped filter, chaining and bin choice; per-lane saturation, overflow
    and traceback. Shared within a batch: only the band geometry, masked per lane by `STRICT_BAND`.
  - *Registered tests* (job 14308900): 177 variants, 0 focal content changes, 0 ordering violations. Mechanisms covered at
    L−1/L/L+1: int8 (32), int16 (16), overflow merge, reversed big-DP path.
  - *int32* has lane width 1 (source).
  - *Not exercised:* task splitting; shared band > own band in the int8 and reversed classes.
- **O6 under θ_nr:** ranking item discharged (source); size, algorithm and block items discharged or enforced; batching item
  **SUPPORTED BY FINITE TESTS ONLY** (lane-isolation equivalence argued, not proven). O6 is **not discharged** as a whole, and
  the completeness of the enumeration is not proven.
- **O1:** **OPEN** (gapped-filter loads near target ends and seed-index composition are untraced).
- **O8:** explicit assumption, supported by finite tests only.
- **Wording:** the paper states *conditional exactness under θ_nr*.
