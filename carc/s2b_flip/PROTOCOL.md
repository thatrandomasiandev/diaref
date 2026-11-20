# S2b flip releases

Job 14394740 is the verification. It completed with exit 0. The outcome is `edits_remain`. That payload says `registered` false and `run_main` false. Both edits have pair \(d = 1\). \(E_1^{\mathrm{del}}\) deletes the preceding neighbor of `VHUA_METVO`. \(E_1^{\mathrm{mod}}\) keeps that accession and writes the flipping content. This directory does not open that job's result and does not amend it. Job 14392854 is the earlier verification. It is not amended here. The gap test did not exercise the gap. Neither release adds `CH10_WOLTR`, `ATP6_CERS5`, or a pair from that test.

The two VHUA edits share one slot, so they are two releases, not one file.

- \(E_1^{\mathrm{del}}\) deletes that preceding neighbor.
- \(E_1^{\mathrm{mod}}\) keeps the accession and writes the flipping content.

One edit per release when no extra file is passed. The measurement is the registration. It is the invocation without `--verify`. That payload says `registered` true and `run_main` true. The main cells have not run. This is not the registered S2b neighborhood. It is not O1. It is not S3. It is not a speed claim. O1, O8, and the global-dependency part of O6 stay open. This directory does not submit. `carc/s2b_flip/REVIEW.md` is the earlier one-file review. It is not a review of these two releases. This file does not create a new review.

`python3 -I carc/s2b_flip/driver.py --self-check` builds no FASTA and does not call DIAMOND.

## Pair

\(Q_0 = Q_1\). Both sides are the same query file. Workloads run TE, then W1. The files are the pinned files in `carc/s2b/driver.py`.

| Side | Path | md5 |
|---|---|---|
| \(E_0\) | `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz` | `bc9d398533e6df582b563c6c03093bd0` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |

\(E_0\) is Swiss-Prot 2026_03. The counted \(n\) is \(575748\). The counted \(L\) is \(209017843\). A mismatch exits 2. Job 14394740 has run its verification searches. The main cells have not run. \(574627\) is the 2026_01 count. This pair does not open that file.

Each release is an edit of this \(E_0\). Its \(L\) is the sum of its sequence lengths, with no separators. Discovery and replay pass `--dbsize` of that counted \(L\). Stock does not pass `--dbsize`.

The binary is `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`, SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`. The source commit of the admission line is `6dc57174369ba131d35a21db9735a48ac01e6610`. The driver does not compile DIAMOND.

## Radii

The driver reads the four integers from the Radii sentence in `research/phase2/CONTEXT_SOURCE.md`, the one sentence that names `rho_before_Q`, `rho_after_Q`, `rho_before_E`, and `rho_after_E`. A missing sentence, or two such sentences, exits 2. Those integers are not stored as a second source.

The review gate is the last line in `research/phase2/REVIEW_CONTEXT.md` that starts with `rho_blocking_total:`. That line must be `rho_blocking_total: 0`. An earlier line does not close the gate. Another section's `blocking_total` is not this line. A missing line, or a last line that is not zero, exits 2 before any FASTA is opened.

Every halo in this rule is one `fast_update.halo` call. Reference halos use \(\rho_{\mathrm{before},E}\) before and \(\rho_{\mathrm{after},E}\) after. Query halos use \(\rho_{\mathrm{before},Q}\) before and \(\rho_{\mathrm{after},Q}\) after. The deletion neighborhood is one of those reference calls. The driver does not call `s2b.BEFORE` or `s2b.AFTER`. It does not use the record interval \((i - 16, i + 32]\).

On the current sentence those four integers are 16, 31, 48, and 36. The call uses the parsed sentence. A later sentence that still names all four is what the call uses.

## The VHUA releases

The boundary cells are the layout cells in `/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json`. The driver uses them to name the VHUA neighbor and the flipping sequence. It does not put `CH10_WOLTR` or `ATP6_CERS5` in either release.

`VHUA_METVO` is TE query `WP_000107384.1`, subject `sp|Q00407|VHUA_METVO`, \(E_0\) index \(526587\). The necessary reference neighbor is the preceding record, index \(526586\). The flipping content is that neighbor's sequence in the draw that removes the stock line, draw 0. There is no necessary query neighbor. The target record is not edited.

\(E_1^{\mathrm{del}}\) removes the preceding neighbor's accession and writes one record at that index. Its accession is `syn|20261125|VHUA_METVO|before`. Its sequence is the flipping content. \(n\) stays \(575748\).

\(E_1^{\mathrm{mod}}\) keeps that neighbor's accession and header. It replaces the sequence with the flipping content. \(n\) stays \(575748\).

The two edits are not applied to one file. A second edit on the same index inside one release stops the run before DIAMOND.

Identity is the registered S2b identity: (accession, SHA-256 of the sequence bytes with newline bytes removed). A modified accession is in both \(\Delta^-\) and \(\Delta^+\). A deleted accession is in \(\Delta^-\) only. The new accession is in \(\Delta^+\) only. The target accession is retained.

## Extra pairs

The driver accepts `--pairs FILE`. The file is a JSON list. Each object has `name`, `workload`, `q`, `e`, `i`, and `axis`. `axis` `query` is held for verification and is not written beside \(e\). `axis` `reference` also has `content`, `kind`, and either `side` or `sides`. `kind` is `delete` or `modify`. That edit is added to the release of its kind. A reference object with no kind is refused. The driver does not invent the other kind.

`random.Random(20261125)` is constructed once. It is drawn only when an extra reference pair has more than one side. The VHUA releases do not draw it. A missing file is not read. No file means VHUA only. This pilot does not ship a gap-test file.

## What each release runs

\(H_E\) is `fast_update.halo` at the reference radii. \(H_Q\) and the unchanged part of \(\Delta Q\) are `fast_update.halo` at the query radii. \(N_{E_1}(\Delta^-)\) is `fast_update.halo` at the reference radii, seeded by the nearest preceding retained index of each deletion site. The return excludes those seeds. \(Q_0 = Q_1\), so \(\Delta Q\) is empty and the full-discovery search of \(\Delta Q\) is not launched. The builder still passes `--dbsize` of the counted \(L\) on that search when \(\Delta Q\) is non-empty.

Discovery for the full cell is \(\Delta^+ \cup H_E(\Delta^+) \cup N_{E_1}(\Delta^-)\).

\(g = 4\). Groups are `carc.shard.split.group_ranges`. One replay per group. The replay query is \(G \cup H_Q(G)\). The replay reference is \(U_G \cup H_E(U_G)\). \(\theta_{nr}\) is `THETA_NR`. `makedb` uses `--threads 8`. Every `blastp` uses the `--threads 2` inside \(\theta_{nr}\). The driver calls `carc.s2b.driver.blast_argv` and does not add a flag to that list.

Stock searches are `blastp` with no `--dbsize`. Subset discovery and every group replay pass `--dbsize` of the counted \(L\) of that release. An empty query file or an empty reference writes an empty body and does not call DIAMOND.

Before every `blastp` and every non-empty `makedb`, the single-block fence is \(0 < \mathrm{db\_letters} < 268435456\). `--dbsize` is not that letter count. `check_log` runs on every `blastp` log. A `ContractError` is an execution failure. It is not a scientific \(d\).

`create_tmpdir` creates the `--tmpdir` directory, including its parents, and returns only after the path is a directory. `subprocess.run` is after that call, for every `makedb` and every `blastp`.

The candidate is the concatenation, in group order, of \(\rho_G\) applied to that group's replay. No line from \(\mathrm{Out}(Q_0, E_0)\) is written into it. \(\tau\) is computed on the kept rows. `compare.ordered_equal` is the byte test against the stock file. `compare.multiset_delta` supplies \(d\) on the full lines.

The driver reports \(|\Delta^-|\), \(|\Delta^+|\), the modified-accession count, and, for each workload's full cell, \(\sum_q |U_q|\) and \(|E_1|\) as two integers.

Inside a release the workloads run TE, then W1. \(E_1^{\mathrm{del}}\) runs before \(E_1^{\mathrm{mod}}\). Stock \(\mathrm{Out}(Q, E_0)\) is searched once per workload and reused.

## Controls

The deletion release runs the full rule, then the same rule with \(N_{E_1}(\Delta^-)\) omitted. The modification release runs the full rule, then the same rule with each modified accession treated as retained, so that accession is in neither \(\Delta^-\) nor \(\Delta^+\). The other control is not scored on that release.

The full cell's two stopping conditions still hold: ordered bytes equal the stock, and \(\tau = 0\). A byte difference, including a reorder whose multiset \(d\) is 0, has outcome `unexplained`. \(\tau > 0\) with equal bytes has outcome `tau`. Later cells do not start. The driver does not edit the command and does not rerun the cell.

When the full cell does not stop, the control's \(d\) is the full-output `multiset_delta`. The control outcome is `UNEXERCISED` when that \(d\) is 0 on a completed workload. That outcome is not a pass. The control outcome is `exercised` when every completed workload has \(d > 0\). The later release still runs.

The committed lines are the sentences in `PREDICTION.md`.

## Verification

Job 14394740 is the verification. It is done. Verification is not the registration. The measurement is the registration. The main cells have not run. The verification payload says `registered` false and `run_main` false. The measurement payload says `registered` true and `run_main` true. A release with no edit is not that payload: it says `registered` false and `run_main` false and does not search. `s2b_flip.sbatch` passes `--verify` only when `HALO_S2B_FLIP_VERIFY=1`. Otherwise it does not pass that switch.

Re-verification searches \(q\) alone against \(E_0\) and against that one-edit release. Both searches pass `--dbsize 209017843`. Each edit is applied alone. \(E_0\) for one query is searched once and reused. An edit that does not change the pair line is dropped, reason `line_unchanged`. The pair body is the full output lines whose `qseqid` and `sseqid` are that pair. That drop decision is `multiset_delta` on those two bodies. It is not the cell \(d\).

A query-axis extra is stored with reason `query_neighbor` and is not called verified. If no edit survives, the outcome is `UNCONSTRUCTIBLE` and the main cells do not run. Surviving edits are listed. Verification does not start the main cells. The invocation without `--verify` is the registration. The main cells have not run.

## Manifest

The job writes `MANIFEST.md` under the output directory before any DIAMOND process. Each release edit is one row:

```text
index	accession	kind	target	side	release
```

`index` is the \(E_0\) index of the neighbor. For a deletion, `accession` is the record that was removed. The new neighbor's accession is `syn|20261125|{name}|{side}` at that same index. `release` is `E1_del` or `E1_mod`.

## Directory

Account `biyik_1165`, partition `main`, constraint `epyc-7513`. The script sources `carc/env.sh`, which loads `python/3.11.9`, then sets `HALO_CHECKOUT` to the clone named by `HALO_S2B_FLIP`. It exits 2 when `realpath` of that clone is `/scratch1/jjt_373/halo-carc/checkout`. The job does not request the node exclusively. The script does not start S3.

`cpus-per-task` is 8. `makedb --threads 8` uses that width. `blastp` stays at `--threads 2`. Memory is `32G`. The wall-clock request is `06:00:00`. `wall_s` is the monotonic duration of one invocation. The result records those durations. It does not divide one duration by another, and it has no speed field.

Output is `/scratch1/jjt_373/halo-carc/exploratory/s2b-flip-${SLURM_JOB_ID}/`.

## Inventory

The count below is the upper count for the measurement invocation: \(\Delta Q\) empty, every discovery reference non-empty, every group replay non-empty, both releases reach their control on both workloads. A skipped empty search only shortens the run. Verification is not in this count. Stock \(\mathrm{Out}(Q, E_0)\) is once per workload.

| Search | How many | `--dbsize` |
|---|---:|---|
| `makedb` of \(E_0\), once | 1 | |
| `makedb` of \(E_1^{\mathrm{del}}\), once | 1 | |
| `makedb` of \(E_1^{\mathrm{mod}}\), once | 1 | |
| stock `blastp` of TE and of W1 against \(E_0\) | 2 | absent |
| stock `blastp` of TE and of W1 against \(E_1^{\mathrm{del}}\) | 2 | absent |
| stock `blastp` of TE and of W1 against \(E_1^{\mathrm{mod}}\) | 2 | absent |
| discovery `makedb` + `blastp`, full rule, both releases, both workloads | 8 | \(L\) of that release |
| replay `makedb` + `blastp`, full rule, 4 groups, both releases, both workloads | 32 | \(L\) of that release |
| the same discovery and 4 replays for the deletion control, both workloads | 20 | \(L(E_1^{\mathrm{del}})\) |
| the same discovery and 4 replays for the modification control, both workloads | 20 | \(L(E_1^{\mathrm{mod}})\) |

That is 43 `makedb` invocations and 46 `blastp` invocations. The \(\Delta Q\) search against a release is implemented and is not in this count.

Verification, when `HALO_S2B_FLIP_VERIFY=1` and no extra pairs are supplied, is one `makedb` of \(E_0\), two `makedb` of a one-edit release, one `blastp` of `q` against \(E_0\), and two `blastp` of that query against its one-edit release. Each of those passes `--dbsize 209017843`.
