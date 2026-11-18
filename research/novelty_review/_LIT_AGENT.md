# Independent literature review of Halo

Reviewer stance: this note does not defend Halo. It records what the opened sources actually say, where they overlap the seven proposed pieces, and which claims fail or stay open. Local literature-memory notes and `novelty_check.md` were read first and then not treated as evidence. A failed keyword search is not a novelty proof. Where a PDF or HTML page could not be opened, the entry says UNAVAILABLE.

Date of this reading: 2026-11-18.

Halo, as specified for this review, proposes seven pieces: (1) byte-identical cross-release replay of an unmodified binary whose per-record output depends on neighboring records; (2) two-axis halos, with context-only rows filtered out; (3) neighbor-aware invalidation whose signature is whole-record identity and length over a declared window; (4) declared radii checked by falsification probes; (5) a restricted DIAMOND contract (`--dbsize`, `--no-ranking`, unlimited targets, single block, algorithm pin); (6) a conditional proof that filtered halo replay equals the full output when locality, pinning, determinism, representation, and order hold; (7) an observed 1.22–1.24× versus a full Swiss-Prot rerun, with a separate unshown target of at least 3×.

## What TARE already published

Terranova and Zhang, “Pin and Replay, or Refuse: Conditional Exactness and Probabilistic Validation Across Reference Releases,” arXiv:2611.02182, HTML v1 opened at https://arxiv.org/html/2611.02182v1. Sections read: abstract, the coupling taxonomy and Proposition 1 statement, the batching paragraph, and the DIAMOND failure narrative (the text around Figure 7). Experiments and the proof appendix were not re-derived.

TARE already states all of the following. Do not count them as Halo novelty.

- Release diff, candidate selection, and batched replay. Proteins are batched against their own candidates and stitched in record order. The planner searches a family of plans (proteins sorted by candidate rarity, then equal contiguous chunks) under an explicit cost model. The paper says that family is not a global partition optimizer.
- Global pinning, so the unmodified program prints the numbers a full run would print. HMMER `-Z` is the worked example. DIAMOND `--dbsize` was declared as a pin in the failed DIAMOND trial.
- Neighbor pads, used to detect coupling and refuse (R5), plus random pads and a sampled audit (R6). Refusal dumps a full stock body when the tool still runs.
- C2 is defined as neighbor or order dependence and is a refuse class. The DIAMOND root cause is published there: DIAMOND 2.2.5, `src/search/hamming/finger_print.h`, a window of 16 bytes before and 32 after a seed, not stopped at the entry boundary. Six lost lines were each restored by one file-order neighbor. Random pads missed that neighbor.
- BLAST+ was refused at contract inference, not replayed.
- On one iSeqSearch configuration, TARE reports that 1.3% of shared rows were byte-identical and that iSeqSearch reported 133 hits to sequences the new release had deleted. That is TARE’s measurement, not a number remeasured here.
- Proposition 1 is conditional exactness of a merge under stated assumptions. The probes test those assumptions. They do not prove them on the full input. C2–C4 are excluded.

The Halo delta that is even a candidate, after removing that list, is narrow: take the C2 case TARE refuses and try to replay it by carrying a bounded file-order neighborhood, then drop context-only rows, under a tighter command contract. Everything else in the seven pieces is a restatement, a restriction, or an unshown speedup.

## Primary-source records

### iBLAST

Sajal Dash, Sarthok Rasique Rahman, Heather M. Hines, Wu-chun Feng. “iBLAST: Incremental BLAST of new sequences via automated e-value correction.” PLoS ONE 16(4): e0249410, 2021. https://doi.org/10.1371/journal.pone.0249410 and https://pmc.ncbi.nlm.nih.gov/articles/PMC8062096/. Sections read: abstract, introduction, “Core concepts,” both statistics subsections, the comparison with mpiBLAST and NOBLAST, the incremental e-value correction and merge subsections, case-study fidelity text including Table 2, “iBLAST finds better scoring hits that are missed by NCBI BLAST,” and the discussion. The supplementary algorithms were not opened.

Quality: trust for the change model and for what “identical” means in this paper. PLoS ONE is not a methods venue of record for systems, but the main text is explicit, the fidelity tables are in the paper, and the extra-hit caveat is stated by the authors.

Change model. Temporal update is addition: search only the newly arrived sequences, rescale or recompute e-values with the summed database length, and merge with the saved result. Spatial update merges searches of separate databases after correcting e-values to the combined length. The main text uses `D_{t+δt} = D_t + D_δt`. No deletion operator and no in-place edit operator appear in the sections read.

What “identical” means. The abstract says results “identical to NCBI BLAST.” The body narrows that. Case study I reports 100% e-value match and 100% hit match, and the same hits in the same order, for blastn (Karlin–Altschul) and blastp (Spouge). The merge section and the discussion also say iBLAST reports better-scoring hits that NCBI BLAST misses. In case study II they quantify 1.57% (13,171 of 837,942 top hits). They store and report `2 × max_target_seqs` so that NCBI’s lower-scoring hits are not dropped when iBLAST has extras. Identity is therefore not symmetric, not a byte comparison of output files, and not a claim about edits or deletions. The discussion attributes the extras to NCBI’s `max_target_seqs` heuristic, citing the same public discussion later answered by Madden, Busby, and Ye.

Overlap with Halo. iBLAST reruns a search on the append and repairs numbers after the fact. It does not rerun an unmodified binary on a neighborhood of old records, and it does not claim byte-identical output. It is the closest incremental-search predecessor and it does not occupy piece 1.

### iSeqSearch

Hyunwoo Yoo, Mohammadsaleh Refahi, Robi Polikar, Bahrad A. Sokhansanj, James R. Brown, Gail L. Rosen. “iSeqSearch: incremental protein search for iBlast/iMMSeqs2/iDiamond.” PeerJ 13:e19171, 28 April 2025. https://doi.org/10.7717/peerj.19171 and https://peerj.com/articles/19171/. Code: https://github.com/EESI/Incremental-Protein-Search. Sections read: abstract, the methods paragraphs that state the two-step procedure and the m8/m8e merge, and the results paragraphs on Pearson, Kendall tau, hit counts, and the Venn summary. The supplementary Venn diagrams and the PDF were not opened. Review history was seen only as a search snippet.

Quality: provisional. Peer-reviewed, but the equivalence claim is correlation on overlapping hits plus a superset of hits, the benchmark is a random partition of one SCOPe Astral set rather than a release with edits and deletions, and the extracted page text disagrees with itself on Kendall tau (body text: iDiamond vs Diamond 0.48 and iBlastp vs Blastp 0.57; figure-caption text: 0.85 and 0.93). That contradiction was not resolved against the PDF. A reviewer on the PeerJ history asked for datasets beyond Astral and for a clearer account of the method. Do not treat the concordance numbers as a stable result.

Method, as printed. Step 1 is an initial search with BLAST, MMseqs2, or DIAMOND at default parameters. Step 2 merges new results with Spouge scaling taken from iBLAST. The m8e format stores the database length so the merge can rescale e-values. The experiment splits Astral into ten batches and grows the database by appending batches. The text says the point is integration of new sequences without a full rescan. No edit or delete model is stated in the sections read. The authors explicitly set aside MMseqs2’s incremental clustering and say they are doing incremental search.

Results, as printed. Pearson correlation of e-values on overlapping hits is 0.97 for iBlastp vs blastp and 1.0 for iMMseqs2 vs MMseqs2 and for iDiamond vs DIAMOND. Kendall tau is the inconsistent pair above. Without a hit limit, DIAMOND averaged 435.78 hits per query against 120.38 for iDiamond under default parameters; iBlastp averaged 725.93 against blastp at 253.58 with no limit. The Venn summary says more than 90% of non-incremental hits are included in the incremental hits. iDiamond is described as about 19× faster than DIAMOND without a hit limit. “Nearly identical” in this paper is not byte identity. TARE’s 1.3% shared-line byte identity, on a different configuration, is the relevant contrast, and it is TARE’s number.

Overlap with Halo. iDiamond is a rescale-and-merge of DIAMOND m8 output on a growth partition. It does not preserve neighbor bytes, does not filter a halo, and does not claim equality of ordered output bytes.

### GeStore workshop paper

Edvard Pedersen, Nils Peder Willassen, Lars Ailo Bongo. “Transparent Incremental Updates for Genomics Data Analysis Pipelines.” Euro-Par 2013 Workshops (HiBB). PDF opened: https://www.cs.uit.no/hdl/papers/hibb13.pdf. LNCS page numbers were not present in the text extraction, so they are not repeated here. Sections read: abstract, plugin-framework description, the METApipe tool list, the update-relationship paragraph, and the overhead paragraph. Not every related-work citation was followed.

Quality: trust for the plugin mechanism. Workshop venue, but the BLAST and HMMER plugin behavior is stated in operational language, and the Pfam result is a measured 100% significant-update rate under their naive plugin.

What the plugins do. An administrator writes a parser, an incremental input generator, and an output merger. The file generator selects fields to write. The merger may apply “minor fixes” to output fields. For METApipe, the BLAST plugin corrects incremental e-values at merge. The HMMER plugin only generates input files. The Pfam plugin marks all updates significant (100%), which the authors call naive and which makes the HMMER incremental database expensive to build (2,800 s in their run, against 800 s for a full HMMER database generation). There is no refuse gate. Correctness is the plugin author’s responsibility. The generated BLAST input is the changed or significant entries, not a neighborhood carried so that a byte window matches.

Overlap with Halo. This is the closest system that reruns unmodified genomics tools on a generated subset after a meta-database update. It does not do byte-identical reprint, neighbor halos, or check-or-refuse. Calling GeStore “just rescaling” is wrong for HMMER: the workshop text says the HMMER plugin does not merge or rescale; it only builds the input file.

### GeStore journal version

Edvard Pedersen and Lars Ailo Bongo. “Large-scale biological meta-database management.” Future Generation Computer Systems 67 (February 2017): 481–489. https://doi.org/10.1016/j.future.2016.02.010. Preprint opened in excerpts: https://arxiv.org/abs/1503.07759 (arXiv:1503.07759). ScienceDirect returned highlights and section openings, not the PDF. Full journal PDF: UNAVAILABLE from this session.

Quality: provisional for any sentence that appears only in the journal typesetting. Trust that the paper exists and that the preprint’s GeStore design matches the highlights: versioned meta-databases, MapReduce generation of a version or an increment, plugins, no modification of the analysis tools. Willassen is an author of the workshop paper and is not listed on the journal byline in the sources opened.

What was readable. The preprint’s plugin section still requires a parser, a file generator, and an output merger. The META-pipe excerpt lists MetaGeneAnnotator, an exporter, a file scheduler, and BLASTP, and says the BLAST plugin corrects incremental e-values at merge. The HMMER sentence from the workshop paper (“only generates input files”; Pfam marks every update significant) was not repeated in the preprint excerpts that were returned. Do not move that HMMER fact onto the 2017 paper until the journal PDF or a fuller preprint is read. The design goal that is confirmed in both is incremental input generation for unmodified tools, plus a hand-written merge fix for BLAST e-values.

Overlap with Halo. Same as the workshop paper for the BLAST path. The 2017 paper is a scale and systems extension (HBase, HDFS, workflow integration), not a neighbor-aware search replay.

### mpiBLAST, and what “the pin” actually says

Aaron Darling, Lucas Carey, Wu-chun Feng. “The Design, Implementation, and Evaluation of mpiBLAST.” PDF opened: https://people.cs.vt.edu/~feng/pubs/papers/darling-cwce2002-mpiblast.pdf. Sections read: introduction, algorithm, segmentation and scheduling, merge-by-score, and the future-work paragraph. Venue line inside the PDF was a cluster conference paper; this review does not add a page range that the extraction did not show.

Quality: trust as a description of database segmentation and score merge. The 2003 text does not contain a sentence that passes the full database length into BLAST’s statistics. A future-work paragraph says database updates could be added by refreshing changed fragments. That is not an implementation.

The pin sentence that is actually in print is in other papers:

- iBLAST, section “Existing e-value correction software,” states that mpiBLAST and NOBLAST pass the actual database length to each parallel job when that length is known in advance, and that they are not aimed at a database that keeps changing. NOBLAST itself was not opened. iBLAST says NOBLAST does not handle Spouge statistics.
- Karim Youssef and Wu-chun Feng, “SparkLeBLAST: Scalable Parallelization of BLAST Sequence Alignment Using Spark,” CCGrid 2020. PDF: https://synergy.cs.vt.edu/pubs/papers/youssef-sparkleblast-ccgrid2020.pdf. Sections read: abstract, introduction, and the “Correctness of Search Results” subsection. They state that NCBI BLAST computes lengths on the fly, so a segmented database yields wrong e-values, and that BLAST accepts the effective database length as an argument. Their segments are not described as overlapping. Quality: trust for that pin mechanism. The speedup claims were not rechecked.

ScalaBLAST: Christopher Oehmen and Jarek Nieplocha, IEEE TPDS, DOI 10.1109/tpds.2006.112. Only the abstract snippet was returned. The abstract talks about distributing the database, task scheduling, and prefetching. It does not mention e-values. Full text: UNAVAILABLE. Do not cite ScalaBLAST for e-value identity.

Overlap with Halo piece 5. Database-length pinning for a segmented search of one release is prior art, stated clearly by SparkLeBLAST and attributed to mpiBLAST by iBLAST. Cross-release candidate replay is not in the 2003 mpiBLAST paper.

### PASTIS

Oguz Selvitopi, Saliya Ekanayake, Giulia Guidi, Muaaz G. Awan, Georgios A. Pavlopoulos, Ariful Azad, Nikos Kyrpides, Leonid Oliker, Katherine Yelick, Aydın Buluç. “Extreme-scale many-against-many protein similarity search.” SC 2022. arXiv:2303.01845, https://arxiv.org/abs/2303.01845. Proceedings DOI as listed on the arXiv page: 10.5555/3571885.3571887. Sections read: abstract and the comparison paragraphs that quote DIAMOND and describe work packages. The GPU algorithm, the Summit tables, and the limitations were not read in full. The arXiv abstract spells the tool “PASITS” once; the proceedings title and https://github.com/PASSIONLab/PASTIS use PASTIS.

Quality: trust for the one claim this review uses. SC 2022, and the DIAMOND sentence is a quotation of DIAMOND’s own guide, not a PASTIS invention.

What it says. Existing tools set parameters per replica or chunk, so sensitivity changes with parallelism. The DIAMOND guide is quoted: the block-size parameter “affects the algorithm and results will not be completely identical for different values of the block size.” PASTIS “give[s] identical results irrespective of the amount of parallelism utilized and the blocking size chosen” by using its own sparse-matrix search, not by wrapping DIAMOND. DIAMOND’s distributed mode is described as query chunks crossed with reference chunks. No seed window, no entry-boundary read, and no cross-release reuse appear in the sections read.

Overlap with Halo. PASTIS is the citable demonstration that block sensitivity was already public, and that one response is to build a search that is partition-stable. Halo’s response, if it works, is the opposite engineering choice: keep the unmodified binary and restrict the run until the sensitivity change cannot fire. Those are competing designs. PASTIS does not implement Halo.

### Shah 2019 and Madden, Busby, Ye 2019

Nidhi Shah, Michael G. Nute, Tandy Warnow, Mihai Pop. “Misunderstood parameter of NCBI BLAST impacts the correctness of bioinformatics workflows.” Bioinformatics 35(9): 1613–1614, 2019. https://doi.org/10.1093/bioinformatics/bty833. The Oxford text of the letter was read. It is a letter, not an experiment with counts.

Thomas L. Madden, Ben Busby, Jian Ye. “Reply to the paper: Misunderstood parameters of NCBI BLAST impacts the correctness of bioinformatics workflows.” PMC: https://pmc.ncbi.nlm.nih.gov/articles/PMC6662297/. The reply text on that page was read in full. Page numbers are not repeated because they were not on the PMC rendering used.

Quality: trust as primary statements by the authors. Weak as experimental evidence. Shah gives no systematic count. Madden’s reply is a correction, and it is the one to cite for mechanism.

Shah claims that `-max_target_seqs N` returns the first N hits above the e-value threshold rather than the best N, that output depends on database order, and that different database versions can change the reported hit even when the best hit is unchanged. Madden says BLAST does process every sequence in the search set and returns the most significant matches by expect value and score. Database order is the tie-break when score and expect value are equal, and Madden says that tie-break is intentional. The behavior in the example Shah later supplied was a bug from an overly aggressive 2012 optimization in BLASTN and MegaBLAST, fixed in BLAST+ 2.8.1. Composition-based statistics, for protein search, are applied as a final step to “a limited number of sequences,” because the step is expensive; BLAST raises an internal expect cutoff to compensate. The reply does not say how that limited set is chosen.

Overlap with Halo. Order is a real cross-entry coupling for tied hits. A replay that drops or reorders equal-score rows, including context rows that participated in a tie, can change which tied hit is emitted. Composition-based statistics on a rank-limited subject set are a second coupling: a candidate subset can change which subjects are rescored even if `--dbsize` or `-dbsize` is pinned. Neither paper discusses halos. Both are reasons a pinned subset can still disagree with the full run. BLAST+ 2.14.1, the version named in TARE, is after the 2.8.1 fix, so the 2012 bug is not the live issue. The tie-break and the limited CBS step remain.

### Morgulis et al. 2008

Aleksandr Morgulis, George Coulouris, Yan Raytselis, Thomas L. Madden, Richa Agarwala, Alejandro A. Schäffer. “Database indexing for production MegaBLAST searches.” Bioinformatics 24(16): 1757–1764, 2008. https://doi.org/10.1093/bioinformatics/btn322 and https://pmc.ncbi.nlm.nih.gov/articles/PMC2696921/. Sections read: abstract, the index layout, the seed-eligible interval rules, and the special-prefix paragraph. Performance tables were not rechecked.

Quality: trust. The boundary rule is stated as an invariant of the index.

What it does. Long sequences are split into overlapping chunks (default 5 Mb, 100 bp overlap). Sequences are concatenated and padded to a byte boundary; the index stores true lengths so padding is not searched as sequence. A k-mer is indexed only if it lies inside a seed-eligible interval. “Special prefixes are used in the offset lists by the seed search algorithm to ensure that reported seeds never cross the boundary of a seed-eligible interval.”

Overlap with Halo. This is the design contrast, not a predecessor of carrying neighbors into an unguarded window. MegaBLAST overlaps chunks so that a match near a cut is not lost, and it also refuses to let a seed cross the interval. DIAMOND’s default fingerprint load, below, does not contain that guard. Halo proposes to reproduce the unguarded read by supplying the neighbor bytes. Morgulis shows that “overlap the chunks” was already the production fix for a different cutter, paired with an explicit boundary stop.

### DIAMOND papers, docs, source, and issues

Benjamin Buchfink, Chao Xie, Daniel H. Huson. “Fast and sensitive protein alignment using DIAMOND.” Nature Methods 12: 59–60, 2015. https://www.nature.com/articles/nmeth.3176. Abstract only. Methods: UNAVAILABLE.

Benjamin Buchfink, Klaus Reuter, Hajk-Georg Drost. “Sensitive protein alignments at tree-of-life scale using DIAMOND.” Nature Methods, 7 April 2021. https://www.nature.com/articles/s41592-021-01101-x. Sections read: abstract, introduction, double indexing, the hamming-distance stage, leftmost-seed filter, and the start of the ranking paragraph. Extended data and the distributed-scaling figure caption were skimmed. The limitations section was not a separate, detailed caveat list in the text that was returned.

Quality: trust for the algorithm description that was read. Nature Methods, open, and the 48-letter window is in the methods, not only in a code comment.

Published algorithm, relevant parts.

- Double indexing builds seed-location tables for the query and the reference, then hash-joins them. Shapes depend on sensitivity mode.
- “A hamming distance computation between a query sequence and a subject sequence is performed at all seed hit locations in a 48-letter window encompassing the hit.” The same subsection says the 48-letter windows are loaded “at the query and subject locations.” That is two-sided in the paper. It does not say the window crosses sequence boundaries, and it does not give the 16-before / 32-after split.
- The leftmost-seed filter drops a hit if an earlier shape or a seed to the left already explains it. That filter looks along the local ungapped alignment, which is another read of local context.
- Ranking sorts targets by ungapped extension score and limits which targets receive a gapped extension, using the reporting limit. The paper compares this with MMseqs2’s `--max-seqs` cutoff.

Documentation and issues opened.

- Command-line wiki, https://github.com/bbuchfink/diamond/wiki/3.-Command-line-options. `--block-size` / `-b`: “this parameter affects the algorithm and results will not be completely identical for different values of the block size.” `--max-target-seqs` / `-k` defaults to 25, and “this parameter does not only affect the reporting, but also the algorithm” because it feeds heuristics that drop hits before gapped extension. `-k0` reports every target for which an alignment was found. Sensitivity modes are not guaranteed identical to each other.
- Advanced options, https://github.com/bbuchfink/diamond/wiki/Advanced-options. `--dbsize` sets the effective database size in letters. `--no-ranking` disables the ranking heuristic that drops hits before gapped extension; supported since v2.0.3. With ranking on, extensions are computed in chunks (`--ext-chunk-size`) until a chunk yields nothing worth reporting.
- FAQ, https://github.com/bbuchfink/diamond/wiki/4.-Support-&-FAQ. Same version, same input, same parameters: identical results regardless of hardware, OS, compiler, or thread count. Beyond that, “no guarantees.” Seeds that occur too often are ignored; `--freq-sd` adjusts that. The FAQ lists this as a reason a hit can be missing.
- Issue 207, https://github.com/bbuchfink/diamond/issues/207. Benjamin Buchfink, 22 April 2018: different `--block-size` and `--index-chunks` changing the number of aligned queries is “quite normal” because “the aligner ignores some very frequent seeds which can be different depending on the block size.”
- ChangeLog at tag-era section `[2.1.25]`, https://github.com/bbuchfink/diamond/blob/master/src/ChangeLog. Adds `--hamming-dist-boundary-check` “to clip the hamming distance filter against sequence boundaries.” The same changelog records later fixes in which `--dbsize` and `--max-target-seqs` were at times simply broken. A release date for 2.1.25 was not copied.

Source opened. https://raw.githubusercontent.com/bbuchfink/diamond/v2.2.5/src/search/hamming/finger_print.h at the v2.2.5 tag. `FingerPrint::load` copies 48 letters starting 16 before the seed pointer (`q - 16` through `q + 32` on the scalar and SIMD paths that were read). Under `SEQ_MASK` it applies `LETTER_MASK` to those loaded bytes. This header does not test a sequence boundary. Call sites were not traced, so this review does not claim that every load is within 16 letters of an entry edge. The header is consistent with TARE’s published reading. The clip implementation behind `--hamming-dist-boundary-check` was not opened, so the clip radius is unknown here.

Overlap with Halo. The 48-letter, two-sequence window is published in Buchfink, Reuter, and Drost 2021. The 16/32 split and the cross-entry read are in the v2.2.5 header and were already published as TARE’s reason for refusal. The authors added an option, before 2.2.5, whose changelog text is to stop the filter at sequence boundaries. Reproducing the unclipped default by feeding neighbor bytes is a workaround for a behavior DIAMOND already exposes a switch for. It is not evidence that the behavior was unknown.

The frequency sentence in issue 207 is the strongest overlap that cuts against Halo. A halo subset is a different multiset of seeds than the full database, even when every retained record’s 48-letter window is byte-identical. Frequent-seed suppression is a block-global decision. Neighbor bytes do not fix it. `--no-ranking`, `-k0`, and a single block remove some other heuristics. They do not, on the documents read, freeze seed frequencies to the full database’s frequencies.

### Incremental execution of unmodified programs

Grain is the point. None of these split one scientific binary into records.

- Yizheng Xie, Evangelos Lamprou, Jerry Xia, Nikos Vasilakis. “Incr: Faster Re-execution via Bolt-on Incrementalization.” OSDI 2026. https://www.usenix.org/system/files/osdi26-xie-yizheng.pdf. Sections read: the USENIX abstract and the dependency, OverlayFS, and annotation passages in the PDF extract. Not the full evaluation tables. Quality: trust for grain. Default unit is the command. Optional finer grain uses crowdsourced PaSh/POSH annotations that a command is stateless on stdin; chunks are content-defined and memoized separately. That is stable chunking of a stateless stream, not a halo around a boundary read. A new reference file is a changed input of the command.
- Evangelos Lamprou, Tianyu (Ezri) Zhu, and coauthors as listed on the USENIX page. “Controlling Opaque-Component Effects with Semisolates and Try.” OSDI 2026. https://www.usenix.org/conference/osdi26/presentation/lamprou. Abstract only. Quality: trust for scope, because the abstract is the authors’ at OSDI; the mechanism was not read. `try` captures and optionally applies effects of an opaque command. Not record replay.
- Evangelos Lamprou, Seong-Heon Jung, Mayank Keoliya, Lukas Lazarek, Konstantinos Kallas, Michael Greenberg, Nikos Vasilakis. “Caruca: Effective and Efficient Specification Mining for Opaque Software Components.” arXiv:2510.14279, 16 October 2025. https://arxiv.org/abs/2510.14279. Abstract only. Quality: provisional preprint. Mines syntax and filesystem pre/postconditions, including parallelizability, from docs plus concrete runs. Not a reference-record dependence, and not a halo.
- Lukas Lazarek, Evangelos Lamprou, and coauthors as listed on the ACM page. “Ahead-of-Time Analysis of Shell Program Effects” (SaSh). SOSP 2026, pp. 932–954. https://dl.acm.org/doi/10.1145/3830418.3843861. Abstract only. Static optimistic symbolic execution of shell effects. Not search replay. Quality: trust for scope of the abstract; body UNAVAILABLE.
- Jiasi Shen, Martin Rinard, Nikos Vasilakis. “Automatic synthesis of parallel Unix commands and pipelines with KumQuat.” PPoPP 2022 poster. DOI 10.1145/3503221.3508400. Poster PDF read: https://shenjiasi.com/assets/ppopp22-kumquat.pdf. Quality: provisional. It is a two-page poster. Black-box Unix commands are split into disjoint stream pieces; a synthesized combiner merges outputs. Disjoint splits are the opposite of a halo. The benchmark set is Unix scripts, not aligners.
- Charlie Curtsinger and Daniel W. Barowy. “Riker: Always-Correct and Fast Incremental Builds from Simple Specifications.” USENIX ATC 2022, pp. 885–898. https://www.usenix.org/conference/atc22/presentation/curtsinger. Abstract read, not the POSIX model in full. Quality: trust for the claim in the abstract. Riker discovers incremental build steps and checks dependencies so outputs stay correct. Grain is the build step. One command over one new file reruns. “Always-correct” is conditional on the filesystem model seeing the dependency.
- ccache manual, https://ccache.dev/manual/latest.html. Description and run-mode sections read. The full hash-input list was not. Quality: trust for grain. ccache stores a compilation and replays it when that compilation is repeated, and it is designed to match the compiler’s output. The unit is the compiler invocation, not a record inside it.
- Kelly Shiptoski, ProcessCache, University of Pennsylvania thesis. The repository page timed out. Full text: UNAVAILABLE this session. The local literature note was not used as evidence.
- sccache, Make, and Bazel action caching were not re-opened. No section citations. Riker’s abstract already treats make-style incremental builds as the baseline it matches without hand-written dependencies. Do not add a Bazel claim from memory.

Overlap with Halo. Command-grain memoization misses when the database file changes. That is why a record-grain wrapper is not the same system as INCR or ccache. It is also why “unmodified binary plus a cache” is not a new idea. The unoccupied part, if it stays unoccupied after a fuller search, is record grain inside one aligner invocation when the record’s bytes are not a sufficient input.

### Dependence, provenance, and view maintenance

- Umut A. Acar, Guy E. Blelloch, Matthias Blume, Robert Harper, Kanat Tangwongsan. “An experimental analysis of self-adjusting computation.” ACM TOPLAS, 2009. DOI 10.1145/1596527.1596530. The ACM abstract was read. Experiments were not. Quality: trust for the mechanism as stated by the authors in that abstract; do not use their speedups from this review. Dynamic dependence graphs record data and control dependences. Change propagation re-executes the affected region. Memoized traces reuse the unaffected region. The result is from-scratch semantics. Halo’s signature does not build a DDG, does not memoize a trace, and does not discover dependences by running the program. It is not an instance of self-adjusting computation. It is a static over-approximation of one declared window.
- “Adapton: composable, demand-driven incremental computation.” ACM SIGPLAN Notices 49(6), DOI 10.1145/2666356.2594324, plus the mechanism paragraph on https://adapton.org/. Abstract and the project-page paragraph were read. Author names were not on those excerpts and are not filled in. Quality: provisional relative to Halo, because only the abstract was read. Adapton repairs a named demanded graph and recomputes thunks that read a changed cell. Same conclusion as Acar: Halo does not do this. Demand-driven reuse is relevant only as a contrast. Halo recomputes every record whose static signature changed, whether or not anyone asked for that row.
- Paolo Missier, Jacek Cala, Eldarina Wijaya. “The data, they are a-changin’.” TaPP 2016. PDF: https://www.usenix.org/system/files/conference/tapp16/tapp16-paper-missier.pdf. Abstract and introduction read. Quality: trust for the problem statement; the genomics case study was not read. Provenance selects which past results to refresh when an external resource changes. They cite Panda (Ikeda et al. 2011) for white-box database operators and say their own setting allows coarse provenance and partially observable programs. Panda itself was not opened. Overlap: invalidate derived results whose inputs changed. Grain in the introduction is a past pipeline run, not a sequence-window signature.
- In-memory incremental maintenance of provenance sketches (IMP), arXiv:2505.20683, with an EDBT 2026 PDF at https://www.openproceedings.org/2026/conf/edbt/paper-18.pdf. Abstract read. Quality: provisional for Halo, and the paper is about sketch maintenance, not search replay. It is cited only as a recent statement of incremental view maintenance: a delta to the database is pushed through maintenance rules to refresh a derived structure. Halo does not maintain an algebraic view. It chooses records to re-execute.
- The classical IVM surveys were not re-opened. No Gupta or Blakeley page citations.

Is Halo’s signature an instance of these? It is an instance of conservative invalidation: if a declared dependence key changes, redo the work. Build systems, Riker, ccache, and TARE’s own cache namespace (hash of the binary and of the command) already do that at coarser grain. It is not an instance of a dynamic dependence graph, of Adapton’s demanded graph, of provenance-based refresh of a workflow trace, or of a view-maintenance delta rule. The specific key — identity and length of every whole record that overlaps a declared window — is a domain encoding of that conservative rule. The rationale that whole-record masking can change boundary bytes while the raw boundary residues stay the same was not established in the DIAMOND files opened. The opened fingerprint header masks the 48 loaded bytes with `LETTER_MASK`. It does not show that a change outside the window, inside the same record, rewrites those bytes. Tantan is a separate option (`--tantan-minMaskProb` on the advanced-options page). Its window was not read. Treat the masking sentence as an unverified design rationale.

### Overlap, halos, and ghost zones

The pattern “carry the neighbors, compute, discard the border” is old.

- Jiayuan Meng and Kevin Skadron. “Performance Modeling and Automatic Ghost Zone Optimization for Iterative Stencil Loops on GPUs.” PDF: https://www.cs.virginia.edu/~skadron/Papers/meng_stencil_ics09.pdf. Abstract and introduction read. The filename says ICS 2009; the venue line was not in the extracted header, so the venue is not asserted beyond that filename. A tile is enlarged by a ghost zone of several halo depths so the processing element can compute locally. The owned interior is what is kept. Quality: trust for that pattern.
- Jia Guo, Ganesh Bikshandi, Basilio B. Fraguela, David Padua. “Writing productive stencil codes with overlapped tiling.” Uncorrected proof opened, header date 2008, DOI 10.1002/cpe.1340, Concurrency and Computation: Practice and Experience. The overlap constructor takes a negative and a positive radius. The owned region is indexed separately from the shadow. Reads of a stale shadow pull the neighbor’s update. Quality: trust for the mechanism in the proof; bibliographic details are provisional because the file is marked uncorrected.
- Dask Array `map_overlap`, https://docs.dask.org/en/stable/array-overlap.html. Read the `map_overlap` description. Blocks are expanded by `depth`, the function runs, and `trim=True` drops the overlap. This is the same pattern in a current library, for stencil-like array blocks. It is not a FASTA-record replay.
- Christiam Camacho, George Coulouris, Vahram Avagyan, Ning Ma, Jason Papadopoulos, Kevin Bealer, Thomas L. Madden. “BLAST+: architecture and applications.” BMC Bioinformatics, 15 December 2009. https://link.springer.com/article/10.1186/1471-2105-10-421. Sections read: abstract opening and “Query splitting.” Long queries are split into overlapping pieces for the scanning phase; traceback aligns the whole query, “obtaining the same results as a search that was not split.” Quality: trust for that sentence. This is query-side overlap inside BLAST, for one search, to preserve scan results. It is not a cross-release reference subset.
- Kanak Mahadik, Somali Chaterji, Bowen Zhou, Milind Kulkarni, Saurabh Bagchi. “Orion: Scaling Genomic Sequence Matching with Fine-Grained Parallelization.” Purdue PDF: https://engineering.purdue.edu/~milind/docs/sc14.pdf. Abstract and introduction read. The abstract claims 100% accuracy while fragmenting queries and sharding the database. The introduction says a naive fragment-then-aggregate strategy can fail BLAST’s phase thresholds, and that the fragment must be large enough for partial matches to survive. The section that supposedly restores exactness was not read. Quality: provisional for the accuracy claim. Venue was not printed on the pages read. Orion is evidence that query fragmentation plus database sharding was already being pushed toward exact BLAST output, and that the authors knew a too-small fragment changes which hits pass. It is not a halo paper, and the accuracy mechanism is unread.
- MapReduce BLAST wrappers that were opened (SparkLeBLAST, above; HBLAST only as a ScienceDirect abstract snippet) partition the database into stand-alone fragments and merge hits. They do not describe neighbor halos for byte identity. SparkLeBLAST’s correctness fix is the effective-length argument, then a sort by score and e-value.

“Carry the neighbors” is a known pattern. Halo’s two-axis version is that pattern applied to the two sequence streams DIAMOND indexes, followed by dropping rows whose records were context only. The pattern is not a Halo invention. The FASTA-record, cross-release, unmodified-binary instantiation was not found in the sources opened. That sentence is a search result, not a proof that no such paper exists.

### Partition stability and layout sensitivity

Partition stability is already a named goal in PASTIS: identical outputs across blocking and parallelism, achieved by a new algorithm. Layout sensitivity is already documented for DIAMOND (block size, issue 207, the FAQ’s consistency limit) and for BLAST (Madden: database order breaks ties; Shah: order and database version change `-max_target_seqs` output, with Madden’s correction standing). INCR’s content-defined chunking is a third, different form: chunks whose boundaries stay put under an append, for commands annotated stateless. None of these is Halo. PASTIS is the closest statement that layout sensitivity should be removed rather than replayed.

### Conservative invalidation and reusable summaries

Conservative invalidation means: if any declared input of a cached result changed, do not reuse it. ccache, Riker, DVC as described by Mukhopadhyay and Nalla, and TARE’s cache key (command hash plus binary hash, in the TARE HTML) are all this rule at file or stage grain. A reusable summary is the stored result plus the key. Halo’s `sigma` over identity and length of overlapping records is a finer key of the same kind. It does not become a new invalidation theory by being computed per record. Whether the key is sufficient is piece 6, and the frequency filter is a dependence the key does not mention.

### Candidate batching

TARE already publishes candidate batching and a restricted plan search. See the TARE paragraph cited above. GeStore generates one incremental file per tool update rather than a batch planner. INCR does not plan record batches inside one binary. If Halo has a planner, it has to be different from TARE’s on a stated axis. No such axis was in the seven pieces. Do not describe batching as Halo’s.

### Correctness by re-execution

- Tsong Yueh Chen, Joshua W. K. Ho, Huai Liu, Xiaoyuan Xie. “An innovative approach for testing bioinformatics programs using metamorphic testing.” BMC Bioinformatics 10:24, 19 January 2009. https://doi.org/10.1186/1471-2105-10-24. Sections read: abstract, the metamorphic-testing definition, and the SeqMap relations that add, remove, or rewrite sequence content and then require the mapping sets to move in a stated way. GNLab details were skipped after the method was clear. Quality: trust as a testing paper. They test GNLab and SeqMap, not BLAST or DIAMOND, and not a replay wrapper. A radius probe is a follow-up execution checked against a relation (output at radius r matches output at radius r+1, or matches the full run). That is metamorphic testing, or simply differential testing against a full run. Chen et al. do not give Halo its probe. They do remove any claim that “falsify by a second run” is new, including in bioinformatics.
- Atanu Mukhopadhyay and Shravya Reddy Nalla. “Reusing Assurance Evidence in AI Pipelines: Validity Conditions, a Fail-Closed Release Gate, and a Replay of 714 Public Data Version Control Pipelines.” arXiv:2610.27672, 20 October 2026. https://arxiv.org/abs/2610.27672. Sections read: abstract, introduction, background through the DVC paragraph, and the start of the threat model. Section 4’s formal proposition was not read, so this review does not repeat a sampling formula. Quality: provisional preprint, but the abstract is specific and the experiment is large. Trust the abstract’s scope; do not promote it to a verified theorem. Change-local re-execution matches an exhaustive release decision only under sufficient conditions, which include declarations that cover every input that can change the outcome. The gate is fail-closed and does not trust the planner. Sampled shadow re-execution removed less stale reuse than fixing the declarations. On their DVC replay, declared-dependence reuse avoided 83.4% of stage executions and was stale on 3.3% of commits. Adding import closures cut stale reuse to 0.4%. Grain is the pipeline stage. Domain is ML governance, not sequence search. Overlap with Halo piece 4 and piece 6 is the shape: reuse under a declared dependence, check by re-execution, refuse or rerun when the declaration is not supported. Their own result cuts against using samples to paper over a missing dependence. A radius probe that sometimes fails is a detector. It does not make a short radius safe.
- TARE’s check-or-refuse, pads, and audit are the same shape in the annotation-replay domain, already published, and aimed at the same binaries.

### MMseqs2 clusterupdate and Uniclust

Maria Hauser, Martin Steinegger, Johannes Söding. “MMseqs software suite for fast and deep clustering and searching of large protein sequence sets.” Bioinformatics 32(9): 1323, 2016. https://academic.oup.com/bioinformatics/article/32/9/1323/1744460. Section 2.4.3, “Updating workflow,” was read. The workflow deletes sequences absent from the new set, assigns each new sequence to the best current cluster that meets the thresholds, and clusters leftovers together. Linear in the update, stable cluster identifiers. It updates a clustering, not a search-output cache.

Milot Mirdita, Lars von den Driesch, Clovis Galiez, Maria J. Martin, Johannes Söding, Martin Steinegger. “Uniclust databases of clustered and deeply annotated protein sequences and alignments.” Nucleic Acids Research 45(Database issue): D170–D176. https://doi.org/10.1093/nar/gkw1081, PMC5614098. The “Updating Uniclust” subsection was read. Uniclust calls `mmseqs clusterupdate` so cluster identifiers survive a UniProt release. MSAs and annotations are recomputed on a slower cycle. This is incremental clustering for a public database, not replay of a DIAMOND or BLAST search.

Quality: trust that these are clustering updates. They do not overlap search replay. Citing them as the solution Halo duplicates would be a category error. Citing them as if the search-replay problem were empty would be the opposite error. They show that release-incremental maintenance of a sequence resource was already production practice for clusters.

The MMseqs2 user guide, https://mmseqs.com/latest/userguide.pdf, repeats the `clusterupdate` command and says later modules must use the updated sequence database because numeric identifiers are kept stable. That is partition stability for cluster ids. It was read as a manual, not as a paper.

### Any system that replays a subset with neighboring context

Searches that were actually run, among others: “sequence database subset replay neighboring context identical full BLAST or DIAMOND”; “overlapping FASTA chunks MapReduce sequence search”; the DIAMOND boundary-check and fingerprint queries; and the incremental-search queries for iBLAST, iSeqSearch, and GeStore. The systems returned were the ones above. None of them replays a subset of a sequence database together with file-order neighbors, through an unmodified aligner, and claims byte identity with a full run after dropping context rows.

That is not a proof of absence. It is the result of this dig. A later paper, a DIAMOND issue beyond 207, or a methods section inside ScalaBLAST, NOBLAST, or the 2015 DIAMOND supplement could still qualify. Those three were not in hand.

## The seven pieces

### 1. Byte-identical cross-release replay of an unmodified binary with neighbor-dependent output

Claim. Replay an unmodified binary on a subset and obtain byte-identical output to a full run, even though one record’s output depends on neighboring records, and do this across releases that include edits and deletions.

Closest predecessor. GeStore’s unmodified-tool incremental input, for the wrapper shape. iBLAST and iSeqSearch, for incremental search across a growing database. TARE, for the same binaries, the same byte-identity standard, and an explicit refusal of this case. PASTIS and the DIAMOND wiki, for the fact that splitting the database changes results.

Precise difference. GeStore’s subset is the significant entries, and BLAST numbers are fixed in a merger. iBLAST and iSeqSearch search the append and rescale. TARE detects the neighbor dependence and refuses. The proposed difference is to include the neighbors and still demand byte identity from the unmodified binary.

Evidence. iBLAST main text, merge section and discussion: 100% hit and e-value match on growth, plus extra hits, no deletion model, no byte comparison. iSeqSearch methods: batch growth and Spouge merge; results: correlation and extra or missing hits, not byte identity. GeStore workshop PDF: BLAST e-value fix at merge; HMMER input generation only. TARE HTML, Figure 7 narrative: neighbor dependence is why DIAMOND is refused. DIAMOND issue 207 and the block-size wiki line: a different block contents changes which frequent seeds are ignored. Buchfink, Reuter, and Drost 2021, hamming stage: the filter is a 48-letter window, not the whole algorithm.

Novelty uncertainty: high. The wrapper idea is occupied. The byte-identity claim for a neighbor-coupled aligner is not shown by any source read here, and the frequency filter is a concrete way for it to be false even when boundary bytes match. “Not found in this dig” is not a license to say “first.”

### 2. Two-axis halos, then drop context-only rows

Claim. The replay subset includes original file-order neighbors on both the query side and the reference side, so a bounded boundary read sees the same bytes. Rows that exist only because of the context are filtered out.

Closest predecessor. Overlapped tiling and ghost zones (Guo et al. proof; Meng and Skadron; Dask `map_overlap` with `trim=True`). Camacho et al. 2009, query splitting with overlap, then the unsplit alignment. Morgulis et al. 2008, overlapping chunks plus a hard boundary stop. Buchfink, Reuter, and Drost 2021, 48-letter windows loaded at both the query location and the subject location.

Precise difference. The predecessors either trim an array halo, overlap a query inside one BLAST search, or refuse to cross a boundary. Halo would apply a file-order record halo to both FASTA streams of one cross-release replay and then delete context rows from the output. TARE already adds the file-order reference neighbor, but only as a pad that forces a refusal, not as context that is searched and then discarded.

Evidence. Dask documentation: expand by depth, map, trim. Camacho et al., “Query splitting”: overlapping pieces, same results as the unsplit search, for the scan. Buchfink et al. 2021, hamming subsection: windows at query and subject locations. `finger_print.h` at v2.2.5: the load is generic on a `SequenceSet`. TARE’s published pad is reference-side and is a refuse check.

Novelty uncertainty: low that the pattern is new. Medium that this exact two-file FASTA instantiation has been written down; this dig did not find it, which is not a proof. There is a separate scientific uncertainty, also medium: TARE’s failure was explained by reference-side neighbors. The 2021 paper’s two-sided window makes a query-side halo plausible. It does not show that query-file neighbors are required for byte identity once reference neighbors and the contract flags are in place. A query-side halo that is not needed is cost, not a result.

### 3. Neighbor-aware invalidation

Claim. The set to recompute is the changed or new entries, plus unchanged entries whose dependency signature changed. The signature is the identity and length of each whole record overlapping a declared window, because whole-record masking can change boundary bytes even when the raw boundary residues are unchanged.

Closest predecessor. Conservative invalidation in build and compiler caches (Riker abstract; ccache description; TARE’s own cache key). Self-adjusting computation is the nearest “do not redo unaffected work” theorem and is a different mechanism (Acar et al. 2009 abstract). Stencil halos are the nearest static window dependence (Meng and Skadron; Guo et al.).

Precise difference. The key is per record and uses identity plus length of whole overlapping records, not a hash of the raw window and not a traced memory read. The masking justification was not verified in the sources opened.

Evidence. Acar et al. abstract: affected region re-executed, unaffected region reused, via a DDG and memoized traces. ccache manual: reuse when the compilation is the same. `finger_print.h`: `LETTER_MASK` on the 48 loaded bytes only. No opened DIAMOND document states that a change outside the window rewrites the boundary through whole-record masking.

Novelty uncertainty: low that conservative invalidation is new. High that the masking sentence is true of DIAMOND 2.2.5. The signature may still be a reasonable over-approximation. An over-approximation is not a finding unless it is shown to be tighter than “the whole record” or necessary relative to “the raw window.” Neither comparison was in the literature, and neither is a literature claim.

### 4. Declared radii, falsified by probes, check-or-refuse

Claim. The radius is declared, not inferred. A probe falsifies it. If the probe fails, refuse.

Closest predecessor. TARE’s neighbor pad, random pads, and R5/R6 refusal, which already implement check-or-refuse for this binary. Chen et al. 2009, metamorphic follow-up runs. Mukhopadhyay and Nalla, abstract: shadow re-execution detects unsound declarations and does not replace them; the gate fails closed.

Precise difference. TARE uses the neighbor pad to decide that the tool is C2 and must be refused. Halo would treat a declared radius as acceptable until a probe says the radius is too small. That is a policy change on a published control, not a new testing method. “Declared, not inferred” also separates the radius from Caruca’s mined specs and from TARE’s column-scaling inference. Caruca does not infer aligner radii. TARE does not infer a DIAMOND radius either; it refuses.

Evidence. TARE HTML, refusal rules and the DIAMOND pad narrative. Chen et al., SeqMap relations: a second sequence input must move the output in a stated way. Mukhopadhyay and Nalla, abstract: sampled shadow execution removed less stale reuse than completing the declarations.

Novelty uncertainty: low for the probe and for check-or-refuse. The policy shift (accept C2 inside a declared radius) stands or falls with piece 6. If the probe can miss a dependence that is not local — seed frequency is the example in hand — then check-or-refuse on a local radius is the failure mode Mukhopadhyay and Nalla describe, moved to records.

### 5. Contract restrictions

Claim. Pin `--dbsize`, pass `--no-ranking`, report unlimited targets, force a single block, and pin the algorithm.

Closest predecessor. Each flag is documented by DIAMOND as something that changes the algorithm or the e-value, except the algorithm pin, which is ordinary binary identity (ccache; TARE’s binary hash). Database-length pinning is SparkLeBLAST, iBLAST’s account of mpiBLAST, and TARE. Unlimited targets are `-k0` on the DIAMOND wiki, and the wiki says `-k` changes the algorithm, not only the report. `--no-ranking` has been a documented switch since v2.0.3. Single block is the restriction that avoids the block-size non-identity stated on the wiki and quoted by PASTIS. Madden’s tie-break and limited CBS step are further reasons a contract for BLAST+ would have to forbid or pin more than the database length. Shah’s letter is the wrong citation for the mechanism; Madden’s reply is the right one.

Precise difference. The bundle is a command contract aimed at one aligner. The binary stays unmodified. The invocation does not. Equality, if it holds, is equality to a full run of that restricted command, not to default DIAMOND (`-k 25`, ranking on, whatever block size the machine picked).

Evidence. Advanced-options page for `--dbsize` and `--no-ranking`. Command-line page for `-k`, `-k0`, and block size. FAQ consistency paragraph: same parameters are required for the identity guarantee. PASTIS quotation of the same block-size sentence.

Novelty uncertainty: low. This is a restriction to a mode DIAMOND already tells the user is different. Assembling the flags is engineering. It is not a result, and it must not be described as replay of the default tool.

### 6. Conditional proof

Claim. If bounded internal locality, pinning, determinism, representation, and order hold, then filtered halo replay equals the full output.

Closest predecessor. TARE Proposition 1, same shape, with C2 excluded. Mukhopadhyay and Nalla, abstract: sufficient conditions for change-local re-execution to match exhaustive re-execution. Overlapped tiling: compute on the expanded tile, trim, and the owned region matches (Guo et al.; Dask `trim=True`). Riker, abstract: correctness from a model that sees every dependency.

Precise difference. The hypotheses would have to include a bounded neighbor dependence and a filter that drops only context rows. TARE’s proposition stops before that case. The tiling theorems are for stencils whose dependence is the stencil, not for an aligner with extra global filters.

Evidence. TARE HTML, Proposition 1 and the sentence that C2–C4 are not covered. DIAMOND FAQ item on frequent seeds and issue 207: seed suppression depends on the block, not on a local window. Buchfink et al. 2021: ranking and the leftmost-seed filter are further non-local or local-but-not-halo steps. Madden reply: order is the tie-break, and CBS touches a limited subject set. A proof that assumes locality, pinning, determinism, representation, and order, and does not assume identical seed-frequency decisions, does not cover the algorithm DIAMOND documents.

Novelty uncertainty: low for the shape of a conditional exactness argument. High that the hypotheses are true of DIAMOND or BLAST+ under the proposed contract. A conditional theorem whose antecedent is false of the tool is not a result about the tool. The antecedent is exactly what a probe has to try to falsify, and a local probe does not falsify a block-global frequency rule unless the probe changes the block.

### 7. Performance

Claim. An observed 1.22–1.24× against a full rerun on Swiss-Prot. A separate effort wants at least 3× and has not shown it.

Closest predecessor. iBLAST’s stated speedup is `(1+δ)/δ`, with reported runs around 3× to 5× on growth fractions they chose, and a 3.1× run at 48% nr growth. TARE reports about 3.47× median on the HMMER/Pfam configuration it actually replays, under an audit, and refuses DIAMOND. GeStore reports large reductions when the significant fraction is small, and also reports that a naive Pfam plugin marks 100% of updates significant so the incremental input is not small.

Precise difference. None that is a result. 1.22–1.24× was not remeasured in this review. It is a project observation. Against a full rerun it is a small saving. It is far below the speedups already published for append-only rescale and for entry-local replay. A halo that must carry neighbors, and a contract that may force one block and unlimited targets, both push the subset back toward the full database. If the subset is most of the database, a small speedup is what the construction predicts. That prediction is a reason to doubt a later 3× claim, not a reason to publish 1.22×.

Evidence. iBLAST discussion and case study II timing. TARE abstract and timing paragraph. GeStore workshop overhead paragraph. No Halo timing source was opened, because this review did not run project code.

Novelty uncertainty: low that this is not a performance contribution. The number should not appear as a finding. The 3× target is unshown.

## Established knowledge Halo must not reinvent

- Appending sequences and repairing e-values, with hit-level agreement on the shared hits, is iBLAST for BLAST and iSeqSearch for MMseqs2 and DIAMOND. The agreement is not byte identity and is not symmetric.
- Generating a smaller input for an unmodified genomics tool, and merging with a hand-written fix, is GeStore. HMMER in the 2013 workshop plugin does not even get the e-value fix.
- Passing the full database length into a segmented BLAST is in print in SparkLeBLAST and is attributed to mpiBLAST by iBLAST. TARE already pins across releases for tools it can replay.
- DIAMOND’s block size, target limit, and ranking heuristic change which hits are computed. The authors say so. PASTIS quotes the block-size sentence and answers it with a different algorithm that is stable under blocking.
- DIAMOND’s first filter is a 48-letter window on both the query side and the subject side (2021 paper). The v2.2.5 header loads 16 before and 32 after the seed pointer. TARE already published the cross-entry reading of that header as a refusal reason. Version 2.1.25 added a switch to clip the filter at sequence boundaries.
- BLAST order is the tie-break for equal hits (Madden). MegaBLAST’s index refuses seeds that cross a seed-eligible boundary and uses a small overlap when it chunks long sequences (Morgulis).
- Carrying a halo and discarding it after the local computation is stencil practice, overlapped tiling, and `map_overlap`.
- Memoizing an unmodified command, compilation, or build step when its inputs match is INCR, ccache, and Riker. The unit is the command or the step.
- Change propagation of an unaffected region is self-adjusting computation. A static key is not that algorithm.
- Check-or-refuse, neighbor pads, random pads, audits, and conditional exactness for annotation replay are TARE. Fail-closed reuse under a declared dependence, plus the warning that sampling detects unsound declarations and does not repair them, is at least as old as the October 2026 assurance preprint in a different domain, and the probe idea is older than that (Chen et al. 2009).
- Incremental maintenance of a UniProt-scale clustering, with stable ids, is MMseqs2 `clusterupdate` and Uniclust. It is not search replay.
- Candidate batching of the kind TARE describes is TARE’s.

## Real gaps that survive this dig

These are gaps in the literature that was opened. They are not achievements of Halo.

- No opened system performs byte-identical, cross-release replay of an unmodified neighbor-coupled aligner by searching a record subset plus file-order context and then deleting context rows. The search did not prove that no such system exists.
- No opened source resolves whether DIAMOND’s frequent-seed rule can be made identical between a full database and a strict subset by any local halo. The author comment on issue 207 says the rule depends on the block.
- No opened source traces the v2.2.5 call path far enough to say that the default load, with `--hamming-dist-boundary-check` off, always reads the previous record, as opposed to only doing so for some seed positions. TARE asserts the cross-entry read. The header is compatible with that assertion. The call graph was not reviewed here.
- BLAST+ composition-based statistics on a limited subject set, as Madden describes it, is still an open coupling for any subset replay that hopes to move BLAST+ from TARE’s refusal to a replay. The reply does not specify the set.
- The 2017 GeStore PDF was not opened. The workshop HMMER fact should not be silently upgraded into the journal paper.

A gap is not a paper. Piece 6 is the one that would have to occupy the first two gaps, and the evidence in hand points the other way on seed frequency.

## Claims that are reimplementations or small variations

- Two-axis halos with context rows removed: overlapped tiling applied to two FASTA files. Small variation. The two-file part follows the 2021 paper’s two-sided window.
- Neighbor-aware invalidation: conservative invalidation with a record-window key. Small variation. Not self-adjusting computation.
- Declared radius plus a falsifying probe plus refusal: TARE’s check, with the policy flipped from “a neighbor change means refuse the tool” to “a radius failure means refuse the run.” Small variation. The safety of the flip is not established.
- The flag contract: a bundle of documented DIAMOND switches. Reimplementation of the user manual as a precondition.
- The conditional proof: the same implication shape as TARE’s Proposition 1 and as the tiling trim argument. A small variation that adds a locality hypothesis the DIAMOND documents give reason to doubt.
- The 1.22–1.24× observation: not a variation worth stating as a result. iBLAST and TARE already report larger speedups on easier couplings.
- Byte-identical replay of the unmodified default binary: not a small variation of iBLAST, because iBLAST does not do it. Also not a result, because the contract abandons the default invocation, and because frequency, ranking, and tie-breaks were not shown to be covered.

The only piece that is not on this list is the full construction in piece 1, and it is unshown, not novel-by-default.

## Disagreements with `novelty_check.md`

The note of 2026-11-16 is explicit that many judgments were title and abstract only, and its later section corrects some of them from full text. Where that later section matches the pages read here, it is not relitigated. The disagreements are these.

1. The early verdict that direction 1 has low novelty risk, and the sentence “No one appears to have done it,” do not survive the primary texts. The note’s own full-text section narrows the claim. This review goes further. The narrowed claim — that the contribution is the fingerprint-window mechanism plus an exact replay by preserving neighborhoods — still over-assigns both parts. The window is DIAMOND’s, the cross-entry reading is already TARE’s refusal, and “preserving neighborhoods” is the stencil halo. Exactness is not a consequence of those citations.

2. “First exact (byte-identical) cross-release replay” is not a safe claim, including after the note’s caveat about edits, deletions, and byte-level checks. iBLAST’s abstract uses “identical” for a weaker relation, which the note correctly flags. The additional fact, from the same iBLAST discussion, is that the relation is not symmetric: iBLAST adds hits NCBI missed. Any Halo sentence that says “unlike iBLAST, which is approximate” is false to iBLAST’s own fidelity section. The accurate distinction is mechanism and equivalence relation, not accuracy versus inaccuracy.

3. The note recommends ScalaBLAST as a citation for e-value consistency under segmentation. The abstract that was returned does not say that, and the paper was not opened. Do not cite it for the pin. SparkLeBLAST and iBLAST’s mpiBLAST paragraph are the sources actually in hand. The 2003 mpiBLAST PDF that was read does not itself contain the pin sentence. iBLAST’s characterization should stay attributed to iBLAST.

4. PASTIS is correctly identified as a paper that must be cited. The note then treats it as a phenomenon citation and keeps the novelty risk low. PASTIS is also a competing design: make the search invariant to blocking by not using DIAMOND’s per-chunk parameters. A Halo paper that only cites PASTIS as “they noticed block size matters” understates the prior response.

5. The note’s full-text section says MegaBLAST guards boundaries and DIAMOND does not, so the DIAMOND behavior is a boundary leak rather than intended semantics. Morgulis does guard boundaries. That part holds. The further conclusion is too clean. DIAMOND 2.1.25 added `--hamming-dist-boundary-check` to clip the hamming filter at sequence boundaries. The unclipped read is at least an optional behavior with an author-supplied off switch. Matching the unclipped default by carrying neighbors is a choice to reproduce the leak, not a discovery that the leak was unknown to the tool.

6. The note says a BLAST+ replay must keep relative order of equal-score subjects because of Madden’s tie-break. Agreed. It understates the consequence for a halo filter. If context rows are removed before the tie-break, or if their presence changes which tied hit is first, filtering is not a pure projection. The conditional proof has to say where the tie-break runs. The note does not.

7. The note’s Madden reading of composition-based statistics is right to call it a possible subset coupling, and right that the letter does not say how the limited set is chosen. This review agrees, and disagrees with any later slide that would move BLAST+ to “replay under `-dbsize`” without that test. The note already asks for the test. The disagreement is only with treating direction 1 as low risk while that test and the DIAMOND frequency issue are open.

8. On iSeqSearch, the note says Pearson about 1.0 is a weaker equivalence than byte identity. Agreed, and TARE’s 1.3% sentence is in the TARE HTML. This review adds that the PeerJ page extraction contradicts itself on Kendall tau. Do not cite a single Kendall number until the PDF is checked. The note does not mention that inconsistency because it had not read the page.

9. Direction 3 is marked medium because of Mukhopadhyay and Nalla. This review did not re-read their formal proposition or a sampling formula, so those details in the note are not adopted. The abstract that was read is enough to agree with the qualitative point: sampled re-execution plus a fail-closed fallback is prior art, and their experiment says sampling is a weak substitute for a complete dependence. Using that paper to support a Halo radius probe would invert their conclusion.

10. The note is right that the 2017 GeStore paper exists and that TARE’s citation of only the workshop paper is incomplete. It is wrong to treat the 2017 paper as read. This session could not open the journal PDF. The HMMER “input files only” and “100% significant” sentences are in the 2013 workshop PDF, not in the 2017 excerpts that were returned.

11. Direction 4’s “low” risk for exact catalog-scale re-annotation is a statement about clustering systems not being search replay. Agreed on the category. Disagreed as a comfort about Halo. MMseqs2 not solving search replay does not make Halo’s replay correct or fast. Uniclust is production incremental clustering. It is a reminder that “do not recompute the stable part” was already shipped for a neighboring problem, which makes a 1.22× search replay a weak occupant of the same motivation.

12. The note’s bottom line, “Nobody makes unmodified DIAMOND exact across releases,” is a search conclusion presented as a finding. This review treats it as an absence in the opened corpus, and pairs it with a positive reason the obvious construction can fail. Those are different statements. The second one is the one a coordinator can use.

## Unresolved questions a coordinator should not paper over

- Does a halo whose boundary bytes match the full database still change hits, because frequent-seed suppression depends on the whole block (DIAMOND issue 207 and the FAQ)? If yes, pieces 1 and 6 fail for default and for single-block subset runs alike, unless a flag that was not reviewed here freezes that rule. A local radius probe does not answer this.
- Is the identity claim about default DIAMOND, or about the restricted command in piece 5? They are different programs in the sense DIAMOND’s own manual uses. Writing “unmodified” for the binary and “exact” for the default output is a conflation.
- Does the v2.2.5 default path, with boundary checking off, read the previous record on the searches Halo cares about? The header has no guard. The callers were not read. TARE says yes. This review does not upgrade that to an independent trace.
- Are query-file neighbors required, or only reference-file neighbors? The 2021 paper loads both windows. TARE’s empirical failure was reference-side. A two-axis halo that is not ablated against a one-axis halo is an unmeasured cost.
- Does whole-record masking change boundary bytes when the raw boundary residues do not? Not shown in the files opened. The signature’s extra conservatism is unexplained until that is shown or dropped.
- For BLAST+, does the limited composition-based-statistics set move when the database is replaced by a halo subset with the length pinned? Madden says the set is limited and does not say how it is chosen. Shah’s “first N hits” wording should not be used after Madden’s correction. The tie-break should be used.
- Can context-row filtering change which tied hit BLAST or DIAMOND emits? If the tie-break sees order among a set the filter has already shrunk, the filter is part of the algorithm.
- The 1.22–1.24× figure was not remeasured here. The 3× target is unshown. Neither number should be written as a result while the subset is inflated by halos, unlimited targets, and a single block.
- ScalaBLAST, the GeStore journal PDF, NOBLAST, the 2015 DIAMOND methods, the ProcessCache thesis, the Adapton paper beyond its abstract, Panda, and the classical IVM sources were not read. A sentence that needs one of them is not yet supported.
- iSeqSearch’s Kendall numbers disagree inside the page extraction. Cite Pearson only with the overlapping-hit qualifier, or re-read the PDF before citing rank agreement.

The construction that remains after this list is a restricted-command, local-window replay whose correctness depends on a global seed-frequency question the opened DIAMOND sources answer in the wrong direction. That is the objection to answer. It is not a reason to write the conditional theorem as if the antecedent were known.
