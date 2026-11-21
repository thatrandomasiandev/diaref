# Review of `cutinv/update.py`

Scope: R6 review of only `/Users/joshuaterranova/Desktop/halo-executor/cutinv/update.py` against `cutinv/SPEC.md`, the incremental section of `research/paper2/MODEL.md`, and section 0.4 of `Continuation to TARE/research/PATH_FORWARD.md`.

## Blocking Findings

No blocking findings.

The checked blocking points pass in `update.py`:

- Identity is computed as `(accession, SHA-256(sequence_bytes_without_newlines))` in `record_identity`, with FASTA parsing using the first whitespace-delimited header token.
- Modified records are included in both `Delta-` and `Delta+` because deltas are identity-set differences, and modified accessions are also reported through `modified_minus` and `modified_plus`.
- Reference discovery is planned on `Delta+ union H_E(Delta+) union N_E1(Delta-)`.
- Changed queries, plus unchanged queries inside `H_Q(changed_query_indices)`, are assigned to full discovery against all of `E1`.
- The source radii are `rho_Q = (16, 31)` and `rho_E = (48, 36)`, and `letter_halo` counts whole-record walk lengths as `len(sequence) + 1`.
- `candidate_targets_from_outputs` parses old m8 output only into query/subject identifiers and does not preserve old row bytes as a publishable body.
- Discovery and replay plans carry `dbsize = L(E1)`, the full reference letter count of the release being searched.
- `tau != 0` is refused before plan construction through `refuse_before_search`, and `build_update_plan` also applies the same refusal before producing discovery or replay state.

## Notes

`update.py` is a pure planner and does not itself write run directories, command JSON, m8 bodies, or publication output. SPEC items that require the caller or executor to supply shard boundaries, run subprocesses, emit files, or publish group bodies are therefore not counted as blocking defects in this file.

update_blocking_total: 0
