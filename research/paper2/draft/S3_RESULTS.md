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

Update MaxRSS 39778004K. Check MaxRSS 47486380K, then `oom_kill`, exit 125. The executor comparison returned signal −9 and wrote no `executor_result.json`. That check is not required. It is not a measured byte difference.

No row above was adjusted to match a prediction.
