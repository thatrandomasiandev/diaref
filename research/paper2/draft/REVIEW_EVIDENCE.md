# Evidence review

Independent recomputation of the seven checks in `research/paper2/draft/EVIDENCE_ROUND.md`. Sources read: that file, `research/paper2/draft/SETUP_FACTS.md`, `carc/explore/q2_localize.py`, `carc/explore/results/q2_a0.json` through `q2_a4.json`, `carc/explore/results/window.json`, and `THETA` / `THETA_NR` in `halo/contract.py`. No other file was edited. No job was submitted.

A finding is blocking when a stated number disagrees with the file it cites, or when these jobs are called registered. An exploratory label is present on the round. The blocking count is the number of such findings.

Ratios below are the exact quotients of the printed decimal numerals. “Nearest float64” means round-to-nearest, ties-to-even, which is what `float(Decimal)` returns. A left-to-right float64 evaluation of the same printed literals is recorded beside it, because addition and division in float64 are a different operation from the exact quotient.

## 1. Lambda

Stated: \(\lambda = 1579806025/1590332395 = 0.9933810252290056\).

The numerator is the letter count stated in `EVIDENCE_ROUND.md`. The denominator is \(L(E_1^{(8)})\) in `SETUP_FACTS.md`, 1590332395. The exact quotient is

\[
1579806025/1590332395 = 0.9933810252290056633\ldots
\]

Its nearest float64 is `0.9933810252290056`. The float64 division of the two integers is that same value, at ulp distance 0 from the printed decimal. Match.

The numerator is the stated letter count. It is not a field in `window.json`. Job `15107172`’s instrumentation file was not reopened for this check.

## 2. \(R\)

Stated:

\[
R = \frac{0.6461493624999999}{0.6840847833333334+0.7368914127777778+0.0012398894444444549+0.07225122944444422} = 0.43236098642946896.
\]

The exact sum of the four denominator numerals is \(1.4944673149999998749\). The exact quotient is

\[
0.6461493624999999 / 1.4944673149999998749 = 0.43236098642946898714\ldots
\]

The nearest float64 is `0.43236098642946896`, ulp distance 0 from the printed \(R\). Match.

Left-to-right float64 addition of the four denominator literals yields `1.494467315`. Dividing the printed numerator by that float yields `0.4323609864294689`, one ulp below the printed \(R\). The printed value is the exact quotient rounded to float64.

## 3. Discovery over stock

Stated: \(0.6840847833333334 / 0.6461493624999999 = 1.0587\).

The exact quotient is \(1.0587099872490139706\ldots\). Its nearest float64 prints as `1.058709987249014`. Rounded half-even to four decimal places, the exact quotient is 1.0587. The fifth decimal digit is 0. Match at the four places the markdown prints.

## 4. Swiss-Prot ratio and the four-term sum

Stated numerator (stock): `0.013803658611111111`.

Stated denominator: `0.007329551111111113`.

Stated \(R_{\mathrm{Swiss}}\): `1.8832884035948232`.

The four split terms are discovery `0.0006006736111111111`, replay `0.0037259255555555553`, halo `0.000016595833333333192`, and bookkeeping `0.0029863561111111137`.

Their exact sum is \(0.007329551111111113292\). The difference from the printed denominator is \(+2.92\times 10^{-19}\). Rounded half-even to 18 decimal places, the precision of the printed denominator, that sum is `0.007329551111111113`. The first omitted digit is 2. At the printed places, the four terms sum to the denominator.

The exact quotient of the printed stock and the printed denominator is \(1.883288403594823254\ldots\). The nearest float64 is `1.8832884035948232`, ulp distance 0 from the printed \(R_{\mathrm{Swiss}}\). The exact quotient of the printed stock and the exact four-term sum has the same nearest float64. Match.

Left-to-right float64 addition of the four terms yields `0.0073295511111111135`, one ulp above the printed denominator. Float64 division of the printed stock by the printed denominator yields `1.8832884035948234`, one ulp above the printed ratio. The printed ratio is the exact quotient rounded to float64.

Recomputed \(R_{\mathrm{Swiss}}\) from `carc/explore/results/swiss_ledger.json`: phase 2 `cpu_s` over the sum of phase `cpu_s` for ids 3–7 minus `verify_*` on those phases, discovery and replay from command `cpu_children_s` in phases 4 and 6, halo from `halo_*` on phases 3–7, and bookkeeping the remainder; every printed CPU-hour equals those seconds divided by 3600, and the ratio equals the printed value.

## 5. Q2 distances

`d_rep` and `d_blk` in the markdown table equal the fields in each result JSON. The `job` field equals the job id in that row. Every JSON `label` is `exploratory; no prediction registered`.

| Arm | Markdown \(d_{\mathrm{rep}}\), \(d_{\mathrm{blk}}\), job | JSON |
|---|---|---|
| \(a_0\) | 0, 14, 15120394 | 0, 14, 15120394 |
| \(a_1\) | 0, 14, 15120395 | 0, 14, 15120395 |
| \(a_2\) | 0, 0, 15120396 | 0, 0, 15120396 |
| \(a_3\) | 0, 14, 15120397 | 0, 14, 15120397 |
| \(a_4\) | 0, 0, 15120393 | 0, 0, 15120393 |

Match.

## 6. Arm argv against `halo/contract.py`

`THETA` at `halo/contract.py` lines 13–15 is the stored `argv` of `a0` and of `a1`, token for token. It contains `-k` `0`. It contains neither `--algo` nor `--no-ranking`.

`THETA_NR` is `THETA + ["--no-ranking"]`. That list is the stored `argv` of `a2` and of `a4`.

`a2` is `a0` plus the single token `--no-ranking`. `a3` is `a0` plus the two tokens `--algo`, `0`, and nothing else. `a3` is neither `THETA` nor `THETA_NR`.

The `ARMS` table in `carc/explore/q2_localize.py` is the same five lists. The JSON `argv` is that arm list. `with_block` replaces the `-b` value at execution, so the M run uses `-b 0.1` while the recorded arm argv still shows `-b 2.0`. Match.

## 7. `window.json`

`abs_W` is 5018958. The five cause counts are `sequence_changed` 1, `header_only` 500446, `added_renamed_token` 0, `added_new_accession` 612883, `window_only` 3905628. Their sum is

\[
1 + 500446 + 0 + 612883 + 3905628 = 5018958.
\]

The markdown cause table uses those five counts, and its \(|W|\) is 5018958. Match.

`abs_removed` is 814590. From the same file, \(n_{\mathrm{E0}} -\) `retained_records` \(= 4855094 - 4540951 = 314143\), and `sequence_changed` + `header_only` \(= 1 + 500446 = 500447\). Then

\[
314143 + 500447 = 814590.
\]

That equals `abs_removed`. Match.

The same file’s `predecessor_differs` / `retained_records` \(= 4158275/4540951\) has float64 value `0.9157277847745989`, equal to `predecessor_differs_fraction` and to the fraction printed in the markdown.

`radii_e` is `[48, 36]`. The file label is `exploratory read-only; not a registered S3 result`.

## Labels

`EVIDENCE_ROUND.md` opens with “Exploratory” and states that nothing in the file is a registered S3 result. The Q2 section says “Exploratory. No prediction was registered.” The window cause split is labeled exploratory. Each Q2 result JSON carries the exploratory label above. `q2_localize.py` describes itself as an exploratory comparison and not a registered result. The Swiss block is labeled Development, and the prose says the result file labels that block “not R, not S3”. The check-field quantities from job `15107172` are labeled measured inside a file that states it is not a registered S3 result. None of these jobs is called registered.

## Remote \(d_{\mathrm{blk}}\) for \(a_0\)

The SSH master to `discovery` was up (`ssh -O check`, pid 46912). One distance was recomputed from

`/scratch1/jjt_373/halo-carc/exploratory/evidence-round/q2-15120393_a0/S/hits.m8` (2871727368 bytes)

and

`/scratch1/jjt_373/halo-carc/exploratory/evidence-round/q2-15120393_a0/M/hits.m8` (2871728453 bytes).

The function is the multiset line distance in `q2_localize.py`: count stripped, non-empty lines that do not start with `#`, then add the two one-sided `Counter` differences. Result: 0 lines only in S, 14 lines only in M, \(d_{\mathrm{blk}} = 14\). That equals `q2_a0.json` and the markdown row for \(a_0\). \(d_{\mathrm{rep}}\) was taken from the result JSON. The `Sp` hit file was not read.

## Blocking findings

No stated number in these seven checks disagrees with the file it cites. The printed ratios equal the exact quotients rounded to the places and float64 values written in the markdown. The jobs are labeled exploratory, measured, or development, and are not called registered.

evidence_blocking_total: 0
