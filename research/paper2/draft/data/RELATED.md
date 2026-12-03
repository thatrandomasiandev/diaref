# Related-work record

Read 2026-12-02. A cell with no source says "not stated." Page or section names are the references used for the paper table.

## iBLAST

Dash, Rahman, Hines, and Feng, PLoS ONE 16(4):e0249410 (2021). https://doi.org/10.1371/journal.pone.0249410

| Cell | Statement | Where |
|---|---|---|
| binary | An extension of the NCBI BLAST code. Python wrapper scripts sit around that extended code and call NCBI BLAST+ programs (`blastdbcmd`, `blastdbalias`, `blastp`, `blastn`) as black-box routines. | Section "iBLAST implementation" |
| guarantee | The fidelity study reports the same hits, in the same order, as NCBI BLAST, with a 100% e-value match and a 100% hit match (Table 2 and S4 Table). The same section also reports additional higher-scoring hits that command-line NCBI BLAST misses because `max_target_seqs` keeps an early set of hits. Case study II counts those missed hits as 1.57% (13,171 of 837,942). Same bytes are not stated. | Sections "Case study I: Method verification and performance" and "iBLAST finds better scoring hits that are missed by NCBI BLAST" |
| recomputed | The new search is only the newly added part of the database. E-values of the old result and of the incremental result are recomputed for the new database size, then the hit lists are merged. Deletion of sequences is not stated as a separate case. The abstract and the implementation section describe additions and the difference of database-file lists. | Abstract; section "iBLAST implementation" |
| evaluation | Case study I uses 100 nucleotide queries on `nt` and 100 protein queries on `nr`. Reported growth and speedup: blastn 40.8% and 34.0% growth, 2.93× and 3.03×; blastp 34.1% and 26.3% growth, 4.33× and 4.98× (Fig. 4). Case study II uses a gall-wasp transcriptome against `nr` after a 48% increase: 3.1×, 24,862 s versus 8,009 s. Absolute database sizes in letters or bytes are not stated. The stated rule is \((1+\delta)/\delta\). | Fig. 4; section "Case study II" |

## iSeqSearch

Yoo, Refahi, Polikar, Sokhansanj, Brown, and Rosen, PeerJ 13:e19171 (2025). https://doi.org/10.7717/peerj.19171

| Cell | Statement | Where |
|---|---|---|
| binary | Wrapped. The method is Python. The first step calls BLAST, MMseqs2, or DIAMOND with their default parameters. The second step is the authors' merge. The paper does not say those three binaries were modified. | Abstract; section "Materials & Methods" |
| guarantee | Statistics are corrected with the database length stored in the m8e header. Pearson correlation of e-values on overlapping hits is 0.97 for iBlastp against Blastp, and 1.0 for iMMseqs2 against MMseqs2 and for iDiamond against DIAMOND. Kendall tau of ranks is 0.57 for iBlastp against Blastp and 0.48 for iDiamond against DIAMOND (Fig. 2). More than 90% of the non-incremental hits appear among the incremental hits (supplementary Figs. 12–14). The incremental runs also return additional hits, and the e-values of incremental hits are larger (Fig. 1). Same bytes are not stated. | Results, Fig. 1 and Fig. 2 |
| recomputed | A search of the newly added batch, then a merge with the previous m8 or m8e file. The introduction says BLAST, MMseqs2, and DIAMOND do not themselves provide incremental search. MMseqs2's incremental mode is described there as clustering only. | Introduction; "Materials & Methods" |
| evaluation | SCOPe Astral, split into 10 batches. The first batch is the query. The other nine are added in order. Threads are 32. Table 1, e-value below \(10^{-5}\): DIAMOND with no hit limit 435.78 hits and 1,792 s; iDiamond after all batches 120.38 hits and 581 s; iDiamond per batch 73.29 hits and 73 s. The text says iDiamond is about 19 times faster than DIAMOND without a hit limit, iMMseqs2 about two times faster, and iBlastp about 16 times faster. The number of sequences in SCOPe Astral is not stated. | Table 1; Results |

## Top-\(k\) views

Yi, Yu, Yang, Xia, and Chen, ICDE 2003, pp. 189–200. https://doi.org/10.1109/ICDE.2003.1260792. The algorithm text below is the authors' ICDE/extended writeup at https://www.cse.ust.hk/~yike/topk/icde03.pdf, Section III.

| Cell | Statement | Where |
|---|---|---|
| binary | Not an aligner. | Title and abstract |
| guarantee | A materialized top-\(k\) view. It is not self-maintainable unless it holds every tuple of the base table. Same bytes of a search file are not stated. | Abstract |
| recomputed | When a deletion or an update drops the view below \(k\), a refill query reads the base table and restores the view, in the paper's algorithm up to some \(k_{\max}\ge k\). | Section III, the bad-update case and the refill operation |
| evaluation | The cost model is amortized work per base-table update. The abstract says appropriate \(k_{\max}\) gives orders-of-magnitude improvements over keeping only the top \(k\) or copying the whole table. No sequence database and no alignment speedup are stated. | Abstract; Section III.A |

## DIAMOND documentation

No incremental database-update command was found. https://github.com/bbuchfink/diamond/wiki/3.-Command-line-options and https://github.com/bbuchfink/diamond/wiki/6.-Distributed-computing, read 2026-12-02.

| Cell | Statement | Where |
|---|---|---|
| binary | The DIAMOND binary. An update wrapper is not stated. | Wiki "3. Command line options" |
| guarantee | Same version, same input, and same parameters are stated to produce identical results. Different `--block-size` values are stated not to produce completely identical results. An incremental-update guarantee is not stated. | Wiki "3. Command line options" (`--block-size`) and "4. Support & FAQ" item 8 |
| recomputed | Not stated as an update. `--multiprocessing --mp-recover` reruns unfinished work packages of one parallel job. It does not search a later release. | Wiki "6. Distributed computing" |
| evaluation | Not stated for an incremental update. | same pages |

## MMseqs2 `clusterupdate`

MMseqs2 User Guide, https://www.mmseqs.com/latest/userguide.pdf, "Updating a clustered database" (contents list this section on p. 21; the command is repeated under "Updating a clustering database using mmseqs clusterupdate," contents p. 35). Read 2026-12-02.

| Cell | Statement | Where |
|---|---|---|
| binary | The `mmseqs` binary. The guide does not describe a wrapper. | User guide, that section |
| guarantee | A clustering, with numeric identifiers kept for sequences that remain. Same search hits and same search bytes are not stated. | Same section |
| recomputed | New sequences are added to the clustering. Sequences absent from the new database are removed. A sequence that is not similar enough to an existing cluster becomes a new representative. The whole database is not reclustered from scratch. | Same section |
| evaluation | The guide's example trims a FASTA so that 19,000 sequences remain, by dropping 1,000. No speedup is stated. | Same section |

## BLAST+

NCBI BLAST FTP README, https://ftp.ncbi.nlm.nih.gov/blast/db/README, items 1 and 5 ("Incremental update is not available"; "There is no established incremental update scheme"). NCBI Bookshelf NBK62345, section "Database update," and NBK569850, "Get NCBI BLAST databases." Read 2026-12-02.

| Cell | Statement | Where |
|---|---|---|
| binary | `update_blastdb.pl` is a download script in the BLAST+ package. It does not wrap a search. | NBK569850; the script's own `NAME` line |
| guarantee | Not stated for search hits or search bytes. | README item 5 |
| recomputed | Not a search update. The script downloads preformatted volumes whose timestamp changed. The README says to download complete databases because sequences are also removed. | README items 1 and 5; NBK62345 "Database update" |
| evaluation | Not stated. | those pages |
