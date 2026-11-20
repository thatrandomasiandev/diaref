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

## Two releases

This section reviews `carc/s2b_flip/driver.py` against the two-release rule. The section above is the one-file verification tree. Its blocking line stands. `python3 -I carc/s2b_flip/driver.py --self-check` printed `s2b_flip self-check ok` and exited 0. That run builds no FASTA and starts no DIAMOND process. No job was submitted, nothing was committed, and job 14392854 was not opened. The driver, protocol, prediction, and sbatch were not edited.

With no extra-pairs file, `build_plan` keeps the eight `VHUA_METVO` cells and builds one delete and one modify (`driver.py:662-670`). `VHUA_METVO` is \(E_0\) index 526587 (`driver.py:86-91`). The side is `before`, so the neighbor index is 526586 (`driver.py:528-531`). `CH10_WOLTR` and `ATP6_CERS5` are absent from both releases. The shared sequence is draw 0 `e_before`, the draw in which the stock line is absent.

`apply_edits` writes one release and keeps \(n\). A delete puts `syn|20261125|VHUA_METVO|before` and that sequence at index 526586 (`driver.py:798`). A modify keeps the neighbor accession and header and writes the same sequence (`driver.py:795-796`). The two edits share that index, so one call with both raises (`driver.py:782-783`). `run_measurement` applies each release to its own copy (`driver.py:1294-1300`). `run_verify` applies each edit alone (`driver.py:1220`).

`letter_halo` is the halo call (`driver.py:690-694`). It calls `fast_update.halo` (`engineering/fast_update.py:75-84`), which returns `out - keep`, so the seeds are absent from the return. `deletion_neighborhood` seeds that call with `s2b.map_site` on each \(\Delta^-\) index, at `before_e` and `after_e` (`driver.py:697-703`). `map_site` walks to the nearest preceding retained accession (`carc/s2b/driver.py:193-201`). For this deletion the site is 526586, and the preceding record stays retained. `discovery_set` uses those reference radii for \(H_E(\Delta^+)\) and adds the deletion neighborhood on `main` only (`driver.py:706-715`). `delta_q` and the replay query use `before_q` and `after_q` (`driver.py:740`, `driver.py:1091`). The replay reference uses `before_e` and `after_e` (`driver.py:1098-1100`).

The bodies of `letter_halo`, `deletion_neighborhood`, `discovery_set`, `delta_q`, and `one_cell` contain no call of `s2b.BEFORE`, `s2b.AFTER`, `s2b.window_indices`, `s2b.hq`, or `s2b.n_e1`, and they contain no record interval \((i - 16, i + 32]\). The self-check names those symbols in order to reject them (`driver.py:1552-1568`, `driver.py:1630`, `driver.py:1648`, `driver.py:1668-1670`).

`radii_from_text` accepts a sentence only when that sentence assigns all four radii once (`driver.py:229-252`). Zero such sentences, or two, yield no radii. `require_radii` raises `Invalid`, and `main` exits 2 (`driver.py:269-288`, `driver.py:1927-1931`). On `research/phase2/CONTEXT_SOURCE.md` the parser returns one sentence, the counted-maxima sentence, with integers 16, 31, 48, and 36. Measurement and verification pass that object into the halo calls.

`review_accepts` is true only when the last stripped line that starts with `rho_blocking_total:` is exactly `rho_blocking_total: 0` (`driver.py:255-266`). In `research/phase2/REVIEW_CONTEXT.md` those lines are an earlier `rho_blocking_total: 1` and a last `rho_blocking_total: 0`. The earlier 1 leaves the gate open. A later `rho_blocking_total: 1` makes `review_accepts` false, and the driver exits 2.

\(E_1^{\mathrm{del}}\) runs `main`, then `no_deletion`, which leaves out \(N_{E_1}(\Delta^-)\) (`driver.py:49-52`, `driver.py:1020-1028`). \(E_1^{\mathrm{mod}}\) runs `main`, then `no_modified`, which sets `modifications_are_retained=True` (`driver.py:1020-1021`). The full cell continues only when the ordered bytes equal the stock, \(\tau = 0\), and \(d = 0\) (`driver.py:1396-1409`). `control_outcome` returns `UNEXERCISED` when any completed workload has \(d = 0\), and that outcome replaces `prediction_holds` (`driver.py:938-946`, `driver.py:1430-1436`). `delta_q` receives the same query list twice, so \(\Delta Q\) is empty (`driver.py:1022`). Stock `blastp` passes `dbsize=None` (`driver.py:1337-1359`); `blast_argv` then omits `--dbsize` (`carc/s2b/driver.py:304-307`). The subset discovery search and each group replay pass `--dbsize` of `letter_total` of that release (`driver.py:1298`, `driver.py:1075`, `driver.py:1128`). Re-verification passes `dbsize=DBSIZE`, the literal 209017843, on the \(E_0\) search and on each one-edit search (`driver.py:33`, `driver.py:1214`, `driver.py:1234`).

`run_diamond` calls `create_tmpdir` and continues only after that path is a directory, then calls `subprocess.run` (`driver.py:302-321`). Every `makedb` and every `blastp` goes through `run_diamond`.

`pair_d` is `multiset_delta` on the lines whose `qseqid` and `sseqid` are that edit's pair (`driver.py:884-897`, `driver.py:1239`). `score_verification` drops \(d = 0\) with reason `line_unchanged` (`driver.py:913-927`). When no row is verified, the outcome is `UNCONSTRUCTIBLE` and `run_main` is false (`driver.py:928-931`). `run_verify` does not call `one_cell` or `run_measurement`. The result payload sets `registered` false (`driver.py:956-959`).

The driver may be submitted for verification only, not registration.

s2b_flip_two_blocking_total: 0

## Registration

This section reviews the measurement path in `carc/s2b_flip/driver.py`, `PROTOCOL.md`, `PREDICTION.md`, and `s2b_flip.sbatch`. The two sections above cleared the one-file verification and the two-release verification. Their blocking lines stand. `python3 -I carc/s2b_flip/driver.py --self-check` printed `s2b_flip self-check ok` and exited 0. That run builds no FASTA and starts no DIAMOND process. No job was submitted, nothing was committed, and jobs 14394740 and 14392854 were not opened. The driver, protocol, prediction, and sbatch were not edited.

Without `--verify`, `main` calls `run_measurement` (`driver.py:1954-1956`). When both releases have an edit, that function writes `registered` true and `run_main` true (`driver.py:1280-1283`). With `--verify`, `main` calls `run_verify`, and both of its result writes set `registered` false and `run_main` false (`driver.py:1186-1188`, `driver.py:1247-1248`). If either release has no edit, `run_measurement` writes `registered` false and `run_main` false and returns before `load_inputs` (`driver.py:1262-1270`). That branch does not search.

With no pairs file, `build_plan` keeps the eight `VHUA_METVO` cells and one edit in each release (`driver.py:667-675`). `VHUA_METVO` is \(E_0\) index 526587, side `before`, so the neighbor is 526586 (`driver.py:91-96`, `driver.py:533-536`). `E1_del` replaces that record with `syn|20261125|VHUA_METVO|before` and the flipping sequence (`driver.py:803`). `E1_mod` keeps the neighbor accession and header and writes that sequence (`driver.py:800-801`). The two edits are applied on separate copies (`driver.py:1299-1301`). `CH10_WOLTR` and `ATP6_CERS5` are not in either release (`driver.py:526-527`, `driver.py:667`). The sbatch appends `--pairs` only when `HALO_S2B_FLIP_PAIRS` is non-empty (`s2b_flip.sbatch:93-95`). The script does not set that variable, and this directory ships no pairs file, so the registration command adds no extra pair.

Every halo in the rule goes through `letter_halo`, which calls `fast_update.halo` (`driver.py:695-699`). `fast_update.halo` returns `out - keep` (`engineering/fast_update.py:75-84`), so the seeds are absent. `deletion_neighborhood` is that call at `before_e` and `after_e` (`driver.py:702-708`). `discovery_set` uses the same reference pair for \(H_E(\Delta^+)\) (`driver.py:717`). `delta_q` and the replay query use `before_q` and `after_q` (`driver.py:745`, `driver.py:1097`). The replay reference uses `before_e` and `after_e` (`driver.py:1104-1107`). The bodies of `letter_halo`, `deletion_neighborhood`, `discovery_set`, `delta_q`, and `one_cell` do not call `s2b.BEFORE`, `s2b.AFTER`, or the record interval \((i - 16, i + 32]\). `require_radii` reads the one Radii sentence in `research/phase2/CONTEXT_SOURCE.md`. That sentence is the counted-maxima sentence, and the self-check requires the parse `(16, 31, 48, 36)`: query `(16, 31)`, reference `(48, 36)` (`driver.py:1476-1477`). The last `rho_blocking_total:` line in `research/phase2/REVIEW_CONTEXT.md` is `rho_blocking_total: 0`.

`PREDICTION.md` still states the four committed lines: \(E_1^{\mathrm{del}}\) has `d_full = 0` and `d > 0` without \(N_{E_1}(\Delta^-)\); \(E_1^{\mathrm{mod}}\) has `d_full = 0` and `d > 0` without the modified-record rule; a control with `d = 0` is `UNEXERCISED`, not a pass. The deletion release runs `main`, then `no_deletion` (`driver.py:54-57`, `driver.py:1033`, `driver.py:718-719`). The modification release runs `main`, then `no_modified`, which sets `modifications_are_retained=True` (`driver.py:1026-1027`). `control_outcome` returns `UNEXERCISED` when any completed workload has `d = 0`, and that outcome replaces `prediction_holds` (`driver.py:943-951`, `driver.py:1436-1441`). The workloads are TE, then W1 (`carc/s2b/driver.py:43-57`). `one_cell` calls `delta_q` with the same query list twice (`driver.py:1028`). Stock `blastp` passes `dbsize=None` (`driver.py:1344-1366`); `blast_argv` then omits `--dbsize` (`carc/s2b/driver.py:304-307`). Subset discovery and each group replay pass `--dbsize` of `letter_total` of that release (`driver.py:1304`, `driver.py:1075-1081`, `driver.py:1128-1134`). `run_diamond` calls `create_tmpdir` and continues only after that path is a directory, then calls `subprocess.run` (`driver.py:314-321`). Every `makedb` and every `blastp` in this driver goes through `run_diamond`.

`s2b_flip.sbatch` appends `--verify` only when `HALO_S2B_FLIP_VERIFY=1` (`s2b_flip.sbatch:90-92`). It exits 2 when `realpath` of `HALO_S2B_FLIP` is the shared checkout, and again after `carc/env.sh` sets `HALO_CHECKOUT` to that checkout (`s2b_flip.sbatch:41-47`, `s2b_flip.sbatch:55-62`). No `#SBATCH` line passes `--exclusive`.

The driver, protocol, prediction, and sbatch say the main cells have not run. They name job 14394740 as the verification: exit 0, `edits_remain`, `registered` false, `run_main` false. They name the invocation without `--verify` as the registration (`driver.py:4-11`, `PROTOCOL.md:3`, `PROTOCOL.md:90-92`, `PREDICTION.md:5-7`, `s2b_flip.sbatch:3-6`).

The measurement may be submitted as the registration. Verification is not that submission.

s2b_flip_registration_blocking_total: 0
