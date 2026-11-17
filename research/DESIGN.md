# Research design, revision 2 (for review; nothing implemented)

*Revision 1 (commit `bf3fcd8`) overstated three results and compared prior work loosely. This revision corrects
those claims, adds a source-grounded multi-block feasibility analysis, and proposes one decisive experiment. The
registered CARC benchmark (job 14309142) was untouched throughout. No build or experiment was launched; only source
reading was done.*

**Ground rules (unchanged).**
- Finite exact outputs ≠ universal exactness.
- A bounded internal read ≠ a bounded dependence on raw bytes.
- The current method is N_rec + `--no-ranking` (θ_nr). Equality with the default command is an observation only.
- O1, O8 and the unresolved parts of O6 stay explicit.

## 1. Corrections to revision 1
| Revision 1 claim | Status | Why |
|---|---|---|
| "Exact incremental re-execution is possible **exactly when** …" | **Withdrawn**: sufficient conditions only | Necessity was not proved, and is likely false (e.g. tools whose cross-record reads never influence output) |
| R1, a "composition theorem" | **Restated as a translation lemma** (§2) with every premise listed | The fingerprint is not the search; R1 now quantifies over the complete search's reads (O1) |
| R2, "N_rec minimal under opacity" | **Downgraded** to a tightness remark about the *transform layer at the read-set level*; no semantic lower bound | A syntactically read byte need not influence output, so read-set tightness says nothing about semantic minimality for DIAMOND |
| R3, "adaptive / top-k selection makes exact bounded replay impossible" | **Withdrawn.** Replaced by (a) a positive lemma for final truncation and (b) a narrowly defined proposition for pre-alignment pruning, explicitly rated minor | Counterexample: with fixed pairwise scores and a total tie order, TopK(E) ⊆ C ⊆ E ⇒ TopK(C) = TopK(E) |
| "iBLAST and iSeqSearch are approximate" | **Corrected** (§4) | iBLAST reports identical hits and E-values in order on its growth-only cases, plus deliberate extra hits; iSeqSearch reports "nearly identical" results |
| Implied "opaque binary" | **Reworded:** *unmodified binary with source-informed contracts* | We read the pinned source. We do not modify or instrument the production binary at run time |

## 2. Corrected R1–R3
### R1, translation lemma (sufficient conditions)
**Setting.**
- A release E is an ordered sequence of records; Q is an ordered query file.
- P is DIAMOND under θ_nr with `--dbsize` pinned. For each pair (q, e), R(q,e; Q, E) is the ordered list of output rows
  for that pair.

**Premises.** "check" marks what the wrapper or tests can verify; "assume" marks what remains an assumption.
- **(T) Per-record transform** *(source for the pinned version; diagnostic tests)*. The internal bytes of record r
  are τ(seq(r)): deterministic, length-preserving, a function of r's sequence alone. Established from source for
  encoding and tantan under θ; not runtime-checkable.
- **(K) Layout** *(check)*. One query block and one reference block; records in file order; one delimiter; padding
  ≥ max(b, a). Enforced by bounds and log checks.
- **(L) Complete-search locality** *(assume; O1)*. For **all** stages (seeding and stage 1, gapped filter, ungapped
  extension and chaining, banded DP including batching, traceback), R(q,e) is a function of the internal bytes in
  windows W_Q(q) and W_E(e) of radius (16, 32) around each record, plus G. The fingerprint is source-traced; the
  other stages are not (O1). Lane batching is supported by finite tests only (O6).
- **(G) Globals** *(check / pin)*. `--dbsize` pinned; algorithm double-indexed (enforced); threads fixed.
- **(S) No cross-target selection** *(configuration)*. `--no-ranking` (source: no chunking, no early stop); `-k 0`
  (no truncation).
- **(D) Determinism** *(assume; O8)*.
- **(O) Serialization** *(source, given content fidelity)*. Rows of one query are emitted in the total order
  (e-value, score, block position); queries in file order.
- **(CC) Candidate completeness** *(derived)*. It follows from the conclusion below via Lemma 1, under T, K, L, G, S
  and D.

**Conclusion.** Let Σ(r) be the whole-record dependency signature of r (the ordered identities, lengths and covered
intervals of records overlapping r's window, plus edge markers). Then:
1. **Invalidation.** If Σ(e; E₀) = Σ(e; E₁) and q's context is fixed, then R(q,e; E₀) = R(q,e; E₁).
2. **Replay.** Running P on Q′ = A ∪ H_Q(A) and E′ = U ∪ H_E(U) gives R(q,e; Q′, E′) = R(q,e; Q, E₁) for all
   (q,e) ∈ A × U. So, with CC, the filtered output equals stock in exact ordered bytes.

**Proof sketch.**
- (T) and (K) give: equal signatures ⇒ equal internal window bytes (Lemma 2, already in the manuscript).
- (L), (G), (S) and (D) give: equal internal window bytes ⇒ equal rows.
- For replay, halos copy the whole records of every window, so (T) and (K) give equal internal windows in E′. CC
  supplies every needed pair, and (O) fixes the order.

**What the lemma adds beyond its premises.**
- The premise (L) is stated on *internal* bytes, which no wrapper can see. The lemma turns it into two operations on
  *input files*: an invalidation test (Σ comparison) and a replay construction (whole-record halos). It shows that the
  same object Σ serves both.
- **Honest rating: a lemma, not a theorem.** Its value is the translation, and the fact that the registered tantan
  counterexample shows the obvious translation (raw windows) is wrong.

### R2, tightness remark (no longer a claimed contribution)
- **Class.** 𝒯_rec, all deterministic, length-preserving per-record transforms.
- **Invalidator's information.** The ordered identities and lengths of E₀ and E₁, the layout rule, and the
  *syntactic* internal read window W_E. Nothing else about τ or the consumer.
- **Read-set soundness.** An invalidator I is read-set-sound for 𝒯_rec if, for every τ ∈ 𝒯_rec and every pair of
  releases, I keeping e valid implies equal internal window bytes of e.
- **Remark.** The Σ rule is the least read-set-sound rule. If Σ₀(e) ≠ Σ₁(e), then either some overlapping record's
  identity or length changed, or the layout changed. One can choose τ ∈ 𝒯_rec that maps the differing record's
  sequence to differing bytes on the overlap (for example, by hashing the whole sequence into its first and last
  bytes), so a read-set-sound I must invalidate e.
- **Quantifiers.** ∀ sound I, ∀ e with Σ₀ ≠ Σ₁, ∃ τ ∈ 𝒯_rec making I's omission unsound. This is worst case over
  unknown transforms, **at the read-set level**.
- **What it does not show.** For DIAMOND's fixed consumer and fixed τ (tantan), the semantically minimal invalidation
  set may be strictly smaller: a read byte may not influence output. Nothing semantic is claimed. In the paper this is
  a one-paragraph remark labeled "conservative, read-set-tight". It is unrelated to Cheney et al.'s uncomputability
  result, which concerns minimal *semantic* dependency for white-box queries; I make no inference from it.

### R3, withdrawn; replaced by two narrow statements
**(R3a) Final truncation is not an obstacle (positive lemma).**
- *Setting.* A tool aligns every candidate, assigns each pair a fixed score, orders pairs by a total key, and then
  outputs TopK.
- *Claim.* If the wrapper's cache for query q holds the old top-K′ list with K′ ≥ k + d_q, where d_q is the number of
  entries of that list whose records were deleted or changed, then the top-k for E₁ is contained in (surviving cached
  entries) ∪ (discovery hits on Δ⁺).
- *Proof sketch.* Each new top-k element either was present and unchanged, so it ranked at most k + d_q in E₀ because
  at most d_q higher elements disappeared, or it is a changed or new record found by discovery. Exactness then follows
  from TopK(C) = TopK(E₁).
- *Relation to prior work.* iBLAST keeps 2k for growth-only updates; this states the exact depth needed under edits
  and deletions. *Minor; it applies to tools whose truncation follows full alignment.*

**(R3b) Pre-alignment pruning that depends on other targets (narrow proposition).**
- *Tool class 𝒫.* Per query, all seeded targets are ranked by an ungapped score and extended in chunks of size c. The
  tool stops after a chunk with no new hits when a score-drop rule fires. Alignment then happens only for extended
  targets. This is DIAMOND's ranking under θ (`extend.cpp:273–336`).
- *Wrapper class 𝒲_g.* The wrapper uses P only as a black box on subsets of its inputs, sees only P's outputs (not
  seeded but hitless targets), performs no sequence comparison itself, and replays on reference subsets of size at
  most g(|Δ⁺| + Σ_q |C_q|), independent of |E|.
- *Claim.* For every g and every W ∈ 𝒲_g, there are a chunk size c, a release pair and a query with |Δ⁺| = O(1) and
  |C_q| = O(1) such that W's output ≠ P(Q, E₁).
- *Quantifier order.* ∀ g ∀ W ∈ 𝒲_g ∃ instance.
- *Proof sketch.*
  1. Place m > g seeded but hitless targets (invisible in every output) ahead of a true hit e in ungapped rank, so
     that in E₁ the first chunk produces no hits and the drop rule ends extension before e. Stock therefore omits e.
  2. In E₀ these targets are absent (or ranked after e), so the cache contains (q, e) and e is a candidate.
  3. W cannot identify the m targets from outputs, and cannot include them all within g. Its replay extends e and
     reports it.
  4. The tripwire does **not** fire: e ∈ C_q. So the mismatch is silent.
- *Tested against the three references.*
  - Ordinary exact top-k: not in 𝒫, so R3a applies.
  - Complete candidates: C_q ⊇ T_q holds here, yet the output differs; completeness does not suffice under pruning.
  - Full recomputation: outside 𝒲_g, and exact.
- *Status.*
  - The observed early stop (1 of 960 queries) shows the mechanism executes. It is **not** an output-changing
    counterexample.
  - R3b is a modest information argument. Its practical content is why `--no-ranking` is required rather than
    merely convenient, and why the tripwire cannot catch this failure.
  - **Rated minor.** It belongs in the paper as a proposition, not a headline contribution. If reviewers judge it
    folklore, drop it without loss.

## 3. Multi-block feasibility from source (DIAMOND 2.2.5, `6dc5717`; θ_nr; `-k 0`)
**Facts read from source.**
- *Reference blocks* (`.dmnd`, `LENGTH_LOOKUP` → `load_twopass`, `data/sequence_file.cpp:209–254`). Records are added
  while the running letter count is below `max_letters = ⌊b·10⁹⌋`. The record that crosses the threshold **ends** the
  block. Cuts are therefore a deterministic function of the length sequence and b.
  - `total_blocks = ⌈letters / c⌉` (`:561–565`) is only what the log's "/n" prints. Greedy cutting can produce fewer
    actual blocks, so **the log's n is not a reliable count**.
  - Each block's buffer has 256 bytes of delimiter padding at both ends (`string_set.h`), so a record at a block edge
    sees the same internal context as a record at a file edge.
- *Query blocks* (FASTA → `load_parallel`, `:98–183`). Cuts are counted in **raw FASTA bytes** (`byte_limited`,
  headers included) at `minichunk` granularity. So query cuts depend on header lengths and chunking. Scope: keep the
  query file within one query block (checkable from bytes).
- *Algorithm.* The automatic choice uses the database's actual letters (`double_indexed.cpp:283–291`), so it must be
  pinned with `--algo 0` for large databases. That is a new configuration θ_nr,a0, which needs separate
  qualification.
- *Block size.* Within the search path, `-b` affects only query and reference block loading (`double_indexed.cpp:434,
  721, 729`), `total_blocks` and the log line, plus multiprocessing and self-search paths that are inactive under θ.
  The ranking chunk multiplier uses block letters but is bypassed by `--no-ranking` (`extend.cpp:117`). **Source
  suggests (not yet tested) that under θ_nr, `-b` changes layout only.**
- *Blocked processing.* With more than one reference block, per-block hits go to temporary files as
  `IntermediateRecord`s: the internal double e-value, the raw score, coordinates and counts (`output/output.h:85–90`).
  `join_blocks` merges each query's hits across blocks with a heap. The key is e-value ascending, then raw score
  descending, then **global oid** ascending (`output/join_blocks.cpp:125–140, 168–200`). Rows are then rebuilt for
  printing (`:245–267`). Single-block runs print directly (`double_indexed.cpp:441, 514`): **a different printing
  path, not yet shown to be byte-equivalent.**
- *Per-block search state* (double-indexed, θ_nr). The reference seed index, hash join and per-query extension run
  over that block's targets only.
  - No cross-block selection: `-k 0` and `--no-ranking`.
  - The ranking multiplier is bypassed, and frequency masking is off.
  - **Not traced:** whether any per-block capacity limit (seed-hit buffers, index chunks) can change results rather
    than only performance.

**Feasibility table.**
| Requirement | Source evidence | Available control | Remaining obstacle |
|---|---|---|---|
| Know the stock run's reference cuts for E₁ | `load_twopass` greedy rule (`sequence_file.cpp:222–254`) | Compute from E₁'s lengths and b | The log's "/n" is ⌈letters/c⌉, not the actual count. Verifying cuts needs a diagnostic build (block first/last oid), **not available in production runs** |
| Reproduce stock *edge contexts* in a smaller replay input | Padding at both block ends; record-level layout | Choose the replay block size b′ and insert **filler records** (all `X`, which encodes to the mask letter 23; *expected* to give no seeds and no hits, which is unverified in source and is a control in §5) **between** replay groups, so every stock-edge record of interest lands on a replay block edge | Changing `-b` and adding fillers are **deviations from θ** (they need an explicit argument and test). Infeasible when a single contiguous replay group spans both edges of a stock block (then c′ must lie in (L_b − last_b, L_b] for every such block simultaneously; otherwise split into several runs, which brings back the merge problem). Fillers add letters (pinned by `--dbsize`) and cost |blocks| × c′ |
| Reproduce stock *cut positions* themselves | Cuts depend on cumulative letters | None without fillers: a smaller input shifts every cut | Only *edge status* can be reproduced, not positions. Positions matter only through contexts and oids, and relative oid order is preserved |
| Merge results across blocks in stock order | `join_blocks` keys: double e-value, raw score, global oid | **Let DIAMOND join:** run the replay as **one** multi-block invocation (with b′ and fillers), so the join uses the true internal keys | If replay must be split into several invocations (the infeasible case above), merging needs keys that aren't printed. The 12-column output has e-value to 3 significant digits and no raw score. Adding `score`/`slen` columns (`HspValues::NONE`, so no computational change by source) plus reimplementing the e-value order is fragile |
| No per-block state beyond contexts | Double-indexed per-block search; no selection under θ_nr | Pin `--algo 0`; `--no-ranking`; `-k 0` | Per-block capacity limits not traced (O6 residue). Index chunks and seed partitions argued to be computational only |
| Same printing path as stock | Multi-block stock prints via the join from `IntermediateRecord` | The one-invocation replay also uses the join path | It must still be multi-block (≥ 2 blocks). Equivalence of single-block and joined printing is untested; avoid relying on it |
| Query side | Byte-limited FASTA chunking | Keep queries in one block (bytes < b′·10⁹ and < b·10⁹) | Large query sets would need query-block reproduction, which depends on header bytes. Out of scope |
| Wrapper verification at run time | Logs print `Processing query block i, reference block j/n` | Check that every j and the query block = 1 appear; compare the replay's predicted block count with the j values observed | "/n" is unreliable. Exact edge placement is **not** verifiable from production logs: it rests on the source rule plus diagnostic-build tests. This is weaker than the single-block K check |

**Answers to the five questions.**
1. *Can supported interfaces reproduce the original cuts in a smaller replay?* Not the cut positions. **Edge status
   can be reproduced** with a different `-b` and filler records, both supported interfaces but deviations from θ,
   except when one replay group spans a whole stock block.
2. *Separate per-block runs vs stock.* Each separate run is single-block, so it skips the join and prints through a
   different path. Its algorithm choice follows its own size (pin it). Its rows are equal under (L); its **merge**
   is the problem.
3. *Keys unavailable in printed output:* the internal double e-value and the raw score. Global oid order is
   reconstructible.
4. *Dependencies beyond boundary contexts when block composition changes:* none found under θ_nr with `--algo 0`
   and `-k 0`. Per-block capacity limits are not traced.
5. *Can the wrapper verify the conditions?* Partly. It can check block counts and query block = 1, and it can compute
   cuts and edge flags from lengths. **It cannot verify edge placement in production runs.** That becomes a
   source-plus-test assumption.

**Representable vs executable.** Recording block-edge flags in Σ is easy (a representable signature). Executing a
replay that *reproduces* them requires the filler-padded single-invocation plan above (an executable plan). That plan
is the actual R4 candidate, and it changes the system's contribution: it introduces controlled layout deviations
(different `-b`, fillers) whose neutrality must be argued and tested explicitly. No DIAMOND modification and no
private interface is proposed.

## 4. Literature comparison (corrected; primary sources)
- **iBLAST** (PLOS ONE 2021) [methods read].
  - *Setting:* growth-only BLAST updates. It searches the added part, recomputes E-values for the new database size,
    and merges, keeping 2 × `max_target_seqs`.
  - *Reported:* in case I, the same hits in the same order with 100 % E-value and hit match; it also finds
    *additional* better-scoring hits that NCBI BLAST misses because of `max_target_seqs` early pruning.
  - *Distinction:* its equality is hit- and E-value-level on growth-only updates, and it deliberately deviates from
    BLAST's pruned output. We target byte-identical reproduction of the tool's own output, under edits, deletions and
    neighbor coupling, conditional on a declared contract, and refuse otherwise. Not a claim that iBLAST is
    approximate.
- **iSeqSearch** (PeerJ 2025) [full text summarized]. Growth-only. It reports "nearly identical" results: > 90 %
  overlap, Kendall τ 0.48 for DIAMOND, sometimes more hits. No analysis of masking, context, ranking or blocks. This
  is an approximate competitor for DIAMOND specifically.
- **Cheney, Ahmed & Acar** (MSCS 2011) [§1 read]. Dependency-correct provenance for white-box NRC queries; minimal
  provenance uncomputable; sound approximations. Our setting is an unmodified binary with source-informed contracts,
  so no direct transfer of either result.
- **Rattle; build systems à la carte; Nectar; Incoop; iThreads** [abstract or summary only; *full comparison
  unresolved*]. File-, task-, chunk- or page-granularity reuse with traced or declared dependencies. Our contribution,
  if any, is record-level dependence inside a single invocation of an unmodified tool, including the layout-induced
  dependences.
- **Overlapped tiling and ghost cells** [abstract only]. Duplicated boundary context for known stencils. The halo
  itself is not novel.
- **Shah et al. 2019** [secondary sources]. Order-dependent pruning in BLAST; related to R3b's mechanism class.

**Novelty claims that survive, each with its precise comparison.**
1. **A registered falsification of raw-window invalidation for a production tool** (tantan). No prior incremental
   bio-search work analyzes context dependence. *Resolved* against iBLAST and iSeqSearch.
2. **Byte-identical incremental reproduction under edits and deletions,** conditional and enforced. iBLAST is
   hit/E-value-level and growth-only; iSeqSearch is approximate. *Resolved.*
3. **Layout-faithful multi-block replay through supported interfaces only** (fillers, b′, DIAMOND's own join).
   *Unresolved:* feasibility unknown (§5); no prior work found, but the search was not exhaustive.
4. The R1 translation, R2 tightness and R3 propositions: **not claimed as novel results.**

## 5. Decisive experiment (proposed, not run)
**Purpose.** Determine whether one-invocation, filler-padded multi-block replay reproduces stock multi-block output
exactly when block boundaries shift between releases.

**Configuration.**
- θ_mb = θ_nr + `--algo 0` + `-b 0.005` (5 M-letter blocks). This exercises the multi-block code path on a small
  database. It is a mechanism test, not scale.
- The replay uses `-b b′` (computed) and fillers.

**Inputs (fixed, generated from Swiss-Prot 2026_03 with seed 20261204).**
- E₀ = the first 60,000 entries, about 22 M letters, so about 5 blocks.
- E₁ = E₀ with (i) 40 new records totaling about 1.5 M letters inserted before the first stock cut, so every later cut
  shifts, and (ii) 200 point edits and 100 deletions spread uniformly.
- Q = 300 development queries (one query block: bytes ≪ b′).
- Cuts are computed for E₀ and E₁ from lengths. The experiment is **valid only if** (a) at least 3 cut positions
  differ between the releases, and (b) at least 20 records in U ∪ Δ⁺ change edge status (gain or lose a block edge).

**Controls.**
- Stock under θ_mb on E₀ and E₁, each twice: byte-identical.
- A diagnostic build logs each block's first and last oid and must confirm the predicted cuts for stock and replay.
- Production logs show reference blocks j = 1…n_actual and query block 1.
- Fillers produce no rows. This is checked in a filler-only run.
- Diagnostic output = production output.

**Replay construction (explicit).**
1. Compute Δ, N_rec (with block-edge flags) and candidates as now.
2. Group U by stock block of E₁, and form whole-record halos truncated at stock-block edges.
3. Choose b′ ≥ max over blocks of (group letters + filler slack), and ≥ the query bytes.
4. Within each stock block's group sequence, insert X-fillers between groups so that the block's crossing record is
   its last record, and its first record follows padding.
5. Run once under θ_mb with `-b b′` and `--dbsize = letters(E₁)`.
6. Filter to A × U; apply the tripwire.

Blocks whose group spans both edges are counted. If any occur, the run is recorded as INFEASIBLE_LAYOUT, not forced.

**Comparisons.**
- Replay output against stock(E₁) in exact ordered bytes.
- M = T \ C.
- τ = 0.
- The ordering of hits **across blocks** is checked separately, including at least 10 queries whose stock hits span
  ≥ 2 blocks with equal printed e-values.

**Simple baselines.**
- (B1) Single-block halo replay: the current method with `-b` large. Expected: internal-context mismatches at
  edge-status-changed records, which the diagnostic dump detects; possibly no output change.
- (B2) Separate per-block single-block runs merged by printed keys. Expected: order ambiguity on printed ties,
  counted.
- (B3) Full recomputation, the trivial exact baseline. Timing is recorded but not a claim.

**Outcomes (precedence).**
1. **INVALID:** a control fails (determinism, cut prediction ≠ diagnostic, diagnostic ≠ production, fillers produce
   rows).
2. **UNEXERCISED:** validity conditions (a)/(b) are not met, or there are no cross-block printed ties.
3. **INFEASIBLE_LAYOUT:** spanning groups occurred.
4. **CORRECTNESS_FAILURE:** replay ≠ stock or M ≠ ∅.
5. **MATCH.**

**Decision rule.**
- **Justifies implementing R4:** MATCH, with every mechanism exercised, B1 showing context mismatches at edges, and
  B2 showing order ambiguity.
- **Forces a redesign or narrower scope:**
  - CORRECTNESS_FAILURE whose diagnostics point to per-block state or join keys (then layout is not the only
    dependence);
  - INFEASIBLE_LAYOUT frequent at realistic sizes;
  - filler or `-b` effects beyond layout.
  
  The fallback is a single-block-scope paper: Swiss-Prot-size databases, refusal above that.

## 6. Revised decision
**Novelty, honestly.** The strongest current contributions are (1) the falsification of raw-window invalidation and
(2) byte-identical incremental reproduction under edits and deletions with an enforced contract. Both are real but
narrow, and limited to databases of Swiss-Prot size. R1–R3 are supporting lemmas, not headline results. The only path
to a substantially deeper systems contribution in sight is **layout-faithful multi-block replay** (R4), whose
feasibility is unknown and whose plan introduces explicit layout deviations. Planning (B) and summaries (C) remain
engineering.

**Next stage (after review; nothing starts before it).**
1. Wait for benchmark 14309142 and report it separately. Use its stage breakdown only for engineering priorities.
2. *Source check (light, local).* Trace per-block capacity limits and printing equivalence in `join_blocks` versus
   direct output.
   - **Stop** if a per-block limit can change results under θ_nr.
3. *Register and run the §5 experiment on CARC.* That includes a separately identified diagnostic build for block
   cut logging, and a qualification of θ_mb.
   - **Stop and narrow scope** on INVALID that cannot be repaired, CORRECTNESS_FAILURE attributable to per-block state
     or join keys, or INFEASIBLE_LAYOUT.
   - **Proceed** to a design for real-scale data only on MATCH with every mechanism exercised.

No timeline or speedup is promised before step 3's outcome.
