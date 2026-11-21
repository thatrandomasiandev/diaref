R6 review of `cli.py`, `__main__.py`, `check.py`, `discovery.py`, and `replay.py` against `SPEC.md` sections 2, 3, 6, 7, and 8, plus the already-reviewed helper modules they call.

Findings:

- No blocking findings.

Blocking checks performed:

- Public CLI remains limited to `cutinv search`, `cutinv update`, and `cutinv check`; `--groups` is required for both `search` and `update`, and no default `g` is invented.
- Missing shard boundaries refuse as `missing_pin` before the command layer reads inputs or reaches discovery/replay subprocess launch paths; `discover_shards` also refuses when called without boundaries.
- DIAMOND discovery and replay construct `--algo 0` and `--dbsize L` through the reviewed DIAMOND builder, then gate search execution through `refuse_before_search`.
- BLAST+ discovery and replay use the reviewed safe BLAST+ builders and validators: `-dbsize L`, `-max_target_seqs n`, `-num_threads 1`, safe alias pins, `BATCH_SIZE=1`, no `-searchsp`, and no explicit `-comp_based_stats`.
- Replay is one search subprocess per planned query group; database-building subprocesses are separate setup steps and do not multiply replay searches.
- Publication refuses nonzero `tau` before emitting a body, and the publisher refuses groups with missing `query_order`.
- `cutinv check` is read-only with respect to search execution: it inspects manifests, command JSON, logs, aliases, group metadata, rows, and tabular bodies, and writes only `check.json`.
- Manifests written by the CLI state `development_exact_is_not_O1: true` and leave O1, the global-dependency part of O6, O8, and O9 open.
- I found no emitted speed claim in the reviewed entry points.

entry_blocking_total: 0
