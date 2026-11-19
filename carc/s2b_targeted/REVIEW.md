# S2b targeted blocking review (R1)

Reviewed `carc/s2b_targeted/PREDICTION.md`, `carc/s2b_targeted/PROTOCOL.md`, `carc/s2b_targeted/s2b_targeted.sbatch`, and the edit and control paths in `carc/s2b_targeted/driver.py`. Opened `engineering/fast_update.py` `halo` and the registered rule in `carc/s2b/PROTOCOL.md`, and the functions that rule names in `carc/s2b/driver.py` and `carc/shard/compare.py`. `python3 -I carc/s2b_targeted/driver.py --self-check` printed `s2b_targeted self-check ok` and exited 0. No DIAMOND run, no job submission, no commit. `driver.py`, `PROTOCOL.md`, `PREDICTION.md`, `s2b_targeted.sbatch`, and `carc/s2b/` were not edited.

## Recorded resolutions

The row-level `MANIFEST.md` is not a source file. `carc/s2b_targeted/PROTOCOL.md` is the committed edit rule. The accessions are in the pinned FASTA, which is outside the repo, so the rows are not required in git before registration. The job writes `MANIFEST.md` under the output directory before any DIAMOND process. On the success path that write is `driver.py:675`, and the first `ensure_database` is `driver.py:707`. On a halo or draw stop the write is `driver.py:650` and `run` returns at `driver.py:666`. `load_inputs`, `resolve_targets`, `plan_edits`, and `check_edit_result` do not call `makedb` or `blastp`. A search cannot start before that write.

The inserted length is `randrange(50, 101)` (`driver.py:30-31`, `264`; `PROTOCOL.md` edit rule, step 6). That is an integer from 50 through 100. This is the committed length.

## Pair

`E0` is `s2b.E1_PATH`, `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`, checked against md5 `bc9d398533e6df582b563c6c03093bd0`, `n = 575748`, and `L = 209017843` (`driver.py:617-622`; `carc/s2b/driver.py:38-41`). A mismatch raises `Invalid` before `makedb`. The driver does not reference `E0_PATH` or the 2026_01 file.

`E1` is the synthetic edit of that parsed list. `L(E1)` is `letter_total` of the edited records. The constant `209017843` stays `L(E0)`.

`Q0 = Q1` for TE and for W1. `s2b.WORKLOADS` is those two pinned files, in that order. Each workload passes one query path to both stock searches and passes the same parsed list to `s2b.delta_q`. The fresh-proteome workloads are not called. No path under `workloads-20261120` and no `GCF_` `protein.faa` is named.

## Edit rule

The job builds one `random.Random(20261124)` and passes that object through all 11 targets (`driver.py:644`). `plan_edits` rejects any other type.

The 11 targets are `carc/window/driver.py` `REGISTERED`, in that tuple's order. The index is the accession's position in the parsed `E0`. The driver does not read `cuts.json`. A missing or repeated accession raises `Invalid` with the target name before any edit and before DIAMOND.

Each target is one `fast_update.halo` call on the full reference, keep set `{index}`, radii 16 and 32 (`driver.py:239`). That is `engineering/fast_update.py:75-84`: the letter walk `len(sequence) + 1`, then `out - keep`. The driver does not reimplement the walk. Draws run to completion before `_apply` mutates a copy. `check_edit_result` repeats the same call to confirm the two indices. It does not draw again.

A halo of fewer than two records raises `StopTarget` with that target's name and kind `halo_short` (`driver.py:242-243`). No later target is drawn, `_apply` does not run, and DIAMOND does not start.

Otherwise the domain is the halo indices sorted ascending. One generator then draws, in order: delete index, modify index on the domain without the delete index, residue `randrange`, replacement from `ARNDCQEGHILKMFPSTWYV` with the current residue removed and the alphabet order kept, side `("before", "after")`, length `randrange(50, 101)`, and residues left to right. The modified record keeps its accession and header. One residue changes. The insert accession is `syn|20261124|{name}` and the header is that accession. `before` and `after` place it immediately beside the target after deletions, so a deleted neighbor is not the target's neighbor. The target tuple is unchanged.

A draw whose delete or modify index is a registered target index, or an index already deleted or modified, raises `StopTarget` with the current target's name (`driver.py:249-250`). There is no replacement draw.

## Identity and the registered replay

Identity is the registered pair `(accession, SHA-256 of the sequence bytes with newline bytes removed)`, `carc/s2b/driver.py` `identity_of` / `sequence_digest`. The targeted driver calls `s2b.Partition`. It does not reimplement the hash.

With `modifications_are_retained=False`, a modified accession's old index is in `delta_minus` and its new index is in `delta_plus`. A deleted accession is in `delta_minus` only. An inserted accession is in `delta_plus` only. The target accessions stay out of both. With `modifications_are_retained=True`, the modified accession is in neither set. `check_edit_result` (`driver.py:350-385`) asserts both partitions. `C_no_modified` is that flag and no other change to radii, `θ_nr`, groups, or `--dbsize`.

The cell calls the registered functions: `Partition`, `delta_q`, `discovery_indices`, `hq`, `group_ranges`, `build_u`, `candidate_bytes`, `blast_argv`, `letter_total`, `require_db_fence`, `contract.check_preconditions`, `contract.check_log`, and `compare.multiset_delta` / `ordered_equal`. `discovery_indices` is one `fast_update.halo` on `Δ+` at radii 16 and 32, union `N_E1` unless the mode is `no_deletion`. `N_E1` and `H_Q` stay the record interval `(i - 16, i + 32]`. Replay is `G ∪ H_Q(G)` against `U_G ∪ H_E(U_G)`, one group from `group_ranges` at `g = 4`. The candidate is `candidate_bytes` of the replay bodies. No line of `Out(Q0, E0)` is an argument. The job path does not assign to these functions or to `fast_update.halo`.

The local shell exists so every `makedb` and every `blastp` carries one `--tmpdir`. Registered `s2b.makedb` does not pass `--tmpdir`. This pilot's `makedb_argv` does. `θ_nr`, `--threads 8` on `makedb`, `--threads 2` inside `θ_nr`, and the reference-set rule are the registered ones. `C_no_deletion` is `discovery_indices(..., "no_deletion")`, which omits `N_E1(Δ-)` and leaves `Δ+ ∪ H_E(Δ+)`.

Discovery, the `ΔQ` search, and every group replay pass `--dbsize` of the counted `L(E1)`. Stock `blastp` of TE and of W1 against `E0` and against `E1` passes `dbsize=None`, and `search` rejects a stock argv that contains `--dbsize`. `Q0 = Q1`, so `ΔQ` is empty and that search is not launched. The builder still passes `--dbsize` `L(E1)` when `ΔQ` is non-empty. An empty query or an empty reference writes an empty body and does not call DIAMOND. The single-block fence runs before every `blastp` and every non-empty `makedb`. `check_log` runs on every `blastp` log. A `ContractError` is outcome `execution` and return code 1. It is not a scientific `d`.

## Prediction

Full-rule `d` is `carc.shard.compare.multiset_delta` on the full stock `(Q1, E1)` bytes and the full candidate bytes (`driver.py:600`). Pair `d` is the same function on the lines whose `qseqid` and `sseqid` are that registered row's query and subject, scored on the workload named in the row. All 11 rows are required before a control verdict.

`score_control` returns `exercised` when at least one of those 11 values is positive, and `UNEXERCISED` when every value is 0 (`driver.py:450-458`). `UNEXERCISED` replaces `prediction_holds` (`driver.py:818-821`). Each control's own outcome is stored. A control with every pair at `d = 0` is not a pass. The full cell still stops on ordered byte inequality (`unexplained`, including a reorder whose multiset `d` is 0) and on `tau > 0` with equal bytes (`tau`). Later cells do not start. No branch rewrites an argv after a `d` is known, draws another edit, or calls the cell again.

## Directory, batch, and report

`create_tmpdir` creates the path, including parents, and returns only after the path is a directory (`driver.py:118-122`). `run_diamond` calls it and then `subprocess.run` (`driver.py:129-132`). `makedb` and `search` go through `run_diamond`. The self-check refuses a process start when `--tmpdir` is absent or the directory is missing. This is the failure mode of job `14384614`.

`s2b_targeted.sbatch` requires `HALO_S2B_TARGETED`, `realpath`s it, and exits 2 when that path is `/scratch1/jjt_373/halo-carc/checkout` or the `realpath` of the shared checkout. After `carc/env.sh` sets `HALO_CHECKOUT`, the script exits 2 on the same comparison and then sets `HALO_CHECKOUT` to the clone. The script has no `--exclusive`. The driver refuses the same checkout path.

The result sets `o1` to `open` and `development_exact_is_o1` to false. The sbatch echoes `exact_is_not_O1=true` and `speed_claim=false`. `write_result` rejects a top-level key containing `speed`. `wall_s` is the monotonic duration of one invocation. The result does not divide one duration by another.

After the full cell the driver prints `|Δ-|`, `|Δ+|`, the modified-accession count, `sum_q |U_q|`, and `|E1|` (`driver.py:761-766`). The same integers are in `result.json`.

s2b_targeted_blocking_total: 0
