# Is raw-context comparison sufficient to detect changes in DIAMOND's internal context?

**Answer for the pinned configuration: no, on both axes.** The registered challenge (`PROTOCOL.md`, commits `98752e8`
and `a7394eb`; raw output `results/result.json`; case table `results/cases.csv`) found records whose raw 16/32 context
was unchanged while the bytes DIAMOND's stage-1 fingerprint reads changed. All controls passed. The source explains why.

Configuration: DIAMOND 2.2.5, source `6dc57174369ba131d35a21db9735a48ac01e6610`, ARM NEON (Apple M4 Pro),
`--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2`, automatic algorithm (double-indexed).

## 1. Source analysis (pinned checkout; *established* = read in code, *hypothesis* = not traced)
### Buffer read by the fingerprint (both axes) — established
- Stage 1 builds 48-byte fingerprints with `load_fps(..., work_set.cfg.target->seqs())` and `load_fps(..., work_set.cfg.query->seqs())`
  (`src/search/hamming/kernel.h:62,64`). `load_fps` calls `FingerPrint::load(seqs.data(loc), ...)` for each seed location
  (`src/search/hamming/finger_print.h:207–215`).
- On ARM NEON, `FingerPrint::load` reads `q−16 … q+31` as three 16-byte loads and applies `letter_mask` to each
  (`finger_print.h:146–150`; SSE and AVX2 variants at `:110`, `:69`). `q` points at the seed's first residue in the packed
  buffer. The `left_most` filter in stage 2 calls the same `load` (`src/search/left_most.h:43–46`).
- `letter_mask(x) = x & 31` when `SEQ_MASK` is defined (`src/basic/value.h:71–77`; NEON overload follows). `SEQ_MASK` is ON by
  default (`CMakeLists.txt:37,73–74`). This strips the seed-mask bit (bit 7, `Masking::bit_mask`, `src/masking/masking.h:48`) but
  keeps the hard-mask letter.
- **Offsets relative to the record:** a seed at record position *j* reads record-relative positions *j−16 … j+31*. Seeds lie inside the
  record (`src/search/seed_array/seed_iterator.h:169,210`: iteration bounded by the record's length). So the bytes read outside
  the record are at most 16 before its start and at most 31 after its last residue. The fingerprint load itself
  has **no** record-boundary clipping; the width alone does not imply a record-boundary guarantee.

### Packing, separators, file edges — established
- `SequenceSet` = `StringSetBase<Letter, Sequence::DELIMITER, 1>` (`src/data/sequence_set.h:25`): one delimiter after each
  record (`src/data/string_set.h:83–88`), and `PERIMETER_PADDING = 256` delimiter bytes before the first and after the last record of a block
  (`string_set.h:36,41,46–52`). `DELIMITER = DELIMITER_LETTER = 31` (`src/basic/sequence.h:33`, `value.h:62`).
- Encoding: residue → index in `ARNDCQEGHILKMFPSTWYVBJZX*_` (`value.h:53`), with the mask letter 23 = `X` (`value.h:59`).
  Encoding is per residue (many-to-one for ambiguous letters), so equal raw residues give equal encoded bytes.

### Masking before the read — established
- `--comp-based-stats 1` (`HAUSER`) selects `MaskingMode::TANTAN` (`src/stats/cbs.h:177–181`). This sets both query and target
  masking to TANTAN (`src/run/config.cpp:128–141`).
- Target block: `mask_seqs(cfg.target->seqs(), Masking::get(), true, ...)` when not lazy (`src/run/double_indexed.cpp:126–128`). An
  unmasked copy is saved first (`:120`). Lazy masking applies only to non-double-indexed algorithms (`:316`).
  Query block: `mask_seqs(options.query->seqs(), ...)` (`:756–758`).
- `mask_seqs` masks **each record separately**, passing `seqs.ptr(i), seqs.length(i)` (`src/masking/masking.cpp:226–258`).
  `Masking::operator()` calls tantan with `mask_mode = 1` (hard mask; no table) (`masking.cpp:165–175`).
- Tantan (`src/masking/tantan.cpp:102–203`) reads only `seq[0 … len)` and writes `seq[i] = mask_char` where the posterior repeat
  probability is ≥ the threshold (`:191–198`). Its `thread_local` buffers are fully rewritten over the indices it reads, so
  **a record's masked bytes depend only on that record** (and on fixed parameters). It is a forward–backward computation over the
  **whole record** (window 50), so the mask state of a residue can depend on residues far from it in the same record.
- The query seed-mask bits set during seed enumeration are cleared after search (`double_indexed.cpp:224–225`) and are invisible to
  the fingerprint anyway (bit 7 is stripped).

### Consequence — established from the above
For a record *x*, the fingerprint-visible bytes are: *x*'s own masked letters, which depend only on *x*; the delimiter; and the
**masked** letters of the neighboring record(s) within 16 bytes before and 31 after. A neighbor's masked letters near its
boundary with *x* can change when the neighbor changes **anywhere** in its sequence, including outside *x*'s raw 16/32 context.
So raw-context equality does not imply internal-context equality. Whole-record halos (which carry neighbors unchanged)
do preserve internal context, because masking is per record.

### Not traced (hypotheses)
Other cross-boundary reads (for example, ungapped extension stopping at delimiters, or `Util::Seq::clip` in `left_most_filter`) were
not traced. Nor were other θ paths (other sensitivity modes, `--masking seg`, motif masking, query-indexed mode). Floating-point
behavior of tantan across CPU architectures was not traced.

### Unpinned global found in passing — established
The automatic algorithm choice uses the database's **actual** letters, not `--dbsize`. It selects double-indexed if
`db_letters < 256 MiB` (`double_indexed.cpp:64,283–291`). Swiss-Prot (209 M letters) and all its subsets stay double-indexed. For a
full database ≥ 256 M letters, the full run could be query-indexed (with lazy target masking) while subset runs are double-indexed.
That is an unpinned global, so `--algo` would have to be pinned.

## 2. Property tested
For an unchanged retained record *x* and ordered inputs X₀, X₁ (same identities and order):
C₁₆,₃₂^raw(x; X₀) = C₁₆,₃₂^raw(x; X₁) ⇒ C^internal(x; X₀, θ) = C^internal(x; X₁, θ). Here C^internal is the `letter_mask`'d packed
buffer bytes at [start−16, end+32) relative to *x* (including *x*'s own bytes), on the target buffer (reference axis) or the
query buffer (query axis). These are the bytes stage-1 seeds in *x* can read.

## 3. Registered results (all controls passed on both axes)
Controls: both diagnostic dumps deterministic; diagnostic and pinned outputs deterministic; diagnostic output = pinned output on X₀ and X₁
(*this doesn't prove the instrumentation is neutral*); records mapped by position and length; 6/6 positive controls detected.

| | Reference axis | Query axis |
|---|---|---|
| Test cases (raw context asserted equal) | 214 | 214 |
| **Cases with a differing internal byte** | **20** (19 outside the exploratory geometry) | **22** (21 outside it) |
| LC before / LC after | 10/66, 10/72 | 10/66, 10/72 |
| MX before / MX after (real proteins) | 0/24, 0/24 | 0/24, **2/24** |
| SH before / SH after (short, transitive) | 0/12, 0/16 | 0/12, 0/16 |
| Focal record's own bytes differ | 0 | 0 |
| Focal output rows differ (pinned binary) | 0 | 0 |
| Output differs without an internal difference | 0 | 0 |
| **Outcome** | **IMPLICATION_FALSIFIED** | **IMPLICATION_FALSIFIED** |

Where the bytes differ: before-window offsets −16 and −15 (the neighbor's residues 15–14 from its end), and after-window indices 3–7
(the successor's residues 2–6). On the query axis, two real-protein cases also differ at indices 28–30. Nearly all changes are mask
flips (23 ↔ a residue code); see `results/cases.csv`. In this sample, no internal difference changed the focal record's output.
Fingerprint differences do not always flip the stage-1 decision; an output effect on other records or queries is not excluded.

The real-protein (MX) cases differ only on the query axis, although the neighbor sequences are the same on both axes.
The reason was not diagnosed (the record layout and fillers are the same; it could be differences between the query and target
masking paths). That is an open question, not a claim.

Process notes: one exploratory counterexample was found before registration (`results/explore2.json`). Its geometry (4 cases)
is flagged and excluded from the "outside exploratory geometry" counts. The first registered run crashed while serializing
its summary, before producing any outcome (Amendment 1). It was rerun unchanged in a fresh directory.

## 4. Status of the implication
| Axis | Status in the pinned configuration |
|---|---|
| Reference | **False.** Counterexamples with valid controls, including 19 outside the exploratory geometry |
| Query | **False.** Same; also on 2 real-protein neighbors |
| General (other θ) | Not tested. The source argument predicts the same failure whenever per-record masking with long-range dependence (tantan) is on |

**What remains true (source-established):** masking is per record, so (i) a record's own internal bytes depend only on that
record, and (ii) a halo of **whole, unchanged** neighbor records reproduces internal context exactly. So the replay step
(Proposition 1, part 2) is not affected. The failure is in **detecting** neighbor change for selection (Lemma 1, the e ∉ Δ⁺ case).

**Effect on the method:**
- **Reference axis.** A stable entry next to an *edited* neighbor (in Δ) whose edit lies outside the stable entry's raw window
  can have changed internal context but not be in N. Its cached candidates are then trusted, and it is not rediscovered. New hits on it
  could be missed, so (CC) is not guaranteed by Lemma 1. Lost hits are harmless (the replay just doesn't report them).
- **Query axis.** The method never changes queries between cache and update, and query halos use whole records. So this falsification
  has no effect on the current method; it would matter only if query records could change.

## 5. Proposed repairs (each needs its own registration and evaluation; nothing is changed now)
1. **Record-level context (stronger metadata), justified by the source:** mark a stable entry as neighbor-changed if the identity
   (hash) of **any record overlapping its 16-before / 31-after byte reach** changed, or that set of records changed. Because masking is
   per record and depends only on the record, equal identities of all overlapping whole records (plus equal delimiter and padding
   layout) imply equal internal bytes under the traced code path. To evaluate: inflation of N on real releases (pilot 4's update
   had 3,859 neighbor-changed entries next to changed or inserted records under raw contexts); equivalence and exactness re-runs.
2. **Conservative invalidation:** treat every entry adjacent to any Δ or removed record as changed. This is simpler, and a superset of option 1.
3. **Narrower supported configuration:** declare the method valid only for masking modes without long-range dependence (e.g.
   `--masking none`). That changes the stock output contract, so it is not a substitute for the default.
4. **Pin `--algo 0`** in the command contract for any database at or above DIAMOND's auto-selection threshold (separate from O3).
