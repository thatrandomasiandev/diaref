# R6 BLAST+ Review

Scope reviewed: `/Users/joshuaterranova/Desktop/halo-executor/cutinv/blast.py` only, against `cutinv/SPEC.md` and the BLAST+ section of `research/paper2/MODEL.md`.

## Blocking Findings

None.

The module does not run BLAST+ or start any subprocess. It only builds and validates admitted command surfaces, alias text, and a safe environment helper.

## Blocking Gate Check

- `blastp` pins: satisfied. `theta_blast_safe_blastp_argv` emits `-dbsize L`, `-max_target_seqs M`, `-num_threads 1`, and validates `M >= n`. `validate_blast_argv` refuses absent or mismatched pins.
- `STATS_NSEQ n` and `MIN_SEQ_LENGTH min_full_reference_length`: satisfied at the alias validation boundary. `validate_blast_alias` requires exactly `DBLIST`, `STATS_NSEQ`, and `MIN_SEQ_LENGTH` in order, and checks both numeric pins against caller-supplied `n` and `min_seq_length`.
- `BATCH_SIZE=1`: satisfied for the environment helper. `theta_blast_safe_env` sets `BATCH_SIZE` to `1` and removes `ADAPTIVE_CBS`, `OLD_FSC`, and `BLAST_MT_QUERY_BATCH_SIZE`. This module has no subprocess call site where a search environment is consumed.
- `-searchsp` and explicit `-comp_based_stats`: satisfied. The validator rejects those flags explicitly, and the admitted BLAST+ flag set excludes any other spelling or invented flag.
- Missing pin or command outside the qualified set before subprocess: satisfied within this module. Invalid command names, missing required flags, repeated flags, invalid values, and non-admitted flags are refused before an argv is returned.
- Alias omission: satisfied. Omitting either `STATS_NSEQ` or `MIN_SEQ_LENGTH` changes the key list and is refused.
- Check/search separation and speed claims: satisfied for this file. There is no check command implementation, no search execution, and no speed-result claim.

## Non-Blocking Notes

- `MIN_SEQ_LENGTH` being the full-reference minimum is enforced by requiring the caller to supply the value and matching the alias against it. `blast.py` does not parse the reference itself, so full-reference provenance is a caller obligation rather than a blocker in this module.
- The environment pin is provided by `theta_blast_safe_env`; since this file deliberately does not run BLAST+, correct use by a search executor remains outside this review scope.

blast_blocking_total: 0
