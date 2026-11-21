# R6 DIAMOND Review

Scope reviewed:

- `cutinv/contract.py`
- `cutinv/diamond.py`
- `cutinv/__init__.py`
- `halo/contract.py` only for `THETA_NR`

References:

- `cutinv/SPEC.md`
- DIAMOND section of `research/paper2/MODEL.md`

## Blocking Findings

1. `ContractRefusal` can be raised after the DIAMOND subprocess starts.

   `cutinv/diamond.py` calls `subprocess.run(...)` before `check_diamond_log(stderr)`. `check_diamond_log` in `cutinv/contract.py` can then raise `ContractRefusal` with listed refusal reasons:

   - `algorithm_not_double_indexed` when the post-run log lacks exactly `Algorithm: Double-indexed`;
   - `block_count_not_one` when the post-run progress lines are absent or not exactly query block `[1]` and reference block `[(1, 1)]`;
   - `block_count_not_one` when the post-run block size is not `2000000000`;
   - `command_outside_qualified_set` when the post-run target limit is not `unlimited`.

   This violates the spec requirement that refusals listed in the spec happen before any search subprocess is started. Post-run log checks may reject an already-run artifact, but they should not surface as the listed pre-search refusal class/reasons after the process has already run.

## Non-Blocking Findings

1. Query letter bound is weaker than the DIAMOND executor check in `MODEL.md`.

   `cutinv.contract._require_one_block` admits `letters == BLOCK_LETTERS` because `ceil(letters / BLOCK_LETTERS) == 1`. The DIAMOND section of `MODEL.md` says the executor checks `0 < Q < 2000000000` for query letters. This is not counted as blocking under the requested blocking criteria because the spec's listed refusal is "block count other than 1", but it should be reconciled before relying on the model-level executor contract.

## Blocking Criteria Check

- `THETA_NR` is imported from `halo.contract`; it is not retyped in `cutinv.contract`.
- The DIAMOND search argv builder includes `--algo 0` and `--dbsize L`.
- The argv validator requires `--algo 0` and `--dbsize L`.
- The log check requires `Algorithm: Double-indexed`, query block `[1]`, and reference block `[(1, 1)]`.
- No reviewed file edits `halo/contract.py`, invents a default `g`, or invents shard boundaries.
- No reviewed file makes a speed claim.

diamond_blocking_total: 1
