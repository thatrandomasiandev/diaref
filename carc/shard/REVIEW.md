I read `carc/shard/PROTOCOL.md`, `split.py`, `execute.py`, `controls.py`, `compare.py`, `REGISTERED.json`, `cuts.sbatch`, `grid.sbatch`, and `controls.sbatch`, and the frozen helpers those modules call (`engineering/fast_update.py` `halo`, and `halo/contract.py` `THETA_NR`, `check_records`, `check_preconditions`, and `check_log`). I compared `compare.multiset_delta` with the S0 coordinate-key split in `carc/ablation/qualify.py` `row_difference`. `git diff` on `halo/update.py`, `halo/contract.py`, `nrec/nrec.py`, and `engineering/fast_update.py` is empty, and the four pinned SHA-256 values match the bytes on disk. `compare.py` does not import `execute.py`. `controls.py` does not import `execute.py`. `REGISTERED.json` has an empty `sha256` object, null `cuts`, and null `L`, which is the state before the cut job; the pins that are filled match the protocol, including `n` 575748, the rejection of 574627, and the parent `6cb8996cf5991e5a6f5f4ebe3f6d476351960f3d`. Natural and targeted cuts, the exact-path `--dbsize` `L` once, discovery fences, grid continuation and stops, `execute.py` fall-forward, empty `U_G`, halo-off, unpinned, naive merge, multi-block, `theta_def`, `cell_outcome`, `d`, the open obligations, and the absence of a speedup field match the protocol. One control rule does not.

## Blocking findings

1. `controls.py` `run_sharded_cell` does not fall forward when requested `g = 1` fails a fence. The docstring at lines 719–722 says a fence refusal is the cell outcome and does not select another `g`. `used_g` is fixed at 1 on line 736. `split.group_ranges` is called only with `g = 1` on line 802. A discovery `check_preconditions` failure returns at lines 761–766, a discovery `check_log` failure at lines 774–782, a replay `check_preconditions` failure at lines 829–832, a replay `check_log` failure at lines 841–849, and `tau > 0` at lines 883–886. Each return sets `outcome` to `refusal` at `g = 1`. `run_halo_off` (line 940) and `run_unpinned` (line 999) both request `g = 1` and both call this function. `PROTOCOL.md` lines 126–128 say requested `g = 1` tries `g = 2, 3, …` and uses the smallest `g` on which every group passes `check_preconditions`, `check_log`, and `tau_G = 0`, and records `requested_g` and `used_g`. Halo-off (line 176) and unpinned (line 182) are requested `g = 1`, so that rule is what those controls mean. A `tau` or `check_log` failure at `g = 1` is recorded as the control cell, where the protocol records a measurement at the smallest passing `g`, or a refusal only after every larger `g` has also failed. `execute.py` `candidate_sizes` (lines 627–630) and `assemble` (lines 633–651) do fall forward for the grid, including on `tau` and `check_log`, and requested `g = 4` stays put. The database-letter fence cannot fire on this file: Pilot 1 and the S0 distance protocol record 209017843 letters for Swiss-Prot 2026_03 (`n` 575748, md5 `bc9d398533e6df582b563c6c03093bd0`), and `check_preconditions` refuses at `db_letters >= 268435456`. Every reference subset is at most 209017843 letters. A `tau` fence can still fire, and `check_log` can still fire. This is blocking.

## Non-blocking notes

`split.py`, `execute.py`, and `controls.py` import `fast_update` and `contract`. They do not import `halo/update.py` or `nrec/nrec.py`. Those two files are still hashed at the start and end of the exact path and inside `controls.py` `main`. The pilot's named calls are the imported ones, and the hash stop still covers all four files.

`compare.phi` returns a dict whose `phi` field is the float ratio and whose denominator is `n_query`. Pass, fail, and refusal use `ordered_equal` and the refusal flag.

A bad `MODE` token in `controls.py` `parse_args` (lines 1394–1396) raises `INVALID_INPUT` before `main` binds `OUT`, so that path does not write `result.json`. An input-pin failure after `OUT` is known writes `result.json` and exits 2.

Blocking count: 1

Registration does not proceed.

## Re-review of the group fence

I re-read `controls.py` `replay_at_g` (lines 701–806) and `run_sharded_cell` (lines 809–983) against `PROTOCOL.md` lines 122–128. The earlier blocking finding is discharged.

`run_sharded_cell` lines 915–942 loops `g` from 1 through the query count and breaks on the first `replay_at_g` result with `passed` true. That kept size is the smallest `g` on which every group passes. `requested_g` is 1 (line 846) and `used_g` is that size (line 944). `replay_at_g` skips an empty `U_G` at lines 756–757: no DIAMOND call and no `check_preconditions`, and the skip is not a fence. A nonempty group returns `passed` false from `check_preconditions` (lines 762–769), `check_log` (lines 778–782), or `tau > 0` (lines 794–795), and the loop tries the next `g`. A `DiamondFailure` in discovery (lines 901–904) or in replay (lines 930–931) calls `stop_diamond` and does not try another `g`.

Discovery `check_preconditions` (lines 866–877) and `check_log` (lines 883–893) still refuse the cell before the `g` loop. That distinction is not a blocking finding. The fall-forward sentence in `PROTOCOL.md` line 128 is about a group fence, and the same sentence says discovery for that workload, `k`, and cut is shared and is not repeated. Those two checks use the shard reference and the full query list, so a larger `g` would repeat the same search. The cell stays a refusal.

Blocking count: 0

Registration may proceed. The coordinator assigns the registration.

## Review of the dependency diff

I read the uncommitted diff on `s2-shard` in `split.py`, `controls.py`, `controls.sbatch`, `PROTOCOL.md`, `cuts.json`, and `test_output_dir.py`, and the frozen readers those changes call.

`git diff 553934f -- carc/shard/execute.py carc/shard/compare.py` is empty. `execute.load_cuts` still reads only `natural` and `targeted`. The new `dependency` object, and the `h` and `sum_h` fields added on natural cuts, sit outside that read. The 36-cell grid paths are the bytes at `553934f`.

`git diff` on `halo/update.py`, `halo/contract.py`, `nrec/nrec.py`, and `engineering/fast_update.py` is empty.

`dependency_cut` calls `load_reference`, `_m8_pairs`, `_header_ids`, and `_dependency_index`. Those callees do not call `halo`. The `split.py` diff deletes no line. The existing cut functions are unchanged. The module docstring and the dependency writer are additions, and `__main__` dispatches `dependency` before the existing `main`.

`prepare_output_dir` (lines 168–173) raises `Stop` with problem `output directory exists` when the path already exists. The two calls are line 780 in `replay_at_g` and line 885 in the discovery loop, each immediately before `write_fasta`. `write_fasta` is `Path.write_text`. `test_output_dir.py` passes.

The `dependency` object in `cuts.json` has 18 boundaries, `k_dep` 19, `M` 11, `chi_cut` 11, and `unrecovered` `[]`. Those 18 boundaries are the indices the `sides` place. The 19 ranges partition `[0, 575748)` and match the boundaries. Shard letters run from 96 to 59949214 and sum to `L` 209017843. Natural `sum_h` is 0 at `k` 2, 4, and 8. Targeted `sum_h` is unchanged at 6, 16, and 37. Natural and targeted boundaries, ranges, and shard letters are unchanged.

Halo-off (lines 1134–1173) is natural and targeted, TE and W1, `k` in `{2, 4, 8}`, requested `g = 1`, cut halo empty, and `--dbsize` `L`. A measured cell with `d = 0` is labeled `UNEXERCISED` (lines 1003–1005). Unpinned (lines 1186–1231) is natural `k = 4`, W1, requested `g = 1`, and omits `--dbsize`. Multi-block (line 1321) is W1 and TE, both thetas, `B` in `{2, 4, 8}`. Naive (lines 1560–1561) keeps W1 and TE with `k` in `{2, 4, 8}` and both cut rules, and reports `d`, `phi`, and the multiset counts. Dependency EXACT (lines 1008–1012) sets `stop_reason` to `exact` when `ordered_equal` is false. `main` returns 3 (lines 1666–1668). `controls.sbatch` then skips halo-off, unpinned, and multi-block. LB (lines 1013–1017) records `d = 0` as the finding `d=0 with chi_cut equal to |M|` and does not move the cuts.

Importing `compare` or `controls` does not load `execute`. `controls.py` does not import `execute.py`. `compare.py` does not import `execute.py`.

Blocking count: 0

Registration may proceed. The coordinator assigns the registration.
