# Candidate survey: tools beyond DIAMOND

Date: 2026-11-18. Branch `transfer-candidates` at base `8b84162`. No binary was built, no search was run, and no database was downloaded.

Halo's qualified object is DIAMOND 2.2.5 under `θ_nr`: whole-record dependency signatures, because a bounded fingerprint read is not a bounded raw-byte dependency, plus `--no-ranking`, unlimited targets, pinned statistics, and a single-block restriction. Registered CARC equality is finite. O1 stays open. O8 is finite evidence. Part of O6 stays open. The registered end-to-end ratio on the repaired method is about 1.22–1.24×. A separate effort's 3× target is not a result.

TARE already replayed HMMER 3.4 and Infernal 1.1.5 in supported configurations and refused DIAMOND and BLAST+ 2.14.1. Repeating HMMER or Infernal would not be a new Halo result. iBLAST (Dash et al., PLoS ONE 2021) reports matching hits and E-values on growth experiments and can report extra hits. iSeqSearch (Yoo et al., PeerJ 2025) reports concordance and sometimes extra hits. Neither is exact ordered output of an unmodified full run under edits and deletions.

Each row is `(candidate, distinct mechanism, new capability, obstacle, decisive test, novelty uncertainty)`.

| Candidate | Distinct mechanism | New capability | Obstacle | Decisive test | Novelty uncertainty |
|---|---|---|---|---|---|
| BLAST+ 2.17.0 `blastp` | Scalar residue count in the preliminary cutoff and the printed E-value, plus a finite preliminary list (1,050 subjects when `-max_target_seqs` ≤ 500) | None for the neighbor signature. A pin of `n` is the mpiBLAST / TARE class | `N`, minimum sequence length, ordinal tie-break, and the preliminary cap are not pinned by `-dbsize` | A new sequence fills a preliminary-list slot and an unchanged subject is never redone | High if a `-dbsize` match is described as a halo transfer. TARE already measured the pin on 2.14.1 under a non-binding cap and `-evalue 1000` |
| MMseqs2 18-8cc5c | Competitive prefilter top-k (`--max-seqs`) of pair-local diagonal scores, then an E-value from the opened database's residue count | None. Top-k of fixed pair scores is already the positive lemma in `research/DESIGN.md`. This release has no `--db-size` | Target splits change the cap. An 8-bit overflow can abandon the rest of a query. Iterative profiles are a different command | One unrelated added sequence changes an unchanged pair's diagonal score. Not run. A negative result would not reopen the tool | High. A restricted unsplit run would repeat a known pin-plus-top-k shape, without a pin flag |
| LAST 1654 | Adaptive seed depth: `match` lengthens while the suffix-array interval exceeds `-m` (default 10). Delimiters stop the seed at the record boundary | A refusal the neighbor signature cannot repair: counts are not a file-order window and not a function of one length | No option supplies the full volume's interval sizes to a subset FASTA. `-m 0 -L L` deletes the rule and still reads `N` and `n` from the index | A word with 11 occurrences, one inside the file-order halo and ten outside, changes seed depth or `E`/`EG` under a halo replay | Medium. A reviewer can call `-m 0 -L` the same option gate as `--no-ranking`. That objection is about the default command, which the flag does not pin |
| Kraken 2 v2.17.1 | Minimizer LCA over the whole library, plus a hash capacity estimated from the whole library | None inside an alignment-row claim. The record is `C`/`U`, a taxid, and a hit list | The closure is every genome and read sharing the minimizer, not a file-order neighborhood | Not proposed. A classification experiment would change the claim | High if used as the aligner boundary. The dependency is real and the object is the wrong object |
| Lambda3 v3.1.0 | FM-index occurrence count for adaptive seed growth, plus a default top-25 bit-score cut and an unpinned total length | None beyond LAST. Extension slices one subject. Delimiters are 0-bytes | Elongation, the abundance discard, the top-25 cut, and `dbTotalLength` are tangled | Not proposed. It would re-measure LAST's count rule | High. Same class as LAST, less separable |

## What was read

Coordinator re-reads, 2026-11-18:

- MMseqs2 `8cc5ce367b5638c4306c2d7cfc652dd099a4643f`: `getAminoAcidDBSize`, `EvalueComputation::area`, `setupSplit` (`max/split + 4·sqrt`), `mergeTargetSplits` (sorts, does not restore the unsplit cap), the commented 0.005 frequency filter, and the `goto outer` overflow. No `--db-size` in that tree or in `master`'s `Parameters.cpp`. Latest GitHub release is still `18-8cc5c`.
- BLAST+ public tree `7970fdb2c9d4c1891c2f22e94d5da8a5e1f43854`, version constants 2.17.0: `GetPrelimHitlistSize`, `BLAST_CalcEffLengths` (`db_length` versus `dbseq_num`), `BlastSeqSrcGetMinSeqLen` passed into hit-saving setup, `RESTRICTED_ALIGNMENT_WORST_EVALUE` 10.0, and `-mt_mode` values 0, 1, 2 with a 740,000,000-residue auto switch on `GetTotalLength()`.
- LAST tag `1654`, commit `88fbaf6fb611fa191f7c05df70f148f2951237c9` (authored 2026-08-03): `SubsetSuffixArray::match` lengthens while `end - beg > maxHits && depth < maxDepth`; a delimiter stops the seed; `maxHits == 0 && minDepth < maxDepth` forces fixed depth. Defaults in `LastalArguments.cc`: multiplicity 10, minimum depth 1, maximum depth the unbounded sentinel.

Not re-opened by the coordinator: Kraken 2 and Lambda3 function bodies (accepted from `notes/THIRD_CANDIDATES.md` with that limit), the 28 MB BLAST tarball, full journal PDFs, and `tantan.cpp` internals. Those limits are stated in the notes.

## Practical roles

BLAST+ and MMseqs2 are the protein searches people re-run when UniProt or a ColabFold-style database is replaced. Exact tabular bytes are the downstream interface. LAST is the aligner whose usual command chooses seeds by rarity in the whole index; a reference release is a new `lastdb`, then `lastal`. Kraken 2 rebuilds a minimizer table when the genome library changes; the output is a taxon call. Lambda3 rebuilds an FM-index; the output is an alignment table whose extra global rule is LAST's class.

## Why TARE does not already cover them

TARE pins one scalar (`-Z`, and a declared `-dbsize` that its shipped gate did not apply to BLAST+) and replays records whose scores do not depend on other records. That does not restore a suffix-array interval, a preliminary list of 1,050 subjects, or an MMseqs2 prefilter list whose scores are not in the m8 file. HMMER and Infernal remain inherited baselines.
