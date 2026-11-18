# Recommendation

Date: 2026-11-18. This is a recommendation to stop or narrow, not an acceptance forecast. No probability is stated. A fallback note is not automatically publishable.

Commissioned review drafts had not been written at the time of this recommendation. The judgment is from the artifacts and the papers named in `PRIOR_WORK_MATRIX.md`.

## Strongest thesis that is defensible today

On Swiss-Prot-sized databases, DIAMOND 2.2.5's stage-1 fingerprint reads across record boundaries on both the query and the reference streams. A per-record mask means those bytes are not a function of the raw residues in the window. Under a contract that disables adaptive ranking, reports every target, pins the database size, and refuses a second block or a database of 256 MiB letters or more, replaying candidate records with their original neighbors reproduced the full run's ordered output bytes on the registered workloads, about 1.22–1.24× faster than rerunning. The locality assumption for the rest of the search is open. The publisher does not check it against a full run.

That paragraph is an empirical systems note about one binary. It is not a theorem about incremental search, and it is not a performance result.

## Strongest thesis that still needs evidence

The same contract can be extended to multi-block databases by replaying through DIAMOND's own block join, with filler records and a different block size chosen so that candidate records keep the edge status they had in the full run. `research/DESIGN.md` §3 and §5 specify this and do not claim it. Until the pre-registered outcome is MATCH, with cuts confirmed by a diagnostic build and with the infeasible-layout case counted, this thesis does not exist. If the outcome is CORRECTNESS_FAILURE or INFEASIBLE_LAYOUT, the thesis is false and the scope stays the single-block note above.

A second thesis that would need a different experiment: there exist inputs, under the pinned source, where raw-window invalidation changes the output and whole-record signatures do not. That experiment is what would make `N_rec` an observed repair rather than a sound over-approximation. It has not been run. `nrec/RESULT.md` says the raw rule was exact on the four workloads.

## At most three contributions

If a paper is written from today's evidence, these are the only three that should appear, in this order:

1. **Raw windows are the wrong invalidator for this mask.** Equal raw 16/32 contexts coexist with changed fingerprint bytes (20/214 reference, 22/214 query). The signature that restores the implication is the identity and length of each whole record in the window, under a single-block layout. State that no registered output required the extra invalidations.
2. **Filtered two-axis replay, as a change from TARE's refusal.** TARE adds the reference neighbor and refuses. The query stream has the same window, and tested query subsets change printed rows. The filtered halo run matched stock on the pilot that reproduced TARE's six lost rows, and the qualified updater matched `θ_nr` stock on the registered cross-release runs. Do not describe the radius as proved.
3. **The refusal boundary that makes those runs meaningful.** `--no-ranking`, `-k 0`, one block, algorithm check, identifier check, and the 256 MiB letter bound. Exactness is claimed only inside that fence. Default `-k 25` and multi-block search are outside it.

Do not list frontier selection, grouping, a 3× goal, radius inference, a general opaque-command calculus, or a third tool.

## Minimum evaluation

Validation, required before the note is honest:

- Halo on versus halo off, both axes, under `θ_nr`, on one cross-release workload, with the kill stated in advance.
- The existing 10/10 byte comparison and the stage breakdown (search 6.3 s, Python ~9.8 s, end-to-end ~1.23×). Keep W1 and W2 labeled as development queries.
- The boundary-check flag's 40-row diff against the body being reproduced, from pilot 1, repeated under `θ_nr` if the command differs.
- One table of obligations with the words already in `discussion.tex`: O1 open, O6 not discharged, O8 finite, publication predicates not a proof.
- iSeqSearch, if compared, on the same release pair, with hit overlap and time, and with the equivalence relations written in the caption. Concordance is not byte identity. This comparison strengthens the related-work claim. It is not a new result.
- Cache-fill cost and the approximate payback on this database, so a 1.23× ratio is not read as a workflow win.

Not required for this thesis: UniRef, a third tool, frontier, grouping, or a new audit theory.

Required only if the thesis is the multi-block extension: the experiment already written in `DESIGN.md` §5, unchanged, with INFEASIBLE_LAYOUT and CORRECTNESS_FAILURE as first-class outcomes. That experiment is scope-changing. It should not be started in order to decorate the single-block thesis.

## Two tools, or three

One tool. DIAMOND is the case TARE refused, and the window was measured on both inputs. A second tool is justified only if its coupling is a different mechanism and the replay still matches. BLAST+ `max_target_seqs` and composition-based statistics are truncation and score-adjustment couplings, not a second fingerprint. Mapping them as refusals is a boundary table, not a second success. HMMER and Infernal are TARE's results; repeating them does not make Halo broader.

Three tools are not justified. A third success that uses the same halo would be another data point. `THIRD_PAPER_DIRECTION.md` is an unreviewed proposal about pipelines. It should not be drafted as a paper while the DIAMOND claim is this narrow. GeStore already supplies plugin incremental updates for unmodified tools inside a metagenomic workflow (Pedersen and Bongo, FGCS 2017, arXiv:1503.07759, META-pipe section).

## Scope

Focused bioinformatics system, one aligner, one contract. Not a general incremental-computation paper. Self-adjusting computation, build systems, INCR, and ghost zones own the general ideas. The defensible residue is the DIAMOND mask, the query axis, and the contract.

A EuroSys-style general-systems framing is a mismatch for the evidence in hand. The official EuroSys 2027 call (`https://2027.eurosys.org/cfp`, retrieved 2026-11-18) asks for computer-systems research, limits technical content to 12 pages plus unlimited references, and encourages the SIGPLAN templates. Both 2027 cycles are past: spring full papers were due 14 May 2026, fall full papers 24 September 2026. No official EuroSys 2028 call was found. The outline's mid-May 2027 date is an extrapolation, not a deadline. The fetched call text does not include the arXiv retitling rule the outline states; that rule was not verified in this pass.

This review did not re-check a SIGOPS ATC 2027 call. Do not plan on one.

A methods or application venue that already publishes incremental search (the iBLAST and iSeqSearch line) is a better technical fit for a one-tool conditional result, if the halo-off ablation and the default-flag comparison are reported plainly. Journal instructions were not verified here, so no journal is selected. Fitting the evidence is the reason. Prestige is not.

Do not submit the current manuscript anywhere. The introduction, design, related work, and conclusion are todos. The abstract's evaluation sentence is a todo. The model section is ahead of the evidence only in tone: it is careful about open obligations and easy to over-read as a proof that DIAMOND is local.

## Correctness limitations that stay in the paper

- (L) is open for every stage past the fingerprint. As written, it also does not cover Lemma 1's comparison of `E_0` with `E_1`. That step needs locality restated as a function of the windows and the pinned globals.
- A refusal does not return a stock run. The caller gets a status and no published body.
- A read inside the window need not affect output, so `N_rec` is not claimed to be semantically minimal. `DESIGN.md` 69–84 is the right wording.
- `τ = 0` does not mean the candidate set is complete.
- The publisher does not re-execute stock. Exactness in deployment is unchecked beyond the contract predicates.
- Determinism is an assumption with finite support at two threads.
- Single-block layout is a refusal, not a theorem about larger files.
- `θ` versus `θ_nr` byte equality is an observation. Both update entry points default `theta` to `THETA`, which still ranks (`halo/update.py` 63, `halo/ri_update.py` 110). The guarantee has to name `θ_nr` at the call, not by default.
- Query halos assume the query file is the same file the cache was built on.

## Literature questions that stay open

Listed in `PRIOR_WORK_MATRIX.md`. The ones that could still move the related-work section are the unread remainder of iSeqSearch's results, and a direct read of Shah 2019 before the refusal map is written. Cheney's uncomputability result is not available as a citation from this review. None of these questions is a reason to pause the stop decision on grouping, frontier, or a third tool.

## What to stop

Stop the performance family (grouping, metadata fusion, frontier-by-default, the 3× target) as a research path. The combined design already shows the arithmetic. Stop pipeline-transfer writing. Stop multi-block implementation. Stop further exactness campaigns on the same two query sets.

Keep the qualified `θ_nr` updater as a frozen artifact. Do not change it while the ablation below is the open question.

## One next action

Register, and do not yet run, a halo-off ablation under `θ_nr` on one already qualified cross-release workload: stock, current updater, and updater with both halos removed. The kill is: if the halo-off body equals stock, the qualified system does not depend on the mechanism the paper would claim, and the Halo paper stops. A second arm, same registration, is the row diff between this `θ_nr` command and DIAMOND's default `-k 25` without `--no-ranking`. That arm measures distance from the motivating command. It does not start multi-block replay, grouping, a third tool, or a manuscript rewrite.

This action waits for an explicit go. The registration is the action. The run is not included.
