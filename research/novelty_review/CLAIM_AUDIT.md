# Claim audit: Halo against TARE and the artifacts

Date: 2026-11-18. Independent review. Read-only. No code was executed.

This note separates what the repository implements, what a registered run observed, what a design document proposes, and what prose asserts without support. It does not treat other workstreams' conclusions as evidence. Line numbers refer to commit `8b84162` unless a file is named as untracked.

Two commissioned drafts were requested. The technical draft is `research/novelty_review/_TECH_AGENT.md`, integrated in `REVIEWER_CHALLENGE.md` after this file's first commit. The literature draft had not been written at that integration. Overlap between this audit and the technical draft is one reading of the same artifacts.

## 1. What the manuscript actually is

`paper/main.tex` is a SIGPLAN skeleton. The load-bearing prose is `paper/sections/abstract.tex`, `model.tex`, part of `evaluation.tex`, and `discussion.tex`. The introduction, background, design, implementation, related work, and conclusion are almost entirely `\todo` placeholders (`introduction.tex` 8–34, `design.tex` 12–35, `related.tex` 6–19, `implementation.tex` 5, `conclusion.tex` 3).

`outline.md` is a direction note from 2026-11-16. It is not the paper. Where it conflicts with `paper/CLAIM_CHANGES.md` or `paper/PROOF_OBLIGATIONS.md`, the later claim log wins. The outline's one-sentence thesis (`outline.md` 42–47) says the coupling "only reaches a fixed number of bytes" and that a halo makes the unmodified binary print the full run. The manuscript and the obligation log say bounded locality is an open hypothesis (`abstract.tex` 8–13; `PROOF_OBLIGATIONS.md` 23–28, O1 **OPEN**).

`research/DESIGN.md` labels itself "for review; nothing implemented" (line 1) and withdraws three earlier overclaims (lines 14–22). `research/COMBINED_PERFORMANCE_DESIGN.md` says it authorizes no new profile, qualification, or benchmark (line 3) and is "not a novelty claim" (line 5). `research/THIRD_PAPER_DIRECTION.md` and `research/THIRD_PAPER_LITERATURE.md` are untracked drafts in the main checkout. They are incomplete and unreviewed as claims. This audit uses them only to see what is being proposed.

## 2. What TARE already owns

The predecessor manuscript is `tare/pipeline/paper/tare/main.tex`. Inherited, and not a Halo contribution:

- Release diff, candidate selection, database-size pinning, candidate-only replay, batching, pads, a sampled audit, and refusal (`main.tex` 94–99, 186–206, 440–456).
- The DIAMOND root cause: the stage-1 fingerprint reads 16 bytes before and 32 after a seed and does not stop at the entry boundary (`main.tex` 742–747, Figure on the neighbor). TARE's response is a neighbor pad that restores the missing line so the check can refuse (R5). The pad is a detector, not the published output.
- Refusal of DIAMOND and BLAST+ in the tested settings (`main.tex` 108–109, 191–192, 762–768).
- Conditional exactness versus a probabilistic audit. Halo must not collapse those.
- A batch planner keyed by rarest candidate (`research/perf/GROUPING_DESIGN.md` 9–27, describing `tare/pipeline/acts/replay_batch.py`). DIAMOND was refused on that path.

TARE did not publish: query-file neighbor dependence; replay that keeps the neighbors and filters context-only rows; whole-record dependency signatures; a `--no-ranking` contract; or a DIAMOND speedup.

## 3. Configuration that was actually qualified

From `halo/contract.py` 13–18, the search options are:

```
--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1
--threads 2 --outfmt 6 <12 columns>
```

`θ_nr` appends `--no-ranking`. Subset searches add `--dbsize` set to the full release's letter count. The wrapper refuses a database of at least 256 MiB letters (`contract.py` 71–79) and refuses a log that is not double-indexed with one query block and reference block `1/1`.

This is not DIAMOND's default command. The official option page, read 2026-11-18, states that `--max-target-seqs` / `-k` defaults to 25, and that `-k 0` reports every target with an alignment (`https://github.com/bbuchfink/diamond/wiki/3.-Command-line-options`). The same page states that `-b` changes results across block sizes, and that compositional-correction mode 1 (Hauser) is the default. `--no-ranking` is a project-identified switch, not part of the default command.

Both `halo/update.py` (line 63) and `halo/ri_update.py` (line 110) default the `theta` argument to `THETA`, which still includes ranking. The discharged ranking claim is only for an explicit `θ_nr`. A caller who uses the default argument is outside that claim. `CONFIGS` accepts both.

Publication in `halo/update.py` 66 and 145–159 requires identity checks, the algorithm check, the single-block check, a zero tripwire, and completion. It does not compare the body to a stock run, and it does not run TARE's pads or sampled audit. `PROOF_OBLIGATIONS.md` 37–38 says the same: those guards do not establish candidate completeness or bounded locality. The CARC benchmark did compare to stock, because the experiment ran stock. A deployed update does not. On a contract failure the status stays `REFUSED` and the provisional body is not renamed into the published output (`update.py` 167–171). TARE's refusal returns a full stock run (`tare/pipeline/paper/tare/main.tex` 186–187). Halo's refusal returns a status.

## 4. Claim inventory

| Statement | Class | Where | Status |
|---|---|---|---|
| Reference-side 16/32 fingerprint read, and subset replay without the neighbor loses rows | Predecessor, reconfirmed | TARE `main.tex` 742–747; pilot 1 arm B, 6/31,377 missing | Established for that input. Not new. |
| Keeping whole-record neighbors and dropping halo-only rows restores that body | Implemented observation | `pilots/pilot1_halo/RESULT.md` 19–25. Command has **no** `--no-ranking` (`PROTOCOL.md` 26–29) | Exact on one 300-query, one-release pilot. Not the qualified cross-release contract. |
| `--hamming-dist-boundary-check` matches a full run of itself by changing the default body (40/31,377 rows) | Observation | pilot 1 arm BC; DIAMOND 2.1.25 changelog adds the flag | A simpler alternative for a different output. |
| Query-side neighbor dependence, and restoration by a query halo on tested subsets | Observation | pilots 4c and 4e, summarized in `model.tex` 254–255 | Real for those draws. Not a universal radius. Same fingerprint load on the query stream (`diagnostics/raw_vs_internal/REPORT.md` 12–17). |
| `Δ` alone misses pairs when neighbors change and no entry is edited | Observation on a constructed deletion | pilot 4d; `model.tex` 256 | Necessary in that construction. Not exercised as an output miss on Swiss-Prot 2026_01→03. |
| Equal raw boundary residues do not imply equal fingerprint bytes, because tantan masks each whole record | Source plus registered diagnostic | `REPORT.md` 33–40; `model.tex` 126–134: 20/214 reference, 22/214 query; controls passed; no focal output change | The phenomenon is established for this configuration. Output impact was not observed. |
| `N_rec` (whole-record identity and length of the window's records) is a sound invalidator under (R)(i) and single-block layout (K) | Conditional lemma | `model.tex` 146–159, Lemma 2 | The proof is a translation under those hypotheses. (K) is enforced as a size restriction, not proved for every input. |
| `N_rec` selected complete candidates and byte-identical output on four workloads | Observation | `nrec/RESULT.md` 48–56 | True, and the raw rule was also exact. `N_rec` added candidates on none of the four. `|Δ+|` 16,285→27,094 on the real update. |
| Proposition 1: filtered two-axis replay equals the full body | Conditional proof | `model.tex` 193–219 | Holds if (D), (G), (L), (O), (R), and (CC) hold. (L) is open. See §5. |
| `θ_nr` update equals `θ_nr` stock in ordered bytes on W1–W5 and on the CARC benchmark (10/10) | Registered observation | `CLAIM_CHANGES.md` 53–61; `carc/bench/RESULT.md` 17–22 | Finite, reused or development queries. Not a proof of (L). |
| `θ` and `θ_nr` stock bodies matched on five workloads | Observation, explicitly not a guarantee | `CLAIM_CHANGES.md` 56–59 | Early stop ran on 1/960 W1 queries and did not change that output. Targeted W5 control did not fire. |
| Output order under the contract, given content fidelity | Source argument plus one tie case | `discussion.tex` 22–24 | Discharged only given content fidelity, inside the contract. |
| SIMD lane isolation | Source argument plus 177 variants | `PROOF_OBLIGATIONS.md` 52–62 | Finite tests. O6 not discharged as a whole. |
| Determinism | Finite repeats | O8 | Not a source proof. Thread count is part of `θ` (2). |
| Median 1.224× and 1.238× versus `θ_nr` stock | Registered timing | `carc/bench/RESULT.md` 41–45; `evaluation.tex` 16–27 | One release pair, exclusive EPYC 7513, development queries. Search 6.3 s vs 19.1 s; Python on the full files ~9.8 s. |
| Mac 1.88× | Historical, different method | `CLAIM_CHANGES.md` 69–73 | Must not be cited as the repaired system. |
| Frontier selector matches full selection; 33,730 vs 1,131,018 signature calls | Qualification of an opt-in mode | `carc/frontier/RESULT.md` 33–65 | Sets and bytes matched. One shared-node complete wall was slower (17.03 s vs 16.46 s). Not an end-to-end speedup. |
| Grouping to reach ≥3× | Proposal, unmeasured | `COMBINED_PERFORMANCE_DESIGN.md` 43–53, 123–133 | The design's own arithmetic says grouping cannot reach the 7.308 s reference. |
| Multi-block layout-faithful replay | Feasibility proposal | `DESIGN.md` 128–191, 225–312 | Not run. Changes `-b` and inserts filler records. Edge placement not verifiable from production logs. |
| Pipeline composition across changing query files | Unreviewed proposal | `THIRD_PAPER_DIRECTION.md` 1–5, 64–75 | Not implemented. The draft itself calls the extension an obvious baseline. |
| "Provable" or universal exactness; radius inference; first exact incremental BLAST | Unsupported if stated | Abstract no longer says the radius is inferred (`CLAIM_CHANGES.md` 4). Outline still sketches inference as superseded. | Do not revive. |

## 5. The theorem

Proposition 1 (`model.tex` 193–219) assumes determinism (D), global pinning (G), bounded internal locality (L), order (O), representation (R), and candidate completeness (CC). Lemma 1 derives (CC) from (D), (G), (L), (R), and either the falsified raw-context hypothesis or, with `N_rec`, layout condition (K). So (CC) is not an independent discovery. It is the selection consequence of locality.

(L) (`model.tex` 51–60) says that if the internal windows match, the rows for that pair match, including emptiness. Part (2) of the proof applies (L) to the halo inputs. The halo is defined so that the raw windows match (`model.tex` 170–175). Under (R), whole-record raw agreement lifts to internal agreement. The filtered body is then the full body.

What is not tautological:

- Residue windows are the wrong objects. Tantan's per-record pass can change a boundary byte when the edit is outside the raw window (`model.tex` 126–134). Lemma 2 replaces the residue test with the identities and lengths of the records that touch the window, under a stated single-block layout.
- Halo-only rows must be dropped. Pilot 1 arm C0 kept one extra row (`pilots/pilot1_halo/RESULT.md` 23).
- Order is a separate obligation. It is argued from DIAMOND's sort and reorder queue only given content fidelity (`discussion.tex` 22–24).

What the theorem does not do:

- The written (L) does not license the cross-release step in Lemma 1. (L) says that a subset of one pair of files `(Q, E)` matches that same full run when the internal windows match (`model.tex` 51–60). Replay inside one release can use that sentence. The stable-entry case of Lemma 1 concludes that rows against `E_0` equal rows against `E_1` (`model.tex` 118–121). Those are two full runs. Equal windows plus the subset-versus-full statement do not equate them. `DESIGN.md` 37–40 rewrites locality as a function of the windows and the pinned globals. The manuscript does not. This gap was identified in the later technical draft and checked against those lines. It is a defect in the written proof, separate from O1 being open.
- It does not show that DIAMOND's later stages stay inside (16, 32). O1 is open: the fingerprint radius was re-read for the AVX2 path; other boundary reads are untraced (`PROOF_OBLIGATIONS.md` 27–28). A bounded load in the fingerprint is not a bound on every input the search uses, and a byte that is read need not affect the printed row (`DESIGN.md` 16–19 states the second point and withdraws semantic minimality).
- It does not apply to the default command. Adaptive ranking can stop extension using other targets (`discussion.tex` 27–32). That dependence is outside (L) at any fixed window.
- `τ = 0` does not prove (CC) or (L). A missed pair whose subject is outside `U` never appears in the replay (`model.tex` 221–225). A wrong row whose subject is inside `C_q` does not trip `τ` either. `DESIGN.md` 109–114 sketches that case for ranking; it is an information argument, not a registered counterexample. The one observed early stop did not change output.

`DESIGN.md` 62–67 already rates the corresponding statement as a translation lemma. That rating is right. Calling it a theorem in the paper is a presentation choice. It does not add a fact about DIAMOND beyond the hypotheses.

Final truncation is a different case, and it is not an impossibility. If scores are fixed and the tie order is total, `TopK(E) ⊆ C ⊆ E` implies `TopK(C) = TopK(E)`. `DESIGN.md` 86–97 (R3a) is that observation, plus a depth of `k` plus the number of deleted or changed members of a longer cached list. It applies only when truncation happens after scoring, not when DIAMOND drops targets before alignment. Halo's qualified command uses `-k 0`, so R3a is not the system being measured.

## 6. What Halo adds, once inheritance is removed

1. **Use the neighbor as input to the answer, and filter.** TARE adds the neighbor to expose a mismatch and then refuses. Halo emits the filtered halo run as the result. Pilot 1 shows this on the old failing case, without `--no-ranking`. The qualified cross-release runs show byte equality of the whole updater, not a halo-off ablation under `θ_nr`.
2. **The same window on the query file.** TARE published the reference side. The query side is the same load applied to the query buffer (`REPORT.md` 12–17), and pilots 4c and 4e show that it changes printed rows on those inputs. Record-subset invariance fails for DIAMOND. The maintained cache still binds a fixed query checksum (`update.py` 76–77). Query halos repair context inside one query file. They are not an update algorithm for a changing query set.
3. **Record-level invalidation after a real masking counterexample.** The diagnostic is the sharp new fact. The repair is standard conservative invalidation once the dependency is "the whole records that touch the window," because the mask is a function of the whole record. On the registered outputs, the raw rule already matched, and the extra invalidated entries produced no new candidate pairs (`nrec/RESULT.md` 48–64).
4. **A refusal boundary around the mechanisms that are not local.** Single block, actual database size under 256 MiB, double-indexed algorithm, unique identifiers, and `--no-ranking` for the stated guarantee. This is contract engineering guided by source reading. It is part of the evidence, not a separate algorithm.

Not added: a proved radius; a general opaque-tool calculus; a third search tool; a multi-block method; a 3× system; a frontier algorithm that speeds up the update.

## 7. Practical measurements that bound the claim

Swiss-Prot 2026_03 in the pilot is 575,748 entries and 209,017,843 letters (`pilots/pilot1_halo/RESULT.md` 6). The contract refuses at 256 MiB letters, which is 268,435,456. The qualified database sits about 28% under that ceiling. Larger reference releases are outside the contract by construction (`evaluation.tex` 25–26; `carc/bench/RESULT.md` 45–46).

On the registered benchmark (`carc/bench/RESULT.md` 27–72):

- Median speedups 1.224× (W1) and 1.238× (W2). `T_F` about 21.9 s, `T_U` about 17.6–18.0 s.
- Stock search about 19.1 s. Update searches about 6.3 s. Parsing, identity checks, and the signature diff about 9.8 s.
- `Δ = 10,239`, `N_rec = 16,855`, `Δ+_rec = 27,094` out of 575,748. Replay database 92,582 entries, of which `U = 75,284` are candidate subjects. Discovery database 42,417 entries.
- Cache fill about 24 s, not included in the speedup. The per-update saving is about 4 s. Payback is on the order of six fills if each later release looks like this one. That arithmetic is descriptive, not a registered payback study.
- `W2_heldout` is a frozen name. The result note says both query sets are development data. `evaluation.tex` 18–19 already says both sets had been evaluated repeatedly. Do not describe W2 as held out.
- DIAMOND child memory was not measured: the recorded maxima include memory inherited at fork (`RESULT.md` 82–91).

The search itself is about 3× faster than the full search (19.1 / 6.3). The end-to-end ratio is about 1.23× because the wrapper rereads the whole release in Python and because the replay still contains every historical hit subject, not only the edited entries. High churn is not required for this limit. This release's edited-or-new fraction is small; the hit-subject set is large.

## 8. Workstream status, for the coordinator

| Workstream | Artifact | Independent reading |
|---|---|---|
| Performance | `COMBINED_PERFORMANCE_DESIGN.md`; `carc/perf/P3_RESULT.md` cited there | Grouping and metadata fusion are not a path to 3× on the numbers in that note. Unmeasured for `k>1`. |
| Frontier | `carc/frontier/RESULT.md` | Qualified for set equality. The one complete-wall comparison did not improve. The result file already says leave it opt-in. |
| Layout-faithful replay | `DESIGN.md` §3 and §5 | A proposal. Not a capability. |
| Composition / transfer | `THIRD_PAPER_DIRECTION.md`, `THIRD_PAPER_LITERATURE.md` | Untracked drafts. Not a result. GeStore already updates unmodified pipeline tools by plugin. See the prior-work note. |

## 9. Unsupported wording to keep out of a submission

- Any sentence that the radius was inferred, or that finite exact runs establish (L).
- Any sentence that the default DIAMOND command is guaranteed. The abstract's observation sentence (`abstract.tex` 14–15) is the strongest wording that survives.
- The Mac 1.88× figure, iBLAST described as approximate, and "first exact incremental search."
- Frontier call counts as a speedup.
- Multi-block replay as a method the system has.
- `W2` as a held-out evaluation.
