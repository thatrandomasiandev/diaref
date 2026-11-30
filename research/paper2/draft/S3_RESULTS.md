# S3 results for the draft

Each measured value is copied from the named record. A verdict is the registered rule applied to that value. This file does not reinterpret a result.

| Cell | Measured | Prediction | Verdict | Job | Record |
|---|---|---|---|---|---|
| Q1 | \(d=0\) | \(d=0\) | holds | 15107172_0 | `5c8f555` `S3_Q4_RESULT.md` field `d` |
| Q2 | \(d=14\), \(\phi=6\times 10^{-5}\); 14 lines are multi-block only; no query has 25 single-block hits | none | report | 15013727 | `28ff5bd` `S3_RESULTS_RAW.md`; cap in `f9a37d2` `Q2_CAP_CHECK.md` |
| Q3 | \(d=0\), ordered equal, \(n_{\mathrm{aln}}=37041269\) on both arms | \(d=0\) | holds | 15013728 | `28ff5bd` `S3_RESULTS_RAW.md` |
| Q4 | \(d=0\), ordered equal, 22 of 22 required checks true; \(R=0.6461493624999999/1.4944673149999999=0.43236098642946896\) | \(d=0\); \(R\ge 1.5\) | exact; F3 triggered | 15107172_0 | `5c8f555` `S3_Q4_RESULT.md` |
| Q5 | `pass` true | pass | holds | 15013729 | `ed2f85f` `S3_RESULTS_RAW.md` |
| Q6 | Swiss-Prot volume dumps: 48 prefixes, 0 mismatches. C0 distances are 0. Job 15013730 did not search \(E^{(32)}\) | \(d=0\) | holds at Swiss-Prot scale only | 14975261 dumps; 15013730 refused before search | `e3adef8` `Q6_REGRESSION_POSTHOC.md`; `blast_RESULT.md` C0; `ed2f85f` |
| Q7 | \(d_{\mathrm{full}}=0\), ordered equal; splice \(d=87\); \(H_Q\) false; 9 of 18 \(I_{\mathrm{un}}\) lie outside \(H_{\rho_Q}(C)\) | \(d_{\mathrm{full}}=0\); \(H_Q\) true | full rule holds; \(H_Q\) failed | 15105160 full; 15105159 classify | `4e7be5e`, `f83483e` |

Denominator split, CPU-hours, from the same Q4 file: discovery 0.6840847833333334, replay 0.7368914127777778, halo 0.0012398894444444549, bookkeeping 0.07225122944444422.

\(|G^*|=2431\), \(|H_{\rho_Q}(C)|=1248\), \(|G^*\setminus H|=1183\). The nine letter distances are 676, 981, 1039, 1633, 2042, 3356, 3880, 5624, and 16613. Swiss splice distance on job 14963656_5 is 15 (`a4872d1` `REVIEW_S3_LAUNCH_R3.md`).

The Q4 database is the modulus sample \(E^{(m_D)}\) with \(m_D=8\). The new sample has \(n=5153834\) and \(L=1590332395\) (`7c9049e` `RELEASE_PAIRS.json`, pair `uniref50_2026_03_2026_04`, field `new.fasta`; the same \(n\) and \(L\) are `n_E1` and `L_E1` in the check `result.json`). The result label is `S3 Q4 R_m on E^(m_D)`. The full UniRef50 counts are the release size. They are not the database that was searched.

Figure 11 is drawn from these records by job 15119587 (`exploratory/r12-fig`, `fig11_s3.py`). The mark on the update bar is the update budget, the full stock CPU-hours divided by 1.5. Job 15118966 failed before any figure because `W_BREAKDOWN.json` was not in the upload. Job 15119314 drew the earlier line at the stock height for \(R=1.5\).

Update MaxRSS 39778004K. Check MaxRSS 47486380K, then `oom_kill`, exit 125. The executor comparison returned signal −9 and wrote no `executor_result.json`. That check is not required. It is not a measured byte difference. The run binds executor qualification job 14472774, scope `reference_axis`, outcome pass (`7c9049e` `GATES.json` `executor`). Job 14455567 is the qualify resubmit on query-change cells. It is not that binding.

No row above was adjusted to match a prediction.
