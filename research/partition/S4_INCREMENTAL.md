# S4. Incremental and halo prior art

Date: 2026-11-18. Primary sources only. No experiment.

## Question and kill

Does any of these systems already produce byte-identical, partition-invariant output of an unmodified DIAMOND?

That is the same kill as the partition cluster. A paper can own halos, database-length pins, or top-k maintenance and still miss it. The kill fires only when the text shows that DIAMOND property.

**Verdict: unmet.** None of the texts opened here runs unmodified DIAMOND so that a partitioned search and an unpartitioned search emit the same bytes.

## Yi, Yu, Yang, Xia, and Chen, ICDE 2003

**Citation.** Ke Yi, Hai Yu, Jun Yang, Gangqiang Xia, and Yuguo Chen. *Efficient Maintenance of Materialized Top-k Views.* 19th International Conference on Data Engineering (ICDE 2003), pp. 189–200. DOI: [10.1109/icde.2003.1260792](https://doi.org/10.1109/icde.2003.1260792). Text read: the authors’ PDF, [https://www.cse.ust.hk/~yike/topk/icde03.pdf](https://www.cse.ust.hk/~yike/topk/icde03.pdf).

**Closest claim.** A materialized top-k view is not self-maintainable under updates that remove a current winner, unless the view holds the whole base table. Their algorithm keeps a top-k′ view, with k′ moving between k and some kmax ≥ k, and issues a refill query on the base table only when k′ falls below k. Tuples are ranked by a column `val`, or by a user-defined function of the tuple. Ties break on `id`. The analysis treats the set of tuple identities as fixed and says insertions and deletions of tuples are a straightforward extension.

**Difference from the DIAMOND property.** The maintained object is a relational view. The extra tuples are a deeper prefix of one total order. The word “partition” does not occur. There is no aligner, no DIAMOND, and no claim that sharded execution reproduces an unsharded binary’s bytes.

**Evidence.** Full text.

**Trust.** Trust for top-k refill. ICDE, with an explicit algorithm, a cost model, and a stated ranking assumption.

**Kill.** Unmet. This paper owns top-k maintenance. That ownership does not meet the partition kill.

## Ding and He, ghost cells, SC 2001

**The paper opened.** Chris Ding and Yun He. *A Ghost Cell Expansion Method for Reducing Communications in Solving PDE Problems.* The file read is the NERSC/LBNL manuscript at [https://www.osti.gov/servlets/purl/783746](https://www.osti.gov/servlets/purl/783746). Crossref identifies the same title and authors as the SC ’01 paper, DOI [10.1145/582034.582084](https://doi.org/10.1145/582034.582084), *Proceedings of the 2001 ACM/IEEE Conference on Supercomputing*. The ACM PDF returned 403 and was not opened.

**Closest claim.** Each processor holds a subdomain of a regular grid and ghost-cell layers that store the latest values of neighboring cells. The number of layers is the stencil order. Expanding the ghost region lets the code exchange boundaries every e+1 steps instead of every step. Section 1.1 says different expansion levels produce identical field results, because the active domain shrinks and each update still uses the most recent L layers of ghost cells. A second technique moves diagonal ghost blocks with the face exchanges so the ghost buffers are still filled.

**Difference from the DIAMOND property.** The dependence is a known finite-difference stencil on a grid the programmer partitioned. “Identical” is equality of the PDE field across expansion levels. The manuscript has no sequence database and no DIAMOND.

**Evidence.** Full text of the OSTI manuscript. The SC venue is the Crossref record, not a header in that file.

**Trust.** Trust for ghost cells and for the expansion argument. SC is the venue. The identity sentence is a derivation in the text, not a measured comparison of output files.

**Kill.** Unmet. This paper owns halos. That ownership does not meet the partition kill.

## GeStore, Euro-Par 2013 workshop (LNCS 2014)

**Citation.** Edvard Pedersen, Nils Peder Willassen, and Lars Ailo Bongo. *Transparent Incremental Updates for Genomics Data Analysis Pipelines.* Euro-Par 2013 Workshops, LNCS 8374, pp. 311–320, 2014. Text read: [https://www.cs.uit.no/hdl/papers/hibb13.pdf](https://www.cs.uit.no/hdl/papers/hibb13.pdf).

**Closest claim.** GeStore adds incremental updates to unmodified genomics tools through administrator plugins: a parser, a tool-specific incremental input generator, and a tool-specific output merger. The running example is BLAST against UniProt. Annotation fields that BLAST does not read are ignored in change detection, and the merger fixes E-values, which the paper says are wrong on an incremental database. The BLAST plugin does that correction at merge. The HMMER plugin only generates input files. The Pfam plugin marks every update significant (Table 1, 100%). FileScheduler partitions input across compute nodes as a pipeline stage.

The E-value discussion is attributed to Turcu, Nestorov, and Foster, DaWaK 2008 (their reference [15]). That paper was not opened. Its title is incremental maintenance of derived relations and BLAST computations in a bioinformatics warehouse.

**Difference from the DIAMOND property.** The tools named and measured are BLAST and HMMER inside METApipe. The evaluation is wall time on a 15 Mbp Yellowstone set and on UniProt/Pfam updates from January to July 2011, plus storage. There is no byte comparison of search output, and DIAMOND is not named. FileScheduler’s partition is a job distribution, not a claim that sharded search output matches an unsharded run. The merger rewrites an aggregate field after the tool runs.

**Evidence.** Full text.

**Trust.** Trust for the plugin mechanism. The venue is a Euro-Par workshop. The tables measure time and the fraction of updates marked significant. They are not a fidelity result.

**Kill.** Unmet. GeStore owns plugin incremental inputs and E-value repair at merge. That ownership does not meet the partition kill.

## GeStore, FGCS 2017

**Citation.** Edvard Pedersen and Lars Ailo Bongo. *Large-scale biological meta-database management.* Future Generation Computer Systems 67 (February 2017), 481–489. DOI: [10.1016/j.future.2016.02.010](https://doi.org/10.1016/j.future.2016.02.010). Text read: arXiv:1503.07759v3, [https://arxiv.org/pdf/1503.07759](https://arxiv.org/pdf/1503.07759). Crossref binds that preprint to the FGCS article. The publisher PDF was not opened.

**Closest claim.** The same system at larger scale: HBase/HDFS versions, MapReduce generation of a chosen version or of the entries changed in an interval, and plugins for parse, incremental input, and output merge. The tool is unmodified. The merger must repair fields aggregated over the full set; BLAST’s E-value is the example, again by citation to Turcu et al. Deletions may require dropping associated output records. META-pipe integration in this version uses FASTA, UniProt, BLAST, and MGA parsers. The BLAST plugin corrects E-values. File plugins are 580 lines and tool plugins 260 lines in that section. The workflow they timed runs MGA, the exporter, FileScheduler, and BLAST.

**Difference from the DIAMOND property.** The experiments are storage and retrieve cost, including UniProtKB at 89 million entries, and META-pipe wall time on a 15 MB input (Table 4: a one-month incremental update at 61 minutes against a full update without GeStore at 833 minutes). DIAMOND is not named. No search output is compared byte for byte, and no shard count is shown to leave an aligner’s output unchanged.

**Evidence.** Full text of arXiv v3. Journal identity from Crossref and the arXiv record.

**Trust.** Trust for the architecture. FGCS is a real journal and a weaker systems venue than ICDE or SC. The speedup is a runtime measurement on a reduced pipeline.

**Kill.** Unmet, for the same reason as the workshop paper. The journal version still owns versioned meta-databases and E-value repair. It does not meet the partition kill.

## ReComp

There is no paper titled “ReComp.” The name is the EPSRC project and the meta-process. The search trail was ScienceDirect for the 2018 genomics article, Newcastle Figshare records 10.25405/ncl.34357551 and 10.25405/ncl.34340262, `eprints.ncl.ac.uk/249337` (403), the authors’ publication list, and the author PDF that uses the name in the abstract.

**Paper opened in full.** Paolo Missier and Jacek Cała. *Efficient Re-computation of Big Data Analytics Processes in the Presence of Changes: Computational Framework, Reference Architecture, and Applications.* Invited paper, 2019 IEEE International Congress on Big Data (BigData Congress), pp. 24–34. DOI: [10.1109/BigDataCongress.2019.00017](https://doi.org/10.1109/BigDataCongress.2019.00017). Text read: [http://homepages.cs.ncl.ac.uk/paolo.missier/doc/PID5953159.pdf](http://homepages.cs.ncl.ac.uk/paolo.missier/doc/PID5953159.pdf). The PDF is IEEE PDFeXpress certified. The Birmingham record confirms the venue and pages.

**Closest claim in that paper.** ReComp watches changes to inputs and reference datasets, estimates their impact on stored outcomes, and asks for a selective refresh. The two applications are CityCAT, a black-box flood executable wrapped so that files and provenance are visible, and SVI, a grey-box e-Science Central workflow over OMIM GeneMap and ClinVar. The paper says a completely black-box process is less open to optimisation. For SVI, partial workflow re-execution is left as future work; the function they implemented reruns the whole workflow with an updated configuration. Restart trees are cited to another paper and are not the result proved here.

**The 2018 article, not obtained.** Jacek Cała and Paolo Missier. *Selective and Recurring Re-computation of Big Data Analytics Tasks: Insights from a Genomics Case Study.* Big Data Research 13 (2018), 76–94. DOI: [10.1016/j.bdr.2018.06.001](https://doi.org/10.1016/j.bdr.2018.06.001). ScienceDirect is paywalled. The visible introduction names the ReComp meta-process, lists four steps (difference, scope, affected fragment, differential execution), and says re-computation is lossless in the sense that every outcome with non-zero impact is updated. The abstract’s case study is variant calling and clinical interpretation: 495 blind recomputations reduced to 71. Those sentences are all that was read.

**Difference from the DIAMOND property.** Both papers are about refreshing workflow outcomes after reference-data change. Neither text names DIAMOND. The 2019 applications are a hydraulic model and a variant-interpretation workflow. The lossless sentence in the 2018 introduction is a scope guarantee for that meta-process.

**Evidence.** Full text for the 2019 congress paper. Abstract plus the visible introduction for the 2018 journal article.

**Trust.** Provisional for the 2019 paper: a real IEEE congress, an invited framework paper, with adaptation effort and estimated avoided reruns rather than an output-equality experiment. The 2018 article stays unread beyond those pages, so it is not rated as established knowledge.

**Kill.** Unmet on both texts. ReComp owns selective recomputation of provenance-aware processes. That ownership does not meet the partition kill.

## iBLAST

**Citation.** Sajal Dash, Sarthok Rasique Rahman, Heather M. Hines, and Wu-chun Feng. *iBLAST: Incremental BLAST of new sequences via automated e-value correction.* PLoS ONE 16(4): e0249410, 22 April 2021. DOI: [10.1371/journal.pone.0249410](https://doi.org/10.1371/journal.pone.0249410). Text read: the PLoS ONE PDF.

**Closest claim.** Search the newly added sequences, correct E-values for the grown database, and merge. Karlin–Altschul E-values are recomputed. Spouge E-values are rescaled by n_total / n_part (equation 4). The merger keeps 2 × `max_target_seqs` so that NCBI’s list is still covered. In case study I, Table 2 and the blastp supplement show a 100% E-value match and a 100% hit match against NCBI BLAST, with the same hits in the same order, for blastn on growing nt and blastp on growing nr. The discussion also says iBLAST reports additional higher-scoring hits that NCBI misses. In case study II that extra set is 1.57% (13,171 of 837,942 top hits), which the authors attribute to `max_target_seqs`. Case II’s query split is load balance of queries against one database; they say those query shards do not need a statistics recomputation before the merge.

DIAMOND appears only as a sensitivity comparison (91.04%–99% on the datasets they cite) and as motivation for future wrappers. iBLAST’s own runs are NCBI BLAST.

**Difference from the DIAMOND property.** The equality is hit identity, hit order, and E-value identity for NCBI BLAST under database growth, together with a deliberate superset. The change model is append, plus a taxon-wise merge in case III. The output is assembled by iBLAST’s merger, and it is larger than NCBI’s pruned list. There is no unmodified DIAMOND, and no subject-shard experiment whose bytes match one unpartitioned DIAMOND run.

**Evidence.** Full text.

**Trust.** Trust for the BLAST growth result as stated, including the superset. The 100% figures are the case studies in the paper, and the same paper reports hits NCBI does not report.

**Kill.** Unmet. iBLAST owns growth-only E-value correction and a merged hit list. That ownership does not meet the partition kill.

## iSeqSearch

**Citation.** Hyunwoo Yoo, Mohammadsaleh Refahi, Robi Polikar, Bahrad A. Sokhansanj, James R. Brown, and Gail L. Rosen. *iSeqSearch: incremental protein search for iBlast/iMMSeqs2/iDiamond.* PeerJ 13:e19171, 28 April 2025. DOI: [10.7717/peerj.19171](https://doi.org/10.7717/peerj.19171). Text read: the PMC HTML of that article, PMC12045279, and Figure 2. The PeerJ PDF URL returned 403.

**Closest claim.** The iBLAST Spouge merge is applied to MMseqs2 and DIAMOND. Results are m8, or m8e with the database length on the first line. The database is Scope Astral, split into a query batch and nine growth batches. Tools run at their default parameters unless a limit is changed. The abstract says the incremental runs are nearly identical to the full runs, with Pearson correlation over 0.9, and that some incremental runs return more hits.

Figure 2, read from the image, and the caption agree on the paired cells: Kendall τ is 0.93 for iBlastp against Blastp and 0.85 for iDiamond against Diamond; Pearson is 0.97 for iBlastp against Blastp and 1 for iDiamond against Diamond. The next paragraph of the body states Kendall τ of 0.57 and 0.48 for those same pairs. Those two sentences contradict the figure and the caption. The figure is the measurement. The 0.48 sentence is not.

Table 1, for hits with E-value below 1e−5: Diamond with no limit averages 435.78 hits per query, iDiamond under default Diamond parameters averages 120.38, and Diamond at its default limit averages 22.14. The abstract’s “more hits” holds against the default limit and does not hold against the unlimited Diamond run.

**Difference from the DIAMOND property.** iDiamond is the closest system here, because it names DIAMOND and merges its m8 output. The merge rescales E-values outside the tool and publishes a different hit list from both the default run and the unlimited run. The experiment grows the database by batches. It does not shard one database and compare bytes with one unpartitioned DIAMOND invocation. The sections read do not analyse block cuts, seed masking, or neighbor windows.

**Evidence.** Full text of the PMC HTML, plus Figure 2.

**Trust.** Provisional. PeerJ published it, and the Pearson numbers are consistent across the abstract, the body, and the figure. The Kendall paragraph disagrees with its own figure, and the reported equality is correlation and hit overlap on a growth merge.

**Kill.** Unmet. iSeqSearch owns a Spouge rescale merge for DIAMOND m8 under database growth. That ownership does not meet the partition kill.

## What this check does not license

These papers already occupy top-k refill, ghost-cell halos, plugin incremental inputs, E-value repair at merge, selective workflow recomputation, and growth-only hit merges. A later partition design can use those techniques. It cannot present them as the source of byte-identical, partition-invariant output from unmodified DIAMOND, because that property is not in the texts read here.

Turcu, Nestorov, and Foster, DaWaK 2008, remains unread. GeStore cites it for the BLAST E-value correction. The citation is not a DIAMOND result, and this note does not judge its proof.
