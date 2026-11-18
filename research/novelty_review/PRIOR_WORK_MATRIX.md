# Prior-work matrix

Date: 2026-11-18. Primary sources were fetched and the sections named below were read. Snippets were not treated as findings. An unsuccessful search is not a novelty proof. Personal literature notes were read first and then checked against the papers; disagreements with those notes or with `novelty_check.md` are marked.

Both commissioned drafts are now in this directory. Agreement with either is not counted as extra evidence. The literature draft's issue-207 objection is not adopted; see `REVIEWER_CHALLENGE.md`. One correction is adopted: do not cite the 2003 mpiBLAST PDF for the database-length pin. The draft read that PDF and did not find the sentence. This review did not re-open it. The earlier memory note already called that PDF thin. Cite iBLAST's characterization of mpiBLAST and NOBLAST for the pin.

## How to read a row

Each proposed Halo piece is scored as:

`(claim, closest predecessor, precise difference, evidence, novelty uncertainty)`.

Uncertainty is about whether a careful reader of the predecessor would already count the piece as done. Low uncertainty means the difference is stable. High uncertainty means a missing section could erase it.

## Piece 1. Byte-identical cross-release replay of an unmodified search binary

- **Claim.** Reuse an earlier DIAMOND run across a reference release that adds, edits, and deletes entries, and print the new full run's ordered output bytes, without modifying the binary.
- **Closest predecessor.** TARE (Terranova and Zhang, arXiv:2611.02182), which already does this for HMMER and Infernal and refuses DIAMOND. For DIAMOND-like tools, iBLAST and GeStore.
- **Precise difference.** TARE stops at the neighbor pad and refuses. Halo filters a halo run and publishes it, under a contract TARE did not have (`--no-ranking`, `-k 0`, one block, `< 256 MiB`). iBLAST merges a search of appended sequences and rescales E-values. GeStore generates an incremental database for an unmodified tool and merges outputs in a plugin.
- **Evidence.**
  - iBLAST: Dash, Rahman, Hines, and Feng, PLoS ONE 16(4):e0249410, 2021. `https://doi.org/10.1371/journal.pone.0249410`. Read: abstract, introduction's contrast with DIAMOND/CaBLAST/mpiBLAST, Methods (temporal and spatial composition, delta database from filename lists, store `2 × max_target_seqs`, merge by corrected E-value), the case-study paragraph on extra hits, and the conclusion. **Trust** for the growth-only method. They report finding every NCBI BLAST hit in the same order and also extra better-scoring hits (1.57% of top hits in one case study) because smaller searches avoid `max_target_seqs` early pruning. That is hit-and-E-value identity plus a deliberate superset, on append-style growth. It is not ordered-byte identity of the stock process, and it is not an edit/delete model.
  - iSeqSearch: Yoo et al., PeerJ 13:e19171, 2025. `https://doi.org/10.7717/peerj.19171`. Read: abstract, introduction, Materials and Methods, and the start of Results (the fetch truncated in the Figure 1 caption). **Provisional.** The method is iBLAST's Spouge correction on m8/m8e output of BLAST, MMseqs2, and DIAMOND, default parameters, Scope Astral split into growth batches. They report Pearson concordance above 0.9 and sometimes more hits. A Kendall τ of 0.48 appears in `research/DESIGN.md` 203–205 and was **not** in the text read here. Do not cite that number until the results section is re-read.
  - GeStore workshop: Pedersen, Willassen, and Bongo, Euro-Par 2013 Workshops (HiBB), LNCS 8374. PDF `https://www.cs.uit.no/hdl/papers/hibb13.pdf`. Read: requirements, file-based design, plugin section, METApipe tools, Table 1 discussion. **Trust** for the mechanism. BLAST plugin corrects E-values at merge. HMMER plugin only generates input files. Pfam plugin marks 100% of updates significant.
  - GeStore journal: Pedersen and Bongo, Future Generation Computer Systems 67 (2017) 481–489. arXiv:1503.07759 read (abstract, §1–3, META-pipe integration, UniProt retrieve experiment). Publisher HTML was not the full article. **Trust** for the architecture. Same plugin split: incremental file contains changed entries; merger fixes aggregate fields; BLAST E-values are the stated example. No neighbor window, no byte-identity claim.
- **Novelty uncertainty.** Medium. The package "unmodified binary + cross-release + ordered bytes + edits and deletes + refuse" is not iBLAST and not GeStore's BLAST plugin. It is TARE's package pointed at the tool TARE refused. The new engineering is the halo filter and the signature, not the package.

## Piece 2. Two-axis halos and filtered context rows

- **Claim.** Put the original file-order neighbors of the candidate records into both the query file and the reference file, run the unmodified binary, and drop rows that exist only to supply context.
- **Closest predecessor.** Ghost zones / halo exchange for stencil computations, and TARE's neighbor pad.
- **Precise difference.** A ghost zone copies a neighbor region so a local stencil matches the global stencil. TARE's pad copies one file-order neighbor so a *check* can see the DIAMOND mismatch and refuse (`tare/pipeline/paper/tare/main.tex` 742–747). Halo copies a declared radius of whole records on both axes and publishes the filtered body. The radius is the fingerprint window TARE already published, applied to the query buffer as well as the reference buffer.
- **Evidence.**
  - Ghost-cell pattern: Kjolstad and Snir, "Ghost Cell Pattern," parallel-pattern note. Read: solution, deep halo, overlap of communication and computation. `https://fredrikbk.com/publications/ghost_cell_pattern.pdf`. **Trust** as a statement of the established pattern, not as a systems result. The pattern is older than the note.
  - Overlapped tiling: Guo, Bikshandi, Fraguela, and Padua, "Writing productive stencil codes with overlapped tiling," CCPE. Fetch returned the abstract and the shadow-region sentence only. **Abstract-level.** Enough to confirm that overlapping a tile by a stencil radius is a known program construct. Not a sequence-search paper.
  - PASTIS: Selvitopi et al., arXiv:2303.01845, SC 2022 proceedings page `https://sc22.supercomputing.org/proceedings/tech_paper/tech_paper_pages/gb101.html`. Read: the DIAMOND comparison bullet in the arXiv text. **Trust** for that contrast. They quote the DIAMOND guide: block size changes results. PASTIS is a different algorithm that is partition-stable. It does not wrap DIAMOND.
  - DIAMOND guide, read 2026-11-18: `-b` "affects the algorithm and results will not be completely identical" across block sizes. `--hamming-dist-boundary-check` was added in 2.1.25 to clip the Hamming filter at sequence boundaries (`https://github.com/bbuchfink/diamond/releases/tag/v2.1.25`). The flag is the tool author's local fix. Pilot 1 shows it changes 40 of 31,377 default rows.
  - Morgulis et al., Bioinformatics 2008, is cited by the outline as the MegaBLAST boundary guard. **Not re-read in this review.** Do not lean on it beyond the outline's citation until the PDF is opened.
  - Shah, Nute, Warnow, and Pop, Bioinformatics 2019, and the Madden, Busby, and Ye reply, are the `max_target_seqs` order-dependence papers. iBLAST cites Shah. **Not re-read here.** Their mechanism is truncation and tie-breaking, which is the class Halo refuses (`-k 0` in the contract), not the fingerprint window.
- **Novelty uncertainty.** Medium for "carry the neighbors"; low for "this is the first time anyone padded a boundary." The specific difference that is still open is publishing the filtered two-axis subset for DIAMOND's fingerprint, including the query file, after TARE had used the reference neighbor only as a refusal oracle. A reviewer who has implemented a stencil will call the construction standard. A reviewer who has read only iBLAST will not.

## Piece 3. `Δ+` and whole-record dependency signatures

- **Claim.** Invalidate a record that did not change if the identity or length of a record overlapping its declared window changed. Raw residues in the window are not enough, because masking reads the whole neighbor.
- **Closest predecessor.** Conservative invalidation in build systems and self-adjusting computation; GeStore's tool-specific significant-field diff.
- **Precise difference.** Make, Bazel, and "Build Systems à la Carte" (Mokhov, Mitchell, and Peyton Jones; Microsoft Research PDF read for the memoization section only) rebuild a target when an input it is declared to read changes. Acar, Blelloch, Blume, Harper, and Tangwongsan, TOPLAS 2009 (`https://doi.org/10.1145/1596527.1596530`) propagate a change by re-executing the affected region of a traced computation. The personal note on that paper is intro-only; this review did not go past the known mechanism, so speedups in that paper are not used. GeStore already refuses to treat every UniProt field as significant and says a naive diff over-invalidates (arXiv:1503.07759, the BLAST field example). Halo's signature is the ordered identities and lengths of records that intersect a window, because a per-record mask can change bytes inside the window without a residue edit there.
- **Evidence.** The DIAMOND-specific fact is in `diagnostics/raw_vs_internal/REPORT.md`: tantan is invoked per record on that record's pointer and length; the fingerprint then reads across the delimiter. The registered diagnostic found changed fingerprint bytes under equal raw contexts (20/214 and 22/214) and no focal output change. Lemma 2 is the soundness argument for the signature under layout (K). Cheney, Ahmed, and Acar on minimal semantic provenance were **not fetched** in this review. `DESIGN.md` 201–202 says §1 was read and that minimal provenance is uncomputable. That citation is not established by this review. The design note already declines to use it as a lower bound.
- **Novelty uncertainty.** Low that "invalidate when a dependency changes" is old. Medium that the masking counterexample, as a fact about this binary, has been published. No incremental-search paper read here analyzes tantan against a raw window. That is a real, narrow difference. It is not a new theory of provenance.

## Piece 4. Declared radii, falsification probes, check-or-refuse

- **Claim.** The radius is an input from source inspection. Finite probes can reject it. They cannot establish it. The run refuses when a declared check fails.
- **Closest predecessor.** TARE's check-or-refuse, and metamorphic / shadow testing as a falsifier rather than a proof.
- **Precise difference.** TARE already refuses when a pad or a sample disagrees. Halo's maintained publisher does not run those pads. It refuses on contract predicates and `τ` (`halo/update.py` 145–159). The intellectual change is the explicit admission that probes cannot certify a radius (`model.tex` 227–236). That admission is good scientific hygiene. It is not a new testing method.
- **Evidence.** Chen, Ho, Liu, and Xie, BMC Bioinformatics 2009, is the outline's metamorphic-testing citation. **Not re-read here.** The personal store already rates it as the bioinformatics metamorphic-testing source. Shadow re-execution (the outline's Mukhopadhyay and Nalla citation) was **not fetched**. Do not cite it as read.
- **Novelty uncertainty.** High if this is offered as a contribution. Low that the project should keep the wording. The honest statement is a limitation, not a result.

## Piece 5. Contract restrictions (`--dbsize`, `--no-ranking`, `-k 0`, one block, algorithm pin)

- **Claim.** Pin or refuse every global or non-local mechanism the source reading found, and state exactness only inside that contract.
- **Closest predecessor.** mpiBLAST's effective database length, iBLAST's discussion of that lineage, TARE's pin, and the DIAMOND guide's own statement that algorithm mode and block size change results.
- **Precise difference.** mpiBLAST and iBLAST pin or recompute database length so E-values refer to the full database. TARE pins the tool's own size flag. Halo adds, from source reading, that `--dbsize` does not pin the algorithm choice, that ranking can stop early, and that block layout is part of the dependency. Those are configuration findings about one version.
- **Evidence.** iBLAST Methods, the paragraph contrasting mpiBLAST/NOBLAST (prior total length) with iBLAST (infer length from the old search plus the append). DIAMOND wiki: algorithm modes "differ slightly in their sensitivity" and block size changes results. Darling, Carey, and Feng on mpiBLAST was not re-opened; the personal note rates the pin as theirs, and iBLAST's characterization was the text read here.
- **Novelty uncertainty.** Low as a systems idea. The useful content is the list of DIAMOND mechanisms that make a subset wrong. That list belongs in a tool paper. It will not survive as a general pinning contribution.

## Piece 6. The conditional proof

- **Claim.** If locality, pinning, determinism, representation, and order hold, filtered halo replay equals the full body.
- **Closest predecessor.** The definition of a local function, plus TARE's conditional exactness proposition.
- **Precise difference.** The non-bookkeeping step is Lemma 2: whole-record signatures, not raw residues, track the masked window under a single-block layout. The rest applies (L) to inputs built to match (L)'s windows.
- **Evidence.** `paper/sections/model.tex` 146–219. `research/DESIGN.md` 24–67, which downgrades the claim to a translation lemma. This review agrees. See `CLAIM_AUDIT.md` §5.
- **Novelty uncertainty.** Low that the conditional statement is not a deep theorem. The lemma is worth a page if the masking fact is the contribution. It is not worth the title.

## Piece 7. Speed

- **Claim.** There is no speed claim that should be in a novelty sentence. The registered end-to-end ratios are 1.224× and 1.238× (`carc/bench/RESULT.md` 41–45). A separate design targets about 3× and reports that grouping cannot get there (`COMBINED_PERFORMANCE_DESIGN.md` 123–133).
- **Closest predecessor.** iBLAST's `(1+δ)/δ` model on growth, GeStore's incremental BLAST timing, TARE's HMMER campaign (about 3.5–4.2× in the predecessor manuscript, on a different tool and audit).
- **Precise difference.** None that is favorable. Halo's search portion is about 3× on this database (19.1 s versus 6.3 s) and the wrapper gives the gain back.
- **Evidence.** `carc/bench/RESULT.md` 55–72. The benchmark protocol says the page cache was not purged (`carc/bench/PROTOCOL.md` 34–35). iBLAST reports about 3–5× in the figures discussed in the sections read, for growth fractions where the formula is large. Those numbers are a different equivalence relation and a different cost model. They are not a baseline Halo has beaten. TARE's own iSeqSearch measurement, in the predecessor manuscript at lines 165–167, found 407 of 31,377 shared DIAMOND rows byte-identical and 133 hits to deleted sequences. That is TARE's comparison, not a Halo result. Halo's Q5 is still a todo.
- **Novelty uncertainty.** Not applicable. Speed is not a contribution on the present evidence. A larger ratio would still not be novelty by itself.

## Piece 8. Frontier selection, grouping, multi-block replay, pipeline transfer

These are proposed or qualified only as engineering. They are not paper claims today.

- Frontier skip of signatures on the interior of an unchanged run: self-adjusting computation and any incremental diff already skip unchanged regions. Qualification showed equal sets and a slower complete wall on one shared-node run (`carc/frontier/RESULT.md` 86–99). Uncertainty that this is new: low. It is not new.
- Grouping: TARE's `plan_batches` already batches by rarest candidate. Halo would reuse the sort key and drop the pair-scan cost model because halos dominate (`GROUPING_DESIGN.md` 9–27). Unmeasured. Not a contribution.
- Multi-block replay with filler records and a different `-b`: no predecessor read here does this for DIAMOND. `DESIGN.md` 209–210 marks overlapped tiling and ghost cells as abstract-only in that note; this review read the ghost-cell pattern and the PASTIS contrast. The construction is still a proposal, and it changes the command. Uncertainty: high, because it has not been run, not because the literature search was empty.
- A third tool or a pipeline of stages: GeStore's plugin framework and the FGCS paper's META-pipe integration already put incremental updates under workflow managers. `THIRD_PAPER_LITERATURE.md` (untracked, first-pass, abstract-heavy in places) reaches the same caution for GeStore. ReComp / Missier is cited there; this review did not re-fetch Cała and Missier 2018. Label that citation as the draft's, not as re-read.

## Incremental execution of unmodified programs

INCR: Xie, Lamprou, Xia, and Vasilakis, OSDI 2026, pp. 683–699. `https://www.usenix.org/system/files/osdi26-xie-yizheng.pdf`. Read: abstract, the problem and probe design in the introduction, the effect classes, dependency tracking (§4 opening), and memoization (§5 opening). **Trust.** Grain is the shell command. A changed input file of a command reruns that command. INCR does not split records inside one DIAMOND invocation. Personal note `papers/2026-incr.md` matches this reading. Halo is not INCR, and INCR does not already solve Halo.

Command caches (ProcessCache, Riker, ccache) miss when the reference file changes. They were not re-read in this session; the personal store already rates them as whole-command memoization. That rating is consistent with INCR's coarser sibling and is not a new finding. Do not describe Halo as the first system to rerun an unmodified binary on a subset.

## Established knowledge Halo must not reinvent

- Database-length pinning or E-value rescaling for a search that sees only part of a database. The pin wording used here is iBLAST's account of mpiBLAST and NOBLAST, plus TARE and GeStore's BLAST merger. The 2003 mpiBLAST PDF is not the citation for that sentence.
- Append-growth incremental search with hit and E-value agreement, including extra hits (iBLAST). The same merge on DIAMOND, under a concordance metric (iSeqSearch).
- Plugin-generated incremental inputs and merged outputs for unmodified genomics tools (GeStore 2014 and 2017).
- Command-grain incremental execution and memoization (INCR and the cache systems).
- Change propagation and conservative invalidation (self-adjusting computation; build systems).
- Carrying a neighbor region whose width is the stencil radius (ghost zones, overlapped tiling).
- DIAMOND's block-size and algorithm sensitivity (the DIAMOND guide; PASTIS quotes the guide).
- The reference-side fingerprint window and the decision to refuse DIAMOND (TARE).
- Order-dependent top-target truncation (Shah et al., as used by iBLAST; not re-read here).

## Differences that survive

1. The registered falsification of raw-window equality under DIAMOND's per-record tantan mask, and the signature that tracks whole-record identity instead. No paper read here does that analysis.
2. Publishing a filtered two-axis neighbor subset as DIAMOND's output, where TARE used the reference neighbor only to refuse. The query-side output effect is measured, and it is the same window on the other input.
3. An explicit contract that turns ranking, algorithm selection, and multi-block layout into refusals, with byte-level agreement inside that contract on the registered Swiss-Prot workloads.

None of the three is a general incremental-computation result. (1) is a tool fact with a short proof under layout assumptions. (2) is an engineering inversion of TARE's refusal. (3) is the scope fence the fact requires.

## Disagreement with `novelty_check.md`

That note (2026-11-16) says its judgments are from titles, snippets, and abstracts, then a Scholar Labs pass. It rates direction 1 as low novelty risk because nothing found makes an order-coupled tool exactly replayable across releases (`novelty_check.md` 7–16, 20–40).

This review disagrees with the risk rating, not with the citation list. The missing systems are not another DIAMOND incremental paper. They are ghost zones, conservative invalidation, and GeStore's unmodified-tool update. Those do not implement Halo's filter. They do make "include the neighbors and invalidate dependencies" a standard move. The Labs correction that iBLAST claims identity with NCBI BLAST on growth is right, and this review's reading is stronger: iBLAST also claims extra hits and a growth-only delta built from database filenames. `novelty_check.md` 91–96 already narrows the claim. The further narrowing is the masking signature and the admission that the theorem assumes locality.

`novelty_check.md` 64–70 is right that the FGCS 2017 GeStore paper must be cited. This review read the arXiv version of that paper. It is the same system at production scale, not a different algorithm.

## Unresolved literature questions

- iSeqSearch results section beyond the truncated Figure 1 caption: the Kendall number, the DIAMOND hit overlap, and whether any experiment edits or deletes records rather than appending batches.
- Shah 2019 and Madden 2019 were not opened in this session. They matter for the refusal map, not for the fingerprint.
- Morgulis et al. 2008 (MegaBLAST boundary guard) was not opened.
- Cheney, Ahmed, and Acar, MSCS 2011, was not opened. Do not cite an uncomputability theorem from `DESIGN.md`.
- The ReComp / Cała and Missier papers cited in the untracked third-paper note were not re-fetched.
- Caruca, Semisolates/Try, SaSh, and PaSh/KumQuat were not re-read. The personal store and `novelty_check.md` treat them as opaque-command or shell-parallelism systems. Until those PDFs are opened again, a general "opaque tools" Halo claim is not cleared. The recommended paper does not make that claim.
- Whether any DIAMOND issue or paper states the cross-entry fingerprint in print, beyond the boundary-check flag and TARE. The flag's changelog line does not state the 16/32 window. TARE remains the published source of that width among the documents read here.
