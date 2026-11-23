# R6 review: full-reference `--dbsize L` on shard searches

Reviewer: R6. Scope: `cutinv/contract.py`, `cutinv/diamond.py`, `cutinv/discovery.py`, `cutinv/replay.py`, `cutinv/tests/test_synthetic_rules.py`. No submit in this review.

## Incident (job 14434127) — false refusal by the guard

Qualification failed at the first S2 cell (`k2/natural/g1/W1`, shards `0:266811,266811:575748`) with:

`refusal.missing_pin: --dbsize ('209017843',) != ('104509609',)`

**This was a false refusal by the guard.** The argv already carried the correct full-reference pin `L=209017843`. The gate compared that pin to the shard letter count `104509609` because `SearchRequest.reference_letters` was overloaded as both the `--dbsize` expectation and the one-block letter count. The search command was right; the guard's expected pin was wrong. Do not describe this incident as the guard catching a bug in the argv.

## Fix reviewed

- `SearchRequest` now has a dedicated `L` field for the full-reference `--dbsize` pin.
- `reference_letters` remains the letter count of the FASTA this subprocess searches (shard / replay subset) and is used only for the one-block check.
- `discovery` and `replay` DIAMOND search requests pass `L=L` (full) and `reference_letters=<subset>`.
- `diamond.run_blastp` passes the same split.
- Test `test_shard_search_dbsize_is_full_reference_L` asserts a shard search with `--dbsize L(full)` is admitted, and `--dbsize` equal to shard letters is refused as `missing_pin`.

## Verdict

`dbsize_pin_blocking_total: 0`

Resubmit: job `14455567` from isolated clone `cutinv-dbsize-20261121201753`. Shared checkout must not move.
