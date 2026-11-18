# Research decision

Date: 2026-11-18. Branch `depth-research` at base `8b84162`. Nothing here was implemented or run. The manuscript was not edited.

**Decision.** No primary contribution, and no supporting contribution. The three notes do not clear soundness, prior art, and a falsifiable new result together. [Independent review](INDEPENDENT_REVIEW.md) reaches the same conclusion. Return this to the main coordinator as a stop, not as a paper plan.

The maintained claim stays where `paper/CLAIM_CHANGES.md` left it: conditional exactness of the repaired single-block method under θ_nr. The registered CARC result remains about 1.22–1.24× on two development workloads. O1 is open. O8 is finite evidence. Part of O6 is unresolved.

## What was actually established

**Layout.** DIAMOND 2.2.5 `6dc5717` ends a reference block on the record that crosses the letter budget (`sequence_file.cpp`, `load_twopass`: the loop continues while the sum *before* the current record is below `M`). Every non-final block therefore satisfies \(L - \ell_{\mathrm{last}} < M \le L\). Keeping the stock `-b` meets that interval for every spanning block at once. DESIGN §3's "infeasible" label is wrong. The case is feasible by replaying that stock block whole. The cost is about (touched blocks) × `M`, not a function of the candidate count. Context equality under that construction is a source argument. Row equality is not. It needs an extra premise, L⁺, because the manuscript's locality quantifies over subsets of the original file, and all-`X` fillers are not in that file. `X` is mask letter 23, and the default seed routine rejects it. That does not show the printed rows are unchanged.

**Contract.** For the pinned single-block configuration, \(P = J \circ F \circ L \circ T\) restates Proposition 1 and Lemmas 1–2. The one sharpening is that row existence and row bytes use different global premises (G-inv and G-pin). The one new statement is an invalidation bound: a retained record is extra-invalidated only when its block-local window, or the matched old record's window, straddles a cut, and each cut touches at most \(\lceil(a-1)/2\rceil + \lceil b/2\rceil\) non-empty records (24 at radius (16, 32)). That bounds selection. It does not replay.

**Second tool.** BLAST+ 2.14.1 `blastp` (tarball SHA-256 `712c2dbdf0fb13cc1c2d4f4ef5dd1ce4b06c3b57e96dfea8f23e6e99f5b1650e`) and MMseqs2 `18-8cc5c` (`8cc5ce367b5638c4306c2d7cfc652dd099a4643f`) do not read across a record boundary in the paths that were opened. \(N_{\mathrm{rec}}\) is empty for both. Neither tests the halo. BLAST+ can still change which alignment is printed through the database residue total and the sequence count. `-dbsize` pins only the total. The sequence count is visible to the unmodified binary through alias keys `STATS_NSEQ` and `STATS_TOTLEN`. The review re-opened that statistics path. If `-dbsize` alone already matches stock, the study replicates TARE's pin and stops. A default MMseqs2 refusal is boundary evidence, not a transfer.

## The question that is not ready

Can one invocation of unmodified DIAMOND, at the stock block size, with all-`X` fillers, `--dbsize` pinned to the full release and `--algo 0`, reproduce the stock retained rows on a multi-block reference?

The construction in `LAYOUT_FEASIBILITY.md` is a sufficient layout procedure for edge context. It is not an algorithm for exact output until L⁺, filler neutrality, the join path, and the open obligations are discharged or the bytes match under a registered kill.

**Strongest simple alternative.** Keep contract K: one reference block and one query block, and refuse anything larger. That is the method that has registered exactness. It does not need fillers.

**Decisive experiment, not started.** Arm (ii-a) of the layout note: insert all-`X` blocks into an otherwise unchanged multi-block reference, pin `--dbsize`, set `--algo 0`, and compare ordered bytes with stock. Any difference kills filler replay. Arms that change `-b`, move cuts, or subset the reference stay unstarted until that arm passes. A pass would still not be a paper. It would only reopen row equality.

**Applicability and what a run can check.** The construction is for θ_nr plus `--algo 0`, sequential `makedb`/`blastp`, non-empty records, and one delimiter. That option set is not the qualified contract: the wrapper refuses a database at or above 256 MiB because the automatic algorithm follows the actual size, and `--algo 0` has not been qualified. `--multiprocessing` uses a different cut (`letters > M` in `DatabaseFile::create_partition`) and is outside the claim. A block of at most 2×10⁹ letters cannot reach `Block::long_offsets` (`block.cpp:67–68`) while every record is non-empty, because the buffer is letters plus one delimiter per record plus 512 padding bytes, and that sum stays below 2³². Production logs can show block size, algorithm, query block, progress lines, and the stored lengths and order. They cannot show which record landed in which block. A diagnostic build would not become a production enforcement mechanism.

**Minimum evidence that would reopen a claim.** Ordered-byte equality on arm (ii-a), with the determinism control passed, and then the same equality on a reduced replay in which at least one stock edge context is exercised and would have differed without the filler placement. One Swiss-Prot-scale mechanism test. Not a speedup.

**Stop or pivot.**

- Any byte difference on arm (ii-a): stop. Do not tune fillers.
- Arm (ii-a) passes but the reduced replay does not: the dependence is not only the edge context. Stop the construction.
- Spanning blocks dominate the letter count on a real release pair: the construction does not reduce work. Keep the single-block refusal.
- BLAST `MATCH_PIN_ONLY`: do not describe BLAST as a second mechanism.
- Do not pivot to MMseqs2, a third tool, or the 3× performance plan from this note.

## What this decision does not claim

No necessity, minimality, or impossibility. No exact multi-block replay. No output-neutral fillers. No new theorem from the four-layer notation. No halo transfer to BLAST+ or MMseqs2. iBLAST is not approximate. Exact top-\(k\) after full alignment is not a replay obstruction. The Mac 1.88× figure is not this method.

## Disagreements, and where they stand

The layout note calls the edge-context construction a sufficient condition for a reduced input. The review says that is a layout fact, not a replay proof. The decision follows the review.

The contract note lists three additions. None is a contribution. G-inv versus G-pin and the cut bound stay in the note as clarifications.

An earlier second-tool draft recommended BLAST+ with composition-based statistics off, and an earlier review preferred an MMseqs2 refusal. The current second-tool note supersedes that draft. The review withdraws the refusal objection against the current note. Neither version is a contribution.

## Provenance

| Item | Revision read |
|---|---|
| Halo tree | `8b84162` |
| DIAMOND | `6dc57174369ba131d35a21db9735a48ac01e6610` |
| BLAST+ | 2.14.1, SHA-256 above; manual not read |
| MMseqs2 | tag `18-8cc5c`, commit above |
| Claim record | `paper/CLAIM_CHANGES.md`, `paper/PROOF_OBLIGATIONS.md`, `research/DESIGN.md` rev. 2 |

Workstreams: layout, contract, second tool, and the independent review in this directory. The replay-`k=1` and metadata worktrees were not edited.
