# Halo P2 correctness and complexity review

Reviewed against the current `halo/ri_format.py`, `halo/ri_update.py`, and `halo/release_index.py`, with `halo/update.py:89-159` as the output oracle. No code was executed. `git diff` of `halo/update.py`, `halo/contract.py`, `nrec/nrec.py`, `engineering/fast_update.py`, and `carc/` against HEAD is empty.

**No blocking defect.** The eight checks hold in the current source. Residual risks are listed at the end. They do not by themselves stop a CARC job. The job is still the differential, and this review did not run it.

## 1. Removed set

`H1` is built once, after the sigma loop, and the membership test reads that set:

```372:373:halo/ri_format.py
    H1 = set(new_digests)
    removed = [j for j, digest in enumerate(old.identities) if digest not in H1]
```

The comprehension does not call `set`. The only other `set()` calls in `select_sets` are the empty `delta` and `n_rec` sets (`halo/ri_format.py:359-360`). Complexity: one hash-set construction over the \(n_1\) new identity digests, then \(n_0\) membership tests. Time \(O(n_0 + n_1)\), extra memory \(O(n_1)\) plus the \(O(|R|)\) list. That matches `diff_fast`, which also builds the new-identity set once (`engineering/fast_update.py:134-136`). An \(O(n_0 n_1)\) rebuild inside the old-index loop is not what this function does.

`update` reaches this only after `bind_records` has returned (`halo/ri_update.py:147`, `156`).

## 2. Capture hashes the buffer that is parsed

```100:105:halo/ri_format.py
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    snapshot = scratch / (stem + path.suffix)
    snapshot.write_bytes(raw)
    records = fast_update.read_fasta_fast(snapshot)
```

One read fills `raw`. The digest is SHA-256 of that object. The snapshot is those same bytes, and its suffix is `path.suffix` (case-sensitive, last suffix only). `read_fasta_fast` is called on the snapshot, not on the original path. Gzip follows the frozen test `path.suffix == ".gz"` (`engineering/fast_update.py:40`) because the snapshot carries that suffix.

The new release and the query both go through this helper (`halo/ri_update.py:146`, `149`). The query digest checked against the cache is `query_sha` from that buffer (`halo/ri_update.py:150-151`). There is no second `read_bytes` or `read_fasta_fast` of the original query path.

## 3. Old file: live hash, no parse

Inside the update timer, `live_sha = U.sha256(old_fasta)` (`halo/ri_update.py:138`). `U.sha256` is `hashlib.sha256(Path(p).read_bytes())` (`halo/update.py:34-35`). The suffix flag is `old_fasta.suffix == ".gz"` (`halo/ri_update.py:139`). `load_index` then reads the index path only (`halo/ri_format.py:311-312`). Nothing in `ri_update.py` calls `read_fasta_fast`. `build_index` is not called.

A failed load raises `ContractError` or leaves `OSError` (`halo/ri_format.py:342-347`). The handler at `halo/ri_update.py:312-320` records the refusal and discards provisionals. It does not parse `old_fasta`. The live digest is also required to equal `cache_meta["reference_sha256"]` before load (`halo/ri_update.py:140-141`), and the loader compares the header to the live digest that the caller passed in (`halo/ri_format.py:260-262`).

## 4. Full sigma, no frontier skip

```362:371:halo/ri_format.py
    for i, digest in enumerate(new_digests):
        j = old.pos.get(digest)
        if j is None:
            delta.add(i)
            continue
        old_sig = nrec.sigma(old.identities, old.lengths, j, 16, 32)
        new_sig = nrec.sigma(new_digests, new_lengths, i, 16, 32)
        sigma_calls += 2
        if old_sig != new_sig:
            n_rec.add(i)
```

A digest hit, including old index 0, takes both calls. The miss test is `j is None`. Radii `16, 32` are literals. Equal signatures still count as two calls. There is no frontier test, no interior-run skip, and no call to `nrec.nrec`, `selection`, `diff_fast`, `contexts_fast`, or `hashes`. This is the same split as `nrec` (`nrec/nrec.py:95-100`): \(\Delta\) gets neither call, and every retained index gets both. The call count is \(2(n_1 - |\Delta|)\).

Lengths are `len(seq)` from the parsed records (`halo/ri_format.py:135`), which is what `nrec` passes (`nrec/nrec.py:112`).

## 5. `PUBLISHED` only after `load_completed`

Publish order in `halo/ri_update.py:229-277`:

1. Write and re-hash `update_output.provisional.m8` and `release_index.provisional`.
2. `load_index` the provisional index and compare identities and lengths to the scan (`245-249`).
3. Refuse a non-zero tripwire before either durable rename (`250-251`).
4. Require every predicate, then `os.replace` the m8 (`254-256`).
5. Set `durable = True` (`257`), then replace the index (`258`).
6. Write `completion.provisional` with basenames and the checksums of the validated bytes, re-hash it, and replace it onto `completion.json` (`259-274`). The marker has no timestamp, hostname, or absolute path.
7. Call `load_completed(work)` (`275`).
8. Only if that returns, assign `status["status"] = "PUBLISHED"` (`276-277`).

`load_completed` (`halo/ri_update.py:72-103`) reads only `work/completion.json`. It rejects a missing or unreadable marker, bad JSON, a non-object, the wrong kind or schema, names other than `update_output.m8` and `release_index.idx`, a missing file, and a checksum that differs from the file now on disk.

A failure after the m8 rename does not leave `PUBLISHED`. `durable` becomes true at the m8 rename, which is before the `PUBLISHED` assignment. The handler then sets the original status dict, whose status is still `REFUSED`, to `INCOMPLETE` (`halo/ri_update.py:312-316`). `refusal_kind` is `INCOMPLETE` for `ContractError` and `EXECUTION_FAILURE` for `OSError` and the other caught types. `_discard` unlinks provisional names only (`64-69`, `320`). The renamed m8 stays. `status.json` is written from that dict (`324`).

`release_index.py` re-exports this `load_completed` and this `update` (`halo/release_index.py:20-21`) and adds no other publish path.

## 6. Duplicates, and the query is not entry-hashed

New release (`halo/ri_format.py:118-136`): `check_records(records, kind, hashes=False)` finishes first. `check_records` refuses an empty id, a `diamond_id` mismatch, an empty sequence, and a duplicate id via `setdefault` (`halo/contract.py:49-58`). The following loop calls `entry_hash` once per record and `setdefault`s the digest (`halo/ri_format.py:128-132`) before any identifier map is built.

Load walks the body, then `_unique` on ids, then `_unique` on digests (`halo/ri_format.py:324-325`). `_unique` is `setdefault` and raises on a repeat (`halo/ri_format.py:108-115`). `pos` is that digest map, returned only after the pass completes. `select_sets` uses `old.pos` and does not build another digest map.

The query is `check_records(qrecs, "queries", hashes=False)` (`halo/ri_update.py:152`). `bind_records` is not called on `qrecs`, so `entry_hash` is not called on the query. The query is not written into `encode_index` (`halo/ri_update.py:238`).

`pos = {e[0]: i for i, e in enumerate(new)}` (`halo/ri_update.py:160`) is the maintained identifier map (`halo/update.py:91`). It runs after `bind_records` has already refused duplicate ids, and candidate lookup indexes it by subject id (`halo/ri_update.py:194`). It is not the digest map. The forbidden digest comprehension `{h: i for i, h in enumerate(...)}` is the one in `nrec` and `diff_fast` (`nrec/nrec.py:93`, `engineering/fast_update.py:133`). This path does not use it.

## 7. Frozen files

This review did not modify `halo/update.py`, `halo/contract.py`, `nrec/nrec.py`, `engineering/fast_update.py`, or `carc/`. The working-tree diff of those paths against HEAD is empty. `ri_update` imports `run_diamond` and `sha256` from `halo.update` and does not assign into that module.

## 8. Divergence from `halo/update.py:89-159`

`halo/ri_update.py:157-228` transcribes that block. Same `sel = delta | n_rec`, same `sel_names`, same full-release `letters` and `q_letters`, same `sorted(sel | halo(...))`, same `write_fasta` record order, same discovery preconditions, same `makedb` argv, same `--dbsize letters`, same discovery filter, same `stable_ok` subtraction, same cache and discovery loops into `cand`, same `pos[s]` gather, same query and reference halos, same `P_q.faa` and `P_rep.faa` writes, same replay precondition and replay argv, same row filter, and the same `"".join(r + "\n" for r in rows)` text (`halo/ri_update.py:230`, `halo/update.py:151`). Local names `used` and `used_names` are the sets `U` and `U_names`.

`halo` and `write_fasta` see the in-memory `read_fasta_fast` records, including full headers (`engineering/fast_update.py:52-54`, `75-84`). They do not see index lengths. Subset FASTA bytes therefore follow the captured records.

Two differences from the frozen block, neither of which changes those bytes on the conditions above:

- Discovery `blastp` is invoked with `--query` equal to the capture snapshot (`halo/ri_update.py:153`, `174`), not the original query path (`halo/update.py:103`). The snapshot is `write_bytes` of the buffer `capture` hashed and parsed. Replay still uses the written `P_q.faa` (`halo/ri_update.py:214`), as in `halo/update.py:137`. `check_log` does not read the query path (`halo/contract.py:84-109`).
- The m8 bytes are `payload` encoded as UTF-8 (`halo/ri_update.py:230-233`) rather than `Path.write_text` (`halo/update.py:151`). For the ASCII rows DIAMOND writes under outfmt 6, those are the same bytes. The rename waits for `completion.json` and `load_completed`. That changes when `PUBLISHED` is reported. It does not change the row list.

`select_sets` matches `selection` on the inputs `update` actually passes. \(\Delta\) is the new indices absent from `old.pos`. After duplicate refusal, first-index `setdefault` and `diff_fast`'s last-index comprehension are the same map, so this matches `engineering/fast_update.py:135`. \(N_{\mathrm{rec}}\) is byte inequality of `sigma` at 16 and 32. \(R\) is not read by `halo/update.py:89-159`. `n_raw` is not in `sel`.

## `encode_index` is the only packer

`_pack_body` is called only from `encode_index` (`halo/ri_format.py:187`). `build_index` publishes `encode_index(...)` (`halo/ri_format.py:213`). The update writes `ri_format.encode_index(...)` of the scan arrays (`halo/ri_update.py:238`) and does not call `build_index`. `halo/release_index.py:19` re-exports that same function. No second body layout is packed in these three modules.

## Defects that must be fixed before a CARC job

None.

## Non-blocking notes and residual risks

1. This review did not run DIAMOND and did not compare a W1 m8, the three subset FASTAs, or the \(\Delta\) and \(N_{\mathrm{rec}}\) sets. The byte argument above is from the source. The pass condition is still that unexecuted differential, on a fresh scratch. A time is not a pass condition.
2. A kill after `halo/ri_update.py:256` and before the marker rename leaves durable bytes and no valid marker. The `except` handler does not run, so `status.json` stays unset. `load_completed` rejects that directory. That is the crash window in the design, not a second publish path.
3. `status.json` is written after the `try` (`halo/ri_update.py:324`). An `OSError` there propagates after `load_completed` has already accepted the marker. The caller sees an exception while the generation is complete on disk.
4. `P["completed"]` is set true before the renames (`halo/ri_update.py:253`). An `INCOMPLETE` status can therefore carry `predicates["completed"] == True`. The status field and `load_completed` are the completion signals.
5. `load_index` also refuses an `identity_rule` string mismatch (`halo/ri_format.py:252-253`). The five refusing pins are the source hashes (`halo/ri_format.py:257-259`). Indexes this module writes store `fast_update.IDENTITY_RULE`, so a self-consistent run is unaffected.
6. `delta_set`, `n_rec_set`, and `removed_set` are on the returned dict and are omitted from `status.json` (`halo/ri_update.py:292-294`, `323-324`). A driver that archives only `status.json` has the counts. Set equality needs the return value.
7. `select_sets` does not repeat the duplicate-digest refusal. `update` calls `bind_records` first. A direct caller that skipped that pass would compare both copies against one `old.pos` entry.
8. Protocol checksums of the frozen files were not recomputed. The evidence that they were not edited is the empty diff against HEAD, not a hash comparison to the protocol.
