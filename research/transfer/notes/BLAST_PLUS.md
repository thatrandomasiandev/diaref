# BLAST+ as a Halo transfer target

Date accessed: 2026-11-18.

Question: can unmodified NCBI BLAST+ reprint a full new-release `blastp` search's exact ordered output bytes by replaying a candidate subset, under a contract read from the current source? Halo's signatures, query and reference halos, global pin, and refusal were built for DIAMOND 2.2.5 neighbor-window coupling. TARE already refused BLAST+ 2.14.1 at the contract gate. That refusal is a gate fact. It is not evidence of neighbor coupling.

## 1. Citation block

Tool: NCBI BLAST+ `blastp`, stable release **2.17.0**.

- FTP `VERSION` file reads `2.17.0`: https://ftp.ncbi.nlm.nih.gov/blast/executables/blast+/VERSION
- `LATEST` and `2.17.0/` hold `ncbi-blast-2.17.0+-src.tar.gz`, timestamp 2025-07-01 13:16. The tarball was not unpacked (28 MB). https://ftp.ncbi.nlm.nih.gov/blast/executables/blast+/2.17.0/
- Release announcement, 21 July 2025: https://blast.ncbi.nlm.nih.gov/doc/blast-news/2025-BLAST-News.html
- Release notes, Bookshelf, created 12 March 2013. One fetch of https://www.ncbi.nlm.nih.gov/books/NBK131777/ reports last update 22 July 2025 and describes 2.17.0; a second fetch of the same URL reports last update 24 October 2023 and stops at 2.15.0. The 2.17.0 feature list used below is the news page plus the July 2025 notes fetch. **DOCS-ONLY** for the changelog sentences.

Source revision read: public GitHub mirror `ncbi/ncbi-cxx-toolkit-public` commit `7970fdb2c9d4c1891c2f22e94d5da8a5e1f43854`, committer date 2025-07-01T12:44:56Z. That tree contains `kBlastMajorVersion = 2`, `kBlastMinorVersion = 17`, `kBlastPatchVersion = 0` in `src/algo/blast/core/blast_engine.c` lines 81–83. The version-bump commit is `af393bc9ff24` (2025-04-02, "Bump version for 2.17.0 release"). `7970fdb2` is the last commit at or before the FTP tarball timestamp; its message is unrelated (`SourceFeatBlkList`). There is no git tag named `2.17.0` on this mirror. Raw file URLs are `https://raw.githubusercontent.com/ncbi/ncbi-cxx-toolkit-public/7970fdb2c9d4c1891c2f22e94d5da8a5e1f43854/<path>`.

This is not GitHub `master` on 2026-11-18. After the release, `blast_stat.c` changed on 2026-01-08 (`3bb5fe34cc54`, memory leak in `Blast_ScoreBlkMatrixFill`) and `blast_args.cpp` changed again, including 2025-12-29 (tblastx word size). Those commits are outside 2.17.0.

Files and the revision of each file inside that tree:

| Path | Last change at or before the pin | What was read |
|---|---|---|
| `src/algo/blast/core/blast_stat.c` | `110f18272b1c`, 2025-03-06, "Change default gap penalties for PAM250". LXR `$Id: blast_stat.c 104095 2025-03-06 13:42:37Z camacho` matches this date. | `BLAST_ComputeLengthAdjustment`, `BLAST_SpougeStoE` |
| `src/algo/blast/core/blast_setup.c` | `7068e64a624e`, 2025-01-17 | `BLAST_CalcEffLengths`, `gbp->db_length` |
| `src/algo/blast/core/blast_parameters.c` | `c1224df851b1`, 2024-09-03 | preliminary E stretch, restricted-align gate |
| `src/algo/blast/core/blast_hits.c` | `d48f2ceed4da`, 2025-03-14 | `GetPrelimHitlistSize`, E-value/OID sort |
| `src/algo/blast/core/blast_kappa.c` | `f2322348a4cd`, 2023-06-28 | bit score, redo cutoff, SEG, which redo runs |
| `src/algo/blast/composition_adjustment/redo_alignment.c` | no commit on this directory from 2024-01-01 through the pin | protein window, composition, both keep tests |
| `src/algo/blast/composition_adjustment/compo_heap.c` | same | heap order |
| `src/algo/blast/composition_adjustment/compo_mode_condition.c` | same | mode-2 rule |
| `src/algo/blast/blastinput/blast_args.cpp` | `3720985e0e0d`, 2025-06-04, CSV quoting | `-searchsp` / `-dbsize`, threads |
| `src/algo/blast/blastinput/blastp_args.cpp`, `cmdline_flags.cpp` | in the pin | task and CLI defaults |
| `src/algo/blast/api/blast_prot_options.cpp`, `blast_options_handle.cpp` | in the pin | task presets |
| `src/app/blast/blastp_app.cpp` | in the pin | automatic `-mt_mode` |
| `src/algo/blast/core/blast_gapalign.c` | `3d4f133d899f` is post-release (2025-12-23); the pin copy was read | restricted gapped alignment |
| `src/algo/blast/core/blast_aascan.c`, `aa_ungapped.c`, `blast_nascan.c` | in the pin | per-sequence scan bounds |
| `src/objtools/align_format/tabular.cpp`, `tabular.hpp`, `align_format_util.cpp` | in the pin | outfmt rounding |
| `include/algo/blast/core/blast_options.h`, `blast_encoding.h` | in the pin | defaults, sentinels |

2.14.1 anchor: TARE's binary is BLAST+ 2.14.1. `blast_kappa.c` and `composition_adjustment/` were last touched 2023-06-28, before 2.14.1 (FTP directory date 2023-11-03) and were not touched again before 2.17.0. The CBS redo read here is the same file history as 2.14.1. `blast_stat.c` did change after 2.14.1 (PAM250 gap penalties, 2025-03-06); that commit message does not describe the length-adjustment or Spouge functions. Automatic `-mt_mode` is documented as a 2.15.0 change (release notes, 31 October 2023) and is present in `blastp_app.cpp` in the 2.17.0 tree. The 2.14.1 probe did not exercise it.

User manual: https://www.ncbi.nlm.nih.gov/books/NBK279684/ (appendices, including "Outline of the BLAST process"). Table C3 says it reflects BLAST+ 2.2.27. Where the manual and the 2.17.0 source disagree, the source is the contract and the manual is marked **DOCS-ONLY**.

TARE measurement re-read, not re-run: `pipeline/results/blast_diagnosis/rootcause.md` in the integration-gate tree (git `10c3c81` for the diagnosis job, `f2f1f189` for the pilot). BLAST+ 2.14.1 `blastp`, Swiss-Prot 2026_03, 20 queries, `-max_target_seqs 100000 -evalue 1000 -num_threads 4`, default composition-based statistics, `OLD_FSC` unset. One HSP changed between a half and the whole (different interval and bit score). `-dbsize 209017843` restored that line and made each pinned half equal the whole table restricted to that half, in whole-file order. `-searchsp` restored the interval and the bit score, not the printed E-value. `-comp_based_stats 0` and `1` did not reproduce mode 2. Stock versus stock was byte-identical. The shipped gate refused before the pin: `duplicate rows have no row-index column` (`PIN_EXACT_GATE_DID_NOT_SHIP`). These are **FINITE-EVIDENCE** for that probe. They are not a universal law.

## 2. Practical role

`blastp` is the protein-protein search people run on a local copy of UniProt (Swiss-Prot or TrEMBL) or on `nr`, then again after the next release. A release adds sequences, deletes sequences, and replaces records. NCBI distributes prebuilt databases that change daily (`update_blastdb.pl`); a local `makeblastdb` rebuild assigns ordinal ids in the new database.

Exact output bytes matter because the usual tabular line is the interface to everything downstream. The default outfmt 6 fields are `qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore`. The E-value on a fixed alignment moves when the database length moves, because the default printer uses Spouge's finite-size correction with `gbp->db_length` as the database factor (`BLAST_SpougeStoE`). A cache of the previous release's lines is already the wrong file after a pure append, before any alignment changes. A byte diff cannot tell that statistic change from a real HSP change unless the contract separates them.

The realistic update is not "append only, same order, search the tail." UniProt and `nr` replace accessions and reorder. The desired artifact is the byte-identical outfmt of one unmodified `blastp` against the full new database.

## 3. Distinct dependency mechanism

`blastp` in this tree does not extend a seed across the next database sequence.

The engine takes one ordinal id from `BlastSeqSrcIteratorNext`, then `BlastSeqSrcGetSequence` (`blast_engine.c`). The amino-acid scan walks `subject->sequence` until it "fell off the end of the sequence" (`blast_aascan.c`). Ungapped protein extension stops at `subject->length` (`aa_ungapped.c`). For an untranslated subject, the composition-adjustment window is the whole subject: `s_WindowsFromProteinAligns` builds `s_WindowInfoNew(0, sequence_length, ...)`, and `s_GetComposition` then counts `left = 0; right = length` with the comment "Use the whole subject to compute the composition" (`redo_alignment.c`). The 200-residue `kWindowBorder` is used only when the query or the subject is translated (`s_WindowsFromAligns`). The redo copies `self->length` bytes of that subject into a buffer whose first and last bytes are set to 0 (`blast_kappa.c`, `s_DoSegSequenceData` call site). `kProtSentinel` is `NULLB` (`blast_encoding.c`). MegaBLAST's nucleotide scan comments state that a sentinel byte stops the scanner from walking off that subject array (`blast_nascan.c`, the width-4/5 and unaligned-stride comments). That is a per-subject bound.

DIAMOND 2.2.5's neighbor-window fingerprint is the coupling Halo was built to sign. The `blastp` path read here consumes one subject of that subject's length. A neighboring record's residues are not an input to the seed, the extension, or the composition count.

What does couple records is scalar database state, plus a competitive hit list:

1. Database length `n`. `-dbsize` writes `BlastEffectiveLengthsOptions.db_length` (`SetDbLength`). `BLAST_CalcEffLengths` uses that value when it is positive, otherwise the real length. The same override is copied to `sbp->gbp->db_length` (`blast_setup.c` 913–922). `BLAST_SpougeStoE` scales the pair E-value by `gbp->db_length / n_`. With `OLD_FSC` unset, `gbp` is the default finite-size path, so the printed E-value of a fixed alignment tracks `-dbsize`.

2. Sequence count `N`. The length adjustment is the integer fixed point of

   `f(ell) = beta + (alpha/lambda) * (log K + log((m - ell)*(n - N*ell)))`

   (`BLAST_ComputeLengthAdjustment`). `N` is `dbseq_num` if that option is positive, otherwise the real sequence count (`blast_setup.c` 737–740). `SetDbSeqNum` exists on the API and the protein defaults set it to 0, meaning "use the real count" (`blast_prot_options.cpp`). No flag in `blast_args.cpp` assigns it. `-dbsize` does not pin `N`. Effective search space is still ` (n - N*ell) * (m - ell) ` even when `n` was overridden; a comment cites SB-902 for refusing to skip that subtraction (`blast_setup.c` 826–843).

3. Preliminary score cutoff. When `gbp` is filled and composition mode is greater than 1, the preliminary cutoff is `BLAST_SpougeEtoS(5 * evalue, ..., avg_subject_length)` (`blast_parameters.c` 935–941). The length passed in from setup, when `gbp` is on, is `BlastSeqSrcGetMinSeqLen`, the shortest sequence actually in the database (`blast_setup.c` 969–985). `-dbsize` does not pin that minimum. Mode 2 is greater than 1, so the default command stretches the preliminary expect by 5. Mode 1 does not take this branch.

4. Competitive preliminary list, then a final top list. `GetPrelimHitlistSize` (`blast_hits.c` 43–70) is not "the first N sequences in the file that pass E." With composition statistics on and `ADAPTIVE_CBS` unset: if `-max_target_seqs` is at most 500, the preliminary list holds 1050 subjects; if it is above 500, the preliminary list holds `2*N+50`. The manual outline's `N_i = 2*N+50` matches the code at the default 500 (1050) and above 500. Below 500 the code still uses 1050. **DOCS-ONLY** for the manual's formula when `N < 500`. After composition redo, subjects are ordered by E-value, then score, then ordinal id (`s_EvalueCompareHSPLists`, `blast_hits.c` 3077–3106; the same three keys are in `s_CompoHeapRecordCompare`). The reported list is the best `hitlist_size` of the subjects that entered the preliminary list and survived the final E-value. A subject that never entered the preliminary list is not redone. Madden, Busby, and Ye (2018) already called this CBS limitation a shortcoming: the final composition step is applied only to a limited number of sequences. The 2.17.0 source still does that.

5. Ordinal ids are the tie-break inside the database being searched. A subset built as its own database has its own ordinals. The manual says ties break by database order (**DOCS-ONLY** for the phrase; the comparator is source). Relative order of two subjects matches the parent database only when their order in the subset matches their order in the parent.

6. Automatic thread mode reads the real residue count, not `-dbsize`. Default `-mt_mode` is 0 ("auto"). If threads are greater than 1 and the mode is not forced to split-by-database, `blastp_app.cpp` compares `seqdb->GetTotalLength()` with 740,000,000 residues for word size at most 4 (2,500,000,000 for word size above 4). Below that cutoff, a query file longer than 200,000 bytes takes the split-by-queries path. `-dbsize` is not an input to this branch. This code is in 2.17.0. The 2.14.1 probe did not have it.

Karlin–Altschul `lambda` and `K` for the default matrix, and the Gumbel block apart from `db_length`, come from the named matrix and gap costs (`BLAST_GetAlphaBeta` in `BLAST_CalcEffLengths`), not from a residue census of the FASTA. The bit score is `(score * lambda * scoreDivisor - logK) / ln(2)` (`blast_kappa.c` 111–113). Database length is not an input to the bit score.

## 4. Why TARE support does not already solve it

TARE can declare `--pin '-dbsize {total_entry_length}'`. On the 2.14.1 Swiss-Prot half probe, that pin reproduced the unpinned whole table restricted to each half, in whole-file order, including the one HSP whose interval had changed. The shipped gate never applied the pin. The unpinned fit refused because duplicate tabular rows have no row index (`reference_fit.py`, `index_candidates`). The paper text refused at R1 because the unpinned probes print a different alignment. Both statements are in `rootcause.md`. Neither statement is a proof that `blastp` reads a neighbor.

TARE's pin language substitutes `{entry_count}` and `{total_entry_length}` only. There is no per-query placeholder, so `-searchsp` cannot be a reference-only pin: it is one number per query context, and in this source setting it also forces `OLD_FSC` and returns before `-dbsize` is applied (`blast_args.cpp` 303–306 and 2565–2571). That matches the 2.14.1 measurement: `-searchsp` restored the interval and the bit score, and the printed E-value stayed wrong. `-searchsp` is the wrong pin for default Spouge output.

TARE already pins a global size for HMMER (`-Z`) and Infernal and replays unchanged records. A BLAST result that is only `-dbsize` plus pairs that do not read each other is the same kind of scalar pin on a second binary. It does not implement, test, or justify Halo's neighbor signature.

The rootcause paragraph that places the keep decision in `Blast_RedoOneMatchSmithWaterman` describes a real function. It is not the default branch. `smithWaterman` is true only when `eTbackExt == eSmithWatermanTbck` (`blast_kappa.c` 3039), which `-use_sw_tback` sets. The protein defaults set dynamic-programming traceback (`blast_prot_options.cpp`, `SetGapTracebackAlgorithm(eDynProgTbck)`). TARE's argv did not pass `-use_sw_tback`. On the default branch, `do_link_hsps` is `do_sum_stats` (`blast_kappa.c` 2428), gapped `blastp` sets `do_sum_stats` false (`blast_options.c` 1460–1470), and the redo then sets `cutoff_s = 1` (`blast_kappa.c` 2454–2456). `Blast_RedoOneMatch` keeps the redone alignment when `score >= cutoff_s` (`redo_alignment.c` 1271). The Smith-Waterman test `searchsp * exp(-(Lambda * score) + logK) < cutoff_e` (`redo_alignment.c` 1456–1464) runs on the `-use_sw_tback` path. The database-length dependence that the probe actually exercised is the preliminary Spouge cutoff and the printed E-value, both of which see `db_length`, plus whatever preliminary HSP that cutoff lets through as the seed of the redo.

## 5. What a Halo success would exercise

A `blastp` exact-replay success would not exercise Halo's neighbor-signature repair.

It would exercise a scalar length pin, a refusal when sequence count, minimum length, the preliminary cap, ordinal order, or thread mode is not controlled, and a merger that reprints lines in the full database's order. That is a second codebase for a pin TARE already uses. It is not evidence that the DIAMOND halo transfers.

`blastp` does exercise: whole-database length in cutoffs and printed E-values; whole-database sequence count inside the length adjustment; the shortest sequence's length inside the preliminary Spouge cutoff; a preliminary top list that is larger than the reported list and still finite; ordinal-id tie breaks; and, on the default expect value of 10 with threads left at 1, an approximate gapped alignment that turns on when the best ungapped score is below a multiple of that same database-dependent cutoff (`blast_gapalign.c` 3729–3783, `RESTRICTED_ALIGNMENT_WORST_EVALUE` 10.0). The 2.14.1 probe set `-evalue 1000`, so that approximate aligner was off.

`blastp` does not, on the source read here, exercise a neighbor-byte window, a mask that spills into the next record, or a query-to-query score coupling. Query effective search spaces are per context (`BLAST_CalcEffLengths`). CBS subject SEG uses the fixed instruction string `"S 10 1.8 2.1"` on the subject being redone (`blast_kappa.c` 1416, 1625–1635). The command-line default for `blastp` is `-seg no` (`blastp_args.cpp` sets `kFilterByDefault` false; `blast_args.cpp` 3738–3741), so the usual command does not SEG the query. The redo can still SEG that one subject.

## 6. Layered findings

`P = J ∘ F ∘ L ∘ T` for `blastp`.

| Layer | Finding | Label |
|---|---|---|
| T | CLI default `-seg no` for task `blastp`. SEG, when on, is a per-sequence filter (`CFilteringArgs`). | SOURCE-ESTABLISHED |
| T | `-soft_masking` defaults false for protein (`kDfltArgLookupTableMaskingOnlyProt`). | SOURCE-ESTABLISHED |
| T | Inside CBS redo, the subject copy can be SEG'd with `"S 10 1.8 2.1"` on that subject alone, unless the near-identical test skips it. | SOURCE-ESTABLISHED |
| T | Mode 2 matrix rule uses the query composition and the subject composition. For untranslated `blastp` those counts cover the whole subject, not an alignment window and not the next record. Mode choice uses length ratio 3, composition distance 0.16, angle 70 degrees, and a high-pair rule (`compo_mode_condition.c`). | SOURCE-ESTABLISHED |
| T | `blastp-short` switches to PAM30, gap 9/1, word size 2, expect 20000, and clears filters. `blastp-fast` uses word size 5, a compressed lookup, and chaining (`blast_options_handle.cpp` 388–399). | SOURCE-ESTABLISHED |
| L | One OID is fetched and scanned up to that sequence's length. Protein sentinel is `NULLB`. MegaBLAST comments guard the end of that subject. | SOURCE-ESTABLISHED |
| L | `-dbsize` overrides `n` and `gbp->db_length`. It does not override `N` or `BlastSeqSrcGetMinSeqLen`. | SOURCE-ESTABLISHED |
| L | Volumes, padding, and whether `makeblastdb` ordinals follow FASTA order were not read. The sort key is the ordinal in the database being searched. | ASSUMPTION if one equates ordinal with FASTA order; the ordinal key itself is SOURCE-ESTABLISHED |
| L | Automatic `-mt_mode` compares real `GetTotalLength()` to 7.4e8 residues (default word size). `-dbsize` is not consulted. | SOURCE-ESTABLISHED |
| F | Words, ungapped extension, and gapped extension for `blastp` are bounded by the subject length. X-drop values are in bits from the task (`BLAST_UNGAPPED_X_DROPOFF_PROT` 7, gap 15, final 25). | SOURCE-ESTABLISHED |
| F | Default CBS mode is `"2"` (`kDfltArgCompBasedStats`), mapped to `eCompositionMatrixAdjust`. Mode 0 and mode 1 are different adjustments. Ungapped search rejects composition adjustment. | SOURCE-ESTABLISHED |
| F | Preliminary cutoff uses effective search space. With `gbp` and mode > 1, the expect is multiplied by 5 and the subject length argument is the database minimum. | SOURCE-ESTABLISHED |
| F | Preliminary list size is 1050 when CBS is on, `ADAPTIVE_CBS` is unset, and the reported cap is ≤ 500; otherwise `2*N+50` when the cap is > 500. This is a capped preliminary list, then a final top list. It is not a true top-k of every subject that would pass the final E-value. | SOURCE-ESTABLISHED |
| F | Default redo (`Blast_RedoOneMatch`) keeps score ≥ 1 because sum statistics are off. The Smith-Waterman E-value keep test runs when `-use_sw_tback` is set. | SOURCE-ESTABLISHED |
| F | After redo, the heap keeps by E-value, score, then subject index, and drops above the user expect value. | SOURCE-ESTABLISHED |
| F | Default expect 10 turns on restricted (approximate) gapped alignment, which then keys off the database-dependent cutoff. TARE's `-evalue 1000` turns it off. | SOURCE-ESTABLISHED for the gate; the approximate aligner's effect on bytes is not measured |
| F | `-culling_limit` defaults to 0 (off). `-max_hsps` unset means no per-subject HSP cap in `SetMaxHspsPerSubject(0)`. | SOURCE-ESTABLISHED |
| F | `ADAPTIVE_CBS` in the environment changes the preliminary cap. Unset is the usual command. | SOURCE-ESTABLISHED |
| J | outfmt 6 pident is `100 * nident / length`, printed with 3 digits (`tabular.hpp` `x_PrintPercentIdentical`). E-value ≥ 10 prints with `%2.0lf`; bit score ≤ 99.9 prints with `%4.1lf` (`GetScoreString`). E-values in `[1e-180, 0.0009)` are rewritten with a 2-digit scientific format (`tabular.cpp` `SetScores`). | SOURCE-ESTABLISHED |
| J | Within a query, subject order is E-value, then score, then ordinal id. E-values below `1e-180` compare equal. `qsort` is not stable when the comparator returns 0. | SOURCE-ESTABLISHED |
| J | Query blocks follow query index in the options/context loop. A cross-query seed through a failed sentinel was not traced. | SOURCE-ESTABLISHED for per-context search space; sentinel placement between concatenated queries was not read |
| J | On the 2.14.1 probe, pinned halves matched the filtered whole file in order. That sample cannot separate "same relative order" from "no ties." | FINITE-EVIDENCE |
| J | Rounding can hide an `N`-driven change in a printed E-value. The probe's "N did not move a cell" is that observation. | FINITE-EVIDENCE |
| contract | Two stock runs with 4 threads were byte-identical on that 2.14.1 probe. | FINITE-EVIDENCE |
| contract | 2.17.0 release notes say a duplicate-alignment bug under default CBS was fixed. No 2024–2025 commit on `blast_kappa.c` or `composition_adjustment/` uses that description. | DOCS-ONLY |

## 7. Usual command and restricted command

Usual command, the defaults this tree actually installs for `blastp`:

```
blastp -query Q -db R -task blastp
```

Implied, from the sources above: matrix BLOSUM62, gap open 11 and extend 1 (protein defaults in the options handle; the numeric gap constants were not re-quoted here), word size 3, `-evalue 10`, `-max_target_seqs 500`, `-comp_based_stats 2`, `-seg no`, `-soft_masking false`, sum statistics off, `-use_sw_tback` off, culling off, `-outfmt 0`, `-num_threads` at the minimum (1), `-mt_mode 0` when the key is registered. `ADAPTIVE_CBS` and `OLD_FSC` unset. Restricted gapped alignment is eligible because expect is 10.

A threaded production command adds `-num_threads` greater than 1 and leaves `-mt_mode` at 0. That is the command that can switch paths at 7.4e8 residues.

Restricted command a replay would have to freeze, still unmodified `blastp`:

```
blastp -query Q -db SUBSET -task blastp \
  -dbsize FULL_RESIDUE_COUNT \
  -comp_based_stats 2 \
  -seg no -soft_masking false \
  -evalue 10 \
  -max_target_seqs 500 \
  -num_threads 1 -mt_mode 2 \
  -outfmt '6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore'
```

Do not pass `-searchsp`. Do not set `OLD_FSC` or `ADAPTIVE_CBS`. Do not use `blastp-fast` or `blastp-short`. Do not turn on `-use_sw_tback` unless the full search did. The subset database must contain exactly the candidate subjects, built so that ties can be reordered by the full database's sequence order rather than by the subset's ordinals. The merger has to emit query blocks in query order and, inside a query, lines in E-value, bit-score, then full-database order.

`-max_target_seqs 500` is the usual cap. It does not make the preliminary list equal to a true final top-500 of the whole database. A replay that keeps 500 must either refuse when the full search fills the cap, or pass a cap large enough that the preliminary list cannot drop a subject the full search would have redone. TARE's 100000 is that second choice on Swiss-Prot. It is not the usual command, and it is not a proof for `nr`.

## 8. Gates

1. Complete candidate selection. **Not met by "new and edited records."** Every query can gain or lose a reported subject when a new sequence enters the preliminary list or when E-values move. The preliminary list is competitive and finite (SOURCE-ESTABLISHED). On the 2.14.1 probe, `only_whole` was 0 with a cap of 100000 (FINITE-EVIDENCE that the cap did not bind there).

2. Context and state preservation. `-dbsize` preserves `n` and the Spouge database factor (SOURCE-ESTABLISHED). It does not preserve `N`, the minimum sequence length, the real length read by `-mt_mode`, or ordinal ids (SOURCE-ESTABLISHED). The 2.14.1 halves did not move a printed cell through the unpinned `N` (FINITE-EVIDENCE).

3. Exact ordered output. Plausible only for the restricted command plus a merge by full-database order, and only when the preliminary cap does not bind and the approximate aligner is either off or identical on both sides. Shown for one 2.14.1 pinned-half probe (FINITE-EVIDENCE). Not shown for 2.17.0, for `-evalue 10`, or for a database above the thread-mode cutoff.

4. Enforceable refusal. A checker can refuse, without trusting the search, when: the reported list length equals `-max_target_seqs`; two printed rows tie on the sort key the comparator can still call equal; `ADAPTIVE_CBS` or `OLD_FSC` is set; the task is not `blastp`; composition mode is not 2; `-searchsp` is set; threads are above 1 and `-mt_mode` is 0 while the real lengths sit on opposite sides of 7.4e8; the subset's minimum length differs from the full database's and no separate check has shown the cutoff inert. Duplicate identical outfmt lines are already a TARE refusal. That check is real (FINITE-EVIDENCE that the 2.14.1 gate fired). It is not a neighbor-halo check.

5. Useful end-to-end evaluation for Halo. A pass of the restricted command would show that this binary can be pinned and refused. It would not show that a neighbor signature is necessary or sufficient. Using it as a Halo headline would measure the wrong mechanism.

## 9. Failure of the obvious replay

The obvious plan is: keep cached hits for unchanged records, search only new and edited records, pass `-dbsize` of the full new database, concatenate.

That fails when a new sequence occupies a preliminary-list slot that an old sequence occupied in the joint search. The old sequence is then never redone, while the cache still holds it, or the new search returns it and the joint search would not have. `-dbsize` restores the score cutoff and the printed E-value of alignments that are actually computed. It does not put a displaced subject back into the preliminary list. Concatenation also emits the wrong order whenever a new hit must sit between two cached hits, and whenever an E-value tie must follow the full database's ordinal order rather than the order of the two files. The 2.14.1 probe did not see this because the cap was 100000 and `only_whole` was 0. The usual cap is 500, with a preliminary list of 1050.

A second, independent failure sits on the default expect value. Restricted gapped alignment turns on from the database-dependent cutoff. The TARE probe used `-evalue 1000` and did not run that aligner. A third sits on threaded `nr`-scale searches: a subset that falls below 7.4e8 residues can take split-by-queries while the full database takes split-by-database. Whether those two paths print the same bytes is unresolved. The branch itself is real, and `-dbsize` does not lock it.

## 10. Recommendation

**Boundary.**

Narrow the database-wide dependency to a pin-and-refuse scalar contract: `-dbsize` for `n`, an explicit check or refusal for `N` and for the minimum sequence length, a frozen `-mt_mode`, and a refusal when the preliminary cap can bind. Do not build a neighbor halo for `blastp` from this source. Do not qualify BLAST+ as evidence that Halo's neighbor-signature repair transfers. Reject the obvious cached-hits-plus-new-records replay.

The qualification that dies first is " `-dbsize` is the whole contract." On a usual `-max_target_seqs 500` search, a newly inserted sequence displaces an old subject in the preliminary list of 1050, the redo never sees the old subject, and the pinned subset search cannot reprint the joint output. If the cap is raised until it cannot bind, the next place the same claim dies is the unpinned minimum length or `N` moving a preliminary cutoff or a printed E-value that survives `%2.0lf`, on a split less uniform than the Swiss-Prot halves, or the thread-mode switch at 7.4e8 residues with `-num_threads` greater than 1.

## 11. Unresolved source questions

- Whether split-by-queries and split-by-database emit the same outfmt bytes when the hit set is the same. The branch is source-established. The byte claim is not.
- Whether `N` or `BlastSeqSrcGetMinSeqLen`, with `-dbsize` set, moves a printed cell on any database other than the 2.14.1 Swiss-Prot halves. The formula says they can. The probe says they did not there.
- The body of `s_RestrictedGappedAlign` versus `Blast_SemiGappedAlign`: the default expect enables the choice; the interval effect is unread.
- Where concatenated queries write `kProtSentinel`, and whether a word can cross it. Per-context search space was read. The sentinel write was not.
- `makeblastdb` ordinal assignment versus FASTA order, and ordinals across volumes.
- Which lines the 2.17.0 "duplicate alignments under default composition-based statistics" fix changed. The CBS files' history does not name it.
- Byte identity of the FTP `ncbi-blast-2.17.0+-src.tar.gz` with commit `7970fdb2`. The tarball was not opened. The version constants in that commit match 2.17.0, and no later commit exists before the tarball timestamp.
- Whether the 2026-01-08 `Blast_ScoreBlkMatrixFill` leak fix, which is outside 2.17.0, touches any statistic used above. The commit message does not say so. It was not diffed.

## 12. Papers

Quality is trust / provisional / weak. What not to reinvent follows each one.

**Camacho, Coulouris, Avagyan, Ma, Papadopoulos, Bealer, Madden. BLAST+: architecture and applications. BMC Bioinformatics 10:421, 15 December 2009.** DOI 10.1186/1471-2105-10-421. PMC2803857. https://pmc.ncbi.nlm.nih.gov/articles/PMC2803857/

Trust, as the architecture paper. This session read the PMC abstract and background, not a line-by-line methods pass. It establishes the C++ rewrite, query concatenation as a design idea, chunking of long sequences, and database masking. It does not establish the 2.17.0 `-dbsize` contract. Do not cite it as the source of composition mode 2 or of `GetPrelimHitlistSize`.

**Altschul, Wootton, Gertz, Agarwala, Morgulis, Schäffer, Yu. Protein database searches using compositionally adjusted substitution matrices. FEBS J. 272:5101–5109, October 2005.** DOI 10.1111/j.1742-4658.2005.04945.x. https://pmc.ncbi.nlm.nih.gov/articles/PMC1343503/

Trust for the database-search use of compositional adjustment. PMC text read, including the length-ratio criterion (longer/shorter below 3) and the composition-distance criterion (below 0.16), and the statement that adjustment is a final step on alignments whose preliminary E-value is under a threshold. The 2.17.0 conditional rule in `compo_mode_condition.c` uses those two numbers plus an angle threshold of 70 degrees and a high-pair test. Do not treat the 2005 paper as a specification of the preliminary list size or of `-dbsize`.

**Yu and Altschul. The construction of amino acid substitution matrices for the comparison of proteins with non-standard compositions. Bioinformatics 21:902–911, 2005.** The 2.17.0 help string for `-comp_based_stats` 2 and 3 cites this pagination ("conditioned on sequence properties" for 2, "unconditionally" for 3). **DOCS-ONLY** this session: the PDF was not opened. The implementation of the conditional test was read in `compo_mode_condition.c`. Do not invent a DOI. Do not describe mode 2 as only the Yu–Altschul matrix paper or only the FEBS paper; the CLI names Yu and Altschul 2005, and the FEBS paper is the database-search writeup of the same project.

**Yu, Wootton, Altschul. The compositional adjustment of amino acid substitution matrices. PNAS 100:15688–15693, 2003.** Named on the official parameter page https://blast.ncbi.nlm.nih.gov/doc/blast-topics/blastsearchparams.html. **DOCS-ONLY** here. Not re-read.

**Schäffer, Aravind, Madden, Shavirin, Spouge, Wolf, Koonin, Altschul. Improving the accuracy of PSI-BLAST protein database searches with composition-based statistics and other refinements. Nucleic Acids Res. 29:2994–3005, 2001.** The CLI names this paper for `-comp_based_stats 1`. **DOCS-ONLY** this session. Mode 1 is scaling, not mode 2. Do not use a mode-1 run as a stand-in for default `blastp`. TARE already measured that mode 0 and mode 1 do not reproduce mode 2.

**Shah, and Pop (author list as shown on the journal page fetched this session; a middle author was not visible in that extract). Misunderstood parameter of NCBI BLAST impacts the correctness of bioinformatics workflows. Bioinformatics 35(9):1613–1614, 2019.** DOI 10.1093/bioinformatics/bty833. https://academic.oup.com/bioinformatics/article/35/9/1613/5106166

Weak as an account of BLAST+ 2.17 `blastp`. The letter says `-max_target_seqs N` returns the first N hits above the E-value, in database order, rather than the best N. The 2.17.0 preliminary-list code and the Madden reply both contradict that sentence for the general case. Provisional as a 2018 report that the parameter surprised users and that database order can change which tied hit is shown. Do not cite Shah as proof that `blastp` is a neighbor-coupled search, and do not cite it as proof that the current preliminary list is a true final top-k.

**Madden, Busby, Ye. Reply to the paper: Misunderstood parameters of NCBI BLAST impacts the correctness of bioinformatics workflows. Bioinformatics.** DOI 10.1093/bioinformatics/bty1026. Published 19 December 2018. https://doi.org/10.1093/bioinformatics/bty1026

Trust as NCBI's correction, with the limits of a letter. They separate a BLASTN/MegaBLAST bug fixed in 2.8.1, ordinary tie-breaking by database order, and a CBS shortcoming: composition adjustment is applied only to a limited number of sequences, with an internally raised expect cutoff. The 2.17.0 source still has that limited preliminary list (`GetPrelimHitlistSize`) and the 5× preliminary expect for mode > 1. Do not read the reply as a proof that the reported list is the true top-k of every subject that would pass the final threshold. Do not reinvent "BLAST returns the first N" as the 2.17 contract.

**Dash, Rahman, Hines, Feng. iBLAST: Incremental BLAST of new sequences via automated e-value correction. PLoS ONE 16(4):e0249410, 22 April 2021.** DOI 10.1371/journal.pone.0249410. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0249410

Trust for the claim in the abstract read this session: on their growth experiments, iBLAST's merged results are identical to NCBI BLAST, by rescaling E-values and searching the appended fraction. Do not call iBLAST approximate. A prior full-text note (2026-10-27) recorded that iBLAST can also report high-scoring hits the heuristic missed; that sentence was not re-read today. Mechanism is rescale-and-merge of a new search of the increment, not an unmodified `blastp` reprint of a candidate subset, and not a model of edits and deletions. Do not reinvent E-value rescaling, and do not treat an iBLAST-style merge as byte-identical `outfmt` from unmodified BLAST+.

**Darling, Carey, Feng. The Design, Implementation, and Evaluation of mpiBLAST. ClusterWorld 2003.** Used only as the pin lineage. The PDF was not re-opened this session. A prior full-text note rates the system trust and records that the 2003 PDF is thin on the length pin; the stronger wording is in later mpiBLAST materials and in iBLAST's comparison. Do not reinvent database-length pinning for a segmented search of one release. A cross-release candidate replay is outside that scope.

Do not claim a new Halo mechanism from any of these papers. The closest prior art for "search the new sequences and fix E-values" is iBLAST. The closest prior art for "pass the full length into a partial database search" is the mpiBLAST pin. Neither is a neighbor-window signature, and neither is an unmodified byte replay under the 2.17.0 preliminary cap.
