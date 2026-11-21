# cutinv SPEC

Package name: `cutinv`.

System name: Cut-Invariant.

This file specifies the public contract for later implementation. It is not a run registration, not a speed claim, and not an O1/O6/O8/O9 discharge.

## 1. Source Mapping

The interface is mapped to `research/paper2/MODEL.md` as follows.

| `MODEL.md` item | `cutinv` interface requirement |
|---|---|
| Scope: Development EXACT is not O1; no speed claim | `cutinv` outputs must record `development_exact_is_not_O1: true` when reporting development comparisons. No command may emit a speed conclusion. |
| `theta_nr` definition | `cutinv.contract.THETA_NR` must be read from `halo/contract.py` `THETA_NR` and must not be retyped as a competing source of truth. The effective DIAMOND command is `theta*_nr = theta_nr + ["--algo", "0", "--dbsize", str(L)]`. |
| Letter pin `--dbsize L` | Every DIAMOND discovery and replay command must pass `--dbsize` equal to the full reference letter count `L` of the release being searched, not the subset letter count. |
| Source radii | DIAMOND query/reference halo radii are `rho_Q = (16, 31)` and `rho_E = (48, 36)`. BLAST+ subject halo uses the safe BLAST+ pilot rule only where explicitly selected. |
| Walk citation | The engineering walk is `engineering/fast_update.py` function `halo(entries, keep, before, after)`. Whole records are counted as `len(sequence) + 1`; the returned set excludes the seed set. |
| Discovery and grouping | Discovery is run on shards. Replay is one search per query group. Publication concatenates group outputs in query order; there is no sorting merge across processes. |
| Kept row predicate | A replay row is kept iff its query is in the primary group `G` and its subject is in `U_G`. A context query or context subject may influence scoring but cannot itself make a row publishable. |
| Proposition obligations | The implementation must report O1, the global-dependency part of O6, O8, and O9 as open. |
| BLAST+ restriction | BLAST+ is admitted only as `theta_blast_safe`: `-dbsize L`, `-max_target_seqs M` with `M >= n`, alias key `STATS_NSEQ n`, alias key `MIN_SEQ_LENGTH min_full_reference_length`, `-num_threads 1`, `BATCH_SIZE=1`, no `-searchsp`, no explicit `-comp_based_stats`, and no invented flags. |
| Refusal checks | Refusals listed in this spec happen before any search subprocess is started. Post-run log checks can only reject an already-run artifact, never repair it. |

## 2. Public CLI

The package exposes exactly these commands:

```text
cutinv search --engine diamond --query Q.faa --reference E.faa --out RUN_DIR --groups G
cutinv search --engine blast --query Q.faa --reference E.faa --out RUN_DIR --groups G
cutinv update --engine diamond --old-query Q0.faa --new-query Q1.faa --old-reference E0.faa --new-reference E1.faa --old-out OUT0.m8 --out RUN_DIR --groups G
cutinv check --run RUN_DIR
```

`cutinv check` verifies the contract on an existing run directory. It must not build databases, start DIAMOND, start BLAST+, discover targets, or replay groups.

Unresolved: whether `--groups G` is mandatory for `cutinv search` and `cutinv update`, or whether a default group count is allowed. `MODEL.md` defines the grouping rule but does not choose `g`.

## 3. Required Functions

Later modules must provide these names or an explicitly reviewed equivalent:

- `cutinv.contract.load_theta_nr() -> list[str]`: imports `halo/contract.py` and returns `THETA_NR`.
- `cutinv.contract.refuse_before_search(request: SearchRequest) -> None`: raises a refusal before any subprocess if the command is outside the qualified set.
- `cutinv.contract.validate_diamond_argv(argv: list[str], L: int) -> None`: verifies `theta*_nr`, `--algo 0`, and `--dbsize L`.
- `cutinv.contract.validate_blast_argv(argv: list[str], L: int, n: int) -> None`: verifies the safe BLAST+ pins.
- `cutinv.contract.validate_blast_alias(text: str, n: int, min_seq_length: int) -> None`: verifies exactly the safe alias keys required for the run.
- `cutinv.contract.check_diamond_log(log: str) -> dict`: requires `Algorithm: Double-indexed`, one query block, reference block `1/1`, block size `2000000000`, and target limit `unlimited`.
- `cutinv.records.read_fasta(path) -> list[Record]`: parses identifiers as the first whitespace-delimited header token and sequences with newline bytes removed.
- `cutinv.records.record_identity(record) -> tuple[str, str]`: returns `(accession, sha256(sequence_bytes_without_newlines))`.
- `cutinv.halo.letter_halo(records, seeds, before, after) -> set[int]`: delegates the letter walk semantics of `engineering/fast_update.py` `halo`.
- `cutinv.grouping.group_ranges(n_query: int, g: int) -> list[tuple[int, int]]`: contiguous cover; first groups are larger when `n_query` is not divisible by `g`.
- `cutinv.discovery.discover_shards(...) -> DiscoveryIndex`: runs shard discovery and builds `U_q`.
- `cutinv.replay.replay_group(...) -> GroupReplay`: runs exactly one replay subprocess for one group.
- `cutinv.publish.publish_groups(groups) -> bytes`: concatenates kept group rows in query order.
- `cutinv.check.check_run(run_dir) -> CheckReport`: verifies a completed or partial run without searching.

## 4. DIAMOND Contract

Qualified DIAMOND command shape:

```text
diamond blastp --db DB --query QUERY --out OUT
  --min-score 40 -k 0 --motif-masking 0 -b 2.0
  --comp-based-stats 1 --threads 2
  --outfmt 6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore
  --no-ranking --algo 0 --dbsize L
```

The order may differ only where DIAMOND treats flags equivalently, but the normalized argv recorded in `commands/*.json` must match the same option multiset.

Pre-search refusals:

- `refusal.command_outside_qualified_set`: command is not DIAMOND `blastp` under `theta*_nr` or BLAST+ under `theta_blast_safe`.
- `refusal.missing_pin`: `--dbsize L` is absent or not the counted full reference `L`.
- `refusal.algorithm_not_double_indexed`: DIAMOND does not explicitly request `--algo 0`.
- `refusal.block_count_not_one`: counted query or reference letters violate the one-block contract before the run can be admitted.
- `refusal.nonzero_tripwire_tau`: a requested publication has stored `tau != 0`; publication must refuse rather than emit a body.

Post-run DIAMOND log verification:

- every log must contain `Algorithm: Double-indexed`;
- query blocks must be exactly `[1]`;
- reference blocks must be exactly `[(1, 1)]`;
- block size must be `2000000000`;
- target limit must be `unlimited`.

## 5. BLAST+ Safe Contract

Qualified BLAST+ command shape:

```text
blastp -db DB -query QUERY -out OUT
  -outfmt "6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore"
  -num_threads 1 -dbsize L -max_target_seqs M
```

where `M >= n`, and the safe pilot uses `M = n`.

The process environment must set `BATCH_SIZE=1` and unset `ADAPTIVE_CBS`, `OLD_FSC`, and `BLAST_MT_QUERY_BATCH_SIZE`.

Safe protein alias files must contain:

```text
DBLIST ...
STATS_NSEQ n
MIN_SEQ_LENGTH min_full_reference_length
```

`MIN_SEQ_LENGTH` is the minimum sequence length of the full reference, not of the subset. The implementation must not pass `-searchsp`, must not pass explicit `-comp_based_stats`, and must not invent additional safety flags.

## 6. Search Execution

`cutinv search` constructs a candidate for one ordered query file `Q` against one ordered reference file `E`.

1. Count `n = |E|` and `L = sum(len(sequence) for E)`.
2. Validate the selected engine contract before search.
3. Split `E` into discovery shards. The shard partition rule is unresolved unless a caller supplies explicit shard boundaries.
4. Run discovery on each shard. For DIAMOND, each shard reference is augmented by `rho_E = (48, 36)` and each discovery query context follows `rho_Q = (16, 31)` when the query side is context-expanded. For BLAST+, use only the safe BLAST+ subject-halo rule defined by its protocol.
5. For each query, collect discovered subject ids into `U_q`.
6. Partition queries by `group_ranges(|Q|, g)`.
7. For each group `G`, set `U_G = union(U_q for q in G)`, run one replay for that group, and keep only rows whose query is in `G` and whose subject is in `U_G`.
8. Concatenate kept rows in increasing group/query order into `published.m8`.

The command must write these files:

```text
RUN_DIR/manifest.json
RUN_DIR/commands/discovery-*.json
RUN_DIR/commands/replay-*.json
RUN_DIR/logs/discovery-*.stderr.txt
RUN_DIR/logs/replay-*.stderr.txt
RUN_DIR/discovery/subjects.json
RUN_DIR/replay/groups.json
RUN_DIR/published.m8
RUN_DIR/check.json
```

Unresolved: `MODEL.md` does not specify a universal shard partition format, shard count, or default `g`.

## 7. Incremental Update Execution

`cutinv update` constructs the S2b-style candidate for `(Q0, E0) -> (Q1, E1)`.

Identity is `(accession, SHA-256(sequence_bytes_without_newlines))`.

Reference deltas:

- `Delta-`: indices in `E0` whose identity is absent from `E1`;
- `Delta+`: indices in `E1` whose identity is absent from `E0`;
- a modified record, same accession and different sequence hash, is in both `Delta-` and `Delta+`;
- a pure deletion is in `Delta-` only;
- a pure addition is in `Delta+` only.

The update manifest must include:

```json
{
  "delta_plus_count": 0,
  "delta_minus_count": 0,
  "modified_record_count": 0,
  "H_delta_plus_count": 0,
  "N_delta_minus_count": 0
}
```

Use actual values, not zero placeholders.

Neighborhoods:

- `H_E(Delta+) = fast_update.halo(E1, Delta+, 48, 36)` for the S2b update rule on the reference axis.
- `N_E1(Delta-)` maps each deletion site from `E0` into `E1` at the nearest following position after the nearest preceding retained accession, or index `0` if no retained accession precedes it; it then takes the record interval `(mapped - 48, mapped + 36]`, clipped to `E1`, using record counts.
- Query-axis changes use the same identity rule. Changed query indices are added or modified queries in `Q1`; `DeltaQ` is those changed queries plus unchanged queries in `H_Q(changed_query_indices)`.
- `H_Q(S) = fast_update.halo(Q1, S, 16, 31)` for query-axis context where the grouped replay needs query neighbors.

Discovery:

- For `q in Q1 \ DeltaQ`, discovery searches `Q1 \ DeltaQ` against `Delta+ union H_E(Delta+) union N_E1(Delta-)`, with `--dbsize L(E1)`.
- For `q in DeltaQ`, full discovery searches `DeltaQ` against `E1`, with `--dbsize L(E1)`.
- Empty query files or empty reference files produce empty discovery bodies and must not start a search.

Candidates:

- For `q in Q1 \ DeltaQ`, `U_q = targets_q(Out(Q0,E0)) intersect ids(E1) union targets_q(subset_discovery)`.
- For `q in DeltaQ`, `U_q = targets_q(full_discovery_against_E1)`.
- No output row may be copied from `Out(Q0,E0)`.

Replay and publication:

- Partition `Q1` with `group_ranges`.
- For each group `G`, run exactly one replay on `G union H_Q(G)` against `U_G union H_E(U_G)`.
- `H_Q` is the query letter walk at `rho_Q = (16, 31)`.
- `H_E` is the reference letter walk at `rho_E = (48, 36)`.
- Keep only rows whose query is in `G` and whose subject is in `U_G`.
- Concatenate group bodies in group order into `published.m8`.
- Refuse publication when `tau != 0`.

`cutinv update` must write all `search` files plus:

```text
RUN_DIR/delta/reference.json
RUN_DIR/delta/query.json
RUN_DIR/discovery/subset.m8
RUN_DIR/discovery/full-deltaq.m8
RUN_DIR/replay/candidate.m8
```

## 8. Check Command

`cutinv check --run RUN_DIR` verifies, without searching:

- argv shapes and pins in `commands/*.json`;
- DIAMOND logs contain `Algorithm: Double-indexed` and the one-block facts;
- BLAST+ aliases contain `STATS_NSEQ` and `MIN_SEQ_LENGTH` pins where BLAST+ was used;
- group ranges are contiguous and ordered;
- every kept row has query in its group and subject in `U_G`;
- `tau == 0`;
- required files are present and canonical newline-terminated tabular bodies;
- `manifest.json` states O1, the global-dependency part of O6, O8, and O9 as open.

It writes only:

```text
RUN_DIR/check.json
```

`check.json` must contain `status: "pass"` or `status: "refused"` and an array of refusal or verification reasons.

## 9. Open Obligations and Non-Claims

The implementation must state these as open:

- O1: bounded locality at the source radii.
- O6: the global-dependency part of completeness of source enumeration.
- O8: determinism.
- O9: group-candidate completeness.

Development EXACT is not O1. A self-check is not a pass. A completed exploratory run is not a pass. `--dbsize` pins `L`; it does not select the algorithm. There is no speed claim.

## 10. Unresolved Items

- `research/PATH_FORWARD.md` section 0.4 was requested as an input, but no `PATH_FORWARD.md` file exists under `/Users/joshuaterranova/Desktop/halo-executor/research/` in this checkout. The S2b rule above is therefore taken from `research/phase2/S2B_DESIGN.md` and `research/paper2/MODEL.md`.
- `MODEL.md` does not choose a default group count `g`.
- `MODEL.md` does not define a universal shard partition format, shard count, or default shard boundaries.
- `MODEL.md` does not decide the exact JSON schema beyond the required fields listed here.
- `MODEL.md` does not specify whether `cutinv search` must compute a stock comparison body; this spec requires only the candidate and contract check unless an implementation later adds a reviewed comparison mode.
