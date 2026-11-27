# Results: PAIR interpret B3 UniRef counterfactual identity

exploratory. s3=false. speed_claim=false. **counterfactual_identity=true**.

Not a method result. Method identity remains `sha256(utf8(header+'\n'+sequence))`.

| Field | Value |
|---|---|
| Job | 14926267 |
| Clone | `/scratch1/jjt_373/halo-carc/clones/pair-interpret-6c8004afe160` |
| Commit | `6c8004afe160974ba415b9015a6c81b5af71e013` (review `460625b`) |
| Mode | `cf` — \(h'(e)=\mathrm{SHA256}(\mathrm{utf8}(\mathrm{id}\|\texttt{"\\n"}\|\mathrm{seq}))\) |
| Radii | (48, 36) |
| Elapsed | 01:02:58 |
| MaxRSS | 7380692K (~7.04 GiB) |
| Exit | 0 |
| Out | `/scratch1/jjt_373/halo-carc/exploratory/pair-interpret-b3-14926267/` |

## Equivalence gate (prior)

Job 14925731: stock mode ≡ PAIR_R on `ins_del`, `header_format`, `swiss_48_36` (`all_ok=true`).

## Measured (`B3_SUMMARY.json`)

| Quantity | Value |
|---|---:|
| \(\|\Delta'\|\) | 4,909,206 |
| expect \(\texttt{AC\_added}+\texttt{AC\_sequence\_changed}\) | 4,909,206 |
| `W_header_only_changed` under \(h'\) | 0 |
| `W_added` | 4,909,196 |
| `W_sequence_changed` | 10 |
| `W_window_only` | 34,048,059 |
| \(\|W'\|\) | 38,957,265 |
| \(n_1\) | 41,243,524 |
| \(\|W'\|/n_1\) | 0.9446 |
| stock \(\|W\|/n_1\) (14874901) | 0.954 |

**B3_DELTA_PASS.** Drop from 0.954 → 0.945: header-in-identity accounts for ~0.009 of \(n_1\) (~1 percentage point). Window-only remains dominant under the counterfactual.
