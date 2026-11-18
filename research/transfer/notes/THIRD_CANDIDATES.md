# Third tool for Halo: LAST, Kraken 2, Lambda3

Date accessed: 2026-11-18.

This note chooses one further tool beside DIAMOND, BLAST+, and MMseqs2. The slot has to be a distinct dependency in `P = J ∘ F ∘ L ∘ T` (transform, then layout, then filter/compute, then serialization). It may be a successful transfer or a refusal boundary. Nothing here was compiled, installed, executed, or timed. No database was downloaded. Line numbers below are lines in the files fetched at the stated tag or commit. Files that were only scanned for symbols are marked as partial reads.

Halo's claim, as read from `outline.md` and `research/DESIGN.md` in the Halo tree on this date, is byte-identical ordered alignment rows for an unmodified aligner, with a file-order neighbor halo where the dependency is a bounded window, a scalar database-size pin where the dependency is a search-space size, and a refusal where the dependency is unbounded. This note does not re-argue DIAMOND, BLAST+, or MMseqs2.

VSEARCH was not surveyed. All three repositories were present, their licenses did not block reading, and each tool has a real global step. The replacement condition was not met.

## How to read the labels

- SOURCE-ESTABLISHED: the cited file at the cited revision contains the behavior.
- DOCS-ONLY: a manual states it; the corresponding source lines were not the thing read.
- CONFIG-RESTRICTION: a supported flag changes the contract. The restricted command is different evidence from the usual command.
- ENFORCEABLE-CHECK: a wrapper can refuse from the command and the bytes, without seeing the index.
- FINITE-EVIDENCE: a matching sample would not prove the contract.
- ASSUMPTION: a step this reading did not close.

## Papers read, and papers not read

PubMed records were fetched from NCBI E-utilities on 2026-11-18. Journal pages were read as search extracts of the HTML, not as downloaded PDFs. No speed or accuracy number from any paper is used.

| Paper | Record opened | Rating | Why |
|---|---|---|---|
| Kiełbasa SM, Wan R, Sato K, Horton P, Frith MC. Adaptive seeds tame genomic sequence comparison. *Genome Research* 2011 Mar; 21(3):487–93. doi:10.1101/gr.113985.110. PMC3044862. PubMed 21209072. | PubMed summary, and the PMC HTML extract that states the definition and the suffix-array search | trust, for the seed definition | The definition is specific, the venue is *Genome Research*, and tag 1654 still implements it. The benchmark figures were not re-read and are not used. |
| Wood DE, Lu J, Langmead B. Improved metagenomic analysis with Kraken 2. *Genome Biology* 2019 Nov 28; 20(1):257. doi:10.1186/s13059-019-1891-0. PMC6883579. PubMed 31779668. | PubMed summary, and the *Genome Biology* HTML extract covering the compact hash table, minimizers, LCA update, and the statement that read classification follows Kraken 1 | trust, for that mechanism | The extract matches `SetMinimizerLCA` and the compact-hash probe in v2.17.1. The accuracy tables were not re-read. v2.17.1 is six years later than the paper; the survey below is the source, with the paper as the original statement. |
| Hauswedell H, Hetzel S, Gottlieb SG, Kretzmer H, Meissner A, Reinert K. Lambda3: homology search for protein, nucleotide, and bisulfite-converted sequences. *Bioinformatics* 2024 Mar 4; 40(3):btae097. doi:10.1093/bioinformatics/btae097. PMC10955267. PubMed 38485699. | PubMed summary (author list includes Reinert; the HTML extract's byline was shorter), and the Oxford HTML extract that describes FM-index seeding, adaptive elongation, and e-values from database size | provisional as a paper; the mechanism below is source-established | Tool paper. The seeding paragraph matches the source. The benchmark section was not audited and is not used. |

Not opened, so not used as evidence: the 2014 Lambda paper; the 2017 LAST-TRAIN paper listed in `doc/last-papers.rst`; the Kraken 1 paper; Csurös 2004, Kurtz et al. 2004, and Ohlebusch and Kurtz 2008, which the 2011 paper names as prior variable-length or rare-match ideas. `doc/last-papers.rst` on `main` was opened only as LAST's own citation list.

Nearby work, not re-read in this pass, and not restated beyond the constraint for this note: iBLAST (Dash et al., *PLoS ONE* 2021) reports matching hits and E-values in growth experiments and can also report extra hits. iSeqSearch (Yoo et al., *PeerJ* 2025) evaluates similarity and concordance. GeStore (Pedersen, Willassen, and Bongo, Euro-Par workshops 2014) generates incremental inputs for unmodified tools. None of those is a per-word occurrence pin for LAST.

## 1. LAST

### Revision and what was opened

- Version tag: `1654`.
- Commit attached to that tag by the GitLab tags API: `88fbaf6fb611fa191f7c05df70f148f2951237c9`, authored 2026-08-03. The same API record gives tag target `6356bf07d508607204d597eb5b7fcb8b38bd2be4`. Source URLs below use the ref `1654`.
- Repository: https://gitlab.com/mcfrith/last
- SOURCE, ref `1654`:
  - `src/LastalArguments.hh` (full)
  - `src/LastalArguments.cc` (constructor, option help, `-m`/`-l`/`-L` cases, the default that sets the gapless cap from `m`)
  - `src/LastdbArguments.hh` and `src/LastdbArguments.cc` (volume-size default only)
  - `src/SubsetSuffixArray.hh` (class comment and `match` declaration)
  - `src/SubsetSuffixArraySearch.cc` (`SubsetSuffixArray::match`)
  - `src/lastal.cc` (the `sa.match` call, `evaluer.setSearchSpace`, `writeHeader` call site; the file is 1820 lines and was not read end to end)
  - `src/MultiSequence.hh` (concatenation and delimiter pads)
  - `src/MultiSequence.cc` (pad initialization lines only)
  - `src/lastdb.cc` (volume file names and the delimiter scan; not end to end)
- DOCS, ref `1654`: `doc/lastdb.rst`, `doc/last-evalues.rst`.
- DOCS, GitLab `main` on this date, not diffed against tag `1654`: `doc/lastal.rst`, `doc/last-train.rst`, `doc/last-papers.rst`. Where the tag-1654 help text and `main`'s `lastal.rst` agree, the source is the authority.

No `LICENSE` file was opened. The source files that were fetched carry Martin Frith's copyright header and were readable. Reading was not blocked.

### What the default search actually does

SOURCE-ESTABLISHED. `LastalArguments::LastalArguments` at tag 1654 initializes `minHitDepth(1)`, `maxHitDepth(-1)`, `oneHitMultiplicity(10)`. The help text in that file prints `-m` as maximum initial matches per query position, `-l` as minimum length, and `-L` as maximum length with default infinity. `maxHitDepth(-1)` is the size_t sentinel the search treats as unbounded: `SubsetSuffixArraySearch.cc` tests `maxDepth + 1 == 0`.

`lastal.cc` calls

`sa.match(beg, end, qryPtr, dis.a, seedNum, args.oneHitMultiplicity, args.minHitDepth, args.maxHitDepth)`.

`SubsetSuffixArray::match` lengthens while `end - beg > maxHits` and `depth < maxDepth`. `end - beg` is the suffix-array interval: the number of matches of the current depth in the indexed text. The header comment on `match` states the same rule: smallest match with at most `maxHits` matches and depth at least `minDepth`, or else depth `maxDepth`. This is the 2011 definition, with `f = 10` unless `-m` is set.

The indexed text is the concatenated reference. `MultiSequence.hh` says sequences are concatenated with delimiter pads. `SubsetSuffixArray.hh` says the subset `DELIMITER` matches nothing. `match` stops and returns an empty interval when the query letter maps to `DELIMITER`. A seed does not continue into the next FASTA record. File-order neighbors are separated from the focal record by that delimiter. Their bytes are not the counts.

Counts are counts in the volume. `lastdb` writes a distinct base name per volume (`lastdb.cc`). Default `-s` is unlimited (`LastdbArguments.cc` help: "volume size (default: unlimited)", `volumeSize(-1)`). `doc/lastal.rst` on `main` says that if lastdb split the reference, multiplicity applies to each volume, which is why voluming changes results. That sentence was not re-read in the tag-1654 manual. The per-volume index files are source.

### Can a file-order halo restore the counts?

No. SOURCE-ESTABLISHED mechanism, not an executed alignment.

The interval `end - beg` counts every position in the volume whose suffix matches the current query prefix, until a delimiter. Occurrences in records that are not file-order neighbors still increment the interval. Putting the predecessor and successor back into the replay FASTA restores only those records' own occurrences. It does not restore a copy of the word that sits elsewhere in the volume.

A single database-size number does not enter `match`. `lastal.cc` calls `evaluer.setSearchSpace(prj.numOfLetters, prj.maxSeqLen, totQryLen, maxQryLen, args.numOfStrands())`. Both reference arguments are read from the index that was just opened. `doc/last-evalues.rst` at tag 1654 defines `N` as the total length of all database sequences and `n` as the length of the longest database sequence, and gives

`E = K * exp(-lambda * score) * strands * area(q, n, score) * N / n`

without `-H`. `-D`, `-H`, and `-E` change which scores are reported. They do not replace `N` or `n`. No option read in `LastalArguments.cc` is a database-size override.

### Is there a flag that turns adaptivity off and leaves fixed seeds plus a scalar pin?

The first half has a supported answer. The compound question's second half does not.

CONFIG-RESTRICTION. In `match`, if `maxHits == 0` and `minDepth < maxDepth`, the code sets `minDepth = maxDepth`. The help text says `-n` is infinity if `m = 0`, else `m`. The constructor's follow-up assigns `maxGaplessAlignmentsPerQueryPosition` from `oneHitMultiplicity` when the user did not set `-n`, and uses the unlimited sentinel when `m` is 0. So:

- `lastal -m 0 -L L` forces the seed depth to `L` (shorter only if a delimiter or an empty interval is hit first). The occurrence test does not stop the seed early, and the gapless cap is not `m`. This is fixed-length seeding.
- `-m 0` without `-L` is not that command. Default `maxHitDepth` is the infinity sentinel, so `minDepth` is raised to that sentinel. That is a maximal match, not a chosen fixed length.
- `-l L -L L` with default `-m 10` also stops at depth `L`, but `alignGapless1` then walks the suffix-array interval and keeps only `maxGaplessAlignmentsPerQueryPosition` extensions, which defaults to 10. Which ten positions are kept follows suffix-array order. That order is an order of the whole text. This command does not remove the global selection.

Neither command is a scalar database-size pin. After `-m 0 -L L`, `setSearchSpace` still reads `numOfLetters` and `maxSeqLen` from the index that contains only the sequences just indexed.

### last-train

DOCS-ONLY, from `doc/last-train.rst` on `main`, not diffed against tag 1654. The 2017 paper named in `doc/last-papers.rst` was not opened.

`last-train` samples chunks of the queries, aligns them to the indexed reference, estimates substitution and gap rates, and repeats. It writes a score file that `lastal -p` reads. The matrix is a non-scalar parameter of `F`. Reusing a previous train file pins that file. It does not restore suffix-array intervals. Because the training alignments are themselves LAST alignments against the reference index, a reference edit that changes which chunks align also changes the next matrix. A file-order halo of the reference does not contain the distant sequences those chunks align to.

### Reference update, and why the bytes matter

The manuals that were opened describe `lastdb` as a full build of the suffix-array files and `lastal` as a search of those files. No incremental update of an existing lastdb index was described in `doc/lastdb.rst` at tag 1654. A reference release is a new `lastdb` on the new FASTA, then `lastal`. If the pipeline trains scores, it is a new `last-train` on that index, then `lastal -p` on the new file.

Exact output bytes matter because the printed record is the alignment plus its significance. `doc/last-evalues.rst` puts `EG` and `E` on the alignment record, and both depend on `N` and `n`. `lastal.cc` also passes `prj.numOfSeqs` and `prj.numOfLetters` to `writeHeader`. The body of `writeHeader` was not opened, so this note does not describe the header layout. Coordinate bytes matter when the seed depth changes the alignment that is extended. A comparison that keeps only subject identifiers can hide both failures.

`doc/lastdb.rst` at tag 1654 says `-P` has no effect on lastal results, and that lastdb's own output may still change because the order of tied suffix positions may change. `doc/lastal.rst` on `main` says `-P` does not fix the order of output across queries, with two stated exceptions. That paragraph was not checked at tag 1654. An exact-byte contract has to pin `-P 1` until that paragraph is checked on the tag.

### Decomposition

- `T`. Per record: alphabet, and tantan lowercasing. `doc/lastdb.rst` at tag 1654 defaults to `-R01` (keep lowercase, mark simple repeats with tantan). Tantan runs on each sequence's own letters. This is the same per-record masking family Halo already treats for DIAMOND. It is not the third-tool dependency.
- `L`. Records are concatenated with delimiter pads and indexed as one suffix array per volume. Default volume size is unlimited. The layout object is the volume, not a fixed-radius window around each record.
- `F`. `match` chooses the seed depth from the interval size in that suffix array, then gapless and gapped extension run from the positions in the interval. The E-value threshold uses `N` and `n` from the same index. `-K` (omit an alignment contained in `K` higher-scoring alignments) and `-C` default off (`cullingLimitForFinalAlignments(-1)`, `cullingLimitForGaplessAlignments(0)`). Under the default, `-n` equals `-m`, and the seed finder already stops at `m` occurrences while `L` is infinity, so the extra cap does not select among a larger set. The binding global is the adaptive depth, not a top-k list.
- `J`. MAF or tabular rows, including score and `E`/`EG`, queries in file order when a single thread writes them directly (`lastal.cc` writes `a.text` immediately when there is one aligner and output is not collated).

The distinct dependency is in `F`, and the structure it reads is the suffix array built for the whole volume in `L`.

### Why a HMMER or Infernal pin does not already solve it

HMMER `-Z` and the BLAST `--dbsize` pin substitute a scalar search-space size into a statistical model. LAST's default seed depth is the smallest depth at which a suffix-array interval has size at most `m`. Two texts with the same total length and the same longest sequence can have different interval sizes for the same query word. The scalar is applied, if at all, in `setSearchSpace`, which is after `match`. Pinning `N` would not restore `end - beg`. Infernal's calibration is the same kind of scalar or model-level statistic. Repeating that pin on LAST would re-solve the E-value scale and leave the seed depths untouched.

### What would be new for Halo

Adaptive pruning: the seed itself is chosen by database-wide occurrence counts. A neighbor signature is the wrong object, because delimiters already stop the seed at the record boundary. A one-number pin is the wrong object, because the counts are not a function of `N` or `n`. A non-scalar pin would be the suffix array, or an equivalent table of interval sizes, and no such option was found. Top-k with a total order is available as `-K` and is off by default; it is not the default dependency.

### Gates

1. Complete candidates. Fail for a local edit set. An unchanged record's seed depth depends on occurrences in records that need not be its file-order neighbors and need not be in the edit set.
2. Context preservation. Fail. The context of a seed is the set of matching positions in the volume. The file-order window is a different set, and delimiters exclude it from the seed string.
3. Exact ordered output. Fail for a halo replay of the default command. Depth changes coordinates when the extended alignment changes. `N` and `n` change `E` and `EG` even when coordinates survive. Single-thread order is the order to demand; multi-thread order is documented on `main` as not fixed across queries.
4. Enforceable refusal. The default contract (`-m` left at 10, `-L` left unbounded, one volume) can be refused from the argv before search. A replay whose MAF or TAB bytes differ from stock can be refused after search. ENFORCEABLE-CHECK for that pair of checks.
5. Useful evaluation. The construction in the failure mode below, on the default command, with a byte comparison and no timer. A second row for `-m 0 -L L` on the same input, so the two commands stay separate evidence. A sample that matches is FINITE-EVIDENCE about other words.

### Concrete failure of subset replay, a file-order halo, and one pinned number

Usual index, one volume, default `-m 10`, no `-L`. Let the word `w` occur 11 times in the volume, once inside the file-order halo of a candidate and ten times outside it. On the full index, `end - beg > 10` at the depth of `w`, so `match` lengthens. On the halo subset, that depth already has interval size at most 10, so lengthening stops. The pinned number is not an argument of `match` and is not accepted by `setSearchSpace`. The replay extends from a different depth, and it computes `E` from the subset index's `numOfLetters` and `maxSeqLen`.

This input was not built and lastal was not run. The source allows the printed row to diverge in coordinates, in `E`/`EG`, or in both. It also allows a shorter seed to extend to the same coordinates as the longer one; in that case the `E`/`EG` bytes still follow the subset index. Either outcome is a failed byte identity. The construction is a prediction from the source, not an observed diff.

### Usual command and restricted command

Usual, the 2011 contract as it still defaults:

```text
lastdb refdb references.fasta
lastal refdb queries.fasta
```

Defaults at tag 1654: `-m 10`, `-l 1`, `-L` infinity, `-s` unlimited, `-K` off, `-C` off.

Restricted, fixed length, adaptivity of depth removed, search space still taken from the index:

```text
lastdb refdb references.fasta
lastal -m 0 -L L refdb queries.fasta
```

`L` has to be chosen. These two commands are different evidence. The restricted command is the missing-pin problem (`N` and `n`, with no flag that substitutes them). The usual command is the occurrence-count problem. Training, when it is part of the pipeline, is a third command, `last-train refdb queries.fasta > scores.train` followed by `lastal -p scores.train`, and `-p` pins a matrix file without pinning counts.

## 2. Kraken 2

### Revision and what was opened

- Tag `v2.17.1`, commit `5e2aa928d00b96d61f204d517437637863da1d8c`, committer date 2025-11-24, message "Add release notes for 2.17.1".
- Repository: https://github.com/DerrickWood/kraken2
- The tags API also lists `v2.18.0-RC2` (published 2026-11-06). Its release text describes `ResolveTree` changes. Those changes were not read. The survey is the latest non-RC tag, not the release candidate and not the 2019 tree.
- SOURCE at `v2.17.1`:
  - `src/build_db.cc` (`SetMinimizerLCA`, `ProcessSequence`, `ProcessSequenceFast`; the file was scanned, not read end to end)
  - `src/classify.cc` (`ResolveTree`, `ClassifySequence`, the `C`/`U` writer)
  - `src/compact_hash.cc` (`Get`, `CompareAndSet`)
  - `src/estimate_capacity.cc` (the printed estimator line and the usage text only)
  - `scripts/build_kraken2_db.sh`
  - `scripts/kraken2-build` (default `k`, minimizer length, load factor, `--max-db-size`)
- A `LICENSE` file was not opened. The fetched sources were readable. Reading was not blocked.

### What adding one genome does

SOURCE-ESTABLISHED. `SetMinimizerLCA` writes `taxid` for a minimizer. If `CompareAndSet` loses the race with an existing value, it replaces the new value with `LowestCommonAncestor(old_value, taxid)` and retries. `ProcessSequenceFast` does the same LCA update inline. The LCA of one minimizer is a function of the set of taxids that inserted it. File position is not an argument of `LowestCommonAncestor`.

`ClassifySequence` takes each query minimizer, sets `taxon = hash->Get(*minimizer_ptr)`, and increments `hit_counts[taxon]`. `ResolveTree` scores taxa by summing hits on the path to the root and walks toward the root until the confidence threshold is met. Default `confidence_threshold` is 0 and default `minimum_hit_groups` is 0 in the `Options` initializer that was read. A stored LCA that moves from a species to a higher taxon changes `hit_counts` for every read whose minimizers include that key. The read can be composed entirely of sequence that also occurs in genomes that were not edited. The new genome contributes the minimizer that moves the LCA; it does not have to be the genome the read was sequenced from.

That dependency is not a file-order neighborhood. The build concatenates whatever `find library/ '(' -name '*.fna' -o -name '*.faa' ')' -print0` returns (`build_kraken2_db.sh`). `find` order is directory order. Genomes that share a minimizer are the genomes that contain it, wherever they sit in that listing.

There is a second, table-shaped dependency. `CompactHashTable::Get` starts at `MurmurHash3(key) % capacity_` and stops at an empty cell or at a matching compacted key. The compacted key is a prefix of the hash, not the minimizer. `CompareAndSet` treats a matching compacted key as the same cell. `build_kraken2_db.sh` sets capacity from a scan of every library sequence: it adds 8192 to the `estimate_capacity` integer, then sets `required_capacity` to `int(estimate / KRAKEN2_LOAD_FACTOR)`. `kraken2-build` defaults the load factor to 0.7, nucleotide `k` to 35, and minimizer length to 31. Adding a genome changes the estimate and therefore the modulus. Probe paths of minimizers that do not occur in the new genome can change because the modulus changed. The script comment calls the estimate a distinct-minimizer estimate. The internals of `estimate_capacity` past the printed integer were not reviewed.

`--max-db-size` is optional. When it is set below `required_capacity * 4` bytes, the script passes `-M` and the table is smaller still. How `-M` fills `minimum_acceptable_hash_value` was not traced; both the build scan and `ClassifySequence` consult that threshold. ASSUMPTION if those two sites are described as one policy.

Parallel insertion is locked per zone. This reading does not prove that the final cell of a compacted-key collision is independent of `--threads`. Pin the thread count in any later contract. That is an ENFORCEABLE-CHECK on the argv, not a proof.

### Is the affected closure small enough to be incremental?

The reads whose classification can change are the reads that query a minimizer whose stored value changed, including compacted-key collisions if the modulus or a newly filled cell changes a probe. Nothing in `ClassifySequence` bounds that set by file-order neighbors of the added genome. One shared minimizer couples every remaining genome and every read that contains it. The classification line does not record minimizer keys. `AddHitlistString` writes external taxon ids and run lengths. The old output therefore does not name the reads to replay and does not name the hash cells to patch.

A file-order halo of reference records does not contain the other genomes that share the minimizer. An incremental method whose state was the minimizer-to-LCA map could update the cells for minimizers in the added genome and rescan reads that contain those minimizers. That method is a different algorithm from a halo, and Kraken 2's output does not carry the keys it would need. For Halo's halo, the honest result is refusal. This is a statement about the candidate rule, not a measurement of how often a particular genome moves a large fraction of reads. That frequency was not measured.

### Does the output type put Kraken 2 outside the claim?

Yes. It sits outside the alignment claim, rather than inside it as a boundary.

`ClassifySequence` writes `C` or `U`, the header, the external taxid (or a scientific name if requested), the sequence length, and a space-separated list of `taxon:count` runs. There is no subject coordinate, no alignment score, and no E-value. Halo's `J` is an ordered alignment table. A refusal on Kraken 2 would be evidence about taxonomic classification. It would not map the boundary of bounded neighbor coupling for aligners, and it would not exercise the halo construction. The dependency is real. The object of the claim is a different object.

### Reference update, and why the bytes matter

`kraken2-build` adds FASTA to the library and then `build_kraken2_db.sh` estimates capacity and runs `build_db` over every library file. If `hash.k2d` already exists, the script skips the build. The documented update is a new build of the hash table, not an edit of one cell. Classification bytes are the whole result: the taxid and the hit list are the record. There is no alignment coordinate that could be compared instead.

### Decomposition

- `T`. Minimizers of each sequence, with the spaced seed from `KRAKEN2_SEED_TEMPLATE`. Per sequence.
- `L`. One compact hash table whose capacity is a function of the whole library, plus the taxonomy parent array. Not a file-order layout.
- `F`. LCA writes during the build; at classification, `Get` and `ResolveTree`. This is the global step.
- `J`. The `C`/`U` line and, separately, the report counters. Not an alignment table.

### Why a HMMER or Infernal pin does not already solve it

There is no search-space scalar in this pipeline. The value that changes is the stored LCA of a minimizer, and the capacity of the table that holds it. `-Z` does not represent either. A pin of `k`, minimizer length, and load factor fixes the recipe and still leaves the LCA as a function of which genomes contain each minimizer.

### What would be new for Halo

Nothing inside the alignment claim. The dependency is a global key-value map over minimizers. It is not a neighbor signature, not a scalar pin, and not a top-k of alignments. Calling the refusal a Halo boundary would change the claim.

### Gates

1. Complete candidates. Fail for a file-order rule. The sequences that share a minimizer are the candidate context, and they are not a local neighborhood of the edit.
2. Context preservation. Fail. Delimiters and file order are not what `Get` reads.
3. Exact ordered output. The output order is read order. The bytes of a read's line change when its taxid or its hit list changes. That can be checked. It is not an alignment-row check.
4. Enforceable refusal. A wrapper can refuse Kraken 2 at contract time because the output type is outside the claim, and it can refuse a classification file that differs from stock. The first check does not require a halo experiment.
5. Useful evaluation. A one-genome add that shares one minimizer with an unchanged genome, then a read that contains only that shared minimizer, compared as classification lines. Worth doing only if the claim is expanded to classification. Not worth doing to fill the aligner slot. FINITE-EVIDENCE if a single pair is used to estimate how dense the closure is.

### Usual command and restricted command

Usual build and classify, nucleotide defaults `k = 35`, minimizer length 31, load factor 0.7:

```text
kraken2-build --download-taxonomy --db DB
kraken2-build --add-to-library genomes.fasta --db DB
kraken2-build --build --db DB
kraken2 --db DB reads.fastq
```

No flag read in `kraken2-build` or `classify.cc` makes the stored LCA ignore genomes other than the genome under a read. `--max-db-size` and `--load-factor` change the table geometry. They do not make classification a function of a file-order window. There is no restricted command that reduces Kraken 2 to fixed seeds plus a scalar pin.

## 3. Lambda / Lambda3

### Revision and what was opened

The current official repository is https://github.com/seqan/lambda. The release line is Lambda3. Tag `lambda-v3.1.0` is annotated tag object `ca26e46f38cfa6bf00c8ecf9c1e2ff09c3ec42b3`, pointing at commit `35783d3962aa3d234ace742678d3a460a43b47d3`, committer date 2024-08-26. The GitHub release was published 2024-08-26.

`INFO` at that commit: License AGPL v3; copyright 2013–2023 Hannes Hauswedell and 2016–2023 Knut Reinert, FU Berlin. AGPL does not block reading. The source was readable. This is not a dead repository and not a license stop.

SOURCE at that commit:

- `src/search_options.hpp` (defaults and the seeding options)
- `src/search_algo.hpp` (the seeding loop, `dbTotalLength`, the bit-score truncation; not every template)
- `src/search_misc.hpp` (`computeEValueThreadSafe`, full)
- `src/mkindex_algo.hpp` (`generateIndex` and the call that pipes `add_sentinels`)
- Submodule `submodules/fmindex-collection` at gitlink `f4bf4a347af80fcdc9f678fd10155b85a1bd515f`:
  - `src/fmindex-collection/utils.h` (`createSequences`, full)
  - `src/fmindex-collection/FMIndex.h` (constructor through `locate`)
  - `src/fmindex-collection/ReverseFMIndex.h` (constructor)
  - the recursive tree of that commit, searched for the identifier `add_sentinels`

The identifier `fmindex_collection::add_sentinels` is called in `generateIndex` and does not appear in that submodule tree. UNRESOLVED as a name. The constructors that were opened do not depend on that name for the delimiter fact below: both `FMIndex` and `ReverseFMIndex` call `createSequences`.

### Does it read across sequence boundaries?

The extend step reads one subject. `search_algo.hpp` sets `bm.sLength` from `indexFile.seqs[bm._n_sId]` and assigns the subject alignment row from `transSbjSeqs[m.subjId]` sliced from `sStart` to `sEnd`.

The index text inserts delimiters. `createSequences` computes sizes "including delimiters", requires at least one delimiter per sequence, and zero-fills that padding so that each sequence plus its delimiters is a multiple of the sampling rate. Lambda passes sampling rate 5. `ReverseFMIndex`, which is one of the two index types `generateIndex` can construct, calls `createSequences(_input, samplingRate, /*reverse*/ true)`. The adaptive loop extends with `to_rank() + 1`, which leaves rank 0 unused by query letters. Rank 0 is the byte `createSequences` writes as the delimiter.

SOURCE-ESTABLISHED for those two facts: extension slices one subject, and the FM-index text is built with at least one 0-byte delimiter per sequence. This reading did not execute a seed that sits on a delimiter, and it did not find the body of `add_sentinels`. It did not find a fixed-radius read into the neighboring FASTA record.

### What is global, then?

Three things, all in `F`.

1. Adaptive elongation, default on. `search_options.hpp` sets `adaptiveSeeding = true` and registers `--adaptive-seeding` with the description "Grow the seed if it has too many hits (low complexity filter)." The loop in `search_algo.hpp` computes `desiredOccs` from `maxMatches`, from `hitsThisSeq` (hits already kept for this query), and from the number of seeds still left in the query. `heuristicFactor` is the constant 10. It extends right while the FM-index count stays at least `desiredOccs`. The count is `cursor.count()` on the index of the whole database. A sequence added anywhere in the database can increase that count and change the seed length. This is the same dependency class as LAST's multiplicity. It is tangled with the per-query hit budget, which LAST's `match` is not.
2. A hard discard that sits outside the `if (adaptiveSeeding)` block: if `cursor.count() > heuristicFactor * maxMatches`, the seed is dropped. Default `maxMatches` is 25, so the default cutoff is 250 occurrences. Turning elongation off, if the CLI accepts `false`, leaves this cutoff in place. `--num-matches` is the same `maxMatches` (validator 0 to 10000). Raising it to disable the cutoff also raises the number of rows kept. Setting it to 0 makes the cutoff `count > 0`. There is no separate flag, in the options that were read, that disables only the frequency discard.
3. Database size and a top-hit cap. `dbTotalLength` is the sum of `std::ranges::size` over `redSbjSeqs`, and `dbNumberOfSeqs` is that vector's size. `computeEValueThreadSafe` calls `_computeEValue` with `context.dbTotalLength`. No option read in `search_options.hpp` overrides that sum. After extension, matches are sorted by `bitScore` and resized to `maxMatches` (default 25). Bit score is the sort key; the E-value is a filter (`maxEValue` defaults to `1e-2`). The truncation is a top-k on bit score. `std::list::sort` on that key was not inspected for tie order. Subject ids are positions in the index, so an insertion in the middle of the FASTA renumbers later subjects. Whether ties then move is ASSUMPTION; the cap itself is source.

`--adaptive-seeding` is a bool option defaulting to true. The sharg parser was not opened and the binary was not run, so this note does not claim the token `false` is accepted. SOURCE-ESTABLISHED that the variable exists, defaults to true, and guards only the elongation.

### Reference update, and why the bytes matter

`mkindex_algo.hpp` builds one FM-index from the subject sequences. The README and release text, as returned in the repository search, describe a new index file (`.lba` for Lambda3) rather than an edit of an old index. A reference release is a new `mkindex` and a new `search`. Exact m8 bytes matter because the e-value is computed from `dbTotalLength` of the sequences actually indexed, and because the row set is cut to `maxMatches` after a bit-score sort. A subject-id overlap would hide both.

### Decomposition

- `T`. Alphabet reduction and translation, per sequence. The reduced subjects are what `dbTotalLength` sums.
- `L`. One FM-index, with the 0-byte delimiters from `createSequences`. Not a neighbor window.
- `F`. Elongation by FM-index count, the abundance discard, extension, the e-value filter, and the top-`maxMatches` cut.
- `J`. BLAST tabular or SAM/BAM. Ordered alignment rows, so the object type matches Halo. The dependency type does not add a new class once LAST is in the paper.

### Why a HMMER or Infernal pin does not already solve it

`dbTotalLength` is the scalar those pins already represent, and Lambda does not expose a flag for it in the options that were read. The elongation and the abundance discard read `cursor.count()`, which a scalar does not determine. A `-Z`-style pin would not restore those counts. That fact is real and is the same fact as for LAST.

### What would be new for Halo

Nothing beyond LAST. Neighbor signatures do not fit, because the delimiter construction blocks a cross-record seed and extension slices one subject. The new-looking piece is adaptive pruning by a global count, which LAST states more cleanly, plus a top-25 cap of the kind the BLAST+/DIAMOND option gate already refuses, plus an unpinned database length.

### Gates

1. Complete candidates. Fail for a file-order halo if elongation or the abundance discard is on. The count is an FM-index count over the indexed database.
2. Context preservation. The file-order window is the wrong context for those counts. It is the right kind of context only for a cross-boundary read, which is the dependency this source does not show.
3. Exact ordered output. m8 bytes include the e-value and only the kept top hits. A subset index changes `dbTotalLength` and can change which hit falls below rank 25.
4. Enforceable refusal. Refuse default `--adaptive-seeding` together with default `--num-matches 25` at contract time, or refuse any m8 that differs from stock. A matching sample is FINITE-EVIDENCE.
5. Useful evaluation. Weaker than LAST's, because a pass or a fail would re-measure the same count mechanism, mixed with the top-25 cap. Not the evaluation to build.

### Usual command and restricted command

Usual, from the defaults that were read (`searchp` / `mkindexp` names are the Lambda3 program names in the repository README extract; the flags below are the ones in `search_options.hpp`):

```text
lambda3 mkindexp -d db.fasta
lambda3 searchp -q query.fasta -i db.fasta.lba
```

Defaults: adaptive seeding on, `--num-matches 25`, `--e-value 1e-2`, seed length filled by the protein or nucleotide profile path in `parseCommandLine`.

Restricted, elongation off if the bool option accepts it, frequency discard and top-k and database length still on:

```text
lambda3 searchp --adaptive-seeding false --num-matches 25 -q query.fasta -i db.fasta.lba
```

The `false` token is not confirmed. Even with elongation off, `cursor.count() > 10 * maxMatches` still discards seeds, and `dbTotalLength` is still the sum of the indexed sequences. This restricted command is not fixed seeds plus a scalar pin.

### Why this is a weak generality argument

It is a seed-and-extend protein (and nucleotide) aligner whose index keeps sequences apart with delimiters, whose e-value uses the total length of the sequences in the index, and whose extra global rule is an occurrence cutoff. That is DIAMOND's search shape without DIAMOND's neighbor window, plus a count rule that LAST already supplies in a separable form. It does not give Halo a dependency class that LAST does not give.

## Recommendation

Use LAST, at tag `1654`, on the usual command (`lastdb` with unlimited volume, `lastal` with default `-m 10` and no `-L`), as a refusal boundary.

The decision rule asked for an aligner whose failure is that a neighbor halo cannot restore the dependency, unless LAST's adaptivity is so easily removed that the boundary is not real, or unless one documented control pins the counts. The source meets the aligner test. `match` lengthens while the suffix-array interval exceeds `m`. Delimiters make the file-order neighbor the wrong context. No option pins those intervals. `-m 0 -L L` is real and supported, and it is a different contract: fixed length, with `N` and `n` still taken from the index and still unpinned. It does not pin the default command's counts, and it does not land in the class a HMMER `-Z` pin already solves. Kraken 2 is therefore not the fallback. Its LCA result is a refusal for a halo, and its output is a taxon call, so the refusal is about a different claim.

Report the two LAST commands as two rows. The usual command is the occurrence-count boundary. The restricted command is an unpinned search space after the adaptive rule has been removed. last-train, if it is mentioned, is a pinnable matrix file and not a solution for the counts.

Lambda3 loses because its cross-record behavior is a delimiter, which was the question that would have made it a neighbor-window tool, and because the count rule that remains is LAST's class, mixed with a top-25 cap. Kraken 2 loses because a positive answer about its LCA does not belong in the alignment-row claim.

What Halo would be adding, if this boundary is kept, is adaptive pruning: seed identity depends on database-wide counts, the counts are not a scalar, and a file-order halo does not restore them. It would not be adding another neighbor radius, and it would not be adding another `-Z`.

### Strongest reviewer objection

Tag 1654 already contains the switch a reviewer will quote. When `maxHits == 0` and `minDepth < maxDepth`, `match` sets `minDepth = maxDepth`, and `-L` is a documented maximum length. The objection is that refusing default LAST is an option gate of the same kind as DIAMOND `--max-target-seqs` and BLAST+ `-max_target_seqs`, which the paper already claims to map, and that a careful contract would simply require `-m 0 -L L`. The objection sticks if the paper says "LAST refuses." It does not stick if the paper says that the default multiplicity with unbounded maximum length refuses, that `-m 0 -L L` is a different seeding contract, and that the fixed-length contract still has no flag for `N` and `n`. If a reviewer, or the advisor, treats every such flag as already spent by the existing option gate, withdraw LAST. Do not fill the slot with Kraken 2.

## Unresolved source questions

- The definition of `fmindex_collection::add_sentinels`, called from Lambda `generateIndex` and absent from submodule commit `f4bf4a34`. `createSequences` is what the opened constructors run.
- Whether sharg accepts `--adaptive-seeding false`. Not executed.
- `doc/lastal.rst` and `doc/last-train.rst` were read on GitLab `main` and not diffed against tag `1654`. The seed rule used in the recommendation was read in tag-1654 source.
- The body of LAST `writeHeader`, so the exact header fields that carry `numOfLetters` are not listed.
- Whether a shorter LAST seed extends to the same coordinate string as the longer seed on the 11-copy input. Not executed. The `E`/`EG` divergence does not depend on that.
- Whether Kraken 2's locked `CompareAndSet` makes the final table independent of thread count when compacted keys collide.
- The body of Kraken 2's `-M` path into `minimum_acceptable_hash_value`.
- Tie-breaking inside Lambda's `bitScore` sort when scores are equal.
- Full PDFs. The three primary papers were judged from PubMed records plus the journal HTML extracts named above.

## Kill test

Withdraw LAST as the third tool if, at tag `1654`, `SubsetSuffixArray::match` called with default `oneHitMultiplicity` 10 and default unbounded `maxHitDepth` returns a depth that does not depend on `end - beg`. Also withdraw it if a documented `lastal` or `lastdb` option supplies the full volume's suffix array, or an equivalent per-word count table, to a search whose FASTA is a subset. `-m 0 -L L` does not meet that second test: it deletes the rule. On that withdrawal the aligner slot is empty again. Kraken 2 still would not fill it, because its record is a taxon call. Lambda3 would not fill it either, because its delimiter construction and its count rule were the reasons it lost.
