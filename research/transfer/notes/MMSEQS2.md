# MMseqs2 — source contract for exact ordered replay

Date of this note: 2026-11-18.

Question. Can unmodified MMseqs2 reproduce a full new-release search's exact ordered output bytes on a candidate subset, under a source-informed contract, by a dependency that is neither a pair-local score plus one database-size scalar nor a fixed window across neighboring records?

Verdict. **Reject.** Release 18's non-iterative protein search does not supply that dependency. With target splitting, iteration, and k-mer-list overflow forbidden, what remains is competitive truncation of pair-local prefilter scores (`--max-seqs`) plus one integer residue count inside the E-value. A byte-identical subset run under that restriction would be a second record-independent pin together with a top-k completeness obligation. It would not be a new mechanism. There is no `--db-size` flag in this release with which to pin the integer.

No MMseqs2 binary was compiled, installed, or run. No database was downloaded. No job was submitted. Line numbers below were read in the files listed in section 1. Files not opened are named in section 11.

## 1. Version, revision, URLs, date

Stable release, confirmed against the GitHub releases API on 2026-11-18: tag `18-8cc5c`, not a prerelease, published 2025-07-27T10:44:54Z. The tag object is commit `8cc5ce367b5638c4306c2d7cfc652dd099a4643f`, authored 2025-07-27T08:11:34Z, message "Merge pull request #769 from apcamargo/vtml200". Release page: https://github.com/soedinglab/MMseqs2/releases/tag/18-8cc5c. Commit: https://github.com/soedinglab/MMseqs2/commit/8cc5ce367b5638c4306c2d7cfc652dd099a4643f. Tree used for every source URL below: https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/

`mmseqs.com/latest/` listed binaries and `userguide.pdf` dated 14 Nov 2026. That tree is newer than the tag. It was not used as the contract. The PDF was not opened.

Labels used below: SOURCE-ESTABLISHED (this commit), DOCS-ONLY (README or an issue, not the executable), CONFIG-RESTRICTION, ENFORCEABLE-CHECK, FINITE-EVIDENCE, ASSUMPTION, ABSTRACT-ONLY where a paper was not the contract.

### Source files opened

Raw prefix: `https://raw.githubusercontent.com/soedinglab/MMseqs2/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/`

Read in full or in the regions cited:

- `README.md`
- `data/workflow/easysearch.sh`
- `data/workflow/blastp.sh`
- `data/workflow/blastpgp.sh`
- `data/workflow/iterativepp.sh`
- `data/workflow/linclust.sh` (workflow shell only; algorithm is the paper plus `src/workflow/Linclust.cpp` defaults)
- `data/workflow/taxonomy.sh` (not line-cited; taxonomy behavior is from `src/workflow/Taxonomy.cpp`)
- `data/workflow/clustering.sh` (not line-cited; clustering behavior is from `src/workflow/Cluster.cpp`)
- `src/workflow/Search.cpp`
- `src/workflow/EasySearch.cpp`
- `src/workflow/Linclust.cpp` (defaults and command setup)
- `src/workflow/Taxonomy.cpp` (defaults)
- `src/workflow/Cluster.cpp` (defaults and the cascaded workflow setup)
- `src/prefiltering/Prefiltering.cpp`
- `src/prefiltering/QueryMatcher.cpp`
- `src/prefiltering/QueryMatcher.h`
- `src/prefiltering/KmerGenerator.cpp`
- `src/prefiltering/KmerGenerator.h` (the similar-k-mer cap only)
- `src/prefiltering/IndexBuilder.cpp`
- `src/prefiltering/IndexTable.h` (`addKmerCount`, `addSequence`, `computeKmerSize`, `sortDBSeqLists`, `getDBSeqList`)
- `src/prefiltering/UngappedAlignment.cpp` (`computeScores` and the single-sequence diagonal score path)
- `src/prefiltering/SequenceLookup.cpp`
- `src/commons/Masker.cpp`
- `src/commons/Masker.h`
- `src/commons/Parameters.cpp` (parameter strings and `setDefaults`; not every command list)
- `src/commons/DBReader.cpp` (`getAminoAcidDBSize`, `sortIndex`, `getDbKey`, `getSeqLen` is in the header)
- `src/commons/DBReader.h` (`getSeqLen`, `getAminoAcidDBSize` declaration)
- `src/commons/DBWriter.cpp` (`close`, `mergeResults`)
- `src/util/createdb.cpp` (shuffle, mask warning, writer setup)
- `src/util/convertalignments.cpp` (default tabular format, header parse, writer loop)
- `src/alignment/Alignment.cpp`
- `src/alignment/Alignment.h` (only as included by the cpp; the early-abort fields are in the cpp)
- `src/alignment/EvalueComputation.h`
- `src/alignment/Matcher.cpp` (`getSWResult`, `resultToBuffer`, `compareHits` is in the header)
- `src/alignment/Matcher.h` (`compareHits`, `getSWResult` signature)

Downloaded and not used as evidence: `src/commons/DBConcat.cpp`, `src/commons/DBConcat.h`, `src/prefiltering/Main.cpp`, `src/prefiltering/Prefiltering.h`, `src/prefiltering/UngappedAlignment.h`, `src/util/mergedbs.cpp`, `src/util/splitdb.cpp`, `src/commons/Parameters.h` beyond field names seen while searching. `DBConcat` is a key-wise concatenation of two database files, not a residue window across records. That sentence is from the includes and the writer calls visible in a search of `DBConcat.cpp`, not from a full read.

### Docs and tracker opened

- README at the tag, URL above. DOCS-ONLY.
- Issue 653, open, 2023-01-09, still open as of the fetch: https://github.com/soedinglab/MMseqs2/issues/653. DOCS-ONLY / FINITE-EVIDENCE (user report, not a run of this tag).
- Issue 318, open, 2020-06-15: https://github.com/soedinglab/MMseqs2/issues/318. The thread's own resolution is a seed-matrix mismatch between `createindex` and `search`, not an order bug. DOCS-ONLY.
- GitHub issue search `repo:soedinglab/MMseqs2` for reproducibility / deterministic / split returned those issues among 307 hits. The search page was not treated as a complete literature review. No maintainer reproducibility guarantee was found.

The wiki HTML and `https://mmseqs.com/latest/userguide.pdf` were not opened. The tag README points at both. The PDF on that URL is a moving "latest" file, dated after this tag.

## 2. Role and workflow

The realistic update is a new UniRef, Swiss-Prot, ColabFold environmental database, or eggNOG-style member database: sequences are added, replaced, and deleted, and a downstream annotation file is expected to match the full search byte for byte. Provenance is the ordered file (query blocks, hit lines, E-values, bit scores, identities), not a similar hit list. `mmseqs databases` can fetch UniProtKB/Swiss-Prot (README). The same release note says databases produced by the `databases` module are now GPU-compatible and "might slightly alter search/clustering results since the sequence order was changed." That sentence is DOCS-ONLY and is consistent with the source below; it is not itself a proof of which stage moves.

Non-iterative protein path, SOURCE-ESTABLISHED:

- `easy-search` (`src/workflow/EasySearch.cpp`, `data/workflow/easysearch.sh`) runs `createdb` on the query with shuffle forced off, `createdb` on a FASTA target with the default shuffle, then `search`, then `convertalis`. `summarizeresult` runs only if greedy best-hit mode is on. Default `greedyBestHits` is false (`Parameters.cpp` `setDefaults`).
- `search` for amino-acid query and target (`src/workflow/Search.cpp`) writes `blastp.sh`. With the default one sensitivity step it runs `prefilter` then `align` against the full target database (`data/workflow/blastp.sh`). `setSearchDefaults` sets sensitivity 5.7, E-value threshold 0.001, alignment mode score-and-coverage, spaced k-mers on.
- `convertalis` prints the alignment database. Default format is BLAST tabular: `query,target,fident,alnlen,mismatch,gapopen,qstart,qend,tstart,tend,evalue,bits` (`Parameters.cpp` `setDefaults`).

`easy-search` forces alignment mode to score, coverage, and sequence identity (`EasySearch.cpp`). The README says default `easy-search` sequence identity is identical residues over alignment length, while default `search` estimates identity. Those two commands do not promise the same identity column.

## 3. Distinct mechanism

There isn't a third one.

What the prefilter actually computes, for an amino-acid query against an amino-acid target, one index, no overflow:

1. **Similar k-mers are a property of the query k-mer, the seed matrix, and a sensitivity threshold.** `KmerGenerator::generateKmerList` enumerates substitution-matrix neighbors at or above a score cutoff. The cutoff is `getKmerThreshold` (`Prefiltering.cpp`): for a sequence search and k of 5, 6, or 7, a fixed base minus sensitivity times a fixed slope, unless `--k-score` is set. Default `--k-score` is `INT_MAX`, so the formula is used. The formula does not read database k-mer counts. The generator stops at `MAX_KMER_RESULT_SIZE` (`KmerGenerator.h`, 262144×32). That cap is per query k-mer. It does not look at other records.
2. **The target index stores exact k-mers of each entry that pass a diagonal self-score test.** For amino-acid versus amino-acid, `takeOnlyBestKmer` is false unless `--exact-kmer-matching 1` (`Prefiltering.cpp`). `IndexBuilder` then calls `addKmerCount` / `addSequence`, which skip a k-mer whose sum of substitution-matrix identity scores is below the k-mer threshold. That test uses the k-mer's own letters. A commented block in `IndexBuilder.cpp` would have dropped k-mers present in more than 0.005 of sequences. It is inside a comment, under a TODO about not harming large families. It does not run.
3. **Masking is one sequence at a time.** `IndexBuilder` calls `Masker::maskSequence` on the mapped entry. `Masker::maskSequence` calls `tantan::maskSequences` on `[numSequence, numSequence + L)`. `createdb` turns masking off unless `--createdb-mode` is the GPU mode (`createdb.cpp`: it warns and sets mask mode false). Search-time masking is the prefilter index, per entry. `lib/tantan/tantan.cpp` was not opened, so this is the call boundary, not a proof of tantan's internals.
4. **Entries are separate.** `SequenceLookup::addSequence` copies `L` residues at that entry's offset. `getSequence` returns `offsets[id+1] - offsets[id]`. k-mer insertion walks `hasNextKmer` on a `Sequence` mapped with that entry's length (`IndexTable.h` `addSequence`). `Sequence.cpp` was not opened. Nothing in the index builder concatenates two FASTA records into one k-mer.
5. **The diagonal score of a kept target is computed from that target and the query.** Ungapped scoring uses the query profile (query letters plus query composition bias) and one database sequence (`UngappedAlignment`). Query composition bias is `SubstitutionMatrix::calcLocalAaBiasCorrection` on the query (`QueryMatcher.cpp`). Default composition-bias correction is on (`Parameters.cpp`). The prefilter seed matrix is VTML80 with bit factor 8 and score bias −0.2; the ungapped matrix is BLOSUM62 with bit factor 2 and the same −0.2 (`Prefiltering.cpp` amino-acid arm; defaults in `setDefaults`). `SubstitutionMatrix.cpp` was not opened; the bias value passed in is source-established.
6. **Which targets survive is competitive.** `QueryMatcher::computeScoreThreshold` walks the score histogram from the top until the cumulative count reaches `maxHitsPerQuery`. `getResult` then keeps hits at or above that threshold and stops at `maxHitsPerQuery` (`QueryMatcher.cpp`). `--max-seqs` is that cap. The parameter text says it is the maximum number of results allowed to pass the prefilter and that it affects sensitivity (`Parameters.cpp`). Default is 300. Default minimum ungapped score is 15, and the adaptive threshold is at least that floor. This is top-k on the prefilter scores present in the index that was built. Other targets change the threshold and therefore change membership. They do not, on this path, change the diagonal score of a pair that was fully scored.
7. **Target splitting changes that top-k.** If the index does not fit in the memory limit, `setupSplit` forces target-database splits and replaces `maxResListLen` with `maxResListLen/split + 4*sqrt(maxResListLen/split)` (`Prefiltering.cpp`). `mergeTargetSplits` concatenates the per-split hit lists and sorts by `compareHitsByScoreAndId`. It does not reapply the original `--max-seqs`. The merged prefilter list is not the unsplit top-300. k can also change: `IndexTable::computeKmerSize` returns 6 below 3,350,000,000 residues and 7 at or above that, and under a target split the residue count passed in is the full count divided by the split count. `--split-memory-limit` default 0 is documented in the parameter string as all available system memory. `Util::computeMemory` was not opened. README: splitting "will increase the runtime slightly." It does not say the hit set is unchanged. Issue 653 reports E-values and, in a second comment, about 20% fewer hits when a database is split and the parts are combined. That issue was not re-run here.
8. **Coverage mode is pair-local.** `--cov-mode` compares query coverage, target coverage, or lengths (`Alignment::checkCriteria`, and a length pre-check in `Prefiltering.cpp` when coverage threshold is positive). Default coverage threshold is 0, so the prefilter length check does not drop hits. Coverage does not look at a neighbor record. It also does not backfill a prefilter slot after a length failure: the top-k is chosen first.
9. **Once a pair is aligned, amino-acid Smith-Waterman does not take the prefilter diagonal.** `Matcher::getSWResult` passes the diagonal into the nucleotide aligner only. The amino-acid arm calls `ssw_align` on that target sequence, the gap costs, the coverage arguments, and the E-value object (`Matcher.cpp`). `StripedSmithWaterman.cpp` was not opened. The call does not pass another target. Default gap open/extend for amino acids is 11/1. Default alignment `--score-bias` is 0. Those defaults match the hardcoded gapped BLOSUM62 ALP block in `EvalueComputation.h`. A non-default gap pair falls through to `initGapped` with seed 42 and a 60 second cap. `lib/alp` was not opened.
10. **The E-value's database integer is the opened target database's residue count.** `Alignment::run` constructs `EvalueComputation(tdbr->getAminoAcidDBSize(), ...)`. For a normal sequence database, `getAminoAcidDBSize` returns `dataSize - 2 * size` (`DBReader.cpp`), with the comment that this removes the newline and the null byte per entry. `size` is the entry count. It is not a second statistical factor. It corrects separators so the integer is a residue count. `area()` then uses that integer (`EvalueComputation.h`). Bit score uses lambda and K only (`computeBitScore`). Acceptance is `res.eval <= evalThr` (`checkCriteria`). Default threshold 0.001. Changing the opened database changes E-values and can change which alignments pass, even when the raw score is unchanged.
11. **`--db-size` is absent.** A search of `Parameters.cpp` finds no `db-size` and no `dbsize`. Issue 653 asks for a HMMER-style constant database size. The workflow does not grow one. The integer is whatever target database `align` opens. In `blastp.sh` that is the full target, not a prefilter split. Splits change which pairs are aligned. They do not, in this workflow, replace the residue count with the split's residue count.
12. **Early abort is off by default and is order-dependent when it is on.** The align loop stops when accepted hits reach `--max-accept` or consecutive rejections reach `--max-rejected` (`Alignment.cpp`: a rejection increments the counter; an acceptance clears it). Both default to `INT_MAX`. The prefilter list order is the order those counters walk. Turning them on makes survival depend on which higher-scoring hits were emitted first.
13. **Flat output order follows thread files.** `DBWriter::mergeResults` concatenates per-thread data files in thread index order. It sorts the index when asked; it does not rewrite the data file into key order. `convertalis` iterates with `LINEAR_ACCCESS`, which maps iteration to data-file offset (`DBReader.cpp`), and the loop is `schedule(dynamic, 10)`. With `--threads 1` there is one file and the loop is sequential. With more threads, query-block order in the m8 file is the order of those thread files.

Default tabular bytes (`convertalignments.cpp`, format BLAST-tab, empty custom column list): identity `%1.3f`, E-value `%.2E`, bit score `%d`. The bit score stored by `resultToBuffer` is `int(bitScore + 0.5)`. The E-value is stored as `%.3E` and parsed back before `convertalis` prints `%.2E`. Query and target names are `Util::parseFastaHeader` on each entry's own header. Custom `--format-output` prints E-value and identity through `SSTR`, which is a different formatter. `qseqid` as a column name is the `query` field, the accession parsed from that query's header.

Threads and the machine. Posting lists are sorted by id and position after the parallel index fill (`sortDBSeqLists`), so the index itself is not left in thread-race order. `QueryMatcher::initDiagonalMatcher` still selects a `CacheFriendlyOperations` width from `Util::getL2CacheSize()`. That implementation was not opened. Same source does not imply same bytes across the AVX2, SSE4.1, SSE2, and ARM binaries shipped in the release.

## 4. Why TARE and iSeqSearch do not already solve exact replay

TARE's HMMER pin sets one database-size scalar (`-Z`) so that a pair-local statistical score stays put. MMseqs2's E-value has the same shape, and this release does not expose the scalar. Opening the full target database at `align` time is the only pin, and it does nothing to the prefilter's `--max-seqs` decision, which is not an E-value. A subset prefilter recomputes the top-k against the subset. Pinning the residue count afterwards reprints E-values for whatever pairs the subset prefilter emitted.

iSeqSearch (section 12) merges previous m8 output with a search of the new sequences and rescales E-values with Spouge's statistic, storing a database length in an m8e header. That is a growth merge of already emitted hits. It is the same family as iBLAST. The paper's measured claim is concordance and, in places, extra hits. It does not produce the ordered bytes of a full MMseqs2 run, and it does not see prefilter scores for sequences that were never hits. MMseqs2's own `clusterupdate` updates a clustering. `iterativepp.sh` is a profile-profile search. Neither is this replay.

## 5. New Halo capability exercised, or not

Not exercised as a new capability. Halo already has the two pieces this contract would use: a candidate set that must contain the true top-k of fixed pair scores, and a pinned global used at reprint time. MMseqs2 adds no neighbor-byte dependence of the DIAMOND kind, and no live database-wide k-mer frequency threshold. The commented frequency filter would have been a real third dependence. It is not in the binary.

What Halo would newly have to refuse, if this tool were wrapped, is operational rather than a new replay rule: target split occurred, the prefilter reported a diagonal overflow, iterations or sensitivity steps are above 1, threads are above 1, or `align` was pointed at a database whose `dataSize - 2*size` differs from the full release. Refusal is not a mechanism.

## 6. Layered findings

| Finding | Label |
| --- | --- |
| Tag `18-8cc5c` at `8cc5ce367b5638c4306c2d7cfc652dd099a4643f`, 2025-07-27, is the current stable release | SOURCE-ESTABLISHED |
| Non-iterative amino-acid `search` is `prefilter` then `align` on the full target; `easy-search` adds `createdb` and `convertalis` | SOURCE-ESTABLISHED |
| Similar-k-mer lists and the decision to index a target k-mer use a sensitivity or `--k-score` threshold and the matrix, not a database k-mer count | SOURCE-ESTABLISHED |
| The k-mer selectivity filter that would drop frequent k-mers is commented out in `IndexBuilder.cpp` | SOURCE-ESTABLISHED |
| Tantan and the repeat masker are invoked on one entry's `[0, L)` | SOURCE-ESTABLISHED at the call. `tantan.cpp` not opened |
| k-mers are generated inside one mapped entry; `SequenceLookup` returns one offset span | SOURCE-ESTABLISHED for the lookup span. `Sequence::hasNextKmer` not opened |
| Prefilter acceptance is a hard cap at `--max-seqs` after an adaptive score threshold, floored by `--min-ungapped-score` | SOURCE-ESTABLISHED |
| `--max-seqs` is prefilter truncation. The aligner writes every alignment that passes E-value, identity, coverage, and length, unless `--max-accept` or `--max-rejected` stops the walk | SOURCE-ESTABLISHED |
| Those two stop conditions default to `INT_MAX`. When set, they are consecutive-rejection and accept-count stops in prefilter-list order | SOURCE-ESTABLISHED |
| Target split reduces the per-split cap and the merge does not restore the unsplit top-k. k can flip at 3.35e9 residues, and the split path divides the residue count first | SOURCE-ESTABLISHED |
| `--cov-mode` filters by that pair's lengths and alignment coverage | SOURCE-ESTABLISHED |
| Amino-acid gapped alignment of a selected pair calls Smith-Waterman on that pair. The prefilter diagonal is not an argument of that call | SOURCE-ESTABLISHED at the call. `StripedSmithWaterman.cpp` not opened |
| E-value database size is `dataSize - 2 * entryCount` of the target database opened by `align`. No `--db-size` parameter exists | SOURCE-ESTABLISHED |
| Bit score does not use that integer. Default BLAST-tab prints E-value `%.2E` and bit score as an integer | SOURCE-ESTABLISHED |
| Default gaps 11/1 and BLOSUM62 use the hardcoded ALP block. Other gaps call a timed ALP fit | SOURCE-ESTABLISHED for the branch. `lib/alp` not opened |
| Flat m8 order is per-thread file concatenation. `--threads 1` is a single sequential file | SOURCE-ESTABLISHED |
| Diagonal-matcher width follows L2 cache size | SOURCE-ESTABLISHED for the selection. Equality of widths not read |
| A posting list that still does not fit after the overflow flush `goto`s out of the rest of the query's k-mers (`QueryMatcher.cpp`) | SOURCE-ESTABLISHED. This can change later pairs' scores. The buffer is `max(1000000, sequenceCount) * 2` |
| `--num-iterations > 1` replaces the query with `result2profile` of the previous hit list (`blastpgp.sh`) | SOURCE-ESTABLISHED. Unsupported mode |
| Sensitivity steps above 1 re-search queries with fewer than two hits (`blastp.sh`, `awk '$3 < 2'`) | SOURCE-ESTABLISHED. Default `sensSteps` is 1 |
| Issue 653: split searches change E-values and a commenter saw fewer hits; they asked for a `-Z`-like switch | DOCS-ONLY / FINITE-EVIDENCE. Not re-run on this tag |
| Release note: `databases`-module order change can alter results | DOCS-ONLY |
| Tie order inside one prefilter score, after `CacheFriendlyOperations`, is a pure function of the pair | ASSUMPTION. The histogram cap is source-established; the emit order inside a tie is not, because that file was not opened |
| Same ISA binary and same L2-selected width produce the same diagonal scores | ASSUMPTION |

## 7. Usual command versus restricted command

Usual `easy-search` / `search` on a UniRef- or ColabFold-sized target: sensitivity 5.7, `--max-seqs 300`, mask on, composition bias on, VTML80 seeds, BLOSUM62 alignment, gaps 11/1, `--threads` equal to the machine, `--split 0`, `--split-memory-limit 0`. The run may target-split. k may be 6 or 7. The m8 order follows thread files. E-values use the full target's residue count. That command is not a contract.

Restricted command, still the unmodified binary, amino-acid, one sensitivity step, no GPU:

- `--num-iterations 1`, and the default single sensitivity step
- `--split 1`, and the log must not say a target split was required
- `--threads 1` on `prefilter`, `align`, and `convertalis`
- `--max-accept` and `--max-rejected` left at `INT_MAX`
- `--gpu 0` so the prefilter stays the k-mer prefilter (`Search.cpp` switches GPU runs to the ungapped prefilter)
- default `--format-mode` BLAST-tab, not a custom `--format-output`
- default gap 11/1, default matrices, `--alignment-mode` the gapped mode the workflow already sets
- prefilter log overflow count is zero
- `align` opens a target database with the same `dataSize - 2*size` as the full release, which means the full database file, not a subset file
- same release binary, same ISA build

CONFIG-RESTRICTION. This restriction makes the full search a single-index top-k plus a residue-count E-value. It does not make a subset prefilter equal the full prefilter.

## 8. Gates

**(1) Complete candidates.** Fail for a general edit/delete release. Membership is the prefilter top-k of pair-local scores, floored at the minimum ungapped score (default 15). Sequences that were not previous hits can enter when a better competitor is removed or lowered. The hit cache does not contain them. An additions-only release is narrower: the threshold can only rise, so new members come from the added sequences, and previous members can only fall out. That is still a candidate-completeness problem the cache of old hits plus a search of new sequences does not state correctly, because the ranking key is the prefilter score, which the m8 file does not store. ENFORCEABLE-CHECK of "the candidate file contains the true top-k" requires those scores, which the usual output does not have.

**(2) Context and state.** For one pair that was fully scored and not overflowed: the query sequence, that target sequence, VTML80 and BLOSUM62 as above, k, sensitivity or `--k-score`, mask probability (default 0.9), query composition bias, and the full-database residue count at `align`. Not a window of neighboring raw bytes. Iterative search replaces this with a profile built from many targets. Out of the restricted contract.

**(3) Exact ordered bytes.** Not shown. The formatter and the `--threads 1` writer order are source-established. No search was run. Cross-binary and cross-L2 equality is an assumption. Default BLAST-tab can match only if the prefilter membership matches and `align` saw the same residue count.

**(4) Enforceable refusal.** Yes, as a wrapper around the unmodified binary, and only as a refusal. Refuse if the command is not the restricted command, if the prefilter log shows a split count above 1 or a nonzero overflow count, if `align`'s target database residue count differs from the full release, or if the module is `taxonomy`, `linclust`, `cluster`, `easy-taxonomy`, `easy-linclust`, or `easy-cluster`. The check does not repair the output.

**(5) Useful evaluation.** A byte-identity pilot under the restricted command would retest top-k completeness and a residue-count pin. It would not measure a new dependency. That pilot is not worth qualifying as a Halo result.

## 9. Obvious-replay failure mode

Cache hits on unchanged sequences, search only the new sequences, pin the database size, take the top `--max-seqs` of the union.

Failure, in order:

- There is nothing to pin. A subset database passed to `align` has a different `dataSize - 2*size`. Every E-value moves. Pairs near 0.001 appear or disappear. Passing the full database to `align` pins the integer and still leaves the prefilter wrong.
- The prefilter top-k was computed on each piece separately. The union of "old m8 hits" and "hits against new sequences" is not the top-k of prefilter scores on the full new database. Deletions and edits lower the threshold and pull in unchanged sequences that were never cached. Additions raise it and drop old hits, but the survivors must be re-ranked by the prefilter score, which the cached m8 does not contain.
- `--max-seqs` is applied before alignment. Sorting the union by E-value or bit score and cutting at 300 answers a different question than the prefilter cap. A pair the prefilter never emitted cannot be voted back in. A pair inside the prefilter list can lose an E-value sort to a different pair and still have been required for the prefilter's own list.
- If the full search target-split, its hit set was not the unsplit top-k. Matching that run requires reproducing the split boundaries, which move with memory, thread count, and database order. That is not a pin.

## 10. Qualify, boundary, or reject, and the kill condition

**Reject.**

The prefilter drops pairs because other targets outrank them. That is top-k. Narrowing to `--split 1` removes the split approximation and leaves the top-k in place. It should not be widened into a replay project.

The prefilter does not drop pairs because of a live global k-mer frequency. The frequency filter is commented out. The overflow path can still abandon the rest of a query when one posting list exceeds the buffer, and that list is long because the k-mer occurs in many targets. Treat a nonzero overflow count as a refusal boundary for that run. Do not build a frequency-replay around it.

Use MMseqs2 as a refusal boundary only in the operational sense: if a pipeline asks Halo for exact MMseqs2 bytes, refuse. Do not qualify a restricted contract as the next mechanism.

Kill condition for reopening. One unsplit, zero-overflow, `--threads 1` protein search in which adding an unrelated sequence changes the diagonal score of an unchanged pair, or changes the ordered bytes of a pair that remains inside the top-k after the residue count is held by opening the same full target at `align`. That result would kill the pair-local reading. It was not run. A clean byte match under the restricted contract would not reopen the question: it would confirm the pin-plus-top-k reading.

## 11. Unresolved source questions

Not opened, so not claimed:

- `Sequence.cpp`, in particular `hasNextKmer` and whether a spaced pattern can read past `L`. Callers pass one entry's length.
- `lib/tantan/tantan.cpp`. The masker passes one interval.
- `StripedSmithWaterman.cpp`. Amino-acid `getSWResult` does not pass the diagonal or a third sequence; the function body was not read.
- `CacheFriendlyOperations.cpp`. Tie order and equality across L2 widths are unresolved.
- `SubstitutionMatrix.cpp`. Background frequencies are whatever that constructor loads from VTML80 and BLOSUM62. They are not computed in `IndexBuilder`. The release note's lambda calculator for custom matrices was not traced.
- `lib/alp`. Determinism of non-default gap parameters under the 60 second cap is unresolved. Default 11/1 uses the table.
- `Util::computeMemory` and `Util::getL2CacheSize`.
- The live user guide PDF and the wiki body.
- The Nature Biotechnology 2017 PDF. The open text actually read is the 2016 preprint named in section 12.
- Whether `SORT_PARALLEL` on unique database keys is deterministic. Unique keys have one sorted order if the comparator is a strict order. The sort implementation was not opened.

## 12. Papers, ratings, what not to reinvent

**Steinegger and Söding, Nature Biotechnology 2017.** Martin Steinegger and Johannes Söding, "MMseqs2 enables sensitive protein sequence searching for the analysis of massive data sets," *Nature Biotechnology* 35:1026–1028 (2017), doi:10.1038/nbt.3988. Citation confirmed from the tag README and from doi.org. **Trust** as the paper that introduced the tool. The full text opened here is the preprint lineage, bioRxiv 10.1101/079681v1, https://www.biorxiv.org/content/10.1101/079681v1.full, not the typeset correspondence. The preprint describes three stages (similar k-mers, ungapped diagonal scores, striped Smith-Waterman), a sensitivity-set similar-k-mer threshold, and database splits merged across machines. It describes a double-hit k-mer test and k = 7. Release 18's prefilter sums diagonal scores, chooses k = 6 or 7 from the residue count, and caps by `--max-seqs`. Do not treat the 2016 inner loop as the contract for this binary. Do not reinvent the similar-k-mer prefilter.

**Steinegger and Söding, Nature Communications 2018.** Martin Steinegger and Johannes Söding, "Clustering huge protein sequence sets in linear time," *Nature Communications* 9:2542 (2018), doi:10.1038/s41467-018-04964-5, PMC6026198, https://pmc.ncbi.nlm.nih.gov/articles/PMC6026198/. **Trust.** Read: abstract, introduction, and the Linclust overview. Linclust picks a fixed number of hashed k-mers per sequence, sorts them, aligns sequences only to a center sequence, then greedily clusters. That is a different algorithm from `search`. `linclust`, `easy-linclust`, and cascaded `cluster` are the wrong commands for ordered search bytes. `Cluster.cpp` in this release defaults to a cascaded clustering workflow (coverage 0.8, `--max-seqs` 20, three steps when sensitivity is high). Do not reinvent Linclust, and do not cite it as a search-replay method.

**Mirdita, Steinegger, and Söding, Bioinformatics 2019.** Milot Mirdita, Martin Steinegger, and Johannes Söding, "MMseqs2 desktop and local web server app for fast, interactive sequence searches," *Bioinformatics* 35(16):2856–2858 (2019), doi:10.1093/bioinformatics/bty1057, https://academic.oup.com/bioinformatics/article/35/16/2856/5280135. **Trust** for the claim it makes: a desktop and web app that memory-maps a precomputed prefilter index so interactive searches avoid startup cost, including iterative and profile searches. Read: abstract through the results setup. It is not a result about subset byte identity. The tag README cites this DOI. Do not reinvent the precomputed-index server.

**iSeqSearch.** Hyunwoo Yoo, Mohammadsaleh Refahi, Robi Polikar, Bahrad A. Sokhansanj, James R. Brown, and Gail L. Rosen, "iSeqSearch: incremental protein search for iBlast/iMMSeqs2/iDiamond," *PeerJ* 13:e19171 (2025), published 2025-04-28, doi:10.7717/peerj.19171, https://peerj.com/articles/19171/. Code linked by the paper: https://github.com/EESI/Incremental-Protein-Search. **Provisional.** Peer-reviewed, but the evaluation is concordance on a SCOPe Astral growth partition, not an exact-output audit, and not a systems venue. Their claim, from the abstract and results text that was fetched: iMMseqs2 and iDiamond "perform nearly identical" to MMseqs2 and DIAMOND; ranking comparisons such as Pearson correlation show concordance over 0.9; in some cases the incremental merge "provides more hits" than the conventional full search. Methods: default MMseqs2 parameters except thread count 32, SCOPe Astral split into growth batches, Spouge statistics taken from iBlast, database length stored as the first line of an m8e file so E-values can be rescaled at merge. They also say MMseqs2 has no native incremental search, and that its incremental support is clustering. Do not call iSeqSearch approximate as a blanket. Do not upgrade "nearly identical," correlation above 0.9, or extra hits into exact ordered bytes. Do not reinvent the Spouge m8 merge.

No other official reproducibility paper was found. The source comment on target-split caps, issue 653, and the release note on sequence order are the record. Do not invent a sensitivity-versus-split theorem from the 2017 paper.

What not to reinvent: the k-mer prefilter, Linclust, the desktop index server, or an m8 rescale-and-merge. The gap those do not fill, exact ordered bytes of a full search from a candidate subset, is not filled by wrapping this binary either.
