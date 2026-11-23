# W breakdown for job 14458824 (Swiss-Prot 2026_03 → 2026_04)

Exploratory, read-only analysis of the inputs of registered job 14458824. It reruns no search.

- **Script:** `carc/real_release/w_breakdown.py`. It calls the maintained `nrec.selection(e0, e1, 48, 36)` and takes \(W = \Delta \cup n_{\mathrm{rec}}\), as `driver.maintained_W` does.
- **Run:** 2026-11-22 on the CARC login node (Python 3.11.9), in clone `real-release-20261121225131`, against that job's `E0_2026_03.faa` and `E1_2026_04.faa`.
- **Output:** `W_BREAKDOWN.json`, with the input SHA-256s.

| Cause | Records |
|---|---:|
| Sequence changed (same FASTA id token, sequence differs) | 20 |
| Header-only (same token and sequence, header text differs) | 1375 |
| Added: renamed id token, accession already in E₀ | 2493 |
| Added: new accession | 332 |
| Window-only (\(n_{\mathrm{rec}}\): identity retained, \(\rho_E\) window signature differs) | 8184 |
| **\(\lvert W\rvert\)** | **12404** |

- \(\lvert\Delta\rvert = 4220\), \(\lvert n_{\mathrm{rec}}\rvert = 8184\), and the overlap between them is 0.
- The window-only share is \(8184/12404 = 66.0\%\).
- \(\lvert W\rvert\) equals `abs_W` in the job's `result.json`.
- The pair's churn counts (+332/−7/25) are by accession. W is by header+sequence identity, so renamed tokens and header edits enter \(\Delta\).
