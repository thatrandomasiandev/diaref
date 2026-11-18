# Layout-faithful replay in multi-block DIAMOND runs: a source-level feasibility analysis

*Workstream L, 2026-11-18. Source reading only: nothing was built, run or downloaded. Every line citation refers to
DIAMOND v2.2.5, commit `6dc57174369ba131d35a21db9735a48ac01e6610`, at
`Continuation to TARE/pilots/pilot1_halo/inputs/diamond-src/src/`. Paths below are relative to `src/`.*

**Status labels.**
- **proved:** follows by a short argument from facts read in source.
- **source-established:** read directly in the code.
- **source-indicated:** read in code, but a detail on the path was not traced.
- **configured:** a choice the wrapper makes.
- **unproved:** an expectation with no argument or test behind it.
- **assumed:** an open obligation (O1, O8, O6 residue).

## 0. Verdict
1. **Sufficient conditions exist, by construction.**
   - The construction uses only supported interfaces: record content (all-`X` filler records), the same `-b` as the
     stock run, `--dbsize` and `--algo 0`.
   - Given these, a reduced input E_C exists whose stock-block **edge contexts** equal the stock contexts for every
     candidate record (§4). Placement follows from the cut rule read in source (**proved**).
2. **No spanning case is infeasible.** DESIGN §3 called the spanning-group case infeasible. It is not: keeping the
   stock `-b` satisfies every spanning constraint at once (§4, §5).
3. **Row equality needs more than context equality.** It also needs an extended locality premise that allows foreign
   (filler) records in the input (**assumed**; O1 is still OPEN), plus pinned globals and a common printing path.
4. **Cost is not bounded by |C|.** Each touched stock block is padded to about M letters, so replay letters are about
   (number of touched blocks) × M. Whether filler letters are cheap is **unproved**.
5. **Production runs can check only part of the layout.**
   - Checkable: M, the actual block count, the query block, the algorithm, and the DMND's stored lengths and order.
   - Not checkable: block membership (which records landed in which block). That rests on the source rule plus
     qualification on a diagnostic build.
6. **Scope of the claim.** None of this is an "exactly when" claim. It is one sufficient construction, with its
   failure modes named.

## 1. Question and configuration scope
**Question.** Let E be an ordered reference release, C ⊆ E the candidate records (records whose rows must be
reproduced) and L the layout procedure of the binary. Is there an executable reduced input E_C such that
ctx_w(e; L(E_C)) = ctx_w(e; L(E)) for all e ∈ C? Here ctx_w is taken on the transformed block buffer, padding and
separators included.

**Three layers, kept apart throughout:**
1. **Record:** a signature that names the desired layout.
2. **Construct:** an input that produces it.
3. **Check:** evidence that a production execution actually used it.

**Configuration.**
- θ_nr = θ_CARC + `--no-ranking`: `--min-score 40 -k 0 --motif-masking 0 --comp-based-stats 1 --threads 2`, 12-column
  `--outfmt 6`, `--max-hsps` default 1 (`halo/contract.py:13–18`).
- For any multi-block stock run, `--algo 0` must also be pinned (§3, row 10). That makes a new configuration
  **θ_nr,a0**, which is not qualified.
- The stock reference is a `.dmnd` built by `makedb` (`halo/update.py:55`). A FASTA reference would follow a different
  cut rule (bytes, `sequence_file.cpp:120, 179`) and is out of scope.
- Sequential mode only. `--multiprocessing` partitions with a different rule (`legacy/dmnd/dmnd.cpp:449`, strict `>`)
  and is out of scope.
- Single query block, in both stock and replay.

**Ground rules kept.**
- Halos, dependency closure, conservative invalidation, hashing and DP are established techniques.
- Sufficient conditions only.
- A read set is not a semantic dependency set.
- Under θ_nr, exact top-k is not an obstacle (`-k 0`; and TopK(C) = TopK(E) when TopK(E) ⊆ C ⊆ E).
- O1 is OPEN, O8 has finite evidence only, and parts of O6 are unresolved.

## 2. What "context" means on the transformed block buffer
**Facts read (all source-established).**
- **Buffer layout.** A reference block's residues live in one `SequenceSet = StringSetBase<Letter, DELIMITER, 1>`
  (`data/sequence_set.h:25`).
  - The constructor fills 256 padding bytes and sets `limits_[0] = 256` (`data/string_set.h:36, 40–44`).
  - Each record reserves its length plus one delimiter (`:57–60`, `padding_len = 1`).
  - `finish_reserve` appends 256 more padding bytes (`:46–55`).
  - The padding character is the delimiter.
- **Delimiter value.** `DELIMITER_LETTER = 31` (`basic/value.h:62`).
- **DMND loading.** `read_seq_data` writes the delimiter explicitly before and after each record
  (`legacy/dmnd/dmnd.cpp:524–530`). The SEG bit mask stored by `makedb` is removed per record on load
  (`data/sequence_file.cpp:285–286`).
- **Block k, as a byte string.** The block buffer is
  `β_k = δ^256 · τ(x_s) δ · τ(x_{s+1}) δ · … · τ(x_t) δ · δ^256`, with δ = 31.
  - That gives 256 δ bytes before the first record and 257 after the last (its delimiter plus 256).
  - The CARC layout dump agrees with this (`carc/O_REPORT.md`, O4).
- **Letter values.** Letters come from the 26-character alphabet `ARNDCQEGHILKMFPSTWYVBJZX*_`, values 0–25
  (`basic/value.h:53`; `basic/value.cpp:29–33`).
  - Masking writes `MASK_LETTER = 23` (`value.h:59`).
  - `makedb` rejects length-0 sequences (`dmnd.cpp:284–285`).
- **Fingerprint read.** The read window is `q−16 … q+31` (`search/hamming/finger_print.h:69–78`). The declared radius
  is w = (b_w, a_w) = (16, 32). Reads beyond it are O1.

**Lemma A (δ-runs; proved).** In β_k, two consecutive δ bytes occur only inside the end padding.
- *Proof.* Every record has length ≥ 1, its letters are < 26, and 31 ∉ [0, 25]. So inside the record region, every δ
  is surrounded by non-δ bytes.
- *Consequence.* A separator can imitate padding for **one** byte only. Context equality at a block edge therefore
  requires that the edge be **placed**, not imitated.

**Edge-touching (definition).** For e in stock block k (first record index s, last t):
- λ(e) = Σ_{i=s}^{e−1}(ℓ_i + 1) is the number of block-content bytes before e.
- ρ(e) = Σ_{i=e+1}^{t}(ℓ_i + 1) is the number after e's own delimiter.
- e is **left-touching** iff λ(e) ≤ b_w − 2, and **right-touching** iff ρ(e) ≤ a_w − 2. Exactly then does e's window
  read at least one padding byte that an interior placement would replace with a residue.
- The left-touching records form a prefix of the block and the right-touching ones a suffix.

**Context.** ctx_w(e; β) = (β[pos(e)−b_w, pos(e)), β[end(e), end(e)+a_w)), where end(e) is e's delimiter position.
The N_rec signature extends to multi-block layouts by replacing "positions outside the file"
(`paper/sections/model.tex:140–142`) with "positions outside the **stock block**". Recording this signature (layer 1)
is trivial once the cuts are known (§3, row 1).

**Halo truncation.** The halo walk (`model.tex:170–173`) must stop at stock-block edges, not file edges. A group is a
maximal run of consecutive stock records in ⋃_{e∈C}(e ∪ H(e)) inside one stock block.

## 3. Feasibility table
Verification column: **P** = production log or production artifact; **D** = diagnostic build only; **U** = not
checkable at run time (rests on source plus qualification).

| Requirement | Source evidence | Available control | Verification | Obstacle |
|---|---|---|---|---|
| 1. Stock cut reconstruction | `.dmnd` → `load_twopass` (`sequence_file.cpp:372–373`; `dmnd.cpp:139` sets `LENGTH_LOOKUP`). Loop condition `r.seq_len > 0 && letters < max_letters` (`:222–227`), then add the record (`:231–232`): **the record that reaches ≥ M ends the block**. `putback_seqinfo` (`:258`). Final block ends at the length-0 sentinel (`dmnd.cpp:316`). M = `(int64_t)(chunk_size·1e9)` (`basic/config.h:447–449`) | Compute t_k from the stored lengths (seqinfo array of the `.dmnd` the wrapper built; `dmnd.cpp:100–101, 219`) and M. Do not model lengths from FASTA strings | **P:** M is printed exactly ("Block size =", `run/double_indexed.cpp:886`, same expression). Actual block count = the largest j in `Processing … reference block j/n` (`search/stage0.cpp:110–115`). **D:** block membership | The "/n" in the log is ⌈letters/M⌉ (`sequence_file.cpp:561–566`; `stage0.cpp:114–115`), which is ≥ the actual count (**proved**: each non-final block has ≥ M letters). Single block iff letters − ℓ_N < M, so contract K's "letters ≤ M" is sufficient, not necessary |
| 2. Edge context vs cut position | Buffer layout and Lemma A (§2) | None needed beyond edge status: absolute offsets and oids shift harmlessly (row 7) | **Proved** (Lemma B, §4) from source-established layout plus (R)(i). **D:** layout dump. **U** in production | Exact byte equality at an edge-touching record needs a real block edge. Interior placement differs on ≥ 1 byte (Lemma A) |
| 3. One-invocation filler construction | Cut rule (row 1). `X` → 23 (`value.cpp:29–33`, `value.h:53, 59`). The reduction maps 23 → 23 (`basic/basic.cpp:278`). `set_seed_reduced` rejects `MASK_LETTER` (`basic/shape.h:114–131`). Seeds are enumerated only within `[0, ℓ)` of each record (`search/seed_array/enum_seeds.h:68–84`; `seed_iterator.h:30–33`). **So filler positions yield no seeds** on the default double-indexed path | Filler records of all `X`, unique ids; same `-b`; `--dbsize` = letters(E); `--algo 0` | Placement **proved** (Lemma C). **P:** DMND read-back of order and lengths. **U:** membership | Cost ≈ T·M letters for T touched blocks (§4). Extended locality (L⁺) over inputs containing foreign records is **assumed** (model (L) quantifies over Y ⊆ E, `model.tex:51–60`; fillers are not in E) |
| 4. Spanning group (one group covers a whole stock block) | (S1): every non-final stock block has L_k − ℓ_{t_k} < M ≤ L_k (**proved** from row 1) | Keep M′ = M | **Proved** feasible | DESIGN §3 called this infeasible; **corrected** (§5). The block is replayed whole. The final-block case needs either a leading filler block of ≥ M letters or printing-path equivalence (row 7) |
| 5. Separate invocations, then merge | Join key: double e-value ascending, raw score descending, oid ascending (`output/join_blocks.cpp:128–141`). Keys are stored in `IntermediateRecord` (`output/output.h:84–91`; `output/output_format.cpp:106–134`). Printed e-value is `%.2e`, or `0.0` (`util/text_buffer.h:238–244`). Printed bit score is **floored to an integer when ≥ 100**, otherwise one decimal (`util/string/string.h:87–92`) | Add a `score` column; recompute the double e-value outside DIAMOND (`stats/score_matrix.cpp:218–224`) | — | Printed keys **cannot** resolve ties (source-established): two raw scores can print the same bit score (≥ 100, floored) and the same e-value (both `0.0`, or 3 significant digits). Exact merge needs a bit-exact reimplementation of the e-value. Each run is also single-block, so it prints through the direct path (row 7), and its automatic algorithm choice follows its own size (row 10) |
| 6. Per-block capacities, statistics, filtering | Ranking chunk multiplier uses block letters (`align/extend.cpp:123–124`), bypassed by `--no-ranking` (`:117–118`). Long-offset switch at `raw_len > UINT32_MAX` (`data/block/block.cpp:67–69`; `double_indexed.cpp:151–154`). Seed and hash buffers sized from histograms (`double_indexed.cpp:172–188`; `search/seed_array/seed_array.h:135`). E-value uses the global `db_letters_` and the pair's lengths only (`score_matrix.cpp:218–224`). Culling keeps all targets with `-k 0` (`align/culling.cpp:96–113, 199–202`) | `--no-ranking`, `-k 0`, `--dbsize`, M < ≈ 4.29·10⁹ | Source reading (**source-indicated**): no per-block statistic or result-changing capacity was found | The long-offset representation switch is not crossed at M = 2·10⁹ (it would need > 2.29·10⁹ records). Its neutrality, if crossed, is **unproved**. Batching composition per block differs from stock exactly as in single-block Halo (`carc/batch/SOURCE_TRACE.md`; finite tests only). Enumeration not proven complete (O6) |
| 7. Printing-path equivalence and order | Multi-block decision: `blocked_processing = … !db->eof()` after block 1 (`double_indexed.cpp:439–442`; `dmnd.cpp:376–378`). Direct path: `align/output.cpp:32–113`. Join path: `join_blocks.cpp:228–268`. Within-block order (filter e-value, filter score, block id) (`align/extend.h:70–75`) matches the join key (e-value, score, oid). Block ids are oid-monotone (`sequence_file.cpp:243`). Join bit score is recomputed with `score_matrix.bitscore(r.score)` (`basic/hssp.cpp:309`), the same function the DP uses (`dp/swipe/banded_swipe.h:52`). Unaligned queries print nothing in tabular format unless `--unal 1` (`output/blast_tab_format.cpp:776–788`; `basic/config.cpp:297`) | Force ≥ 2 replay blocks so both runs use the join path (a 1-letter trailing filler, or a leading filler block) | Order: **source-indicated** partition-invariant. The heap merge of streams sorted by the same total key equals the global sort, given one HSP per target (`--max-hsps 1`) and identical row content. Direct = join for the 12 fields: **source-indicated, untested** | DESIGN §3 treated cross-block order as an open risk. From source, order is not a layout obstacle. Byte equivalence of the two printing paths still needs a test |
| 8. Query-block cuts | FASTA queries load via `load_parallel` with `byte_limited` (`sequence_file.cpp:120, 179`). Each read requests `min(minichunk, max_letters − block_letters)` bytes (`:104, 174`) and is extended to the end of a FASTA record (`data/fasta/fasta_file.cpp:281–284`) | Keep bytes(Q) < M and bytes(Q′) < M | **P:** query block set {1} in the progress lines | The cut is at a record end near byte M, and headers count. It is **not** at minichunk granularity (corrects DESIGN). Reproducing multi-query-block layout is out of scope. Contract K's query precondition counts letters, but the loader counts bytes; the post-check catches this |
| 9. Runtime checkability | Logs: block size (`double_indexed.cpp:886`); progress lines (`stage0.cpp:110–119`); per-reference-block "Masked letters: tantan …" (`double_indexed.cpp:126–131`; `masking/def.h:51–56`); "Algorithm:" (`double_indexed.cpp:324–329`). No per-reference-block sequence or letter count is logged for `.dmnd`: `load_stats` prints only when `raw_bytes > 0` (`data/block/block.h:108–111`), and `load_twopass` never sets it | Wrapper checks: M; actual j-set equals the predicted {1..T′}; query blocks {1}; double-indexed; read-back of the replay `.dmnd` | Partial **P** witnesses. Membership **U** (or **D**) | Weaker than single-block (K), where "1/1" closes the question. Masked-letter totals are a consistency check only (predicting them needs per-record tantan counts) |
| 10. Algorithm choice | AUTO uses the **actual** database letters (`options.db_letters`, set at `double_indexed.cpp:878`), query letters and query hash-table size (`:283–303`). Thresholds at `:63–65` | `--algo 0` (`basic/config.cpp:90, 419`) | **P:** "Algorithm: Double-indexed" | Fillers and subsetting both change these inputs. Any multi-block stock run (≥ 2·10⁹ letters ≫ 256 MiB) is outside the θ_nr refusal rule anyway, so θ_nr,a0 needs its own qualification |

### 3.1 Filler effects, all of them
Fillers are all-`X` reference records with unique ids. "Neutral" means: no effect on the 12-column bytes under
θ_nr,a0 with `--dbsize` pinned.

| Effect | Where | Status under current pins |
|---|---|---|
| Rows from the filler itself | No seeds at filler positions (row 3); no target seed hits, so no extension | Neutral (**source-established** on the default double-indexed path; `--swipe-all` off). Registered as a control in §7 anyway |
| Sequence count | Header count feeds `Output::Info` (`align/output.cpp:42`; `join_blocks.cpp:218`) and an assert in the global-ranking writer (`output_format.cpp:136–138`) | Neutral for the 12 tabular fields (per `carc/O_REPORT.md` O6; not re-traced here). Global ranking is inactive |
| Letter count | E-value scale (`double_indexed.cpp:926`); AUTO algorithm (`:286`); "/n" in the log (`sequence_file.cpp:561–566`); ranking multiplier (`extend.cpp:123–124`) | E-value: neutral with `--dbsize`. Algorithm: neutral **only** with `--algo 0`. "/n": log only, so the checker must use predicted values. Multiplier: neutral **only** with `--no-ranking`; under θ_CARC it is not |
| Oid assignment and indexing | `block2oid` is monotone (`sequence_file.cpp:243`); join tie-break on oid (`join_blocks.cpp:138–141`); within-block tie on block id (`extend.h:73–75`) | Neutral (**proved**: real records keep their relative order; fillers produce no rows) |
| Allocation | Histograms and seed buffers (`double_indexed.cpp:172–188`); hit buffer (`:151–154`) | Memory only (**source-indicated**). An allocation failure aborts the run; it does not change output (**unproved** but inferred) |
| Long-offset switch | `block.cpp:67–69` | Not crossed for M ≤ 2·10⁹ |
| Seed-frequency heuristics | `--freq-masking` is opt-in (`basic/config.cpp:425`; `run/config.cpp:156–159`) | Inactive. This was the 2018 block-size mechanism (lit. note #207) |
| Block-capacity cutoffs | The cut rule itself | This is what the fillers control (Lemma C) |
| Statistics | No per-block statistic found (row 6) | Neutral (**source-indicated**) |
| Masking | tantan per record (O2); per-block "Masked letters" log changes | Neutral for neighbors; the log values change |
| Thread partition of seed enumeration | Per-thread sequence ranges from the histogram partition (`enum_seeds.h:243`) | Changes the order seeds are emitted in. Hits are sorted afterwards (`align/align.cpp:236`, per O_REPORT). Neutral is **unproved** (an O8-type assumption) |
| `makedb` | SEG bit mask per record (`dmnd.cpp:276–279`); length ≥ 1 (`:284–285`); database hash over sequences and ids (`:297–301`) | Neutral. Filler ids must pass the O7 checks |

## 4. Worked construction
**Notation.**
- Stock release E = (x_1 … x_N), with stored lengths ℓ_i and M = block_size().
- Stock blocks B_k = [s_k, t_k] and block letters L_k, from row 1.
- For each touched block k (one containing a candidate), its groups are G_{k,1} < … < G_{k,m}, and r_k = x_{t_k}.

**Lemma B (context equality; proved from source-established layout and (R)(i)).** Let E_C be laid out with block size
M′. Suppose:
- **(B1)** each group appears in E_C contiguously and in stock order, and groups keep stock relative order;
- **(B2)** no replay cut falls strictly inside a group;
- **(B3)** if some e ∈ C ∩ B_k is left-touching, x_{s_k} starts a replay block; if some e ∈ C ∩ B_k is right-touching,
  x_{t_k} ends a replay block.

Then ctx_w(e; L(E_C)) = ctx_w(e; L(E)) for every e ∈ C.

*Proof sketch.*
- **Residue and separator bytes.** Every byte in e's window is a residue, a separator or padding. Residues and
  separators equal by (B1), (B2) and (R)(i), since the halo contains every record whose residues meet the window.
- **Group boundaries not at stock edges.** At a group boundary that is not a stock block edge, the window reaches at
  most the separator before or after the outer record. Reaching further would hit a residue of the next stock record,
  which would then be in the halo. That separator is δ whether the replay neighbor is another group, a filler or
  padding.
- **Stock edges.** Where the window reaches stock padding beyond one byte, (B3) puts replay padding there too
  (Lemma A shows nothing else can).

**Construction (configured, with M′ = M).** Emit R_k for each touched block in increasing k:
- **Case A** (r_k ∈ G_{k,m}): let P be the letters of the real records of R_k other than r_k. Emit
  G_{k,1} … G_{k,m−1}, then one filler F_k of length f_k = M − ℓ_{r_k} − P if f_k ≥ 1 (otherwise no filler), then
  G_{k,m}.
- **Case B** (r_k ∉ R_k): emit G_{k,1} … G_{k,m}, then one filler of length M − P ≥ 1.
- **Case A′** (G_{k,m} = B_k, i.e. one group spans the block, with k = K and L_K < M, so f_K ≥ 1 would have to precede
  x_{s_K}): emit B_K unchanged as the **last** replay block. End of file closes it (`sequence_file.cpp:224`).
- **Join path.** If the result has a single replay block, add a block that forces the join path:
  - a trailing 1-letter filler (Cases A and B);
  - a leading filler of length ≥ M (Case A′).
- **Globals.** `--dbsize` = letters(E) and `--algo 0`; every other option equals the stock run (θ_nr,a0), including
  `-b`.

**Lemma C (placement; proved from the cut rule).** Under the greedy rule with M, each R_k is exactly one replay block.
- *Case A.* Letters before r_k = P + f_k = M − ℓ_{r_k} < M if f_k ≥ 1, or P < M if f_k ≤ 0. Including r_k, the total
  is max(M, P + ℓ_{r_k}) ≥ M, so r_k ends the block. If f_k ≥ 1, the filler precedes G_{k,m}, whose first record is
  then not block-first. This is allowed by (B3) unless G_{k,m} starts at x_{s_k}, which forces G_{k,m} = B_k. Then
  by (S1), f_k = M − L_k ≤ 0 for k < K, so no filler is needed (otherwise Case A′ applies).
- *Case B.* P ≤ L_k − ℓ_{t_k} < M by (S1), so the filler ends the block at exactly M letters.
- *Next block.* The block after R_k starts at R_{k+1}'s first record. So (B2) and (B3) hold.
- *Spanning constraints.* (S1) gives M ∈ (L_k − ℓ_{t_k}, L_k] for every non-final stock block. M′ = M therefore
  satisfies every spanning constraint simultaneously.

**Steps and their status.**

| Step | Status |
|---|---|
| Cut rule and (S1) | source-established; S1 proved |
| Stored lengths read back from the `.dmnd` | configured; checkable (**P**) |
| Edge-touching sets and halos truncated at stock edges | proved (definition plus Lemma A) |
| Lemma B: candidate contexts equal | proved, given (R)(i) |
| Lemma C: placement | proved from the source rule; membership **U** in production |
| Fillers yield no rows | source-established for the seed path; also a registered control |
| Globals: `--dbsize`, `--algo 0`, same `-b` | configured; a new θ_nr,a0 |
| Rows equal given equal contexts | **assumed:** (L⁺) = (L) extended to inputs containing foreign records; O1 OPEN; batching finite (O6) |
| Order and printing | order source-indicated partition-invariant; join path forced for both (configured) |
| Determinism | assumed (O8) |

**Cost (not a claim).**
- Letters(E_C) = Σ_{touched k} max(M, P_k + ℓ_{r_k}), except L_K in Case A′.
- That is about T·M for T touched blocks. If candidates spread over most blocks, T ≈ K, and E_C has about as many
  letters as E, mostly `X`.
- Fillers create no seed hits, but they are written by `makedb`, read, tantan-masked and scanned. Their per-letter
  cost is **unmeasured**.

**Kill condition.** The construction is dead if, with valid controls, either:
- arm (iii) of §7 produces any byte difference from the stock output restricted to A × C; or
- arm (ii-a) shows that filler-only blocks change any byte of stock output.

## 5. Boundary case: a candidate group spanning both edges of a stock block
**Setting.** B_k = [s, t] with k < K is covered by a single group G (contiguous from x_s to x_t). Some e ∈ C is
left-touching and some e′ ∈ C is right-touching.

**DESIGN §3's variant (b′ < b, fillers between groups).** Take M′ ≤ L_k − ℓ_t.
- The replay cut falls at j = min{ j : Σ_{i=s}^{j} ℓ_i ≥ M′ } < t, strictly inside G, which violates (B2).
- Consider y = x_{j+1}. In stock, λ(y) ≥ M′ ≫ 14, so y is not left-touching. Its stock before-region is the last 15
  bytes of τ(x_j) followed by δ (when ℓ_j ≥ 15). In the replay, y is block-first, so its before-region is δ^16.
- So **ctx_w(y; L(E_C)) ≠ ctx_w(y; L(E))** on 15 bytes. Symmetrically, x_j's after-region changes from δ·τ(x_{j+1})
  to δ^32.
- This is a failure of **context** equality. Whether any row changes is semantic and untested.
- DESIGN's alternative of splitting into several invocations restores contexts but reintroduces the merge problem
  (row 5).

**Under the worked construction (M′ = M).** By (S1), M ∈ (L_k − ℓ_t, L_k]. The greedy rule cuts exactly at x_t, so
R_k = B_k and every equality holds. The case costs a whole stock block of replay letters. It is not infeasible.

**What still challenges the construction.**
1. **The final block.** When k = K and L_K < M, no filler can precede x_s, because x_s must be block-first. If B_K is
   the only touched block, the replay is single-block unless a leading filler block of ≥ M letters is added. Without
   it, the equality at risk is **direct-path bytes = join-path bytes** (row 7: source-indicated, untested).
2. **A filler that changes a traced global.** Fillers raise the actual letters. Without `--algo 0`, AUTO
   (`double_indexed.cpp:283–303`) may pick a different algorithm for E_C than for E. The subset query Q′ also changes
   the query-letters and hash-size inputs. Query-indexed mode turns on lazy masking (`:316`) and a different seed path.
   - The equality that fails is then rows(E_C) = rows(E) **despite equal contexts**. Context equality is not a
     sufficient premise once the algorithm differs.
   - Pinned here; under θ_nr's AUTO rule it is not.

## 6. Explicit non-impossibility
**Not ruled out by this note.**
- **(a) M′ < M with fillers.** Feasible iff M′ lies in ⋂_{spanning k}(L_k − ℓ_{t_k}, L_k] and exceeds the letters of
  every group that must not be cut. A cut between groups is allowed when the next group is not stock-first. This
  trades filler letters for constraints.
- **(b) Separate invocations with a `score` column and a bit-exact e-value reimplementation.** Feasible in principle.
  It needs evidence that the reimplementation matches `Evaluer` doubles. The single-block printing path must also be
  shown equal to the join path.
- **(c) A diagnostic-build replay.** It could confirm placement in experiments. It is not a production enforcement
  mechanism.
- **(d) Production witnesses made sharper by filler design.** For example, fillers chosen so per-block masked-letter
  totals identify each block. **Unproved and possibly unsafe** (non-`X` fillers can seed). Parked.

**What would rule out multi-block layout-faithful replay for this tool.**
- A per-block quantity that changes rows under θ_nr,a0 and depends on block composition beyond edge contexts. Arm (i)
  or (ii-b) of §7 would expose it.
- Or a filler effect on rows (arm ii-a).

One failing construction rules out only that construction.

## 7. One registerable experiment (not run; no schedule)
**Purpose.** Separate three effects against stock multi-block output, under θ_nr,a0:
- (i) the block size alone;
- (ii) fillers alone;
- (iii) their combination in the worked construction.

**Fixed before any run.**
- *Inputs.* A Swiss-Prot-derived E with a fixed seed. A stock block size b_s giving ≥ 4 blocks (for example
  `-b 0.005`; read M from the log). A query set Q in one query block, with bytes(Q) < M. E′ for the update case as in
  DESIGN §5, if the update path is also exercised.
- *Signatures.* The block-aware signature Σ_mb (§2), computed from the `.dmnd` lengths and M for every layout below.
- *Threshold.* Zero differences in every comparison. No tolerance.

**Arms.** S is stock E under b_s. Each arm is compared with S.

| Arm | Input | Prediction (pre-registered) | Kills |
|---|---|---|---|
| (i) block size alone | E under b′ ≠ b_s (cuts move; no fillers, no subset) | Rows identical for every subject e whose Σ_mb is unchanged between the two layouts. Rows may differ only where Σ_mb changed | Any row difference at an unchanged-Σ_mb subject: layout acts beyond edge context; kills Lemma B as a sufficient premise for rows |
| (ii-a) fillers alone, separate blocks | E with one `X` record of length ≥ M inserted after every t_k with k < K (not after x_N, which would join the final block), plus one leading filler record of length ≥ M; same b_s | Byte-identical to S. Every real block has the same membership and contexts; only oids, counts, letters and the number of blocks change | Any byte difference kills the use of fillers |
| (ii-b) fillers inside blocks | E with fillers inserted inside each block's slack (total < M − (L_k − ℓ_{t_k})), placed between interior records | Rows identical for every subject whose Σ_mb is unchanged. Neighbors of fillers may differ | Any row difference at an unchanged-Σ_mb subject |
| (iii) combination | Worked construction (§4) on C = the subjects of a fixed random sample of queries plus Δ⁺-style edits, using b_s and the join path forced | Byte-identical to S restricted to A × C | Any byte difference kills the construction |

**Controls and baselines.**
- S twice, byte-identical (O8 at this configuration).
- A diagnostic build (separately identified, never used as production) logs each block's first and last oid. It must
  match the predicted cuts for S and for every arm.
- Production logs: M, the predicted j-set, query blocks {1}, "Algorithm: Double-indexed".
- A filler-only reference (only `X` records) gives zero rows.
- **B1:** single-block replay of the same C (the current method with `-b` large). It shows whether edge-context changes
  reach the output at all.

**Validity (the arms are uninformative unless all hold).**
- ≥ 4 stock blocks.
- In arm (i), ≥ 30 subjects with hits whose Σ_mb changes.
- In arm (iii):
  - ≥ 10 left-touching and ≥ 10 right-touching candidate groups;
  - ≥ 1 spanning block;
  - ≥ 1 Case B block;
  - ≥ 5 queries whose stock hits span ≥ 2 blocks with equal printed e-value.
- If B1 shows no output difference, report "layout effect not exercised at output level". MATCH in (iii) then does not
  show the construction is necessary.

**Outcomes (in precedence order).**
1. INVALID (a control fails).
2. UNEXERCISED (validity not met).
3. KILLED (any kill in the table).
4. MATCH.

On MATCH, the evidence is finite and does not discharge O1, (L⁺) or O8.

## 8. What this does not establish
- **O1 (complete-search bounded locality)** stays OPEN. Lemma B is about context bytes, not rows.
- **Extended locality (L⁺)** over inputs containing foreign filler records is a new assumption, stronger than the
  model's (L), which quantifies over subsets of E.
- **Semantic minimality** is not shown. Edge-touching is read-set tightness at most; a padding byte that is read need
  not change any row.
- **Production verification of edge placement** is not available. Membership is not logged, so placement rests on the
  source rule, the DMND read-back and qualification on a diagnostic build.
- **Efficiency** is not shown: T·M filler-padded letters; no timing exists.
- **Not covered:** multiple query blocks, `--multiprocessing`, FASTA references, other θ (SEG, query-indexed, lazy
  masking, ranking), other architectures.
- **No speedup claim.** The only benchmarked figure for the repaired method remains about 1.22–1.24× on two
  development workloads, single-block.

## 9. Where this note contradicts DESIGN §3 (and two other notes)
1. **Spanning group "INFEASIBLE_LAYOUT".** Wrong as stated. DESIGN required c′ to lie in (L_b − last_b, L_b] for every
   spanning block and concluded infeasibility. But c′ = c lies in every such interval by the cut rule (S1). The case
   costs a whole block; it is not infeasible. DESIGN §5's outcome "INFEASIBLE_LAYOUT" should be replaced by a cost
   measurement.
2. **Construction step 3** ("b′ ≥ max over blocks of group letters + slack"). For a spanning group this puts b′ above
   L_k, so the stock last record no longer ends the replay block. The rule should be "b′ = b", or the interval
   condition of §6(a).
3. **Query cuts "at minichunk granularity".** Imprecise. The last read is truncated to `max_letters − block_letters`
   (`sequence_file.cpp:174`), so the cut is at a FASTA record end near byte M.
4. **Cross-block ordering as an open risk.** Within-block order and the join key coincide (`extend.h:70–75` vs
   `join_blocks.cpp:128–141`, with oid-monotone block ids), so the joined order is partition-invariant given equal
   row content. DESIGN's planned check is still useful as a test, but it is not an obstacle.
5. **Printing paths "not yet shown byte-equivalent".** Still untested. The source now indicates equality for the 12
   fields: same stored integers and double e-value, and bit score recomputed by the same function
   (`hssp.cpp:309`; `banded_swipe.h:52`).
6. **"Verifying cuts … not available in production runs."** Too strong. M, the actual block count and the DMND's
   lengths and order are production-checkable. Only membership is not.
7. **Fillers "expected to give no seeds … unverified in source".** Now source-established for the default seed path
   (row 3). Kept as a control.
8. **Per-block capacity limits "not traced".** Now traced to the extent in row 6. None found that changes results
   under θ_nr,a0. Enumeration completeness is still not proven.
9. **Also corrected:** `carc/O_REPORT.md` O4 says queries load in chunks of `block_size()` letters. FASTA queries are
   byte-limited (`sequence_file.cpp:120, 179`). It also states the block count as ⌈letters/M⌉, which is the displayed
   "/n", an upper bound on actual blocks. Contract K is conservative, not wrong: it refuses some runs that are actually
   single-block (letters − ℓ_N < M < letters).
10. **Multiprocessing.** `--multiprocessing` partitions with a strict `>` (`dmnd.cpp:449`), unlike the sequential `≥`.
    Stock layout therefore depends on the execution mode. DESIGN did not note this.

## 10. Prior art (compressed; notes in the personal literature store)
- **Halos and ghost cells** (Kjolstad and Snir 2010, ParaPLoP, doi:10.1145/1953611.1953615; **trust**). Overlapped
  tiling (Krishnamoorthy et al., PLDI 2007; **trust**). They own duplicated boundary context.
- **mpiBLAST** (Darling, Carey, Feng 2003; **trust**; 1.x docs **provisional**). Owns database segmentation with a
  global statistics pin and a merge. Its docs record tie-order divergence after merging, the same failure class as
  row 5.
- **iBLAST** (Dash et al., PLOS ONE 2021; **trust**). Identical hits and E-values on growth-only updates. Not
  approximate. iSeqSearch reports near-identical results.
- **DIAMOND maintainer, issue #913, 2025** (**provisional**): manual database splits are identical only if blocks
  equal the aligner's own, with `--dbsize`. Issue #207, 2018 (**provisional, historical**): `-b` changes results via
  frequency masking, which is opt-in in 2.2.5. "Layout matters" and "same blocks + `--dbsize`" are the tool author's
  knowledge, not Halo's.
- **Possibly open (unresolved).** Reproducing a tool-chosen partition's edge condition inside a reduced subset, in one
  invocation of an unmodified binary with source-informed contracts, so the tool's own join supplies the merge keys.
  No prior work found; the search was not exhaustive.

## Next action (proposed; not started)
**Proposed.** Register §7 as a written protocol on CARC: arms, thresholds, validity conditions and the
diagnostic-build identity, with no job submitted. Only arm (ii-a) and the controls would run first. Arm (ii-a) is the
cheapest test that can kill the filler idea outright.

**What kills it.** Any byte difference in (ii-a).

**Not started.** Arms (i), (ii-b) and (iii), any θ_nr,a0 qualification beyond what (ii-a) needs, and any wrapper code.
