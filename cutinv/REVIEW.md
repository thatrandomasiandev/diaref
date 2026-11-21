# R6 SPEC Review

Reviewed inputs:

- `cutinv/SPEC.md`
- `research/paper2/MODEL.md`
- `/Users/joshuaterranova/Desktop/Continuation to TARE/research/PATH_FORWARD.md` section 0.4
- `halo/contract.py` definitions of `THETA_NR` and the 2^28 automatic-algorithm refusal

## Blocking Review

No blocking issues found.

Checklist:

- The spec does not tell implementers to edit `halo/contract.py`. It requires `cutinv.contract.load_theta_nr()` to import and read `THETA_NR` from `halo/contract.py`.
- DIAMOND is specified as `theta_nr + ["--algo", "0", "--dbsize", str(L)]`, with `--dbsize` pinned to the full reference letter count `L`.
- DIAMOND log verification requires `Algorithm: Double-indexed`, one query block, reference block `1/1`, block size `2000000000`, and target limit `unlimited`.
- The radii are `rho_Q = (16, 31)` and `rho_E = (48, 36)`.
- The engineering walk is tied to `engineering/fast_update.py` `halo(...)`, and whole records are counted as `len(sequence) + 1`.
- Record identity is `(accession, SHA-256(sequence_bytes_without_newlines))`.
- A modified reference record, with the same accession and different sequence hash, is explicitly included in both `Delta-` and `Delta+`.
- Refusals for outside command, missing pin, non-double-indexed algorithm, block count not one, and `tau != 0` are specified as pre-search refusals before any search subprocess starts.
- `cutinv check` is explicitly forbidden from building databases, starting DIAMOND, starting BLAST+, discovering targets, or replaying groups.
- The system name is `Cut-Invariant`, not TARE or Halo.
- The spec forbids speed conclusions and states there is no speed claim.
- Items the spec labels unresolved are left unresolved and are therefore not blocking for implementation.

Non-blocking note:

- `SPEC.md` says the requested `PATH_FORWARD.md` file does not exist under `/Users/joshuaterranova/Desktop/halo-executor/research/`; the requested section was available at `/Users/joshuaterranova/Desktop/Continuation to TARE/research/PATH_FORWARD.md` and agrees with the spec's S2b identity and delta requirements.

spec_blocking_total: 0

## R6 Module Review

Reviewed inputs:

- `cutinv/SPEC.md`
- `research/paper2/MODEL.md`
- `cutinv/records.py`
- `cutinv/halo.py`
- `cutinv/plan.py`
- `cutinv/publish.py`
- `engineering/fast_update.py` `halo(...)`

Blocking finding:

- `cutinv/publish.py` does not require `query_order` for every accepted group shape. `PublishGroup` itself carries `query_order`, but `_coerce_group(...)` also accepts mappings or arbitrary objects without that field and falls back to iterating `queries`, which is a set. That makes publication order depend on set iteration rather than the group's query order. This violates the SPEC/MODEL publication requirement that kept rows be concatenated in query order, so it is blocking under the requested criteria.

Non-blocking checks:

- `cutinv/halo.py` uses `rho_Q = (16, 31)` and `rho_E = (48, 36)`.
- `cutinv/halo.py` matches the `engineering/fast_update.py` walk on the reviewed point: neighboring records contribute `len(sequence) + 1`, and the returned halo excludes the seed set.
- `cutinv/records.py` parses accessions as the first whitespace-delimited FASTA header token, removes newline bytes from sequence storage, and defines identity as `(accession, SHA-256(sequence_without_newlines))`.
- `cutinv/plan.py` does not invent a default group count: callers must supply `g` or explicit ranges. It also validates caller-supplied shard boundaries rather than inventing the unresolved shard rule.
- `cutinv/publish.py` refuses before emitting a body when `tau != 0`.
- `cutinv/publish.py` otherwise applies the kept-row predicate as query in the group's primary query set and subject in `U_G`.

plan_publish_blocking_total: 1
