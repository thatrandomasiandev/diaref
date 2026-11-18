# Metadata design

Design for the indexed update’s scanning, validation, index encoding, writing, and publication. The times are the three minimal runs of job 14328870 (`carc/perf/P3_RESULT.md`, `carc/perf/results/p3-14328870.json`). Job 14327132 is unused: a constructed tail made its commit residual identically zero. The detailed pass is diagnostic. Its `T_U` is 25.101 s above the minimal median, and its provisional `load_index` wall of 3.770 s is already larger than either stable next-index slice.

The functions named below are the ones in `halo/ri_update.py`, `halo/ri_format.py`, `halo/update.py`, `halo/contract.py`, and `engineering/fast_update.py`. Query grouping is out of scope. This design claims no end-to-end improvement. Schema stays 1.

On one shared-node run, frontier selection is 0.484 s and full selection is 1.813 s (`carc/frontier/RESULT.md`). That pair is a selector wall on that run. It is not an end-to-end result, and it is not a P3 measurement. P3 selection is the 1.71–1.75 s bucket below. This design does not retune it.

## Measured bounds

`T_complete` is the wall around `update()`, from the work-directory creation through `status.json`. The target 7.308 s is scored on `T_complete`. `T_U` (`total_s`) stops before `status.json`. On the three minimal runs that gap is 0.170 s, 0.172 s, and 0.173 s.

The median of the three minimal complete walls is 16.229 s (the middle value: 16.229, 20.532, 16.111). The median `T_U` is 16.059 s. Component medians are not added. Any sum below is arithmetic on the median repetition (the 16.229 s run), not a predicted runtime.

| Bucket | Three minimal runs (s) | Stable size used here |
|---|---|---|
| validation/load | 1.017, 1.015, 1.021 | 1.02 s |
| scan | 2.858, 2.908, 2.886 | 2.86–2.91 s |
| selection | 1.725, 1.713, 1.750 | 1.71–1.75 s, untouched |
| replay search `s_r` | 4.611, 4.628, 4.640 | 4.61–4.64 s, untouched |
| filter/output | 0.792, 0.563, 0.534 | see the m8 slice |
| next index | 1.844, 5.448, 1.671 | 1.67 s and 1.84 s |
| commit | 0.286, 1.112, 0.498 | 0.29 s and 0.50 s |
| epsilon | 0.204, 0.291, 0.206 | 0.20–0.29 s, unassigned |

The 5.448 s next-index slice and the 1.112 s commit are the same shared-disk repetition. They are not the stable cost of encoding or of the marker. Replay stayed at 4.61–4.64 s on that repetition.

Epsilon is `T_U` minus the sum of the timed spans. `unassigned_s` is 0 inside the stage window. Adding epsilon back to the category sum is an identity. The profile places the snap path before `load`, and the status dict after `publish` and before `total_s`, in that unsplit window. This design assigns no change to epsilon.

On the counting pass, which is not the median: 575,748 `entry_hash` calls, 2 parses, 1 gzip decompress, 1 `encode_index`, 2 `load_index`, 3 fsyncs, 3 renames, 1 completion check. The new release was read twice, 93,801,562 bytes each time. The new index was read three times (`release_index.provisional` twice, `release_index.idx` once; 36,900,867 bytes each). The old index read is `I0.idx`, 36,827,933 bytes, inside validation/load.

On the detailed pass the five publication file readbacks plus the body hash inside the provisional load sum to 0.084 s: provisional index 0.025 s, completed index 0.025 s, index body 0.020 s, provisional m8 0.006 s, completed m8 0.006 s, provisional marker 0.0004 s. Those durations are not a remeasurement of the minimal runs. The separate detailed hashes of the DIAMOND binary (0.012 s), the cache m8 (0.006 s), and the old FASTA (0.064 s) sit in validation/load and are required provenance reads. The detailed validation/load wall is 3.933 s, so those three figures are not a fraction of the minimal 1.02 s.

The publish stage on the minimal runs splits into an m8 slice (0.666 s, 0.438 s, 0.410 s), a next-index slice (1.834 s, 5.437 s, 1.660 s), a commit slice (0.286 s, 1.112 s, 0.498 s), and about 0.011 s after `load_completed`. The next-index and commit categories match those slices. The 5.437 s slice is the outlier already excluded.

A sub-span at or below 0.30 s is below the largest unassigned epsilon (0.291 s). This design treats that as too small to rewrite against.

## What stays inside complete-update latency

All of the following stay inside `T_complete`. None of them is moved ahead of the timer or after `status.json`.

| Work | Owner | Where it sits |
|---|---|---|
| Directory creation, then binary, θ, cache, and old-file checks | `ri_update.update` | before and inside `S("load")` |
| Old-index load | `ri_format.load_index` | `S("load")`, validation/load |
| New-release read, hash, parse, identifier checks, entry hashes | `ri_format.capture`, `ri_format.bind_records` | `S("scan")` |
| Query read and snapshot | `ri_format.capture` | `S("query")` |
| Next-index bytes, provisional write, validation | `ri_format.encode_index`, `ri_update.update` | `S("publish")`, next-index slice |
| m8 bytes and provisional write | `ri_update.update` | `S("publish")`, m8 slice |
| Renames, marker, `load_completed` | `ri_update.update`, `ri_update.load_completed` | `S("publish")`, commit slice |
| `status.json` | `ri_update.update`, after `total_s` | the 0.170–0.173 s outside `T_U` |

Selection, both DIAMOND builds, both searches, and both filters stay inside the same wall. They are not redesigned here. On the median repetition the rest of the wall after replay search is 11.618 s, already above 7.308 s.

## Current dataflow

### Load and source validation

`ri_update.update` in `S("load")`:

1. `update.sha256` reads the DIAMOND binary and hashes it. θ must be one of `contract.CONFIGS`. `cache_meta` must carry that binary hash and that θ.
2. `update.sha256` reads the cache m8. The digest must equal `cache_meta["cache_sha256"]`. `contract.verify_facts` checks the recorded stock layout.
3. `update.sha256` reads `old_fasta`. That read is the live source hash. It is not a parse. The digest must equal `cache_meta["reference_sha256"]`, and the `.gz` suffix flag is taken from the path.
4. `ri_format.load_index` reads `I0.idx`. `_header_dict` checks magic and the header frame. `_check_preamble` checks kind, schema 1, radii `[16, 32]`, `identity_rule`, a string `parser_rule`, the five `source_pins` against `inspect.getsource` of the running functions, the live source hash, the suffix flag, and `n`. The body is then hashed and compared with `body_sha256`. `_walk` decodes every identifier, checks `diamond_id`, and checks a positive length. `_unique` refuses a repeated identifier. A second `_unique` refuses a repeated digest and becomes `pos`. `reference_n` must equal `n`. A failed load does not parse the old FASTA.

`source_pins` runs again on the provisional load and once inside `encode_index`.

### New-release processing

`ri_update.update` in `S("scan")`, on the 575,748-record release:

1. `ri_format.capture` reads 93,801,562 bytes, hashes those bytes, writes `snap/new` plus the original suffix, and calls `fast_update.read_fasta_fast` on that snapshot.
2. `read_fasta_fast` reads the same 93,801,562 bytes again, gunzips because the suffix is `.gz` (the one decompress on the counting pass), decodes UTF-8, splits on `\n>`, and for each record stores the first whitespace token, the full header line, and the sequence with newlines removed.
3. `ri_format.bind_records` calls `contract.check_records(..., hashes=False)`. That pass refuses an empty identifier, an identifier that differs from `diamond_id(header)`, an empty sequence, or a repeated identifier. Identifiers are finished before any digest is inserted.
4. A second loop calls `contract.entry_hash`: `sha256((header + "\n" + seq).encode()).digest()`. A repeated digest is refused. The returned arrays are the identifier strings, the 32-byte digests, and `len(seq)` for each record. Those arrays are the logical next index. `build_index` is not called.

The query stage repeats `capture` for a 392,701-byte FASTA, checks `query_sha256`, and calls `check_records(..., hashes=False)`. Its minimal stage is about 0.018 s. Discovery search reads the query snapshot. The new-release snapshot has no later reader in `ri_update.update`.

### Index encoding

`ri_format.encode_index` in the publish stage, after both searches:

1. `_pack_body` checks equal array lengths, encodes every identifier as UTF-8 again, and appends `digest || uint32le(nbytes) || id_bytes || uint64le(length)` through a `bytearray`. It returns `bytes(out)`, a full copy of the body.
2. The body is hashed. The header dict (kind, schema 1, source hash, suffix flag, parser rule, identity rule, radii, `n`, `body_sha256`, five source pins) is serialized with sorted keys and ASCII separators.
3. The return value concatenates magic, the header length, the header, and the body. That concatenation copies the body again.
4. The caller hashes that blob. The hash is `next_index_sha256`.

### Writing

Subset FASTAs go through `fast_update.write_fasta`, which builds one string of `>{header}\n{sequence}\n` and writes it. Both writes share `S("write")`. On the minimal runs that stage is 0.127–0.134 s. Discovery writes 42,417 entries; replay writes 92,582.

The m8 payload is `"".join(r + "\n" for r in rows).encode("utf-8")`, then a memory hash, then `_fsync_write` of `update_output.provisional.m8`. The m8 slice is 0.410 s, 0.438 s, and 0.666 s.

### Durable publication

Still inside `S("publish")`, in order:

1. fsync the provisional m8. `update.sha256` rereads it and must equal the memory hash.
2. fsync the provisional index. `update.sha256` rereads it and must equal the memory hash of the blob.
3. `load_index` rereads the provisional index, rehashes the body, walks every record, repeats both uniqueness checks, and requires `identities == new_digests` and `lengths == new_lengths`. `reference_n` is `len(new_ids)`.
4. The tripwire must be 0. All five predicates must already be true.
5. `os.replace` publishes the m8. `durable` becomes true at this replace.
6. `os.replace` publishes the index.
7. The marker `completion.json` records schema 1, the m8 name and hash, and the index name and hash. Those bytes are hashed, fsynced as `completion.provisional`, reread, and replaced onto `completion.json`.
8. `load_completed` reads the marker, checks kind and schema 1, and hashes the durable m8 and the durable index. `PUBLISHED` is set only after that call returns.

A crash before the marker replace leaves no acceptable marker. `load_completed` is the check a later open repeats. The three counting-pass reads of the new index are steps 2, 3, and 8.

## Repeated traversals and copies

New release, 575,748 records, inside scan and publish:

| Pass | Owner | What is copied |
|---|---|---|
| Read and hash | `capture` | the 93,801,562-byte gzip buffer |
| Snapshot write, then read | `capture`, `read_fasta_fast` | the same gzip bytes again |
| Decompress, decode, split, newline strip | `read_fasta_fast` | decompressed bytes, one text, per-record strings |
| Identifier pass | `check_records` | `diamond_id` scans each header |
| Entry-hash pass | `entry_hash` via `bind_records` | `header + "\n" + seq`, then its UTF-8 bytes, per record |
| Body pack | `_pack_body` | UTF-8 of each id again; `bytes(out)` copies the body |
| Blob assembly and hash | `encode_index`, caller | another body-sized concatenation, then a hash of it |
| Provisional file hash | `update.sha256` | a read of the file just written |
| Provisional load | `load_index` | another read, another body hash, UTF-8 decode of every id, two uniqueness maps, then list equality |

The old index repeats the load walk, the body hash, and both uniqueness maps once, over the indexed old release. The old FASTA is hashed and not walked.

`entry_hash` runs once per new record and not on the query (`query_entry_hash` is 0). The counting pass’s 575,748 calls are that one loop.

## Readbacks

| Readback | Execution point | Decision |
|---|---|---|
| Second read of the new release | `read_fasta_fast` on the snapshot, inside scan | Redundant with the buffer `capture` already hashed. The parser must consume those bytes. The file reread is not a durability check. |
| New-release snapshot write | `capture(..., "new")` | No later reader in `ri_update.update`. Query snapshot stays: discovery search opens it. |
| `sha256` of `update_output.provisional.m8` | publish, before the m8 replace | Required pre-rename binding. `durable` becomes true on that replace. The memory hash has not observed the file. |
| `sha256` of `release_index.provisional` | publish, before the index replace | Required pre-rename binding of `next_index_sha256` to the file. Today it is a separate read from `load_index`. |
| Body hash inside provisional `load_index` | `_load_index`, after the preamble | Redundant once the file hash equals the blob hash and the header carries the body hash computed from that blob. A file-hash match already fixes the body bytes. |
| `sha256` of `completion.provisional` | commit, 277 bytes | Keeps the marker’s pre-rename check. `load_completed` parses the marker and does not hash it. |
| `load_completed` hashes of the durable m8 and the durable index | after the marker replace | Required. This is the crash-consistent readback. The marker stores hashes; a later open recomputes them from the durable paths. Rename does not make the earlier memory hash observe the durable names. |
| `load_completed` read of `completion.json` | same call | Required. It is the existence and schema check for the marker. |
| Old FASTA hash, cache hash, binary hash | `S("load")` | Required source binding and cache provenance. Each file is read once for that purpose. |

A memory hash of a buffer still in hand is redundant with a second memory hash of that same buffer. It is not redundant with a hash of a file. The provisional file hash and the `load_completed` file hash observe the same bytes if the replace preserves them. Both stay: the first binds the hash before the name is published, and the second is what the marker protocol repeats after the name is published. The removable duplicate is the second provisional **read** of the index (file hash, then `load_index`), not either check.

## Changes

### C1. Parse the hashed new-release buffer, and hash each entry without a concatenated string

- **Bucket.** Scan, 2.86–2.91 s on every minimal run.
- **Owner and point.** `ri_format.capture` and `fast_update.read_fasta_fast`, called from `ri_update.update` inside `S("scan")`. The hash function is `contract.entry_hash`, called from `ri_format.bind_records` after `check_records` returns.
- **Assurance that stays.** Parser normalization stays the body of `read_fasta_fast`: gzip by case-sensitive suffix, UTF-8, split on `\n>`, identifier equals the first whitespace token, sequence newlines removed, entry hash over the full header line. `check_records(..., hashes=False)` still finishes identifier uniqueness, `diamond_id` equality, and the empty-sequence refusal before any digest is inserted. The digest loop still refuses a repeated entry hash. The source hash is still SHA-256 of the bytes the parser receives. Cache provenance is untouched. The query snapshot is still written, because discovery search takes that path.
- **Work that stays.** One read of 93,801,562 bytes, one gzip decompress, one UTF-8 normalization, the identifier pass, and 575,748 SHA-256 entry hashes of the normalized header and sequence. Sequence strings stay, because the subset FASTA writer and the letter sums read them.
- **Unmeasured target.** The removable copies inside the 2.86–2.91 s scan: the second read, the unused snapshot write, the `header + "\n" + seq` string, and the extra UTF-8 buffer that string produces. **Unmeasured.** Bounded by the whole scan. Job 14328870 does not split it. The detailed nested times (entry hash 1.778 s, `read_fasta_fast` 2.567 s, gzip 0.528 s, scan 7.803 s) are not that split.
- **Reject if.** On three new minimal runs the scan values still overlap 2.858–2.908 s, or the removed read and the removed concatenation are each at or below 0.30 s. Also reject if any record, digest, or length differs from `capture` plus `bind_records` on the qualified new release.

Execution shape. `read_fasta_fast(path)` reads the file and calls one parser on `(bytes, suffix)`. `capture` of the new release hashes the buffer it just read and calls that same parser on the buffer. It does not write `snap/new.gz`. `entry_hash` updates SHA-256 from the UTF-8 of the header, a single `\n` byte, and the UTF-8 of the sequence, and returns the digest. That is the same byte string as `(header + "\n" + seq).encode()`.

The two-phase order stays. A file with an early duplicate digest and a later duplicate identifier still raises the identifier error. Fusing those phases would change which refusal wins. The hash phase already consumes the validated record list; the shared state is that list, not a second parse.

### C2. One schema-1 serialization, hashed while it is packed, validated from one provisional read

- **Bucket.** Next index. The stable slices are 1.671 s and 1.844 s. The 5.448 s slice is outside this target.
- **Owner and point.** `ri_format._pack_body` and `ri_format.encode_index`, called from `ri_update.update` inside `S("publish")`, after the provisional m8 hash check and before the predicates. The same stage’s `update.sha256(prov_idx)` and `ri_format.load_index(prov_idx, ...)` become one read.
- **Assurance that stays.** Schema 1 layout stays: magic `HRIDX001`, uint32 header length, the sorted-key header, then `digest || uint32le(id_bytes) || id || uint64le(length)` per record. `body_sha256` still covers the body. `next_index_sha256` still covers the file image. Source hash and suffix flag still come from the scan’s `capture`. `source_pins` still record the running parser, `entry_hash`, `diamond_id`, `check_records`, and `sigma`. Identifier and digest uniqueness for the release still happen in `bind_records` before packing. The provisional file is still fsynced before it is hashed. `load_index` still walks the bytes that will be renamed and still requires the walked digests and lengths to equal the scan arrays. The marker and `load_completed` stay as they are.
- **Work that stays.** The body has to be produced, the body hash has to finish before the header can name it, the file hash has to cover the prefix plus the body, the provisional file has to be written and fsynced, one readback has to bind that file hash, and `load_index` has to accept the image. The later `load_completed` hash of the renamed index stays in the commit slice.
- **Unmeasured target.** The packing copies and the extra provisional read inside the stable 1.67–1.84 s, after one fsynced write of 36,900,867 bytes is left in place. **Unmeasured.** The 5.45 s repetition is not an upper bound on this CPU work. The 0.084 s publication-hash complex is a piece of the slice on the detailed pass only, and it is too small to be the slice.
- **Reject if.** The two stable next-index runs do not move below 1.671–1.844 s by more than the 0.30 s floor, or time merely moves from the next-index slice into scan because packing was relocated. Also reject if the file bytes differ from today’s `encode_index` on the qualified arrays (n = 575,748, 36,900,867 bytes) or if `load_index` disagrees with the scan arrays.

Execution shape. While `bind_records` already holds each digest and length, the publish pack appends that record once into one `bytearray`, using `pack_into` for the two integers, and updates the body hasher from those appended bytes. Identifier UTF-8 happens in that append, which removes the second encode in today’s `_pack_body`. The header is built from the finished body hash. The file hasher then takes magic, the length, the header, and the same body buffer. The writer fsyncs that prefix and that body. One subsequent read fills one buffer, hashes it, and, on a match with the file hash already in hand, passes the buffer to the existing load path. The separate `update.sha256` read of the provisional index goes away because this read is that hash. The body rehash inside the load is skipped when the header’s `body_sha256` equals the hash just computed during the pack and the file hash matched; a mismatch still raises `ContractError` before publication.

Packing stays in publish. Doing it inside scan would make the scan bucket look worse and the next-index bucket look better without a measured net change. The next profile has to keep these stage boundaries, or the comparison with 1.67–1.84 s is void.

### C2b. Positional check in place of the second uniqueness maps

Not adopted on the current profile.

- **Bucket.** The walk inside the same stable next-index slices. Its size is unmeasured. The detailed provisional `load_index` of 3.770 s is larger than the slice it would have to fit in, so it is not an estimate.
- **Owner and point.** `ri_format._walk` and `ri_format._unique`, as called on the provisional buffer inside `S("publish")`.
- **Assurance that stays.** Framing, `n`, trailing bytes, UTF-8, `diamond_id`, and positive lengths still come from the load path in the oracle test. On a hot path, each walked record would be compared at the same index with `new_digests` and `new_lengths`, and the decoded identifier with the scan identifiers. Uniqueness of the file then follows from uniqueness already refused in `bind_records`, plus positional equality, plus `n`, plus no trailing bytes. `load_completed` is unchanged.
- **Work that stays.** One walk of the body that will be published. The old-index load still builds `pos`, because selection looks digests up.
- **Unmeasured target.** The share of 1.67–1.84 s spent in the provisional walk, the two maps, and the list equality. **Unmeasured.**
- **Reject if.** A minimal split shows that share at or below 0.30 s. Also reject if any fixture is accepted by the positional walk and refused by `load_index`, or the reverse. Until that split exists, publication keeps `load_index`.

### C3. One m8 buffer, hashed as it is filled

- **Bucket.** The m8 publish slice: 0.666 s, 0.438 s, 0.410 s. The filter/output category on those runs is 0.792 s, 0.563 s, and 0.534 s. The two series are not added.
- **Owner and point.** The payload construction at the start of `S("publish")` in `ri_update.update`, before `_fsync_write` of `update_output.provisional.m8`.
- **Assurance that stays.** The bytes stay `line + "\n"` for each filtered row, in the same order. The memory hash is SHA-256 of those bytes. The provisional fsync and the pre-rename file hash stay, because `durable` flips on the m8 replace. The post-rename hash in `load_completed` stays.
- **Work that stays.** The filtered rows, one UTF-8 encoding of them, one hash, one fsynced write, and both file hashes.
- **Unmeasured target.** The joined Python string inside that 0.41–0.67 s slice. **Unmeasured.** The detailed provisional m8 hash is 0.006 s, so the hash itself is not the slice.
- **Reject if.** The m8 slice on three minimal runs still overlaps 0.410–0.666 s, or the output bytes differ from the joined payload.

### C4. Leave the old-index load in its present order

Considered, and not adopted as a code change.

- **Bucket.** validation/load, 1.015–1.021 s.
- **Owner and point.** `update.sha256` of the binary, the cache, and `old_fasta`, then `ri_format.load_index` of `I0.idx`, all inside `S("load")`.
- **Assurance that stays.** Cache provenance, the live source hash, schema 1, source pins, the body hash before the walk, framing before uniqueness, identifier uniqueness before digest uniqueness, and `pos` only after both succeed. That order decides which `ContractError` wins on a corrupt file. A fused hash-and-walk would report a later framing error on a file whose body hash is already wrong.
- **Work that stays.** Three required file hashes, one read of the 36,827,933-byte index, one body hash, one walk, and the `pos` map selection needs.
- **Unmeasured target.** Any repeated traversal inside the 1.02 s after those required reads. **Unmeasured.** The detailed binary, cache, and old-FASTA hashes (0.012 s, 0.006 s, 0.064 s) are diagnostic and already under the 0.30 s floor; they are not a split of the minimal bucket.
- **Reject if.** This rewrite is already rejected for lack of a split. Reopen only if three minimal runs show one sub-span above 0.30 s that is a repeated copy rather than the required hash or the single walk. A future change that alters which check fires first on a corrupt index is rejected even if that sub-span is large.

### C5. Keep the commit readbacks

- **Bucket.** Commit, stable 0.286 s and 0.498 s. The 1.112 s value is the shared-disk repetition, with the 5.448 s next-index slice.
- **Owner and point.** The two artifact replaces, the marker fsync and replace, and `ri_update.load_completed`, at the end of `S("publish")`.
- **Assurance that stays.** The crash-consistent marker. `load_completed` still hashes both durable files after the marker rename. The provisional marker write stays fsynced before its replace.
- **Work that stays.** Three renames, the marker fsync, the marker parse, and the two durable file hashes. Those hashes are the required readback. They are not dropped because they take time.
- **Unmeasured target.** None. The removable publication hashes are the 0.084 s detailed complex, and the commit’s own share of that complex is the completed-file pair, about 0.031 s on that pass. **Unmeasured** on the minimal runs, and already under the floor.
- **Reject if.** A change removes `load_completed`’s artifact hashes, publishes `PUBLISHED` before that call, or treats the 1.112 s repetition as the cost of the marker.

## Schema, native code, and the oracle

Schema stays 1. The stable publication cost does not justify a new schema: the next-index slices that are stable are 1.67 s and 1.84 s, the repeated publication hashes on the detailed pass are 0.084 s, and a new framing would still write and fsync about 37 MB. The 5.45 s slice is disk variance on one shared-node run, which a new schema does not remove.

No native packer is proposed. A native implementation would be a second encoder. It would be justified only after a minimal split showed the Python pack above the 0.30 s floor inside the stable next-index slice, and it would still have to meet the tests below.

Compatibility if either a schema 2 or a native encoder is later proposed: readers keep accepting schema 1; schema 2 is a different `schema` integer and a different file; the marker’s schema check stays aligned with the file it names. Existing schema-1 indexes, including `I0.idx`, must keep loading. That proposal is not this design.

The qualified `ri_format` / `ri_update` path is the oracle. Equivalence, before any of C1–C3 replaces it:

- Record lists from the buffer parser equal `read_fasta_fast` on the qualified new release and on the query, including gzip-by-suffix, an interior newline, and a header whose first delimiter is one of `contract.ID_DELIMITERS`.
- Incremental `entry_hash` equals today’s `entry_hash` on those records and on one header that is not ASCII.
- The packed file is byte-identical to today’s `encode_index` on the qualified arrays: n = 575,748, 36,900,867 bytes, same `body_sha256`, same file hash.
- `load_index` of that file returns the scan digests and lengths, the scan source hash, and the scan `n`.
- `load_completed` accepts the marker. The m8 hash, tripwire 0, and the counts 10,239 / 9,118 / 16,855 match the qualified update.
- Refusal order is unchanged for a duplicate identifier, a duplicate entry hash, a bad magic, a body-hash mismatch, and a short body. The check that fires today is the check that fires after the change.

## Order, and the 7.308 s target

On the median repetition the miss against 7.308 s is 16.229 − 7.308 = 8.921 s. Replay search, 4.61–4.64 s, is outside this design. After that term the same repetition is still at 11.618 s. Selection, 1.71–1.75 s, is also outside it.

Arithmetic on that one repetition, not a prediction: validation/load 1.017 + scan 2.858 + next index 1.844 + commit 0.286 = 6.005 s. Subtracting those four ceilings from 16.229 s leaves 10.224 s. Subtracting only the three construction ceilings (1.017 + 2.858 + 1.844) leaves 10.510 s. Both remain above 7.308 s, and both assume a zero that the remaining parse, the 575,748 digests, the fsync, and `load_completed` do not have.

Ordered by the stable measured ceiling:

1. **C1, scan, 2.86–2.91 s.** Largest metadata ceiling. The second read and the concatenated entry string are real copies. The decompress and the entry hashes remain.
2. **C2, next index, 1.67 s and 1.84 s.** One serialization and one provisional read. C2b waits on a split of the walk. The 5.45 s slice is not the opportunity.
3. **C4, validation/load, 1.02 s.** No rewrite until a sub-span above 0.30 s is actually a repeated copy. The source hash and the old-index load stay inside the wall.
4. **C3, m8 slice, 0.41–0.67 s.** One buffer in place of the joined string. Large enough to see on a quiet profile, and too small to move 16.229 s onto 7.308 s.
5. **C5, commit, stable 0.29 s and 0.50 s.** Keep the marker readbacks. The disk spike is not a software target.

Too small to matter against 7.308 s: the 0.084 s publication-hash complex, epsilon at 0.20–0.29 s, the query stage at about 0.018 s, the FASTA `write` stage at 0.13 s, the 0.170–0.173 s outside `T_U`, the three `source_pins` calls, the 277-byte marker hash, and C3. C1, C2, and the 1.02 s validation bucket are the only metadata ceilings above 1 s. Zeroed together on the median repetition they still leave the complete wall above 10 s.
