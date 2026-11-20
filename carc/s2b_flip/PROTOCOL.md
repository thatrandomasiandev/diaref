# S2b flip pilot

This applies the registered S2b replay rule in `carc/s2b/PROTOCOL.md` to one edited Swiss-Prot. The edits are the reference-neighbor changes that flipped a stock line between the two `r` draws in boundary job `14387494`. It is not a new update rule. It is not O1. It is not S3. It is not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

This directory is not registered. Registration waits for a blocking review and for a verification run in which every remaining edit changes its pair's line. This directory does not submit. `carc/s2b_flip/REVIEW.md` belongs to that reviewer. This file does not create it.

`python3 -I carc/s2b_flip/driver.py --self-check` builds no FASTA and does not call DIAMOND.

## Pair

\(Q_0 = Q_1\). Both sides are the same query file. Workloads run TE, then W1. The files are the pinned files in `carc/s2b/driver.py`.

| Side | Path | md5 |
|---|---|---|
| \(E_0\) | `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz` | `bc9d398533e6df582b563c6c03093bd0` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |

\(E_0\) is Swiss-Prot 2026_03. The counted \(n\) is \(575748\). The counted \(L\) is \(209017843\). A mismatch exits 2. No `makedb` and no `blastp` has been started. \(574627\) is the 2026_01 count. This pair does not open that file.

\(E_1^{\mathrm{flip}}\) is the edit of this \(E_0\) defined below. Its \(L\) is the sum of its sequence lengths, with no separators. Discovery and replay pass `--dbsize` of that counted \(L(E_1)\). Stock does not pass `--dbsize`.

The binary is `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`, SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`. The source commit of the admission line is `6dc57174369ba131d35a21db9735a48ac01e6610`. The driver does not compile DIAMOND.

## The 16 cells

The cells are the layout cells in `/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json` whose two `r` draws disagree on whether the stock line is present. The driver carries those present-bits and the four proteins of each draw. It does not invent a later gap-test pair.

A layout cell is one `(pair, query layout, reference layout)`. The two draws disagree on 16 cells, all on three pairs:

| Pair | Workload | \(q\) | \(e\) | \(E_0\) index | Cells | Draw that removes the line | Necessary reference neighbor | Necessary query neighbor |
|---|---|---|---|---:|---:|---:|---|---|
| `CH10_WOLTR` | TE | `WP_001026276.1` | `sp\|Q5GST6\|CH10_WOLTR` | 64316 | 4 | 1 | `e_after` | `q_after` |
| `VHUA_METVO` | TE | `WP_000107384.1` | `sp\|Q00407\|VHUA_METVO` | 526587 | 8 | 0 | `e_before` | none |
| `ATP6_CERS5` | W1 | `WP_000135625.1` | `sp\|A4WNY6\|ATP6_CERS5` | 34510 | 4 | 0 | `e_after` | `q_after` |

The four CH10 cells are query layout in `{after, both}` and reference layout in `{after, both}`. The eight VHUA cells are every query layout and reference layout in `{before, both}`. The four ATP6 cells are query layout in `{after, both}` and reference layout in `{after, both}`.

A placed neighbor's sequence differs across the two draws, because the draws do not share a protein. A placed neighbor is necessary when removing that one slot makes the two draws agree. The flipping reference content is the necessary reference neighbor's sequence in the draw that removes the stock line. VHUA's eight cells have no necessary query neighbor. CH10 and ATP6 also have a necessary query neighbor. The edit is still the reference neighbor. The query protein is not written next to \(e\), and that placement is not called verified.

## Extra pairs

The driver accepts `--pairs FILE`. The file is a JSON list. Each object has `name`, `workload`, `q`, `e`, `i`, and `axis`. `axis` `query` is held for verification and is not written beside \(e\). `axis` `reference` also has `content` and either `side` or `sides`. A missing file is not read. The 16 cells are the whole plan. This pilot does not ship a gap-test file and does not invent those pairs.

`random.Random(20261125)` is constructed once. It is drawn only when a choice is not already fixed: an extra reference pair with more than one side, and, below, which of the two families occupies a neighbor slot in the measurement file. The 16 cells fix their sides. With no extra file the generator's first three draws are the measurement families.

## Edit families

Each reference configuration is one `(e, side, flipping content)`. The 16 cells collapse to three configurations, in first-seen order: CH10 `after`, VHUA `before`, ATP6 `after`.

Two families, each a separate file when verification runs:

- **Deletion.** Delete the \(E_0\) record adjacent to \(e\) on that side. Put a new record at that index. Its accession is `syn|20261125|{name}|{side}`. Its sequence is the flipping content. That record is \(e\)'s new neighbor.
- **Modification.** Keep that neighbor's accession and header. Replace one residue-run, the whole sequence, with the flipping content. The neighbor's sequence becomes the flipping content.

One record cannot be both deleted and kept. The measurement file holds one family per configuration. Which family is not fixed by the cell. The generator chooses `delete` or `modify`, one call per configuration, after any extra-pair side draws, in configuration order. With no extra file the measurement families are delete, modify, modify: CH10 is the deletion, VHUA and ATP6 are the modifications. Both families are in the file. The other family of each configuration is still built and is what verification searches.

The target record \(e\) is not edited. A neighbor index that is shared, or that is \(e\), stops the run before DIAMOND.

Identity is the registered S2b identity: (accession, SHA-256 of the sequence bytes with newline bytes removed). A modified accession is in both \(\Delta^-\) and \(\Delta^+\). A deleted accession is in \(\Delta^-\) only. The new accession is in \(\Delta^+\) only. The target accessions are retained. \(n(E_1) = 575748\). \(L(E_1)\) is counted on the edited file.

The job writes `MANIFEST.md` under the output directory before any DIAMOND process. Each cell is one row, then each family edit is one row:

```text
index	accession	kind	target	side	in_measurement
```

`index` is the \(E_0\) index of the neighbor. For a deletion, `accession` is the record that was removed. The new neighbor's accession is the `syn|20261125|...` accession above, at that same index.

## Verification

Verification is not the registered measurement. `s2b_flip.sbatch` passes `--verify` only when `HALO_S2B_FLIP_VERIFY=1`. Otherwise it does not pass that switch.

Verification searches stock \(\mathrm{Out}(Q, E_0)\) and \(\mathrm{Out}(Q, E_1)\) for that pair only. The query file is the one record \(q\). Each family edit is applied alone. Both searches pass `--dbsize 209017843`. \(E_0\) for one pair is searched once and reused. The pair body is the full output lines whose `qseqid` and `sseqid` are that pair. `d` is `multiset_delta` on those two bodies. An edit with \(d = 0\) is dropped and listed, with reason `line_unchanged`. It is not verified.

A cell whose necessary neighbor is a query neighbor, and not a reference neighbor, is not given an edit that places that query protein next to \(e\). Verification lists it as dropped, reason `query_neighbor`, and does not call it verified. The 16 cells have no such cell. The branch is there for an extra pair.

If no edit survives, the outcome is `UNCONSTRUCTIBLE` and the main cells do not run. Surviving edits are listed. Verification still does not start the main cells. The measurement file is the separate invocation without `--verify`.

## What the cell runs

The full cell is the registered rule. \(H_E\) is one `fast_update.halo` call at radii 16 and 32. \(H_Q\), the unchanged part of \(\Delta Q\), and \(N_{E_1}\) use the record interval \((i - 16, i + 32]\). \(Q_0 = Q_1\), so \(\Delta Q\) is empty and the full-discovery search of \(\Delta Q\) is not launched. The builder still passes `--dbsize` \(L(E_1)\) on that search when \(\Delta Q\) is non-empty.

\(g = 4\). Groups are `carc.shard.split.group_ranges`. One replay per group. \(\theta_{nr}\) is `THETA_NR`. `makedb` uses `--threads 8`. Every `blastp` uses the `--threads 2` inside \(\theta_{nr}\). The driver calls `carc.s2b.driver.blast_argv` and does not add a flag to that list.

Stock \(\mathrm{Out}(Q_0, E_0)\) and stock \(\mathrm{Out}(Q_1, E_1)\) are `blastp` with no `--dbsize`. Subset discovery and every group replay pass `--dbsize` of the counted \(L(E_1)\). An empty query file or an empty reference writes an empty body and does not call DIAMOND.

Before every `blastp` and every non-empty `makedb`, the single-block fence is \(0 < \mathrm{db\_letters} < 268435456\). `--dbsize` is not that letter count. `check_log` runs on every `blastp` log. A `ContractError` is an execution failure. It is not a scientific \(d\).

`create_tmpdir` creates the `--tmpdir` directory, including its parents, and returns only after the path is a directory. `subprocess.run` is after that call, for every `makedb` and every `blastp`.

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

When the full cell does not stop, each control's \(d\) is the full-output `multiset_delta`. The control outcome is `UNEXERCISED` when that \(d\) is 0 on a workload. That outcome is not a pass. The control outcome is `exercised` when every completed workload has \(d > 0\). The other control and the later workload still run.

The committed lines are the three sentences in `PREDICTION.md`.

## Directory

Account `biyik_1165`, partition `main`, constraint `epyc-7513`. The script sources `carc/env.sh`, which loads `python/3.11.9`, then sets `HALO_CHECKOUT` to the clone named by `HALO_S2B_FLIP`. It exits 2 when `realpath` of that clone is `/scratch1/jjt_373/halo-carc/checkout`. The job does not request the node exclusively.

`cpus-per-task` is 8. `makedb --threads 8` uses that width. `blastp` stays at `--threads 2`. Memory is `32G`. The wall-clock request is `06:00:00`. `wall_s` is the monotonic duration of one invocation. The result records those durations. It does not divide one duration by another, and it has no speed field.

Output is `/scratch1/jjt_373/halo-carc/exploratory/s2b-flip-${SLURM_JOB_ID}/`.

## Inventory

The count below is the upper count for the measurement invocation: \(\Delta Q\) empty, every discovery reference non-empty, every group replay non-empty, both controls reached on both workloads. A skipped empty search only shortens the run. Verification is not in this count.

| Search | How many | `--dbsize` |
|---|---:|---|
| `makedb` of \(E_0\), once | 1 | |
| `makedb` of \(E_1^{\mathrm{flip}}\), once | 1 | |
| stock `blastp` of TE and of W1 against \(E_0\) | 2 | absent |
| stock `blastp` of TE and of W1 against \(E_1\) | 2 | absent |
| discovery `makedb` + `blastp`, full rule, per workload | 2 | \(L(E_1)\) |
| replay `makedb` + `blastp`, full rule, 4 groups, per workload | 8 | \(L(E_1)\) |
| the same discovery and 4 replays for `C_no_deletion`, per workload | 10 | \(L(E_1)\) |
| the same discovery and 4 replays for `C_no_modified`, per workload | 10 | \(L(E_1)\) |

That is 32 `makedb` invocations and 34 `blastp` invocations. The \(\Delta Q\) search against \(E_1\) is implemented and is not in this count.

Verification, when `HALO_S2B_FLIP_VERIFY=1` and no extra pairs are supplied, is one `makedb` of \(E_0\), six `makedb` of a one-edit \(E_1\), three `blastp` of a single query against \(E_0\), and six `blastp` of that query against its \(E_1\). Each of those passes `--dbsize 209017843`.
