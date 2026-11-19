# S4. Partitioned sequence search — prior art

Reviewed 2026-11-18. Primary sources only. This note does not start an experiment.

## Predicate

Kill if and only if some prior system already produces **byte-identical, partition-invariant output from an unmodified DIAMOND**.

- Byte-identical: the ordered output bytes match an unpartitioned run of that same binary.
- Partition-invariant: those bytes stay the same across shard counts and chunkings, including cuts of the reference.
- Unmodified DIAMOND: the stock binary. A new aligner does not count.

**Kill is not established.** Nothing opened meets all three clauses. The closest DIAMOND claims are query-file splits and a same-input, same-parameter thread guarantee. Both stop short of reference cuts, and the current manual still says block size changes results.

## What was opened

| Source | What was read |
| --- | --- |
| PASTIS, arXiv:2303.01845 HTML | Abstract through §IX, including blocked SpGEMM, the two load-balance schemes, scaling, and the Summit run |
| mpiBLAST, OSTI 976625 | The 2003 report, OCR full text: design, merge, and the fragment-count timings |
| ScalaBLAST, IEEE TPDS 17(8), 2006 | Zenodo `article.pdf`, all 10 pages |
| DIAMOND, *Nat. Methods* 18:366–368 (2021), PMC8026399 | Article and methods, including “Distributed-memory parallelization” |
| DIAMOND wiki | Distributed computing, FAQ item 8, command-line `-b`, advanced `--dbsize` / `--freq-masking` |
| DIAMOND issues #207, #913, #919 | Maintainer comments on block size, manual splits, and frequency masking |
| HAMOND, *J. Biotechnol.* 257:58–60 (2017) | Open-access HTML, implementation through the EDGAR case |

GeStore (2014 workshop PDF; 2017 arXiv §§1–3) and the 2026-11-18 Halo novelty and layout notes were read first. They are neighbors. They are not this predicate.

## What did not open

- The SC 2022 proceedings PDF and the IEEE Xplore copy of PASTIS. The arXiv HTML states that journal reference. The identity sentence below is from the arXiv text.
- ScalaBLAST 2.0 (Oehmen and Baxter, *Bioinformatics* 29(6):797–798, 2013, DOI 10.1093/bioinformatics/btt013, PMC3597145). PMC returned 403. The Europe PMC XML request did not return. An index excerpt says each task is one query plus the whole target database, and that the scheduler adds little overhead relative to serial BLAST. That excerpt is not a reading. It is not used for the kill.
- DIAMOND’s CTest sources and the `--multiprocessing` implementation. A search of the public docs and issues did not turn up a sentence that equates a multiprocessing run to a single-process run.

## Works

### PASTIS — Selvitopi et al., SC 2022

- **Citation.** Oguz Selvitopi, Saliya Ekanayake, Giulia Guidi, Muaaz G. Awan, Georgios A. Pavlopoulos, Ariful Azad, Nikos Kyrpides, Leonid Oliker, Katherine Yelick, and Aydın Buluç. *Extreme-scale many-against-many protein similarity search.* SC 2022. arXiv:2303.01845. DOI 10.5555/3571885.3571887.
- **Closest claim.** The arXiv text quotes the DIAMOND guide: block size “affects the algorithm and results will not be completely identical for different values of the block size.” It then says the PASTIS algorithm gives identical results irrespective of parallelism and blocking size.
- **What it actually is.** A new aligner. Candidate pairs come from a blocked 2D sparse SUMMA / SpGEMM in CombBLAS. Alignments use SeqAn and ADEPT. Blocks exist so the overlap matrix can be formed in pieces. Triangular and index-based pruning each keep one direction of a symmetric pair. Sections VI–VIII measure time, load balance, alignments per second, and one 405-million-sequence Summit run. They do not compare output files across block counts or process grids. The DIAMOND numbers in §VIII-C are the published 2021 timings, plus failed or small runs of their own. PASTIS does not invoke DIAMOND.
- **Evidence.** Full arXiv HTML. Proceedings PDF not opened.
- **Rating.** **Trust** for the contrast that was read: block sensitivity is quoted from DIAMOND’s guide, and partition stability is asserted for a different algorithm. The identity sentence is not a measured byte comparison.

### mpiBLAST — Darling, Carey, and Feng, 2003

- **Citation.** Aaron E. Darling, Lucas Carey, and Wu-chun Feng. *The Design, Implementation, and Evaluation of mpiBLAST.* 2003. OSTI 976625 (the LANL report text). https://www.osti.gov/biblio/976625
- **Closest claim.** The database is formatted into fragments. Workers run the NCBI BLAST library on assigned fragments. The master merges results and sorts them by score, then prints with NCBI’s output routines. The conclusion says the interface and output formats are those of NCBI-BLAST.
- **What the 2003 text does.** Performance only. Figure 4 varies the fragment count and reports wall time, not hit identity. The report contains no sentence that broadcasts the effective database length, and no comparison of output bytes with serial BLAST. ScalaBLAST (below) later says early mpiBLAST E-values were problematic and that the calculation still needs special processing. The 1.x manual already on file, not re-fetched here, records same-score order differences after the merge.
- **Evidence.** Full OSTI text (OCR). The ClusterWorld proceedings page was not re-opened.
- **Rating.** **Trust** as the database-segmentation design. It is NCBI BLAST, score-sorted merge, and a performance evaluation. It is not byte-identical output of DIAMOND.

### ScalaBLAST — Oehmen and Nieplocha, IEEE TPDS 2006

- **Citation.** Christopher Oehmen and Jarek Nieplocha. *ScalaBLAST: A Scalable Implementation of BLAST for High-Performance Data-Intensive Bioinformatics Analysis.* IEEE Transactions on Parallel and Distributed Systems 17(8):740–749, August 2006. DOI 10.1109/TPDS.2006.112. PDF: https://zenodo.org/records/1232261
- **Closest claim.** The target database is packed into Global Arrays so every process can see the whole database. E-values are then “straightforward,” which they contrast with early mpiBLAST. A query list is split across process groups. Inside a group, one process aligns a query against sequences up to the midpoint residue and the other aligns the rest. Partial lists are merged and printed with the normal BLAST reporter. Each group writes its own files.
- **What the experiments are.** Scaling and a prefetching runtime comparison. “Nearly identical” in that paper refers to runtimes on two machines, not to output bytes. They do not tabulate hits against serial BLAST. They do say that a different tool, Piers, “does not give identical results to BLAST.”
- **Evidence.** Full PDF, 10 pages.
- **Rating.** **Trust** for this design: a shared database image for statistics, plus an explicit midpoint split of the subject list and a merge. NCBI BLAST, not DIAMOND. No byte-identity result.

ScalaBLAST 2.0 was not opened. See above.

### DIAMOND’s own distributed mode

- **Citation.** Benjamin Buchfink, Klaus Reuter, and Hajk-Georg Drost. *Sensitive protein alignments at tree-of-life scale using DIAMOND.* Nature Methods 18(4):366–368, 2021. DOI 10.1038/s41592-021-01101-x. PMC8026399. Wiki, current as fetched 2026-11-18: https://github.com/bbuchfink/diamond/wiki/6.-Distributed-computing and FAQ item 8.
- **Closest claim, 2021 methods.** Query and reference are cut into chunks. Work packages are their Cartesian product. Workers pop packages from file-based stacks. When every reference chunk for one query chunk is done, the last worker on that query chunk performs the join and writes the output. The Cobra experiment reports sensitivity against BLAST and strong scaling. It does not compare a multi-node run with a single-node run.
- **Closest claim, current wiki.** `--multiprocessing` plus `--mp-init` builds those work packages. `--block-size` sets their size. The parallel run writes one file per query chunk. Abort and resume are described. The page does not say that this output matches a single-process run, or that it is stable if `-b` changes.
- **The determinism sentence that does exist.** FAQ item 8: the same version, the same input, and the same parameters produce identical results regardless of hardware, operating system, compiler, or number of CPU threads. The next sentence: beyond that, no consistency guarantee, because the heuristics can change results. The command-line page, the sentence PASTIS quotes, is still there: `-b` “affects the algorithm and results will not be completely identical for different values of the block size.”
- **`--dbsize`.** Advanced options: effective database size in letters, used for E-values. It also skips a letter-count pass when the database is a FASTA file.
- **Issue #913 (Buchfink, 2025-11-28), already noted.** Splitting the query file gives “the same results.” Splitting the database and merging “will not produce identical results unless the block sizes are exactly the same as the aligner produces.” Set `--dbsize` when doing that. He adds that the non-identical database split is not less correct.
- **Issue #207 (2018-04-22) and #919.** In 2018, different `-b` was “quite normal” because frequent seeds can be ignored differently per block. In #919 he says frequency masking was the default until 2021, and the current default masks seeds by complexity and “does not depend on dataset composition.” The wiki legacy option `--freq-masking` confirms that frequency masking was the default before v2.0.12. Composition-independent seed masking is not a statement that output is invariant to `-b`. The `-b` warning remains on the command-line page.
- **Evidence.** 2021 PMC full text for the distributed design. Wiki pages read in full. Issue comments read. CTest and the multiprocessing source were not opened.
- **Rating.** **Trust** for the documented design and for the two limits the maintainer states: same invocation is reproducible across threads, and different block sizes are not completely identical. **Provisional** for issue #913, as before: a maintainer comment, not a byte test. No document found that says `--multiprocessing` output is the single-node output.

### HAMOND — Yu, Blom, Sczyrba, and Goesmann, 2017

- **Citation.** Jia Yu, Jochen Blom, Alexander Sczyrba, and Alexander Goesmann. *Rapid protein alignment in the cloud: HAMOND combines fast DIAMOND alignments with Hadoop parallelism.* Journal of Biotechnology 257:58–60, 2017. DOI 10.1016/j.jbiotec.2017.02.020. https://doi.org/10.1016/j.jbiotec.2017.02.020
- **Closest claim.** The database is built once on the master. Map tasks split only the query file (they settled on 2 MB pieces) and each task runs DIAMOND 0.8.10 on its queries against that database. They write that invoking DIAMOND “exactly the same way as if it was working in a single workstation” guarantees the same results as standalone DIAMOND. In one fault test, nodes were taken offline, Hadoop reran the lost pieces, and they “found all results to be identical” to standalone DIAMOND and to an undisturbed HAMOND run.
- **What else the paper says.** On small-memory nodes, HAMOND “will automatically adjust the DIAMOND alignment settings.” The EDGAR trial found HAMOND 99.5% identical, on average, to previous BLAST-based EDGAR projects. The benchmarks are wall time.
- **Evidence.** Full open-access HTML.
- **Rating.** **Provisional.** This is unmodified DIAMOND, and it is the only paper in this pass that reports an identity check against a standalone DIAMOND run. The check is one fault-injection comparison on DIAMOND 0.8.10. It does not say the files were compared as bytes, it does not vary the reference cut, and the auto-adjust sentence can change the settings that the current manual says change results.

### Already on file, and why they are not this kill

- **GeStore** (Pedersen et al., Euro-Par 2013 HiBB / LNCS 2014; Pedersen and Bongo, FGCS 2017). Unmodified genomics tools, with a plugin that regenerates input and repairs aggregate fields at merge. The worked example is a BLAST E-value correction. The 2017 evaluation is storage and retrieve cost. No DIAMOND run, and no byte-identical partition result.
- **Halo layout note, 2026-11-18.** Ghost cells, mpiBLAST’s score merge and documented tie-order divergence, and DIAMOND issues #207 and #913. Those notes already refuse “same blocks plus `--dbsize`” as a new claim. This pass does not reopen them.
- **Halo novelty note, 2026-11-18.** iBLAST’s growth-only hit and E-value agreement, and iSeqSearch’s concordance, are a different predicate. Neither is unmodified-DIAMOND output that is invariant to the cut.

## Judgment

The predicate fails on every opened system, for a concrete reason in each case:

| System | Stock DIAMOND | Bytes | Invariant to the reference cut |
| --- | --- | --- | --- |
| PASTIS | no; new aligner | not measured | asserted for PASTIS’s own matrix blocking |
| mpiBLAST | no; NCBI BLAST | not measured; merge by score | fragments change the search; 2003 text does not show the outputs match |
| ScalaBLAST 2006 | no; NCBI BLAST | not measured | statistics see a shared database; the subject list is still split at the midpoint and merged |
| DIAMOND `--multiprocessing` | yes | not compared with a single process | chunk size is `-b`, which the manual says changes results; one file per query chunk |
| DIAMOND FAQ item 8 | yes | identical for one invocation | same input and same parameters, including across thread count; explicitly no further guarantee |
| Issue #913 query split | yes | “the same results,” not a byte test | query file only |
| Issue #913 database split | yes | identical only when the blocks are the aligner’s own blocks, with `--dbsize` | that proviso is the opposite of invariance to an arbitrary cut |
| HAMOND | yes, v0.8.10 | one “identical” comparison, criterion unstated | query chunks only; reference stays one database |

No opened source is a byte-identical, partition-invariant run of unmodified DIAMOND. The kill is not established.

## Left closed

Yi et al. 2003 and the ghost-cell papers were not re-opened. The layout note already records the ghost-cell pattern. This pass did not look for a top-*k* theorem.
