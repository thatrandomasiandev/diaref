# S2b blocking review (R1)

Reviewed `research/phase2/S2B_DESIGN.md`, `carc/s2b/PROTOCOL.md`, `carc/s2b/PREDICTION.md`, `carc/s2b/driver.py`, and `carc/s2b/s2b.sbatch`. `python3 -I carc/s2b/driver.py --self-check` exited 0. No DIAMOND run, no job submission, no ssh.

`pilots/pilot1_halo/inputs/diamond-src` is a clean checkout of `6dc57174369ba131d35a21db9735a48ac01e6610` (`v2.2.5`). That is the commit the design, the protocol, and `SOURCE_COMMIT` name. The lines below are from that tree.

## Admission

Re-opened sentence, `src/stats/score_matrix.cpp:239-240`:

`if (config.min_bit_score != 0) return bitscore(score) >= config.min_bit_score;`

`bitscore` at `score_matrix.cpp:254-257` is `(lambda() * round(raw_score / scale_) - ln_k()) / LN_2`. `ln_k_` is `log(K)` from the matrix evaluer (`score_matrix.cpp:71`). `bitscore_norm` at `score_matrix.h:149-151` is a different function: `-log(evalue / 1e9 / query_len) / log(2)`.

On `THETA_NR` (`--min-score 40`, `-k 0`, `--no-ranking`, no `--iterate`, no `--anchored-swipe`) the steps that decide whether a target is kept do not read `L` or `--dbsize`.

- The command leaves sensitivity at `Sensitivity::DEFAULT`. `search/setup.cpp:560-562` then sets `ungapped_evalue` to 10000 and `gapped_filter_evalue` to 0. The ungapped raw cutoff is `rawscore(bitscore_norm(...))` (`align/extend.cpp:77-79`), and the cutoff table is built the same way (`util/scores/cutoff_table.h:36`). The gapped filter is not entered (`align/extend.cpp:238`).
- `--no-ranking` makes `ranking_chunk_size` return the whole target list (`align/extend.cpp:116-118`). The loop that extends that list while `score_matrix.evalue(...) <= max_evalue` sits inside `min_bit_score == 0` (`align/extend.cpp:276-280`), so `--min-score 40` does not take it.
- The first swipe and the second swipe both call `BandedSwipe::swipe`. A hit is emitted only when `score > 0` and `report_cutoff` holds (`dp/swipe/banded_swipe.h:341-342`). With `min_bit_score != 0` that predicate is the bit-score test. The `evalue` argument is computed and then ignored. A target with no emitted HSP keeps `filter_evalue == DBL_MAX` and is dropped (`align/gapped_score.cpp:238-239`); that test records whether an HSP was stored.
- `ScoreMatrix::evalue` (`score_matrix.cpp:218-223`) does read `db_letters_`. `run/double_indexed.cpp:926` sets that field from `--dbsize` when `config.db_size != 0`, otherwise from the database's own letter count. The tabular `evalue` column and `filter_evalue` use that value. They are the printed field and the sort key. They are not the admission predicate on this command.
- Automatic algorithm selection reads `cfg.db->letters()` (`double_indexed.cpp:878` and `:286`), which is the letter count of the database being searched, and does not read `--dbsize`. That choice is not the hit gate. `check_preconditions` refuses `db_letters >= 268435456` before `blastp`.

No admission step on this command reads `L` or `--dbsize`. The design adds no length-flip set. That absence is the claim, and it matches the source.

## Criteria

Identity in the driver is `(accession, SHA-256 of the sequence bytes with newline bytes removed)`. The accession is `read_fasta_fast`'s first field, the header's first whitespace token. The hash is SHA-256 of the UTF-8 of that parser's `rest.replace("\n", "")`. A modified accession, same token and two hashes, is placed in both `delta_minus` and `delta_plus` on the main partition. `C_no_modified` is the registered control that then treats those accessions as retained.

`N_E1` maps each deletion site to the nearest preceding retained accession, or to 0, and takes the record interval `(mapped - 16, mapped + 32]`. `window_indices` implements that interval. `n_e1` does not call `fast_update.halo`.

`H_E` is one `fast_update.halo` call at radii 16 and 32. That function walks `len(sequence) + 1` and returns the walked indices minus the seeds. Discovery unions `Delta+` with that return. Replay unions `U_G` with `fast_update.halo` on the `E_1` indices of `U_G`. `H_Q` is `window_indices` minus the seeds, the same record interval. The query side of a replay calls `hq`. It does not call `fast_update.halo`.

`delta_q` returns added queries, modified queries, and unchanged queries whose `Q_1` indices lie in `(i - 16, i + 32]` of any changed query index. On this pair `Q_0 = Q_1`, so the set is empty and the full-discovery search is not launched. The builder still passes `--dbsize` of the counted `L(E_1)` when the set is non-empty.

Subset discovery, the `DeltaQ` search, and every group replay call `blast_argv` with `dbsize=l1`. `l1` is the parsed letter total, and `prepare_inputs` requires it to equal `209017843` before `makedb`. Stock `blastp` of `(Q_0, E_0)` and of `(Q_1, E_1)` passes `dbsize=None`, and `blast_argv` raises if that argv contains `--dbsize`. `candidate_bytes` takes replay bodies only. `build_u` uses subject ids from `Out(Q_0, E_0)`, intersected with `E_1` ids, for queries outside `DeltaQ`.

`KILL_S2b` on the main cell is `compare.ordered_equal`, which is raw byte equality of the candidate and the stock, including each kept line's trailing newline. A difference sets `outcome` to `unexplained` and returns before the controls. `tau > 0` with equal bytes sets `outcome` to `tau` and returns the same way. No branch drops a pair because it lies in `H_Q`, `H_E`, or `N_E1`.

`PREDICTION.md` commits `C_no_deletion: d>0 = no` and `C_no_modified: d>0 = yes`, and names the falsifier of each: a neighbor-created hit, and a modified count of zero or a stock whose every modified subject was already an old target. Both say that failure is a finding. `require_prediction` reads those lines before any search and exits 2 if either sign is missing. A sign mismatch sets `prediction_holds` false and `outcome` to `finding`. The driver does not edit the command and does not rerun the cell. The other control and the later workload still run.

`prepare_inputs` compares the parsed `2026_01` count with `574627`, the parsed `2026_03` count with `575748`, and the parsed `2026_03` letter total with `209017843`. A mismatch raises `Invalid` before `ensure_database`. `574627` is `E0_N` only. `E1_N` is `575748`.

`s2b.sbatch` `realpath`s `HALO_S2B` and exits 2 when that path is `/scratch1/jjt_373/halo-carc/checkout` or the `realpath` of the shared checkout. After `carc/env.sh` sets `HALO_CHECKOUT` to `$HALO_ROOT/checkout`, the script exits 2 if the code path equals that value or its `realpath`, then assigns `HALO_CHECKOUT` to the isolated clone. `driver.run` refuses the same realpath.

The result records `wall_s` per invocation. No field divides one duration by another. The self-check rejects a key containing `speed`. The design, the protocol, the sbatch comment, and the result flag `development_exact_is_o1` describe this cell as development EXACT with O1 open.

blocking_total: 0

## Coordinator acceptance

The blocking count is accepted. Job `14380067` is still pending, so this pilot is not submitted with this review.

## Directory fix after job 14384614

Job `14384614` failed because DIAMOND was passed `--tmpdir stock_e0_tmp` and that directory did not exist. `git diff -- carc/s2b/driver.py` against HEAD is two insertions in `run_diamond`, immediately before `subprocess.run`:

```python
if "--tmpdir" in argv:
    Path(argv[argv.index("--tmpdir") + 1]).mkdir(parents=True, exist_ok=True)
```

`git diff --stat` is `carc/s2b/driver.py | 2 ++`. Diffs of `PROTOCOL.md`, `PREDICTION.md`, `s2b.sbatch`, and `research/phase2/S2B_DESIGN.md` are empty. `python3 -I carc/s2b/driver.py --self-check` exited 0 (`s2b self-check ok`).

The insertion creates the directory named by the existing `--tmpdir` value. It does not assign to `argv`. `search` still builds that list with `blast_argv` and passes it through (`driver.py:426-427`). Stock `(Q_0, E_0)` still uses `out / name / "stock_e0_tmp"` and `dbsize=None` (`807-813`). Stock `(Q_1, E_1)` still uses `stock_e1_tmp` and `dbsize=None` (`818-824`). `blast_argv` still spreads `THETA_NR` and adds `--dbsize` only when `dbsize` is not `None` (`284-311`). `THETA_NR` is still `contract.THETA` plus `--no-ranking` (`92`, self-check `538`).

`KILL_S2b` is still `compare.ordered_equal` on the main cell (`742`). A difference still sets `outcome` to `unexplained` and returns before the controls (`860-866`). `tau > 0` with equal bytes still sets `outcome` to `tau` and returns the same way (`867-873`). `PREDICTION.md` is unchanged: `C_no_deletion: d>0 = no` and `C_no_modified: d>0 = yes`. A sign mismatch still sets `prediction_holds` false and `outcome` to `finding` (`889-894`). A nonzero DIAMOND status still raises `Execution` (`386-388`). There is no second launch.

No command, prediction, or retry changed.

s2b_fix_blocking_total: 0

## Result of job 14385224

Read `/scratch1/jjt_373/halo-carc/exploratory/s2b-14385224/result.json` on discovery. The registration commit is `8227cdde770f5afbc26aa0ea1dca0c9589bd04a1`. The runtime commit is `c26ea7e69c962464753053c97f717f261db7b7d5`. `dbb62860a593200d93622188ed9c3583ff998537` still has parent `8227cdde` and was not amended. The JSON field `source_commit` is `6dc57174369ba131d35a21db9735a48ac01e6610`.

The registration runs TE, then W1, and inside each workload the main cell, then `C_no_deletion`, then `C_no_modified`. That is 6 cells. The JSON reports 6 cells: TE `main`, `no_deletion`, `no_modified`, then the same three for W1. The two integers are equal.

`outcome` is `finding`. Both main cells have `ordered_equal` true, `d` 0, and `tau` 0. `missing`, `extra`, and `value_changed` are 0 on both. A main-cell byte difference is KILL_S2b. That difference did not happen.

`predictions` is `C_no_deletion: no` and `C_no_modified: yes`, the two lines in `PREDICTION.md`. On both workloads, `no_deletion` has `d` 0, `predicted_d_gt_0` false, and `prediction_holds` true. On both workloads, `no_modified` has `d` 0, `predicted_d_gt_0` true, and `prediction_holds` false. The failed `C_no_modified` sign is the finding. It is not a blocking defect in this audit.

`counts` is `delta_minus` 3372, `delta_plus` 4493, `modified` 263, `n_e0` 574627, `n_e1` 575748, and `L_e1` 209017843. `sum_q_abs_U` is 31377 on TE and 107092 on W1, on the workload and on each of its cells. `development_exact_is_o1` is false and `o1` is `open`. This ordered equality is not O1. This audit is not a speed result.

s2b_result_cells_reported: 6
s2b_result_cells_registered: 6
s2b_result_blocking_total: 0

The deletion-context control in job 14385224 is mode `no_deletion`, which omits \(N_{E_1}(\Delta^-)\): on TE, `d` is 0 and `prediction_holds` is true, and on W1, `d` is 0 and `prediction_holds` is true.
