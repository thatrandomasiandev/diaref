# Path forward: from Halo to a conference paper

Date: 2026-11-18; status update 2026-11-19 (§0). Planning document. It supersedes no registered result. §0 records what the gates decided; where §0 and §§1–9 disagree, §0 governs. §§1–9 are kept as written on 2026-11-18, with superseded points marked.

---

## 0. Status as of 2026-11-19

### 0.1 Gate outcomes

| Gate | Outcome | Evidence |
|---|---|---|
| S0 halo ablation | Both axes LOAD_BEARING; KILL false. Axis E: T_E d=6 (ν=5), W1 U-E d=5. Axis Q: T_Q d=44 (ν=9), refused with τ=2. | job 14370248 at `9650dfd` |
| S0 θ_nr distance | θ_nr vs θ_nr,25: 94,476 missing rows. θ_nr,25 vs θ_25: 11/11 rows on 2 of 1000 queries. θ_25 vs θ_def: 160/54 rows on 52 of 1000 queries. First-25 prefix test: 0 failures. | job 14370249 |
| S1 selection | K_Q1 = KILL (direct, relaxed-P, and k0: the second swipe can drop an admitted target). **Only `-k 0` partitions.** | `research/partition/S1_K.md` |
| S1 merge | K_Q2^merge = KILL; K_Q2^one-run = PASS. Shards only discover; each query group gets one single-block replay on U_G ∪ H_E(U_G); publish concatenates in query order. | `research/partition/S1_S4_REVIEW.md` |
| S2 sharding | Grid 36/36 EXACT (miss=spur=φ=τ=0). Dependency cuts: EXACT^dep 4/4. Halo-off: hit 8/11 of the predicted set M; nothing lost outside M. Unpinned: d=208,416 (104,208 value-changed, φ=853/1000). Naive merge: extras on T_E targeted = 6, 16, 37 = Σh. | `5a31816`; controls `24d7858` (jobs 14375515, 14375516) |
| S2 stock multi-block | θ_nr: d=0 at B ∈ {2,4,8}. θ_def: W1 d=12 at B=4, 8 (φ=1/1000); T_E d=2 (φ=1/300). | job 14375516 |
| S4 prior art | PASS | `b6b07a8` |

**D1 = thesis, restricted.** DIAMOND under θ_nr (`-k 0`, `--no-ranking`). BLAST+ 2.14.1 RESTRICTED (`-dbsize L`, `-max_target_seqs ≥ n`, alias `STATS_NSEQ`, `MIN_SEQ_LENGTH`). MMseqs2 18-8cc5c REFUSE (the database residue count cannot be pinned). §3's hope that `-k 25` partitions is dead.

### 0.2 The live question: is DIAMOND's coupling local?

Halo's guarantee assumes that a row depends on its records plus a bounded stream window (16 before, 32 after). The 2026-11-19 runs put that in doubt on both axes:

- **Reference side, job 14385119.** `P_win` (stock window embedded anywhere ⇒ stock line) has a counterexample: `WP_001026276.1`/`CH10_PROM4` is present in stock, in {e} alone, and in the halo shard. It is absent in its 49-record stock window embedded in 2049 records. It is also absent when only the 32 records after e are added (job 14381799). Pending: the window-placement check and replicates.
- **Query side, jobs 14385030 and 14385951.** ddmin reduced the query set to {q, J} with `J` = `WP_434006137.1`. Once ddmin removed every record between them, J was q's immediate successor, so its original distance of 849–910 records does not count. J before q keeps the line. J after q removes it, and so do a shuffled J, a J with its frequent seed mutated, and a random sequence of the same length. **So the loss depends on whether q has any successor, not on what the successor contains.** Adding the reference halo restores the lines.
- **Design error (corrected 2026-11-19).** The `P_win` test ran q alone, so it matched the reference window but not the query window. Halo's halo is two-axis and letter-based: records covering 16 letters before and 32 after, delimiters counted (`engineering/fast_update.py:75`). The CH10 counterexample therefore does not yet test Halo's premise. A two-axis test is next.
- **Earlier context results, job 14381799.** Adjacency matters in both directions: VHUA needs the 16 records before, NUOI2 the 32 after. CH10 and FIMZ lose their lines when one side of neighbors is added, and RPAA and XYLL3 when moved to the interior. Three S0 "dependency" pairs need no neighbors at all ({q} vs {e} prints the stock line, job 14379673).
- **Source so far.** Masking is per sequence; no opened line shows a neighbor's residues affecting a target. A list of run-level statistics (seed-frequency cutoffs, algorithm choice, pre-`-k` caps) is still owed.

**Update, jobs 14387477, 14387494 and 14387809.**
- **Two-axis premise held.** `P_win2` matched stock on all 255 contexts (510 runs, with replicates), with both windows matched. The CH10 line returns once q's window is matched too.
- **Neighbor content matters; end-of-set status and alignment do not.** In the boundary factorial, neighbor content survives as the explanation. First/last status and offset modulo 8, 16, 32 or 64 are rejected.
- **The radius gap.** Source reads extend past the end of a record:
  - the stage-1 fingerprint reads 20 letters past q;
  - `verify_hit` reads 31;
  - the ungapped reference window reads 67, which (16,32) does not cover.

  Halo's halo takes whole records, so this is a gap only where short neighbors leave fewer than 67 letters covered.
- **Radius sweep "(0,0) suffices": not a sufficiency result.** It used one context per cell, and the factorial shows that neighbor content matters for CH10_WOLTR, VHUA and ATP6_CERS5.
- **Targeted S2b.** The full rule is exact; both controls are UNEXERCISED.

**Radius settled (jobs 14393023, 14394751).** The source-derived radii are ρ_Q = (16,31), set by `verify_hit`, and ρ_E = (48,36), set by the ungapped window.
- **The gap.** 11,716 of 575,748 Swiss-Prot records (2.03%) fall in the gap at Halo's (16,32). The query "gaps" are the stream ends only, and no stream-end violations were found.
- **Gap test with random content: not exercised.** No line changed among 30 gap pairs. P_ρ held, but that is uninformative while the gap is unexercised.
- **Next:** adversarial (diagonal-matched and mismatched) content.

**Run-level statistic: rejected.** The source pass found no run-level quantity that explains all three effects (job 14385750 report). The current hypotheses are local:
- **two-axis window equality:** Halo's premise;
- **end-of-set status:** whether q or e is the first or last record of its set;
- **alignment:** absolute letter offset modulo a SIMD or padding width.

Every result so far fits a pattern in which the line survives when q and e are both last in their sets, or both not last, and is lost when exactly one is. VHUA does not fit this pattern. The pattern is a description, not a mechanism.

**What the empirical record still supports.** Halo-on execution was byte-exact in all 40 registered cells. That is a measurement, not a theorem.

| Outcome of the mechanism work | Consequence |
|---|---|
| A documented option makes the statistic constant, and `P_glob` holds under it | Add the pin to the contract, like `--dbsize`. A locality theorem holds, conditional on the source enumeration being complete. The non-local coupling is itself a citable finding about DIAMOND. |
| The statistic is found but cannot be pinned | DIAMOND becomes verify-and-refuse. BLAST+ carries the exact-by-construction claim if its halo-off control is clean. |
| No mechanism found | O6 stays fully open. The claim narrows to measured exactness with a tripwire. |

### 0.2b Round close-out, 2026-11-20 (`96fa7a4`, `HANDOFF_P2.md`)

- **BLAST+ (14396279, registered; T_E half only).** Without any halo, T_E is EXACT at k ∈ {2,4,8}, which supports the C0 prediction: under its pins, BLAST+ needs no halos. Grid, determinism and multivolume are EXACT. The unpinned control gives d = 165,271, and default `-max_target_seqs` gives d = 34,296. All 13 W1 tasks timed out at 1 h and must be resubmitted with more time. The heap prediction needs tasks 10 and 11 together.
- **Radius closed.** The adversarial test (14396179, registered) failed its inside arm: diagonal-matched or mismatched content written into the *adjacent* record changed no line, so the gap arm is uninformative. The beyond arm changed 0 lines in the 24 pairs whose beyond edit was on an edited side.
  - **Conclusion:** the (16,32) gap is real in source, but no output effect was observed under random or adversarial content.
  - **Adopt ρ_E = (48,36)** on the source argument. No further radius rounds.
- **Query-change S2b (14396463, registered).** Both full cells are EXACT (d = 0, byte-equal). The neighbor-clause control was EXERCISED (d = 1), so N_{Q1}(ΔQ) is shown necessary. The modify control gave d = 1 against a predicted ≥ 3: a failed prediction, though d > 0.
- **Reversed S2b.** Three verify attempts failed on path bugs (`db/`, argv, `m8/`). There is no measurement yet.
- **UniRef50 2026_03.** Extraction failed (14396152): the inner tar has no `*uniref50.fasta.gz` member. Next: list the inner tar, and measure 2026_04 alone (n, L, gap census, L*).

### 0.3 The value argument, revised

Stock multi-block under θ_nr is already exact on Swiss-Prot (d=0 at B ∈ {2,4,8}). One-chunk `--multiprocessing` (job 14380066) gave 12/12 cells with d=0, but with one reference chunk it never split the database. The chunked rerun, job 14384991, confirmed it with 3, 5 and 9 chunks. Under θ_nr all distances are 0. Under θ_def, `--multiprocessing` equals plain multi-block at the same `-b`; any difference from single-block comes from blocking, not from multiprocessing. **DIAMOND's distributed mode is an exact competitor under θ_nr on Swiss-Prot,** so "exact sharding" alone is not the contribution. The value must rest on:

1. **Incremental updates** (S2b) at scales one block cannot hold.
2. **Both input axes**, including a changing query set (the paper-3 primitive).
3. **A checked guarantee with refusal**, against DIAMOND's undocumented and denied block invariance.
4. **A second tool** (BLAST+) and a boundary map (MMseqs2 refuses).

Cut-dependence under the default command is about 0.1–0.3% of queries at Swiss-Prot scale; it becomes a headline only if it grows at UniRef50 scale.

### 0.4 S2b (incremental) design, corrected

- Never carry old row bytes: they were printed under L(E0). Stock carries no `--dbsize`; every discovery and replay pins `--dbsize` L(E1).
- Record identity is (accession, SHA-256 of sequence). A modified record belongs to both Δ⁻ and Δ⁺.
- Discovery runs on Δ⁺ ∪ H_E(Δ⁺) ∪ N_{E1}(Δ⁻): the neighbors of deletion sites change context too.
- Premise to cite: admission under `--min-score 40` does not read L.
- Changed queries, plus unchanged queries within the query window of a changed position, take full discovery against E1.
- Pilot: Swiss-Prot 2026_01 → 2026_03 (development). Runtime `dbb6286` failed on a missing `--tmpdir` (job 14384614). That is not `KILL_S2b`; it is being resubmitted from a new runtime commit.
- **Caveat:** if the coupling is non-local (§0.2), the halo-based discovery rule inherits the same doubt.

### 0.5 Data in hand

- **Swiss-Prot.** 2026_03: n=575,748, L=209,017,843. 2026_01: n=574,627.
- **UniRef50.** 2026_04 (04-Nov-2026): 41,243,524 clusters; gz 9,182,717,121 bytes, md5 `0dd988dc…`. 2026_03 (02-Sep-2026): 38,840,027 clusters, nested in `uniref2026_03.tar.gz`; extraction is job 14384883. n, L, |Δ| and L* are unmeasured.
- **Fresh measured workloads.** Commit `f64577f`: human, mouse and zebrafish RefSeq proteomes (n=287,956), seed 20261120, nested Q (10⁵), Q_1e4 and Q_1e3, with SHA-256 values committed. Not yet run.

### 0.6a D1.5 decided (2026-11-21)

D1.5 is decided:
- **Radius closed** (§0.2b): adopt ρ_Q = (16,31) and ρ_E = (48,36).
- **Locality:** the two-axis premise held on 255 contexts. The proof remains conditional on O1, O6, O8 and O9.
- **Command:** θ*_nr = θ_nr + `--algo 0` is qualified (Q0, job 14433386: d = 0 for `--algo 0` and for 8 or 24 threads).
- **UniRef50 2026_04 gap census:** |G_E| = 812,924 of 41,243,524 records (1.97%), close to Swiss-Prot's 2.03%. The cost of the wider halo is about 1.1% more records.

**S3 is no longer gated on D1.5.** It is gated only on the conditional approval in the 2026-11-21 coordinator prompt: L* measured at 2×10⁹, m_D fixed, an integer C_S3 ≤ 3,000 CPU-hours, every task ≤ 8 h, and R5 blocking 0. Q4 waits for a usable release pair. The list below is historical.

### 0.6 Next decision (D1.5) and order of work

1. Confirm or retract the `P_win` counterexample; get the source list of run-level statistics.
2. Pin test (`P_glob` under θ*_nr) and characterization of the record J. **D1.5** follows from the table in §0.2.
3. In parallel: BLAST+ shard pilot (job 14380067), chunked `--multiprocessing` (14384991), S2b resubmission, UniRef50 sizing.
4. Only after D1.5: the radius sweep (if locality holds), then the S3 measured campaign on the fresh workloads and the UniRef50 pair.

O1, O8 and the global-dependency part of O6 remain open; O6's is now the central question. EXACT on development data (W1, W2, T_E, T_Q, the Swiss-Prot pair) is not O1.

Read for this plan: TARE `tare/pipeline/paper/tare/main.tex` and `drafts/formal_core.tex`; the Halo manuscript (`paper/sections/*.tex`), `outline.md`, `paper/PROOF_OBLIGATIONS.md`, `paper/CLAIM_CHANGES.md`; `halo/contract.py`, `halo/update.py`; `carc/bench/RESULT.md`, `carc/perf/P3_RESULT.md`; `research/AUDIT_2026-11-18.md`, `research/THIRD_PAPER_DIRECTION.md`, `research/DESIGN.md` §6; the `depth-research` branch (`RECOMMENDATION.md`, `INDEPENDENT_REVIEW.md`, `SECOND_TOOL.md`); the `novelty-review` branch (`RECOMMENDATION.md`, `REVIEWER_CHALLENGE.md`); `HANDOFF_CLAUDE.md`.

---

## 1. Where the work stands

**TARE** (arXiv 2611.02182; cited in the third person) established pin-and-replay for entry-local tools. Results: HMMER and Infernal at 715,704 lines with no difference, a 3.47× median all-record speedup on Pfam 38.1→38.2, and refusals for DIAMOND and BLAST+. Its formal core lists three ways a row depends on more than its own pair: global size (C1, pinned), neighbors and order (C2, refused), and cross-record or nondeterministic effects (C3/C4, refused).

**Halo** moved DIAMOND from C2-refused to replayed under a contract. What it established:

- The 16/32 window reads across boundaries on **both** streams. Query-side coupling breaks TARE's record-subset invariance (I).
- Raw-window invalidation is wrong under per-record masking. The fix is the whole-record signature, `N_rec`.
- A fenced contract, θ_nr: `--no-ranking`, `-k 0`, one block, letters below 256 MiB, an algorithm check and an identifier check.
- 10/10 byte-identical updates at 1.224× and 1.238× on Swiss-Prot.

**Why the current manuscript is not a conference paper.** Three independent reviews (depth, novelty, audit) converge on these five points:

1. **Command.** The guarantee covers θ_nr with `-k 0`, not the command users run. The default `-k 25` and adaptive ranking are outside it.
2. **Scale.** The contract stops at one block and 256 MiB of letters. That excludes the databases where incremental search matters, such as UniRef and nr. Swiss-Prot sits about 28% under the ceiling.
3. **Size of the win.** The update is 1.22× faster. P3 and the schema-2 run show the 3× arithmetic does not close on this database. Zeroing replay still leaves 11.6 s, and zeroing all metadata still leaves about 8.6 s, against a 7.3 s target.
4. **Proof.** Proposition 1 is conditional on (L), and O1 is open. Lemma 1 also applies (L) across releases, outside its written quantifiers. The publisher checks neither.
5. **Mechanism not yet shown load-bearing under θ_nr.** No registered halo-off ablation exists under the supported configuration, and `N_rec`'s extra invalidations never changed an output.

**What should survive into any next paper:**

- the query-axis finding;
- the masking/whole-record signature;
- the contract-fence methodology (enforce what is checkable, refuse the rest, keep proof obligations visible);
- DIAMOND source mastery (cut rule, join order, ranking, batching, algorithm switch);
- the pre-registration culture.

**What the evidence says to stop:** the 3× family (metadata fusion, frontier-as-default, grouping), multi-block fillers as an implementation project, the pipeline "third paper" in its current form, and further exactness repeats on W1/W2.

## 2. The diagnosis behind the new thesis

Halo's two hardest objections, the narrow command and the narrow scale, have the same root. **Halo treats "subset replay equals stock" as a property of one update.** It is really a property of the binary and command under *partitioning*. Partitioning is not exotic. It is what every large run already does:

- **Reference partitioning.** DIAMOND blocks (`-b`), user-level database shards across nodes, and mpiBLAST-style segmentation.
- **Query partitioning.** Pipelines split query files into chunks.
- **Subset execution.** Release-incremental replay (TARE, Halo) and sampled audits (TARE's oracle).

The project has already found, from source, every mechanism that makes partitioned output differ from unpartitioned output:

| Mechanism | Effect under partitioning | Current handling |
|---|---|---|
| Global statistics (database letters; BLAST+ *n* and *N*) | E-values and keep-tests move | pin (TARE C1; `--dbsize`; `STATS_NSEQ`/`STATS_TOTLEN`) |
| Stream neighbors (16/32 window, both axes) | rows appear or disappear at shard and chunk edges | halo (Halo). *2026-11-19: locality of this coupling is in doubt; see §0.2.* |
| Rank pruning (DIAMOND ranking and `-k`; BLAST+ preliminary list and compo heaps; MMseqs2 prefilter top-300 with an adaptive, whole-database threshold) | which targets are extended depends on competitors | refused; restoration configs known (`SECOND_TOOL.md` table, row "Rank pruning") |
| Layout and blocking (cut rule, padding, algorithm switch at 256 MiB) | per-block state; algorithm changes | refuse more than one block or 256 MiB or more |
| Merge order (block join uses internal E-value and raw score) | sorting printed rows does not reproduce stock order | single block only (O5 discharged within contract). *2026-11-19: replaced by the one-run-per-query rule; see §0.1.* |

DIAMOND's own documentation says block size changes results, and PASTIS (SC'22) built a new aligner partly to get blocking-invariant output. **Large-scale aligner output today depends on how the run was cut.**

## 3. Recommended thesis

> **Exact partitioned execution of unmodified sequence aligners.** For a given binary and command, we determine whether partitioning its inputs preserves its output. Where it does, a single executor computes the unpartitioned output byte for byte from partitioned runs, using pins, two-axis halos, partition-commuting selection and an order-recoverable merge. That serves three uses: scale-out over database shards, query chunking, and release-incremental updates at scales the current contract refuses. Where partitioning does not preserve output, the executor refuses, names the mechanism, and reports the measured distance to the nearest command for which it does.

**Why this is the right center:**

- **It answers the scale objection by construction.** Incremental replay at UniRef scale becomes sharded replay of candidates, with every shard inside the single-block contract. The 256 MiB and one-block fences turn from scope limits into the unit of work.
- **It narrows the command objection.** *(Superseded 2026-11-19: S1 found K_Q1 = KILL, so only `-k 0` partitions; see §0.1.)* If `-k K` under `--no-ranking` is a pure final truncation by DIAMOND's total order (to verify, gate S1), top-K commutes with partitioning: each shard's top K contains the global top K's members from that shard. The supported command then differs from the default by `--no-ranking` alone, not by `-k 0` as well. That distance gets measured, not argued.
- **It turns most of the open proof into checks or a smaller hypothesis.** Partition exactness needs (L) only at partition edges, where halos already apply. The edge-row count per run is observable, and a cheap edge audit (halo vs. double halo on edge records only) can target exactly the rows at risk. That is still falsification, not proof, but it is aimed rather than random.
- **It is useful on its own.** Reproducible, hardware-independent output from the aligners people already run, at the scale they run them, does not depend on the 3× arithmetic.
- **It reuses nearly everything:** `halo/contract.py` fences, halo construction, `N_rec`, the qualified updater as oracle, TARE's pin and refusal machinery, and the BLAST+ and MMseqs2 source notes.

**Proposed contributions (at most three):**

1. **A partition contract**, with a sufficient condition for exactness that composes pins, two-axis halos, partition-commuting selection, and an order-recoverable merge. It separates conditions the executor checks per run from hypotheses about the tool.
2. **An executor** for unmodified aligners: shard-invariant search plus release-incremental updates at multi-shard scale.
3. **A measured boundary map** across DIAMOND, BLAST+ and MMseqs2, with HMMER as a control. For each default command it gives the mechanism that breaks partitioning, the nearest partition-safe command, and the measured output distance and cost of that change.

**Strongest simple alternatives, which the evaluation must beat or honestly tie:**

- one huge-`-b` single-block run on a big-memory node, where the hardware allows it;
- DIAMOND's stock multi-block run, which is fast but cut-dependent;
- for updates, a full rerun;
- for updates, the current single-block Halo when the database fits.

The upstream-fix objection must be answered head-on. Stopping the window at separators would remove the halos, but not the pins, the merge order, or the selection rules.

**Not claimed:** exactness of adaptive ranking or default BLAST+/MMseqs2 pruning (those refuse); universal (L); a 3× target; novelty for halos, pins or top-K view maintenance as ideas. Ghost cells, mpiBLAST and Yi et al. 2003 own those. The novelty claimed is the contract and executor for unmodified, cut-dependent aligners, plus the measured boundary.

## 4. Gates before any schedule

Each gate has a kill. Gates S0–S3 run in parallel where ownership allows. All execution goes through Slurm on CARC.

### S0. Close Halo's open validation (about 1 week; needed under every outcome)

- **Halo ablation under θ_nr**, registered before running. Bodies: stock, the qualified updater, reference-halo-off, query-halo-off, and both off. Use one natural cross-release workload, plus a labelled targeted workload that places seeds at edges. An unexercised natural arm is INCONCLUSIVE, not a pass.
  - **Kill:** if both-off equals stock on the *targeted* arm, halos are not load-bearing under θ_nr. Thesis §3 then loses its neighbor leg and drops to the fallback in §6.
- **θ_nr distance**, reported as numbers: rows that differ between θ_nr and the default command (`-k 25`, ranking on), and between θ_nr `-k 0` and θ_nr `-k 25`.
- **Housekeeping:**
  - commit the schema-2 result on `meta-v2`, as the handoff says;
  - fix the audit's findings 1–4 in a new maintained revision: the full-input fence, stale generations, the explicit θ_nr default, and semantic pins.

### S1. Selection and merge source pass (about 1 week; source only)

- Under θ_nr, is `-k K` a pure truncation of the per-query list by the total order (E-value, score, target position)? Or does `K` reach any earlier stage? The DIAMOND wiki says `-k` "also affects the algorithm"; find where.
- Can a partitioned run recover the stock merge order from printed fields plus a side run that prints DIAMOND's `score` column? Is the order by raw score with position tie-break equivalent to stock's internal-E-value order for a fixed query and pinned `--dbsize`?
- Do any per-block structures besides the window couple targets under θ_nr: seed-frequency masking off, SIMD batching (finite tests only), per-block thresholds?
- **Kill:** `-k K` reaches pruning under `--no-ranking`. Then only `-k 0` partitions, the command objection stands, and contribution 3 must say so. **Hard kill:** merge order is not recoverable without modifying the binary. Exact multi-shard output is then impossible to assemble, and the thesis stops at single-shard incremental (fallback §6).

### S2. Exact sharding pilot (about 2 weeks; CARC; registered)

- *(Superseded 2026-11-19: "run shards, then merge" was replaced by discovery on shards plus one single-block replay per query group; see §0.1.)*
- Split Swiss-Prot 2026_03 into 2, 4 and 8 shards. Run each shard with two-axis halos and `--dbsize` pinned to the whole release, then merge. Compare with the single-block θ_nr stock in ordered bytes, at `-k 0` and, if S1 passes, at `-k 25`.
- Controls:
  - halo-off shards (must differ on a targeted edge workload);
  - an unpinned shard (must differ);
  - stock multi-block `-b` small enough to force several blocks, to measure how cut-dependent stock really is (rows that differ from single-block).
- **Kill:** any ordered-byte difference with halos and pins that S1's mechanisms do not explain. Stop and root-cause before anything is built.

### S3. Scale and value check (about 1 week; CARC; descriptive)

- Pick the target scale: UniRef50 or the largest release pair CARC can hold. Three steps:
  1. Measure the largest single-block ground truth CARC can compute (memory per `-b`). Exactness is verified there and argued by composition above it.
  2. Qualify `--algo 0` (pinned double-indexed) on shards at or above 256 MiB, or keep shards below it.
  3. Measure the real churn and the size of `Δ⁺_rec` on one UniRef release pair.
- Value test:
  - sharded θ_nr vs. stock multi-block wall time at equal resources;
  - candidate-only sharded replay vs. a full sharded rerun, on that release pair, for a query set of at least 10⁵ proteins.
- **Kill for the speed claim, not the thesis:** sharded exact execution costs more than about 1.5× stock multi-block, *and* incremental replay at that scale is not clearly cheaper than a full rerun. Then the paper is a reproducibility result with honest costs, and the venue changes (§7).

### S4. Prior-art check (in parallel with S1–S3; primary sources only)

PASTIS (SC'22), mpiBLAST, DIAMOND's own distributed mode (`--multiprocessing`) and its documented equivalence, ScalaBLAST, and any "deterministic/blocking-invariant DIAMOND" work. Also Yi et al. 2003 for top-K under partitioning, and ghost-cell literature for halos.

**Kill:** a prior system already gives byte-identical, partition-invariant output for an unmodified DIAMOND. Then contribution 2 shrinks to the incremental use, and the thesis is reassessed.

## 5. If the gates pass: the paper

- **Working title:** *Cut-Invariant: Exact Partitioned and Incremental Search with Unmodified Aligners.* The system name must differ from TARE and Halo.
- **Questions:**
  - Q1: Is partitioned output byte-identical to unpartitioned, across shard counts, chunkings and tools?
  - Q2: How cut-dependent is stock today (blocks, shards, chunks, order)?
  - Q3: What does exactness cost against stock multi-block?
  - Q4: What does release-incremental replay save at multi-shard scale, and does the cost model predict it?
  - Q5: Does the executor refuse every partition-unsafe command, and how far is each default from its nearest safe command?
- **Evaluation spine:**
  - DIAMOND at Swiss-Prot (ground truth everywhere) and at the S3 scale (ground truth where computable, composition above it);
  - one UniRef release pair for updates;
  - BLAST+ for pins via `STATS_NSEQ`/`STATS_TOTLEN` and for refusal or restriction of default pruning;
  - MMseqs2 for refusal of the default prefilter, with the restricted mode's measured cost;
  - HMMER as a control whose partitioning needs only `-Z`.
- **Development data:** W1/W2 and the existing Swiss-Prot pair stay development. Measured runs use fresh query draws and a release pair not used in development.
- **What carries over from Halo:** the query axis, the masking signature and the θ_nr fence become the partition contract's neighbor and representation conditions. Halo's update becomes the k = 1-shard case and is the oracle for the new executor.

## 6. Fallbacks, decided by the gates, not by effort spent

- **F1. S0 shows halos are load-bearing, but S1 or S2 kills sharding.** Write the honest single-block note:
  - the query axis;
  - the masking repair, with an output-level counterexample if one can be built;
  - the θ_nr fence;
  - halo on/off;
  - 1.22×;
  - the boundary-check-flag comparison.

  Venue: a methods journal or workshop, as the novelty review advised. Consider folding these findings into TARE's revision instead. TARE refused DIAMOND, and a contract under which DIAMOND replays strengthens TARE directly. Decide this against TARE's submission status.
- **F2. S0 shows halos are not load-bearing under θ_nr.** Stop the DIAMOND paper. The reusable result is the boundary map: which defaults are partition-unsafe and why. That is a short empirical paper or a section of a later one.
- **F3. Gates pass but S3's value test fails.** Keep the paper and change its claim: exactness and reproducibility at scale with measured cost, not speed. The venue shifts toward reproducibility and HPC practice.

## 7. Venue, decided after S3

- The EuroSys 2028 spring deadline is an extrapolation (about mid-May 2027). No call for papers was found. If the thesis lands as a systems result with scale-out numbers, that is the target.
- SC'27 fits a scale-out and reproducibility framing. Its deadline is unverified (historically early April).
- PVLDB's monthly cycle fits if the framing becomes incremental maintenance of black-box query results.
- Do not plan on an ATC 2027 date until an official call appears.
- Before writing, check how TARE's own submission (the source builds an anonymized "PARE" for OSDI) interacts with this paper. Cite it in the third person, keep claims disjoint, and give the new system a distinct name.

## 8. Calendar, keyed to gates

- **Weeks 0–3:** S0, S1, S2, S4 in parallel; S3 after S1. **Decision D1** at the end of week 3: thesis, F1, F2 or F3.
- **If thesis, weeks 4–10:**
  - executor in the maintained tree, frozen sources untouched;
  - a model section with the partition-contract proposition, proving (L) only at edges;
  - per-tool contracts;
  - registered qualification.
  - **Decision D2** at week 10: exact on at least two shard counts and two tools (one may be a refusal), with the update path qualified at multi-shard scale.
- **Weeks 10–16:** measured campaign at S3 scale.
- **Weeks 12–22:** writing in parallel.
- **Weeks 22–25:** anonymization, artifact, internal review.

## 9. Immediate next actions

*(Superseded 2026-11-19: S0, S1, S2 and S4 are done. The current order of work is §0.6.)*

The executing agents' prompts will be written in this order, each in the established style:

1. **S0 prompt:** the registered halo ablation under θ_nr, the θ_nr distance arms, and the schema-2 result commit.
2. **S1 prompt:** the source pass on `-k` under `--no-ranking`, merge-order recoverability, and per-block couplings, with file-and-line evidence and no execution.
3. **S2 prompt:** the registered sharding pilot. It is written only after S1 reports, because S1 decides whether `-k 25` is an arm.
4. **S4 prompt:** the prior-art check, run in parallel with S1.

Audit fixes 1–4 go into the S0 prompt as a separate, separately committed maintained revision.
