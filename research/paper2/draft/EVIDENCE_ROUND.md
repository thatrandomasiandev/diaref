# Evidence round

Exploratory. Nothing in this file is a registered S3 result, and nothing here changes one. Section text was not edited.

## Why \(R<1\) on \(E^{(8)}\)

Pair UniRef50 2026_03 to 2026_04, modulus 8. Sources: check `result.json` of job `15107172_0` (`q4_update_instrumentation`, `R`) and exploratory job `15120191` `window.json`, which repeats `nrec.selection` at radii \((48, 36)\). That file's \(|W|\), \(|\Delta|\), \(|n_{\mathrm{rec}}|\), and identity-removal count match the check instrumentation. Label: measured for the check fields, exploratory for the cause split and the order fraction.

| Quantity | Value | Label | Source |
|---|---:|---|---|
| \(\|\Delta^+\|\) new accessions | 612883 | exploratory | `window.json` `added_new_accession` |
| \(\|\Delta^-\|\) accessions absent from \(E_1\) | 314143 | arithmetic | \(n(E_0)-\) retained ids, `window.json` |
| \(\|\Delta^{\mathrm{mod}}\|\) same id, sequence or header changed | 500447 | exploratory | `sequence_changed` 1 + `header_only` 500446 |
| identity hashes absent from \(E_1\) | 814590 | measured | instrumentation `abs_removed`; equals \(\|\Delta^-\|+\|\Delta^{\mathrm{mod}}\|\) |
| \(\|W\|\) | 5018958 | measured | `abs_W` |
| \(\|W\cup H_{\rho_E}(W)\|\) records | 5109375 | measured | `abs_W_union_H_records` |
| \(L(W\cup H)\) | 1579806025 | measured | `abs_W_union_H_letters` |
| \(\lambda=L(W\cup H)/L(E_1)\) | 0.9933810252290056 | measured | instrumentation; \(1579806025/1590332395\) |
| \(\|\{q:U_q\neq\varnothing\}\|/\|Q\|\) | 0.99088 | arithmetic | `n_queries_nonempty_U` 99088 / `abs_Q` 100000 |

Cause split of \(W\), same rules as `carc/real_release/w_breakdown.py`. Exploratory, job 15120191.

| Cause | Count |
|---|---:|
| sequence changed | 1 |
| header only | 500446 |
| renamed token | 0 |
| new accession | 612883 |
| window only | 3905628 |

Retained records whose predecessor differs: 4158275 of 4540951, fraction 0.9157277847745989. Exploratory.

\[
R=\frac{0.6461493624999999}{0.6840847833333334+0.7368914127777778+0.0012398894444444549+0.07225122944444422}=0.43236098642946896.
\]

\[
\frac{C_{\mathrm{disc}}}{C_{\mathrm{stock}}}=\frac{0.6840847833333334}{0.6461493624999999}=1.0587,
\]

against \(\lambda=0.9934\). Discovery alone is already larger than the stock search, and replay (0.7369) is larger than stock as well. \(R<1\) because the denominator contains two searches of nearly the whole sample, and the discovery term by itself exceeds the numerator. Measured, job 15107172.

## Swiss-Prot cost point

Development. Job `14995494`, mode `dry_run_swissprot`, pair `swissprot_2026_03_2026_04_dev`. The result file leaves `R_m_measured_cpu` null and labels the block "not R, not S3". The phase CPU seconds are in `ledger.json`. The same formula as `r_report` (phase 2 over phases 3–7 minus `verify_*`, with discovery and replay from command children and halo from `halo_*` subtimers) gives:

| Term | CPU-hours |
|---|---:|
| stock | 0.013803658611111111 |
| discovery | 0.0006006736111111111 |
| replay | 0.0037259255555555553 |
| halo | 0.000016595833333333192 |
| bookkeeping | 0.0029863561111111137 |
| denominator | 0.007329551111111113 |
| \(R_{\mathrm{Swiss}}\) | 1.8832884035948232 |

Development. Not the UniRef ratio.

## Q2 localization

Exploratory. No prediction was registered. Database is the `db.dmnd` from job 15013727. Query file is `Q.faa`, 100000 sequences. Preflight job `15120192` used the first 1000 queries and exited 0. Full array `15120393`, 2 CPUs, 47G, `epyc-7513`.

`a0` and `a1` have the same argv, because \(\theta_{\mathrm{def}}\) already contains `-k 0`. `a2` and `a4` have the same argv, because \(\theta_{\mathrm{nr}}\) is \(\theta_{\mathrm{def}}\) plus `--no-ranking`. `a3` adds only `--algo 0`.

| Arm | \(d_{\mathrm{rep}}\) | \(d_{\mathrm{blk}}\) | Job | What changed |
|---|---:|---:|---|---|
| \(a_0\) \(\theta_{\mathrm{def}}\) | 0 | 14 | 15120394 | baseline |
| \(a_1\) unlimited targets | 0 | 14 | 15120395 | no argv change |
| \(a_2\) ranking off | 0 | 0 | 15120396 | `--no-ranking` |
| \(a_3\) explicit algorithm | 0 | 14 | 15120397 | `--algo 0` |
| \(a_4\) \(\theta_{\mathrm{nr}}\) | 0 | 0 | 15120393 | `--no-ranking` |

\(d_{\mathrm{rep}}(a_0)=0\) and \(d_{\mathrm{blk}}(a_0)=14\), so the 14 lines are not a disagreement between two single-block runs. Block dependence reproduces. The first arm with \(d_{\mathrm{blk}}=0\) is \(a_2\): turning ranking off. `--algo 0` does not remove it.

## Billing

\(\beta=c+0.25 m_{\mathrm{GB}}\). The sum below uses the requested wall time.

| Job | Tasks | \(c\) | \(m\) GB | hours | \(\beta w\) |
|---|---:|---:|---:|---:|---:|
| 15120191 window read | 1 | 1 | 64 | 1.5 | 25.5 |
| 15120192 preflight | 1 | 2 | 47 | 0.6667 | 9.17 |
| 15120393 Q2 array | 5 | 2 | 47 | 2.0 | 137.5 |
| total |  |  |  |  | 172.2 |

The cap is 200. Elapsed time was shorter: the window job 00:01:47, the preflight 00:18:09, and the five array tasks between 01:03:23 and 01:08:25.
