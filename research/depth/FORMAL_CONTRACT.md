# A layered sufficient-condition model for Halo: P = J ∘ F ∘ L ∘ T

*Workstream F research draft, 2026-11-18. Nothing here was implemented, run, or committed. The manuscript was not edited.*

**Repository.** `Continuation to TARE` (abbreviated `CtT/` below). DIAMOND source at `CtT/pilots/pilot1_halo/inputs/diamond-src/`, commit `6dc5717` (verified with `git log -1`). I read the source lines cited as `src/...:n`. Wherever I cite a project report instead, I name the report as the source record and did not re-read the underlying lines.

**Verdict.** For the configuration that is actually pinned (θ_nr, `-k 0`, one block per axis), the layered model is a **restatement** of Proposition 1 and Lemmas 1–2 (`CtT/paper/sections/model.tex`), DESIGN R1, and `nrec/PROTOCOL.md` Claims 1–2. It is not a new theorem. It does contribute three things, and none of them is a headline result:
1. **Separate premise sets.** Candidate completeness (CC), replay fidelity (RF) and ordering (ORD) are proved from different premise sets. Global pinning splits into two independent premises: G-inv (existence of a row does not depend on release-varying globals) and G-pin (row bytes use the stock globals). §5 gives a counterexample for each.
2. **Locality restated on buffers.** The locality premise is stated on the computation layer F over laid-out buffers rather than on P over input subsets. That is the exact statement a source-level discharge of O1 would have to prove. Stated on P, the premise reads close to "replay equals stock".
3. **The multi-block layout layer** (§4.3), which is the smallest addition that is not a restatement:
   - a proved, elementary bound: block cuts add at most (a+b+2) invalidations per cut;
   - a sufficient layout condition for replay;
   - three labeled gaps that remain unproved.

---

## 1. Objects: four layers, two axes

### 1.1 Inputs
- A **record** x has an identifier `id(x)`, a header, and a residue string s(x) ∈ Σ*. Its entry identity is h(x) = SHA-256(header ‖ `\n` ‖ s(x)) (`model.tex:80–82`).
- An **ordered input** is a finite sequence X = (x_1, …, x_n). There are two axes: a ∈ {Q, E}, the query file and the reference release.
- X′ ⊑ X means X′ is an order-preserving subsequence of X.
- Identifiers and hashes are unique within each input. This is premise **(ID)**, enforced as O7.

### 1.2 The configuration
θ fixes the binary checksum and every option. The maintained configuration is θ_nr: `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2 --no-ranking`, a 12-column outfmt 6, and `--dbsize` pinned to letters(E_1) for reduced runs (`CtT/nrec/PROTOCOL.md:150–152`; `CtT/paper/PROOF_OBLIGATIONS.md:40–50`).

### 1.3 Layers
**T, transform.** For each axis a, T_a(X) = (τ_a(s(x_1)), …, τ_a(s(x_n))), where τ_a : Σ* → Γ* preserves length.

**L, layout.** L_a maps a transformed sequence to a triple (β, o, oid):
- β ∈ Γ* is a buffer;
- o(x) is the offset of x's first residue in β;
- oid(x) is x's file index.

Two layout operators are used:
- **Single-block layout L^K.** β = δ^P τ(x_1) δ τ(x_2) δ ⋯ τ(x_n) δ δ^P, with delimiter δ = padding character and P = 256. Source: `src/data/string_set.h:36` (`PERIMETER_PADDING = 256`), `:41` (buffer starts with P padding characters), `:88` (each pushed record is followed by `padding_len` padding characters).
- **Multi-block layout L^{b}.** X is cut into consecutive blocks by a greedy rule on record lengths: records are loaded while `letters < max_letters` (`src/data/sequence_file.cpp:223–224`), so the record that crosses the threshold ends its block. Each block is laid out as L^K. oid stays the global file index.

**Window.** For a radius w = (b, a), W_w(x; β) = β[o(x) − b, o(x) + |s(x)| + a). It covers x's own internal bytes plus b bytes before and a bytes after. Under the declared radius w = (16, 32), every fingerprint load for a seed at position p reads β[p − 16, p + 32): see `src/search/hamming/finger_print.h:71–72` (AVX2), `:112–114` (SSE) and `:148–150` (NEON). So W_w contains every fingerprint read made from a seed inside x. **Reads by later stages are not covered by this argument (O1).**

**F, compute.** F(β_Q, β_E, g) is a finite map from pairs (q, e) to row contents. With `--max-hsps 1` it gives at most one row per pair (`CtT/carc/O_REPORT.md:105`, taken as the source record). Notation:
- F_{q,e} is the content of the row for (q, e), or ∅ if there is none;
- ex_{q,e} = [F_{q,e} ≠ ∅] is the existence bit.

The globals split into g = (g_ex, g_val):
- g_ex is every global that can change ex. Under θ_nr these are the algorithm, the score threshold and ranking. The block count belongs to L.
- g_val is every global that can change bytes without changing existence. Here that is the database size, which enters E-values (`O_REPORT.md:88`).

**J, serialization.** J(F, ord_Q, oid_E) emits:
- queries in query-file order, through a ReorderQueue indexed by query;
- within a query, rows sorted by a strict total key κ = (e-value ↑, score ↓, target block id ↑) (`O_REPORT.md:112–124`);
- each row as fmt(F_{q,e}), a pointwise function of the row content and the printed identifiers.

The multi-block path instead merges per-block hits in `join_blocks`, keyed on (e-value, score, global oid) (`src/output/join_blocks.cpp:127–140`).

**The pipeline.**
  P_θ(Q, E) = J( F( L_Q T_Q Q, L_E T_E E, g(θ, E) ), ord_Q, oid_E ).

Both axes enter F. F's dependence on Q is two-sided in the same way as its dependence on E (pilot 4c; `model.tex:254`).

### 1.4 Cross-release objects (maintained method)
- Δ is the set of E_1 entries whose identity is absent from E_0.
- σ_w(x; X) is the dependency signature: segments that are file edges, separators, or whole records given by (identity, length, [lo, hi)). Its exact serialization is `nrec/PROTOCOL.md:24–42`.
- N_rec = {e ∈ E_1 \ Δ : σ_w(e; E_0) ≠ σ_w(e; E_1)}.
- Δ⁺ = Δ ∪ N_rec.
- H_w(I) is the whole-record halo (`model.tex:170–175`).
- K = pairs(P(Q, E_0)) is the set of cached pairs.
- Candidate sets C_q, active queries A and used references U are as in `model.tex:96–103, 177–180`.
- The filter π_{A×U} keeps a row iff its query is in A and its subject is in U. The tripwire τ counts kept rows whose subject is not in C_query.

---

## 2. Backward rules (one per layer, with quantifiers)

Each rule has the form "equality at this layer's input, on a stated part, is sufficient for equality at its output on the target part". Composing them backward from J to T turns "the retained output equals stock" into conditions on input files.

### Rule J: output → per-pair contents and relative order
**Premise (J).**
- (J1) Rows for (q, e) depend only on F_{q,e}, and fmt is pointwise.
- (J2) κ is a strict total order on (content, oid), and oid enters only through relative order.
- (J3) There is no truncation (`-k 0`).

**Rule.** For all Q′ ⊑ Q and E′ ⊑ E, and all A ⊆ Q′, U ⊆ E′ with pairs(P(Q, E)) ⊆ A × U: if F′_{q,e} = F_{q,e} for every (q, e) ∈ A × U (including pairs that are ∅ in both), then π_{A×U}(P(Q′, E′)) = P(Q, E).

*Proof.*
1. Every stock row lies in A × U, and every kept row lies in A × U. So each query's kept rows are exactly its stock rows, as a multiset.
2. κ is strict and total, and oid order on U is preserved by E′ ⊑ E. So sorting gives the same sequence.
3. Query order is preserved by Q′ ⊑ Q.
4. fmt is pointwise. ∎

**What J induces.**
- *Invalidation:* none on pair identity. Every retained row is regenerated, because g_val changes across releases. This is why cached rows are never reused (`model.tex:123–124`).
- *Filtering:* π_{A×U}.
- *Refusal:* any configuration that truncates before alignment, which would violate (S) below.

**Truncation variant.** If J truncated to the top k after full alignment, (J3) would be replaced by TopK_q(E_1) ⊆ C_q. This agrees with the established fact that TopK(E) ⊆ C ⊆ E implies TopK(C) = TopK(E) under fixed pair scores and a preserved total order (DESIGN R3a, `research/DESIGN.md:86–97`). Exact top-k is not an obstacle.

**Status.** Single-block: discharged within the contract, given content fidelity (O5; `O_REPORT.md:112–132`). Multi-block: the join path is a different printing path and has not been shown byte-equivalent (`DESIGN.md:146–152`).

### Rule F: per-pair contents → internal windows and globals
**Premise (F-loc_w)**, stated on buffers. For all layout-form buffers β_Q, β′_Q, β_E, β′_E and all q, e present in both:

  W_w(q; β_Q) = W_w(q; β′_Q) ∧ W_w(e; β_E) = W_w(e; β′_E) ∧ g_val = g′_val ∧ g_ex = g′_ex ⇒ F_{q,e}(β_Q, β_E, g) = F_{q,e}(β′_Q, β′_E, g′).

**Premise (F-ex)**, the existence refinement. Under the same window equalities, g_ex = g′_ex alone implies ex_{q,e} = ex′_{q,e}. g_val may differ.

**Premise (S)**, no cross-pair selection. F-loc can hold only if no stage chooses which pairs to compute based on other targets. Under θ, adaptive ranking with early stop violates (S). θ_nr bypasses it: with `config.no_ranking`, `ranking_chunk_size` returns the target count (`src/align/extend.cpp:116–117`). (S) is listed separately because it is a configuration choice, while the rest of F-loc is a property of the code.

**Rule.**
- Content: equal windows on both axes for (q, e) plus equal g gives equal F_{q,e}.
- Existence: equal windows plus equal g_ex gives equal ex_{q,e}.

**Premises on globals induced by F.**
- **(G-inv)** g_ex(θ, E_0) = g_ex(θ, E_1) = g_ex(θ, D) = g_ex(θ, E′), where D is the discovery database and E′ the replay reference. Under θ_nr: `--min-score` overrides the e-value setting (`src/basic/config.cpp:301`), and with `min_bit_score ≠ 0` the size-dependent pre-extension path is disabled (`src/align/extend.cpp:276`). The algorithm is enforced double-indexed and databases must stay below 256 MiB (`O_REPORT.md:89`).
- **(G-pin)** g_val(replay) = g_val(stock E_1). This holds by `--dbsize = letters(E_1)`.
- **Enumeration.** The list of globals is not proven complete. DP batching is supported by finite tests only (`PROOF_OBLIGATIONS.md:52–65`).

**What F induces.**
- *Invalidation:* the existence of (q, e) can change across releases only if W(q) or W(e) changes, or g_ex changes. G-inv rules out the last.
- *Refusal:* θ without `--no-ranking`; an automatic algorithm switch.

**Status.** F-loc_w is **open (O1).** Only the fingerprint read is source-traced. Untraced: gapped-filter loads near target ends and seed-index composition (`PROOF_OBLIGATIONS.md:63`). Lane isolation is argued, not proved (`carc/batch/SOURCE_TRACE.md:39`).

### Rule L: internal windows → dependency signatures
**Premise (K_a)**, for each axis a and each of the four invocations (stock on E_0, stock on E_1, discovery, replay): L_a = L^K with P ≥ max(b, a).

**Rule (Lemma 2, restated with the record's own bytes included).** Assume (T) and (K). For all X, X′ and x present in both: σ_w(x; X) = σ_w(x; X′) and h(x) unchanged imply W_w(x; L T X) = W_w(x; L T X′).

*Proof.* As in `model.tex:152–155` and `nrec/PROTOCOL.md:77–83`:
- each window position belongs to exactly one segment;
- an edge position or a separator position holds δ;
- a residue position holds τ(s(id))[lo + t], which (T) fixes from the identity;
- x's own bytes are τ(s(x)), fixed by h(x). ∎

**Halo construction (forward use of the same object).** For all X, I ⊆ X and x ∈ I: σ_w(x; I ∪ H_w(I)) = σ_w(x; X).

*Proof sketch.* The halo adds every consecutive whole predecessor of x until coverage reaches b, or the file start, and likewise successors up to a. The subset keeps X's order. Walking left from x in the subset therefore meets the same records, separators and edges at the same offsets, and the same holds to the right. This is the σ form of the raw statement in `model.tex:173–175`, which the runners check.

**What L induces.**
- *Invalidation:* N_rec.
- *Replay context:* the halo H_w.
- *Refusal:* (K) fails. This is checked from letter bounds before the run and from every progress line after it (O4; `O_REPORT.md:58–85`).

### Rule T: signatures → records
**Premise (T)**, per-record transform. τ_a(s) depends only on s and θ.
- Source: the masking loop calls `masking.operator()(seqs.ptr(i), seqs.length(i), …)` once per record (`src/masking/masking.cpp:226–243`).
- The fact that tantan reads only `seq[0..len)` is taken from `diagnostics/raw_vs_internal/REPORT.md` as the source record (`masking.cpp:226–258`, `tantan.cpp:102–203`). I did not re-read `tantan.cpp`.

**Rule.** Under (T), a record's identity determines its internal bytes. So the invalidation key must name the **whole** records in each window, not the raw residues inside the window. §5, counterexample C1 shows the raw key fails.

**Generalization (remark only, not used).** Suppose τ could read up to ρ neighboring records. Then σ would have to include the identities of the ρ records beyond each record in the window, and halos would grow by ρ records. The proof is the same. DIAMOND under θ_nr needs ρ = 0.

### Composite backward closure
Fix a retained record x on axis a. Its dependency footprint is the set of whole records named in σ_w(x; X_1), plus edges and separators. The footprint yields both outputs of the method:
- **Replay context:** the footprint is what the reduced input must contain. Its union over retained records is A ∪ H_Q(A) and U ∪ H_E(U).
- **Cross-release invalidation:** comparing the footprint's description across releases decides which cached pairs can be trusted. That comparison is σ, and σ ≠ gives N_rec.

DESIGN R1 already states that one object serves both purposes (`DESIGN.md:62–65`). The layering only says which premise justifies each step.

---

## 3. Constructive algorithm (each step tagged with the layer that justifies it)

Inputs: Q; E_0 and E_1; the cache S_0 = P_{θ_nr}(Q, E_0); the pinned binary.

**0. Refuse before searching.**
- [ID] Identifiers and hashes must be unique, and each parsed id must equal DIAMOND's printed id.
- [K, G-inv] Letter bounds must hold; the database must be below 256 MiB.
- [J, F] The cache's binary and θ must match.

Source record for these checks: `O_REPORT.md:42–56`.

**1. Compare across releases. This step is what is compared.**
- [T, L] Compute h on E_0 and E_1, then Δ.
- [T, L] Compute σ_w(e; E_0) and σ_w(e; E_1) for every retained e, then N_rec and Δ⁺.
- [J] Drop cached pairs whose subject was deleted.
- [F-ex, G-inv] Compare nothing about globals. G-inv holds by configuration, not by comparison.
- [Query axis] Compare nothing, because Q is fixed.

**2. Discovery. This step builds the first reduced input.**
- [L] D = Δ⁺ ∪ H_E(Δ⁺), in E_1 order.
- [F] Search all of Q against D with g_ex unchanged, since `--dbsize` is irrelevant to existence under G-inv.
- [J] Keep pairs whose subject is in Δ⁺; call this set F_{Δ⁺}.

**3. Candidates.** C_q = {e : (q, e) ∈ K, e ∈ E_1 \ Δ⁺} ∪ {e : (q, e) ∈ F_{Δ⁺}}.

**4. Replay. This step builds the second reduced input.**
- [L] Q′ = A ∪ H_Q(A) and E′ = U ∪ H_E(U), each in original order.
- [G-pin] Run with `--dbsize = letters(E_1)`.

**5. Filter. This step is what is filtered.**
- [J] Apply π_{A×U}.
- Compute the tripwire τ. Rows it counts stay in the output.

**6. Refuse after searching. This step is what is refused.**
- [K] Any progress line in any invocation shows more than one query or reference block.
- [G-inv] The algorithm is not double-indexed.
- τ > 0.
- The run did not complete.

Otherwise the output is published.

**Status of each layer under θ_nr.**
- T: discharged (source).
- L: enforced at run time (K).
- F: (S) discharged for ranking (source); batching supported by finite tests only; F-loc **open (O1)**; enumeration of globals **open (O6)**.
- J: discharged within the contract, given content fidelity.
- D: supported by finite tests only (O8).

### 3.1 Two-sided variant (queries change too; derived, not implemented, outside the contract)
Let Q_0 → Q_1, and let Δ⁺_Q be computed exactly like Δ⁺ but on the query axis. Then:
- discovery runs D_Q = Δ⁺_Q ∪ H_Q(Δ⁺_Q) against the **full** E_1 and keeps pairs with q ∈ Δ⁺_Q;
- cached pairs are kept only when q ∉ Δ⁺_Q and e ∉ Δ⁺_E;
- CC follows by the same case split, using Rule F on the query axis.

The cost is a full-reference search for every changed query. This is a corollary of the same rules, not a new result.

---

## 4. The sufficient theorem

### 4.1 Statement (single-block contract)
**Theorem.** Fix θ = θ_nr and inputs Q, E_0, E_1. Assume:
- (ID) unique identifiers and hashes;
- (D) determinism;
- (T) per-record transform;
- (K) single-block layout in all four invocations, with P ≥ max(b, a);
- (S) no cross-pair selection;
- (F-loc_w) and (F-ex) at w = (16, 32);
- (G-inv) and (G-pin);
- (J1)–(J3).

Then the three conclusions below hold, each from a strict subset of the premises:
1. **(CC)** pairs(P(Q, E_1)) ⊆ ⋃_q {q} × C_q. Uses ID, D, T, K (stock E_0, stock E_1, discovery), S, F-ex, G-inv. **Does not use G-pin, (J2) or (J3).**
2. **(RF)** For every (q, e) ∈ A × U, F_{q,e} in the replay equals F_{q,e} in the stock E_1 run. Uses ID, D, T, K (replay, stock E_1), S, F-loc, G-pin, and the g_ex part of G-inv for the replay invocation. **Does not use CC.**
3. **(ORD)** If CC and RF hold, then π_{A×U}(P(Q′, E′)) = P(Q, E_1) byte for byte, and τ = 0. Uses (J1)–(J3) and (K), which makes block ids follow file order.

*Proof sketch.*
- **CC.** Take (q, e) ∈ pairs(S_1).
  - If e ∈ Δ⁺: D contains e's footprint, so the halo construction gives σ_w(e; D) = σ_w(e; E_1). Rule L gives equal windows; the query window is unchanged because Q is complete. Rule F-ex with G-inv gives ex = 1 in discovery, so (q, e) ∈ F_{Δ⁺}.
  - If e ∉ Δ⁺: h(e) occurs in E_0 and σ_w(e; E_0) = σ_w(e; E_1). Rule L gives equal windows in the E_0 and E_1 stock runs. F-ex with G-inv gives ex = 1 on E_0, so (q, e) ∈ K.
  - G-pin is never used: existence does not read g_val.
- **RF.** For q ∈ A and e ∈ U, the halo construction and Rule L give equal windows on both axes. Rule F with G-pin and G-inv gives equal contents.
- **ORD.**
  - Rule J with A × U ⊇ pairs(S_1), which holds by CC, gives the byte equality.
  - τ = 0: a counted row has (q, e) ∈ A × U with e ∉ C_q. By RF it is a stock row, so CC puts e in C_q, a contradiction. ∎

### 4.2 Where this is only a restatement
| Piece | Existing statement |
|---|---|
| CC | Lemma 1 (`model.tex:109–122`), with Lemma 2 (`:146–155`) in place of O3 |
| RF and ORD | Proposition 1, parts (2)–(4) (`model.tex:192–219`) |
| Rule L | Lemma 2; `nrec/PROTOCOL.md` Claim 2 (`:63–83`) |
| Composite closure | DESIGN R1 (`DESIGN.md:25–67`) |

**What is new, and how small it is:**
- (a) The CC/RF/ORD premise split with G-inv kept separate from G-pin. `model.tex:119–121` uses "G making row existence independent of the release size" inside Lemma 1's proof, but does not state it as its own premise or show that it is independent. This is a sharpening.
- (b) F-loc stated on buffers is the precise target for O1. The model's (L) quantifies over subsets X ⊆ Q, Y ⊆ E with equal internal contexts (`model.tex:51–60`), which mixes F with L and T and reads close to "subset replay equals stock". The buffer form says what a source proof must establish: no code path in F reads outside W_w, per pair, given g. Its truth is exactly as open as before.

Neither (a) nor (b) is a theorem worth a section. Read as a "four-layer composition theorem", the model is notation over existing lemmas, and the draft does not claim otherwise.

### 4.3 The smallest addition that is not a restatement: multi-block layout L^{b}
Rule L above needs (K). At UniRef or nr scale, (K) fails and the wrapper must refuse (O4). The question is what L^{b} does to invalidation and to replay.

**Definitions.**
- **Stream coordinates** (`nrec/PROTOCOL.md:19–21`). Record k of X occupies [o_k, o_k + L_k). Its single delimiter sits at o_k + L_k, and o_{k+1} = o_k + L_k + 1.
- **Cuts.** A cut of X is the stream position c = o_y of the first residue of a record y that begins a block other than the first. cut_b(X) is the set of cuts. It is a function of the length sequence and b (`sequence_file.cpp:223–224`).
- **Windows.** x's stream window is W(x) = [o_x − b, o_x + L_x + a), with half-open bounds. W(x) **straddles** a cut c if it contains a position < c and a position ≥ c.
- **Block-local signature.** σ^{blk}_w(x; X) is σ_w computed on the sub-stream of x's block. Positions outside the block become edge segments E⟨n⟩. Each block buffer starts with P padding characters (`string_set.h:41`). Each record is followed by one delimiter (`string_set.h:88`, `padding_len`). After the last record, `finish_reserve` resizes the buffer to `raw_len() + PERIMETER_PADDING` and fills the tail with the padding character (`string_set.h:46–52`). The padding character equals the delimiter.
- **Identity match.** For e ∈ E_1 \ Δ, let e₀ be the unique record of E_0 with h(e₀) = h(e). It exists because e ∉ Δ, and it is unique by (ID).
- N^{blk} = {e ∈ E_1 \ Δ : σ^{blk}_w(e₀; E_0) ≠ σ^{blk}_w(e; E_1)}.

**Lemma M1 (block-local signature sufficiency; proved, a corollary).** Assume (T), L^{b} with P ≥ max(b, a) at every block edge, and equal h(x). Then σ^{blk}_w(x; X) = σ^{blk}_w(x; X′) implies equal internal windows.

*Proof.* Apply Lemma 2 to the block buffer. ∎ This is a restatement too.

**Proposition M2 (cut-induced invalidation is bounded; proved, elementary).**

*Assumptions*, all enforced by the contract:
- (ID) unique hashes;
- every sequence is non-empty, so L_k ≥ 1 (`check_records`; `O_REPORT.md:46–48`);
- records are separated by exactly one delimiter, so each record together with its delimiter occupies at least two stream positions;
- P ≥ max(b, a).

*Statement.* Let Cut_i be the set of records of E_i whose window W straddles some cut of E_i. For every e ∈ E_1 \ Δ, e ∈ N^{blk} only if at least one of the following holds:
- e ∈ N_rec;
- W(e) in E_1 straddles a cut of E_1, that is, e ∈ Cut_1;
- W(e₀) in E_0 straddles a cut of E_0, that is, e₀ ∈ Cut_0.

Hence |N^{blk} \ N_rec| ≤ |Cut_0| + |Cut_1|, and

  |Cut_i| ≤ (⌈(a − 1)/2⌉ + ⌈b/2⌉) · |cut_b(E_i)| ≤ (a + b + 2) · |cut_b(E_i)|.

*Proof.*
1. **Non-straddling windows are unchanged.** Inside a block buffer, records and single delimiters are laid out exactly as in the stream, shifted by a constant. So if W(x) straddles no cut, σ^{blk}_w(x; X) = σ_w(x; X).
2. **The inclusion.** If e ∉ Cut_1 and e₀ ∉ Cut_0, step 1 gives σ^{blk}(e₀; E_0) = σ(e₀; E_0) and σ^{blk}(e; E_1) = σ(e; E_1). Then σ^{blk} differs only if σ differs, so e ∈ N_rec.
3. **From inclusion to the count.** The map e ↦ e₀ is injective. So at most |Cut_0| records e have e₀ ∈ Cut_0, and at most |Cut_1| have e ∈ Cut_1.
4. **Count per cut c.** A record lies entirely on one side of c, so its window can straddle c only through one region:
   - *Records of the earlier block.* A record x of the earlier block straddles c iff its after-region [o_x + L_x, o_x + L_x + a) contains c. Write ℓ_x = o_x + L_x for the position of x's delimiter. The block's last record has ℓ = c − 1, since its delimiter immediately precedes c. So the condition is ℓ_x ∈ [c − a + 1, c − 1], a range of a − 1 integers.
     - A record with ℓ_x = c − a has after-region [c − a, c), which does not contain c. It is correctly excluded: those bytes lie inside the earlier block in both the stream and the block buffer.
     - Successive records satisfy ℓ_{k+1} ≥ ℓ_k + 2. So at most ⌈(a − 1)/2⌉ records qualify.
   - *Records of the later block.* A record x of the later block straddles c iff its before-region [o_x − b, o_x) contains a position < c, that is, o_x ∈ [c, c + b − 1], a range of b integers.
     - The range includes the block's first record y, with o_y = c. Its block-local before-bytes are padding, while its stream before-bytes are the preceding record's residues and delimiter.
     - Successive starts differ by at least 2, so at most ⌈b/2⌉ records qualify.
   - *Total.* At most ⌈(a − 1)/2⌉ + ⌈b/2⌉ ≤ (a + b)/2 + 1 ≤ a + b + 2 records per cut. At w = (16, 32) this is 16 + 8 = 24.
   - *Union over cuts.* Summing over cuts upper-bounds |Cut_i|, even when blocks are shorter than a window and one record straddles several cuts.
5. **Why non-emptiness is needed.** Without L_k ≥ 1, empty records spaced one position apart could fill either range without limit, and the per-cut bound would fail. ∎

The earlier version of M2 was not well-typed: it formed a union of records from E_0 and E_1 without an identity match. Its intervals also omitted the later block's first record. The corrected count, ⌈(a − 1)/2⌉ + ⌈b/2⌉ per cut, still fits under the old constant a + b + 2, so the numeric bound stands.

What this shows:
- **The invalidation side of multi-block layout is cheap, even though one insertion near the start of the release shifts every later cut.** The cost is bounded by the number of blocks times the window, not by |E| and not by the size of the change.
- This contrasts with Incoop's fixed-size chunking problem (§7). There, a shifted chunk boundary changes whole map-task inputs. Here, dependence is windowed, so only records near cuts are affected.
- The bound is weak in one respect: it says nothing about replay.

**Lemma M3 (layout-faithful replay; sufficient condition, partly proved, three labeled gaps).**
*Setting.* A replay input X″ is X′ = I ∪ H(I), cut into groups, with filler records inserted between groups. It runs under block size b″. Let cut″ be X″'s greedy cuts.

*Condition (Φ).*
- For every stock block B_j of X_1, the records of I ∩ B_j and their halos, truncated at B_j's edges, form contiguous groups in X″.
- Every group containing B_j's first record starts a block of X″.
- Every group containing B_j's last record ends a block of X″.
- No cut of X″ falls inside the window of any x ∈ I.
- No filler lies inside the window of any x ∈ I.

*Claim (σ part, proved by sketch).* (Φ) implies σ^{blk}_w(x; X″) = σ^{blk}_w(x; X_1) for every x ∈ I. *Sketch:* the halo argument applied inside each block, with stock block edges reproduced as replay block edges, which are padding in both runs.

*What would still be needed for exact output (each unproved):*
- **Gap M3-a (feasibility).** Whether b″ and filler lengths satisfying (Φ) exist under the greedy rule. DESIGN §3 treats a group that spans both edges of a stock block as infeasible for a smaller block size (`DESIGN.md:160–170`).
  **Coordinator note, 2026-11-18.** That gap is closed for the special case b″ equal to the stock block size. `LAYOUT_FEASIBILITY.md` Lemma C: the stock size lies in every non-final block's cut interval, so a spanning group is replayed as that whole block. No general existence result is claimed for a smaller block size. Gap M3-b's "unverified in source" is superseded on the seed path by the same note (the mask letter does not seed). Neither fact makes filler records output-neutral. (L⁺) stays open.
- **Gap M3-b (filler neutrality).** Whether all-`X` fillers produce no seeds and no rows. Unverified in source (`DESIGN.md:163`). Fillers also add letters, which `--dbsize` pins.
- **Gap M3-c (J and per-block state).** The multi-block run prints through `join_blocks` with key (e-value, score, target_oid) (`join_blocks.cpp:127–140`). Two things are untested: whether one multi-block replay invocation reproduces stock order, given that relative oid order of U is preserved but fillers interleave; and whether any per-block capacity limit can change results (`DESIGN.md:153–158`).

M3's σ part and M2 are the smallest statements here that are not already in the manuscript. M3 as an exactness result is **unproved**. Its closest predecessor is the stable-partitioning problem in Incoop (§7). The technical difference is that Incoop controls the partitioner with content-defined chunking, while Halo must reproduce DIAMOND's fixed greedy cutter using only supported options (`-b`, filler records).

---

## 5. Independence counterexamples

Each construction drops one named premise, keeps the others, and breaks a named conclusion. **Abstract** constructions use a consumer F that satisfies every remaining premise. They show the theorem schema cannot drop that premise. They are not claims about DIAMOND's output.

**C1. Whole-record key (T-aware σ) versus raw windows. Breaks the window-equality step of CC.** Replace σ by the raw residue window. Keep (T) with a τ that reads the whole record (tantan's forward–backward pass).
- *Construction:* edit a neighbor y of e outside e's raw window, keeping y's length. y's identity changes. e's raw window is unchanged, but τ(y)'s bytes inside e's window can change.
- *Evidence (finite, registered):* changed fingerprint-visible bytes under equal raw contexts in 20/214 reference-axis and 22/214 query-axis constructed cases. All controls passed. **No focal output changed** (`diagnostics/raw_vs_internal/REPORT.md`; `model.tex:126–133`).
- So the premise is independent at the level of internal windows, and that is shown on DIAMOND. At the output level it is shown only abstractly, by a consumer that emits a function of W(e). The registered raw rule was also exact on all four workloads (`nrec/RESULT.md`). This is the only empirical fact used in §5.

**C2. G-inv dropped, G-pin kept. Breaks CC, leaves RF intact.** Abstract, mechanism source-backed: replace `--min-score` with an e-value threshold t, which `config.cpp:301` would no longer override.
- *Construction:* take a deletion-only release with |E_1| < |E_0| and every deletion far from e, so e ∉ Δ⁺. Choose (q, e) with E-value(E_0) > t ≥ E-value(E_1). Then (q, e) ∈ pairs(S_1), but (q, e) ∉ K and e ∉ Δ⁺, so CC fails.
- The tripwire is silent unless e lies in U through another query.
- RF still holds on A × U, because replay pins g_val.

**C3. G-pin dropped, G-inv kept. Breaks RF, leaves CC intact.** Abstract, mechanism source-backed: omit `--dbsize` in replay. E-values are computed from letters(E′) (`O_REPORT.md:88`), so row bytes differ. Existence is unchanged under `--min-score`, so CC holds. C2 and C3 together show that G-inv and G-pin are independent.

**C4. (S) dropped. Breaks RF and ORD while CC holds.** This is DESIGN R3b (`DESIGN.md:99–126`), rated minor there: ranking with early stop that depends on seeded but hitless targets, which never appear in any output.
- The mechanism executed once under θ, in 1 of 960 W1 queries, with no output effect (`PROOF_OBLIGATIONS.md:44–47`; `carc/nr/RESULT.md`).
- This is not exact top-k, and it does not contradict TopK(C) = TopK(E).

**C5. (K) dropped. Breaks RF.** Abstract for output; source-backed for windows.
- *Construction:* e is the first record of stock block 2 of E_1, so in stock its window before position o(e) is padding. A single-block replay places τ(y) δ there instead, where y is e's file predecessor. The AVX2 fingerprint for a seed within 16 positions of e's start loads from q − 16 (`finger_print.h:71`), so the bytes read differ.
- Whether the output differs on DIAMOND is not observed; it is baseline B1 of DESIGN §5, which was not run.
- The same construction shows σ equal but σ^{blk} unequal. N_rec under-invalidates in the multi-block case. M2 accounts for that by the identity match: e is extra-invalidated when e's window in E_1, or e₀'s window in E_0, straddles a cut.

**C6. Gap note for O1: a stage outside the fingerprint window. No counterexample is known, and none is claimed.** F-loc_w at w = (16, 32) rests on the fingerprint read alone. Suppose some later stage reads more than a = 32 bytes beyond a seed near the end of e, for example an extension that does not stop at the delimiter. Then a change to a neighbor's bytes at distance more than a leaves σ_w(e) equal but changes the bytes read, and the theorem's hypothesis fails at w.
- Untraced: gapped-filter loads near target ends (`SOURCE_TRACE.md:33`), extension behavior at δ, and seed-index composition.
- Probes can falsify a radius but cannot discharge one (`model.tex:228–236`). This premise blocks the theorem.

---

## 6. Epistemic matrix and claim-to-evidence matrix

### 6.1 Epistemic layers
| Premise / property | Established from source | Configured | Enforced at run time (wrapper) | Finite evidence (name only; not upgraded) | Unresolved |
|---|---|---|---|---|---|
| (T) per-record τ | `masking.cpp:226–243` (per-record loop; read); tantan per record per `diagnostics/raw_vs_internal/REPORT.md` | `--comp-based-stats 1`, `--motif-masking 0` | — | same REPORT: 0/428 focal records changed | other θ (SEG, motif, lazy masking) |
| (K) single block, P = 256 | `string_set.h:36, 41, 88`; `sequence_file.cpp:223–224` | `-b 2.0` | letter bounds before; all progress lines after; P2 refusal (`O_REPORT.md:66–85`) | `carc/osuite/RESULT.md` (P2) | multi-block (§4.3) |
| (S) no ranking or early stop | `extend.cpp:116–117` | `--no-ranking`, `-k 0` | — | `carc/nr/RESULT.md` | — |
| (S) SIMD batching lane isolation | per-lane bins, saturation, traceback (`SOURCE_TRACE.md:30–48`, source record) | — | — | `carc/batch/RESULT.md` (177 variants) | lane isolation under shared band argued, not proven |
| (F-loc_w), w = (16, 32) | fingerprint only: `finger_print.h:71–72, 112–114, 148–150` | — | tripwire (falsification only) | pilots 1, 4b, 4c, 4e (`model.tex:252–255`) | **O1 open** |
| (G-inv) | `config.cpp:301`; `extend.cpp:276`; algorithm switch (`O_REPORT.md:89`) | `--min-score 40` | refuse ≥ 256 MiB; require double-indexed | `nrec/RESULT.md` (M_rec = ∅ on 4/4) | completeness of the enumeration (O6) |
| (G-pin) | dbsize → E-value (`O_REPORT.md:88`) | `--dbsize` = letters(E_1) | — | byte equality in `nrec/RESULT.md`, `carc/osuite/RESULT.md` | completeness of the enumeration (O6) |
| (J) order | κ total; ReorderQueue (`O_REPORT.md:112–132`); join key `join_blocks.cpp:127–140` | `-k 0`, `--max-hsps 1` (default) | — | `carc/osuite/RESULT.md` P4 (18 tie groups) | equivalence of the join printing path |
| (D) determinism | — | `--threads 2` | — | repeated stock runs in every workload | **O8: finite only** |
| (ID) | printed id = title cut (`O_REPORT.md:36–40`) | — | `check_records` (`halo/contract.py`) | `carc/osuite/RESULT.md` P1 7/7 | — |

### 6.2 CC, replay fidelity and ordering stated separately
- **CC** is pair-set inclusion. It needs G-inv, not G-pin. τ = 0 is not evidence for it, because misses outside A × U are invisible (`model.tex:221–225`).
- **RF** is per-pair content equality on A × U. It needs G-pin and F-loc. It can be falsified by τ > 0 only for pairs inside A × U.
- **ORD** is the relative order of retained rows. It is conditional on RF and needs (J) and (K).

### 6.3 Claim-to-evidence
| Claim | Status | Evidence pointer |
|---|---|---|
| N_raw ⊆ N_rec | discharged (unconditional) | `nrec/PROTOCOL.md:56–61` |
| Lemma 2 / Rule L under (T), (K) | discharged, conditional on (T), (K) | `model.tex:146–155` |
| (T) for θ_nr | discharged (source) | `masking.cpp:226–243`; raw-vs-internal REPORT |
| (K) | enforced | `O_REPORT.md:58–85`; `carc/osuite/RESULT.md` |
| (S) ranking under θ_nr | discharged (source) | `extend.cpp:116–117` |
| (S) batching | finite | `carc/batch/RESULT.md` |
| F-loc_w (O1) | **open** | §5 C6 |
| G-inv | discharged for enumerated items; enumeration open | `config.cpp:301`; `extend.cpp:276`; `PROOF_OBLIGATIONS.md:60–62` |
| G-pin | enforced (option); enumeration open | `O_REPORT.md:88` |
| ORD given RF | discharged within the contract | `O_REPORT.md:112–132` |
| D (O8) | finite | `PROOF_OBLIGATIONS.md:64` |
| Raw-window invalidation (O3) | **falsified** at the window level | raw-vs-internal REPORT; `model.tex:126–133` |
| CC on tested workloads | finite | `nrec/RESULT.md` (4/4); `carc/nr/RESULT.md` (W1–W5) |
| End-to-end byte equality | finite | `carc/osuite/RESULT.md`, `carc/nr/RESULT.md`, `nrec/RESULT.md` |
| G-inv ⫫ G-pin (C2, C3) | discharged (abstract constructions) | §5 |
| M1 | discharged (corollary) | §4.3 |
| M2 (cut bound) | discharged (elementary proof) | §4.3 |
| M3 σ part | proof sketch | §4.3 |
| M3 exact multi-block replay | **open** (gaps a–c) | §4.3; `DESIGN.md:128–191` |
| Two-sided variant (§3.1) | derived; not implemented; outside the contract | §3.1 |

---

## 7. Prior-art overlap

Each entry gives: closest predecessor; technical difference; new result still required; remaining uncertainty.

**Cheney, Ahmed, Acar. "Provenance as dependency analysis." *Mathematical Structures in Computer Science* 21(6):1301–1337, 2011. doi:10.1017/S0960129511000211.** Read: §1 (introduction, contributions) and the start of §2, from arXiv 0708.2173. The formal definition in §3 was not read in full this session. Rating: **trust.**
- **Closest predecessor** for the formal shape. Dependency-correct annotations over-approximate how an output part may change when input parts change. They give "data slices", the subsets of the input relevant to a part of the output. Minimal dependency provenance is not computable. Their PPDP 2014 follow-up summarizes the guarantee as "some parts of the output will not change if certain parts of the input are fixed".
- **Technical difference.** Their queries are white-box NRC with a semantics that derives dependence. Halo's dependence (F-loc) is declared for an unmodified native binary and only partly source-argued. Halo's replay input Q′, E′ is a data slice for the output part A × U, and σ is a dependency-correct over-approximation at record granularity.
- **New result required.** None on the provenance side. The open item is a source-level dependence certificate for DIAMOND's stages (O1), which is program analysis of one binary, not a theorem in their framework.
- **Uncertainty.** Backward composition of dependence through layers is the standard compositionality of dependency analysis, slicing and information flow. **Calling it new would be rebranding.** The uncomputability result does not transfer to a semantic lower bound here, and none is claimed.

**Acar, Blelloch, Harper. "Adaptive functional programming." POPL 2002; ACM TOPLAS 2006 (doi:10.1145/1186632.1186634).** Read: the abstract and the change-propagation section excerpt (priority queue of affected reads ordered by timestamp, conservative comparison of a target before propagating); correctness is stated as equality with complete re-evaluation. The full PDF was not read. Rating: **trust** for the mechanism; read depth partial. Related: Acar et al., TOPLAS 2009, provisional per the existing note.
- **Closest predecessor** for "re-execute what is affected, reuse the rest, equal to from-scratch".
- **Technical difference.** Their programs are written with modifiables, and the dependence graph is recorded at run time. Halo records no trace: the affected set is computed from σ, and reuse happens at pair granularity by re-running the unmodified program on a reduced input.
- **New result required.** None from self-adjusting computation.
- **Uncertainty.** None material.

**Incoop. Bhatotia, Wieder, Rodrigues, Acar, Pasquini, SoCC 2011 (doi:10.1145/2038916.2038923).** Read: §1, §2 (design, stability, stable partitioning) and the start of §3 (Inc-HDFS content-based chunking with Rabin markers). Rating: **trust.**
- **Closest predecessor for §4.3.** Inserting a record shifts fixed-size partition boundaries and invalidates about half of all map tasks. Content-defined chunking stabilizes the boundaries.
- **Technical difference.** Incoop controls the partitioner, and map tasks are record-local by API contract. Halo cannot change DIAMOND's greedy cutter, and dependence crosses record boundaries through the layout. M2 shows the invalidation cost of shifted cuts is bounded by windows. Reproducing cut status in replay (M3) would need fillers and a different `-b`, both deviations from θ.
- **New result required.** M3's gaps a–c.
- **Uncertainty.** Whether a cutter-agnostic emulation is feasible at realistic sizes.

**INCR. Xie, Lamprou, Xia, Vasilakis, OSDI 2026.** Full paper read 2026-09-27, per the existing note `papers/2026-incr.md`. **Rattle. Spall, Mitchell, Tobin-Hochstadt, OOPSLA 2020**, per the existing note. Neither was re-fetched this session. Rating: **trust.**
- **Closest predecessors** for bolt-on reuse with unmodified programs.
- **Technical difference.** Reuse is at command grain with traced file dependencies. INCR's optional chunking relies on crowdsourced "stateless" annotations. Neither addresses record-level dependence inside one invocation, or coupling through a neighbor's layout.
- **New result required.** None from them.
- **Uncertainty.** ProcessCache, Nectar and iThreads were not opened this session (unread).

**Krishnamoorthy, Baskaran, Bondhugula, Ramanujam, Rountev, Sadayappan. "Effective automatic parallelization of stencil computations." PLDI 2007.** Read: §1 and the start of §4 (overlapped tiles duplicate iteration points so a tile has no incoming dependence; a constructive companion hyperplane). **Meng, Skadron, "Performance modeling and automatic ghost zone optimization for iterative stencil loops on GPUs"** (doi:10.1145/1542275.1542313; I did not confirm the proceedings venue). Read: §1–2. Rating: **trust** for both.
- **Closest predecessor** for the halo construction.
- **Technical difference.** Stencil dependence vectors are known from the program. Halo's radius is declared on bytes. Because T is record-local but not byte-local, the halo must be built from whole records, which the raw counterexample (C1) shows matters.
- **New result required.** None. The halo itself is not novel (`DESIGN.md:213–214`).
- **Uncertainty.** None.

**iBLAST** (Dash et al., PLoS ONE 2021; trust), **iSeqSearch** (Yoo et al., PeerJ 2025; provisional), **GeStore** (Pedersen et al., HiBB 2013, LNCS 2014; trust), **mpiBLAST** (Darling et al., 2003; trust). As characterized in the existing notes and in `DESIGN.md:193–208`, and not re-dismissed:
- iBLAST: identical hits and E-values on its growth-only cases, plus deliberate extra hits.
- iSeqSearch: "nearly identical" results for DIAMOND.
- GeStore: plugins generate incremental inputs for unmodified tools.
- mpiBLAST: owns the database-length pin.
- **Technical difference.** None of them analyzes neighbor-context coupling, edits and deletions with byte identity, or layout.
- **New result required.** None from this draft.
- **Uncertainty.** Whether expert scripts already pin context for DIAMOND (`topics/exact-reannotation-exposed-coupling.md`).

**Novelty, stated plainly.** "Dependency tracking applied to DIAMOND", or a four-layer rewrite of Proposition 1, is not sufficient evidence of novelty, and this draft does not claim it. What survives is what DESIGN §6 already lists: the registered falsification of raw-window invalidation, and conditional byte-identical reproduction under edits and deletions. To that this draft adds M2, a small proved bound, and M3, an open multi-block lemma whose closest predecessor is Incoop.

---

## 8. Explicit non-claims
- **No necessity.** None of the premises is shown necessary for exact replay. The counterexamples in §5 show that the proof schema cannot drop a premise. They do not show that DIAMOND's output changes when a premise is dropped, except at the window level for C1.
- **No minimality.** σ is not claimed to be the semantically minimal invalidation set. R2 remains a read-set tightness remark over 𝒯_rec (`DESIGN.md:69–84`), not a semantic bound. No new lower bound is proposed.
- **No impossibility.** No selection impossibility is claimed. R3b remains a minor proposition about pre-alignment pruning, with the wrapper class 𝒲_g defined there. Exact top-k after full alignment is compatible with exact replay (R3a).
- **No universal radius.** w = (16, 32) is declared, not inferred. O1 is open.
- **Not claimed from finite evidence:** determinism (O8), batching isolation, or completeness of the global enumeration (O6).
- **No multi-block exactness.** M3 is unproved, with gaps a–c.
- **Wording.** No "possible exactly when", no "iBLAST is approximate", no "opaque binary". The setting is an unmodified binary with source-informed contracts.
- **No speed claims.**
