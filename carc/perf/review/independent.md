# Independent review: EXPLORATORY_PROFILE budget arithmetic (job 14320249)

Read-only audit of `carc/perf/results/p0.json` and `carc/perf/P0_RESULT.md`. Constants: \(\tilde T_F = 21.924\) s, \(T^* = 7.308\) s, \(M' = 1.5\) s, \(\tilde s_r = 4.698\) s (benchmark median from job 14309142 logs, not remeasured here).

**Corrected rule:** For each pass-T repetition, form the derived quantities from that repetition’s fields; then summarize with the **median of the three per-repetition totals**. Do **not** plug column-wise medians into the budget identities (median of a sum ≠ sum of medians).

---

## Pass-T inputs and per-repetition budget arithmetic (full JSON precision)

| Rep | \(T_U\) | \(M\) | \(b_d\) | \(b_r\) | \(s_d\) | \(s_r\) | \(\phi\) | \(\varepsilon\) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 17.429207971319556 | 9.871554386802018 | 0.1819523721933365 | 0.31846286822110415 | 1.7111015785485506 | 4.73946653213352 | 0.10700668953359127 | 0.49952292907983065 |
| 1 | 17.27653454337269 | 9.85956578887999 | 0.15236466005444527 | 0.3826794819906354 | 1.651400257833302 | 4.669463133439422 | 0.1054068012163043 | 0.45552206225693226 |
| 2 | 17.213363558985293 | 9.725471441634 | 0.16053254716098309 | 0.3354276129975915 | 1.7150340089574456 | 4.679847625084221 | 0.1047684047371149 | 0.4921597596257925 |

Per repetition \(r\):

- \(T_{\mathrm{metadata\_only}} = T_U - M + M'\)
- \(T_{\mathrm{floor}} = M' + b_d + b_r + s_d + \phi + \varepsilon\)
- \(s_r^* = T^* - T_{\mathrm{floor}}\) (equivalently \(T^* - (M' + b_d + b_r + s_d + \phi + \varepsilon)\))
- If \(s_r^* > 0\), report \(s_r / s_r^*\); else replay search alone cannot reach \(T^*\) under that budget.

| Rep | \(T_{\mathrm{metadata\_only}}\) | \(T_{\mathrm{floor}}\) | \(s_r^*\) | \(s_r/s_r^*\) | \(\tilde T_F / T_{\mathrm{metadata\_only}}\) | \(\tilde T_F / T_{\mathrm{floor}}\) |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 9.057653584517538 | 4.318046437633413 | 2.989953562366587 | 1.585164290876668 | 2.420447 | 5.079621 |
| 1 | 8.9169687544927 | 4.247373263351619 | 3.060626736648381 | 1.525661537837248 | 2.458733 | 5.161909 |
| 2 | 8.987892117351293 | 4.307922333478928 | 3.000077666521072 | 1.559890872290462 | 2.439124 | 5.089045 |

All three repetitions have \(s_r^* > 0\); replay-only reduction to \(T^*\) is arithmetically possible in each case.

### Median summaries (corrected)

| Quantity | Median of per-rep values |
|---|---:|
| \(T_U\) | 17.27653454337269 |
| \(T_{\mathrm{metadata\_only}}\) | 8.987892117351293 |
| \(T_{\mathrm{floor}}\) | 4.307922333478928 |
| \(s_r^*\) | 3.000077666521072 |
| \(s_r/s_r^*\) (per-rep then median) | 1.559890872290462 |
| \(\tilde T_F / T_{\mathrm{metadata\_only}}\) (per-rep then median) | 2.439124 |
| \(\tilde T_F / T_{\mathrm{floor}}\) (per-rep then median) | 5.089045 |

**K2 at corrected median \(s_r^*\):** \(\tilde s_r / s_r^* = 4.698 / 3.000077666521072 = 1.565960\).

---

## Closure residual \(T_U - (M + b_d + b_r + s_d + s_r + \phi + \varepsilon)\)

| Rep | Residual (s) | Residual (ms) |
|---:|---:|---:|
| 0 | 0.0001406148076057434 | 0.1406 |
| 1 | 0.00013235770165920258 | 0.1324 |
| 2 | 0.00012215878814458847 | 0.1222 |

These match `p0.json` → `budget.per_rep_equation_residual_s`. \(\varepsilon\) is defined as \(T_U - \sum_{\mathrm{stages}}\) (stage accounting), so this residual is the small mismatch between the `run_diamond` wall timers and the stage sum—on the order of **0.12–0.14 ms**, as `P0_RESULT.md` states.

At **column-wise medians**, the same expression is **−0.06750717014074326 s** (`equation_residual_at_medians_s`), because the medians of the components do not reconstruct the median \(T_U\).

| Check | Value |
|---|---:|
| Median \(T_U\) | 17.27653454337269 |
| Sum of column medians \(M + b_d + b_r + s_d + s_r + \phi + \varepsilon\) | 17.344041713513434 |
| Gap | −0.06750717014074326 |

**Median \(T_U\) ≠ sum of column medians** (gap ≈ −68 ms).

---

## Where `P0_RESULT.md` uses sum-of-medians (vs corrected median-of-totals)

`build_budget()` in `p0_profile.py` intentionally applies \(T_U = M + b_d + b_r + s_d + s_r + \phi + \varepsilon\) at **column medians** and records `equation_residual_at_medians_s`; the script comment says “median of a sum is not the sum of medians.”

The **Budget arithmetic** section of `P0_RESULT.md` follows that pattern:

| Item | Published (`P0_RESULT.md` / `p0.json` `budget` at medians) | Corrected (median of per-rep totals) |
|---|---:|---:|
| **K1** denominator \(T_U - M + M'\) | 8.9169687544927 | 8.987892117351293 |
| **K1** ratio \(\tilde T_F / (\cdot)\) | 2.46 | 2.439124 |
| **K2** \(s_r^*\) | 3.003371700450778 | 3.000077666521072 |
| **K2** \(\tilde s_r / s_r^*\) | 1.56 | 1.565960 |
| **K3** \(T_{\mathrm{floor}}\) | 4.304628299549222 | 4.307922333478928 |
| **K3** ratio \(\tilde T_F / T_{\mathrm{floor}}\) | 5.09 | 5.089045 |

The corrected and published numbers are close here (three reps, mild skew) but **not identical**; conflating them would mis-state which summary statistic is used. Qualitative conclusions unchanged: K1 ratio \< 3, K3 ratio \> 3, K2 reduction factor ≈ 1.56.

---

## Signature-work reduction factor (C7 vs frontier)

From `p0.json`: C7 measured \(\sigma\) calls = **1,131,018**; `frontier.F` = **16,865**; `frontier.runs` = 8,657; `inclusion_N_rec_subset_F` = **true**; pass-T / pass-C `n_rec` = **16,855**.

| Formula | Value | Interpretation in text |
|---|---:|---|
| **Old** \(\rho_\sigma = \mathrm{C7} / \lvert F\rvert\) | 1,131,018 / 16,865 = **67.06302994367033** | `P0_RESULT.md` §Counts; `residuals.rho.rho_sigma` |
| **Corrected** \(\mathrm{C7} / (2\lvert F\rvert)\) | 1,131,018 / 33,730 = **33.531514970650755** | Work-count estimate; **not** a runtime prediction |

The corrected denominator is **twice** the old one, so the factor is **exactly half** of 67.06. The old ratio counts σ invocations per frontier index once; the corrected form is the specified work-count normalization by \(2\lvert F\rvert\) (pair/double-sided bookkeeping)—not an alternate measurement of the same quantity.

---

## Frontier inclusion and optimization conclusions

Rule in `frontier()` (`carc/perf/p0_profile.py`):

```python
"inclusion_N_rec_subset_F": not missing and delta == delta_sel,
```

where `missing = sorted(n_rec - front)` and `front = retained - interior`. So **N_rec ⊆ F̂** (every reconciled index lies in the geometric frontier) **and** the frontier Δ set equals selection’s Δ. If `inclusion_N_rec_subset_F` is false, any conclusion that assumes reconciled hits are frontier-adjacent (e.g. σ budget tied to \lvert F\rvert) is **blocked** until a counterexample is explained.

**This run:** `inclusion_N_rec_subset_F` = true, `counterexample` = null, 16,855 ⊆ 16,865. Section 7’s inclusion premise holds; optimization arithmetic may proceed under that assumption.

`frontier()` is read-only: hashes for alignment, no signature recompute beyond the saved `N_rec` set used for inclusion check.

---

## Frozen-file protection

- Driver docstring: monkeypatches call sites; does not edit halo, nrec, engineering, or registered protocol files.
- Implementation: `bind.set(...)` wraps on `read_fasta_fast`, `check_records`, `hashes`, `sigma`, `contexts_fast`, `diff_fast`, `halo`, `selection`, `run_diamond` — no writes to those modules on disk.
- `p0.json` `hashes_pre` and `hashes_post` for `halo/contract.py`, `halo/update.py`, `nrec/nrec.py`, `engineering/fast_update.py`: every entry has `"equal": true` (SHA-256 unchanged pre/post run).

`entry_hash` in `halo/contract.py` is a pure hash helper; the profiler does not modify that file.

---

## Reviewer verdict

- Per-rep budget table and median summaries above are internally consistent with `p0.json` pass-T fields.
- `P0_RESULT.md` budget bullets (K1–K3) align with `p0.json` → `budget` (median-of-columns path); they differ slightly from the **corrected** median-of-per-rep-totals rule documented here.
- Closure residuals (~0.13 ms), frontier inclusion (holds), frozen hashes (all equal), and \(\mathrm{C7}/(2\lvert F\rvert) \approx 33.53\) vs \(\mathrm{C7}/\lvert F\rvert \approx 67.06\) are as stated.

No file edits were made except this review note.