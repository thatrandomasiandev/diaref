# Schema-2 qualification

Job **14350719** completed on `a02-07` with exit 0. Slurm elapsed time was 00:00:44. The node is an AMD EPYC 7513. At job start, other users' jobs were already running on `a02-07`, so the node was shared. The label is `exploratory_single_run`. `speedup_claimed` is false.

The snapshot is `/scratch1/jjt_373/halo-carc/meta-v2` at `fca98ec01175ef182f683801769b9a360c75d759`. The implementation commit is `a84013e1bc605c3974231d90a13156bd1e946dde`. The shared checkout stayed `main` at `054358295926d25abcc8b1da680a65a32298d805`. The output directory is `/scratch1/jjt_373/halo-carc/exploratory/meta-v2-14350719/`. This file's JSON is a byte copy of that directory's `result.json`. Both SHA-256 digests are `cb440e75e2867f4542da85e8425dd5662e4b0e19e9f84ecec2ed5c5424a348b2`.

`passed` is true. Phase A `passed` is true. The unit-test return code is 0. `load_completed` is true. Tripwire is 0. The m8 SHA-256 is `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`, equal to the qualified indexed output. The production binary SHA-256 is `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`. Every registered source hash in the result matched the file that ran. `select_sets` pin `c1baebbd8512cb8bd5c8b848afde8dc187848b5fcadf28439476620e5dad8e85` is the pin the job checked. It was not recomputed for this record.

Phase A counts are \(n_0=574627\), \(n_1=575748\), \(|\Delta|=10239\), \(|R|=9118\), \(|N_{\mathrm{rec}}|=16855\), and `sigma_calls` \(1131018\). `entry_digest_count` is 575748. `entry_digest_saving` is `unmeasured`. The 575,748 new-release digests were not timed separately.

One shared-node run. Not a speedup, not a paired regression, and not progress toward 7.308 s.

O1 stays open. O8 stays supported by finite tests only. The undischarged global-dependency part of O6 stays open.

## Clocks

JSON values, not the three-decimal rounding:

| Piece | JSON seconds |
|---|---:|
| \(T_{\mathrm{setup}}\) | 5.359273297712207 |
| \(T_{\mathrm{complete}}\) | 18.554450356401503 |
| \(T_{\mathrm{internal}}\) (`total_s`) | 18.34140531066805 |
| \(T_{\mathrm{metadata}}\) | 9.988234003074467 |
| \(T_{\mathrm{load}}\) | 0.9348171725869179 |
| \(T_{\mathrm{scan}}\) | 2.868923750706017 |
| \(T_{\mathrm{select}}\) | 1.863290742971003 |
| \(T_{\mathrm{pub}}\) | 4.321202336810529 |

The three-decimal figures in the recording brief are these values rounded. None differs from the JSON before that rounding.

\[
T_{\mathrm{load}}+T_{\mathrm{scan}}+T_{\mathrm{select}}+T_{\mathrm{pub}}
=9.988234003074467
=T_{\mathrm{metadata}}.
\]

The residual is 0, which is within 0.001 seconds.

\[
T_{\mathrm{complete}}-T_{\mathrm{internal}}
=18.554450356401503-18.34140531066805
=0.213045045733453\ \text{s}.
\]

That difference is work outside the internal timer, including the `status.json` write. It is not attributed further. The brief's \(18.554-18.341=0.213\) is the same difference at three decimals.

\[
T_{\mathrm{internal}}-T_{\mathrm{metadata}}
=18.34140531066805-9.988234003074467
=8.353171307593583\ \text{s}.
\]

That is everything inside the update that is not the metadata sum: builds, searches, filtering, and the other non-metadata stages. The brief's \(18.341-9.988=8.353\) matches at three decimals.

\[
T_{\mathrm{setup}}=5.359273297712207\ \text{s}\notin T_{\mathrm{complete}}.
\]

`logical_compare_s` is 10.085450821556151. It is the Phase A comparison outside both setup accounting and \(T_{\mathrm{complete}}\).

Scan against job 14328870's three minimal runs, whose scan times are 2.858397555537522, 2.9076106445863843, and 2.886241721920669:

\[
T_{\mathrm{scan}}^{(2)}=2.868923750706017
\in[2.858397555537522,\ 2.9076106445863843].
\]

Scan did not move. One shared-node run supports neither a regression nor an improvement. The brief's closed interval \([2.858, 2.908]\) is that range at three decimals, and the JSON scan time lies in it.

\[
|I_2|-|I_1|=36900936-36900867=69\ \text{bytes}.
\]

`next_index_bytes_compared` is false. A size difference is not a failure. Logical equality is the check this qualification already required.

Arithmetic, not a prediction. \(T^{*}=21.924/3=7.308\) seconds is the historical planning reference, not a paired stock measurement from this job.

\[
T_{\mathrm{complete}}-T_{\mathrm{metadata}}
=18.554450356401503-9.988234003074467
=8.566216353327036\ \text{s}
>7.308\ \text{s}.
\]

On this run, even zero metadata cost would leave the complete wall above the planning reference. The brief's \(18.554-9.988=8.566\) matches at three decimals.

## Integration verdict

\[
\mathrm{Ready}\iff G_A\wedge G_B\wedge G_{AB}\wedge F_{1}\wedge F_{2}\wedge F_{3}\wedge F_{4}\wedge B.
\]

| Term | Value | Evidence |
|---|---|---|
| \(G_A\) | true | Job 14350433 qualified the `k=1` seam. Local result commit `d3d329bd70d8805a8eb2e00aec96acb7ee7ac341`. The CARC snapshot of that branch is still `25c98988489ea32eabaa25219735a1573e9f7479`. |
| \(G_B\) | true | Job 14350719, this file. `passed` is true. |
| \(G_{AB}\) | false | No combined arm was registered or qualified. The branches were not merged. |
| \(F_1\) | false | `research/AUDIT_2026-11-18.md` finding 1: the full-new-release contract fence is missing from `halo/update.py`, `halo/ri_update.py`, and `halo/meta_update.py`. No qualified maintained revision resolves it. |
| \(F_2\) | false | Finding 2: an existing work directory can leave a previous completion marker. Schema 2 copies that pattern. Unresolved. |
| \(F_3\) | false | Finding 3: the update default remains `THETA`, not the qualified \(\theta_{nr}\). Callers passed \(\theta_{nr}\) explicitly. The default is unresolved. |
| \(F_4\) | false | Finding 4: function-source pins omit semantic dependencies such as `ID_DELIMITERS`. Unresolved. Existing indexes were not relabelled. |
| \(B\) | not established | No paired runs give \(T_{\mathrm{metadata}}^{(2)}<T_{\mathrm{metadata}}^{(1)}\). Job 14328870 does not report this metadata sum. Scan lying inside that job's scan range is not a metadata benefit. |

\[
\mathrm{Ready}=\text{false}.
\]

Not ready to integrate. Integration will be reconsidered only as part of the partition executor in `research/PATH_FORWARD.md`, after its gate S0.
