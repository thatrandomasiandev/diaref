# Discovery and replay timing

Exploratory timing for one qualified indexed update (`halo/ri_update.py`). The wrapper names the four DIAMOND calls from argv and reconciles those walls with the stage buckets. This note is the timing rule for that profile.

## Four calls, named from argv

`ri_update` looks up `update.run_diamond` at the call (`import update as U`). The wrapper replaces that function for the indexed-update invocation and restores it afterward. The returned stderr string is the string `run_diamond` returns. `check_log` reads it after the search stage has exited.

The label is the command together with the path family. The command is `argv[0]`: `makedb` or `blastp`. The family is the stem of the final path component of `--in`, `--db`, and `--out`. On one call those stems are all `P_disc` or all `P_rep`.

| Label | Command | Stem | Carried by |
| --- | --- | --- | --- |
| `b_d` | `makedb` | `P_disc` | `--in` `P_disc.faa`, `--db` `P_disc` |
| `s_d` | `blastp` | `P_disc` | `--db` `P_disc`, `--out` `P_disc.m8` |
| `b_r` | `makedb` | `P_rep` | `--in` `P_rep.faa`, `--db` `P_rep` |
| `s_r` | `blastp` | `P_rep` | `--db` `P_rep`, `--out` `P_rep.m8` |

`P_disc.faa`, `P_disc`, and `P_disc.m8` are one family. `P_rep.faa`, `P_rep`, and `P_rep.m8` are the other. A call whose flagged paths mix the two stems, or carry neither, is unlabeled.

The wrapper appends labels in call order. With non-empty `rep_idx` the order is `b_d`, `s_d`, `b_r`, `s_r`. That sequence checks the labels. Each label is the argv pair above: discovery `makedb` is `b_d` because the paths say `P_disc`. Position in the sequence is the record of that pair, and the pair is what assigns the name. An unlabeled call, a repeated label, or another sequence is a harness failure. Empty `rep_idx` runs the discovery pair only (`halo/ri_update.py`); this profile's timing case is the four-call sequence.

## Three quantities

Subprocess wall, stage wall, and DIAMOND's printed total are three different quantities.

Subprocess wall. One `time.perf_counter` interval per wrapped `run_diamond`. It covers that call's child and the log write and stderr decode `run_diamond` performs before returning (`halo/update.py`). The four intervals are `b_d`, `s_d`, `b_r`, `s_r`. The clock starts after the argv label is known and stops before any parse of the text. The wrapper then returns.

Stage wall. `Stages` adds every visit to one name (`engineering/fast_update.py`: `st.t[stage] += …`). `T_build` is `stages_s["build"]`, both `with S("build")` intervals. `T_search` is `stages_s["search"]`, both `with S("search")` intervals. Each interval brackets one wrapped call, including work the wrapper does before it returns. `check_log` stands outside the search interval.

DIAMOND total. DIAMOND writes `Total time = <seconds>s` on stderr. That figure is DIAMOND's clock. Search stderr is `P_disc.log` and `P_rep.log`. Build stderr is the makedb return value; those calls pass no log path, and the update discards it, so the wrapper keeps a copy. Parse the line after `update` returns, when both stage intervals have closed. One such line per stderr. Any other count is recorded as a count, and no total is chosen to stand in for it.

## Reconciliation

\[
s_d + s_r = T_{\mathrm{search}} + \delta_s, \qquad b_d + b_r = T_{\mathrm{build}} + \delta_b.
\]

\(\delta_s = (s_d + s_r) - T_{\mathrm{search}}\) and \(\delta_b = (b_d + b_r) - T_{\mathrm{build}}\). The pre-registered absolute tolerance for subprocess-versus-stage is \(0.020\,\mathrm{s}\): \(|\delta_s| \le 0.020\) and \(|\delta_b| \le 0.020\), fixed before the run, applied to each equation on its own. DIAMOND's printed total is outside this test.

An absolute delta above \(0.020\,\mathrm{s}\) means the stage interval holds work the subprocess clock omits: the wrapper, or a log parse, running inside the stage. This note states that cause and does not assign the overrun a size.

## The subprocess walls stay out of the stage total

`total_s`, and an outer wall around the update, already contain `T_build` and `T_search`. Those buckets already contain the four calls. A breakdown may show `b_d` and `b_r` beside `T_build`, and `s_d` and `s_r` beside `T_search`, with \(\delta_b\) and \(\delta_s\). Adding \(b_d + s_d + b_r + s_r\) into a total that already contains the stage wall counts the children a second time. The remainder of the update wall after the stage buckets is that remainder alone.

## 6.525 s is that run's search stage

Job 14322894 recorded `stages_s["search"]` = 6.52512576803565 s (`carc/ri/RESULT.md`). That is discovery search plus replay search on the qualified indexed update. The qualified search wall of 6.525 s is not a pass threshold for a new run. The new run records its own `T_search`. Its timing check is the \(0.020\,\mathrm{s}\) subprocess-versus-stage test on its own four walls.
