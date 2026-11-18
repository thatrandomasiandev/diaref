# Schema 2

Draft note for the schema-2 index. It is not a measurement. The unit file has not been executed. Nothing here is a speedup, and the hash of 575,748 new-release records is unmeasured.

Schema 1 stays the qualified index. This file does not change `halo/ri_format.py`, `halo/ri_update.py`, `halo/contract.py`, `engineering/fast_update.py`, or `halo/update.py`. Native code is not part of this prototype. The parser and the digest are Python.

## Schema policy

Schema 2 is a different file. The magic is `HRIDX002` and the header schema integer is 2. A checksum of a schema-1 body is not evidence that a schema-2 file has the same meaning, and the bytes are not required to match.

The body stores, per record and in this order, the 32-byte identity, the sequence length as a little-endian uint64, the identifier's UTF-8 length as a little-endian uint32, and the identifier. Schema 1 stores the identifier before the length. Qualification compares the logical identifier, identity, and length. It does not compare the file image to `HRIDX001`.

The header records SHA-256 of `inspect.getsource` for `meta_v2.parse_captured`, `meta_v2.entry_digest`, and the imported `diamond_id`, `check_records`, and `nrec.sigma`. Those three are not wrapped. The pins are recomputed from the running functions at load.

`parse_captured` does not read a path. The caller hashes the release bytes and passes that buffer. Gzip runs only when the caller passes `gzip_suffix=True`, which the update sets from a case-sensitive `.gz` suffix. Decode is strict UTF-8. The split, the empty-chunk drop, the single leading `>`, the identifier, and the sequence rule are the same normalization as `read_fasta_fast`: newlines removed, CR kept.

`entry_digest` updates SHA-256 from UTF-8(header), the byte `0x0A`, then UTF-8(sequence). Those are the same bytes as `contract.entry_hash`. `contract.entry_hash` is not edited.

`bind` calls `check_records(..., hashes=False)` to completion before any digest is inserted. A repeated identifier is refused before a repeated digest.

`load_schema2` raises `ContractError` for a bad magic, `HRIDX001`, a schema integer other than 2, an interrupted short file, a stale source hash, a pin mismatch, a wrong `n`, a header/body hash mismatch, a truncated body, trailing bytes, an empty record, a duplicate identifier, and a duplicate digest. `publish_schema2` and the update's publication path do that check before any rename. The schema-1 loader is unchanged. It already refuses a magic other than `HRIDX001`. This work does not teach it about `HRIDX002`.

## What is refused

An old schema-1 index is not an input to `meta_update`. `load_schema2` refuses `HRIDX001`, including a qualified `I0.idx` or a qualified next index. It also refuses a file whose pins are not the running functions, whose `source_sha256` is not the live file hash, whose `n` disagrees with the caller, or whose body fails the framing checks above.

There is no in-place upgrade. Rewriting the magic, or copying schema-2 pins into a schema-1 file, is not a conversion. The schema-1 writer is not used to emit schema 2.

## Rebuild

Setup, outside the timed update:

1. Read the old release bytes once.
2. Pass that buffer to `build_schema2` with `gzip_suffix` taken from the case-sensitive `.gz` suffix. The function hashes that buffer, parses it, binds it, and writes one schema-2 file.
3. Report that wall as `setup_s`. Do not add it to `T_complete`.

The timed update then hashes the old FASTA again and loads the schema-2 file. It does not parse the old FASTA. It reads the new release once, parses that buffer, binds it, calls `ri_format.select_sets`, and publishes the next schema-2 index from those arrays. Frontier and grouping are not in this update. θ is the list the caller passes. The qualification driver passes `contract.THETA_NR`.

The next index is fsynced as a provisional file, loaded, and renamed only after that load accepts it. The m8 is renamed first, then the index, then the marker. `load_completed` hashes the durable m8 and the durable schema-2 index before the status is `PUBLISHED`.

## What is not measured

The new release still pays one SHA-256 per record. On Swiss-Prot 2026_03 that is 575,748 digests, inside scan, and the query is not entry-hashed. No run in this prototype separates that hash from the rest of scan. The figure is unmeasured. It is not a saving, and it is not a reason to expect the scan bucket to move.

The second read of the new release and the concatenated `header + "\\n" + sequence` string are absent from this path. Their share of the qualified scan is also unmeasured. This note does not subtract them from 2.86–2.91 s, and it does not claim that `T_metadata` is smaller than the qualified update.

`T_metadata` in the draft driver is the sum of the `load`, `scan`, `selection`, and `publish` stages of one `meta_update` call. The label is `exploratory_single_run`. It is not a pass condition and it is not a speedup.

O1 stays open. O8 stays supported by finite tests only. The undischarged global-dependency part of O6 stays open. This is not a \(3\times\) claim.
