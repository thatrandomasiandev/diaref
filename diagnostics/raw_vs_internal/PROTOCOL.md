# Raw-context sufficiency investigation (registered diagnostic)

Registration is the git commit containing this file, `run_registered.py`, `cases.py`, `diag_lib.py`, `diag.patch`
and `build_diag.sh`. A correctness investigation, not a speed experiment. Frozen pilots, the benchmark,
the independent validation, and their outcomes are not modified.

## Hypothesis under test
For DIAMOND 2.2.5, source `6dc57174369ba131d35a21db9735a48ac01e6610`, ARM NEON build, the pilots' θ
(`--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2`, double-indexed, one
reference and one query block):

> **H (raw ⇒ internal).** For an unchanged retained record x, C₁₆,₃₂^raw(x; X₀) = C₁₆,₃₂^raw(x; X₁) implies
> C^internal(x; X₀, θ) = C^internal(x; X₁, θ).

C^internal(x; X, θ) is defined per axis as the `letter_mask`'d bytes of the packed, masked sequence buffer that
`FingerPrint::load` reads for seeds in x: offsets [start−16, start) and [end, end+32) relative to x in that buffer,
plus x's own bytes [start, end) (included because transformed bytes inside x could in principle depend on
surroundings). Reference axis: the target block buffer. Query axis: the query block buffer.

**Source-based prediction** (`REPORT.md`): H is false on both axes in this configuration. Tantan masking
(enabled by `--comp-based-stats 1`) is computed over each neighbor's whole sequence, and the masked letters
inside the window can change when the neighbor changes outside it. **Exploratory runs before this registration
(`explore.py`, `explore2.py`) already found one such case** (reference axis: neighbor tail `AP`×10, edit 17
from its end). Cases with geometries run in exploration are flagged `explored_geometry` and reported separately.
They are not independent confirmation.

## Instruments (hashes verified at start; mismatch → INVALID)
| Item | Identity |
|---|---|
| Pinned binary (behavior) | `pilots/pilot1_halo/inputs/diamond`, md5 `f2671a9f9a3ab3e42c8e65bea223212b` |
| Diagnostic patch | `diag.patch`, SHA-256 `47b9a6fee2f3c57e252c47c90e7df95533c060c29a861a3ba469817a3743ecd5` (adds a dump before "Searching alignments" in `src/search/stage0.cpp`; active only when `DIAMOND_DIAG_DIR` is set) |
| Diagnostic binary (explanation) | `diamond-diag`, built by `build_diag.sh`; SHA-256 `c9e203e0e5c9f3c23a4e54b2c83f44a3c8c75009de7651050d4fd0deefa26dcc` |
| Swiss-Prot 2026_03 | md5 `bc9d398533e6df582b563c6c03093bd0` |
| Focal-selection source | validation query file `qv1000.faa` md5 `69626920…` and validation oracle `S_new.m8` md5 `3bee366d…`. Both were produced before this investigation; they are used only to choose boundary-touching focal records |

## Case matrix (`cases.py`, fixed; 220 per axis = 214 tests + 6 positive controls)
| Category | Side | Construction | Mutation (length-preserving substitution; replacement = first of `WHMC` ≠ original) | n |
|---|---|---|---|---|
| LC (low complexity, straddling) | before | P = 80-residue mixed body + tail `(motif)^∞[:k]`, motif ∈ {Q, AP, SGG, PEPE, KKE, ST}, k ∈ {18, 20, 22, 26} | P at distance d ∈ {17, 18, 20} from its end (d ≤ k) | 66 |
| LC | after | S = head `(motif)^∞[:k]` + body, k ∈ {33, 36, 40, 46} | S index ∈ {31, 32, 34} | 72 |
| MX (mixed composition) | before | P = a real Swiss-Prot protein (6 distinct) | distance ∈ {17, 24, 40, 64} | 24 |
| MX | after | S = a real Swiss-Prot protein (6 distinct) | index ∈ {31, 40, 64, 100} | 24 |
| SH (short, transitive halo) | before | PP = body + `motif^∞[:20]` (AP, Q); P short, length ∈ {3, 6, 9} | PP at distance (14−len)+1+j, j ∈ {0, 2} | 12 |
| SH | after | S short, length ∈ {3, 6, 9, 12}; SS = `motif^∞[:40]` + body | SS index (30−len)+j, j ∈ {0, 2} | 16 |
| PC (positive control) | before | P = real protein | P's **last residue** (inside the context) | 6 |

Seeds: focal records `Random(20261121)` (reference axis) / `Random(20261122)` (query axis), sampled from records with a
boundary-touching alignment (start ≤ 16 or end > length − 32) in the validation oracle; fillers `Random(20261123)`;
bodies and real neighbors `Random(20261124)` from Swiss-Prot entries of length ≥ 120, excluding focal records. Each case
is a block `[filler, (PP), P, x, S, (SS)]`; blocks are separated by fillers of ≥ 120 residues, so focal windows don't
overlap other cases. All cases of an axis are run in one X₀ file and one X₁ file. Every other record's changes lie
outside each focal record's context, which is asserted mechanically for every case.

**Mechanical assertions (any failure → axis INVALID):** same identities and order in X₀ and X₁; unique identifiers;
length-preserving edits; each focal record byte-identical; each test case's raw context equal; each positive control's
raw context different.

## Runs per axis
- **Reference axis:** X₀/X₁ are reference FASTAs (`makedb` with the pinned binary). The query file is the validation
  `qv1000.faa`. `--dbsize 209017843` is pinned (lengths are preserved anyway). The diagnostic dump covers target.
- **Query axis:** X₀/X₁ are query files. The reference is full Swiss-Prot 2026_03 (pinned `makedb`). The diagnostic dump covers query.
- Diagnostic binary: X₀ twice, X₁ once. Pinned binary: X₀ twice, X₁ once.

## Controls (any failure → axis INVALID)
- Determinism: the diagnostic dump of X₀ is byte-identical across two runs; diagnostic and pinned outputs of X₀ each repeat byte-identically.
- Build agreement: diagnostic output equals pinned output for X₀ and for X₁. *This does not prove the instrumentation is behaviorally neutral.*
- Mapping: dumped record count and lengths equal the FASTA's, in order (records are identified by FASTA position and identity, not memory address).
- Positive controls: for each PC case, the dumped byte at the edited residue of the edited neighbor differs between X₀ and X₁.

## Comparisons (per case)
- **Internal:** the number of differing bytes, X₀ vs X₁, in the focal record's before-window (16), own bytes (len) and after-window (32),
  with offsets relative to the focal record's start.
- **Behavior (pinned binary):** the focal record's output rows (reference axis: `sseqid` = focal; query axis: `qseqid` = focal), as
  an ordered byte sequence, X₀ vs X₁; missing and extra counts. Separately, whether rows of the edited neighbors changed.
  An internal difference does not require an output difference. An output difference without an internal difference is
  reported as needing further diagnosis, never attributed to the fingerprint automatically.

## Outcomes per axis
- **INVALID:** an identity, construction or control check fails, or a command fails.
- **IMPLICATION_FALSIFIED:** ≥ 1 valid test case has equal raw contexts and a differing internal byte. Counts are reported with and
  without explored geometries.
- **NOT_FALSIFIED_ON_REGISTERED_CASES:** no test case differs. This supports these cases only.

All cases run; there is no early stop on a counterexample. No changes to the case matrix, seeds or mutations after
observing outputs. A general implication is claimed only if a source argument establishes it.

## Amendment 1 (reporting bug; no change to cases, comparisons, controls or outcome rules)
The first run of `run_registered.py` (registration `98752e8`) crashed while serializing its summary: a dictionary had
tuple keys. It crashed at the first result write, so no outcome was produced or inspected. The crashed run's directory is
kept as `work_registered_crashed_attempt1/` (not git-tracked) and was not examined. The fix only renames those keys to strings
(`"LC_before"`, …). The rerun uses a fresh work directory with identical inputs, cases and rules.
