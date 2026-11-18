# Independent Review: Halo Depth Research

## 1. Verdicts

**LAYOUT_FEASIBILITY.md: Accept with a named defect.**
The construction of layout-faithful replay using all-`X` fillers and the stock `-b` is mechanically sound at the level of edge contexts, correctly leveraging the greedy cut rule. However, the draft relies on a massive, unproven semantic leap: the extended locality premise (L+). Assuming that the tool's output remains invariant when scanning foreign filler records that are not in the original release $E$ is a new, strong assumption. The draft correctly identifies that spanning groups are feasible and cost a whole block, but underplays the risk that filler-inflated letter counts might trigger capacity limits or long-offset switches.

**FORMAL_CONTRACT.md: Reject the main claim.**
The layered model $P = J \circ F \circ L \circ T$ is purely decorative notation over existing results (Lemma 1, Lemma 2, Proposition 1) and standard dependency provenance (Cheney et al. 2011). It adds no constructive algorithm. While the separation of G-inv (existence independence) and G-pin (value pinning) is a useful sharpening, the rest of the formalism is rebranding. The draft also flirts with impossibility claims in its abstract counterexamples, which do not prove that the tool itself requires those premises.

**SECOND_TOOL.md: Reject the main claim.**
Recommending BLAST+ 2.14.1 under heavily restricted flags (`-comp_based_stats 0`, `-max_target_seqs 100000`) tests a trivial case: a natively record-independent tool. This avoids testing the contract against global coupling and exercises none of the halo mechanisms. A documented refusal of MMseqs2 due to its unpinnable global coupling (prefilter top-N, split-dependent `maxResListLen`) provides a much stronger research object by mapping the actual boundaries of the contract. I explicitly disagree with the draft's recommendation.

## 2. Layout

Construction A successfully reproduces block buffers at the level of edge contexts without needing O1, because the greedy cut rule (`sequence_file.cpp:209-258`) and `total_blocks` (`sequence_file.cpp:561-565`) are deterministic functions of record lengths and `-b`. However, output equality requires the hidden premise (L+): the model's (L) quantifies over subsets of $E$, but fillers are foreign records not in $E$. 

The claim that fillers are neutral because they "never seed" (`shape.h` rejection of `MASK_LETTER` defined in `value.h` / `basic.cpp:278`) is insufficient. Fillers inflate the physical letter count. Even with `--algo 0` and `--dbsize` pinned, this inflated count feeds into memory allocations and the long-offset switch (`block.cpp:67-69`). If `--no-ranking` were ever dropped, the inflated count would alter `ranking_chunk_size` (`extend.cpp:116`, called at `273`). Furthermore, the separate-invocation merge cannot be done from the 12 printed columns because `cmp_evalue` (`join_blocks.cpp:128`) requires the internal double e-value and raw score, which are truncated or missing in the tabular output.

**Boundary case:** A candidate group spanning both edges of a stock block. This does not kill the construction, but it forces the entire block to be replayed without fillers. This costs a whole block of letters, degrading the reduction efficiency, but it proves `DESIGN.md` §3's INFEASIBLE_LAYOUT claim is wrong.

## 3. Contract

The $P = J \circ F \circ L \circ T$ model adds no constructive algorithm beyond the manuscript's Lemma 1, Lemma 2, and Proposition 1. It is a notational rephrasing. 

**Meaningful vs. Decorative:** The split of global pinning into G-inv (existence independence) and G-pin (value pinning) is independently meaningful and sharpens the conditions. The rest of the layer definitions (T, L, F, J) are decorative rebranding of standard dependency analysis. 

**Attack on wording:** The draft's use of abstract counterexamples (C1-C5) to show that a proof schema cannot drop a premise does not prove necessity or minimality for the tool itself. The draft must strip all residual necessity and impossibility wording. Exact top-k with fixed scores and a preserved total order is possible ($TopK(E) \subseteq C \subseteq E \implies TopK(C) = TopK(E)$); the draft must not revive impossibility here.

## 4. Second Tool

Recommending BLAST+ 2.14.1 is the wrong qualification. Because BLAST+ under the restricted flags does not exercise the halo, boundary reads, or signature-based selection, passing the study tells us nothing about whether halo replay generalizes. It only proves that a tool with no cross-record coupling can be pinned, which is trivial.

A documented MMseqs2 refusal is a stronger research object. MMseqs2's unpinnable global coupling (no `--dbsize` override in 15-6f452, split-dependent `maxResListLen` reduction, and prefilter top-N) demonstrates the contract's ability to detect and cleanly refuse tools that violate bounded locality. I explicitly disagree with the draft's recommendation to test the easy case. We should document the refusal boundary of a globally coupled tool instead.

## 5. Integrated Claim

- **Primary contribution:** Layout-faithful multi-block replay (Layout draft). 
  - *Closest predecessor:* Incoop (Bhatotia et al. 2011). 
  - *Technical difference:* Incoop controls the partitioner via content-defined chunking; Halo must trick a fixed greedy cutter using fillers and `-b`. 
  - *New result required:* Empirical proof of filler neutrality and (L+). 
  - *Remaining uncertainty:* Whether capacity limits or long-offset switches break the neutrality of fillers at scale.
- **Supporting contribution:** The MMseqs2 refusal boundary (Second tool draft, inverted). It establishes the limits of the contract.
- **Should not be claimed:** The formal contract ($P = J \circ F \circ L \circ T$). It is rebranded provenance and should be cut to avoid diluting the systems contribution.

## 6. Unresolved Disagreements

1. **Draft claim:** BLAST+ restricted transfer is the best qualification study.
   **Objection:** It tests a trivial, natively record-independent case and avoids testing the contract against global coupling.
   **Evidence to settle:** Execute the MMseqs2 refusal protocol to show the contract correctly identifies and rejects unpinnable tools.
2. **Draft claim:** All-`X` fillers are neutral because they yield no seeds.
   **Objection:** Fillers inflate the physical letter count, which can trigger the long-offset switch (`block.cpp:67-69`) or alter memory allocations (`double_indexed.cpp:172-188`).
   **Evidence to settle:** Run the proposed arm (ii-a) filler-only experiment to confirm zero byte differences.
3. **Draft claim:** $P = J \circ F \circ L \circ T$ is a useful layered model.
   **Objection:** It is decorative notation over existing lemmas.
   **Evidence to settle:** None; it is a framing issue. The notation must be cut.

## 7. What the Recommendation Must Not Say

- Must not say the formal contract is a novel theorem or provides a new constructive algorithm.
- Must not say the BLAST+ study proves the halo mechanism generalizes beyond DIAMOND 2.2.5.
- Must not say fillers are unconditionally neutral without empirical proof of (L+).
- Must not use necessity, minimality, or impossibility wording regarding the premises.
- Must not claim exact top-k with fixed scores is impossible.
- Must not call iBLAST approximate.
- Must not compare to the Mac 1.88x figure (use the CARC 1.22-1.24x figure).