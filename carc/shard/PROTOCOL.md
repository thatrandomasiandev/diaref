# S2 sharded discovery

This registration is S2, a pilot of sharded discovery plus one replay per query group. It is not a production executor, not S2b, not S3, and not a speed claim. Every workload is development data. An EXACT pass on development data is not O1. O1 is open. O8 is open. The global-dependency part of O6 is undischarged.

The registration label is `REGISTERED_SHARD`. The parent is `6cb8996cf5991e5a6f5f4ebe3f6d476351960f3d`. `carc/shard/REGISTERED.json` holds `sha256` as an empty object and `cuts` as null. The coordinator writes the hash table into `REGISTERED.json` after the review. The coordinator fills `cuts` after the cut job. `L` is null in this registration. `carc/shard/split.py` computes `L`. This text does not state a letter count.

## Source labels

These are source labels. They are not measurements of this pilot.

| Label | Assignment |
|---|---|
| `K_Q1` direct | KILL |
| `K_Q1` relaxed-P | KILL |
| `K_Q1` k0 | KILL |
| `K_Q2` merge | KILL |
| `K_Q2` one-run | PASS |
| `K_S4` | PASS |

The one-run PASS does not say that replay bytes equal stock. That equality is the EXACT predicate this pilot measures. The `K_S4` PASS is a source label. It is not a measurement, and it does not say a database partition of DIAMOND matches stock.

## Reference

\(E\) is Swiss-Prot 2026_03:

`/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`. The S0 stocks counted \(n = 575748\) records and \(L = 209017843\) letters. Both match the `carc/bench` makedb lines and the pinned `--dbsize` in `carc/batch`. \(574627\) is the 2026_01 record count and the old-release cache pin. It is not \(n\).

`split.py` calls `contract.check_records` on \(E\) with `hashes=True` before any id index. A `ContractError` is `INVALID_INPUT`. The executor calls `check_records` on \(E\) with `hashes=True` and on each query with `hashes=False` before any id dict. A record count other than \(575748\), or an \(L\) or \(n\) that disagrees with the cuts object, is a refusal of that input.

A record is \((\mathrm{id}, \mathrm{header}, \mathrm{sequence})\). Letter totals are `sum(len(sequence))` with no separators. \(\mathrm{prefix}[0] = 0\), and \(\mathrm{prefix}[i]\) is the letter total of records \([0, i)\). \(L = \mathrm{prefix}[n]\).

The identifier set of \(E\) is `contract.diamond_id` on each reference header. Printed `qseqid` and `sseqid` are columns 0 and 1 of a twelve-column m8 line.

## Command

\(\theta_{nr}\) is `halo/contract.py` `THETA_NR`, which is `THETA` plus `--no-ranking`:

```
--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2
--outfmt 6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore
--no-ranking
```

The twelve outfmt fields are `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`.

The binary is `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`, SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`.

`--dbsize` is the decimal of \(L\) on every exact-path run, including single-block stock. It is one flag. It is the full-reference letter total. It is not a shard letter count. `makedb` uses `--threads 8`. `tmpdir` is the stage directory.

`execute.py` imports `contract.THETA_NR`. It asserts that the last token is `--no-ranking` and that `-k` is followed by `0`.

## Workloads

All three are development data. The driver pins path, md5, and SHA-256. TE also has a byte count. A missing file, an unreadable file, or a digest mismatch is `INVALID_INPUT`. The result names the pin. There is no directory walk and no substitute file.

| Name | Path | md5 | SHA-256 | Bytes |
|---|---|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` | `b8b053fac41849b65542804de4d1ae45396211498300c42e01d9140a11ef8643` | |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` | `93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8` | 114470 |
| TQ | `/scratch1/jjt_373/halo-carc/inputs/s0_qt_20261119.faa` | `32d2d414cc393336a9f1d05aff3f51c9` | `e3f8bed805c2de85e20a8b380d909be6a7da37d2b50598087bcac289a4e71847` | |

The pairs file is the S0 stock `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8`, SHA-256 `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a`. That body has no `--dbsize`. Cuts are registered from it before any sharded run. They are not recomputed from the pinned S2 stock. The executor reads boundaries and ranges from the cuts object and does not recompute targeted cuts. It recomputes \(L\) and requires equality with `cuts["L"]`.

`h(c)` counts distinct `(qseqid, sseqid)` pairs in that file whose subject id is the id of a record adjacent to \(c\). Lines are UTF-8. The pair is columns 0 and 1. A short line is `INVALID_INPUT`.

## Cuts

`split.py` implements these rules. It does not search. It calls `fast_update.halo` and does not reimplement it. Radii are `before = 16` and `after = 32`.

\[
H(E, K) = \texttt{fast\_update.halo}(E, K, 16, 32)
\]

The return value is the set of indices outside \(K\).

### Natural

For each \(k \in \{2, 4, 8\}\) and each \(s \in \{1, \ldots, k-1\}\), the boundary \(b_s\) is the index \(i \in \{1, \ldots, n-1\}\) minimizing \(\lvert k \cdot \mathrm{prefix}[i] - s \cdot L \rvert\). A tie takes the smaller index. The \(k-1\) boundaries are independent. The shards are \([0, b_1), [b_1, b_2), \ldots, [b_{k-1}, n)\).

Boundaries that are not strictly increasing are a finding. The generator exits 1 and writes that finding. It does not move a boundary.

### Halo check

For a boundary \(i\), the first index of the right piece, the adjacent records are the indices \(\ge i\) in \(H(E, \{i-1\})\), union the indices \(< i\) in \(H(E, \{i\})\). That set is the singleton reduction of `fast_update.halo`.

Before a cut is registered, `split.py` also computes `fast_update.halo` on the full left prefix and on the full right suffix. Those two sets must equal the singleton reduction. A mismatch is a finding, exit 1, and no successful cuts object. The check records that the singleton call is the contiguous case of the frozen function.

### Targeted

The registered reading of "±5% of the natural cut's letter offset" is

\[
\lvert \mathrm{prefix}[i] - \mathrm{prefix}[b] \rvert \cdot 20 \le \mathrm{prefix}[b]
\]

with \(b\) the natural boundary. For each natural boundary, the candidate \(i \in \{1, \ldots, n-1\}\) inside that inequality maximizes \(h(i)\). A tie takes the candidate closer to the natural offset, then the smaller index. Candidates are independent. Chosen indices that are not strictly increasing are a finding. The generator exits 1 and does not repair them.

`sum_h` is the sum of the per-cut values of \(h\). It is not a unique-pair count. `sum_h = 0` makes the halo-off control UNEXERCISED.

On success the cuts object has `outcome` `"cuts"`, \(n\), \(L\), both digests of \(E\) and of the pairs file, the tolerance inequality, and, for each of `natural` and `targeted` and each \(k\), `boundaries`, `ranges`, `shard_letters`, and `adjacent_n`. Targeted entries also have `h`, one integer per boundary, and `sum_h`.

`split.group_ranges(n_query, g)` returns the query partition used below. Let \(q = \lfloor n_q / g \rfloor\) and \(r = n_q \bmod g\). The first \(r\) groups have length \(q+1\) and the remaining groups have length \(q\). Groups are contiguous, cover \([0, n_q)\), and earlier groups are the larger ones. Sizes differ by at most one.

## Discovery, grouping, replay, \(\rho\), and \(\tau\)

Shard \(s\) has index range \(R_s\) from the cuts object. Its discovery reference is \(R_s \cup H(E, R_s)\), written in increasing reference index. Its discovery query is the full workload. \(D_s\) is that m8. Every discovery `blastp` uses `THETA_NR` and `--dbsize` \(L\).

\[
U_q = \mathrm{ids}(E) \cap \bigcup_s \{\text{subject id of a line of } D_s \text{ whose query id is } q\}
\]

\[
U_G = \bigcup_{q \in G} U_q
\]

Requested \(g\) is 1 and 4. Groups come from `group_ranges`. \(H_Q\) is `fast_update.halo` on the query list at radii 16 and 32.

The replay reference is \(U_G \cup H(E, U_G)\), written in increasing reference index. The replay query is \(G \cup H_Q(G)\), written in increasing query index. Replay uses `THETA_NR` and `--dbsize` \(L\).

An empty \(U_G\) is an empty body. It does not call DIAMOND and it does not call `check_preconditions`. It is not a refusal.

A nonempty replay calls `check_preconditions` on the replay letter totals before the search and `check_log` after it. `check_preconditions` requires \(0 < \mathrm{db\_letters} \le 2000000000\), \(0 < \mathrm{query\_letters} < 2000000000\), and \(\mathrm{db\_letters} < 268435456\). `check_log` requires one query block, one reference block reported as `1/1`, algorithm `Double-indexed`, block size `2000000000`, and target limit `unlimited`. A `ContractError` from either function refuses that cell.

The fences are `check_preconditions`, `check_log`, and \(\tau_G = 0\). Passing a fence leaves the global-dependency part of O6 undischarged. `--dbsize` is not what selects the algorithm.

Only requested \(g = 1\) falls forward. If any group fails a fence, the driver tries \(g = 2, 3, \ldots\) and uses the smallest \(g\) on which every group passes. It records `requested_g` and `used_g`. Discovery for that workload, \(k\), and cut rule is shared and is not repeated. Requested \(g = 4\) does not fall forward. A fence failure there refuses the cell.

\(\rho_G\) keeps the replay's printed lines whose query id is in the group and whose subject id is in \(U_G\), in the order DIAMOND printed them. \(\tau_G\) counts those kept lines whose subject is not in that query's own \(U_q\). \(\tau_G > 0\) refuses the cell.

\(\hat F\) is the concatenation of the \(\rho\) bodies in group order. Each kept line is terminated by `\n`. A nonempty body ends in a newline. An empty group adds nothing.

The stock \(F\) is one `makedb` of the full reference per workload, then `blastp` of that workload with `THETA_NR` and `--dbsize` \(L\), twice. `check_preconditions` and `check_log` both apply. The two bodies must be byte-identical. The later cells use the first body as \(F\). A difference is `DETERMINISM_FAILURE`. Two identical bodies are a requirement of this job. They leave O8 open.

Discovery is shared across the two requested values of \(g\) for the same workload, \(k\), and cut. The stock is shared across every cell of a workload. Per-stage m8 files stay under the output directory.

Stage wall times are descriptive floats. Grouping is the set arithmetic and may be near zero. The result has no speedup ratio.

## EXACT

EXACT is ordered byte equality of \(\hat F\) and the pinned single-block \(\theta_{nr}\) stock \(F\), including a trailing newline. `compare.ordered_equal` is that test.

The grid is \(3 \times 2 \times 2 \times 3 = 36\) cells: \(k \in \{2, 4, 8\}\), cut rule in `{natural, targeted}`, requested \(g \in \{1, 4\}\), and the three workloads. Each cell is `pass`, `fail`, or `refusal`.

| Cell | When |
|---|---|
| `pass` | \(\hat F\) and \(F\) are ordered-equal, and the cell was not refused |
| `fail` | both bodies exist and differ, and the cell was not refused |
| `refusal` | \(\tau_G > 0\), a fence failure, or `check_log` raised on a contract search |

A refusal is neither a pass nor a fail. `compare.cell_outcome` returns `refusal` when the cell was refused, including when the bytes happen to be equal.

Beside each cell the result reports `miss`, `spur`, and `phi`.

A pair is `(qseqid, sseqid)`. Several lines for one pair count once. A line with no tab raises. `miss` is the number of pairs in \(F\) absent from the union of pairs in the discovery bodies \(D_s\). `spur` is the number of pairs in that union absent from \(F\). `compare.miss_spur` computes both.

`phi` groups full lines by `qseqid` and keeps order. A query differs when the two sequences differ. A query present on only one side differs. The numerator is that count. The denominator is \(n_q\), the number of records in the query file. `phi` is the float ratio. The denominator is not the number of queries that have hits.

`miss > 0` stops the grid. The driver writes the cell, sets `stop_reason` to `miss`, does not start another cell, and exits 0. The coordinator root-causes an EXACT failure that `miss > 0` or a named S1 mechanism does not explain, before any further claim.

A nonzero DIAMOND return on the exact path is `EXECUTION_FAILURE` for that cell. The driver records it and stops the grid.

The grid result is `result.json` with `label` `S2_EXACT`, `outcome`, `development_data` true, `exact_is_not_O1` true, the three open obligations, \(L\), \(n\), `cells`, `stop_reason`, and the frozen hashes observed at the start and at the end.

## Controls

`controls.py` owns the controls. It does not import the executor. A failed expectation is a finding written into the result. It is not a reason to change the command and rerun. The same pins, the same frozen hashes, and the same binary apply. All three workloads remain development data.

`d` is `compare.multiset_delta`. It is the size of the multiset symmetric difference of full lines. A stock-only line and an other-only line with the same coordinate key, columns 0, 1, 6, 7, 8, and 9 when the line has at least ten columns, are one `value_changed` pair and contribute 2 to \(d\). An unmatched stock line is `missing`. An unmatched other line is `extra`. When \(d = 0\) and the line sequences differ, `reorder_only` is true and `nu` is the number of queries whose order changed. When \(d = 0\) and the sequences match, `reorder_only` is false and `nu` is 0. Otherwise `reorder_only` is false and `nu` is the number of distinct `qseqid` values in `missing`, `extra`, or `value_changed` lines. The identity \(d = \mathrm{missing} + \mathrm{extra} + 2 \cdot \mathrm{value\_changed}\) holds. Ordered equality is a separate predicate. A reorder has \(d = 0\) and fails EXACT.

The control command is `python3 -I carc/shard/controls.py MODE OUT DIAMOND CUTS [GRID_RESULT]`, with `MODE` one of `dependency`, `halo-off`, `unpinned`, `multiblock`, or `naive`.

### Halo-off

\(H_E\) is empty at the cut. The discovery reference is the shard range alone. Natural and targeted cuts, workloads TE and W1, \(k \in \{2, 4, 8\}\), requested \(g = 1\). Replay still uses `fast_update.halo` around \(U_G\) and around the query group. `--dbsize` is \(L\).

Exposure is `sum_h` for that cut set. A cell with \(d = 0\) is UNEXERCISED. It is not a pass. The run still happens. Natural cuts have `sum_h = 0`. Targeted cuts have `sum_h` 6, 16, and 37 for \(k = 2, 4, 8\).

### Dependency cuts

\(M\) is the union, over TE and W1, of stock pairs absent from that workload's U-E body. The side of each subject is read from the S0 replay FASTA files: a neighbor present in the full-on `P_rep.faa` and absent from the U-E `P_rep.faa`. A left neighbor places the boundary at the subject's index. A right neighbor places the next index. The rule does not call `halo`. \(c^{\mathrm{dep}}\) has 18 boundaries and \(k^{\mathrm{dep}} = 19\). \(M = 11\), \(\chi_{\mathrm{cut}} = 11\), and no pair is unrecovered. Every shard has at least 96 letters and at most 59949214. That maximum is below 256 MiB and below one block.

Requested \(g \in \{1, 4\}\), on TE and W1. EXACT uses the cut halo. LB leaves the cut halo empty. The prediction, registered before the run, is \(\mathrm{miss} \ge 1\) on TE for LB. If \(d = 0\) while \(\chi_{\mathrm{cut}} = |M| > 0\), the cell records that finding. The cuts are not moved. An EXACT failure stops this mode and the remaining controls.

### Unpinned

\(k = 4\), natural cuts, requested \(g = 1\), workload W1. Discovery and replay omit `--dbsize`. The comparison stock is the pinned single-block stock, `THETA_NR` plus `--dbsize` \(L\), run in this process. The expectation is \(d > 0\). If \(d = 0\), the cell records `expectation_failed: true`. `--dbsize` is not added back.

### Naive merge

No new search. For stored discovery of W1 and TE, \(k \in \{2, 4, 8\}\), and both cut rules, the control concatenates the \(D_s\) rows per query and sorts them by the printed e-value ascending, the printed bitscore descending, the shard index ascending, then the original line index ascending. Those printed fields are columns 10 and 11. The sort parses the printed text. It does not recompute an e-value. The sorted body is compared with the pinned stock body recorded in the grid result. The result reports \(d\), `phi`, and the missing, extra, value-changed, and reorder-only counts. This comparison is descriptive. It is the merge that `K_Q2` merge killed. If the grid result has no discovery paths, the control exits 2 with `INVALID_INPUT` and problem `grid discovery paths missing`. It does not search the filesystem for a substitute m8.

### Stock multi-block

For W1 and TE, for \(\theta \in \{\theta_{nr}, \theta_{def}\}\) and \(B \in \{2, 4, 8\}\), one search is compared with `compare.multiset_delta` and `compare.phi` to the same command's single-block run. Both sides use `--dbsize` \(L\).

\(\theta_{def}\) is `--threads 2` plus the outfmt fields of `THETA`:

```
theta_def = ["--threads", "2"] + contract.THETA[contract.THETA.index("--outfmt"):]
```

That command has no `--no-ranking`, no `--min-score`, no `-k`, no `--motif-masking`, no `-b`, and no `--comp-based-stats`. Single-block \(\theta_{nr}\) is `THETA_NR`, which already contains `-b 2.0`. Single-block \(\theta_{def}\) passes no `-b`. The binary default is 2.0.

`-b` is chosen by simulating `load_twopass`. A block keeps including the next record while the letters already accumulated in that block are still below `max_letters`. `max_letters = int(chunk_size * 1e9)`, the cast the binary logs. The simulator searches integer `max_letters` from \(L // (B + 1)\) upward until the simulated block count equals \(B\). Among matches, it picks the `max_letters` closest to \(L // B\). The flag text is `format(max_letters / 1e9, ".12g")`, and the driver requires `int(float(text) * 1e9) == max_letters` before the run. If no simulated value gives \(B\), the cell records `no_block_size` and does not run.

After the run, every `Processing query block a, reference block i/n` line is parsed. `processed` is the number of distinct reference-block indices \(i\). The denominator \(n\) is an upper bound. It is not the count. The cell also records `Block size =`. If `processed != B`, the outcome is `block_count_mismatch`. There is no second `-b`.

The single-block log must show exactly one reference block. If it does not, the cell records `single_block_not_one` and that run is not the baseline.

`check_log` raises on these multi-block runs and on \(\theta_{def}\). The control catches the raise, records `check_log_raised: true`, and keeps the body. That raise is not a refusal of this control. Single-block \(\theta_{nr}\) still has to pass `check_log`. A raise there is `CONTRACT_REFUSAL`.

### Determinism

Each single-block stock, \(\theta_{nr}\) and \(\theta_{def}\), on each workload, is run twice. \(d = 0\) is required. A difference is `DETERMINISM_FAILURE`. The job stops and exits 1. The same stop applies to the grid's two \(\theta_{nr}\) stock bodies. The match leaves O8 open.

Each control mode writes `OUT/result.json` with the three open obligations, `development_data: true`, and descriptive `seconds` per stage. There is no speedup field.

## Stop rules

The job stops for a determinism failure, a protected-hash change, or `INVALID_INPUT`. `INVALID_INPUT` names the pin and exits 2, and it still writes `result.json`. A protected-hash mismatch writes `outcome` `PROTECTED_HASH` and exits 1. The frozen hashes are checked at the start and at the end of the exact path, and inside `controls.py` `main`.

The job reports and continues for a refusal, for UNEXERCISED, and for a nonzero multi-block distance. `miss > 0` is the grid stop in the EXACT section. A failed control expectation is a finding. It does not change the command.

## Jobs

The coordinator submits the jobs. They are non-exclusive, on partition `main`, with constraint `epyc-7513` and account `biyik_1165`. Grid and controls request 8 CPUs, 16 GB, and 4 hours. The cut-only job requests 4 CPUs, 16 GB, and 1 hour.

Each job uses a fresh directory under `exploratory/`. The clone must not be the shared checkout `054358295926d25abcc8b1da680a65a32298d805`.

The commands are:

```
python3 -I carc/shard/split.py OUTPUT_JSON
python3 -I carc/shard/split.py dependency OUTPUT_JSON
python3 -I carc/shard/execute.py OUT DIAMOND CUTS_JSON
python3 -I carc/shard/controls.py MODE OUT DIAMOND CUTS [GRID_RESULT]
```

`DIAMOND` is the binary pinned above. Stage wall times are descriptive.

## Frozen files

These files are imported and never edited. This registration does not merge a branch and does not edit a manuscript. `execute.py` and `compare.py` stay byte-identical to `553934f`. `compare.py` has no DIAMOND dependency and no CARC path.

| File | SHA-256 |
|---|---|
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |
