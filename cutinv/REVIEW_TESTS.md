# R6 Test Review: `tests/test_synthetic_rules.py`

Scope reviewed: `tests/test_synthetic_rules.py` against `SPEC.md` and the current implementations in `records.py`, `halo.py`, `plan.py`, `publish.py`, `contract.py`, `diamond.py`, `blast.py`, and `update.py`.

Not reviewed: `cli.py`, `check.py`, `discovery.py`, `replay.py`, `paper/`, or any other files.

Tests were not run.

## Blocking Findings

None.

## Coverage Against Required Implemented Rules

- Identity is asserted: accession is the first whitespace-delimited FASTA header token, newline bytes are removed from sequences, and `record_identity` returns `(accession, SHA-256(sequence_bytes_without_newlines))`.
- Halo radii are asserted: `RHO_Q == (16, 31)` and `RHO_E == (48, 36)`. The synthetic halo case exercises whole-record weight `len(sequence) + 1` and verifies seed exclusion.
- Caller-supplied `g` is asserted: `group_ranges` has no hidden default and `build_group_plans` refuses when neither `g` nor explicit ranges are supplied.
- Publication rules are asserted: rows are concatenated in supplied query order, context query/subject rows are not publishable, missing `query_order` refuses before row iteration, and nonzero `tau` refuses before row iteration.
- DIAMOND command rules are asserted: `theta*_nr` imports `THETA_NR`, `--algo 0` and `--dbsize L` are appended, and the argv validates under the DIAMOND contract.
- The five pre-search refusal reasons are asserted before subprocess execution: `command_outside_qualified_set`, `missing_pin`, `algorithm_not_double_indexed`, `block_count_not_one`, and `nonzero_tripwire_tau`. The subprocess mock is asserted not called in each case.
- DIAMOND post-run log rejection is asserted as `DiamondLogMismatch`, not `ContractRefusal`, for bad log facts.
- BLAST+ safe pins are asserted: `-dbsize L`, `-max_target_seqs M >= n`, `-num_threads 1`, alias `STATS_NSEQ n`, alias `MIN_SEQ_LENGTH`, `BATCH_SIZE=1`, and unsafe environment keys removed. The forbidden `-searchsp` and explicit `-comp_based_stats` flags are asserted refused.
- Update delta rules are asserted: a modified record appears in both `Delta-` and `Delta+`, with corresponding modified index sets and modified count.
- Update discovery reference set is asserted as `Delta+ union H(Delta+) union N(Delta-)`, with discovery and plan `dbsize` equal to full `L(E1)`.
- Old output rows are not treated as publishable bodies when candidate targets are derived.

## Prohibited Test Behavior Check

- The test does not run DIAMOND, BLAST+, or any subprocess. Its only subprocess reference is a mock used to assert the subprocess gate is not reached.
- The test does not treat a synthetic pass as O1 and does not make or imply a speed claim.
- The test does not invent CLI, check, replay, or external discovery results. Its discovery assertions are limited to the implemented pure `update.DiscoveryPlan` fields required by the S2b rule.

tests_blocking_total: 0
