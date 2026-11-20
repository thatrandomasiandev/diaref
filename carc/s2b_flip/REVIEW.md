# S2b flip blocking review (R1)

Reviewed `carc/s2b_flip/driver.py`, `PROTOCOL.md`, `PREDICTION.md`, and `s2b_flip.sbatch` against the registered cell in `carc/s2b/driver.py`. Compared `GRIDS` and `PROTEINS` with `/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json` (544510 bytes, outcome `H_win`, `draws_disagree` true, 352 factorial cells). `python3 -I carc/s2b_flip/driver.py --self-check` printed `s2b_flip self-check ok` and exited 0. That run builds no FASTA and does not search a pair. The protein and present-bit comparison below is the result file. No job was submitted, nothing was committed, and job 14380067 was not opened. The driver, protocol, prediction, sbatch, and registered trees were not edited.

## One kind per slot

`build_plan` draws one family per reference configuration (`driver.py:532`). `apply_edits` refuses a second edit on the same neighbor index (`driver.py:570-571`). A modification keeps that neighbor's accession and header and replaces the sequence (`driver.py:583-584`). A deletion writes `syn|20261125|{name}|{side}` at that index (`driver.py:586`). The two families of one configuration are separate one-edit files in `run_verify`. They are not applied to one `E1`.

With no extra file, `random.Random(20261125)` is drawn three times, after the configurations exist and before any other draw. Those draws are `delete`, `modify`, `modify`. The configurations are first-seen order: CH10 `after`, VHUA `before`, ATP6 `after`. The measurement release is therefore:

| Pair | Kind | `E0` index of `e` | Neighbor index |
|---|---|---:|---:|
| `CH10_WOLTR` | delete | 64316 | 64317 |
| `VHUA_METVO` | modify | 526587 | 526586 |
| `ATP6_CERS5` | modify | 34510 | 34511 |

The three indices are distinct, and none is `e`. The release contains a deletion and two modifications, so `C_no_deletion` has an `N_E1(Δ-)` term to omit and `C_no_modified` has modified accessions to retain. Both kinds are not required on one index.

## Query neighbors and verification

From the result grids, every CH10 cell and every ATP6 cell has necessary query neighbor `after` and necessary reference neighbor `after`. Every VHUA cell has necessary reference neighbor `before` and no necessary query neighbor. The edit content is the reference slot in the draw that removes the stock line (`driver.py:367-368`): CH10 draw 1 `e_after`, VHUA draw 0 `e_before`, ATP6 draw 0 `e_after`. Each of those sequences is the reference protein in the result, and none equals a `q_before` or `q_after` from that result. `run_measurement` raises if a measurement sequence is one of those query proteins (`driver.py:1047-1049`). The record at `e` is left unchanged (`driver.py:1043-1044`).

The self-check asserts that layout structure and rejects a query sequence in the edit. It does not set `verified` on `CH10_WOLTR` or `ATP6_CERS5`. Its only `score_verification` calls use synthetic edits. The query-neighbor row in that test is stored with `verified` false.

Verification is `run_verify`. For each family edit it writes the one workload record `q`, searches that file against `E0` and against the one-edit `E1`, and scores `multiset_delta` on the lines whose `qseqid` and `sseqid` are that pair (`driver.py:964-1001`). `score_verification` keeps a row when that `d` is positive and drops it with reason `line_unchanged` when `d` is 0 (`driver.py:679-688`). A query-only cell is stored with reason `query_neighbor` and `verified` false (`driver.py:667-675`). The 16 cells all have a reference neighbor, so they are configurations; the query-only branch is the extra-pair path. When no row survives, the outcome is `UNCONSTRUCTIBLE` (`driver.py:691`). `run_main` is false on every verification result (`driver.py:692`, `driver.py:1004`). `run_verify` does not call `one_cell` or `run_measurement`.

## The 16 cells

Layout order in the result and in the driver is `only`, `after`, `before`, `both`, query outer and reference inner. The factorial present bits for the three pairs are the driver's grids:

| Pair | Draw 0 | Draw 1 |
|---|---|---|
| `CH10_WOLTR` | `PAPAPPPPPAPAPPPP` | `PAPAPAPAPAPAPAPA` |
| `VHUA_METVO` | `AAAAAAAAAAAAAAAA` | `AAPPAAPPAAPPAAPP` |
| `ATP6_CERS5` | `PPPPAAAAPPPPAAAA` | `PPPPAPAPPPPPAPAP` |

The truth tables in the same file agree with those strings on every corner. The 16 corners where the two draws differ are four `CH10_WOLTR` (`after`/`both` by `after`/`both`, present then absent), eight `VHUA_METVO` (every query layout by `before`/`both`, absent then present), and four `ATP6_CERS5` (`after`/`both` by `after`/`both`, absent then present). Accessions, workloads, and `E0` indices in `PAIRS` are the factorial rows: TE `WP_001026276.1` / `sp|Q5GST6|CH10_WOLTR` at 64316, TE `WP_000107384.1` / `sp|Q00407|VHUA_METVO` at 526587, and W1 `WP_000135625.1` / `sp|A4WNY6|ATP6_CERS5` at 34510.

All 24 sequences in `PROTEINS` match the result `proteins` object for those three pair ids and both draws. No sequence in the driver is absent from that object.

## Registered rule, batch, and open items

`one_cell` calls `s2b.Partition`, `s2b.delta_q`, `s2b.discovery_indices`, `s2b.build_u`, `s2b.group_ranges`, `s2b.hq`, `s2b.candidate_bytes`, `s2b.blast_argv`, and `s2b.compare.multiset_delta` / `ordered_equal`. `H_E` is one `fast_update.halo` call at `s2b.BEFORE` and `s2b.AFTER`, 16 and 32. Discovery for `main` is `Δ+ ∪ H_E(Δ+) ∪ N_E1(Δ-)`. `C_no_deletion` is `discovery_indices(..., "no_deletion")`, which leaves out `N_E1`. `C_no_modified` is the same cell with `modifications_are_retained=True` (`driver.py:782-788`). Replay is `G ∪ H_Q(G)` against `U_G ∪ H_E(U_G)` at `g = 4`. The candidate is `candidate_bytes` of the replay bodies. `Q0 = Q1`: both stock searches use one query path, and `delta_q` receives that parsed list twice (`driver.py:783`, `driver.py:1091-1111`).

The local shell adds one `--tmpdir` on `makedb`. Registered `s2b.makedb` does not pass `--tmpdir`. `run_diamond` calls `create_tmpdir` and returns only after that path is a directory, then calls `subprocess.run` (`driver.py:199-202`). `makedb` and `blastp` go through `run_diamond`. `--threads 8` on `makedb` and `--threads 2` inside `θ_nr` are the registered values. Discovery and replay pass `--dbsize` of counted `L(E1)`. Stock passes no `--dbsize`.

`control_outcome` returns `UNEXERCISED` when any completed workload has `d = 0`, and `exercised` when every completed workload has `d > 0` (`driver.py:700-708`). `UNEXERCISED` replaces `prediction_holds` (`driver.py:1183-1186`). `PREDICTION.md` states the full rule gives `d = 0`, the control that omits `N_E1(delta-minus)` gives `d > 0`, the control that treats modified accessions as retained gives `d > 0`, and a control with `d = 0` is `UNEXERCISED`. The full cell still stops on ordered byte inequality and on `tau > 0`. The driver does not rewrite the argv or call the cell again.

`s2b_flip.sbatch` `realpath`s `HALO_S2B_FLIP` and exits 2 when that path is `/scratch1/jjt_373/halo-carc/checkout` (`s2b_flip.sbatch:39-45`). After `carc/env.sh` sets `HALO_CHECKOUT` to the shared checkout, the script exits 2 on the same comparison and then sets `HALO_CHECKOUT` to the clone (`s2b_flip.sbatch:53-61`). No `#SBATCH` directive contains `exclusive`. `--verify` is appended only when `HALO_S2B_FLIP_VERIFY=1` (`s2b_flip.sbatch:84-86`). The directory ships no pairs file. With `--pairs` omitted, the plan is the 16 cells.

The result payload sets `o1`, `o8`, and `o6_global` to `open`, `speed_claim` to false, and `registered` to false (`driver.py:718-733`). `write_result` rejects a top-level key containing `speed` (`driver.py:712-713`). Durations are `wall_s` fields. The pilot text does not cite job 14387477.

The verification job may be submitted. Registration still waits for that job.

s2b_flip_blocking_total: 0
