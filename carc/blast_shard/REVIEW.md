# BLAST+ sharding pilot review

Reviewer R1. Branch `p2-pilots`. BLAST+ tree `/tmp/haloT/ncbi-blast-2.14.1+-src` (no git commit in that tree; the lines below are the files on disk). This review did not edit the protocol, the driver, or the sbatch, and it did not submit the job.

## Re-opened

Safe pins and the unpinned control:

- `carc/blast_shard/driver.py:191-223` puts `-dbsize 209017843`, `-max_target_seqs 575748`, and `-num_threads 1` on a safe `blastp`, and rejects `-searchsp` and `-comp_based_stats`. The unpinned call omits `-dbsize` and keeps `-max_target_seqs` (`774-777`).
- `carc/blast_shard/driver.py:141-154` and `269-277` write `DBLIST`, `STATS_NSEQ 575748`, and `MIN_SEQ_LENGTH` on a safe alias. `MIN_SEQ_LENGTH` is the minimum sequence length of the full reference, computed at `410-414` and passed through every safe `build_db` (`511-513`, `582-584`, `970-971`). The unpinned alias is `DBLIST` only; a non-null minimum on that path raises. `STATS_TOTLEN` is not written on either alias.
- `seqdbalias.cpp:406-408` treats a line whose first character is `#` as a comment. `1576-1581`: `WalkNodes` calls `AddString` and returns when the key is present, so the volumes are not read. `1199-1202` adds a `STATS_NSEQ` integer. `1255-1258` adds nothing from a volume. `1141-1145` keeps the minimum `MIN_SEQ_LENGTH`. `GetNumSeqsStats` uses that walker (`1644-1649`). `GetMinLength` uses the minimum walker (`1628-1633`).
- `blast_options_local_priv.hpp:1685-1688` stores `-dbsize` in `eff_len_options->db_length` (`blast_args.cpp:2530-2531`). `blast_setup.c:718-719` uses that value when it is positive. `909-922` also copies it onto the Gumbel block when the block exists.
- `blast_setup.c:969-980` sets `min_subject_length` from `BlastSeqSrcGetMinSeqLen` when `sbp->gbp` is present, and passes it into `BlastHitSavingParametersNew`. The parameter name at `blast_parameters.c:736` and `939` is `avg_subject_length`. The call at `937-939` is the subject-length argument of `BLAST_SpougeEtoS` (`blast_stat.h:507`) when `sbp->gbp->filled`. `blast_stat.c:922-923` allocates the Gumbel block when `OLD_FSC` is unset; the driver drops that variable (`182-187`). `blast_stat.c:3741` sets `filled` for a supported gap pair. `seqsrc_seqdb.cpp:146-149` reads `CSeqDB::GetMinLength`.
- `blast_prot_options.cpp:136` and `blast_options.h:160` default the protein hit list to 500. `blast_args.cpp:2838-2839` reads it. `2904-2922` replaces it only when `-max_target_seqs` or `-num_alignments` is present; tabular format is above 4, so an omitted `-max_target_seqs` leaves 500. `cmdline_flags.cpp:144` defaults composition-based stats to `2`, and `blast_args.cpp:849-850` maps `2` to `eCompositionMatrixAdjust`.
- Replay writes the group to `query.faa` and searches that file (`581`, `591`). Discovery searches the workload file (`518`). No query-side halo is applied. `BATCH_SIZE=1` returns before the program default (`blast_input_aux.cpp:85-89`, `126-128`) and `GetNextSeqBatch` takes one sequence once the accumulated length is at least 1 (`blast_input.cpp:140-163`).

C0, controls, grid, cuts, resources:

- `carc/blast_shard/PROTOCOL.md:129` and `driver.py:37-39` register: if BLAST has no neighbor coupling, the H_E-empty control has `d = 0`.
- `driver.py:751-771`: H_E-empty uses the safe pins and both subject halos off. Ordered equality continues. `d = 0` with an ordered difference stops as `unexplained`. A positive `d` reaches `name_or_stop` (`729-739`).
- `driver.py:664-686` stops determinism on `d != 0` or an ordered difference. `774-788`: unpinned expects `d > 0`, names it `unpinned`, and on ordered equality sets `expectation_failed` and continues; `d = 0` with an ordered difference stops as `unexplained`. `791-811`: the default-heap cell is named `default max_target_seqs heap cut` when `d > 0` and `nu >= 1`, and ordered equality continues. `814-835`: multi-volume uses the safe pins; `d > 0` stops as `unexplained`; `d = 0` with `reorder_only` is named `multi-volume ordinal order`.
- `driver.py:1027-1031` runs `k` in `{2, 4, 8}`, then `g` in `{1, 4}` from `carc/shard/split.py:81-101`, TE then W1. `614` sets EXACT from ordered bytes (`compare.py:41-45`, `230-236`). `845-872` stops an EXACT failure that is not named `C0 neighbor`, and that name on a grid cell also requires the H_E-empty cell for the same workload and `k` to already carry it (`838-842`).
- `carc/shard/cuts.json` natural boundaries, and `driver.py:45-48`, are `k = 2`: 266811; `k = 4`: 130897, 266811, 431110; `k = 8`: 65382, 130897, 201251, 266811, 330723, 431110, 493577. The ranges in `cuts.json` are the partitions of `[0, 575748)`. `driver.py:369-379` rejects a disagreement before search.
- `driver.py:937-938` sets `development_data` and `exact_is_not_O1`. `speed_claim` is false. No duration ratio is computed. `blast.sbatch:4-9` is account `biyik_1165`, partition `main`, constraint `epyc-7513`, with no `--exclusive`. `29-36` exits 2 when the checkout realpath is `/scratch1/jjt_373/halo-carc/checkout`. `44` loads `blast-plus/2.14.1`. `driver.py:455-466` and `928-930` refuse the same checkout. `driver.py:294-295` requires the version string `2.14.1`.
- `engineering/fast_update.py:75-84` walks outside the seed: the first index beyond the seed is added while the accumulator is still 0, then `length + 1` is added, and the seed is removed on return (`84`).

## Blocking

1. The C0 letter-radius used to name the finding contains the cut records. `carc/blast_shard/PROTOCOL.md:112` defines the radius as `halo(E, {b-1})` union `halo(E, {b})` and states that the cut records are not in that set. `carc/blast_shard/driver.py:390-391` unions the two calls and leaves both indices in the set. `engineering/fast_update.py:79-83` adds the first index on the far side of the seed before it tests the accumulated length, and line 84 removes only that call's seed. For an interior boundary `b`, `halo({b-1})` contains `b` and `halo({b})` contains `b-1`. Every registered boundary is interior. `driver.py:734-736` names `C0 neighbor` and continues when every differing subject is in that set. `driver.py:771` and `865-867` use the set for H_E-empty and for the grid. A positive `d` whose subjects are the sequences at the cut is therefore recorded as `C0 neighbor`, and later cells start. The exclusion sentence in `PROTOCOL.md:112` makes that cell `unexplained` and stops the job.

2. `default_max_target_seqs_expectation_failed` is written for a pair of default-heap cells that lack the heap-cut name, including a pair that did not both match `Out`. `carc/blast_shard/PROTOCOL.md:135` records that flag when both workloads are ordered-equal to `Out`, and that finding continues. `carc/blast_shard/driver.py:924` sets the flag from `not any(mechanism)` once both cells exist. `driver.py:808-811` leaves a pure reorder unnamed and returns `unexplained`. `driver.py:885` runs the flag update on that emit, so a first cell that matches `Out` and a second cell that is a reorder produce the flag and `stop_reason: unexplained` together. The flag then says both workloads matched `Out`.

## Non-blocking

- The unpinned alias, the mechanism name `unpinned`, the group-`G` replay query, the absent query halo, and the safe pins listed above match the registration. H_E-empty, determinism, multi-volume, and the grid stop rules match the lines cited above, apart from the radius in blocking item 1.
- `compare.py:155-162` gives `nu >= 1` whenever `d > 0`, because `nu` counts the distinct query ids on the differing lines. The default-heap test `d > 0` and `nu >= 1` is one condition on this comparator. Ordered equality of both workloads continues (`driver.py:808-809`).
- The parameter at `blast_parameters.c:939` is named `avg_subject_length`. When the Gumbel block exists, the value comes from `BlastSeqSrcGetMinSeqLen` (`blast_setup.c:970`).
- `PROTOCOL.md:145` sizes the 48-hour request. The result does not record a timing ratio. `development_data` and `exact_is_not_O1` are true (`driver.py:937-938`).
- `cell["exact"]` stores `compare.cell_outcome`, which is `pass` or `fail` (`compare.py:230-236`). The stop uses ordered bytes (`driver.py:614`, `760`, `854`).

## Blocking count

2

blocking_total: 2

## Re-review

Re-opened only the two predicates. The self-check passed. This review did not submit a job.

`carc/blast_shard/driver.py:390` makes one call, `fast_update.halo(records, {boundary - 1, boundary}, BEFORE, AFTER)`, with `BEFORE` and `AFTER` equal to 16 and 32 (`driver.py:34-35`). `engineering/fast_update.py:75-84` adds indices outside the seed and returns `out - keep`, so both cut records leave the set. `carc/blast_shard/PROTOCOL.md:112` states that one call. On four length-10 records with the boundary at index 2, the seeds are indices 1 and 2 and the returned ids are `a` and `d`. `driver.py:1070-1071` asserts that set.

`carc/blast_shard/driver.py:923-925` sets `default_max_target_seqs_expectation_failed` only when both default-heap cells have `ordered_equal is True`. A match followed by a reorder leaves the flag false (`driver.py:1102-1108`). `driver.py:807-810` still returns `unexplained` for that reorder.

Both predicates match the registered rule. This pilot's blocking count is 0. The multiprocessing pilot's count remains 0.

blocking_total: 0

## Array right-size

Old job 14380067: 8 CPUs, 64G, 48h, monolithic, PENDING Priority.

New path: `CELLS.md` and `REGISTERED_CELLS` list 26 cells matching sequential `run()` order (determinism×2, halo_empty×6, unpinned×2, default_heap×2, multivolume×2, grid×12). `blast_array.sbatch` requests `--array=0-25`, 2 CPUs, 4G, 1h. `--array-task INDEX` runs one cell. Predictions unchanged. Grid tasks compute halo_empty as C0 naming setup and report only the grid cell.

`python3 -I carc/blast_shard/driver.py --self-check` includes the cell-set equality check and exited 0.

`{array tasks} = {registered cells} = 26`.

blast_array_blocking_total: 0

## R1 W1 resubmission review

Reviewed only untracked `carc/blast_shard/blast_array_w1.sbatch` against frozen `blast_array.sbatch`, `CELLS.md`, and `driver.py --array-task`. I did not submit a job and did not run `blastp`.

Behavioral differences from `blast_array.sbatch` are limited to the W1 resubmission surface: `--mem=8G`, `--time=08:00:00`, `--array=1,3,5,7,9,11,13,15,17,19,21,23,25`, distinct job name `blast_shard_w1`, distinct log paths `blast-shard-w1-%A_%a`, distinct OUT root `exploratory/blast-shard-w1-${SLURM_ARRAY_JOB_ID}`, and comments. `--cpus-per-task=2` is unchanged. There is no `#SBATCH --exclusive`; the only `--exclusive` text is the unchanged comment saying not to pass it. `blastp` remains invoked only through `python3 -I carc/blast_shard/driver.py --array-task "$SLURM_ARRAY_TASK_ID" "$OUT"`.

Each requested array index is a W1 registered cell in `CELLS.md`: index 1 line 8, 3 line 10, 5 line 12, 7 line 14, 9 line 16, 11 line 18, 13 line 20, 15 line 22, 17 line 24, 19 line 26, 21 line 28, 23 line 30, and 25 line 32. The driver can run an index alone: `main()` accepts `--array-task INDEX OUT` at `driver.py` line 1346, `run_array_task` starts at line 1105, selects `REGISTERED_CELLS[task]` at line 1113, and dispatches the selected single cell through the per-kind branches.

The header comment saying `{array tasks} = {registered cells}` is false for this file: the W1 resubmission has 13 array tasks while the registry has 26 cells. I treat this as non-blocking because the executable `#SBATCH --array` is exactly the 13 timed-out W1 indices and the comment does not alter Slurm behavior. The submit check is: array ids are exactly the timed-out W1 indices.

Shared-checkout refusal is unchanged: the script still rejects `BLAST_SHARD` when it resolves to `/scratch1/jjt_373/halo-carc/checkout`. Module order is unchanged as `gcc/13.3.0`, then `python/3.11.9`, then `blast-plus/2.14.1`.

OUT does not overwrite `exploratory/blast-shard-14396279`: the W1 script writes under `exploratory/blast-shard-w1-${SLURM_ARRAY_JOB_ID}/${SLURM_ARRAY_TASK_ID}`.

w1_resubmit_blocking_total: 0
