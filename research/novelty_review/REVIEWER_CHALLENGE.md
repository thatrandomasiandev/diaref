# Reviewer challenge

Date: 2026-11-18. The objections are written in the strongest form that still matches the artifacts. Existing evidence is credited. A gap is what a reviewer can still say after that evidence. The decisive result is the smallest experiment or proof that would retire the objection. The stop rule is what to do if that result fails.

Experiments that only repeat byte equality on another Swiss-Prot draw strengthen validation. They do not create a contribution. Experiments that would change the claim's scope are marked.

## Objection 1. The supported command is not the search users rerun, and the legal scale is the scale that is already cheap

**Strong form.** DIAMOND's documented default reports 25 targets per query (`-k 25`), chooses the thread count, and will split a large database into blocks. Block size and algorithm mode are documented to change results (`https://github.com/bbuchfink/diamond/wiki/3.-Command-line-options`). Halo's qualified command is `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2` plus `--no-ranking`, and the wrapper refuses at 256 MiB of letters or at a second block (`halo/contract.py` 13–18, 71–79). Swiss-Prot 2026_03 has 209,017,843 letters (`pilots/pilot1_halo/RESULT.md` 6), so the contract's ceiling is about 28% above the one database that was timed. The registered update is 1.224× and 1.238× on a 22-second run (`carc/bench/RESULT.md` 41–45). About 9.8 seconds of the update reprocess the whole release in Python, and the replay still searches 75,284 candidate subjects (`RESULT.md` 55–80). A user who needs a large database is refused. A user who needs the default 25 targets is outside the guarantee. A user who can change flags can turn on `--hamming-dist-boundary-check`, which pilot 1 shows drops 40 of 31,377 rows and is a different output, or can accept a full 22-second rerun. Byte equality of a non-default command on a database this size does not justify a systems paper.

**What already answers part of it.** The six lost rows in TARE's DIAMOND failure, and the two axes in the pilots, are missing or extra hits, not formatting noise. Pilot 1 arm B loses 6 of 31,377 rows; arm C restores them; a random pad of the same size does not; the boundary-check flag changes 40 rows (`pilots/pilot1_halo/RESULT.md` 19–25, 52–54). So there is a real correctness difference between a naive subset and the full run, and the flag is not a silent way to keep the default body. The manuscript does not claim the 1.23× figure is general (`evaluation.tex` 25–27). Cache fill is about 24 seconds and is excluded from the ratio, which is the honest accounting. Child RSS was not claimed.

**Remaining gap.** The guarantee does not cover the default command, the default target cap, or any database past one block. Equality of `θ` and `θ_nr` is an observation on five workloads, and the early-stop mechanism fired once without changing that output (`paper/CLAIM_CHANGES.md` 53–61). No measurement shows that the six-row effect, or the query-halo effect, survives under `--no-ranking` as an ablation: the qualified benchmark compares the whole updater to stock, not halo-off to halo-on. Payback against a 24-second fill is a handful of similar releases for a 4-second saving. Pipelines that hash stdout and cannot change flags are a real user; this contract does not serve the default invocation those pipelines hash.

**Smallest decisive result.** One registered paired run, on an already qualified workload, of three bodies under `θ_nr`: stock, the current updater, and the same updater with both halos removed. Pre-state the kill: if halo-off equals stock, the halo is not load-bearing under the contract that the paper can claim, and the neighbor story is an observation about a different command (pilot 1's). Also report the row-level diff between `θ_nr` with `-k 0` and a default `-k 25` run on the same queries, so the distance from the motivating command is a number rather than a flag list. This is a validation experiment. It does not add a mechanism.

**Stop or pivot.** If halo-off is already exact, stop writing the halo as the reason the qualified system is exact. If `-k 25` changes a large fraction of rows, stop saying the work preserves the motivating output. Pivot to a short note that states the contract, the 1.23× measurement, and the refusal, or stop. Do not begin a third tool, a pipeline paper, or more grouping work to rescue the objection.

## Objection 2. The proof assumes the open hypothesis, and the publisher does not check it

**Strong form.** Proposition 1 is exact replay if locality, pinning, determinism, representation, order, and complete candidates hold (`paper/sections/model.tex` 193–219). Locality is the statement that matching internal windows produce matching rows. The halo is built so the windows match. The proof applies the hypothesis to the construction. O1 says locality for the whole search is open (`paper/PROOF_OBLIGATIONS.md` 27–28): the fingerprint load is bounded; later stages are not. O6 is not discharged, because SIMD batching is finite-test only. O8 is finite-test only. The tripwire counts kept rows whose subject is outside that query's candidate set and misses any pair that was never replayed (`model.tex` 221–225). Publication requires `I ∧ A ∧ K ∧ (τ = 0) ∧ completed` (`halo/update.py` 66, 145–159) and does not compare to stock. TARE's pads and sample audit are not in this publisher. A wrong body can be published whenever locality fails on a pair the candidate set already contains, or whenever a true hit sits outside `U`. The theorem is a translation lemma. `research/DESIGN.md` 62–67 already says so.

**What already answers part of it.** The paper's abstract and discussion say conditional exactness and name the open obligations (`abstract.tex` 8–15; `discussion.tex` 5–43). Lemma 2 is not empty: raw windows were falsified, and the signature argument says why whole-record identity restores the implication under layout (K) (`model.tex` 126–159). Order is separated from content and tied to a total key plus input order, with one registered tie case (`discussion.tex` 22–24). The single-block and algorithm checks are real refusals, including a control that forced multiple blocks. The ranking early stop is identified and excluded from the guarantee rather than ignored. `τ > 0` fails the run instead of stripping the row.

**Remaining gap.** Conditional exactness with an unchecked condition is a specification, not an assurance result. The deployed check does not enforce (L), (CC), or content fidelity. Finite byte equality on development queries does not discharge O1. A reader who stops at "we prove byte-identical replay" will think the obligations are closed. They are not. The written (L) is subset-versus-full for one `(Q, E)` (`model.tex` 51–60). Lemma 1's stable-entry paragraph uses it to equate a run on `E_0` with a run on `E_1` (`model.tex` 118–121). That cross-release step is not an instance of the sentence that was assumed. Replay of a subset of `E_1` can use (L) as written. Completeness from the cache cannot, until locality is restated as a function of the windows and the pinned globals. R3b in `DESIGN.md` 99–125 is a sketch with a further quantifier problem: the chunk size is chosen by the existential claim, while the source notes fix DIAMOND's chunk at 400. An instance that only places more hitless targets than the wrapper's size bound does not fill a chunk of 400, and no output-changing input was registered. It should not be written as a theorem about this binary.

**Smallest decisive result.** This objection is not retired by another exact Swiss-Prot run. It is retired only by a source argument that every residue read on a path that can affect a printed row stays inside the declared windows, for this option set, or by an explicit decision to stop calling the proposition a guarantee about DIAMOND and to call the runs observations. A useful intermediate artifact, still validation rather than novelty, is a one-page trace list: each DIAMOND stage, whether its reads were inspected, and the sentence it is allowed to support. Stages that are untraced stay outside the proof.

**Stop or pivot.** If a source pass finds a cross-record read outside the window on a path that affects output, the current halo does not support the claim. Stop the proof. Either enlarge the contract until the read is gone, or stop claiming exactness and keep the empirical runs as a case study. Do not add runtime checks that only restate `τ` and describe them as closing O1.

## Objection 3. After TARE, the new facts are a masking counterexample and a narrower contract, and the counterexample never changed an output

**Strong form.** TARE already diffs releases, pins database size, replays candidates, batches them, pads neighbors, audits, and refuses. It published the 16/32 reference window and showed that one neighbor restores each lost line. Halo's query axis is that window on the other packed stream. Halo's signature invalidates extra entries (10,809 on the real release) and adds no candidate pairs; the raw rule's output was already exact on all four workloads (`nrec/RESULT.md` 27–28, 48–56). The diagnostic's fingerprint bytes changed and the focal outputs did not. Ghost zones and conservative invalidation already supply the construction. iBLAST already supplies incremental search with a stated form of agreement. What remains is an engineering port to a configuration DIAMOND will not use on the databases where incremental search matters, at 1.23×. That is a workshop note or a negative result about raw windows, not a second systems paper.

**What already answers part of it.** The query-side pilots are not implied by TARE's text. TARE's figure and refusal are about the database neighbor. Pilots 4c and 4e change and restore query rows against a full reference (`model.tex` 254–255). That kills record-subset invariance for this tool, including a sample-only audit that drops queries. The masking diagnostic is also not in TARE: equal raw contexts, changed internal bytes, source-level per-record tantan (`diagnostics/raw_vs_internal/REPORT.md`). Pilot 4d shows a constructed deletion with `Δ = ∅` where `Δ`-only selection misses two pairs. Publishing the filtered run, rather than refusing, is a real change of behavior on pilot 1's six rows. iBLAST does not do edits, deletes, neighbor context, or byte identity of the stock process (PLoS ONE 2021, Methods and the extra-hit paragraph). GeStore's merger fixes E-values; it does not replay a boundary-coupled subset (arXiv:1503.07759, §3).

**Remaining gap.** The new facts are true and small. The signature's extra invalidations were not needed for any registered output. The query halo was not shown to be necessary under `θ_nr`. The behavioral change from "refuse" to "publish" was shown on a command without `--no-ranking` and without a cross-release cache. A paper that leads with a general theory of bounded neighbor coupling will be read as a restatement of stencil halos plus TARE. A paper that leads with a 1.23× system will be read as an incomplete optimization.

**Smallest decisive result.** Decide the claim before more engineering. If the paper is the masking fact, the decisive missing result is one input, pre-registered, where raw-window selection drops or changes a row and `N_rec` does not. `nrec/RESULT.md` 56 says W4 was not redesigned to produce an output difference. If that input cannot be built under the pinned source, the signature is a soundness repair without an observed failure, and it should be a paragraph, not a contribution. If the paper is filtered replay, the decisive result is the halo-off ablation in Objection 1, under `θ_nr`, on a cross-release update. Either result is a validation or a kill. Neither is a new algorithm.

**Stop or pivot.** If no output-level masking failure can be shown, and halo-off under `θ_nr` is exact, stop the Halo paper. The predecessor already told DIAMOND users to rerun. If one of the two failures is shown, write that failure and the contract, and stop there.

## Other challenges, short

**Does order follow from subset execution?** Only given content fidelity and the single-block total order (`discussion.tex` 22–24). Multi-block join uses an internal double E-value and the raw score (`DESIGN.md` 147–152). Those are not in the 12 printed columns. Subset execution does not yield stock order for multi-block output by sorting the printed file. That path is not qualified.

**Is `N_rec` different from dependency tracking?** At the level of ideas, no. The domain fact is that the dependency is the neighbor's identity, not the neighbor's boundary residues, because the mask is whole-record. That fact is established. The output consequence is not.

**Is frontier selection a new algorithm?** No. It skips signatures inside a run of unchanged records. It matched full selection. Signature calls fell from 1,131,018 to 33,730, and the one complete wall did not (`carc/frontier/RESULT.md` 51–53, 86–99). Call-count reduction is not a result.

**Does grouping improve on TARE?** Not shown. The sort key is TARE's. The cost model is explicitly discarded. On the P3 repetition, zeroing replay search still leaves 11.6 seconds against a 7.3-second 3× reference (`COMBINED_PERFORMANCE_DESIGN.md` 43–53). Most of the replay database is candidate subjects, which grouping does not remove (lines 131–133).

**Is layout-faithful replay executable?** Not established. `DESIGN.md` 171–191: cut positions cannot be reproduced; edge status needs a different `-b` and filler records; production logs cannot verify edge placement; the log's block count is not the greedy count; single-block and joined printing are different paths. Representing an edge bit in the signature is not a replay.

**Does a third tool add a mechanism?** No tool beyond DIAMOND is implemented. BLAST+ remains a TARE refusal. `THIRD_PAPER_DIRECTION.md` proposes pipeline composition and says the obvious baseline is to rerun Halo when the query file changes. That draft is unreviewed. A second success that repeats the same window is another evaluation, not another contribution. It is not justified until Objection 1 is answered for DIAMOND.

**Top-k.** Do not claim impossibility. With fixed scores and a total order, a candidate set sandwiched between the true top-k and the full set preserves the top-k. That is final truncation. DIAMOND's ranking under `θ` can stop before extension, using targets that may never be printed (`discussion.tex` 27–32). Those are different. The qualified system avoids the second by `--no-ranking` and `-k 0`. R3a in the design note is minor and unused. R3b is a sketch.

## Work that will not move a paper enough

Stop these as research, not as optional cleanup:

- Frontier as a default or as a reported speedup. The qualification already refused that use.
- Metadata fusion and query grouping aimed at 3×. The design note's own budget says the untouched bytes exceed the target. Another fusion of the same stages repeats that arithmetic.
- A third aligner, MMseqs2 included, until DIAMOND has a claim that survives Objections 1 and 3. A repeated window is a repeated evaluation.
- Pipeline composition (`THIRD_PAPER_*`). GeStore already wraps unmodified tools in a workflow and merges partial outputs. The draft does not identify a mechanism GeStore lacks beyond Halo's open locality assumption.
- Radius inference, probe suites that "learn" `w`, and any audit that is sold as establishing (L).
- Multi-block implementation before the design note's kill experiment. Building fillers, a diagnostic DIAMOND, and a new `θ` is a large cost for a proposal whose own text says edge placement is not checkable in production and whose success would still sit under `--no-ranking` and `-k 0`. Run that experiment only if Objections 1 and 3 come out in favor of the halo. If they do not, the experiment optimizes a claim that has already failed.
- Further Swiss-Prot exactness repeats on the same two query sets. They increase the count of agreeing bytes without addressing scale, the default command, or the open proof.

## What would be a validation result rather than a contribution

- Halo-off under `θ_nr`.
- A second release pair at the same scale.
- An iSeqSearch comparison on hit overlap and time, labeled as a different equivalence.
- The boundary-check flag's row diff, which pilot 1 already has.
- Re-running the tie case and the multi-block refusal.

## Integration of the technical challenge

`research/novelty_review/_TECH_AGENT.md` was written by [Technical claim challenge](1adf3a0d-3820-4144-aab5-ea342fbbbdcd) after the first commit of this review. Overlapping conclusions were checked against the same files. Agreement is one reading, not a second source of evidence. The literature draft had not arrived.

Points adopted after that check, because the files support them and the first writeup omitted them:

- Lemma 1's cross-release use of (L) is outside the written quantifiers. See the claim audit.
- A Halo refusal does not publish an m8. TARE's refusal returns stock.
- Pilot 4b's own header is **INCONCLUSIVE**: the both-halo arm was byte-identical and the reference halo was necessary (5 rows), but the query axis was not exposed and `Δ+` was not exercised (`pilots/pilot4b_two_axis/RESULT.md` 1–25). The model table's "end to end" row should not be read as a pass of both axes.
- The CARC benchmark did not purge the page cache and makes no cold-cache claim (`carc/bench/PROTOCOL.md` 34–35).
- On the constructed deletion workload, one `θ_nr` update wall was 26.2 s against a stock search wall of 16.7 s (`θ`) or 17.9 s (`θ_nr`) (`carc/nr/RESULT.md` 19, 55–56). Those are single runs, and the stock figure is search time rather than the benchmark's `T_F`. They are the only high-churn timing in the tree, and they do not show the update ahead of search.
- The evidence-table caption still says every run was on one laptop (`model.tex` 246). Later rows of that table are CARC. The caption is wrong.
- `nrec/RESULT.md` 84–88 still says block layout and output order are not established. `discussion.tex` 18–24 later marks them enforced or discharged given content fidelity. The later text has the source argument. The earlier file was not revised. Order still depends on content fidelity.
- `research/frontier/ARGUMENT.md` line 3 still says the frontier work was not qualified. `carc/frontier/RESULT.md` records a passed job. The result file wins on the fact of the run. It does not win a speedup.
- TARE already measured iSeqSearch on one DIAMOND configuration: 407 of 31,377 shared rows were byte-identical (1.3%), and 133 hits pointed at sequences the new release had deleted (`tare/pipeline/paper/tare/main.tex` 165–167). Halo has not repeated that comparison. Q5 is still a todo.
- The single-block query check bounds sequence letters (`contract.py` 75–76). `DESIGN.md` 137–139 says DIAMOND cuts query blocks on raw FASTA bytes, headers included. A query file of a thousand proteins does not exercise that hole.

No conclusion in the first commit was withdrawn. The proof is weaker than that commit said, because of the quantifier gap. The practical recommendation is unchanged.

## Integration of the literature review

`research/novelty_review/_LIT_AGENT.md` is [Literature novelty audit](3d2d53a7-e764-4a31-9356-289da44d4577). It was read after the technical integration. Shared conclusions about iBLAST, GeStore, ghost zones, TARE, and the 1.23× ratio are the same corpus, not corroboration.

**Not adopted.** The draft says DIAMOND issue 207 shows that frequent-seed suppression depends on the whole block, so a boundary halo cannot make subset replay exact, and the conditional writeup should not be started. The issue comment is real: Benjamin Buchfink, 22 April 2018, wrote that ignoring very frequent seeds "can be different depending on the block size" (https://github.com/bbuchfink/diamond/issues/207). The current advanced-options page, re-read in this integration, says `--freq-masking` enables frequency masking "instead of complexity" and that frequency masking "was the default behaviour prior to v2.0.12" (https://github.com/bbuchfink/diamond/wiki/Advanced-options). The qualified binary is 2.2.5. `carc/O_REPORT.md` line 98 classifies seed-frequency masking as off by default and not active under θ, citing `run/config.cpp:156–159`. `research/DESIGN.md` line 156 says the same for the θ_nr multi-block reading. This integration did not re-open `config.cpp`. The 2018 comment does not by itself kill the registered byte-identical runs, and it does not replace the halo-off ablation. A low-complexity seed cut remains in the option page (`--seed-cut`). The project's table calls that cut local. That classification was not re-traced here.

**Adopted as a limitation on citations.**

- Do not cite a Kendall τ for iSeqSearch. The draft reports that the PeerJ HTML disagrees with itself (body 0.48 and 0.57; caption 0.85 and 0.93). This integration did not re-open the PDF. `research/DESIGN.md` 203–205 uses 0.48. That number stays unverified.
- Do not cite Darling, Carey, and Feng 2003 for the database-length pin. The draft read that PDF and did not find the sentence. iBLAST's methods paragraph is the source in hand.
- `--no-ranking` is a documented switch since v2.0.3, not an undocumented patch. The same page defines it as disabling the heuristic that drops hits before gapped extension. The wiki also says `-k` "does not only affect the reporting, but also the algorithm." Both sentences were on the pages re-read here. The contract is still not the default command.
- The draft's reading of Buchfink, Reuter, and Drost, Nature Methods 2021, is that the methods already describe a 48-letter window loaded at both the query location and the subject location, and do not say the window crosses a record boundary. This integration did not re-open that paper. If that reading holds, the two-sided window is DIAMOND's published algorithm, the 16/32 split and the cross-entry effect are TARE's, and Halo's query-file experiments are an output measurement rather than the discovery that a query window exists. The draft did not read the call graph, and it says so.

**Left as the draft's reading, not re-fetched here.** Madden's 2019 reply: database order breaks ties, and composition-based statistics for proteins are applied to a limited subject set. Useful for a BLAST+ refusal paragraph. Not a DIAMOND result. ScalaBLAST was not opened. The 2017 GeStore journal PDF was not opened; the workshop PDF remains the source for the HMMER plugin sentence.

The recommendation is unchanged. The frequency-filter experiment the draft asks for is not the next action.

## What would change the contribution

Only one nearby result would change the scope: a pre-registered multi-block replay that matches stock ordered bytes when cuts move, with the controls in `DESIGN.md` §5, including a diagnostic build that confirms cuts. That result is not in hand. It is allowed to kill the scale claim. It is not a reason to keep the performance workstreams alive in the meantime.
