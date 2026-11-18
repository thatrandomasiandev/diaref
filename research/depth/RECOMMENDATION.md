# Research decision

Checkout: branch `depth-research`, base `8b84162`. DIAMOND source read: v2.2.5, `6dc5717`.
Nothing here was run. No manuscript edit, no implementation, no job.

The three drafts and the review disagree. This note is the decision.

## Decision

**Primary question.** For DIAMOND 2.2.5 under θ_nr plus an explicit `--algo 0`, does one unmodified invocation on a reduced reference reproduce the multi-block stock rows of the candidates, when that reference keeps the stock block size and places all-`X` filler records so that each candidate's transformed block context matches the stock block?

**Supporting statement, not a second paper.** Cut-local invalidation. Shifting every later cut does not, by itself, put every later stable record into the invalidation set. Under the draft's hypotheses, a record enters the extra set only if its window straddles a cut, and each cut contributes at most ⌈(a−1)/2⌉ + ⌈b/2⌉ records. At the declared radius (16, 32) that is 24. The argument is `FORMAL_CONTRACT.md` Proposition M2. It is a selection bound. It does not replay anything.

**Not claimed.** The notation P = J ∘ F ∘ L ∘ T. A BLAST+ qualification. An MMseqs2 refusal experiment. Necessity, minimality, or an impossibility. Any speedup. The Mac 1.88× figure is not used. The CARC result for the current method remains about 1.22–1.24× on two development workloads, single-block, and is not evidence for this question.

## The construction

Stock reference blocks are cut by `load_twopass`: a record is admitted while the letters so far are below M = b·10⁹, and the record that reaches M ends the block (`sequence_file.cpp:222–232`). For every non-final block, M lies in (L_k − ℓ_last, L_k].

The replay input, at that same M:

1. Compute the stock cuts from the `.dmnd` length array and M.
2. Select candidates with the current N_rec rule, and also the stable records whose windows straddle a cut (M2). This step is the supporting statement. It is not required to state the replay question, and it is not yet a reason to change the selector.
3. Inside each stock block that contains a candidate, emit the whole-record halos truncated at that block's edges, in stock order. Insert one all-`X` filler so the stock edge record ends the replay block. A group that already spans the block is emitted as that whole block, with no filler. `LAYOUT_FEASIBILITY.md` Lemma C.
4. If only one replay block would result, add a filler block of at least M letters so both the stock run and the replay use `join_blocks`.
5. Pin `--dbsize` to the full release's letter count and pass `--algo 0`. Filter to the candidate pairs. Keep the tripwire.

Context equality for candidates is an argument from the cut rule, the 256-byte perimeter padding (`string_set.h:36–55`), and per-record masking. It is not an output theorem.

Row equality needs an extra premise, called (L⁺) in the layout note. The manuscript's (L) quantifies over subsets of the original file. A filler is not a record of that file. O1 stays open either way.

## Strongest simple alternative

Keep the current contract: one reference block, and refuse otherwise. That alternative is already qualified on the Swiss-Prot workloads. It does not depend on fillers, on `--algo 0`, or on the join path. If the experiment below fails, this alternative is the paper's scope, and multi-block replay stops.

## What would reject the proposal

Register later, on CARC, only arm (ii-a) of `LAYOUT_FEASIBILITY.md` §7, plus its controls. Do not start it from this note.

Arm (ii-a): the full reference, same block size, with an all-`X` record of length at least M inserted so that it forms its own block between existing blocks, and one leading filler block. `--dbsize` is the unfilled database's letter count. `--algo 0`. The query file is unchanged.

**Kill.** Any output byte differs from the unfilled stock run. One differing query is enough. Fillers are then not neutral, and the construction is dead. Do not replace `X` with another letter in that same registration.

Controls that make a mismatch uninterpretable, rather than a kill: the two stock replicates differ; the diagnostic build's first and last sequence ids disagree with the predicted cuts; a filler-only database emits a row; the run is not double-indexed or not multi-block.

Arms (i), (ii-b), and (iii) stay unregistered until (ii-a) matches. Arm (iii) is the construction itself. It dies on any byte difference in the candidate rows. It is unexercised unless a spanning block, both edge types, an interior filler, and cross-block printed e-value ties are present.

## Limits

- **Configuration.** θ_nr,a0 is not the qualified contract. Any database with two or more reference blocks has at least about 2×10⁹ letters, which the current wrapper refuses because automatic algorithm choice follows the actual size. `--algo 0` has not been qualified.
- **Scope.** One query block, sequential `.dmnd` loading, 12-column output, `--no-ranking`, `-k 0`. FASTA reference cuts and `--multiprocessing` use different cut rules and are outside the claim.
- **Checkability.** A production log prints M and the reference-block indices. It does not print which records fell in which block (`LAYOUT_FEASIBILITY.md` row 9). The wrapper can recompute the cuts from stored lengths and can read the replay database back. Edge placement in a production run is the source rule plus a diagnostic-build qualification. A diagnostic build is not an enforcement mechanism.
- **Cost.** Each touched stock block contributes about M letters, mostly `X` when the candidate group is small. If candidates touch every block, the input is not smaller than the stock database. No timing exists, and none is claimed.
- **Long-offset switch.** `Block::long_offsets` is `raw_len() > 2³²−1` (`block.cpp:67–68`). With one delimiter per record, `raw_len = letters + record count + 256`. A block of at most 2×10⁹ letters cannot reach the switch when every record is non-empty, because the record count cannot exceed the letter count. The review's objection that fillers trip this switch is not supported for this construction.

## Minimum evidence

All of the following, on one pre-registered input, with the diagnostic build used only to check cuts:

- stock replicates byte-identical;
- predicted cuts equal the diagnostic build's block ends;
- arm (ii-a) byte-identical to stock;
- arm (iii) byte-identical on the candidate rows, with the validity conditions in §7 met.

That package is finite evidence for this binary, this option set, and this input. It does not prove O1, (L⁺), or determinism beyond the replicates. It does not justify a UniRef run.

## Stop or pivot

| Observation | Action |
|---|---|
| (ii-a) differs by any byte | Stop. Do not invent another filler. |
| Diagnostic cuts ≠ greedy prediction | Stop. The source reading is wrong. |
| Arm (i), if it is ever run, changes a row whose block-local signature did not change | Stop. Edge context is not sufficient for rows. |
| (ii-a) matches and (iii) differs, and the diagnostic cuts were right | Stop. Do not retune filler lengths. |
| (iii) matches but no retained row sits on a record whose edge status differed from a single-block layout | Do not claim the mechanism. Report it as unexercised. |
| Bytes match, and almost every block is touched on a release of realistic size | Stop the systems claim. Feasible and not smaller is not a result. |

No implementation of fillers, and no change to the search contract, follows from a match. Implementation waits on the evidence above.

## Disagreements

1. **Reviewer versus the contract draft.** The review says the formal draft is decorative and should be cut. The four-layer notation is not a result, and the draft already says so (`FORMAL_CONTRACT.md` §4.2). Proposition M2 is not in the manuscript and was not in the review's verdict. It stands as the supporting selection bound, pending a line audit of its index ranges before anyone copies it into the paper. The contract draft's gap M3-a was stale: it still called a spanning group infeasible. Lemma C closes that only at the stock block size. A smaller block size stays unresolved. A coordinator note is now in the contract draft.
2. **Reviewer versus the layout draft, on fillers.** The review treats "no seeds" as the draft's neutrality argument and adds the long-offset switch as an open risk. The layout note already separates seed rejection from output neutrality and leaves (L⁺) open. The long-offset point is answered above from `block.cpp`. What remains open is real: seed rejection does not decide rows, and arm (ii-a) is the test.
3. **Reviewer versus the second-tool draft.** The review would replace the BLAST+ study with an MMseqs2 refusal experiment. Neither is adopted. BLAST+ under `-comp_based_stats 0` and a hit list large enough to avoid truncation does not exercise block edges, halos, or whole-record masking. MMseqs2 15-6f452, as read in `SECOND_TOOL.md`, has no database-size pin and a split-dependent prefilter. That is a source observation. Running it to watch a refusal does not test the construction. The disagreement with the second-tool draft is recorded there as its own strongest objection, and it is accepted.
4. **Layout agent's summary versus its file.** The summary said `--log` prints exact per-block letter totals and that copying whole blocks avoids O1. The file on disk, row 9, says a `.dmnd` load does not log per-block membership. The file is the record.
5. **Contract draft versus the layout note, on filler seeds.** M3-b said the seed behavior was unverified, citing DESIGN. The layout note traces rejection of the mask letter on the default seed path. Output neutrality is still unverified.

## Prior work, for this decision only

| Proposed piece | Closest predecessor | Difference | Result still required | Uncertainty |
|---|---|---|---|---|
| Filler replay at the stock block size | DIAMOND's own block rule, plus the maintainer's statement that block size changes results (PASTIS quotes the manual; the layout draft also cites issues #207 and #913 as provisional, and those issues were not re-opened here) | The predecessor states that different block sizes need not match. This construction tries to keep the stock size and imitate its edges with fillers. | Arm (ii-a), then arm (iii). | (L⁺). |
| Cut-local invalidation (M2) | Incoop (Bhatotia et al., SOCC 2011, doi:10.1145/2038916.2038923). Content-based chunking was read in Bhatotia's 2015 dissertation excerpt. The SOCC PDF was not opened. | Incoop changes the partitioner so an insertion does not move later chunk boundaries. DIAMOND's cutter is fixed. M2 says a moved cut invalidates only the windows that straddle it. | A line audit of the index ranges, then only if the replay experiment matches. The bound is not a result by itself. | The count assumes non-empty records and one delimiter. It is about signatures, not rows. |
| Second tool | iBLAST (hit and E-value match on growth; not approximate) and iSeqSearch (concordance) | Neither is a block-edge replay of an unmodified binary. | Nothing in this decision. | A tool with a real boundary-crossing or fixed-cut mechanism was not found in these two candidates. |

Ghost cells, halos, pinning, and dependency provenance are established and are not the claim.

## Next action

The main coordinator reads this note and either accepts the question or keeps the single-block refusal as the scope.

What that acceptance allows is one later registration: arm (ii-a) and its controls, written into git before any search. What it does not allow is filler code in the wrapper, arms (i) and (iii), a θ_nr,a0 benchmark, or a manuscript edit.

What kills the question before any of that is worth doing: a line audit that finds a per-block quantity, other than letters and the edge context, that the construction changes and that θ_nr,a0 does not pin. None was found in this pass. The audit is not a reason to delay the coordinator's decision; it is the decision's content.
