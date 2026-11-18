# Schema-2 metadata review

**Verdict: not blocking.**

Read-only review of the uncommitted schema-2 prototype on branch `meta-v2` at `8b84162`. `halo/test_meta_v2.py` was not executed. No registration file was written, and no job was submitted.

`git diff` is empty for `halo/contract.py`, `halo/update.py`, `halo/ri_format.py`, `halo/ri_update.py`, `engineering/fast_update.py`, and `nrec/nrec.py`. Those files are the committed versions. The prototype files are untracked.

## 1. Identity bytes

`meta_v2.entry_digest` updates SHA-256 with `header.encode("utf-8")`, then `b"\n"` (byte `0x0A`), then `sequence.encode("utf-8")`, and returns `digest()`.

`contract.entry_hash` returns `hashlib.sha256((header + "\n" + seq).encode()).digest()`. `str.encode()` with no encoding argument is UTF-8. UTF-8 of a concatenation is the concatenation of the UTF-8 bytes, so the two functions hash the same byte string. The incremental update is the allowed form. `contract.entry_hash` is not edited.

## 2. Captured-buffer parser

`parse_captured(raw, *, gzip_suffix)` has no path parameter and does not open a file. `gzip.decompress` runs only when `gzip_suffix` is true. Callers set that flag with `path.suffix == ".gz"`, the same case-sensitive test as `read_fasta_fast`.

`read_fasta_fast` is `(gzip.decompress(raw) if path.suffix == ".gz" else raw).decode()`. `bytes.decode()` with no arguments is strict UTF-8, the same call as `parse_captured`'s `.decode("utf-8")`. The loop is the same: split on `"\n>"`, drop an empty chunk, strip one leading `">"`, identifier `header.split()[0]`, sequence `rest.replace("\n", "")` so `\r` stays. A header whose `split()` is empty raises `IndexError` in both functions, including the `">\nACGT\n"` case.

## 3. Bind order

`bind` calls `check_records(records, kind, hashes=False)` and returns from that call before the digest loop. With `hashes=False`, `check_records` does not call `entry_hash`. Its duplicate-identifier message is `"{kind}: duplicate identifier {i!r} at records {j} and {k}"`. That text contains neither `hash` nor `digest`.

A later duplicate digest is refused in `bind` by `"{kind}: duplicate entry hash at records {j} and {k}"`. The loader still refuses one after identifiers are unique: `_unique` on the digest list raises `"schema 2: duplicate digest at records {j} and {k}"`, and that call is after `_unique` on the identifiers.

## 4. Schema identity

`MAGIC` is `b"HRIDX002"` and `SCHEMA` is the integer `2`. `encode_schema2` writes that magic and that integer. It does not call `ri_format.encode_index`.

`_open` raises `"schema 2: refuses HRIDX001"` when the first eight bytes are `HRIDX001`, before the header is parsed. Any other non-`HRIDX002` magic, including the eight bytes `HRIDX003`, raises `"schema 2: bad magic"`. Eight bytes of `HRIDX002` pass the magic test and then raise `"schema 2: interrupted short file"` because the file is shorter than 12 bytes.

`ri_format._header_dict` is unchanged. Its test is `len(raw) < 8 or raw[:8] != MAGIC` with `MAGIC = b"HRIDX001"`, and the message is `"release index: bad magic"`. An `HRIDX002` file fails that check. `load_schema2` checks `header["schema"] != 2` before `body_sha256`. A checksum does not accept another schema. Schema-2 source pins are written only into the `HRIDX002` header.

## 5. Source pins

`source_pins` is SHA-256 of `inspect.getsource` for `parse_captured`, `entry_digest`, the imported `diamond_id`, the imported `check_records`, and `nrec.sigma`. Those three are the imported function objects. `_check_preamble` raises `"schema 2: {key} does not match the running function"` when a stored pin differs. That refusal is inside `load_schema2`, which `publish_schema2` runs before `os.replace`.

## 6. Refusal before rename

`publish_schema2` fsyncs `scratch / (out.name + ".provisional")`, calls `load_schema2`, and calls `os.replace` only after that load returns. `ContractError` is an `Exception`, so a refusal unlinks the provisional and re-raises. An existing `out` is not replaced.

The load that sits in front of that rename raises for a stale `source_sha256` (`"schema 2: stale source hash"`), a `reference_n` that differs from `n` (`"schema 2: reference_n {reference_n} does not equal n {n}"`), a truncated body (`"schema 2: truncated body at record {k}"`), trailing body bytes (`"schema 2: trailing body bytes"`), an empty identifier or an empty sequence in the body, a file shorter than 8 bytes, and an `HRIDX002` file shorter than 12 bytes (`"schema 2: interrupted short file"`). A write that raises before the load also skips `os.replace`.

## 7. `meta_update`

`update` hashes `old_fasta` with `update.sha256` (SHA-256 of the file bytes) and loads that path with `meta_v2.load_schema2`. The old FASTA is not passed to `parse_captured` or `read_fasta_fast`.

The scan stage calls `Path(new_fasta).read_bytes()` once and passes that buffer to `parse_captured` and `bind`. The selection stage calls `ri_format.select_sets(old, new_digests, new_lengths)`. The names `select_sets_frontier` and `replay_strategy` do not occur in `meta_update.py`. There is no frontier branch and no grouping path. `theta` is the list parameter; the diamond argv is `*theta`, and the status stores that same list.

Query records go to `check_records(qrecs, "queries", hashes=False)`. `entry_hash` and `entry_digest` are not called on them. The query buffer's file digest is the cache check, the same role as in `ri_update`.

`used = {pos[s] for ss in cand.values() for s in ss}` takes subjects from every `cand` key, including a key that is not a query id. `keep_q` does not filter `used`. A subject absent from `pos` raises `KeyError` at `pos[s]`. There is no membership test that drops it, and `KeyError` is outside the `except` tuple, so it propagates.

`if rep_idx:` calls `check_preconditions` with `sum(len(qrecs[i][2]) for i in rq_idx)`. A nonempty `rep_idx` whose query-letter sum is 0 still reaches that call. `check_preconditions` then refuses a non-positive query-letter count.

Inside `publish`, `if trip: raise ContractError(f"tripwire {trip}")` is before `os.replace` of the m8 and before `os.replace` of the index. `load_completed(work)` runs after the marker rename. The `"PUBLISHED"` status dict is assigned only after that call returns.

## 8. Tests

`unittest.TestCase.assertRaisesRegex` searches the exception text (`re.search`). Each pattern below is a substring of the message the called function raises. None of the patterns is a regex that fails to match that message. This is a reading of the source. It is not a test run.

| Call | Pattern | Message the callee raises |
|---|---|---|
| `bind` on a `\x01` header | `printed id` | `check_records`: `differs from DIAMOND's printed id` |
| `bind` on an empty sequence | `empty sequence` | `check_records`: `has an empty sequence` |
| `bind` on `("", "", "AC")` | `empty identifier` | `check_records`: `has an empty identifier` |
| `bind` on two ids `a` | `duplicate identifier` | `check_records`: `duplicate identifier 'a' at records 0 and 1` |
| `bind` after the lambda below | `duplicate entry hash` | `bind`: `duplicate entry hash at records 0 and 1` |
| `publish_schema2` of two ids `a` | `duplicate identifier` | `_unique`: `schema 2: duplicate identifier at records 0 and 1` |
| `publish_schema2` of one repeated digest | `duplicate digest` | `_unique`: `schema 2: duplicate digest at records 0 and 1` |
| `publish_schema2` / `load_schema2` of `HRIDX003` | `bad magic` | `_open`: `schema 2: bad magic` |
| truncated body, rehashed | `truncated body` | `_walk`: `schema 2: truncated body at record 0` |
| extra body byte, rehashed | `trailing body bytes` | `_walk`: `schema 2: trailing body bytes` |
| flipped last body byte | `header/body hash mismatch` | `_load`: `schema 2: header/body hash mismatch` |
| live hash `"0" * 64` | `stale source hash` | `_check_preamble`: `schema 2: stale source hash` |
| `reference_n=2` on a one-record file | `reference_n 2 does not equal n 1` | `_load`: `schema 2: reference_n 2 does not equal n 1` |
| `src_sigma` set to `"0" * 64` | `src_sigma does not match the running function` | `_check_preamble`: that sentence |
| header `schema` integer 1 under `HRIDX002` | `schema is not 2` | `_check_preamble`: `schema 2: schema is not 2` |
| `encode_index` bytes | `HRIDX001` | `_open`: `schema 2: refuses HRIDX001` |
| `load_index` of an `HRIDX002` file | `bad magic` | `_header_dict`: `release index: bad magic` |
| eight-byte `HRIDX002`, and `b"short"` | `interrupted short file` | `_open`: `schema 2: interrupted short file` |

`test_duplicate_digest` assigns `meta_v2.entry_digest = lambda header, sequence: b"\x22" * 32` inside that method's `try`, and the `finally` writes the saved function back. `bind` looks up the global `entry_digest`, so the lambda is what that one call uses. The assignment is not module-level. `carc/meta/qualify.py` does not assign `entry_digest` and does not monkeypatch `read_fasta_fast`, `entry_hash`, `sigma`, `check_records`, or `diamond_id`.

The duplicate-identifier assertion also checks that the `check_records` text contains neither `hash` nor `digest`. The f-string at `check_records` meets that check.

## 9. `qualify.py`

If `carc/meta/REGISTERED.json` is not a file, `main` prints to stderr and returns 2 before `write_json`. No `result.json` is written. An unreadable file or a label other than `REGISTERED_QUALIFICATION` also returns 2 before any result write.

`phase_b` is called only after `phase_a` returns and `phase_a/phase_a.json` has `passed` true. A unit-test or logical-compare failure raises `Stop` inside `phase_a`. `main` catches `Stop`, writes `passed` false, returns 1, and does not call `phase_b`.

The next index is loaded with `load_schema2` and `ri_format.load_index`. The driver compares `n`, `identities`, and `lengths`. It also compares schema-2 identifiers with the qualified new-release identifiers. It records the two file sizes and sets `next_index_bytes_compared` false. `same_bytes` is used for the m8 and the three subset FASTAs, not for the index files.

`setup_s` is the clock around the old-release `read_bytes` and `build_schema2` in Phase A. `T_complete_s` is the clock around `meta_update.update` in Phase B. The qualified reparse is `logical_compare_s`, after `setup_s` is stored. `T_metadata_s` is the sum of the status stages `load`, `scan`, `selection`, and `publish`. The document label and `timing_label` are `exploratory_single_run`. `speedup_claimed` is false, and the driver does not divide a qualified wall by either clock.

Phase A and Phase B call `read_fasta_fast`, `entry_hash`, `entry_digest`, `check_records`, `diamond_id` (through the imported modules), and `nrec.sigma` (through `select_sets`). They do not replace those functions.

## 10. Logical arrays

`select_sets` reads `old.pos`, `old.identities`, and `old.lengths`. It does not read the file image and does not test `type(old) is ReleaseIndex`. `Schema2Index` defines `identities`, `lengths`, and `pos`. The schema-2 body order is digest, uint64 length, uint32 identifier length, identifier. The schema-1 body order is digest, uint32 identifier length, identifier, uint64 length. Equality of the three arrays is the compatibility `select_sets` uses.

## Registration

Registration was not started.
