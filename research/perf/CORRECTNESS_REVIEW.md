# Correctness review

Reviewed against the current functions in `halo/ri_update.py`, `halo/ri_format.py`, `halo/update.py`, `halo/contract.py`, `engineering/fast_update.py`, and `tare/pipeline/acts/replay_batch.py`. No update was run.

Schema-1 publication is `update_output.m8`, `release_index.idx`, and `completion.json`, with `PUBLISHED` only after `load_completed`. The indexed replay in `ri_update.update` is the qualified replay. `halo/update.py` uses the same halo, FASTA writer, filter, and tripwire refusal. `engineering/fast_update.update` writes the m8 without that refusal.

## What holds

Parser normalization, if it stays the body of `read_fasta_fast`, is: case-sensitive suffix `.gz`, `gzip.decompress`, strict UTF-8 `decode`, split on `\n>`, drop an empty chunk, strip one leading `>`, identifier `head.split()[0]`, header equal to the remainder of that line, sequence with `\n` removed and `\r` kept. `check_records(..., hashes=False)` still runs to completion before any digest is inserted, so an earlier duplicate digest and a later duplicate identifier still raise the identifier error. The digest loop still refuses a repeated entry hash. Cache provenance, the live old-file hash, and the old-index load order stay as they are. C4 and C5 do not rewrite them.

`entry_hash` is SHA-256 of UTF-8(`header + "\n" + sequence`) under the default strict UTF-8 encoder. Updating a SHA-256 from UTF-8(header), the single byte `0x0A`, and UTF-8(sequence) is the same digest, including for a non-ASCII header. That digest is bound to the normalized record `check_records` just accepted, not to the raw file. The source hash is the separate SHA-256 of the file bytes the parser is given. C1 keeps that split and keeps the query on `check_records(..., hashes=False)`.

The pack stores the digest `bind_records` already computed. It does not rebuild an entry digest from the identifier and the length. Those arrays do not contain the header or the sequence. The body hash is over the packed body. The file hash is over magic, header length, header, and that body. C2 binds those two hashes to the published image when the single read-back buffer is the buffer that is hashed and then walked, and when the pack-time body hash equals `hashlib.sha256` of that body. C2b is not part of the change, so the provisional walk, both uniqueness maps, `reference_n`, and the digest and length comparison stay. The marker order stays: m8 rename (`durable` becomes true), index rename, fsync and rename of `completion.json`, then `load_completed`, and only then `PUBLISHED`. `load_completed` still hashes the durable m8 and the durable index and still does not hash the marker.

Nothing in either design is specified to run before work-directory creation or after `status.json`. Skipping the provisional body rehash removes a check inside the publish slice. It does not move that check outside `T_complete`.

Grouping keeps each query's `C_q` in one group. `H_E` and `H_Q` are `halo` on the original new-release list and the original query list, with `(before, after) = (16, 32)`, and the caller unions the kept indexes back in. `halo` returns the neighbors only (`out - keep`), includes the record that crosses the radius, and stops at the ends of that original list. Both FASTA files go through `write_fasta` in increasing original index: `>{header}\n{sequence}\n`. Context-only rows are removed before the tripwire. A noncandidate whose subject is in that group's candidate union stays in the body and in the count. The total must be zero or the update refuses. For `k = 1` the filtered list is left in tool order. For `k > 1` the merge orders queries by original index and leaves each query's rows in that group's m8 order. A hit that exists only because the single database contained a subject outside `U_G` can change the body or the count; the design rejects that `k` when the comparison fails. `--dbsize` stays the full new-release letter sum on every group. Threads stay 8 on `makedb` and the `θ` value 2 on `blastp`. Groups are sequential.

`plan_batches` is not the cutter. Its sort key matches the stated key: rarest candidate by count, then id, then original position, empty candidate sets omitted. The closed form `T` and HMMER `-Z` stay out. `merge_bodies` stays out; calling it would keep its unknown-line bucket.

On a candidate map whose every key is a query id, `k = 1` is the current indexed replay: one group `G = keep_q`, reference set `used`, both halos, `P_q.faa`, `P_rep.faa`, `P_rep`, `P_rep.m8`, tmpdir `work`, the same precondition and log check, the same filter, and the same tripwire. The P3 count of 869 primary queries makes every slice for `k` in `{1, 2, 4, 8}` non-empty. Those sizes are arithmetic on 869, not a new measurement.

## Blocking findings

### B1. C1 changes two pinned sources

`source_pins` stores SHA-256 of `inspect.getsource` for `read_fasta_fast`, `entry_hash`, `diamond_id`, `check_records`, and `sigma`. `encode_index` writes those five strings into the schema-1 header. `_check_preamble` rejects a header whose strings differ from the running functions. That comparison runs on `I0.idx` before scan, and again on the provisional index.

C1's execution shape edits both pinned bodies. `read_fasta_fast` today reads a path; parsing the buffer `capture` already hashed means that function no longer has this source. `entry_hash` today hashes one concatenated string; the incremental update is a different source. Either edit changes the header of every newly encoded index and makes `load_index` reject the current `I0.idx`. The file can stay 36,900,867 bytes, because a pin is always 64 hex characters. The header bytes and `next_index_sha256` still change. Schema remains 1, so this is not the schema-2 case. The sentence that existing indexes must keep loading is attached to that other case and does not cover C1.

Digest equality does not catch it. Incremental `entry_hash` can match today's digest while `src_entry_hash` changes. A same-tree comparison of the new packer with the new `encode_index` matches itself, pins included. The pre-change sentence in the oracle would reject the file, and the design never says that the five source texts are why. Grouping's `k = 1` list is `P_q.faa`, `P_rep.faa`, the raw replay m8, the filtered body, and the tripwire. It does not include the index. A combined run can match that list and publish a different `release_index.idx`. The load of `I0.idx` fails first, so the grouped replay does not run.

There is no schema-1 way to delete the path read inside `read_fasta_fast` or the concatenation inside `entry_hash` and keep those pins. A second parser or a second hasher left outside the pinned functions would keep the hex strings and would record functions that did not parse the release and did not compute the digests.

### B2. k = 1 omits candidate keys that are not query ids

The current reference set is every subject in `cand`, then the halo of those indexes:

```219:222:halo/ri_update.py
            used = {pos[s] for ss in cand.values() for s in ss}
            used_names = {new[i][0] for i in used}
            qnames = [r[0] for r in qrecs]
            keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
```

The cache loop and the discovery loop add `(q, s)` without requiring `q` to appear in `qnames`. `keep_q` is only query-file ids. `halo/update.py` builds `U` and `keep_q` the same way.

The grouping formula takes `A` from the query file, partitions `A`, and sets `U_G` to the union of `C_q` for `q` in the group. At `k = 1` that union is the subjects of query-file ids only. Subjects whose only `cand` key is outside the query file are in `used` and in `used_names`, and `halo(new, used, 16, 32)` walks from them. They are absent from `U_G`, `D_G`, and the reference halo. `P_q.faa` can still match. `P_rep.faa`, the raw m8, the filtered body, and the tripwire can all differ.

The search guard is the reference set, not the primary-query set:

```230:233:halo/ri_update.py
        if rep_idx:
            C.check_preconditions(
                sum(len(new[i][2]) for i in rep_idx), sum(len(qrecs[i][2]) for i in rq_idx), "replay",
            )
```

If `used` is non-empty and `keep_q` is empty, `rep_idx` is non-empty and the query letter sum is 0. `check_preconditions` raises, and the update refuses before either rename. The design does not search an empty slice of `A`. The merged body is empty, the tripwire is 0, and the existing publication path then publishes that empty m8 and the next index. That drops the refusal and publishes bytes the qualified path does not publish.

The stated `k = 1` comparison is one map from the current assembly. It does not include a `cand` key absent from the query ids. On the 869-query map the files can match while this fork stays in the formula. Adding a refusal for such a key would also be a new refusal. The qualified path accepts the key and puts its subjects in the reference set.

## Non-blocking findings

1. `U_G` is described as ids and then as indexes. The filter in the qualified path compares `qseqid` and `sseqid` with `cq` and `used_names`. `halo` and `write_fasta` take original indexes. A literal `sseqid in U_G` after the index mapping drops every row. The `k = 1` file comparison would fail on a normal map.

2. The duplicate-primary-query refusal is in the merge paragraph. "Output" earlier names each group's m8. A check on the raw m8 treats a primary query pulled in by another group's `H_Q` as a broken partition. That overlap is ordinary halo membership. The refusal belongs on rows that survived the context filter.

3. The repeated-traversal table calls the identifier UTF-8 in `_pack_body` a second encode. `_pack_body` encodes each identifier once. `entry_hash` encodes the full header, a newline, and the sequence. Those are different byte strings. The pack still has to write the identifier.

4. "Sequence newlines removed" is `replace("\n", "")`. Carriage return stays in the header and the sequence, and it stays in the entry digest. The listed record fixture is gzip-by-suffix, an interior newline, and an `ID_DELIMITERS` header.

5. The equivalence list calls `load_index` on the finished file. That function still rehashes the body. C2's skip runs on the provisional read when the header matches the pack-time hash and the file hash matched. A direct `load_index` call does not take the skip. `load_completed` will not replace it; it checks the whole-file hash.

6. `S(k)` adds replay `makedb`, replay `blastp`, and the merge. Planning and the per-group filter are reported beside it. Discovery stays out of the score. Per-group `write_fasta`, `check_preconditions`, and `check_log` are not in the adoption rule. Duplicated sequences make those walls grow with `k`. A smaller `S(k)` can sit inside a larger complete update. This is accounting. It is not a move of those steps outside `T_complete`.

7. `engineering/fast_update.update` writes `update_output.m8` when the tripwire is non-zero. `ri_update.update` and `halo/update.py` refuse before the durable rename. The experiment is the indexed refusal.

## What the combined plan must state

- C1 does not change the source text of `read_fasta_fast`, `entry_hash`, `diamond_id`, `check_records`, or `sigma`. The path read inside `read_fasta_fast` and the concatenation inside `entry_hash` therefore stay. A buffer parser or an incremental hasher that is not those functions is a provenance break. A source edit is not a schema-1 change: `I0.idx` must still load, and the five pin strings in the new index must equal the pins of the unmodified functions. Digest equality is not that test. The reference index bytes, `body_sha256`, and file hash are the current `encode_index` output, including those pins, computed before either design replaces it. The new packer agreeing with itself is not the oracle. The body-hash mismatch fixture runs through the provisional read that C2 would skip, and a mismatch still raises before either rename.

- The reference set is every subject in `cand`, including a key that is not a query id. `k = 1` builds the reference halo from that set and uses `if rep_idx` for the precondition. An empty primary-query group with a non-empty reference set still refuses on query letters. The plan keeps those subjects. It does not add a refusal the qualified path lacks. The `k = 1` gate includes a cache row, and a discovery row, whose query id is absent from the query file.

- One update has one publication gate. It includes the grouping files and the index file, `body_sha256`, `next_index_sha256`, the marker, the m8 bytes, and the tripwire. Grouping's file list alone does not see a header-pin change. `k = 1` is the only replay that can be compared with the single indexed build and search. `k > 1` is a separate arm. Metadata's stage boundaries are the `k = 1` arm.

- `S(k)` stays an experiment score. Planning, both filters, every `write_fasta`, both precondition checks, both log checks, discovery, and publication remain inside `T_complete`, before `durable` becomes true, on the exception path that discards provisionals. The adoption rule counts the per-group FASTA, precondition, and log walls, or it refuses to treat `S(k)` as the complete-update cost. No qualified check moves ahead of work-directory creation or after `status.json`.

- Filter membership uses query ids and subject ids. Halo and FASTA order use original indexes on the original lists. Each `C_q` stays in one group. Context rows are removed first, including a primary query of another group brought in by `H_Q`. The duplicate-primary-query refusal sees only rows that survived that filter. Tripwire rows stay in the merged body. `tau0` is that total, and all five predicates are still true before the m8 rename. Merged rows are the terminator-free strings the current filter produces; publication adds one `\n` per row. `--dbsize` remains the full new-release letter sum.
