# Research design: from a careful DIAMOND workaround to a defensible paper

*Status: design for review. Nothing here has been implemented or run. CARC benchmark job 14309142 was queued and
untouched while this was written.*

## 0. Ground rules carried forward
- Finite exact outputs ≠ universal exactness. Five workloads matching byte for byte is an observation, not a
  theorem.
- A bounded internal read ≠ a bounded dependence on raw bytes. The fingerprint reads 48 internal bytes, yet those
  bytes depend on whole neighboring records through tantan masking. This is the registered counterexample.
- The current method is **N_rec + `--no-ranking`** (θ_nr). Equality with the default command (θ) is an observation on
  tested inputs.
- **O1** (bounded locality beyond the fingerprint), **O8** (determinism) and the unresolved parts of **O6** stay
  explicit in everything below.

## 1. Research baseline (inventory)
| Category | Content |
|---|---|
| **Inherited from TARE** | Entry-hash release diff; global pinning (`-Z` / `--dbsize`); candidate replay; pads and an audit; refusal rules R1–R6; coupling classes C0–C4; DIAMOND *refused* as C2 (neighbor-byte coupling) |
| **Established in prior literature** | Incremental computation by change propagation over dependence traces (self-adjusting computation; Adapton). Build systems with tracing of opaque commands (Rattle; "Build Systems à la Carte"). Incremental data-parallel jobs with content-defined chunking for stable partitions (Incoop) and cached derived datasets (Nectar). Incremental execution of unmodified multithreaded binaries (iThreads). Halo/ghost cells and overlapped tiling: duplicated boundary context traded against redundant work (Kjolstad & Snir; Krishnamoorthy et al., PLDI'07). Provenance as dependency analysis: dependency-correctness, minimal dependency provenance not computable, sound dynamic/static approximations (Cheney, Ahmed & Acar, MSCS 2011). Incremental biological search: iBLAST (growth-only; merge with E-value correction; 2× max_target_seqs) and iSeqSearch for DIAMOND and MMseqs2 (growth-only; "nearly identical"). BLAST `max_target_seqs` early-stage selection depends on database order (Shah et al. 2019). MMseqs2 `clusterupdate` (incremental clustering, not search) |
| **Discovered about DIAMOND 2.2.5** | Neighbor coupling on **both** inputs through the stage-1 fingerprint (q−16…q+31, same window on NEON and AVX2). Tantan masks whole records, so a raw window is insufficient (registered counterexample). Automatic `--algo` follows the *actual* database size, not `--dbsize` (observed: query-indexed at 418 M letters). Adaptive ranking with early stop executes (1 of 960 queries, 288 targets skipped, no output change there). Output order is a total order (e-value, score, block id). Lanes are isolated under shared batch geometry (argued; 177 registered variants, no change). The runtime AVX2 dispatch was observed |
| **Implemented and empirically evaluated** | Two-axis halo replay (16/32); record-level N_rec; contract guards (I, A, K, τ = 0, completed); θ_nr. Exact on W1–W5 (Mac and CARC; Mac and CARC stock byte-identical); O7 and O5 suites; batching interventions. Mac benchmark 1.88× (a **different method**: raw-context N, warm manifest, θ with ranking). CARC benchmark of N_rec + θ_nr **pending** (job 14309142) |
| **Conditionally argued** | Proposition 1 (exact replay | D, G, L, O, R, CC); Lemma 2 (signature sufficiency | R(i), K); O5 given content fidelity; lane isolation (masked-cell equivalence, int8/int16 equivalence without saturation) |
| **Unresolved** | **O1**: gapped-filter and extension reads near target ends, seed-index composition. **O8**: outside 2 threads and one node type. **O6**: batching supported by finite tests only; the enumeration is not proven complete. Multi-block layouts and databases ≥ 256 MiB unsupported (refused). Only Swiss-Prot scale tested, where full recompute takes ≈ 20 s |

**Strongest reviewer objection.** *"This is a careful wrapper for one configuration of one tool on one small
database. Full recomputation already takes 20 seconds. The theorems restate their assumptions. Exactness is
demonstrated on five workloads with several obligations open. Nothing transfers."*

Every point is currently fair. A paper must answer at least three of them:
- a non-trivial technical result that is **not** a restatement;
- **scale**, where incremental work actually matters, which today runs straight into the unsupported multi-block and
  algorithm-switch regime;
- **transfer** to a second real tool or a precisely characterized class.

## 2. Closest prior work: problem, assumptions, mechanism, guarantee, evaluation
Reading depth is marked: **[FT]** full text or method sections read; **[S]** technical summary or official
documentation; **[A]** abstract or secondary sources only.

| Work | Problem | Assumptions | Mechanism | Guarantee | Evaluation | Distinction from us |
|---|---|---|---|---|---|---|
| iBLAST, PLOS ONE 2021 **[FT]** | Update BLAST results when the database grows | **Growth only** (δ = added fraction); NCBI BLAST statistics | Search the new delta only; recompute E-values for the database size; merge; keep 2 × max_target_seqs | "Identical": same hits, same order, 100 % E-value match in case I; finds *extra* hits that BLAST misses (so not byte-identical under top-k) | blastn and blastp nt/nr subsets, 2.9–5×; a 640-core case at 3.1× | No deletions or edits; no neighbor context (BLAST has none); top-k handled heuristically. We handle edits and deletions and neighbor coupling, with byte equality under a declared contract or refusal |
| iSeqSearch, PeerJ 2025 **[FT]** | Incremental BLAST, MMseqs2, DIAMOND | Growth only (SCOPe batches) | iBLAST merge with Spouge statistics | **"Nearly identical"**: > 90 % hit overlap; Kendall τ 0.48 (iDiamond); sometimes more hits | SCOPe Astral; speedups claimed up to 19× (the table supports about 3× cumulative) | Approximate; no masking, context, ranking or block analysis; no guarantee. **This is the closest real competitor, and it is approximate** |
| Shah et al., Bioinformatics 2019 **[A]** | `max_target_seqs` semantics | — | — | The result depends on database order | — | An instance of our "adaptive selection" impossibility class |
| MMseqs2 `clusterupdate` **[S]** | Update a clustering for a new release | Cluster ids stable | Assign new sequences and remove deprecated ones | Not equal to reclustering from scratch | UniProt-scale clustering | Clustering, not search; no exactness claim |
| Cheney, Ahmed & Acar, MSCS 2011 **[FT §1]** | Which input parts an output part depends on | White-box query language (NRC) | Annotation propagation; dynamic and static analyses | *Dependency-correct* (sound) annotations; **minimal ones are uncomputable** | Small examples | They analyze the program. We cannot see the binary's program semantics: we combine source reading for one pinned version, declared contracts, enforcement and falsification. Their uncomputability result means **any "minimal invalidation" claim of ours must be relative to an opacity assumption** |
| Self-adjusting computation (Acar 2005); Adapton (PLDI'14) **[A/S]** | Re-run only the affected parts of a program | The program is written in or instrumented by the framework | Dynamic dependence graph; change propagation | Equals from-scratch (proved) | Microbenchmarks; speedups often absent | They require control of the program. We treat an unmodified binary whose internal dependence is only partly known |
| Rattle, OOPSLA'20; "Forward Build Systems, Formally" **[S]** | Incremental scripts of opaque commands | File-level read/write tracing (fsatrace); commands deterministic | Skip a command if its traced input files are unchanged; hazard detection | Same result as running in order, or an error | Build scripts | File granularity: any input change re-runs the whole command. We need **record-level** dependence *inside* one file and one command |
| Build systems à la carte, ICFP'18 / JFP'20 **[A]** | Taxonomy of schedulers and rebuild strategies (traces, hashes) | Tasks with declared or dynamic dependencies | Verifying, constructive and deep traces | Correctness defined per rebuild strategy | Shake, Bazel and others | Our "summaries" (direction C) are their verifying traces at record granularity. **Not new by itself** |
| Incoop, SoCC'11 **[A]** | Incremental MapReduce | Deterministic map/reduce; fine-grained chunks | Content-defined chunking for stable partitions; memoized tasks; contraction trees | Same output as from scratch | Hadoop jobs | Overlap-free chunking of a *transparent* dataflow. Our records feed an opaque binary whose reads cross chunk (record) boundaries |
| Nectar, OSDI'10 **[A]** | Cache derived datasets with their programs | DryadLINQ programs | Program fingerprints and a cache | Reuse when the program and inputs match | Production logs, 240 nodes | Whole-computation reuse; no partial invalidation inside an opaque tool |
| iThreads, ASPLOS'15 **[A]** | Incremental runs of unmodified pthread programs | Page-level memory tracking; deterministic threading (Dthreads) | Memoize thunks; re-execute those whose read pages changed | Equals from scratch | Parallel benchmarks | Closest "opaque binary incremental" system, but it works at page and thread granularity inside one process and needs a deterministic runtime. We re-execute a *subset input* with no runtime support |
| Overlapped tiling, PLDI'07; ghost cells, ParaPLoP'10 **[A]** | Parallelize stencils without inter-tile dependences | Known, static stencil radius | Duplicate halo cells; redundant compute | Exact (same arithmetic) | Stencil kernels | The halo idea itself is old. Novelty can only come from *how the radius is obtained and checked for an opaque tool* and from the interaction with transforms and layouts |
| libdft / dynamic taint **[S]** | Byte-level data flow in unmodified binaries | Pin instrumentation | Shadow-memory tags | Explicit flows only; **implicit (control) flows ignored**, so unsound | Overheads | Could *falsify* contracts automatically. It would miss exactly the dependences we found (masking decisions and early stops are control-flow-mediated) |

**Bottom line.** Halos, conservative invalidation, dependency closure, dynamic programming and hash manifests are all
established. The defensible gap is narrow. **Exact (byte-identical) incremental re-execution of an opaque,
production sequence-search binary across arbitrary release edits** is the gap. It requires: dependence that crosses
record boundaries through *both* preprocessing and layout; global and adaptive-selection effects; and an explicit
contract that is enforced at run time and falsified by registered tests. iBLAST and iSeqSearch are growth-only and
approximate. Build-system and incremental-computation work either sees the program or works at file or page
granularity.

## 3. Directions
### A. Compositional dependency contracts (layered: transform → layout → consumer, plus globals and selection)
1. **Problem and assumptions.**
   - *Model:* P(X) = Sel ∘ F ∘ L ∘ T(X; G), where:
     - T acts per record (encoding, masking);
     - L lays records out (order, delimiters, padding, **blocks**);
     - F reads a declared window around each seed in the laid-out bytes;
     - G are global quantities (pinned or enforced);
     - Sel is per-query target selection (ranking, top-k).
   - *Wanted:* one closure object Σ(a) per record a that gives (i) a sufficient replay context and (ii) a sound
     cross-release invalidation test.
   - *Checkable:* layout facts (logs and bounds), identity rules, and global pins. *Assumed:* T's locality, F's read
     set (from source for one version), and determinism.
2. **Counterexamples to the obvious approach.**
   - A raw window of F's read radius: falsified by tantan (20/214 constructed cases).
   - Per-record independence: falsified by neighbor coupling (pilots 4 and 4c).
   - **Single-block halos at scale:** with `-b c`, DIAMOND cuts blocks by cumulative letters
     (`sequence_file.cpp:561–565`; `load_seqs` until ≥ c). One insertion early in the release can shift **every later
     block boundary**. A record that sat next to a neighbor can then sit at a block edge (padding), and vice versa.
     Its internal context changes although no record within reach changed. *The layout layer is itself non-local*
     (it depends on prefix letter counts). This follows from the source; it is not yet observed.
   - Adaptive selection: no finite contract is sound (the ranking early stop executes).
3. **Technical insight.** Dependence composes backwards through the layers:
   Dep(a) = Dep_T(L⁻¹(Read_F(L(a)))) ∪ Dep_L(a) ∪ G.
   - For an opaque per-record T, Dep_T of any byte of r is **all of r**. The registered tantan counterexample shows a
     real binary attains this worst case.
   - Dep_L is *local* for delimiter-joined single blocks. For multi-block layouts it is *computable but non-local*:
     the block partition of each release is a function of its length sequence alone, so Σ(a) can carry a
     block-edge flag computed in O(n) from lengths.
   - The same Σ serves replay (reproduce Σ's records **and its edge flags**) and invalidation (Σ₀ ≠ Σ₁).
4. **Concrete results** (to be proved; the stated risk is in parentheses).
   - **(R1) Composition theorem.** Under per-record T, window-local F over L, a block partition computed from lengths,
     pinned G and disabled Sel, P's output for a is a function of (Σ(a), G). The signature now includes block edges.
     *(Risk: close to its assumptions. Its value lies in the block layer and in being checkable.)*
   - **(R2) Opacity lower bound.** For any invalidation rule that may only assume "T is per-record", there is a
     per-record T that makes the rule unsound unless it invalidates every record in the closure. So N_rec is
     **minimal under opacity**. *(Small, but it delimits the claim. Distinct from Cheney et al.'s uncomputability of
     minimal provenance for white-box queries.)*
   - **(R3) Selection impossibility.** If Sel depends on the scores of other targets (top-k, ranking early stop), then
     for every finite radius there are releases where replay with complete candidates differs from stock. *(Easy
     construction. Its value is a unified boundary across DIAMOND `-k`/ranking, BLAST `max_target_seqs` and MMseqs2
     `--max-seqs`, with configurations that restore it.)*
   - **(R4) Layout-faithful replay for multi-block runs.** An algorithm that partitions replay by the new release's
     blocks, truncates halos at block edges, and merges per-block outputs in DIAMOND's join order. *(Hard part: the
     merge must reproduce `join_blocks` order using internal keys that the output prints rounded. It may require one
     multi-block replay run whose block cuts are forced to align, or a proof that printed keys suffice. It may fail.)*
   - *Complexity:* Σ for all records in O(n) from ordered (hash, length); invalidation O(|Δ| + n) without
     summaries; replay cost dominated by the searches.
5. **Closest prior work.**
   - Cheney et al.: dependency-correctness over a white-box query language. Here the composition is over an opaque
     binary, with contracts from pinned source plus enforcement.
   - Halos and overlapped tiling: a known radius over a regular grid. Here the radius is obtained through a transform
     with whole-record reach, and the layout is irregular and non-local.
   - Rattle and iThreads: file- or page-level granularity.
6. **Implementation.**
   - Σ with block-edge flags (small extension of `nrec.sigma`).
   - `--algo 0` as a separately qualified configuration (θ_nr,a0).
   - Per-block replay and merge.
   - Source trace of `join_blocks` ordering and of block loading for queries.
   - Data: two real releases of a ≥ 1 G-letter database (UniRef50 or UniRef90 slices, or full TrEMBL subsets).
   - Compute: full multi-block searches at tens of CPU-hours.
7. **Decisive falsification experiment.** A registered multi-block study:
   - releases engineered so boundaries shift (insertions before, deletions after), plus the real release pair;
   - controls with block edges inside and outside halos;
   - prediction: Σ-with-edges invalidation is complete (M = ∅) and replay is byte-exact;
   - the naive single-block-halo and Σ-without-edges arms **must** show a defect on boundary-shift cases (or the
     mechanism counts as unexercised).
   
   Kill A's scale claim if per-block merge order cannot be reproduced exactly.
8. **Risks and stop/pivot.**
   - The `join_blocks` order may depend on unprinted keys or on per-block state, which would kill R4.
   - Multi-block processing may introduce new globals (per-block seed statistics or index chunks), which would grow
     O6.
   - If R4 fails, fall back to the single-block scope, with R1–R3 plus transfer to a second tool.

### B. Context-aware execution planning (grouping vs duplicated context vs full recomputation)
1. **Problem.** Choose a partition 𝒢 of the replay queries, each searched against U_G ∪ H_E(U_G) with its own query
   halo, or fall back to full recomputation. Minimize T_shared + Σ_G T(G, H_Q(G), H_E(C_G)).
2. **Counterexamples to the obvious approach.**
   - *One global replay* (the current approach) wastes work on non-candidate pairs.
   - *Per-query groups* multiply fixed costs (`makedb`, process start-up, index building).
   - *Splitting a query's candidates across groups* breaks exact output order. The merge would need DIAMOND's internal
     e-value and score keys, which are printed rounded. **Groups must partition queries, not pairs.**
3. **Insight.** The correctness constraint (query-partition only) plus the halo-sharing cost turns this into a
   set-partition problem with an opaque, non-additive cost (DIAMOND's index and seed-join cost is not linear in
   |Q|·|E|). Over contiguous query orders it becomes a standard O(m²) dynamic program with a cost oracle.
4. **Formal result.** In general the problem is NP-hard (biclique-cover-like). The contiguous dynamic program is
   textbook. **No non-trivial result is in sight.**
5. **Prior work.** Multi-query optimization and shared scans; overlapped-tiling cost trade-offs; cost-based
   materialization. The only distinction is the order-preservation constraint.
6. **Implementation.** A calibrated cost model (held-out calibration), a group runner, and a merge by query position.
7. **Falsification.** On held-out workloads, the planner's choice must beat both the single global replay and full
   recomputation by ≥ 1.3×, and its cost predictions must rank plans correctly.
8. **Decision: reject as the primary contribution.** It is a plausible *engineering* add-on only if the pending
   benchmark's stage breakdown shows the replay search dominating T_U, with large cross-pair waste. Even then it
   strengthens validation more than novelty. The **full-recompute fallback rule** (when |Δ⁺| or the predicted
   replay cost is too high) is necessary and simple; it should be reported as such, not sold as a contribution.

### C. Conservative dependency summaries (skip parsing the old release)
1. **Problem.** Invalidation without re-reading E₀, under transforms, layout restrictions and uncertainty.
2. **Counterexample to the obvious approach.** A manifest of raw 16/32 contexts (the historical manifest) is unsound
   under tantan: it is exactly the falsified rule.
3. **Insight.** Under opaque per-record T, the minimal summary is the ordered (identity, length) sequence plus the
   block parameters. That is **a manifest of hashes and lengths**, i.e. a record-level verifying trace.
4. **Formal result.** Trivial.
5. **Prior work.** Build systems' verifying traces; content hashes; Nectar fingerprints. **No real distinction.**
6. **Decision: reject as a contribution.** Fold it into the implementation of A: a summary of (hash, length, order,
   block parameters) of about 40 B per record. Measure parse savings only if the benchmark stages show old-release
   parsing to be material.

## 4. Depth: what could actually carry the paper
- **Technical core (A):** the layered dependency contract, with the **non-local layout layer** made computable (R1,
  R4), bounded by an **opacity lower bound** (R2) and a **selection impossibility** (R3). R2 and R3 are small
  individually. Together with R1 and R4 they give a precise answer to *when* an opaque record-stream tool can be
  re-executed exactly and incrementally, and *what the minimal sound invalidation is*. Composition is classic; that
  boundary is not established for this setting.
- **Is a second real application needed? Yes, for any generality claim.** A synthetic tool can test the machinery
  but not transfer. Candidates:
  - **BLAST+** (per-subject reading: radius 0, but SEG/composition and `max_target_seqs` selection give an R3 case;
    TARE previously refused it at a probe);
  - **MMseqs2** (k-mer prefilter with `--max-seqs` selection, and its own masking).
  
  Choose the one whose contract is non-trivial *and* derivable from source within two weeks; that is the pivot gate.
  HMMER (TARE) is a radius-0 baseline, not a second application.
- **Evaluation design.**
  - *Baselines:* full recomputation; Δ-only (unsound; shows misses); raw-window N (historical; unsound by
    construction); iBLAST/iSeqSearch-style growth merge (approximate; report hit and order agreement); coarse
    block-level invalidation; TARE v1 (refusal).
  - *Workloads where the method should lose:* small databases (Swiss-Prot, where full recomputation is ≈ 20 s);
    high-churn releases (UniRef reclustering); deletion-heavy updates (W3-like Δ⁺ inflation); query sets with huge
    candidate fan-out (W5-like).
  - *Report the break-even point:* churn fraction and database size where full recomputation wins, with the cache
    fill amortized over k releases.
  - *Calibration:* any cost threshold or planner is calibrated on held-out releases or query sets and tested on
    others.
  - *Accounting:* wall time, CPU-hours, per-process peak RSS (not whole-job peaks), storage for caches and summaries,
    and cache-fill cost separately.
  - *Use of the pending benchmark:* its T_U stage breakdown (parse vs diff vs build vs search) will set implementation
    priorities, without presuming its s value.

## 5. Recommendation: one coherent paper
**Primary contribution:** layered dependency contracts for exact incremental re-execution of opaque record-stream
tools (A: R1–R4), with enforcement and registered falsification. **Supporting contribution:** the selection
impossibility and configuration boundary (R3), demonstrated across DIAMOND and a second real tool. B and C are
engineering details inside the evaluation.

**Central thesis (draft).** *Exact incremental re-execution of an opaque sequence-search tool is possible exactly
when its output factors through per-record transforms, a computable layout and a window-local consumer, with global
quantities pinned and adaptive selection disabled. The minimal sound invalidation under opacity is the whole-record
closure of the consumer's read window through the layout. A wrapper can enforce the checkable parts and refuse
otherwise.*

**Contributions (draft).**
1. A layered contract model, with a composition theorem that includes non-local block layout.
2. An opacity lower bound and a selection impossibility, with the configurations that restore exactness.
3. An enforcing wrapper and a registered-falsification methodology that found three real dependence mechanisms
   (whole-record masking, the actual-size algorithm switch, the ranking early stop).
4. An evaluation on DIAMOND at two scales and on a second tool, against strong simple baselines, including workloads
   where recomputation wins.

**Claim, prior work, result, experiment matrix.**
| Claim | Closest prior work | Technical result | Decisive experiment |
|---|---|---|---|
| Raw-window invalidation is unsound for real tools | Halos and ghost cells; TARE's radius probing | Registered counterexample (exists) | Already done (20/214) |
| Whole-record closure is sufficient and minimal under opacity | Cheney et al. (white-box, uncomputable minimum) | R1 + R2 | Synthetic opaque T plus a DIAMOND diagnostic |
| Layout non-locality is computable and repairable | None found for opaque tools | R1 (blocks) + R4 | Multi-block boundary-shift study (registered) |
| Adaptive selection precludes exact bounded replay | Shah et al. (order dependence, observed) | R3 | Constructed releases on DIAMOND θ and the second tool's selection |
| Exactness and benefit at scale | iBLAST, iSeqSearch (growth-only, approximate) | — | ≥ 1 G-letter real release pair; full baselines; break-even |

- **Minimum convincing outcome.** R1 to R3 proved and checked. DIAMOND single-block exactness (exists) plus a
  second tool's contract derived and either qualified exact or refused with a documented mechanism. An honest
  benefit analysis showing where incremental work loses.
- **Ambitious outcome.** R4 works: multi-block, layout-faithful replay exact on registered boundary-shift cases and on
  a real large release pair, with ≥ 3× speedup at ≥ 1 G letters under θ_nr,a0, and the second tool exact under its
  restored configuration.
- **Novelty uncertainties.**
  - R1 may be judged definitional.
  - R2 and R3 may be judged folklore.
  - Reviewers may see the multi-block work as engineering unless R4 needs a non-obvious ordering argument.
  - The closest competitor (iSeqSearch) is weak on guarantees, which helps only if reviewers value exactness.
  - Systems venues may ask for more than one tool.
- **If the optimistic hypothesis fails.**
  - *If R4 fails:* an empirical-plus-formal paper on *when exact incremental re-execution of opaque search tools is
    possible*, single-block scope, two tools, three discovered mechanisms, impossibility and lower bound. That suits
    a venue valuing correctness and methodology over speed.
  - *If speedups vanish at scale:* report the break-even analysis as the result. Do not hide it.

## 6. Staged plan with effort (no work starts before review)
| Stage | Tasks | Effort | Gate |
|---|---|---|---|
| S0 | Read the pending benchmark's stage breakdown; decide whether summaries (C) or planning (B) matter for engineering | 1 day | — |
| S1 | Formalize the layered model; prove R1 (single-block), R2, R3; write synthetic opaque-T tests | 2–3 weeks | A proof that is not a restatement (R2 and R3 crisp; R1 with blocks stated) |
| S2 | Source-trace DIAMOND block loading (queries and references), `join_blocks` ordering, and `--algo 0`; qualify θ_nr,a0 | 2 weeks | Stop R4 if the join order depends on unprinted keys and no aligned-block replay exists |
| S3 | Implement block-edge Σ and per-block replay; registered boundary-shift study | 3 weeks | Pivot to single-block scope if not exact |
| S4 | Second-tool survey (BLAST+ vs MMseqs2): contract from source, enforcement, registered qualification | 4–5 weeks | Choose within 2 weeks; refuse with a documented mechanism if not qualifiable |
| S5 | Data at scale (two real releases, ≥ 1 G letters), baselines (iSeqSearch-style, Δ-only, coarse), registered benchmarks, break-even | 3–4 weeks (plus queue time) | — |
| S6 | Writing, artifact, replication package | 3–4 weeks | — |

**Total:** about 4–5 months for the ambitious outcome; about 2–2.5 months for the minimum outcome (S0, S1, S4, a
reduced S5, S6).

**Added novelty vs stronger validation.**
- *Added novelty:* R1 with the block layer, R2, R3, R4, and the cross-tool boundary.
- *Stronger validation only:* more workloads, more pilots, the planner (B), summaries (C), and further batching
  tests.
