# Release-index qualification

Job 14322894 on `a01-04` (AMD EPYC 7513, 8 CPUs, 16 GB), checkout `371017c`, implementation `2c8aeb4`. Outcome `PASS`. The record is `carc/ri/results/qualify-14322894.json` (SHA-256 `8082fe785faff5d26768d7af47c4b58e7a524155d47dc561efeab71a50ca6c13`). Jobs 14322833 and 14322855 exited before this protocol's cases: the frozen m8 is under `HALO_ROOT`, and a parser wrapper changed a source pin. Neither is a result.

This is one run. It is not a speedup, not a \(3\times\) claim, and not a test of a \(1.5\,\mathrm{s}\) metadata budget.

## What matched

Against `halo.update` on W1, with \(\theta_{nr}\): \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\) were the sets with sizes 10239, 9118, and 16855. The three subset FASTAs and the m8 matched. The m8 is `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`, the frozen W1 output. Tripwire was 0. `load_completed` accepted the marker. The next index was byte-identical to a from-scratch `build_index` of Swiss-Prot 2026_03.

`sigma_calls` was 1131018, which is \(2(575748-10239)\). `entry_hash` was called 575748 times, once per new-release record. The query was not entry-hashed. The same equalities held on the 3,000-entry differential, whose tracer saw `read_fasta_fast` only on `new.faa` and `query.faa`.

Before the W1 searches, `sigma` from \(I(E_0)\) matched `sigma` from the parsed release at all 574627 positions. That check took 4.586563415825367 s and is not part of \(T_U\).

The other cases passed: capture against the frozen parser, `.gz` versus a non-`.gz` suffix, uppercase `.GZ`, the ten set fixtures (insertion, deletion, move, swap, short records, file-edge signature, masking outside the raw window, far-side length, header-only), forced duplicate hashes, source replacement, a corrupt index with no parse of the old file, duplicate ids, duplicate query id, empty sequence, a `\x01` header, empty-header `IndexError`, malformed metadata, an interrupted marker (`INCOMPLETE`, m8 kept, marker rejected), a deleted marker, and a deleted stable cache row.

## Times

\(T_{\mathrm{index0}}\), building \(I(E_0)\), was 3.6518376702442765 s. It is not in \(T_U\). Stock of \(E_0\) was 24.124494390562177 s and is not in \(T_U\). Checking the next index by rebuilding it was 3.998302960768342 s and is not in \(T_U\); writing it is.

\(T_U\) for the indexed W1 update was 16.158741315826774 s. The maintained update on the same inputs took 17.665511556901038 s. Those are the two walls. The indexed update was not under the call tracer. The small indexed wall was, so that wall is not a time.

| Stage | Seconds |
|---|---|
| load | 1.0083560729399323 |
| scan | 2.9565890515223145 |
| query | 0.017542026937007904 |
| selection | 1.717920608818531 |
| select | 0.37155475188046694 |
| halo | 0.0587493721395731 |
| write | 0.13229046389460564 |
| build | 0.5476760286837816 |
| search | 6.52512576803565 |
| filter | 0.11266501806676388 |
| publish | 2.511506455950439 |

The buckets sum to 15.959975618869 s. The other 0.198765696958 s of \(T_U\) is between them. `search` adds discovery and replay. `halo`, `write`, `build`, and `filter` do the same. `load` is the live old-file hash and the index check. `scan` is the new release. `selection` is both `sigma` calls on every retained entry. `publish` is the m8, the next index, and the marker.

The largest stage is search, 6.52512576803565 s. The next is scan, 2.9565890515223145 s, then publish, then selection, then load.
