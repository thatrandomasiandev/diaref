# Independent review of the transfer notes

Date: 2026-11-18. This is a kill pass over `notes/BLAST_PLUS.md`, `notes/MMSEQS2.md`, and `notes/THIRD_CANDIDATES.md`, after the coordinator re-read the functions named in `CANDIDATE_SURVEY.md`. It is not a second literature search, and it did not re-open the Kraken 2 or Lambda3 function bodies.

## What survives

The three notes agree, and the re-read agrees, on the classification that matters:

- None of the three additional aligners has a DIAMOND-style cross-record window in the paths that were read. BLAST scans one subject. MMseqs2 scores one target entry. LAST stops a seed at a delimiter.
- A file-order halo plus one length pin is the wrong repair for LAST's default `match` loop. The loop at tag 1654, lines 391–401 of `SubsetSuffixArraySearch.cc`, continues while the suffix-array interval exceeds `maxHits`.
- BLAST's `-dbsize` does not pin sequence count or minimum length, and the preliminary list is 1,050 at the default cap. TARE's matching halves used `-evalue 1000` and `-max_target_seqs 100000`, so they did not exercise the default list or the approximate gapped aligner.
- MMseqs2 release 18 has no `--db-size`. Its merge of target splits does not restore the unsplit top-k. The frequency filter is a comment.

Those are enough to reject a second halo success. They are not enough to promise that a LAST refusal will survive a reviewer who has read `-m 0`.

## Where the notes are stronger than the evidence

`THIRD_CANDIDATES.md` says a file-order halo cannot restore counts. That is the right reading of `match`. It is not an observed diff. The same note says a shorter seed might still extend to the same coordinates. The `E`/`EG` divergence is then doing the work, and `E`/`EG` also diverge for the fixed-length command because `N` and `n` come from the index. A study that only shows an E-value change has shown the unpinned scalar, which is BLAST's problem again, and has not shown that adaptivity changed the alignment. The proposal's negative control is the check that separates those two. Without that control, the LAST section collapses into the pin paragraph.

`BLAST_PLUS.md` corrects TARE's rootcause on which keep test ran. The Smith-Waterman E-value test is behind `-use_sw_tback`, which TARE did not pass. That correction is source-established at the branch. It does not by itself prove that the 2.14.1 interval change was the preliminary cutoff. That remains the best available account, and it is still an inference from which pins reproduced the line. The 2.17.0 study has to stand on its own.

`MMSEQS2.md` says diagonal scores of fully scored pairs do not depend on other targets. The overflow path is the exception the note already marks: a posting list that does not fit abandons later k-mers of that query, and those k-mers can be long because the word occurs in many targets. Calling the tool "pair-local except when overflow is nonzero" is accurate only if overflow is visible in the log and the wrapper refuses it. If overflow can be nonzero without a stable log line, the operational refusal is not enforceable. The note cites the statistic flag. This review did not re-open the log format. Treat enforceability of the overflow count as unresolved, and still do not open a qualification.

## Objections that should kill a claim

1. LAST is an option gate the paper already owns. `-m 0 -L L` is a supported command that stops adaptive lengthening. If the paper's contribution is "refuse commands whose coupling we cannot sign," LAST is another row in a table DIAMOND and BLAST already motivate. The kill is to withdraw LAST when the only sentence left is "we refuse the default." The reply that survives is narrower: the default command's counts are not restored by the flag, because the flag deletes the counts rather than pinning them, and the fixed-length command still has no `N`/`n` override.

2. A refusal is not a transfer. The user asked for generality of the method that reprints exact bytes. LAST shows a place the method must not reprint. A reviewer who asks "what second tool did you accelerate?" is not answered by LAST. Do not fill that gap with MMseqs2 or with a `-dbsize` BLAST success.

3. The preliminary-list story can fail to bind on the constructed input. `GetPrelimHitlistSize` is the cap. Subjects still have to pass the preliminary score cutoff to occupy a slot. A sloppy FASTA can leave the list unfilled. That outcome is unexercised, not a refutation of the source, and it must not be rewritten as "BLAST is record-independent."

4. Version identity. BLAST `7970fdb2` is the last public commit at or before the 2.17.0 tarball timestamp, and its version constants match. The tarball was not unpacked. A study must print the binary's version. A mismatch stops the study.

5. Kraken 2 is a tempting third success at being global. Its output is not an alignment. Using it would change the claim to "any database-wide function," which Halo has not stated and should not state in order to fill a tool slot.

## What this review does not grant

It does not grant O1, O8, or the open part of O6 on DIAMOND. It does not grant that the 1.22–1.24× ratio is a general speed. It does not grant that `-m 0 -L L` reproduces default LAST. It does not grant that MMseqs2 diagonal scores are pair-local on every query that overflows. It does not grant a second successful transfer.
