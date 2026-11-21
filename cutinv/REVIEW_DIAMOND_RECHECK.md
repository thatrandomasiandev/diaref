# R6 DIAMOND Re-Review

Scope reviewed:

- `cutinv/contract.py`
- `cutinv/diamond.py`

Reference:

- `cutinv/SPEC.md`

## Blocking Findings

None.

## Re-Check Notes

The previous blocking issue is resolved for the requested criteria. `run_diamond`
still performs the pre-search gate before `subprocess.run`: it first rejects an
execution argv mismatch with `ContractRefusal`, then calls
`refuse_before_search(request)`, and only then starts the subprocess.

After `subprocess.run`, the reviewed path can write/read the stderr log, raise a
`RuntimeError` for a nonzero DIAMOND exit, or call `check_diamond_log(stderr)`.
`check_diamond_log` now raises the distinct post-run exception
`DiamondLogMismatch`, not `ContractRefusal`, for algorithm, block count, block
size, or target-limit log mismatches.

The forbidden reason codes remain used only by the pre-search contract checks in
`contract.py` and the pre-run argv mismatch in `diamond.py`; I did not find a
post-run path that raises `ContractRefusal` or uses
`algorithm_not_double_indexed`, `block_count_not_one`,
`command_outside_qualified_set`, `missing_pin`, or
`nonzero_tripwire_tau` after `subprocess.run`.

Per instruction, I did not reopen the previous non-blocking letter-bound note.

diamond_recheck_blocking_total: 0
