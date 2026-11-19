# S2b targeted pair

This applies the registered S2b replay rule in `carc/s2b/PROTOCOL.md` to one synthetic pair. It is not O1. It is not S3. It is not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

The coordinator submits `carc/s2b_targeted/s2b_targeted.sbatch`. This directory does not submit. `python3 -I carc/s2b_targeted/driver.py --self-check` builds no FASTA and does not call DIAMOND.

This file is the committed edit rule. `MANIFEST.md` is the per-edit list. The job writes it. It is not a source file.

## Pair

\(Q_0 = Q_1\). Both sides are the same query file. Workloads run TE, then W1. The files are the pinned files in `carc/s2b/driver.py`.

| Side | Path | md5 |
|---|---|---|
| \(E_0\) | `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz` | `bc9d398533e6df582b563c6c03093bd0` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |

\(E_0\) is Swiss-Prot 2026_03. The counted \(n\) is \(575748\). The counted \(L\) is \(209017843\). A mismatch exits 2. No `makedb` and no `blastp` has been started. \(574627\) is the 2026_01 count. This pair does not open that file.

\(E_1\) is the synthetic edit of this \(E_0\). Its \(L\) is the sum of its sequence lengths, with no separators. That integer is not \(209017843\) unless the edits happen to preserve it. Discovery and replay pass `--dbsize` of that counted \(L(E_1)\). Stock does not pass `--dbsize`.

The binary is `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`, SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`. The source commit of the admission line is `6dc57174369ba131d35a21db9735a48ac01e6610`. The driver does not compile DIAMOND.

## Targets

The 11 targets are the `REGISTERED` tuple in `carc/window/driver.py`, in that tuple's order.

| Order | Workload | Query | Subject | Name |
|---|---|---|---|---|
| 1 | TE | `WP_001026276.1` | `sp\|A9BCC5\|CH10_PROM4` | `CH10_PROM4` |
| 2 | TE | `WP_001026276.1` | `sp\|Q5GST6\|CH10_WOLTR` | `CH10_WOLTR` |
| 3 | W1 | `WP_000070491.1` | `sp\|P26319\|FIMZ_SALTY` | `FIMZ_SALTY` |
| 4 | TE | `WP_000107384.1` | `sp\|Q00407\|VHUA_METVO` | `VHUA_METVO` |
| 5 | TE | `WP_000137873.1` | `sp\|Q31S42\|RPAA_SYNE7` | `RPAA_SYNE7` |
| 6 | TE | `WP_000256438.1` | `sp\|Q0WWW9\|XYLL3_ARATH` | `XYLL3_ARATH` |
| 7 | TE | `WP_000493792.1` | `sp\|Q39QB5\|NUOI2_GEOMG` | `NUOI2_GEOMG` |
| 8 | W1 | `WP_000106759.1` | `sp\|P59394\|CAIB_SHIFL` | `CAIB_SHIFL` |
| 9 | W1 | `WP_000135625.1` | `sp\|A0JY70\|ATP6_ARTS2` | `ATP6_ARTS2` |
| 10 | W1 | `WP_000135625.1` | `sp\|A4WNY6\|ATP6_CERS5` | `ATP6_CERS5` |
| 11 | W1 | `WP_000179819.1` | `sp\|P41775\|COX3_MYTED` | `COX3_MYTED` |

The index of a target is the index of its subject accession in the parsed \(E_0\). An accession that is missing or repeated stops the run before DIAMOND and names that target. The driver does not read `cuts.json` for this index.

## Edit rule

The generator is `random.Random(20261124)`. One instance is used for the whole file. Halos are computed on the parsed \(E_0\), before any edit is applied. Each target is one call of `engineering/fast_update.py` `halo` on that full list, with the keep set equal to that target's index, radii 16 and 32. The call returns indices outside the keep set. Those indices are the halo. The driver does not reimplement the walk.

If that halo has fewer than two records, the run stops and names that target. No later target is edited. No DIAMOND process starts.

Otherwise the choice domain is the halo indices sorted ascending. The generator then draws, in this order:

1. The delete index, `choice` on that domain.
2. The modify index, `choice` on the domain without the delete index.
3. The residue position, `randrange` on the length of that record's sequence.
4. The replacement letter, `choice` on `ARNDCQEGHILKMFPSTWYV` with the current residue removed, alphabet order preserved.
5. The insert side, `choice` on `("before", "after")`.
6. The insert length, `randrange(50, 101)`, so the length is an integer from 50 through 100.
7. The insert residues, left to right, each `choice` on `ARNDCQEGHILKMFPSTWYV`.

The modified record keeps its accession and its header. The sequence changes at that one position. A draw that selects a registered target index, or an index already deleted or modified for an earlier target, stops the run and names the current target. The driver does not draw a replacement. The target record itself is not edited.

The inserted accession is `syn|20261124|{name}`. The header is that accession. `before` places the new record immediately before the target record. `after` places it immediately after the target record. Placement is by the target record, after deletions, so a deleted neighbor does not become the neighbor of the target.

Eleven deletions and eleven insertions leave \(n(E_1) = 575748\). \(L(E_1)\) is counted on the synthetic file. The registered \(209017843\) is \(L(E_0)\).

Edits are applied only after every target has a draw. Modifications replace sequences in the parsed list. The rebuilt list omits deleted indices and inserts each new record on the chosen side of its target. Unchanged records keep their parsed tuples.

Identity is the registered S2b identity: (accession, SHA-256 of the sequence bytes with newline bytes removed). A modified accession is in both \(\Delta^-\) and \(\Delta^+\). A deleted accession is in \(\Delta^-\) only. An inserted accession is in \(\Delta^+\) only. The target accessions are retained.

## Manifest

The job writes `MANIFEST.md` under the output directory before any DIAMOND process. Each edit is one row:

```text
index	accession	kind	target
```

`kind` is `delete`, `modify`, or `insert`. Rows follow the tuple order, and within a target the order is delete, then modify, then insert. A delete or modify index is the index in \(E_0\) passed to `halo`. An insert index is the index of the new record in \(E_1\). A stop writes the target name and no edit row.

## What the cell runs

The full cell is the registered rule. \(H_E\) is one `fast_update.halo` call at radii 16 and 32. \(H_Q\), the unchanged part of \(\Delta Q\), and \(N_{E_1}\) use the record interval \((i - 16, i + 32]\). \(Q_0 = Q_1\), so \(\Delta Q\) is empty and the full-discovery search of \(\Delta Q\) is not launched. The builder still passes `--dbsize` \(L(E_1)\) on that search when \(\Delta Q\) is non-empty.

\(g = 4\). Groups are `carc.shard.split.group_ranges`. One replay per group. \(\theta_{nr}\) is `THETA_NR`. `makedb` uses `--threads 8`. Every `blastp` uses the `--threads 2` inside \(\theta_{nr}\).

Stock \(\mathrm{Out}(Q_0, E_0)\) and stock \(\mathrm{Out}(Q_1, E_1)\) are `blastp` with no `--dbsize`. Subset discovery and every group replay pass `--dbsize` of the counted \(L(E_1)\). An empty query file or an empty reference writes an empty body and does not call DIAMOND.

Before every `blastp` and every non-empty `makedb`, the single-block fence is \(0 < \mathrm{db\_letters} < 268435456\). `--dbsize` is not that letter count. `check_log` runs on every `blastp` log. A `ContractError` is an execution failure. It is not a scientific \(d\).

The candidate is the concatenation, in group order, of \(\rho_G\) applied to that group's replay. No line from \(\mathrm{Out}(Q_0, E_0)\) is written into it. \(\tau\) is computed on the kept rows. `compare.ordered_equal` is the byte test against the stock file. `compare.multiset_delta` supplies \(d\).

The driver reports \(|\Delta^-|\), \(|\Delta^+|\), the modified-accession count, and, for each workload's full cell, \(\sum_q |U_q|\) and \(|E_1|\) as two integers.

## Controls

The three cells are one command family. The argv builder, \(\theta_{nr}\), and the `--dbsize` rule do not change.

| Cell | Reference set |
|---|---|
| full rule | \(\Delta^+ \cup H_E(\Delta^+) \cup N_{E_1}(\Delta^-)\) |
| `C_no_deletion` | the same rule with \(N_{E_1}(\Delta^-)\) omitted |
| `C_no_modified` | the same rule with each modified accession treated as retained, so that accession is in neither \(\Delta^-\) nor \(\Delta^+\) |

Inside a workload the full cell runs, then `C_no_deletion`, then `C_no_modified`. The full cell's two registered stopping conditions still hold: ordered bytes equal the stock, and \(\tau = 0\). A byte difference, including a reorder whose multiset \(d\) is 0, has outcome `unexplained`. \(\tau > 0\) with equal bytes has outcome `tau`. Later cells do not start. The driver does not edit the command and does not rerun the cell.

When the full cell does not stop, each control is scored on the 11 pairs. A pair is scored on the workload named in its row. The control outcome is `UNEXERCISED` when every pair's \(d\) is 0. That outcome is not a pass. The control outcome is `exercised` when at least one pair has \(d > 0\). The driver records the outcome. It does not draw a different edit, change a flag, or start the cell again.

## Directory

Job `14384614` failed because DIAMOND was passed `--tmpdir` `stock_e0_tmp` and that directory did not exist. Every `makedb` and every `blastp` in this pilot carries one `--tmpdir`. `create_tmpdir` creates that directory, including its parents, and returns only after the path is a directory. `subprocess.run` is after that call. A process is not started when the directory is absent.

## Inventory

The count below is the upper count: \(\Delta Q\) empty, every discovery reference non-empty, every group replay non-empty, both controls reached on both workloads. A skipped empty search only shortens the run. A halo stop starts none of these processes.

| Search | How many | `--dbsize` |
|---|---:|---|
| `makedb` of \(E_0\), once | 1 | |
| `makedb` of synthetic \(E_1\), once | 1 | |
| stock `blastp` of TE and of W1 against \(E_0\) | 2 | absent |
| stock `blastp` of TE and of W1 against \(E_1\) | 2 | absent |
| discovery `makedb` + `blastp`, full rule, per workload | 2 | \(L(E_1)\) |
| replay `makedb` + `blastp`, full rule, 4 groups, per workload | 8 | \(L(E_1)\) |
| the same discovery and 4 replays for `C_no_deletion`, per workload | 10 | \(L(E_1)\) |
| the same discovery and 4 replays for `C_no_modified`, per workload | 10 | \(L(E_1)\) |

That is 32 `makedb` invocations and 34 `blastp` invocations. The \(\Delta Q\) search against \(E_1\) is implemented and is not in this count.

`cpus-per-task` is 8. `makedb --threads 8` uses that width. `blastp` stays at `--threads 2`. Memory is `32G`. The wall-clock request is `06:00:00`. `wall_s` is the monotonic duration of one invocation. The result records those durations. It does not divide one duration by another, and it has no speed field. The job does not request the node exclusively.

Account `biyik_1165`, partition `main`, constraint `epyc-7513`. The script sources `carc/env.sh`, which loads `python/3.11.9`, then sets `HALO_CHECKOUT` to the clone named by `HALO_S2B_TARGETED`. It exits 2 when `realpath` of that clone is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/s2b-targeted-${SLURM_JOB_ID}/`.
