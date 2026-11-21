# R6 Review: Cut-Invariant CARC Qualification

Verdict: PASS for submission readiness. No blocking issues found in the reviewed files.

## Scope Reviewed

Read only:

- `carc/cutinv_qualify/PROTOCOL.md`
- `carc/cutinv_qualify/PREDICTION.md`
- `carc/cutinv_qualify/driver.py`
- `carc/cutinv_qualify/qualify.sbatch`
- `carc/shard/RESULT_GRID.md`
- `research/phase2/results/s2b-query-14396463.result.json`

No jobs were submitted. No DIAMOND or BLAST+ run was started. No registration file, cutinv module, `SPEC.md`, `paper/`, or `halo/contract.py` was edited.

## Blocking Checks

1. S2 grid shape, boundaries, and body hashes: PASS.
   The planned grid is exactly `k in {2,4,8}` x `cut in {natural,targeted}` x `g in {1,4}` x `workload in {W1,T_E,T_Q}` for 36 cells. `driver.py` uses the registered integer shard boundaries from `RESULT_GRID.md`, and the three pinned workload hashes match the registered body hashes.

2. Missing stored bodies: PASS.
   `driver.py` reads the stored stock and `Fhat` bodies with `read_required()` before running the cell comparison. A missing stored body raises `Unmeasured`, writes `UNMEASURED`, and returns nonzero. It cannot be recorded as a pass.

3. Query job `14396463` cells: PASS.
   The four cells are exactly `modify:match/full`, `modify:match/without_mod`, `delete:none/full`, and `delete:none/without_N`. The two full cells have `d=0` and `publication_equals_stock=true` in the stored result, and the driver reruns the full cells against `stock_q1.m8`. The controls are `without_mod` at `d=1` and `without_N` at `d=1`.

4. Query controls and threshold: PASS.
   A control with `d=0` fails because controls are expected at `d=1` and are explicitly marked `UNEXERCISED` if zero. The qualification does not reuse a threshold of 3; the historical `control_threshold: 3` in the stored query-result prediction is not consumed by `driver.py`, while `PROTOCOL.md` and `PREDICTION.md` both state it is not reused.

5. `T_Q` mismatch handling: PASS.
   `driver.py` has one `cutinv search` command shape for S2 cells. On a `T_Q` hash mismatch it records the observed/expected hashes via result detail and stops; there is no alternate-command rerun path.

6. Groups and shard boundaries: PASS.
   Every S2 and query full command passes `--groups` explicitly. No default `g` is invented. Shards are constructed from the registered integer boundaries and expanded into explicit ranges.

7. Refusal and check behavior: PASS.
   `qualify.sbatch` refuses the shared checkout before sourcing the environment, changing directory, or starting Python. In `driver.py`, `check` is invoked only as `cutinv check --run` after a completed `search` or `update`; it does not dispatch a search command.

8. Batch script constraints: PASS.
   `qualify.sbatch` refuses `/scratch1/jjt_373/halo-carc/checkout`, does not set `HALO_S3_SUBMIT`, requests exactly 8 hours, and makes no speed claim.

9. Self-check subprocess behavior: PASS.
   The self-check path does not run DIAMOND or BLAST+. It validates the static plan and stored query result, then monkey-patches `subprocess.run` before importing the cutinv modules checked by the self-check.

10. Non-claims and open obligations: PASS.
    Development exact is explicitly not O1. `O1`, the global-dependency part of `O6`, `O8`, and `O9` remain open in the qualification protocol/prediction and driver output schema; none is marked discharged.

qualify_blocking_total: 0
