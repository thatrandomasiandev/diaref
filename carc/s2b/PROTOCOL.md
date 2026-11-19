# S2b development pilot

This is the development pair for the equality in `research/phase2/S2B_DESIGN.md`. Development EXACT is ordered byte equality with the stock \(\mathrm{Out}(Q_1, E_1)\). It is not O1. It is not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

The coordinator submits `carc/s2b/s2b.sbatch` only after a reviewer reports blocking count 0. This directory does not submit. `carc/s2b/REVIEW.md` belongs to that reviewer. This registration does not create it.

`python3 -I carc/s2b/driver.py --self-check` builds no FASTA and does not call DIAMOND. It checks the identity partition, the record window, both controls, and `PREDICTION.md`.

## Pair

\(Q_0 = Q_1\). Both sides are the same query file.

| Side | Path | md5 | Expected count |
|---|---|---|---|
| \(E_0\) | `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_01.fasta.gz` | `5245b19456d9a063b13c46602269bc5f` | \(n = 574627\) |
| \(E_1\) | `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz` | `bc9d398533e6df582b563c6c03093bd0` | \(n = 575748\), \(L = 209017843\) |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` | |
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` | |

\(574627\) is the 2026_01 record count. It is not the 2026_03 count.

The driver hashes the file bytes and compares the md5 before any search. It then parses with `read_fasta_fast` and counts. \(n\) is the number of records. \(L\) is the sum of those sequence lengths, with no separators. The counted \(n\) of \(E_0\) is compared with \(574627\). The counted \(n\) and \(L\) of \(E_1\) are compared with \(575748\) and \(209017843\). A comment in a release note is not \(L\). A mismatch exits 2. No `makedb` and no `blastp` has been started. Query files are checked by md5. A query file with no records exits 2. An accession repeated inside one file exits 2.

The binary is `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`, SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`. The source commit of the admission line is `6dc57174369ba131d35a21db9735a48ac01e6610`. The driver does not compile DIAMOND.

## What the cell runs

Identity, \(\Delta^-\), \(\Delta^+\), \(N_{E_1}\), \(H_E\), \(H_Q\), and \(\Delta Q\) are the design. \(H_E\) is one `fast_update.halo` call at radii 16 and 32. \(H_Q\), \(\Delta Q\)'s unchanged queries, and \(N_{E_1}\) use the record interval \((i - 16, i + 32]\).

\(g = 4\). Groups are `carc.shard.split.group_ranges`. The design does not quantify over \(g\). This cell runs this one registered value. One replay per group.

\(\theta_{nr}\) is `THETA_NR`. `makedb` uses `--threads 8`. Every `blastp` uses the `--threads 2` inside \(\theta_{nr}\).

\(\mathrm{Out}(Q_0, E_0)\) and \(\mathrm{Out}(Q_1, E_1)\) are `blastp` with no `--dbsize`. Because \(Q_0 = Q_1\), \(\Delta Q\) is empty on this pair, and the full-discovery search of \(\Delta Q\) against \(E_1\) is not launched. The argv builder still passes `--dbsize` \(L(E_1)\) on that search when \(\Delta Q\) is non-empty. The integer passed is the counted \(L(E_1)\).

Subset discovery for \(q \in Q_1 \setminus \Delta Q\) is one `blastp` of that query file against \(\Delta^+ \cup H_E(\Delta^+) \cup N_{E_1}(\Delta^-)\), with `--dbsize` \(L(E_1)\). Each group is one `blastp` of \(G \cup H_Q(G)\) against \(U_G \cup H_E(U_G)\), with the same flag. An empty query file or an empty reference writes an empty body and does not call DIAMOND.

Before every `blastp` and every non-empty `makedb`, `check_preconditions` requires the database letter count of the FASTA being indexed to satisfy \(0 < \mathrm{db\_letters} < 268435456\), and the query letter count to lie strictly below \(2000000000\). `--dbsize` is not that letter count. `check_log` runs on every `blastp` log. A `ContractError` is an execution failure. It is not a scientific \(d\).

The candidate is the concatenation, in group order, of \(\rho_G\) applied to that group's replay. Each kept line ends in `\n`. No line from \(\mathrm{Out}(Q_0, E_0)\) is written into it. \(\tau\) is computed on the kept rows. `compare.ordered_equal` is the byte test against the stock file. `compare.multiset_delta` supplies \(d\).

The driver reports \(|\Delta^-|\), \(|\Delta^+|\), the modified-accession count, and, for each workload's main cell, \(\sum_q |U_q|\) and \(|E_1|\) as two integers.

## Order and stop

Workloads run TE, then W1. Inside a workload the main cell runs, then `C_no_deletion`, then `C_no_modified`.

The main cell has two passing conditions: ordered bytes equal the stock, and \(\tau = 0\). Both hold, or the job stops.

No mechanism is named that explains a row the main cell prints differently from the stock. A byte difference has outcome `unexplained`. There is no residual class. Later cells do not start. The process writes `result.json` and exits 0. The outcome is the finding.

\(\tau > 0\) with equal bytes has outcome `tau`. That is KILL_S2b from the design. It is not an explanation of a differing row. Later cells do not start.

`C_no_deletion` is the same rule with \(N_{E_1}(\Delta^-)\) left out of the discovery reference. `C_no_modified` treats a modified accession as retained, so that accession is in neither \(\Delta^-\) nor \(\Delta^+\). The committed signs are the two lines in `PREDICTION.md`. The driver reads that file before any search and exits 2 if either control lacks a `d>0 = yes` or `d>0 = no` line. A control whose \(d\) disagrees with its line is a finding. The other control and the later workload still run. A control does not soften the main cell.

## Inventory

The count below is the upper count for this pair: \(\Delta Q\) empty, every discovery reference non-empty, every group replay non-empty, both controls reached on both workloads. A skipped empty search only shortens the run.

| Search | How many | `--dbsize` |
|---|---:|---|
| `makedb` of \(E_0\), once | 1 | |
| `makedb` of \(E_1\), once | 1 | |
| stock `blastp` of TE and of W1 against \(E_0\) | 2 | absent |
| stock `blastp` of TE and of W1 against \(E_1\) | 2 | absent |
| discovery `makedb` + `blastp`, main, per workload | 2 | \(L(E_1)\) |
| replay `makedb` + `blastp`, main, 4 groups, per workload | 8 | \(L(E_1)\) |
| the same discovery and 4 replays for `C_no_deletion`, per workload | 10 | \(L(E_1)\) |
| the same discovery and 4 replays for `C_no_modified`, per workload | 10 | \(L(E_1)\) |

That is 32 `makedb` invocations and 34 `blastp` invocations. The \(\Delta Q\) search against \(E_1\) is implemented and is not in this count.

One stock search of these workloads against Swiss-Prot was about two minutes in the multiprocessing protocol. Four stock searches are the full-database part of this inventory. The other thirty `blastp` invocations search a subset. The wall-clock request is `06:00:00`. That bound covers the inventory once on a shared node, including subset databases that are a large fraction of \(E_1\). `wall_s` is the monotonic duration of one invocation. The result records those durations. It does not divide one duration by another, and it has no speed field.

`cpus-per-task` is 8. `makedb --threads 8` uses that width. `blastp` stays at `--threads 2`. Memory is `32G`. The shard grid requested 16G for one search of this database. 32G is that search plus the two parsed releases in the same process. The node has 256G. The job does not request the node exclusively.

Account `biyik_1165`, partition `main`, constraint `epyc-7513`. The script sources `carc/env.sh`, which loads `python/3.11.9`, then sets `HALO_CHECKOUT` to the clone named by `HALO_S2B`. It exits 2 when `realpath` of that clone is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/s2b-${SLURM_JOB_ID}/`.
