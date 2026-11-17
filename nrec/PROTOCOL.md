# Record-level neighbor invalidation (N_rec): registered evaluation

Registration is the git commit containing this file, `nrec.py`, `test_nrec.py`, `run_arm.py` and
`run_evaluation.py`. Record it in `run_commit.txt` before the first evaluation step. **No redraws, no case
redesign, every measurement kept.** Frozen runners, earlier outcomes and diagnostic artifacts are not
modified; the runner checks their checksums and stops (INVALID) if any changed.

**Development disclosure.** Before registration, `test_nrec.py` was run during development (pure Python, no
searches). The runner was smoke-tested end to end on a small synthetic update in a scratch directory: the first
3,000 Swiss-Prot 2026_01 entries, every 11th deleted and 20 point edits, with 60 development queries. That
workload is not part of this evaluation, and its numbers are not reported as results. No evaluation workload,
real release transition or diagnostic case was evaluated under N_rec before this commit.

## 1. The repaired rule

**Identity.** The established rule is `id(e) = SHA-256(utf8(header + "\n" + sequence))`. Equal identity
implies an equal sequence. Duplicate identities and duplicate identifiers are rejected (O7).

**Stream coordinates.** A release E = (e_0, …, e_{n−1}) is laid out as its records in file order, joined by
exactly one separator, with nothing before e_0 or after e_{n−1}. Record k occupies [o_k, o_k + L_k), and its
separator sits at o_k + L_k. For w = (b, a) = (16, 32), entry i's **boundary context** is the
before-region [o_i − b, o_i) together with the after-region [o_i + L_i, o_i + L_i + a). These are exactly the
positions the historical raw rule compares.

**Dependency signature σ_w(e; E).** Each region is described from left to right as a sequence of segments:
| Segment | Meaning | Width |
|---|---|---|
| `E<n>` | n positions outside the stream (file edge) | n |
| `S` | one separator | 1 |
| `R<id-hex>/<L>/<lo>/<hi>` | residues [lo, hi) of the whole record with identity id and length L | hi − lo |

The before-region is built by walking left from e: its separator, then the overlapping suffix of the
predecessor, then that record's own separator, and so on. Short records are traversed transitively until b
positions are covered, or an `E` segment covers what lies outside the file. The after-region is built the same
way to the right. **Exact serialization (ASCII):**
`"B:" + ",".join(before segments, left to right) + ";A:" + ",".join(after segments, left to right)`.
The relative position of each segment is the running sum of the widths, so it is fixed by the serialization.
The serialization is injective (round-trip tested). Implementation: `nrec.sigma`.

Equal σ therefore means the same ordered sequence of **whole records** (by identity and length), each
contributing the same residue interval, with the same separators and file edges, at the same offsets. Equal
immediate-neighbor names alone are not enough.

**Sets.** Δ is the set of new-release entries whose identity is absent from the old release (edits and
insertions), as before.
- N_rec = { e retained unchanged : σ_w(e; E_0) ≠ σ_w(e; E_1) }.
- Δ⁺_rec = Δ ∪ N_rec.
- The historical rule is N_raw = { e retained : C_w(e; E_0) ≠ C_w(e; E_1) }, computed by the frozen
  `fast_update.diff_fast`. It is kept as the comparison arm.

**Update with N_rec** (`nrec.update(rule="rec")`) is the frozen two-axis halo update (`fast_update.update`,
old-FASTA path) with Δ ∪ N_raw replaced by Δ ∪ N_rec. Options, radii, halos, filter, tripwire, ordering and
output format are unchanged, and no search option changes. `rule="raw"` runs the frozen selection through the
same new code path; it is an instrumentation control.

## 2. Conditional argument

**Claim 1 (N_raw ⊆ N_rec; unconditional).** The raw context of e is the rendering of σ_w(e; E): `E<n>` renders
as nothing (the raw stream is truncated at the file edge), `S` as the separator, and `R…` as
sequence(id)[lo:hi]. The sequence is fixed by the identity. So σ equal implies raw contexts equal, and by
contraposition N_raw ⊆ N_rec. ∎

**Claim 2 (record-signature sufficiency for the transformed boundary context).** Assume:
- **(R)(i) per-record transform.** Every record s is transformed by a deterministic, length-preserving map
  τ(s) that depends only on s. Source-established for the pinned configuration: per-residue encoding, then tantan
  masking per record (`masking.cpp:226–258`, `tantan.cpp:102–203`). The fingerprint's `letter_mask` is then
  applied pointwise.
- **(K) layout.** In both stock runs (on E_0 and on E_1), e lies in a reference block whose buffer is: P
  padding delimiters, τ(e_0) δ τ(e_1) δ … τ(e_{n−1}), then P padding delimiters. Here δ is the delimiter, the
  records are in file order of the whole release (one reference block), and P ≥ max(b, a). Source:
  `string_set.h` (δ = 31, P = 256). The one-block part is recorded per stock run from DIAMOND's own log
  ("reference block 1/1"); it is not proven in general (O4).

Then σ_w(e; E_0) = σ_w(e; E_1) implies the internal bytes at e's before- and after-regions are equal in the two
runs.

*Proof.* Under (K), each internal position in the region is determined by its segment:
- an `E<n>` position is padding, δ (because P ≥ b, a);
- an `S` position is δ;
- an `R<id>/L/lo/hi` position at offset t is τ(seq(id))[lo + t], which (R)(i) fixes from the identity alone.

Equal serializations give equal segment sequences at equal offsets, hence equal bytes, and letter_mask
preserves the equality. ∎

**What follows, and what does not.** Under Claims 1–2 and (K), every retained entry outside Δ⁺_rec has an
unchanged internal boundary context. That is the hypothesis Lemma 1 (candidate completeness) needs for stable
cached pairs; the raw rule could not supply it (O3 falsified). Lemma 1 still needs every other assumption it
had: (D) determinism, (G) global pinning (including the actual-size `--algo` switch), (L) bounded locality
with the declared radii on the internal representation, and (O) output order. This repair does **not** cover
untraced boundary reads (for example ungapped extension), other masking modes or algorithms, multi-block layout,
algorithm switching, or output ordering. No pinned-algorithm configuration is evaluated here; any such
experiment would be a separately identified configuration.

## 3. Construction validation (phase 1; before any search)
1. **`test_nrec.py`** (15 tests):
   - Named scenarios: identical releases; edits inside the window; edits to a neighbor outside the raw window;
     edits beyond reach (must not select); insertions adjacent and far; deletion; a move that leaves a
     same-sequence record under a different identifier; repeated sequences with distinct identifiers swapped; a
     neighbor that grows at its far end; file edges (first and last record, gaining or losing neighbors, a file
     shorter than the window); transitive short-record neighborhoods (exact 4×(1+3) coverage, edits just in and
     just out of reach); a header-only change; rejection of duplicates.
   - A seeded randomized check (seed 20261125, 2,000 trials of random edits, insertions, deletions, moves,
     duplicate sequences and length changes) asserts four things:
     - N_raw ⊆ N_rec;
     - raw context = render(σ);
     - the serialization round-trips;
     - on a simulated buffer under (K) with a synthetic per-record transform that depends on the whole record,
       equal σ implies equal transformed windows.
     
     The check must exercise both N_rec \ N_raw and a negative control: the raw rule must miss some simulated
     window changes.
2. **N_raw ⊆ N_rec on real transitions** (pure computation): Swiss-Prot 2026_01 → 2026_03; pilot 4d's
   deletion update; the diagnostic reference-axis X0 → X1. The runner reports |Δ|, |removed|, |N_raw|, |N_rec|,
   |N_rec \ N_raw|, |N_raw \ N_rec|, |Δ⁺| for both rules, and a descriptive cause for each entry of
   N_rec \ N_raw:
   - its window overlaps a new or edited record;
   - it lost a removed record;
   - its window contains only retained records.

**Any violation stops the evaluation (CONSTRUCTION_FAILED) before any search.** The cause must be explained
before proceeding; no fix is applied within this registration.

## 4. Coverage of the known counterexamples (phase 2; no searches)
The rule is applied to every registered diagnostic case, with E_0 = X0 and E_1 = X1 and the focal index from the
committed `diagnostics/raw_vs_internal/work_registered/result.json` (SHA-256 checked). Each case reports:
- whether its internal context changed (from that result, any of before/self/after differing);
- whether the focal entry is in N_raw, in N_rec, or in Δ.

**Requirement:** every reference-axis case with a changed internal context has its unchanged focal entry in
N_rec. The exploratory cases (`explore.py`, `explore2.py`; the files' combined SHA-256 is checked) are
evaluated the same way and reported separately under their original EXPLORATORY labels. **Query-axis cases are
reported separately**, because query edits are outside the fixed-query update contract. Their coverage does not
enter the reference conclusion.

## 5. Workloads (phase 3; frozen identities)
| Workload | E_0 → E_1 | Q | Cache S(Q, E_0) | Historical oracle |
|---|---|---|---|---|
| W1 development | Swiss-Prot 2026_01 (`5245b194…`) → 2026_03 (`bc9d3985…`) | pilot 4b `q1000.faa` (`73885735…`) | pilot 4b `S_old.m8` (`8464ceb4…`) | `f113f1e4…` |
| W2 held-out | same transition | validation `qv1000.faa` (`69626920…`) | validation `S_old.m8` (`46708e19…`) | `3bee366d…` |
| W3 deletion | 2026_03 → every 8th entry removed (regenerated; must reproduce `d483be09…`) | pilot 4b `q1000.faa` | pilot 4d `S0.m8` (`f113f1e4…`) | `7388bda5…` |
| W4 masking counterexamples | diagnostic reference X0 (`2d797833…`) → X1 (`da09fe05…`) | validation `qv1000.faa` | produced here (fresh stock on X0) | none |

**Reused data (disclosed).**
- W1 reuses the development queries, on which the pipeline was profiled and engineered.
- W2's queries were held out until the independent validation, which has already run on them.
- W3 reuses pilot 4d's construction.
- W4 reuses the diagnostic files unchanged. In the diagnostic no focal output differed, so an output-level
  difference is not expected. **The counterexamples are not redesigned here to produce one.**
- The release pair, binary, options and machine are the same throughout.

DIAMOND `f2671a9f…`. Options are as in every earlier run: `--min-score 40 -k 0 --motif-masking 0 -b 2.0
--comp-based-stats 1 --threads 2`, 12-column outfmt 6. The update pins `--dbsize` to E_1's letters, as frozen.

**Per workload:**
1. Fresh stock search on E_0. Where the cache is reused it must equal the reused cache byte for byte (else
   INVALID); for W4 it is the cache. Its DIAMOND log is kept.
2. Fresh `makedb` of E_1, then two stock searches. They must be byte-identical to each other and, where one
   exists, to the historical oracle (else INVALID). T = pairs(stock) as (qseqid, sseqid). The algorithm and
   block lines of all three stock logs are recorded (condition (K)).
3. Three arms, each in its own process, in this fixed order:
   - **raw_frozen**: the frozen `fast_update.update` (old-FASTA path; no manifest, so that both rules start
     from the same inputs);
   - **raw_newpath**: `nrec.update(rule="raw")`;
   - **rec**: `nrec.update(rule="rec")`.
4. **Instrumentation control:** raw_newpath must equal raw_frozen in Δ, the selected N, candidate pairs,
   the three subset FASTA files and the output, byte for byte. Otherwise the workload's comparison is INVALID.
5. M_raw = T \ C_raw (raw_frozen) and M_rec = T \ C_rec. Also: |C \ T|, final output against stock, and the
   tripwire.

## 6. Outcomes (reported as separate conclusions)
- **Construction:** PASSED / CONSTRUCTION_FAILED (phase 1).
- **Coverage of known internal-context changes:** COVERED / MISSED for reference plus exploratory. The query
  axis is reported separately as outside the contract.
- **Candidate completeness**, per workload: HELD (M_rec = ∅) / FAILED.
- **End-to-end output**, per workload: MATCHED (rec output = stock byte for byte, and tripwire = 0) / DIFFERED.
- **Per workload:** CORRECTNESS_FAILURE if M_rec ≠ ∅, the rec output differs, or the rec tripwire ≠ 0. INVALID
  if an input, determinism, historical-oracle, cache-reproduction or instrumentation check fails; that
  invalidates only the affected comparison. Otherwise EXACT.
- **The raw arm is reported, not judged.** If it also succeeds, its defect was not exercised at the output
  level on that workload. **That is not evidence that the repair is unnecessary.**

## 7. Costs (descriptive)
Per workload, both rules:
- |N_rec \ N_raw| and |N_raw \ N_rec| (must be 0);
- |Δ⁺|;
- candidate pairs, candidate subjects, and queries with candidates;
- discovery and replay database entries and letters, with their reference-halo entries;
- replay query records and the query-halo size;
- T_update: the wall time of the arm's process, from both release FASTAs to the final output;
- peak RSS of the arm's process and the maximum over its DIAMOND children.

**Timing is descriptive.** Each arm runs once; no order randomization or repeats. Both rules parse the old
FASTA (no manifest), so T_update is not comparable to the benchmark's warm-manifest numbers. **The earlier
1.88× result is not assumed to transfer to the repaired method.**

## 8. Limits
- One release pair, one binary and options, one machine.
- (K) is checked from logs for these runs only.
- Claim 2 covers the fingerprint's boundary read under (R)(i) and (K), nothing else.
- Coverage on 214 + 214 registered cases and the exploratory cases does not establish coverage of all
  internal-context changes. It checks that the rule includes every change actually observed.
