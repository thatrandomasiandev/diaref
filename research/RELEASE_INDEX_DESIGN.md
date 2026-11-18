# Release index

A persisted old-release index so a maintained \(N_{\mathrm{rec}}\) update can compute \(\Delta\) and \(N_{\mathrm{rec}}\) without parsing old sequences. Full `nrec.sigma` still runs on every retained new-release entry. Frontier skipping and grouped replay are later ablations. Nothing here was timed. Nothing here promises the hypothetical \(1.5\,\mathrm{s}\) metadata budget or a \(3\times\) speedup.

The notes this text integrates are `research/p1/index_design.md`, `research/p1/cost.md`, and `research/p1/correctness.md`. Where they disagree, the resolution table below wins. The untracked prompt `research/prompts/P1_INDEX_FRONTIER.md` bundles frontier invalidation into this stage and quotes the superseded column-median denominator \(8.917\,\mathrm{s}\). This document does not.

## P2 corrections

These three rules override any earlier sentence in this file that disagrees with them.

**A. Removed set.** Construct the new-identity set once:

\[
H_1 = \operatorname{set}(\text{new identities}), \qquad R = \{j : h_j^{(0)} \notin H_1\}.
\]

The membership test reads that set. It does not call `set` again inside the loop. Rebuilding \(H_1\) on every old index is \(O(n_0 n_1)\) hashing work. One construction is \(O(n_0 + n_1)\).

**B. Bytes actually parsed.** A digest computed by a read that is not the read the parser consumes is not the source identity. `read_fasta_fast` stays frozen. The maintained helper captures the file bytes once into an immutable buffer, hashes that buffer, writes those same bytes to a snapshot whose suffix equals `path.suffix` (case-sensitive, last suffix only), and calls `read_fasta_fast` on the snapshot. Gzip-by-suffix, newline splitting, the id token, and `\n` removal are therefore the frozen function’s, on the hashed bytes. Equivalence is: on an immutable input, the helper’s records equal `read_fasta_fast` of the original path, and its digest equals SHA-256 of that path’s bytes. Refusals of `check_records` are unchanged because they see those records. The helper’s dependency is that frozen function; its own source is part of `halo/release_index.py` and is hashed with the qualification registration. The live old-file hash in the update is still a read of `old_fasta` during \(T_{\mathrm{load/validate}}\), and that read is not a parse. The new release, the query, and index construction use the helper.

**C. Completion.** The m8 and the next index are written under provisional names and validated before either durable name exists. Both are then renamed. A completion marker is written last, naming both durable artifacts and the checksums of the bytes that were validated. Only a marker whose checksums match the files on disk is a completed indexed update. A consumer that does not see that marker rejects the generation, even if `update_output.m8` is present and byte-correct. Valid output content is not completion of the lifecycle. The returned status is `PUBLISHED` only after the marker rename. An interruption after one or both artifact renames and before the marker is `INCOMPLETE`, not `PUBLISHED`. Recovery is to discard the generation: the next consumer refuses it and does not parse \(E_0\) in its place. The marker contains no timestamp, hostname, or absolute path, so two completions of the same bytes compare equal.

Frozen, and not edited by this design: `halo/update.py`, `halo/contract.py`, `nrec/nrec.py`, `engineering/fast_update.py`, and `carc/bench`, `carc/nr`, `carc/batch`, `carc/osuite`. The new module is `halo/release_index.py`. It imports those modules. `halo.update` stays the oracle.

## What this is not

GeStore (Pedersen, Willassen, and Bongo, Euro-Par 2013 Workshops, LNCS 8374, pp. 311–320, 2014) already generates incremental inputs for unmodified genomics tools and merges partial outputs. iBLAST (Dash, Rahman, Hines, and Feng, PLoS ONE 16(4): e0249410, 2021) reuses prior BLAST hits and corrects e-values on the added sequences. DIAMOND’s `makedb` rebuilds a database from a FASTA file; the project wiki and Buchfink’s comments on database rebuilds do not describe an incremental `.dmnd` update. None of those is this object.

The closest artifact in this repository is M0 in `engineering/fast_update.py`. It stores, per record, a SHA-256 digest and the raw 16/32 residue windows from `contexts_fast`. It does not store lengths or identifiers. `sigma` walks `lens[k]` and embeds the whole-record digest in each `R` segment (`nrec/nrec.py:24-58`). A raw slice does not determine those lengths. `nrec/RESULT.md` already says a manifest of identities and lengths for \(N_{\mathrm{rec}}\) is not built. The maintained benchmark does not use M0 (`carc/bench/PROTOCOL.md`). The Mac \(1.88\times\) figure is that other method, on another machine, and is not a comparison point.

M0’s loader also does not refuse duplicate digests. `diff_fast` and `nrec` then build `{h: i for i, h in enumerate(oh)}`, which keeps the last index (`engineering/fast_update.py:133-134`, `nrec/nrec.py:93`). This index does not copy that.

## Coordinator resolutions

| Disagreement | Resolution |
|---|---|
| Index note: the update compares two stored digests and does not read the old FASTA. Correctness: that accepts a replaced FASTA when the index and the cache were rebuilt together, or when the cache copies the header. | The update takes `old_fasta` and SHA-256s `Path.read_bytes()`. It does not parse or decompress that file. Load refuses unless the live digest equals the index header and `cache_meta["reference_sha256"]`. The caller’s expected digest is that live hash, not a value read back out of the header. |
| Index note: pin a prose parser label plus the whole-file hashes of `fast_update.py` and `nrec.py`, and refuse on `SIGMA_VERSION`. Correctness: `sigma` never reads `SIGMA_VERSION`, and a label does not pin `entry_hash` or `diamond_id`. | The refusing pins are SHA-256 of `inspect.getsource` for `read_fasta_fast`, `entry_hash`, `diamond_id`, `check_records`, and `sigma`. A prose label and `sigma_version` may be stored and are not refusal pins. |
| Correctness condition 6: call `check_records(..., hashes=True)`, which hashes and discards, so the stored digest is a second hash. The task requires one hash per new record. | Frozen `check_records(..., hashes=False)` runs first (empty id, `diamond_id`, empty sequence, duplicate id). One `entry_hash` per record then follows, with `setdefault`, and keeps the digest. Qualification must show the same `ContractError` refusals as `hashes=True` on duplicate hash, duplicate id, empty id, empty sequence, and a `diamond_id` mismatch. A discarded second pass is not adopted. |
| Cost note: interior `sigma` calls leave the update (\(1{,}131{,}018 - 33{,}730\)). | Rejected for this design. Every retained entry gets one old and one new `sigma`. The factor \(33.53\) is the later frontier ablation and has no runtime. |
| Whether `status.json` must match, because it stores `n_raw`. | No. The published set is `delta \| n_rec` (`halo/update.py:89`). `n_raw` is written into the status and not read again (`halo/update.py:162`). On W1 the sets differ (6,046 against 16,855). The indexed status omits `n_raw`. The differential does not compare `status.json`. |
| `reference_n` from `stock`’s `n_ref`. | Kept as a count cross-check. It is not an identity. Two files can share a count. |
| Index replace fails after the m8 rename. | Status is `EXECUTION_FAILURE`, not `CONTRACT_REFUSAL`. The published m8 stays. The next update refuses the missing index and does not parse \(E_0\). |
| Where the next index is written. | Only `work/release_index.idx`, same directory as the m8 rename. |

## Schema

On disk, little-endian:

```
0     8     magic b"HRIDX001"
8     4     uint32 header_len
12    header_len   UTF-8 JSON, json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=True)
then  body
```

Magic, JSON, or framing failure raises `ContractError`. `struct.error` and `json.JSONDecodeError` are caught in the loader and re-raised as `ContractError`, so a bad index is `CONTRACT_REFUSAL`. An unreadable path stays `OSError` and is `EXECUTION_FAILURE`. There is no fallback to `read_fasta_fast`.

Header fields that must be present:

| Field | Role |
|---|---|
| `kind` | `"release_index"`. An M0 file fails this and is not converted. |
| `schema` | `1` for this kind. |
| `source_sha256` | lowercase hex SHA-256 of `Path.read_bytes()` at build. For a `.gz` path those are the compressed bytes, which is what `read_fasta_fast` branches on (`engineering/fast_update.py:40`). |
| `source_suffix_gz` | true iff `path.suffix == ".gz"` at build. The test is case-sensitive. |
| `parser_rule` | documentation string only. Not a refusal pin. |
| `src_read_fasta_fast`, `src_entry_hash`, `src_diamond_id`, `src_check_records`, `src_sigma` | lowercase hex SHA-256 of the source of those functions. |
| `identity_rule` | the string at `engineering/fast_update.py:25`, documentation of `sha256(utf8(header + "\n" + sequence))`. |
| `radii` | `[16, 32]`. Lengths do not depend on radii. The publication does (`halo/update.py:31`). |
| `n` | body record count. |
| `body_sha256` | lowercase hex SHA-256 of the body. |

`theta` and the DIAMOND binary stay on the cache. They are not copied into the index. A binary rebuild does not invalidate a record array.

Body record, `n` times, no padding:

```
32 bytes   identity digest
4  uint32  byte length N of the UTF-8 identifier
N  bytes   identifier
8  uint64  sequence length, Python len(sequence)
```

\(N = 0\) and a sequence length of 0 are refused. Widths that do not fit are refused at build. The parser’s `len` is a Python int; the width is a format choice.

Derived at load, after the checks in the validation section, and not stored:

- `pos: dict[bytes, int]`, identity digest to file order, built with `setdefault`.
- An identifier map that exists only for the uniqueness pass and is then dropped. Sigma does not read identifiers.
- `n` taken from `len(identities)` after it has matched the header.

Not stored and not derived: sequences, full headers, raw contexts, prefix sums, precomputed sigma strings. `check_preconditions` and `--dbsize` use letter totals of the new release (`halo/update.py:92-99`). Old-release letter totals are not an input.

### Identity, identifiers, lengths

Structural equality means the normalized header strings are equal and the normalized sequence strings are equal.

Cryptographic identity means the 32-byte SHA-256 of UTF-8 `header + "\n" + sequence`, the same expression in `entry_hash` (`halo/contract.py:40-41`) and in `hashes` (`engineering/fast_update.py:58-60`). Equal inputs produce equal digests. The other direction is an assumption. `nrec/PROTOCOL.md` states “Equal identity implies an equal sequence.” That sentence is the assumption. This design uses it in one more place than the maintained path: after \(E_0\) is not parsed, there is no header or sequence left to compare. Unequal digests still mean unequal inputs, because SHA-256 is a function. That direction is exact.

The match key across releases is the digest, not the identifier. The same accession with a different header or sequence is a different digest, so it is in \(\Delta\) and is not signed. Duplicate identifiers inside one release are still refused.

Lengths are `len(sequence)` after `read_fasta_fast` removes `\n` and leaves `\r`. The separator of the stream is not stored. `sigma` inserts `S` itself (`nrec/nrec.py:43-57`). `halo` adds one to the sequence length on the new release (`engineering/fast_update.py:75-84`). Storing length + 1 would disagree with both.

`read_fasta_fast` takes the id with `header.split()[0]`. `diamond_id` stops at the first character in `ID_DELIMITERS` (`halo/contract.py:24-37`). Those cuts differ, and `check_records` refuses the difference (`halo/contract.py:52-53`). The index stores the parsed id. It does not store the header, so load cannot rerun `diamond_id(header) == id`. Build runs that check. Load reruns uniqueness of the stored ids and refuses a stored token for which `diamond_id(token) != token`.

## Lifecycle

### Initial build, outside \(T_U\)

`build_index(fasta, out)` runs in cache preparation, from the same path `stock` received as `db_fasta`. P0 left the cache fill untimed. This build is untimed too.

1. Capture the file once with the helper in correction B. `source_sha256` is the digest of that buffer. `source_suffix_gz` is `path.suffix == ".gz"` on the path whose suffix the snapshot copied. `records` are `read_fasta_fast` of the snapshot. The frozen parser is not reimplemented.
2. `check_records(records, ..., hashes=False)`.
3. One loop: `entry_hash` once, `setdefault` on the digest, refuse if the stored index differs, append digest, id, and `len(sequence)`. `hashes()` is not called.
4. Write `out` with a provisional name in the same directory, fsync, `os.replace`. A failed check raises before the replace.

`check_records` reports identifier failures before hash failures (`halo/contract.py:49-64`). The builder keeps that order. A header for which `split()` returns no token raises `IndexError` inside `read_fasta_fast`. The maintained handler does not catch `IndexError` (`halo/update.py:167`). This module does not add a catch.

### Cache binding

`stock` does not write cache metadata and does not return a reference digest (`halo/update.py:47-59`). The bench writer stores `binary_sha256`, `theta`, `cache_sha256`, `query_sha256`, and `stock_layout` (`carc/bench/run_bench.py`). `verify_facts` checks algorithm and block shape (`halo/contract.py:113-118`). None of those fields is the FASTA. A cache of a different reference, the same query, the same binary, and the same \(\theta\) passes the frozen check, and shared accession strings are then treated as stable evidence (`halo/update.py:113-116`).

The indexed update still performs those five checks. It also requires:

| Added field | Required value |
|---|---|
| `reference_sha256` | SHA-256 of the bytes passed to `stock` as `db_fasta`. Must equal the live hash of `old_fasta` and the index header. |
| `reference_n` | `stock`’s `n_ref`. Must equal the index `n`. |

`halo.update` ignores unknown keys, so existing metas still load there. They do not load here. The registered benchmark writer is not modified. A preparation step outside `carc/bench` writes the two fields. The next index is not compared to this cache. Its source is the new release. The stock search of that new release is the next preparation, and this update does not call `stock`.

### Update

```python
def update(
    *,
    diamond: Path,
    old_fasta: Path,
    index: Path,
    new_fasta: Path,
    query: Path,
    cache: Path,
    cache_meta: dict,
    work: Path,
    theta: list = THETA,
) -> dict:
    """SHA-256 old_fasta bytes; do not parse them.
    Load index. Parse, validate, and entry-hash new_fasta once.
    Full sigma on every retained entry.
    Publish work/update_output.m8 and work/release_index.idx
    only after the publication predicates pass.
    Do not read a prebuilt index of new_fasta. Do not call stock."""
```

`theta` defaults to `THETA`, as in `halo/update.py`. The W1 cache was built with `THETA_NR`. The caller passes `theta=THETA_NR`.

Order:

1. The five frozen cache checks, then `reference_sha256` and `reference_n`.
2. Live SHA-256 of `old_fasta.read_bytes()` and the suffix check, inside the update timer. Load the index. No parse of \(E_0\). A failed load raises `ContractError` and does not call `read_fasta_fast` on `old_fasta`.
3. Capture `new_fasta` with the helper. `check_records(..., hashes=False)`, then one `entry_hash` loop. The next index’s `source_sha256` is the helper’s digest. Sequences and headers stay in memory.
4. Capture the query with the helper and `check_records(..., hashes=False)`. The query is not entry-hashed and not indexed. It is not parsed again.
5. \(\Delta\), \(N_{\mathrm{rec}}\), and \(R\), with \(H_1\) built once.
6. Discovery, replay, filter, and the tripwire, using the statements in `halo/update.py:94-155` and the imported `run_diamond`, `check_preconditions`, `check_log`, `halo`, and `write_fasta`. `selection`, `nrec`, `diff_fast`, `contexts_fast`, and `hashes` are not called.
7. Write `update_output.provisional.m8` and `release_index.provisional`. Validate both. Rename them to `update_output.m8` and `release_index.idx` only when every predicate is true, including tripwire 0. Write `completion.provisional` naming those two files and the checksums, then rename it to `completion.json`. `status` is `PUBLISHED` only after that rename. Any earlier failure deletes provisionals that this run created and does not write the marker. A crash after a rename and before the marker leaves `status` unset or `INCOMPLETE`. A consumer rejects a directory whose marker is absent or whose checksums do not match.

Predicate `I` on this path means the index load, the new-release hash loop, and the query check succeeded. It does not mean `check_records` ran on old sequences.

The m8 may already contain the bytes the maintained update would have published while the generation is still incomplete. That is valid output content. It is not `PUBLISHED`. `status.json` is written on every return. On the success path it records `PUBLISHED` only together with the marker checksum. On an incomplete generation it records `INCOMPLETE` and does not use `PUBLISHED`. `n_raw` is absent. `removed` is \(|R|\).

### The next index

The arrays for \(I(E_1)\) are the ids, digests, and lengths from the scan. They are not read from a file that existed before the update. A file already sitting at `work/release_index.idx` is not an input. After a published update, that file is \(I(E_1)\). The following update loads it as the old index, with a cache whose `reference_sha256` is the digest of \(E_1\). Producing the index does not produce that cache.

## Algorithm

```python
delta: set[int] = set()
n_rec: set[int] = set()
for i, h in enumerate(new_identities):
    j = old.pos.get(h)
    if j is None:
        delta.add(i)
        continue
    if sigma(old.identities, old.lengths, j, 16, 32) != sigma(new_identities, new_lengths, i, 16, 32):
        n_rec.add(i)
H1 = set(new_identities)
removed = [j for j, h in enumerate(old.identities) if h not in H1]
```

`sigma` is the frozen function. The radii are written at the call. Every new index whose digest is in `old.pos` gets both calls. \(\Delta\) entries get neither (`nrec/nrec.py:97-98`). The comparison is byte equality of the serialization, including `E`, `S`, and `R` segments.

On the W1 counting update the same formulas gave \(|\Delta| = 10{,}239\), \(|R| = 9{,}118\), \(|N_{\mathrm{rec}}| = 16{,}855\), retained \(565{,}509\), and \(1{,}131{,}018\) sigma calls, which is \(2(n_1 - |\Delta|)\). This design still does those calls. It does not consult \(|\hat F| = 16{,}865\).

Duplicate detection, for identifiers and for digests, separately, identifiers first:

```python
pos = {}
for k, key in enumerate(keys):
    j = pos.setdefault(key, k)
    if j != k:
        raise ContractError(f"{kind}: duplicate at records {j} and {k}")
```

No `{h: i for i, h in enumerate(...)}`. The `removed` set is built only after the digest pass has returned. `nrec()` is not called, because its map overwrites.

### Complexity

Build is one parse and one hash of \(n\) records, plus one write. Load is one read of the index, a body hash, two uniqueness passes, and one hash of the old file bytes. The new scan is one parse and one hash of \(m\) records. Selection is one digest lookup per new record and two `sigma` calls per retained record. Each `sigma` walks \(O(B + A)\) residues and therefore \(O(1)\) records at the fixed radii 16 and 32, so the signature work is \(O(m)\). \(H_1\) is built once, and \(R\) is one pass over the old identities, \(O(n_0 + n_1)\). The next-index write is \(O(m)\). The DIAMOND calls are unchanged.

### Frontier, later

A subsequent ablation may skip `sigma` on the interior of maximal runs \(p_{i+1} = p_i + 1\) under the 16/32 interior predicate. P0 observed \(N_{\mathrm{rec}} \subseteq \hat F\) on this one pair, with 10 frontier entries outside \(N_{\mathrm{rec}}\), and a work-count factor \(1{,}131{,}018 / (2 \times 16{,}865) = 33.53\). That inclusion is not a premise of this design. Grouped replay is later still. Replay search stays the maintained search. Its pass T median wall is \(4.680\,\mathrm{s}\).

## Validation

Before the position map and before any `sigma` call, in order:

1. Magic, header JSON, `kind`, `schema`, `radii == [16, 32]`, and the five function-source digests against the imported functions.
2. Live SHA-256 of `old_fasta` equals `source_sha256` and `cache_meta["reference_sha256"]`. `old_fasta.suffix == ".gz"` equals `source_suffix_gz`. Same bytes renamed from `.gz` to `.faa` keep the digest and change the parse; the suffix flag is what refuses that.
3. Body SHA-256 equals `body_sha256`. The walk consumes exactly the body. `n` equals the records consumed. `reference_n` equals `n`.
4. Framing, empty id, sequence length 0, `diamond_id(stored id) != stored id`.
5. Identifier `setdefault` over the whole list, then digest `setdefault` over the whole list.

The five cache checks run before this, and they are not replaced by it.

A body digest match is a SHA-256 assumption about the arrays, not a proof they are the arrays `entry_hash` and `len(sequence)` would have produced. The qualification’s from-scratch comparison is what ties them: `sigma` from the loaded index equals `sigma` from a parsed list, on the build that qualifies the index, before any search is treated as evidence. A later update does not repeat that parse.

## Cost

Numbers are pass T column medians from job 14320249 unless noted. They are not one repetition. Counts are job 14320888. Sigma was not timed. \(M' = 1.5\,\mathrm{s}\) is the constant in the P0 arithmetic (`arithmetic_not_a_prediction` in `p0_corrected.json`). The median of the three per-repetition metadata-only values is \(8.988\,\mathrm{s}\), and \(\tilde T_F\) over that value is \(2.439\). Neither is a measured index time.

The four names partition the measured update. They are not four quantities the index receives.

| Name | Measured | What it contains |
|---|---|---|
| \(T_{\mathrm{parse}}\) | \(2.920\,\mathrm{s}\) | one stage, three files, lengths 574,627; 575,748; 1,000 |
| \(T_{\mathrm{identity}}\) | \(2.429\,\mathrm{s}\) | both releases’ `entry_hash` (\(1{,}150{,}375 = n_0 + n_1\)) plus the query id check, which adds no hash |
| \(T_{\mathrm{signature}}\) | diff stage \(3.929\,\mathrm{s}\) | `hashes` twice, `contexts_fast` twice, `diff_fast` once, \(1{,}131{,}018\) `sigma` calls. Pass D isolated `diff_fast` at median \(0.317\,\mathrm{s}\) inside a ~\(3.89\,\mathrm{s}\) diff stage. The other ~\(3.57\,\mathrm{s}\) was not split. Sigma has no runtime inside it. |
| \(T_{\mathrm{other}}\) | the rest of \(T_U\) | select \(0.346\), halo \(0.056\), write \(0.123\), \(b_d\) \(0.161\), \(b_r\) \(0.335\), \(s_d\) \(1.711\), \(s_r\) \(4.680\), filter \(0.105\), \(\varepsilon\) \(0.492\), as column medians |

No measured stage disappears in full. The old file’s share of \(2.920\,\mathrm{s}\), the old release’s share of \(2.429\,\mathrm{s}\), and the portion of the diff remainder that is `hashes` of the old release plus both context builds, are unmeasured. The new-release digest is paid once here and is inside both the identity stage and the unsplit remainder today. \(s_r\) alone is about \(4.68\,\mathrm{s}\) and this design does not change it.

| Operation | Class |
|---|---|
| `read_fasta` of old | replaced by index load, the live file hash, and the header checks. The hash is not a parse and is not assigned any share of \(2.920\,\mathrm{s}\). |
| `read_fasta` of new | performed once per new-release record |
| `read_fasta` of query | retained unchanged |
| `check_records` on old, `hashes=True` | performed at initial build. Load rechecks stored ids and digests and does not re-hash sequences. |
| `check_records` on new | `hashes=False` once, then one retained `entry_hash` |
| `check_records` on query | retained unchanged |
| `entry_hash` on old | moved to initial build (\(574{,}627\) calls leave the update) |
| `entry_hash` on new | performed once per new-release record (\(575{,}748\)) |
| `hashes` on old and on new | eliminated from updates. The new digest is the scan’s single hash, not a second pass. |
| `contexts_fast` on old and on new | optional diagnostic, off the production path. Sigma does not read those windows. |
| `diff_fast` membership for \(\Delta\) and removed | retained, recomputed from the loaded digests. The \(0.317\,\mathrm{s}\) wall also contains the \(N_{\mathrm{raw}}\) loop, so it is not a pure removal. |
| `diff_fast` \(N_{\mathrm{raw}}\) and the cause loop | optional diagnostic, off the production path |
| `sigma`, all \(1{,}131{,}018\) calls | retained unchanged |
| `halo` (3), both select blocks, three FASTA writes, four DIAMOND calls, both filters | retained unchanged |
| cache, binary, query, provenance checks | retained, and the two reference fields are added |
| status write and m8 rename | retained |
| write of \(I(E_1)\) | new, inside \(T_U\), unmeasured |

Update latency, with every retained check inside some term:

\[
T_U = T_{\mathrm{load/validate\ old\ index}} + T_{\mathrm{scan/validate/hash\ new}} + T_{\mathrm{selection}} + T_{\mathrm{execution}} + T_{\mathrm{publication}} + T_{\mathrm{write\ next\ index}}.
\]

- Load/validate: live file hash, index predicate, body hash, uniqueness, and the cache, binary, query, and provenance checks that today sit in \(\varepsilon\) before parse.
- Scan: one new-release read, `check_records(hashes=False)`, one `entry_hash` per new record.
- Selection: \(\Delta\), removed, and both sigma calls per retained entry. The first select block’s name-set work stays with execution if it is only assembling \(\Delta \cup N_{\mathrm{rec}}\) after this loop. The pass T diff stage is the ancestor of this term and is not equal to it.
- Execution: query parse and query check, the cache-to-\(U\) select block, three halo calls, three FASTA writes, `check_preconditions`, four DIAMOND calls, `check_log`, both filters.
- Publication: provisional m8, tripwire, predicate conjunction, m8 rename, output hash, `status.json`.
- Write next index: provisional index and the replace onto `work/release_index.idx`. The FASTA write stage is a different write.

Initial construction, reported separately and not inside \(T_U\): old parse, old `check_records`, old `entry_hash`, old duplicate refusal, and the write of \(I(E_0)\). Those seconds were not measured. The streaming hash of the old file on the update was not measured either. It is not \(0\,\mathrm{s}\) and it is not \(T_{\mathrm{parse}}\).

Savings supported by measurements: the call counts that leave the update (one of three `read_fasta` calls, \(574{,}627\) of the `entry_hash` calls, both `hashes()` passes, both `contexts_fast` calls, the \(N_{\mathrm{raw}}\) loop). Savings that require a future measurement: every second those calls occupy, the load, the live file hash, and the next-index write. Those three added costs can erase the unmeasured old-release share. The files do not show which way the sum goes.

## Correctness

The differential, indexed module against unmodified `halo.update`, same binary, same \(\theta\), same query, same cache bytes:

\[
\Delta_{\mathrm{new}} = \Delta_{\mathrm{baseline}}, \qquad N_{\mathrm{rec,new}} = N_{\mathrm{rec,baseline}}, \qquad C_{q,\mathrm{new}} = C_{q,\mathrm{baseline}}.
\]

Also: bytes of `P_disc.faa`, `P_q.faa`, and `P_rep.faa`; bytes of `update_output.m8`; tripwire 0 on publishing cases; the same refusal class and the absence of both durable names on required refusals. Sets, not cardinalities. W1’s \(16{,}855\) is a count of one set. `removed`-set equality is an additional witness that the old digest list was complete. It is not a publication output: `halo.update` never reads `removed`.

Dropping \(N_{\mathrm{raw}}\) does not change the m8 while \(\Delta\) and \(N_{\mathrm{rec}}\) match `selection`. Discovery, `stable_ok`, `cand`, \(U\), both halos, and the tripwire read `sel` or `cand` (`halo/update.py:95-148`). On W1 the m8 and \(C_q\) also match the raw rule (`nrec/RESULT.md`), so they do not distinguish the sets. The protection is \(N_{\mathrm{rec}}\) set equality and `P_disc.faa` against the rec path. `carc/perf/p0_correct.py` stops when status `n_raw` is not 6,046. That harness is not the oracle. \(N_{\mathrm{raw}}\) is not put back on the production path to satisfy it.

| Case | What catches it |
|---|---|
| Insertion at the first record, between records, or after the last | \(\Delta\) contains the new index; neighbors whose walk now includes it are in \(N_{\mathrm{rec}}\). Set equality against `selection`. An insertion far from a focal window is in neither set for that focal record. |
| Deletion | Neighbors change `sigma`. A cache row for the deleted id fails `s in stable_ok`. `P_disc.faa` grows when neighbors enter `sel`. A pure deletion can have \(\Delta = \emptyset\). |
| Move, or a swap of two adjacent records | The moved digest is not in \(\Delta\). Its `sigma`, and the `sigma` of records whose window gains or loses it, changes when neighbor digests or lengths change. A move that preserves the residue slice is in \(N_{\mathrm{rec}}\) and not in \(N_{\mathrm{raw}}\). |
| Short records | The walk crosses separators until 16 residues are covered on the left and 32 on the right. Lengths in the index are sequence lengths. Qualification compares `sigma` bytes on runs of length 1, 2, and 3, and \(N_{\mathrm{rec}}\) for an edit just inside and just outside the cover. |
| File edges | `sigma` emits `E<n>` off either end (`nrec/nrec.py:41-42`, `50-51`). Qualification compares those bytes for index 0 and index \(n-1\), including a file shorter than \(16 + 32\). Empty input still reaches `check_preconditions`, which refuses non-positive letter counts. |
| Masking-sensitive edits | A change outside the raw window and inside the contributing record, a far-end lengthening, and a header-only change leave the raw slice equal and change the digest inside the `R` segment. The focal index is in \(N_{\mathrm{rec}}\) and not in \(N_{\mathrm{raw}}\). W1’s m8 is the wrong oracle. At least one fixture from `nrec/test_nrec.py` (`test_edit_neighbor_outside_raw_window`, `test_neighbor_length_change_far_side`, `test_header_only_change`) is in the matrix. This design does not re-prove the tantan claim. It requires the same \(N_{\mathrm{rec}}\) the maintained path computes. |
| Duplicate id or hash, new release | `check_records(hashes=False)` then the digest `setdefault`, before `pos = {id: i}`. `ContractError`, no durable m8, no durable index. |
| Duplicate id or hash, old release | The loader’s two `setdefault` passes, before `pos` exists. A planted duplicate whose body digest was recomputed fails here and not on the checksum. |
| Duplicate query id | Frozen `check_records` on the query. No discovery FASTA, no durable names (`halo/test_halo.py`). |
| Incompatible metadata | The five frozen checks plus schema, radii, the five source pins, body digest, live source digest, suffix flag, `reference_sha256`, and `reference_n`. M0 is a refusal, not a conversion. |
| Corruption | Body digest, truncated file, trailing bytes, `n` mismatch, a flipped length. All `ContractError`, before the map. |
| Interrupted write | Loader opens only `work/release_index.idx`. A short provisional fails the body check and is not that name. Refusal leaves both durable names absent. The provisional m8 may remain, matching `carc/qualify.py`. |
| Stale index, replaced FASTA | Live hash mismatch. If the live file is not hashed, the design is rejected. |
| Parser drift | Function-source pins. A later parser that also strips `\r` changes lengths and digests while the file digest is unchanged. The source pin refuses it. A schema integer would not. |
| Publication refusal | Tripwire and contract failures use the same predicate conjunction as the m8 rename. The durable index is not created. A DIAMOND failure stays `EXECUTION_FAILURE`. |

Residuals that remain after those checks:

- Equal digests across releases are treated as one record. That is the collision assumption, not structural equality.
- A body-digest match after a modification is the same assumption about the arrays.
- A crash between an artifact rename and the marker leaves files on disk and an incomplete generation. The consumer rejects it. The m8 is not rolled back and is not reported `PUBLISHED`.
- The old-file live hash and a later replacement of that path are ordered by the single read inside the update. The new file’s digest is the buffer the snapshot parser consumed.
- The pins cover the Python functions this path calls. They do not cover DIAMOND’s FASTA reader. The maintained path has the same limit: `check_records` equates the printed id with the parsed token and does not equate sequence bytes.
- Reimplementing discovery, replay, filter, and the tripwire in the new module can diverge from `halo/update.py`, because that file stays frozen. Qualification compares the outputs. It does not assume the transcription is faithful.

## Qualification

No job is submitted with this document. When implementation exists, one comparison job uses the P0 shape: one non-exclusive node, `--constraint=epyc-7513`, 8 CPUs, 16 GB, account `biyik_1165`, partition `main`, a fresh scratch directory. The pass condition is the differential. A time is recorded and is not a pass condition. Do not report \(1.5\,\mathrm{s}\) or \(3\times\). Do not rerun or replace the registered benchmark. Do not run frontier skipping or grouped replay. Do not edit the frozen files.

Before any search is treated as evidence: build \(I(E_0)\), time it as \(T_{\mathrm{index0}}\) outside the update, and check `sigma` from the loaded index against `sigma` from the parsed list. Then one W1 indexed update against `halo.update`: set equality of \(\Delta\) and \(N_{\mathrm{rec}}\) (counts 10,239 and 16,855 are not the check), \(C_q\), the three subset FASTAs, the m8 bytes, tripwire 0. The index written after `PUBLISHED` equals a from-scratch build of \(I(E_1)\).

Also, without a new evaluation draw: the insert, delete, and move cases; the short-record and file-edge cases; the three masking fixtures; live-file replacement; the `.gz` suffix flip; wrong schema, flipped body byte, truncation, wrong radii, a source pin that does not match the running function, a cache whose reference digest does not match the index, and a cache of a different reference with the same query and binary; duplicate id and duplicate hash on the old index and on the new FASTA; the `\x01` header, empty sequence, and empty id; the two publication refusals already in `carc/qualify.py` (duplicate query id, and one deleted stable cache row). A refusal that publishes either durable name fails. A failed load that parses \(E_0\) and continues fails. A clean W1 m8 with a different \(N_{\mathrm{rec}}\) set fails. Frozen-file hashes must match the protocol before and after.

## Implementation

Implement `halo/release_index.py` with `build_index`, `load_index`, and `update` as specified here. Import `run_diamond` and `sha256` from `halo.update`. Do not modify `halo.update`. The first code to write is the format, the loader checks, and the sigma loop. The DIAMOND half is a transcription of `halo/update.py:94-159` and is qualified by output comparison, not by review of the transcription alone.

## Unknowns that would reject the design

Reject an implementation of this text if any of the following hold.

1. The loader does not hash the live \(E_0\) bytes, or the expected digest is taken from the header.
2. Parser or sigma identity is a string or `SIGMA_VERSION` rather than the five function-source digests.
3. There is no body digest, or it is checked after the position map or after a `sigma` call.
4. Duplicate ids or digests are handled by dict overwrite, or the map is built before the refusal. That includes calling `nrec()` or `diff_fast` on an unchecked list.
5. The match key is the parsed identifier, or the index is expected to reproduce subset FASTA bytes. It has no sequences and no full headers.
6. The new-release path skips `check_records` entirely, or its hash loop can report a duplicate hash ahead of a later duplicate id.
7. The path calls `selection()` or `fast_update.update` and still claims contexts and \(N_{\mathrm{raw}}\) are off the production path.
8. Any retained entry skips `sigma`.
9. Index load failure falls back to parsing \(E_0\).
10. `PUBLISHED` is reported without a valid completion marker, or a failed index load parses \(E_0\).
11. The checks are patched into a frozen file.
12. The qualification oracle is W1 m8 equality, \(C_q\) equality, or \(|N_{\mathrm{rec}}| = 16{,}855\) without the set.
13. Equal identity digests are described as structural equality.

Unknowns that do not reject the text, and that a measurement would have to answer: the seconds in the old share of parse and identity, the seconds in the unsplit diff remainder, the cost of the live file hash, the cost of loading the index, and the cost of writing the next index. Until those are measured, this design does not say that metadata falls, and it does not say that it reaches \(1.5\,\mathrm{s}\).
