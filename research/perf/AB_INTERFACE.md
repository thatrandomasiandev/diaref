# Interface between the replay seam and the metadata path

Committed before either workstream edits code. Schema-1 full selection stays the default. Frontier stays opt-in. `k>1` is not implemented in this round.

The two branches may not edit the same files. The shared contract is logical, not a byte format.

## Logical objects

A validated release is three parallel arrays, in file order, produced by the qualified normalization:

- `records`: `(identifier, header, sequence)` from `read_fasta_fast` as it exists today. Gzip is the case-sensitive suffix `.gz`. Decode is strict UTF-8. Split is `\n>`. An empty chunk is dropped. One leading `>` is stripped. The identifier is `header.split()[0]`. The sequence has `\n` removed and `\r` kept.
- `identities[i] = SHA-256(UTF-8(header + "\n" + sequence))`, the bytes `contract.entry_hash` returns today.
- `lengths[i] = len(sequence)`.

`check_records(..., hashes=False)` finishes before any digest is inserted. A repeated identifier is refused before a repeated digest. Empty identifiers, empty sequences, and an identifier that differs from `diamond_id(header)` are refused. Nothing in either workstream may reorder those checks to change which error wins.

Selection results are the sets from `ri_format.select_sets`: `delta`, `removed`, `n_rec`. Frontier is a different caller argument. It is not part of B’s first qualification.

Candidate state is the current `cand: dict[str, set[str]]`. Keys are query ids as they appear in the cache and in discovery rows. Values are subject ids. A key that is not in the query file is legal. A subject id that is not in the new release is not sanitized: `pos[s]` raises `KeyError`, and the update refuses. Do not drop that subject to force a match.

## Workstream A — files

Branch `replay-k1`. May edit only:

- `halo/replay_strategy.py` (new)
- `halo/test_replay_k1.py` (new)
- `halo/ri_update.py`, and only the replay reference-set construction
- `carc/replay/PROTOCOL.md`, `carc/replay/qualify.py`, `carc/jobs/replay_k1.sbatch` (new)

`replay_strategy.k1(new, qrecs, cand, *, before, after)` returns `used`, `keep_q`, `rep_idx`, and `rq_idx`.

- `used` is `{pos[s] for subjects in cand for s in subjects}` with `pos` the new-release id-to-index map. Every key in `cand` contributes its subjects, including keys absent from the query file.
- `keep_q` is the query indexes whose id is a key of `cand`.
- `rep_idx` and `rq_idx` are the current sorted unions with `halo(..., before, after)` on the original lists.
- `k != 1` raises `ContractError` and does not search. There is no second strategy.

`ri_update.update` builds `cand` exactly as it does now, then calls `k1`. Discovery, θ, `--dbsize`, thread counts, the filter, the tripwire, and publication stay in place. `selection="full"` stays the default.

The nonempty-reference / empty-primary case still reaches `if rep_idx:` and `check_preconditions`. A zero query-letter count refuses. The update publishes nothing as complete.

## Workstream B — files

Branch `meta-v2`. May create only:

- `halo/meta_v2.py`
- `halo/meta_update.py`
- `halo/test_meta_v2.py`
- `carc/meta/PROTOCOL.md`, `carc/meta/qualify.py`, `carc/jobs/meta_v2.sbatch`
- `research/perf/META_V2.md`

Do not edit `halo/ri_update.py`, `halo/ri_format.py`, `halo/replay_strategy.py`, `halo/contract.py`, `engineering/fast_update.py`, `halo/update.py`, or `nrec/nrec.py`.

Schema 2 is a new file identity, magic `HRIDX002`, `schema` integer 2. The schema-1 loader is unchanged and refuses this magic. The schema-2 loader refuses `HRIDX001`. Do not write schema-2 pins into a schema-1 file.

The schema-2 header names the source text of `meta_v2`’s own parser and hasher, plus the unmodified `diamond_id`, `check_records`, and `sigma`. A checksum of a schema-1 body is not evidence that schema 2 has the same meaning.

`meta_v2` may hash incrementally. The byte string is still UTF-8(header), the single byte `0x0A`, then UTF-8(sequence). It parses the captured buffer. It does not call a second read of a snapshot it just wrote, and it does not change `read_fasta_fast`.

One-time construction of a schema-2 index for the old release is setup. Its wall is reported separately. The update that is timed still reads and validates the new release and writes the next schema-2 index, then the existing crash-consistent marker sequence: provisional fsync, hash, rename m8, rename index, marker, `load_completed`, then `PUBLISHED`. `load_completed` may be a schema-2 function. It still refuses a missing or partial marker.

`meta_update` calls `ri_format.select_sets` on the logical arrays. It does not implement frontier and does not implement grouping. Search options stay `contract.THETA_NR` when the qualification driver passes that list.

## What integration will require later

A later merge may pass B’s logical arrays into A’s `k1`. That merge is not this round. Each branch qualifies against the qualified indexed artifacts and `halo.update`, not against the other branch.

O1, O8, and the undischarged global-dependency part of O6 stay open. Neither branch is a \(3\times\) claim.
