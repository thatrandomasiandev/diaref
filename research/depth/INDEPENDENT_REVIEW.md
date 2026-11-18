# Independent review of the current Halo depth drafts

## 1. Verdict on each document

**LAYOUT_FEASIBILITY.md: accept with a named defect, not as a primary contribution.** The source-level correction to DESIGN §3 is real: a spanning stock block is not infeasible when replay keeps the stock `-b`; it is replayed whole, so the cost is a whole touched block, not a logical impossibility. The load-bearing defect is **context equality is not row equality**: the construction establishes stock edge contexts, but exact output still relies on L+ over inputs containing foreign filler records, plus filler neutrality, join-path equivalence, pinned globals, and unproven O1/O8 residues. This is acceptable as a feasibility note and as a correction to the old "INFEASIBLE_LAYOUT" wording, but it must not be sold as a theorem about exact replay.

**FORMAL_CONTRACT.md: accept with a named defect, only as a clarifying note.** The draft is strongest when it says the single-block theorem is a restatement of Proposition 1 and Lemmas 1-2; I did not find a sentence in the current §8 that revives necessity, minimality, or impossibility as a claim about DIAMOND itself. The load-bearing defect is **formal layering is not novelty**: `P = J o F o L o T`, buffer-local F-loc, and CC/RF/ORD separation mostly rename the existing proof obligations and standard dependency-provenance structure. G-inv/G-pin is a useful sharpening, and M2 is a small elementary invalidation bound, but neither is a primary contribution.

**SECOND_TOOL.md: accept with a named defect; reject it as a primary contribution.** The current draft is materially different from the stale BLAST+ `-comp_based_stats 0` draft: it keeps default CBS, identifies `STATS_NSEQ` and `STATS_TOTLEN`, requires `-max_target_seqs >= |E|`, and explicitly says BLAST+/MMseqs2 do not test halos or N_rec. The load-bearing defect is **the proposed BLAST study tests global pinning only**, and its own MATCH_PIN_ONLY outcome correctly kills the "second mechanism" claim if `-dbsize` alone already matches. The old MMseqs2-refusal objection no longer has much force against this draft: a documented refusal is useful boundary evidence, but it is not a transfer of exact replay and is not obviously a stronger contribution than the draft's narrow BLAST pin test.

## 2. Claims checked against source, and claims not re-opened

I re-opened the DIAMOND sequential `.dmnd` cut rule at `src/data/sequence_file.cpp`: `load_twopass` continues while `r.seq_len > 0 && letters < max_letters`, then adds the record before returning, so the record that crosses the threshold is included in the block. I also re-opened the multiprocessing path at `src/legacy/dmnd/dmnd.cpp`: `create_partition` cuts when `letters > max_letters`, so any multiprocessing statement must stay scoped to that path.

I re-opened the DIAMOND mask-letter seed claim: `MASK_LETTER` is 23 in `src/basic/value.h`, and `set_seed_reduced` in `src/basic/shape.h` rejects seeds containing `MASK_LETTER`. That supports "all-X fillers do not seed" only for the seed routine checked; it does not prove output neutrality, allocation neutrality, batching neutrality, or freedom from all filler side effects.

I re-opened the BLAST+ 2.14.1 global-statistics path in `/tmp`: `blast_setup.c` computes effective database length from `db_length - db_num_seqs * length_adjustment`; `blast_kappa.c` copies `eff_searchsp` into the composition-adjustment query info; `redo_alignment.c` uses that search space in the CBS keep test; `seqdbalias.cpp` and `seqsrc_seqdb.cpp` expose `STATS_NSEQ` and `STATS_TOTLEN` through the SeqDB statistics accessors. That supports the draft's claim that `n` and `N` are not merely printed-value decoration under default CBS.

I re-opened the MMseqs2 stale-objection hinge in `/tmp`: `QueryMatcher.cpp` applies thresholding/truncation before the explicit score/id sort, while `Matcher.h` sorts alignments by `(eval, score, dbLen, dbKey)`. That supports the current draft's distinction between default MMseqs2 refusal and a restricted/pairwise alignment transfer.

I did not re-open every cited DIAMOND join/printing path, per-block capacity path, tantan path, or batching path. I did not re-open the BLAST+ manual, Shah et al., Madden et al., or the cited TARE result files. I did not re-open all MMseqs2 source files named in SECOND_TOOL.md, only the default prefilter truncation and alignment tie-order citations above. Any claim depending on those un-reopened citations remains draft-inherited, not independently revalidated here.

## 3. Whether any proposed contribution clears

No. There is not one primary contribution here that is sound, not already owned, novel on a named axis, and falsifiable without collapsing into DESIGN.md §6, Cheney-Ahmed-Acar dependency provenance, ghost cells, mpiBLAST's length pin, or TARE's existing `-dbsize` pilot. Layout-faithful multi-block replay is the only candidate that is not obviously already owned, but the current evidence reaches edge-context construction, not row equality, and the cost is touched-blocks times block size. The formal contract is useful organization, not novelty. The second-tool draft is a bounded global-pin note whose own discriminator may reduce it to TARE's existing pin result.

## 4. Unresolved disagreements with the drafts

**LAYOUT_FEASIBILITY.md claim:** edge-context equality via stock `-b` and all-X fillers gives a viable replay construction. **Objection:** it gives a viable layout construction, not a replay proof; L+ quantifies over foreign filler records that the manuscript's (L) does not cover, and filler neutrality is narrower in source than the draft sometimes makes it sound. **What would settle it:** byte equality under a pre-registered construction with filler-only controls, join-path controls, and a valid exercised layout case; absent that, call it a feasibility note.

**LAYOUT_FEASIBILITY.md claim:** spanning groups are feasible. **Objection:** I agree, with the important qualifier that the spanning block is replayed whole and therefore may destroy most of the intended reduction. **What would settle it:** the integrator should change DESIGN's "infeasible" language to "feasible by replaying the whole stock block at stock `-b`, with T*M cost"; no theorem is added.

**FORMAL_CONTRACT.md claim:** the layered model contributes a formal contract. **Objection:** as a research claim this is mostly notation over existing sufficient conditions and standard dependency-provenance composition. G-inv/G-pin and M2 are useful local sharpenings, but not enough to carry a paper-level contribution. **What would settle it:** the draft must remain explicitly framed as a clarification/restatement unless it proves an output-relevant property not already in the model, DESIGN §6, or the proof obligations.

**FORMAL_CONTRACT.md claim:** M2 adds a multi-block invalidation result. **Objection:** M2 is sound-looking and the arithmetic checks, but it is an elementary invalidation bound, not replay and not a new dependence theory. **What would settle it:** keep M2 as a bounded-invalidation lemma and do not let it stand in for layout-faithful replay.

**SECOND_TOOL.md claim:** BLAST+ 2.14.1 is the right second-tool qualification. **Objection:** it is only a qualification of global pinning via `n` and `N`; it does not test halos, N_rec, or cross-record layout dependence. Its own MATCH_PIN_ONLY outcome correctly kills the "second mechanism" claim. **What would settle it:** only MATCH_N, where `STATS_NSEQ` is load-bearing, would make the note more than a `-dbsize` replication; even then it remains a global-pin note, not a Halo-depth contribution.

**Stale MMseqs2-refusal objection:** "prefer a documented MMseqs2 refusal over BLAST." **Objection:** I do not still hold this objection against the current draft in its old form. A refusal can document a boundary, but the current draft already states that default MMseqs2 refusal is not a transfer, and that restricted MMseqs2 becomes a trivial pairwise alignment case. **What would settle it:** if included, MMseqs2 should be reported only as boundary evidence, not as the second-tool contribution.

## 5. What the integrator must not claim

Do not claim that the three drafts establish a new primary contribution. They do not.

Do not claim exact multi-block replay from LAYOUT_FEASIBILITY.md. It proves a source-informed edge-context construction under stock `-b`, with L+, filler neutrality, per-block state, join-path, O1, and O8 still outside the proof.

Do not claim row equality from layout context equality. L+ is stronger than the manuscript's (L), because fillers are not records of the original release.

Do not claim efficiency for multi-block replay. The relevant cost is touched stock blocks times block size, and a spanning group costs a whole stock block.

Do not claim all-X fillers are output-neutral. The checked source supports no default-path seeds from mask letters; it does not support neutrality of all globals, allocations, code paths, or printed bytes.

Do not claim production verification of block membership. Production can witness block size, algorithm, query block, read-back lengths/order, and progress lines; exact membership still rests on the source rule and any diagnostic qualification.

Do not claim the formal contract is a new theorem. It is a useful decomposition of existing sufficient conditions, with G-inv/G-pin as a sharpening and M2 as an elementary bound.

Do not claim necessity, minimality, or impossibility from the formal counterexamples. They show proof-schema independence, not semantic lower bounds for DIAMOND.

Do not claim BLAST+ tests halos, N_rec, or layout. The current BLAST proposal tests whether pinning both `n` and `N` through supported metadata matters under default CBS.

Do not claim a BLAST success is a primary contribution if MATCH_PIN_ONLY occurs. That outcome is a replication of TARE's pin, by the draft's own kill rule.

Do not claim MMseqs2 refusal transfers exact replay. It is boundary evidence only.

Do not call iBLAST approximate, revive "possible exactly when," revive top-k impossibility, cite the stale Mac speedup, or use the old second-tool review against the replaced draft.