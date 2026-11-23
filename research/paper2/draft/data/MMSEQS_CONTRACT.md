# MMseqs2 source contract

Source label only. No binary was built or run. No runtime is claimed. O1 stays open. O8 stays open. The global-dependency part of O6 stays undischarged.

## Pin

Repository `soedinglab/MMseqs2`, tag `18-8cc5c`, commit `8cc5ce367b5638c4306c2d7cfc652dd099a4643f`, commit date 2025-07-27 17:11:34 +0900. `git rev-parse HEAD` on the shallow clone at `/tmp/MMseqs2-18-8cc5c` equals that commit. `git describe --tags --exact-match` prints `18-8cc5c`. Every line below is from a file opened at that commit.

The command under this label is amino-acid `mmseqs search` (`src/workflow/Search.cpp:202–204` calls `setSearchDefaults`). A nucleotide/nucleotide database pair takes `setNuclSearchDefaults` (`src/workflow/Search.cpp:244–248`) and is outside this label.

## Label

\(K^{\mathrm{mmseqs}} = \mathrm{REFUSE}\).

There is no safe command. The default search is not partition-safe, so the label is not PASS. The two supported commands that remove the top-`--max-seqs` cut still leave the target residue count unpinned inside the E-value, so the label is not RESTRICTED(\(\theta^{\mathrm{mm}}_{\mathrm{safe}}\)).

## Default search command

`setSearchDefaults` (`src/workflow/Search.cpp:21–30`) sets `-s` 5.7, `-e` 0.001, and `--alignment-mode` 2 (`ALIGNMENT_MODE_SCORE_COV`, `src/commons/Parameters.h:115`). It leaves the `Parameters::setDefaults` values (`src/commons/Parameters.cpp:2343–2420`):

- `--max-seqs` 300 (`:2355`; help text at `:53` says this cap affects sensitivity)
- `--prefilter-mode` 0, `PREF_MODE_KMER` (`:2367`, `src/commons/Parameters.h:319`)
- `--exhaustive-search` off (`:2370`)
- `--split` 0, `AUTO_SPLIT_DETECTION` (`:2357`, `src/commons/Parameters.h:262`)
- `--split-mode` 2, `DETECT_BEST_DB_SPLIT` (`:2358`, `src/commons/Parameters.h:212`)
- `-k` 0 (`:2350`)
- `--k-score` `INT_MAX` (`:2352`)
- `--comp-bias-corr` 1, scale 1 (`:2397–2398`)
- `--diag-score` on (`:2399`)
- `--min-ungapped-score` 15 (`:2405`)
- `--max-rejected` and `--max-accept` `INT_MAX` (`:2414–2415`)
- gap open 11, gap extend 1 (`:2419–2420`)
- substitution matrix `blosum62.out` (`:2347`)

`setDefaults` also sets sensitivity 4 (`:2356`) and `--alignment-mode` 0 (`:2408`). `search()` overwrites both before the workflow runs. Thread count is `MMSEQS_NUM_THREADS`, else `sysconf(_SC_NPROCESSORS_ONLN)`, else `Util::omp_thread_count` (`:2381–2394`). That machine default is not given a determinism claim here. O8 stays open.

On the amino-acid path with one sensitivity step, `search()` writes `blastp.sh` and sets `PREFMODE` to `KMER` (`src/workflow/Search.cpp:337–349`, `:554–568`). `blastp.sh` then calls `prefilter` (`data/workflow/blastp.sh:68–71`).

## (a) Thresholds and the database

Yes. Three opened thresholds move with the database. A fourth does not, once \(k\) is fixed.

The prefilter rank cutoff is a function of the targets present. `QueryMatcher::computeScoreThreshold` walks the score histogram from the top bin until the accumulated count reaches `maxHitsPerQuery` (`src/prefiltering/QueryMatcher.h:206–215`). That histogram is the scores against the database under search. `maxHitsPerQuery` is `min(maxResListLen, dbSize)` (`src/prefiltering/QueryMatcher.cpp:45`), and the `dbSize` passed in is the target range of the current split (`src/prefiltering/Prefiltering.cpp:729–735`, `:798`). The cutoff is then raised to at least `--min-ungapped-score` (`src/prefiltering/QueryMatcher.cpp:154–155` and `:186–187`). `getResult` also stops at `maxHitsPerQuery` (`src/prefiltering/QueryMatcher.cpp:386`).

The sensitivity-scaled k-mer threshold is a function of database size on the default command, because \(k\) is. With `-k` 0, `IndexTable::computeKmerSize` returns 6 when the amino-acid count is below 3,350,000,000 and 7 otherwise (`src/prefiltering/IndexTable.h:439–447`). `setupSplit` divides that count by the split count before the call (`src/prefiltering/Prefiltering.cpp:351–353`). `getKmerThreshold` then evaluates `base - sensitivity * step` for that \(k\) (`src/prefiltering/Prefiltering.cpp:1049–1063` for sequences; `:1019–1047` for profiles). `externalThreshold` is an empty vector (`src/mmseqs.cpp:26`), so the early return at `src/prefiltering/Prefiltering.cpp:1014–1017` does not fire. With `--k-score` left at `INT_MAX`, the same function does not take the user-threshold return (`:1006–1010`). Given a fixed \(k\), that formula does not read the database.

The E-value gate is a function of database size. `Alignment::run` constructs `EvalueComputation` with `tdbr->getAminoAcidDBSize()` (`src/alignment/Alignment.cpp:263`). That count is `dataSize - 2 * size` for a sequence database (`src/commons/DBReader.cpp:589–597`). `computeEvalue` multiplies `evaluePerArea(score)` by `area(score, seqLength, dbResCount)` (`src/alignment/EvalueComputation.h:32–39`). `Alignment::checkCriteria` keeps a hit when `res.eval <= evalThr` (`src/alignment/Alignment.cpp:548–549`). The default `evalThr` is 0.001.

Local compositional bias is a function of one sequence and the matrix background, not of the rest of the database. `calcLocalAaBiasCorrection` uses a window of 40 on that sequence and `m->pBack` (`src/commons/SubstitutionMatrix.cpp:79–106`). `pBack` is read from the matrix file's background line, or estimated from the matrix when that line is absent (`src/commons/SubstitutionMatrix.cpp:339–344`, `:387–389`). The prefilter subtracts the query's per-position bias from the k-mer threshold (`src/prefiltering/QueryMatcher.cpp:230–244`). Partitioning the target database leaves this term unchanged for a fixed sequence.

For the default gapped BLOSUM62 parameters (gap open 11, gap extend 1), \(\lambda\) and \(K\) come from the static table in `EvalueComputation` (`src/alignment/EvalueComputation.h:56–69`, matched at `:80–92`). A matrix and gap pair absent from that table calls ALP with `randomSeed` 42, `maxSeconds` 60, and `maxMegabytes` 500 (`:102–109`). The default search does not take that branch.

## (b) Which modes remove the top-300 cut

The cut is the prefilter's top-`--max-seqs` list. Default `--max-seqs` is 300.

| Command | Opened source |
|---|---|
| `--prefilter-mode` 1 | Does not remove the cut. |
| `--prefilter-mode` 2 | Removes the cut. |
| `--exhaustive-search` | Does not remove the cut. |
| `--max-seqs` \(\ge \|E\|\) | Removes the rank cut on the default diagonal-scoring path. The k-mer threshold and the ungapped floor remain. |

`--prefilter-mode` 1 is `PREF_MODE_UNGAPPED` (`src/commons/Parameters.h:320`). `blastp.sh` calls `ungappedprefilter` (`data/workflow/blastp.sh:62–65`). That module still writes `min(maxResListLen, hits)` (`src/prefiltering/ungappedprefilter.cpp:309–314` and `:462–467`). It also builds its E-value from `tdbr->getAminoAcidDBSize()` (`:537`).

`--prefilter-mode` 2 is `PREF_MODE_EXHAUSTIVE` (`src/commons/Parameters.h:321`; the parameter text calls it `nofilter`, `src/commons/Parameters.cpp:172`). `search()` sets `PREFMODE` to `EXHAUSTIVE` (`src/workflow/Search.cpp:347–348`). `fake_pref` then symlinks the whole target index in as every query's prefilter list (`data/workflow/blastp.sh:22–33`, invoked at `:60–61`). The index line is target id, offset, length (`src/commons/DBWriter.cpp:483–492`). `align` walks every id (`src/alignment/Alignment.cpp:346–359`). On an amino-acid target the diagonal column is ignored and `ssw_align` scores the pair (`src/alignment/Matcher.cpp:78–86`). The align parameter list has no `--max-seqs` (`src/commons/Parameters.cpp:390–417`). The align loop stops on `--max-accept` and `--max-rejected`, both `INT_MAX` by default (`src/alignment/Alignment.cpp:346`). This is an all-targets alignment in place of the prefilter. The E-value gate in (a) still applies, and `resultToBuffer` prints that E-value (`src/alignment/Matcher.cpp:288`). For `--alignment-mode` 2, a failing E-value also skips the reverse pass (`src/alignment/StripedSmithWaterman.cpp:373–397`).

`--exhaustive-search` is a different flag (`src/commons/Parameters.cpp:173`, default false at `:2370`). It does not select `fake_pref`. `search()` enters `searchslicedtargetprofile.sh` (`src/workflow/Search.cpp:357–399`). For the prefilter string only, it sets `maxResListLen` to `max(300, queryDbSize)` and then restores the previous value (`:372–379`). It also multiplies `-e` by `queryDbSize / targetDbSize` (`:366–368`). The shell slices the profile side by available disk when `--disk-space-limit` is 0 (`data/workflow/searchslicedtargetprofile.sh:85–92`) and still calls `prefilter` (`:105–109`). The top-list cut remains, and the slice size follows the machine's free disk.

`--max-seqs` \(\ge \|E\|\) removes the rank cut on the default path. `Prefiltering` caps `maxResListLen` with `tdbr->getSize()` (`src/prefiltering/Prefiltering.cpp:169`). With diagonal scoring on, one best diagonal is kept per target before the threshold (`src/prefiltering/QueryMatcher.cpp:149`). The histogram walk then cannot fill a cap of size \(|E|\), so `computeScoreThreshold` returns 0 and the floor is `--min-ungapped-score` 15. The sensitivity-scaled k-mer threshold is still applied (`src/prefiltering/Prefiltering.cpp:202`, then `src/prefiltering/QueryMatcher.cpp:241–244`). This mode does not list every target.

## (c) `--split` and `--split-mode`

Yes. They change prefilter output whenever the resulting split count is above 1, and the default settings choose that count from the machine.

`--split` 0 means automatic, and `--split-mode` 2 means automatic (`src/commons/Parameters.cpp:54–55`). `Util::computeMemory(0)` uses 90% of `getTotalSystemMemory()` (`src/commons/Util.cpp:584–589`). If the one-split estimate exceeds \(0.9\) times that limit, a user-requested query split is rejected and the automatic mode becomes a target split with `minimalNumSplits` taken from `optimizeSplit` (`src/prefiltering/Prefiltering.cpp:275–321`). `--split` 0 then stores that count (`:335–340`).

On a target split with count above 1, the per-split cap becomes \(\max(1,\ \mathrm{max\text{-}seqs}/\mathrm{split} + 4\sqrt{\mathrm{max\text{-}seqs}/\mathrm{split}})\) (`src/prefiltering/Prefiltering.cpp:356–360`). Each split is a residue-balanced slice (`:734–735`) and keeps only its own shortened list (`QueryMatcher.cpp:45`). `mergeTargetSplits` concatenates those lists and sorts them (`src/prefiltering/Prefiltering.cpp:462–471`). The merge has no second truncation back to the original `--max-seqs`. A target that would miss a global top-300 can survive in a sparse slice, and a target inside the global top-300 can miss the shortened cap of a dense slice.

A query split does not take that shortened-cap branch. The branch requires `TARGET_DB_SPLIT` (`:358`). A query split with count above 1 and `-k` 0 still changes \(k\), because `setupSplit` divides the amino-acid count by the split count before `computeKmerSize` (`:351–353`), and the k-mer threshold depends on \(k\).

`--prefilter-mode` 2 does not run `prefilter` (`data/workflow/blastp.sh:60–61`), so these two flags are not on that path.

## (d) Globals that need pinning

The target residue count needs a pin and does not have one. `Alignment` and `ungappedprefilter` both pass `getAminoAcidDBSize()` into `EvalueComputation` (`src/alignment/Alignment.cpp:263`, `src/prefiltering/ungappedprefilter.cpp:537`). `Alignment::run` domain-splits the loop with `decomposeDomainByAminoAcid` (`src/alignment/Alignment.cpp:223`) and still passes the opened database's residue count. That split is not a pin. A subset database is a different opened database, and its count is the one the E-value uses. The opened align list (`src/commons/Parameters.cpp:390–417`), prefilter list (`:419–453`), ungapped-prefilter list (`:455–472`), and search-workflow additions (`:1329–1340`) contain no parameter that replaces that count. A shard therefore computes a different E-value from the same raw score, and the default `-e` 0.001 admits a different set. `resultToBuffer` writes the value (`src/alignment/Matcher.cpp:288`), so the records differ even for pairs that pass on both sides. Raising `-e` to the largest finite double would make `res.eval <= evalThr` true for every finite E-value; the printed E-value would still be the shard's, because nothing in the opened source substitutes the full-database residue count.

On any command that still runs the k-mer prefilter, two further quantities have to be pinned or the threshold moves:

- \(k\), by an explicit `-k`. Left at 0, it follows the target amino-acid count and the split count (`src/prefiltering/IndexTable.h:439–447`, `src/prefiltering/Prefiltering.cpp:351–353`).
- the split count, by `--split` 1. Left at 0 with `--split-mode` 2, it follows 90% of system RAM (`src/commons/Util.cpp:584–589`, `src/prefiltering/Prefiltering.cpp:308–340`).

The rank cutoff is the cut in (b), not a statistic with a pin. Local composition bias and the default BLOSUM62 \(\lambda, K\) are fixed once the sequence, the matrix file, and the gap costs are fixed. They are not database-wide statistics on this command.

## Distance from the default

The default amino-acid `mmseqs search` differs from a cut-removing command as follows.

`--prefilter-mode` 2 is the one flag that leaves the rest of the default command in place and removes the top-300 cut. It replaces the prefilter with an all-targets alignment: `fake_pref` feeds every target id to `align`, and the amino-acid aligner scores the full pair. `--max-seqs` 300, `-s` 5.7, `-e` 0.001, `--alignment-mode` 2, `--split` 0, `--split-mode` 2, and `-k` 0 stay at their defaults. The split and \(k\) flags are not consulted, because `prefilter` is not run. `-e` 0.001 is consulted, and it still reads the unpinned residue count. This command is not \(\theta^{\mathrm{mm}}_{\mathrm{safe}}\).

`--max-seqs` set to at least the target entry count is the other cut-removing change. It differs from the default by that one value. It leaves the k-mer prefilter, the ungapped floor of 15, the default memory split, and the same unpinned residue count.

No opened flag combination removes the cut and pins the residue count. The label is REFUSE.

## Obligations

O1 stays open. This note does not show that any command's output on a partition equals its output on \(E\). A source label is not that equality.

O8 stays open. No binary was run. The default thread count is taken from the environment or the machine (`src/commons/Parameters.cpp:2381–2394`). This note does not prove byte identity across threads or machines.

The global-dependency part of O6 stays undischarged. The residue count is identified in (d) and is not pinned. Naming it does not discharge it.

## Prior art, named and not re-read

Steinegger and Söding, Nature Biotechnology, 2017, is the MMseqs2 paper. This contract cites release 18, commit `8cc5ce367b5638c4306c2d7cfc652dd099a4643f`, which is later than that paper. The paper was not opened for these claims.

Yoo et al., iSeqSearch, PeerJ, 2025, is prior work on concordance and extra hits. It is not a claim of ordered-byte identity. That paper was not opened for these claims.

## Files opened at `8cc5ce367b5638c4306c2d7cfc652dd099a4643f`

- `src/mmseqs.cpp`
- `src/workflow/Search.cpp`
- `src/commons/Parameters.h`
- `src/commons/Parameters.cpp`
- `src/commons/Util.cpp`
- `src/commons/DBReader.cpp`
- `src/commons/DBWriter.cpp`
- `src/commons/SubstitutionMatrix.cpp`
- `src/prefiltering/Prefiltering.h`
- `src/prefiltering/Prefiltering.cpp`
- `src/prefiltering/QueryMatcher.h`
- `src/prefiltering/QueryMatcher.cpp`
- `src/prefiltering/IndexTable.h`
- `src/prefiltering/ungappedprefilter.cpp`
- `src/alignment/Alignment.cpp`
- `src/alignment/Matcher.cpp`
- `src/alignment/EvalueComputation.h`
- `src/alignment/StripedSmithWaterman.h`
- `src/alignment/StripedSmithWaterman.cpp`
- `data/workflow/blastp.sh`
- `data/workflow/searchslicedtargetprofile.sh`

## UNOPENED

`CacheFriendlyOperations` (the L2-cache binning called from `QueryMatcher::initDiagonalMatcher`). The SLS implementation behind `evaluer.area` (`sls_alignment_evaluer.hpp`). `Prefiltering::optimizeSplit`. No claim in this contract depends on those bodies.

The next check that would reopen a safe command is a later commit that adds a parameter for the residue count passed to `EvalueComputation`. That check is not started.
