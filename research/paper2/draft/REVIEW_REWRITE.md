# Rewrite review

Reviewers wrote none of the draft. Counts are the items each reviewer marked blocking. `rewrite_blocking_total` is the sum after the one correction round.

## First reading

| Reviewer | Blocking |
|---|---:|
| Claims | 13 |
| Prose | 3 |
| Cold reader | 2 |

Claims, first reading. The v1 ratio was written as update over stock. The recorded \(R\) is stock over update. Limits attributed the first design's failure to accession order. The contribution said "replayed file." The update cost omitted fallback. The proof treated the score as a function of the subject, the query, and \(L^{*}\) alone. Limits put both designs on memory-backed storage. The sample section stated a kill count and said the probe had not been read. Three places said "exact and not faster." `\MinScore` had no source line. The appendix stated a review gate the registration does not state. The second-design section said the real-pair drop-window matched. The five controls were reported without a line in `CLAIMS.md`.

Prose, first reading. The style bands held. The introduction, the model, and the evaluation opened on setup rather than the result.

Cold reader, first reading. The direction of \(R\) could not be followed, and \(T_E\), W1, and the UniRef50 sample were not identified.

## Correction

The ratio is stock over update, in the same direction as \(R_2\). The first-design failure is release order at \(\lambda\). The contribution says the published file. The update cost includes fallback. Both searches in the proof read the whole query file. Memory-backed storage is the second design, attempts 2 and 3. The sample sentence has no count. The probe sentence says a probe was submitted and is not a registered result. The wording is "exact, not faster." `\MinScore` cites `data/SPEC.md:66`. The review-gate sentence is cut. The real-pair sentence no longer says that comparison matched. `CLAIMS.md` points C7 at the five controls. The introduction, the model, and the evaluation open on the result. The abstract opens on the update the user gets. \(T_E\) and W1 are named as the two Swiss-Prot query workloads.

## Second reading

| Reviewer | Blocking |
|---|---:|
| Claims | 0 |
| Prose | 0 |
| Cold reader | 0 |

rewrite_blocking_total: 0

## Cold reader, five sentences

1. The paper claims that Halo Replay, with the DIAMOND binary left unmodified, publishes a hit file that matches one uncut search as ordered bytes, including the final newline, because the block setting and the reference order change which lines are printed, and the multiset line distance \(d\) measures that difference.
2. It claims that this match holds for one blastp command with ranking off, algorithm 0, block parameter 2.0, and the database size fixed at \(10^{10}\), on the append order that keeps retained records in their previous order and appends new accessions, with new hits inserted by (e-value, negative score, subject index), under assumptions A1–A4: subjects outside the changed set are copied, subjects in the changed window are replaced by a discovery search, and a query whose sequence or query-side window changed, or whose keys are out of order or not unique, is replaced by a search of the whole query file.
3. It claims that on the UniRef50 sample, the sample of the first design, that design is exact and not faster, at distance 0, ordered equality, and \(R = 0.646/1.49 = 0.43\), where \(R\) is stock cost divided by update cost, the same direction as \(R_2\), so a value below 1.5 misses the speed bar, because release order places the fraction \(0.9933810252290056\) of the letters in the searched window and a per-release letter count forces old hits to be replayed, and that a block distance of 14 is DIAMOND’s ranking step and falls to 0 when ranking is off.
4. It claims that on Swiss-Prot attempt 2 the second design is exact and faster on \(T_E\) and W1, the two Swiss-Prot query workloads, in every one of five repetitions, with \(R_2\), the median stock CPU time divided by the median update CPU time, equal to 2.193 and 2.280, both at least 1.5, while the wall-clock ratios 1.568 and 1.618 do not decide the pass, and that the UniRef50 sample has no registered second-design result.
5. It claims that a window-only record, one that enters the changed set only because it lies in the letter window of a real edit, must be kept, since the witness has distance 1 when that record is dropped and distance 0 when the neighbor is kept, and that the next query in the file can change a hit, a dependence the paper observes and does not explain, while both the published comparison and the uncut search read the whole query file so that successor is present on both sides.
