# Qualification proposals

Date: 2026-11-18. These are proposals. They do not authorize a build, a download, a search, or a Slurm job.

Two studies are specified. LAST is the one that can change the paper. BLAST+ is a boundary probe with a stop on the first constructed case. MMseqs2 is not given a study. Kraken 2 and Lambda3 are not given studies.

A result below is one of: boundary holds, correctness failure, invalid control, unexercised. "Boundary holds" means the unmodified binary's stock output differs from the obvious replay in the predicted way and the wrapper refuses. It does not mean the replay was faster, and it does not mean a second success.

## 1. LAST 1654, default adaptive seeds

### Version and configuration

Tag `1654`, commit `88fbaf6fb611fa191f7c05df70f148f2951237c9`. Protein mode, because the paper's release objects are protein databases:

```text
lastdb -p -P 1 -S 1 refdb references.fasta
lastal -P 1 refdb queries.fasta
```

The binary's own parameter echo must show `m=10` and no finite `L`. One volume. Output format fixed to TAB or BlastTab+ so coordinates and `E`/`EG` are in the bytes. `-P 1` is required because the tag-1654 `lastdb` manual says tied suffix order can change with threads. Do not use `last-train`. Do not pass `-m 0` on this arm.

### Workloads

Mechanism challenge, constructed, decisive. One query peptide `w`. Eleven reference records contain `w`: the file-order predecessor or successor of a designated candidate, and ten records placed far from that candidate. A second reference is the same records with those ten distant copies removed. No UniProt download.

Real release, not the decisive test, and not started if the mechanism challenge is invalid or unexercised. Swiss-Prot 2026_01 to 2026_03, the pair the DIAMOND qualification already uses, protein `lastdb -p`, a query set small enough to inspect seed depths. This arm asks whether an unchanged record's LAST line changes across that release. It does not ask for a speedup.

### Procedure

Stock: `lastdb` and `lastal` on the full constructed reference.

Obvious replay: file-order halo of the candidate (predecessor and successor only), plus any scalar the wrapper might pass. There is no database-size flag. The replay index is built from the halo FASTA. Compare ordered output bytes to stock. Do not sort the files before comparison.

Cache and candidates are recorded only to show they are the wrong objects. The candidate set is the record that contains the local copy of `w`. The halo is its two neighbors. The ten distant copies are outside both.

### Controls

Positive control. The eleven-copy reference. Predicted: at the depth of `w`, the full index has interval size 11, so `match` lengthens; the halo index has interval size at most 1 for the distant copies' absence, so lengthening can stop. Stock and replay differ in coordinates, in `E`/`EG`, or in both.

Negative control. The same query and candidate, with only one copy of `w` in the whole reference, inside the candidate. Predicted: both indexes already have interval size 1 at that depth, so adaptivity does not lengthen. If `E`/`EG` still differ, that difference is the unpinned `N` and `n`, and it is reported separately. It does not count as the multiplicity result.

Fixed-length arm, separate row. `lastal -m 0 -L L` with `L` equal to the length of `w`, on the eleven-copy reference. This arm is not evidence about the default command. Record whether coordinates match and whether `E`/`EG` still follow the index that was opened.

### Comparison and accounting

Baseline is the stock `lastal` bytes. Candidate completeness is not the claim: the prediction is that the halo candidate set is incomplete as a context for counts. Exact comparison is `cmp` of the output files. The wrapper's required action on a mismatch is refusal, with the stock bytes as the published output.

Preparation is one small FASTA write and two `lastdb` builds. Runtime, memory, and storage are whatever that constructed input costs on one core. They are not a performance result. No Swiss-Prot timing is part of this proposal.

### Outcomes

- Boundary holds: the eleven-copy replay differs from stock as predicted, the negative control does not show a depth change, and the wrapper refuses.
- Correctness failure: the wrapper publishes the replay bytes.
- Invalid control: the single-copy reference also changes seed depth. The multiplicity story is then wrong for this binary, and LAST is withdrawn.
- Unexercised: the eleven-copy replay matches stock in coordinates and in `E`/`EG`. The source prediction failed on the input that was supposed to force it. Stop. Do not interpret a Swiss-Prot run as a rescue.

Stop. If the outcome is invalid or unexercised, do not write a LAST section as a result, and do not replace LAST with Kraken 2.

## 2. BLAST+ 2.17.0, preliminary list

### Version and configuration

BLAST+ 2.17.0. The public tree read was `7970fdb2c9d4c1891c2f22e94d5da8a5e1f43854`. The study binary is the 2.17.0 release build, not the 2.14.1 module TARE used. Confirm the version string before any comparison.

Usual-shaped command, one thread, mode frozen:

```text
blastp -query Q -db DB -task blastp \
  -evalue 10 -max_target_seqs 500 -comp_based_stats 2 \
  -seg no -soft_masking false \
  -num_threads 1 -mt_mode 2 \
  -outfmt '6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore'
```

The replay adds `-dbsize` equal to the full database's residue count. It does not add `-searchsp`, `-use_sw_tback`, or a neighbor halo. `-mt_mode 2` is split-by-database. With one thread the auto switch does not run; the flag is there so a later thread change cannot take the other path unnoticed.

### Workloads

Mechanism challenge, constructed, decisive. One query. A database of subjects that enter the preliminary list, large enough that the list is full at 1,050 under the default cap of 500. One additional subject, inserted in a later release, outranks an unchanged subject that stock reports. The obvious replay keeps the cached line for the unchanged subject and searches only the new subject with `-dbsize` set.

Second constructed case, only if the first diverges. Two databases with the same residue count passed via `-dbsize`, and different sequence counts and different minimum lengths. The question is whether a printed cell moves. TARE's Swiss-Prot halves, under `-evalue 1000` and a cap of 100,000, did not. This case is the one that can.

Real Swiss-Prot 2026_01 to 2026_03 is not this study. It is a later prevalence question, and only after the constructed cap case has diverged. It is not registered here.

### Procedure

Stock is two identical full-database runs. They must match before the replay is interpreted. A mismatch is a determinism failure.

Replay is the cached lines for unchanged subjects union a `-dbsize`-pinned search of the new subject. Compare ordered bytes with `cmp`. Also compare the subject-id set. Order can fail even when the set matches, because ordinals in a subset database are not the full database's ordinals.

### Controls

Positive control. The full list. Predicted: the new subject occupies a preliminary slot, the displaced unchanged subject is absent from stock, and the cache still contains it, or the replay contains a subject stock dropped.

Negative control. The same query with fewer subjects than the preliminary list, so the cap cannot bind, and `-dbsize` set to the full residue count on a subset that does not change `N` or the minimum length. TARE's 2.14.1 probe is a relative of this control, at a different version and expect value. A match here does not license the default cap.

Drop control. Remove 5 percent of the stock subjects from an otherwise identical pinned search. The output must lose rows. A match is an invalid control.

### Accounting

Constructed FASTA only. One core. No `nr` volume. Runtime and memory are descriptive for that input. They are not a speedup claim. Storage is the two BLAST databases and the two tabular files.

### Outcomes

- Boundary holds: the cap-displacement replay differs from stock, the negative control matches, the drop control differs, and a wrapper would refuse the default cap rather than publish the replay.
- Correctness failure: a wrapper publishes the replay.
- Invalid control: the under-cap negative control also differs. Then `-dbsize` is not sufficient even when the list cannot bind, and the study stops on that fact.
- Unexercised: the constructed database does not fill the preliminary list. The displacement was not tested. Do not cite it.

Stop. If the first constructed case does not diverge, BLAST+ stays a source paragraph. Do not open a Swiss-Prot campaign to look for a divergence the designed case did not produce.

## What is not proposed

MMseqs2 18-8cc5c. The reopen condition is one unsplit, zero-overflow, single-thread protein search in which an unrelated added sequence changes an unchanged pair's diagonal score. That run is not part of this proposal. A byte match under a restricted command would confirm top-k plus an unpinnable residue count, which is not a Halo result.

Kraken 2. Classification bytes are outside the alignment claim.

Lambda3. The count rule is LAST's class, mixed with a top-25 cap. A separate study would not add a dependency.
