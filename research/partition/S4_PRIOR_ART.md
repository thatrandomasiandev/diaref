# S4 prior art

P1 pass, 2026-11-19. Quotations below are from texts opened in this pass. Memory notes were read first and were not used as a substitute for the page. This file recommends the label. It does not assign `K_S4`. The literature index was not updated.

Kill rule applied only to a quotation opened here: recommend `KILL` if and only if some system claims and evidences `bytes(Out_part) = bytes(Out_stock)` for unmodified DIAMOND under a database partition. A query-file split, a new aligner, “identical results” with no byte criterion, correlation, overlap, and “nearly identical” do not meet that rule. A comment that a database split is not identical is the opposite of the rule.

## Opened texts

### 1. PASTIS

- **Citation:** Oguz Selvitopi, Saliya Ekanayake, Giulia Guidi, Muaaz G. Awan, Georgios A. Pavlopoulos, Ariful Azad, Nikos Kyrpides, Leonid Oliker, Katherine Yelick, and Aydın Buluç. *Extreme-scale many-against-many protein similarity search.*
- **Year:** 2022 in the arXiv record’s journal reference; the arXiv version is dated 2023-03-03.
- **Venue:** The arXiv abstract page states the journal reference as SC’22, *Proceedings of the International Conference on High Performance Computing, Networking, Storage and Analysis*. The PDF pages themselves carry no printed proceedings page number.
- **Version:** PASTIS, described in the PDF as PASITS (Protein Alignment via Sparse Matrices). No software version number is printed on the quoted page.
- **Quality:** trust, because this is the SC’22 paper and the DIAMOND sentence is a direct quotation of the DIAMOND guide; the PASTIS identity sentence is an assertion, and this PDF reports no output-file comparison across block counts.
- **Quoted sentence:** “For example, the DIAMOND guide states that “this [block size] parameter affects the algorithm and results will not be completely identical for different values of the block size”. By contrast, the PASTIS algorithm give identical results irrespective of the amount of parallelism utilized and the blocking size chosen.”
- **Page and section:** arXiv PDF page 2 (no printed page number on that page), Section IV, “Current State of the Art.”
- **URL opened:** https://arxiv.org/pdf/2303.01845.pdf (abstract record also opened: https://arxiv.org/abs/2303.01845).
- **Byte-identical unmodified DIAMOND under a database partition:** no. The sentence quotes DIAMOND’s own guide that block size changes results, and the identity claim is for the PASTIS algorithm, which the same section describes as a sparse-matrix aligner.

### 2. mpiBLAST

- **Citation:** Aaron E. Darling, Lucas Carey, and Wu-chun Feng. *The Design, Implementation, and Evaluation of mpiBLAST.*
- **Year:** 2003.
- **Venue:** ClusterWorld Conference & Expo and the 4th International Conference on Linux Clusters: The HPC Revolution 2003. LA-UR 03-2862. Printed on PDF page 1.
- **Version:** No mpiBLAST release number is stated. The paper names “the Message Passing Interface [11] (version 1).”
- **Quality:** trust, because this is the 2003 design paper and the quoted sentence is explicit; the experiments that follow are timings, and the sentence is about output formats.
- **Quoted sentence:** “mpiBLAST directly interfaces with the NCBI development library to provide BLAST users with interface and output formats identical to NCBI-BLAST.”
- **Page and section:** PDF page 13, Section 7, “Conclusion.” The page has no separate printed page number. The database-segmentation description is in Section 3.3: independent segments are searched and “results are collated into a single output file.” The PDF uses “e-value” once, as the name of the random-match measure, and contains no sentence that segmented E-values match serial NCBI BLAST.
- **URL opened:** https://people.cs.vt.edu/~feng/pubs/papers/darling-cwce2002-mpiblast.pdf
- **Byte-identical unmodified DIAMOND under a database partition:** no. The identity sentence is about NCBI-BLAST output formats after database segmentation, and the system is mpiBLAST.

### 3. ScalaBLAST (2006)

- **Citation:** Christopher Oehmen and Jarek Nieplocha. *ScalaBLAST: A Scalable Implementation of BLAST for High-Performance Data-Intensive Bioinformatics Analysis.*
- **Year:** 2006.
- **Venue:** IEEE Transactions on Parallel and Distributed Systems, 17(8), August 2006. The running header prints the volume, issue, and date.
- **Version:** No ScalaBLAST or NCBI BLAST release number is stated on the quoted pages.
- **Quality:** trust, because the full IEEE TPDS PDF was opened and the identity sentence, the E-value sentence, and the “nearly identical” sentence are all about something other than byte equality of ScalaBLAST to serial BLAST.
- **Quoted sentences:**
  - “However, Piers relies on a heuristic to parse the database and does not give identical results to BLAST.” Printed page 742, Section 2.
  - “Database sharing (rather than prepartitioning) ensures that, even though each process may only handle half of a single query, they all see the same entire database. So, the calculation of E-values (a measure of the likelihood of sequences appearing homologous by chance) is straightforward using ScalaBLAST. By comparison, calculation of the E-value was problematic with early versions of MPI-BLAST [21] and still requires special processing.” Printed page 743, Section 4.
  - Section 4.3, same printed page 743, describes the subject split: when the database is read, “the “midpoint” residue is located,” and inside a process group one process aligns the query through the center sequence while the other aligns the remainder; Section 4.4 says the partial results “are merged into a single results list and dispatched to the normal BLAST reporting routine.”
  - “The runtimes of ScalaBLAST using prefetching on MPP2 were nearly identical to those on the ALTIX, as illustrated in Fig. 5.” Printed page 746, Section 5.
- **URL opened:** https://zenodo.org/records/1232261/files/article.pdf?download=1
- **Byte-identical unmodified DIAMOND under a database partition:** no. The only “identical results” sentence says that Piers does not match BLAST; ScalaBLAST’s own claim is that a shared database makes the E-value calculation straightforward, and “nearly identical” compares runtimes on two machines.

### 4. ScalaBLAST 2.0

- **Citation:** Christopher S. Oehmen and Douglas J. Baxter. *ScalaBLAST 2.0: rapid and robust BLAST calculations on multiprocessor systems.*
- **Year:** 2013. The PMC header states publication on 2013-01-29.
- **Venue:** Bioinformatics, 29(6):797–798, as printed in the PMC header. The HTML body has no page breaks, so the quotations are cited by section heading.
- **Version:** “ScalaBLAST 2.0 is implemented using the NCBI BLAST C toolkit distribution version 2.2.13.” Section 2, Methods.
- **Quality:** trust for what the application note actually reports, because the PMC HTML contains the full abstract through the references; the reported comparison is scaling and serial runtime overhead.
- **Quoted sentences:** Abstract: “a portable, robust, fault-resilient design that introduces little to no overhead with respect to serial BLAST.” Section 2, Methods: “Each query is considered to be an independent task and is processed by a single compute core. Each task contains the query sequence and the whole target database.”
- **Page and section:** PMC HTML, Abstract and Section 2, Methods. No per-page numbers in the HTML body. Journal pagination 797–798 is the header statement.
- **URL opened:** https://pmc.ncbi.nlm.nih.gov/articles/PMC3597145/
- **Byte-identical unmodified DIAMOND under a database partition:** no. The overhead sentence is about runtime, each task holds the whole target database, and the page is about NCBI BLAST 2.2.13.

### 5. DIAMOND source, `--multiprocessing`

- **Citation:** Benjamin J. Buchfink and Klaus Reuter, DIAMOND source tree.
- **Year:** The tree’s version string is current as of commit `6dc57174369ba131d35a21db9735a48ac01e6610` (commit subject `v2.2.5`).
- **Venue:** Source tree at `/Users/joshuaterranova/Desktop/Continuation to TARE/pilots/pilot1_halo/inputs/diamond-src`.
- **Version:** `2.2.5`, `src/basic/basic.cpp` line 35 (`Const::version_string`).
- **Quality:** trust for the flag’s behavior in this tree, because the help string, the requirement check, and the call that builds the balanced partition were read in the named commit; a search of `src/` and `README.md` found no comment that multiprocessing output matches a single process.
- **Quoted text:** `src/basic/config.cpp` lines 444–446 register `("multiprocessing", 0, "enable distributed-memory parallel processing", multiprocessing)`, plus `--mp-init` and `--mp-recover`. Lines 918–919: `if (multiprocessing && parallel_tmpdir.empty()) throw runtime_error("--multiprocessing requires setting --parallel-tmpdir");`. `src/run/double_indexed.cpp` lines 637–639: when `config.multiprocessing` is set, the parallelizer is initialized on `config.parallel_tmpdir` and `db_file->create_partition_balanced((size_t)(config.chunk_size*1e9))` is called. `src/util/parallel/multiprocessing.h` line 22 comments only “various tools related to the multiprocessing parallelization, to be moved elsewhere.”
- **Page and section:** files and lines above. There is no comment in this tree that the output matches a single process.
- **URL opened:** local tree at the commit above.
- **Byte-identical unmodified DIAMOND under a database partition:** no. The flag turns on DIAMOND’s own balanced block partition and a parallel temporary directory; this tree does not claim, and does not show, byte equality with a single-process run.

### 6. DIAMOND command-line options (current wiki)

- **Citation:** DIAMOND wiki, “3. Command line options.”
- **Year:** Fetched 2026-11-19. The page does not print a revision date.
- **Venue:** Official DIAMOND manual wiki.
- **Version:** Current wiki page; no version number is printed on the page.
- **Quality:** trust as the current manual page for the options it lists; the page, as fetched, does not document `--multiprocessing`.
- **Quoted sentence:** Under “Memory & performance options,” `--block-size/-b`: “Note that this parameter affects the algorithm and results will not be completely identical for different values of the block size.”
- **Page and section:** Wiki section “Memory & performance options.” The fetched page has no page numbers and does not contain the string `multiprocessing`.
- **URL opened:** https://github.com/bbuchfink/diamond/wiki/3.-Command-line-options
- **Byte-identical unmodified DIAMOND under a database partition:** no. The sentence says that different block sizes do not leave results completely identical.

### 7. DIAMOND distributed-computing page

- **Citation:** DIAMOND wiki, “6. Distributed computing.”
- **Year:** Fetched 2026-11-19. The page does not print a revision date.
- **Venue:** Official DIAMOND manual wiki.
- **Version:** Current wiki page; no version number is printed on the page.
- **Quality:** trust as the current manual for the flag; it specifies the workflow and the output files, and it contains no equivalence sentence.
- **Quoted sentences:** “Second, the actual parallel run is performed, where multiple DIAMOND processes on different compute nodes work on chunks of the query and the reference database to perform alignments and joins.” Later, under “Parallel run”: “For the output not a single stream is used but rather multiple files are created, one for each query chunk.”
- **Page and section:** Wiki sections “Usage” and “Parallel run.” No page numbers.
- **URL opened:** https://github.com/bbuchfink/diamond/wiki/6.-Distributed-computing
- **Byte-identical unmodified DIAMOND under a database partition:** no. The page says workers consume query and reference chunks and write one file per query chunk, and it never says those files match a single-process run.

### 8. DIAMOND FAQ item 8

- **Citation:** DIAMOND wiki, “4. Support & FAQ,” item 8.
- **Year:** The fetched page is dated May 28, 2026.
- **Venue:** Official DIAMOND manual wiki.
- **Version:** Current FAQ; no program version is attached to item 8.
- **Quality:** trust as the maintainer’s current consistency statement; the statement is limited to the same input and the same parameters, and it defines no byte test.
- **Quoted sentence:** “The program has a basic consistency guarantee that the same version run on the same input with the same parameters will produce identical results, regardless of the hardware, operating system, compiler, or number of CPU threads. If this was not the case, I would consider it a bug. … Beyond that, no guarantees of consistency can be made.”
- **Page and section:** Item 8, “Are results consistent for multiple calls of the program?” No page numbers.
- **URL opened:** https://github.com/bbuchfink/diamond/wiki/4.-Support-&-FAQ
- **Byte-identical unmodified DIAMOND under a database partition:** no. The guarantee covers the same input and the same parameters across hardware and CPU threads, and the following sentence withholds any further guarantee.

### 9. DIAMOND issue #913

- **Citation:** Benjamin Buchfink, comment of 2025-11-28 on bbuchfink/diamond issue #913, “Segmentation fault during distributed multiprocessing run on HPC cluster (DIAMOND v2.1.13).”
- **Year:** 2025.
- **Venue:** DIAMOND issue tracker. The reported run is DIAMOND v2.1.13.
- **Version:** v2.1.13, as stated by the issue author. The comment itself does not name a later version.
- **Quality:** provisional, because the comment is the maintainer’s statement of intended behavior and the thread contains no output-file comparison.
- **Quoted sentence:** “Yes, you can just split the query file and get the same results. You can also manually split the database file and merge the results. This will not produce identical results unless the block sizes are exactly the same as the aligner produces, but the results will not be any less correct either. When doing this, you should set the database size in letters using `--dbsize` because it is used for computing e-values.”
- **Page and section:** Comment by bbuchfink, 2025-11-28T11:15:08Z. The GitHub page has no page numbers.
- **URL opened:** https://github.com/bbuchfink/diamond/issues/913
- **Byte-identical unmodified DIAMOND under a database partition:** no. The database-split sentence says the merged results are not identical unless the blocks are the aligner’s own blocks, and the comment reports no byte comparison. That is the opposite of the kill.

### 10. HAMOND

- **Citation:** Jia Yu, Jochen Blom, Alexander Sczyrba, and Alexander Goesmann. *Rapid protein alignment in the cloud: HAMOND combines fast DIAMOND alignments with Hadoop parallelism.*
- **Year:** 2017.
- **Venue:** Journal of Biotechnology, volume 257, 10 September 2017, pages 58–60, as printed in the ScienceDirect header. DOI 10.1016/j.jbiotec.2017.02.020. The HTML body has no page breaks.
- **Version:** “For all tests we used DIAMOND version 0.8.10.” Section 3.
- **Quality:** provisional, because the architecture is explicit and the identity evidence is one architectural sentence plus one fault-injection comparison, with no byte criterion, in a three-page note.
- **Quoted sentences:** Section 2, Implementation: “we designed the map function to split only the query sequence file into chunks and distribute them across the cluster.” Same section: “This guarantees that HAMOND produces the same results as standalone DIAMOND and in the most optimized way.” Section 3: “We compared the result with those created by standalone DIAMOND and normal “undisturbed” HAMOND and found all results to be identical.” The same section says that on smaller-memory instances “HAMOND will automatically adjust the DIAMOND alignment settings.”
- **Page and section:** ScienceDirect HTML, Sections 2 and 3. Journal header states pages 58–60; the body does not show which of those pages holds each sentence.
- **URL opened:** https://www.sciencedirect.com/science/article/pii/S0168165617300834
- **Byte-identical unmodified DIAMOND under a database partition:** no. The split is the query file, the database is built once on the master, and “identical” is not stated as a byte criterion.

### 11. Materialized top-k views

- **Citation:** Ke Yi, Hai Yu, Jun Yang, Gangqiang Xia, and Yuguo Chen. *Efficient Maintenance of Materialized Top-k Views.* The opened PDF’s reference [25] cites this title as a Department of Computer Science, Duke University, technical report, June 2002. The PDF prints no ICDE banner and no proceedings page numbers.
- **Year:** June 2002, as printed in reference [25] of this PDF. The assignment names the 2003 paper; those proceedings pages are not printed here, so they are not cited.
- **Venue:** Not printed on the PDF. Reference [25] says Duke University technical report.
- **Version:** Not applicable. This is not a software release.
- **Quality:** trust for the top-k maintenance result that is printed, because the author PDF contains the algorithm and Theorem 1; the word “partition” does not occur anywhere in the PDF.
- **Quoted sentences:** Abstract, printed page 1: “A top-k view can be materialized to improve query performance, but in general it is not self-maintainable unless it contains all tuples in the base table.” Printed page 5, Section 4, before subsection 4.4: “Theorem 1 When p = q, if n = N^{1/2+ε}, the refill interval Z is greater than N with high probability; specifically, Pr[Z > N] ≥ 1 − 4e^{−N^{2ε}/2}.” The exponent is reconstructed from the PDF’s split numerator; the inequality is the one printed under the theorem heading. R2 corrected the locator: subsection 4.6 is later on the same page, after subsection 4.5.
- **Page and section:** Printed pages 1 and 5. Page 1 is the abstract. Theorem 1 is in Section 4, before subsection 4.4.
- **URL opened:** https://www.cse.ust.hk/~yike/topk/icde03.pdf
- **Byte-identical unmodified DIAMOND under a database partition:** no. Theorem 1 bounds how often a materialized top-k view must be refilled from a base table, and the PDF describes no aligner.

### 12. Ghost cells, Ding and He

- **Citation:** Chris Ding and Yun He. *A Ghost Cell Expansion Method for Reducing Communications in Solving PDE Problems.*
- **Year:** The title page prints no year. A reference inside the manuscript, Ding’s index-shuffle paper, is dated 2001. This file is the OSTI manuscript, and it does not print an SC proceedings header.
- **Venue:** NERSC Division, Lawrence Berkeley National Laboratory, as printed on the title page. The opened file is the OSTI full text, not an ACM proceedings PDF.
- **Version:** Not applicable.
- **Quality:** trust for the ghost-cell definition in this manuscript; the identical-results sentence is a derivation about the PDE field.
- **Quoted sentence:** “Ghost cells contain most recent values of the corresponding active cells on neighboring processors.” Section 1.1 then says: “One can easily see that this will produce identical results for different expansion level e, because the active domain is reduced successively and and the field values are always updated using the most recent L layer ghost cells.”
- **Page and section:** The definition is on printed page 2, continuing Section 1. The identical-results sentence is in Section 1.1 on printed page 3. R2 corrected that page. The doubled “and and” is printed.
- **URL opened:** https://www.osti.gov/servlets/purl/783746
- **Byte-identical unmodified DIAMOND under a database partition:** no. This is a finite-difference stencil paper. A ghost cell stores the latest neighbor values so the PDE field stays the same across expansion levels. This is not an aligner.

### 13. Ghost Cell Pattern, Kjolstad and Snir

- **Citation:** Fredrik Berg Kjolstad and Marc Snir. *Ghost Cell Pattern.*
- **Year:** 2010. Page 1 prints “ParaPLoP ’10, March 30–31st, 2010, Carefree, AZ.”
- **Venue:** 2nd Workshop on Parallel Programming Patterns (ParaPLoP), writers’ workshop, as printed on page 1. ACM 978-1-4503-0127-5. The PDF has no printed page numbers.
- **Version:** Not applicable.
- **Quality:** trust as a description of an established stencil pattern; it presents no new aligner and no measured file comparison.
- **Quoted sentence:** “The ghost cells form a halo around each chunk that contains replicates of the borders of all immediate neighbors.”
- **Page and section:** PDF page 3, Section 4, “Solution.” No printed page number.
- **URL opened:** https://fredrikbk.com/publications/ghost_cell_pattern.pdf
- **Byte-identical unmodified DIAMOND under a database partition:** no. This is a grid-stencil pattern. A ghost cell holds a copy of the neighbor’s border so the stencil at the chunk edge can read it. This is not an aligner.

## Recommended label

**PASS.** Recommend `K_S4 = PASS`. Do not assign it here.

No text opened in this pass claims and evidences `bytes(Out_part) = bytes(Out_stock)` for unmodified DIAMOND under a database partition. The nearest DIAMOND statements point the other way: the current manual says block size changes results, and the maintainer’s 2025-11-28 comment says a manual database split does not produce identical results unless the blocks are the aligner’s own, with no byte comparison attached. PASTIS’s identity sentence is about PASTIS. HAMOND’s identity sentences are about a query-file split of DIAMOND 0.8.10. mpiBLAST and both ScalaBLAST papers are NCBI BLAST systems. Yi et al. is a top-k view paper with no partition and no aligner. Ding and He, and Kjolstad and Snir, are stencil papers.

## Unopened

Unopened is not absent and is not used for the recommendation.

- ScalaBLAST 2.0 PDF. URL tried: https://europepmc.org/backend/ptpmcrender.fcgi?accid=PMC3597145&blobtype=pdf. Error: HTTP 403 from curl. The PMC HTML of the same article was opened and is row 4 above.
