# O7 → O4 → O6 → O5 on CARC: source analysis, enforcement and evidence

**Source:** DIAMOND v2.2.5, commit `6dc5717` (tree `0315bcd`). Line numbers refer to that tree.
**Methods:** the source was read on the Mac (reading only). Every build and test ran under Slurm on CARC.
**Results:** registered results are in `carc/osuite/RESULT.md` and qualification in `carc/QUALIFICATION.md`.

## Platform: what the CARC executable does (re-established, not assumed)
- **Selected implementation: established, not inferred.**
  - *Compile time:* on x86, `generic`, `sse4_1` and `avx2` objects are compiled (`CMakeLists.txt:206–247`), with
    AVX-512 off (`:41`; the cache shows `WITH_AVX512=OFF`). The `ARCH_AVX2` objects get `-mavx2`, so `__AVX2__` is
    defined and `__AVX512BW__` is not. In that object, `FingerPrint` is therefore the `#elif defined(__AVX2__)` branch
    (`finger_print.h:59–78`). The flags are in the build log (`carc/BUILD_MANIFEST.md`).
  - *Run time:* `SIMD::init_arch` chooses from CPUID (`util/simd.cpp:52–120`). DIAMOND's own `--log` reports
    `CPU features detected: ssse3 popcnt sse4.1 avx2`.
  - *Observed:* with gdb breakpoints on the unmodified production binary, only `Search::ARCH_AVX2::run_stage1` (512
    hits) and `ARCH_AVX2::search_shape` were entered (probe 14307529).
  - *Disassembly:* the `ARCH_AVX2::stage1_*` kernels contain ymm `vpand` and `vmovdqu`, and the `ARCH_SSE4_1`
    ones do not (probe 14307534).
- **Fingerprint load, AVX2** (`search/hamming/finger_print.h:69–78`): one 32-byte load at `q−16` and one 16-byte
  load at `q+16`, both through `letter_mask` (`basic/value.h:90–96`, `x & 31` with `SEQ_MASK` on). The window is
  `q−16 … q+31`, the same 48 bytes as the NEON path (`:141–150`) and the SSE path (`:110–118`). The radius
  (16, 32) therefore holds unchanged for this executable.
- **Buffer layout** (`data/string_set.h:36–52, 83–88`; `data/sequence_set.h:25`;
  `basic/sequence.h:33`; `basic/value.h:62`):
  - 256 padding bytes at the start of each block;
  - every record followed by one delimiter, value 31;
  - after the last record, its delimiter plus 256 padding bytes;
  - the padding character is the delimiter itself.
  
  The qualification job re-established this empirically with the diagnostic build on x86 (`carc/QUALIFICATION.md`).
- **Masking.** `--comp-based-stats 1` selects tantan for queries and targets. It runs per record and is
  architecture-independent C++ (`masking.cpp:226–258`, `tantan.cpp:102–203`); masked letters become 23. Under
  double-indexed search it runs eagerly (`double_indexed.cpp:316`).

## O7: identities
**Source.**
- DIAMOND prints `qseqid`/`sseqid` as the title cut at the first character in `" \a\b\f\n\r\t\v\x01"`
  (`output/output_format.cpp:150–164`; `util/sequence/sequence.cpp:37–38`).
- DIAMOND itself enforces no uniqueness. Duplicate identifiers would make cache rows, candidate sets and the
  filter (keyed by printed id) collapse distinct records.

**Enforcement (maintained code, `halo/contract.py: check_records`).** The check runs right after parsing and
before any identity- or hash-indexed structure is built (`halo/update.py`), and also before stock searches.
It requires:
- a non-empty identifier;
- the parser's identifier to equal DIAMOND's printed id (this catches `\x01` and similar headers);
- non-empty sequences;
- unique identifiers within each input: queries, old release, new release;
- unique entry hashes within each release.

Equal ids or hashes **across** releases stay allowed, because that is how entries match. A cache produced by a
different binary or θ is refused.

**Tests.** `halo/test_halo.py`: 14 tests, run on CARC in qualification. Qualification also ran a rejection test
with the real binary. The registered P1 then passed 7/7 (`carc/osuite/RESULT.md`). They include a test that the update
refuses before any DIAMOND call and writes no subset file.

## O4: block layout
**Source.**
- The reference block count is `ceil(letters / (chunk_size·1e9))` (`data/sequence_file.cpp:561–565`).
- Queries and references load in chunks of `block_size() = chunk_size·1e9` letters (`basic/config.h:447–449`;
  `run/double_indexed.cpp:434, 729`).
- `-b 2.0` gives 2×10⁹, confirmed by the log line `Block size = 2000000000`.
- Every (query block, reference block, shape, index chunk) prints
  `Processing query block i, reference block j/n, …`.

**Contract K.** For every stock, discovery and replay invocation:
- *preconditions:* 0 < database letters ≤ 2×10⁹ and query letters < 2×10⁹;
- *postconditions:* across **all** progress lines, the set of query blocks is {1} and the set of reference
  blocks is {1/1}.

Under these, the layout above holds by source, with one delimiter between records and 256 padding bytes ≥
max(16, 32) at both block edges. This is condition (K) of Lemma 2 and (R)(ii) of Proposition 1.

**Publication.** The update writes `update_output.provisional.m8`. It renames the file to `update_output.m8`
(PUBLISHED) only after every pre- and post-check and the tripwire pass. Otherwise the status is REFUSED, with
reasons.

**Tests.**
- Unit tests of the log parser on synthetic logs.
- The qualification layout dump (diagnostic build) re-established the x86 buffer: 16 delimiter bytes before the
  first record and 32 after the last, one delimiter between records, and masked letters equal to 23.
- Registered P2: `-b 0.0002` produced query blocks {1, 2} and reference blocks 1/5–5/5, and the log check refused.

## O6: global (database-wide and query-wide) dependencies
| Quantity | Source | Effect | Policy under θ_CARC |
|---|---|---|---|
| Actual reference letters → E-values | `run/double_indexed.cpp:926`; `stats/score_matrix.cpp:222–223` | E-values; e-value-based internal filters (gapped filter cutoffs) use the same `score_matrix` | **Pin**: subsets pass `--dbsize` = letters(E_1); stock on E_1 uses the same actual size |
| Actual reference letters → algorithm | `run/double_indexed.cpp:63–65, 283–291` (uses `options.db_letters`, the actual size, **not** `--dbsize`) | double-indexed below 256 MiB; above that, query-indexed may be chosen, which also changes masking from eager to lazy (`:316`) | **Enforce**: refuse any invocation whose database is ≥ 256 MiB; require `Algorithm: Double-indexed` in every log. An explicit `--algo` would be a separately identified configuration (not run) |
| Actual reference letters → number of blocks | `data/sequence_file.cpp:561–565` | multi-block layout and join | **Enforce** (O4) |
| Actual reference letters → ranking chunk multiplier | `align/extend.cpp:123–124` (`block_mult = max(round(letters/2e9), 1)`) | chunk size of adaptive ranking | **Preserved**: equal to 1 for every database under 256 MiB |
| Per-query set of seeded targets → **adaptive ranking with early termination** | `align/extend.cpp:114–156, 273–336` | targets are extended in score-ranked chunks; extension stops after a chunk with no new hits when the tail score drops by ≥ 5 % (`ranking_score_drop_factor = 0.95`) or falls below 25 bits (`basic/config.cpp:594–596`). Which targets a query has depends on the whole database, so a subset can change the chunks | **Not preserved by θ: OPEN.** Only queries with more seeded targets than one chunk are affected. **Correction (2026-11-16):** an earlier version of this report said `make_multiple(INT64_MAX, 32)` overflows. It does not: `util/util.h:216–217` returns `x` when `max − d < x`. There is no undefined behavior, and the chunk is `max(128, min(INT64_MAX, 400)) × 1` = **400**, which the production binary returned at run time (probe 14307997; `carc/nr/PROBE_RANKCHUNK_14307997.txt`). `--no-ranking` returns the target count instead (`extend.cpp:117–118`), so no query is chunked or stopped early. That is a separately identified configuration θ_nr (`carc/nr/`). |
| Reference sequence count, letters → output info | `align/output.cpp:42` | used only by taxonomy and pairwise/XML formats; the 12 tabular fields read none of it (`output/blast_tab_format.cpp`) | **No effect** for θ's output fields |
| Query letters → algorithm | `run/double_indexed.cpp:285`; `use_query_index` `:78–80` | only after the database-size condition, which already forces double-indexed | **No effect** under the O6 database restriction |
| Query count, query block | `run/double_indexed.cpp:711–735` | blocks (O4); output order (O5) | **Enforce** (O4) |
| Threads → seed partition bits | `run/double_indexed.cpp:314` | how seed hits are partitioned; hits are sorted afterwards (`align/align.cpp:236`) | **Pin**: `--threads 2` is part of θ. Determinism at other thread counts is O8 |
| Index chunks, shapes, extension mode, sensitivity | `run/double_indexed.cpp:313`; `align/extend.cpp:99–108`; `search/setup.cpp` | heuristic constants per sensitivity | **Constant** (default sensitivity) |
| Seed frequency masking | `run/config.cpp:156–159` (`--freq-masking` off by default) | db-wide seed counts | **Not active** under θ |
| Motif masking | `search/setup.cpp:540` | — | **Off** (`--motif-masking 0`) |
| Low-complexity seed cut, tantan | per seed, per record | — | **Local** (O2) |
| Statistics parameters (λ, K), matrix, gap penalties | `stats/score_matrix.cpp` | constants for BLOSUM62 11/1 | **Constant** |
| Composition-based statistics mode 1 | `stats/cbs.h` | per query–target composition | **Local** to the pair |
| `--min-score 40` vs e-value threshold | `basic/config.cpp:301`; `align/extend.cpp:276` | output by bit score, independent of size; the size-dependent e-value pre-extension path is disabled when `min_bit_score ≠ 0` | **Preserved** |
| `--max-hsps` default 1 | `basic/config.cpp:298` | one row per pair | **Fixed** by θ |

**Option syntax** checked against `basic/config.cpp`:
- `--min-score` (301), `-k` (272), `--motif-masking` (263), `-b` (307), `--comp-based-stats` (250), `--threads`
  (219), `--outfmt` (348), `--dbsize` (405), `--no-ranking` (404), `--algo` (419).
- At run time, the logs confirm `Block size = 2000000000` and `#Target sequences … unlimited`, and the log check
  requires both.

## O5: output ordering
**Source.**
1. *Across queries.* Alignment output goes through a `ReorderQueue` that writes buffers strictly in query-index
   order (`util/data_structures/reorder_queue.h`; `align/align.cpp:246`), regardless of thread completion. The
   query block is in file order: length sorting happens only with `--lin-stage1` or `--min-len-ratio`
   (`run/double_indexed.cpp:742–746`; `search/search.h:119–124`), and θ sets neither.
2. *Within a query.* Matches are sorted with `Match::cmp_evalue` (`align/culling.cpp:200`; `align/extend.h:70–75`):
   e-value ascending, then score descending, then **target block id** ascending. This is a strict total order,
   so the unstable `std::sort` is deterministic. Block ids follow database file order. The halo subset E′ keeps
   U in its original relative order, so ties between candidates are broken the same way in the replay as in the
   stock run.
3. *Within a pair.* `--max-hsps 1` (default) gives one row per pair. Which HSP is kept depends only on the pair's
   content.
4. *Filter.* Rows whose query is a halo-only query, or whose subject is a halo-only reference record, are removed
   without reordering.

Given content fidelity (Proposition 1, part 2) and K, which makes block ids file-ordered within one block, the
order of retained rows equals the stock order. **Tests:** osuite part B (registered cases with constructed
ties, identical sequences under distinct ids on both inputs, duplicated domains, shifted subset positions and
interleaved halo-only records), with ordered bytes compared and no sorting. Result: EXACT, with the ties exercised
(18 tied groups; 4 groups at shifted subset positions).

## Classification
See the table in `carc/osuite/RESULT.md`:
- O7 and O4: ENFORCED AS A CONTRACT RESTRICTION;
- O6: OPEN, because of the adaptive-ranking item (the other items are discharged or enforced);
- O5: DISCHARGED WITHIN THE STATED CONTRACT, given content fidelity;
- O1: OPEN;
- O8: SUPPORTED BY FINITE TESTS ONLY.

## θ_nr = θ_CARC + `--no-ranking` (separately identified configuration; `carc/nr/`)
**What `--no-ranking` disables.**
- `config.no_ranking` is read only at `align/extend.cpp:117`, where `ranking_chunk_size` returns `target_count`.
- So the targets are not score-sorted (`:383`), extension runs exactly one chunk with every seeded target
  (`:274`, `:300`), and the early-stop test `ranking_terminate` (`:148–156`) is never reached.
- The production probe (14307997) returned 400 under θ_CARC and the target count under θ_nr. The diagnostic
  controls (14308291) showed one chunk per query under θ_nr on W1, W2 and W5.

**What remains target-set-dependent or global under θ_nr.**
- Culling and output range with `max_target_seqs = INT64_MAX`: per-match only.
- Sorting: a total order (O5).
- Database size: pinned. The algorithm switch: enforced. Blocks: enforced. Threads: fixed.
- DP batching of targets in SIMD lanes (`dp/swipe`): **not traced**.
- The enumeration is therefore not shown complete, and O6 is not marked discharged as a whole.

**Under the original θ_CARC, the early stop executes.** On W1's stock search, query WP_097506036.1 stopped with
288 seeded targets unextended. On that input this did not change the output: θ_CARC and θ_nr stock were
byte-identical on W1–W5.
