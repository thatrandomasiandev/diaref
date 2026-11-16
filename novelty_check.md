# Novelty check: TARE follow-up (Google Scholar, 2026-11-16)

Scope: the four follow-up directions from the TARE paper (arXiv 2611.02182), with emphasis on
the recommended one (order/neighbor-aware exact replay for DIAMOND + pinned-probe BLAST+).
Method: ~15 Google Scholar queries plus "Cited by" sweeps of iBLAST (12 citers), iSeqSearch (1),
GeStore (9), and INCR (4). Judgments are from titles/snippets/abstracts only; nothing below was
read in full text yet.

## Verdict at a glance

| Direction | Closest prior work found | Novelty risk |
|---|---|---|
| 1. Order/neighbor-aware exact replay (DIAMOND, BLAST+) across releases | iBLAST, iSeqSearch (approximate, append-only, E-value rescaling); mpiBLAST-style segmentation (exact E-values over partitions of *one* release) | **Low** — nothing found making order-coupled (C2) tools exactly replayable across releases |
| 2. Breadth / general framework over opaque tools | Caruca (spec mining for opaque commands), KumQuat (combiner synthesis), INCR, SaSh, Semisolates/Try, GeStore | **Medium** — the Vasilakis group (Brown) is very active on opaque-command analysis; contract inference must be clearly distinguished from Caruca |
| 3. Cheaper / stronger check (audit below κ, incremental certificate) | Nothing specific surfaced; generic runtime-assurance and sampling-verification work only | **Low–unknown** — search was thin; needs a targeted PL/verification sweep before claiming |
| 4. Catalog-scale continuous re-annotation | MMseqs2 `clusterupdate`, Uniclust incremental clustering, GeStore FGCS 2017 | **Low** for exact search re-annotation; clustering-update work is adjacent, not overlapping |

## Direction 1 detail (recommended)

**No one appears to have done it.** Every incremental-search system found is either
approximate or single-release:

- **iBLAST** (Dash et al., PLoS ONE 2021; bioRxiv 2018) — incremental BLAST of *new* sequences via
  E-value correction. Append-only, rescaled numbers. Its 12 citers are almost entirely biology
  application papers that just use BLAST; only iSeqSearch and TARE are methodological follow-ups.
- **iSeqSearch** (Yoo et al., PeerJ 2025) — iBLAST/iMMseqs2/iDiamond. Cited by 1 (TARE). TARE
  already showed 1.3% byte-identical rows and 133 stale hits.
- **Parallel/segmented BLAST** (mpiBLAST; ScalaBLAST, IEEE TPDS 2006; Lin et al. 2005 "Efficient
  data access for parallel BLAST"; Cheng et al., BMC Bioinf 2022 on partitioning) — exact E-values
  across database segments of one release. This is the "pin" lineage, not cross-release reuse,
  and none address order/neighbor coupling.
- **DIAMOND papers** (Buchfink et al., Nat Methods 2021; DeepClust 2023/2026) — discuss chunking
  of targets, but no Scholar hit documents the cross-entry seed-window effect TARE found.
- **Order sensitivity in bioinformatics** — Lesack & Wasmuth (PeerJ 2024) show FASTQ/alignment
  *read* order changes SV calls; Baykal et al. (Genome Biol 2024) survey genomic reproducibility.
  Good framing citations ("order dependence is a known reproducibility hazard"), but about input
  order, not reference-database order or neighbor bytes.

**Claim you can likely make:** first exact (byte-identical) cross-release replay for a tool whose
output depends on reference-entry neighbors/order, by preserving neighborhood in the replay subset,
with the existing check-or-refuse. Caveat: verify against DIAMOND's own docs/issue tracker (not
indexed by Scholar) for any known block-size/order-dependence notes before claiming discovery.

## Direction 2 detail — the competitive neighborhood

- **Caruca** (Lamprou et al., arXiv 2510.14279, 2025) — automatic specification mining for opaque
  commands. Overlaps TARE's contract inference in spirit. Must position as *reference-argument
  decomposition with numeric normalizer fitting*, which Caruca does not claim (per abstract).
- **Controlling Opaque-Component Effects with Semisolates and Try** (Lamprou et al., OSDI 2026) —
  **not cited in TARE**; new, same group.
- **Ahead-of-Time Analysis of Shell Program Effects / SaSh** (Lazarek et al., 2026) — opaque binaries
  via concise specs. **Not cited in TARE.**
- **KumQuat** (Shen, Rinard, Vasilakis, PPoPP 2022 / arXiv 2012.15443) and **PaSh** / PaSh-JIT —
  split input *streams* of unmodified commands; TARE already notes they don't split a size-coupled
  database argument. Still the closest "black-box decomposition" precedent.
- **INCR** (Xie et al., OSDI 2026) — citers: Koala benchmarks (ATC 2025), Semisolates (OSDI 2026),
  TARE, a regular-type system report. No one else targets reference releases.

Risk: a broad "general framework for opaque tools" paper competes directly with this group.
Narrower, domain-grounded claims (direction 1 or 4) are safer.

## Direction 4 detail

- **GeStore** (Pedersen et al., Euro-Par 2013) plus its journal extension **"Large-scale biological
  meta-database management"** (Pedersen & Bongo, FGCS 2017) — explicitly about rerunning analyses
  with updated meta-databases. **TARE cites only the 2013 workshop paper; the 2017 FGCS paper
  should be cited and compared.** Also Meta-pipe (Robertsen et al. 2016) uses GeStore for periodic
  updates.
- **MMseqs2 `clusterupdate`** / **Uniclust** (Mirdita et al., NAR 2017) — incremental *clustering*
  each UniProt release. Adjacent; not exact search re-annotation.
- No paper found quantifying exact incremental re-annotation over a large catalog (RefSeq/MAG scale).

## Citation gaps to fix (also useful for TARE v2)

1. Pedersen & Bongo, "Large-scale biological meta-database management," FGCS 2017.
2. Lamprou et al., "Controlling Opaque-Component Effects with Semisolates and Try," OSDI 2026.
3. Lazarek et al., "Ahead-of-Time Analysis of Shell Program Effects," 2026.
4. Chen, Ho, Liu, Xie, "An innovative approach for testing bioinformatics programs using
   metamorphic testing," BMC Bioinformatics 2009 — directly relevant to the probe design.
5. ScalaBLAST (Oehmen & Nieplocha, IEEE TPDS 2006) and/or Lin et al. 2005 — E-value consistency
   under database segmentation, alongside mpiBLAST.
6. Lesack & Wasmuth, PeerJ 2024 — order dependence as a reproducibility hazard.
7. MMseqs2 `clusterupdate` / Uniclust 2017 — release-incremental clustering.

## Scholar Labs pass (2026-11-16)

Five natural-language questions in Google Scholar Labs (AI-summarized results; summaries can be
wrong, so verify against the papers). This pass **changes two judgments**.

### Q1 — exact incremental search across releases incl. order/neighbor dependence
Only 3 results: TARE, iBLAST, iSeqSearch. **Correction:** Labs summarizes iBLAST as claiming
results *identical* to NCBI BLAST on the full updated database. So "first byte-identical
incremental BLAST" is **not** a safe claim. Scope the claim to: (a) releases with *edits and
deletions*, not just appends; (b) *byte-level* identity verified against stock; (c) tools with
order/neighbor coupling (DIAMOND). TARE v1 should also reconcile this with its own iSeqSearch
measurement (iSeqSearch reports Pearson ≈1.0 concordance, a far weaker notion).

### Q5 — do aligners give different hits by database order / block size / split? **(most important)**
The *phenomenon* is documented; the *mechanism* TARE found does not appear to be:
- **Selvitopi et al., "Extreme-scale many-against-many protein similarity search" (PASTIS, SC 2022)**
  — notes DIAMOND's own documentation says results are not identical across block sizes; PASTIS
  is designed to give identical results regardless of parallelism/blocking. **Must cite;** closest
  prior on "make the search invariant to how the database is split."
- **Shah, Nute, Warnow, Pop, "Misunderstood parameter of NCBI BLAST…" (Bioinformatics 2019)** —
  `-max_target_seqs` output depends on database sequence order.
- **Madden, Busby, Ye, reply (Bioinformatics 2019)** — database order is BLAST's tie-breaker for
  equal hits, and composition-based statistics are applied only to a limited set of subjects.
  **This is a cross-entry coupling in BLAST+ that a pinned replay could hit** — directly relevant to
  moving BLAST+ from refuse to replay. Must cite and test against.
- **Morgulis et al., "Database indexing for production MegaBLAST searches" (Bioinformatics 2008)**
  — explicitly prevents seeds from crossing sequence/chunk boundaries. A nice contrast to
  DIAMOND's 16/32-byte window, which does read across.
- Buchfink et al. 2021 describes the leftmost-seed filter and target ordering, but (per summary)
  not cross-boundary reads.

**Revised claim for direction 1:** "DIAMOND's order/block sensitivity is documented; we identify a
specific mechanism (fingerprint window crossing entry boundaries), and make replay exact by
preserving neighborhoods." Novelty is in the mechanism + the exact-replay construction, not in
observing order dependence.

### Q2 — automatic decomposition of black-box programs over a reference argument
Nothing close (Spark performance modeling, gg, symbolic regression, black-box additive structure).
Labs did not surface Caruca/KumQuat here; the Scholar keyword pass did. Direction 2 risk unchanged.

### Q3 — sampled re-execution audit with probabilistic bound + fallback **(risk raised)**
- **Mukhopadhyay & Nalla, "Reusing Assurance Evidence in AI Pipelines: Validity Conditions, a
  Fail-Closed Release Gate, and a Replay of 714 Public Data Version Control Pipelines"
  (arXiv 2610.27672, Oct 2026, 2 citations)** — "sampled shadow re-execution" to detect stale reuse
  plus a fail-closed gate that falls back to rerunning everything. **Very close in spirit to TARE's
  check-or-refuse + audit,** in ML/DVC pipelines. Posted one month before TARE; TARE does not cite
  it. **Read in full and cite** in both TARE v2 and any follow-up.
- Lockstep (sampled post-commitment replay for bit-exact inference), Tera (FSE 2021, fallback to
  full test), SPRT/USAC (sequential testing — a possible tool for a cheaper adaptive audit).
- Direction 3 novelty risk: **medium**, not low. A follow-up on the audit must engage with
  sequential testing and the DVC paper.

### Q4 — how annotation resources handle new Pfam releases
No incremental-exact approach found; strong motivation citations:
- **RefSeq/PGAP (Li et al., NAR 2021)** — rolling re-annotation of the 750 oldest assemblies daily;
  median annotation age 4.5 months. (TARE already cites this.)
- **Haft et al., NAR 2018 and NAR 2024** — full re-annotation with PGAP when major changes land.
- **UniRule (MacDougall et al., Bioinformatics 2020)** — all unreviewed predictions recomputed each
  UniProtKB release; checks for revised/withdrawn InterPro signatures.
- **InterPro 2025 (Blum et al., NAR 2025)** — weekly InterProScan on new UniParc sequences.
- **eggNOG-mapper v2** — transfers Pfam annotations from orthologs instead of recomputing
  (approximate shortcut; already cited by TARE).
Direction 4 risk: **low**; these quantify the "annual recompute" pain without solving it exactly.

### Updated verdict

| Direction | Keyword pass | After Scholar Labs |
|---|---|---|
| 1. Order-aware exact replay | Low | **Low, with narrowed claim** (mechanism + exact construction; cite PASTIS, Shah 2019, Madden 2019) |
| 2. General framework | Medium | Medium |
| 3. Audit / assurance | Low–unknown | **Medium** (DVC fail-closed gate paper, Oct 2026) |
| 4. Catalog-scale re-annotation | Low | Low |

## Full-text verification (2026-11-16)

Six papers read from source text (arXiv full text, Europe PMC XML, publisher/PMC pages).
Where this section disagrees with the Scholar Labs summaries above, **this section wins.**

### iBLAST (Dash et al., PLoS ONE 2021; PMC8062096)
- Verified claim: "iBLAST delivers the same results as NCBI BLAST with a **100% e-value match and
  100% hit match**," at (1+δ)/δ speedup where δ = database growth fraction.
- Equality is at the **hit + E-value** level, not byte-level output. The text never mentions
  deletions or removals; the model is append-only growth.
- It also says mpiBLAST/NOBLAST give exact E-values only "when knowledge about the entire database
  is available a priori" and "are not useful when the database keeps changing." Useful
  quote for motivating the pin across releases.
- **Safe claim for us:** byte-identical replay across releases with *edits, deletions, and
  re-thresholding*, verified against stock output. Not "first exact incremental BLAST."

### Madden, Busby, Ye reply (Bioinformatics 2019; PMC6662297)
- Database order is "used as the tie-breaker" for equal score/E-value hits (by design, not a bug).
- The `max_target_seqs` misbehavior came from "an overly aggressive optimization, introduced in 2012
  for BLASTN and MegaBLAST," fixed in **BLAST+ 2.8.1** (Dec 2018), plus a new warning for N < 5.
- **Composition-based statistics:** the final CBS step "can change the expect value for a subject
  sequence with an anomalous composition." It is "time-consuming and **only applied to a limited
  number of sequences**," and BLAST "increases the internal expect value cutoff" to compensate. The
  letter does **not** say how that set is chosen.
- **Implication for BLAST+ replay:** if which subjects get final CBS depends on their rank among
  *all* candidates, then shrinking the database to a candidate subset can change which subjects get
  CBS. That would change E-values even with `-dbsize` pinned. It's a candidate C1/C2-style
  coupling that TARE's v1 pinned pilot may not have exercised. **Must test before claiming
  BLAST+:** run with `-comp_based_stats 0` versus the default (2) and compare replay exactness.
  Check the BLAST+ source for how many subjects are re-scored (likely tied to `hitlist_size`).
- Our BLAST+ version (2.14.1) is after the 2.8.1 fix, so the 2012 bug is moot. Tie-breaking by order
  is not: replay must keep the relative order of equal-score subjects (TARE's merge (O)).

### Shah, Nute, Warnow, Pop (Bioinformatics 2019; DOI 10.1093/bioinformatics/bty833)
- Letter, with no systematic experiment or counts. Claims: BLAST returns "the first N hits that exceed
  the specified E-value threshold"; "the output produced depends on the order in which the sequences
  occur in the database"; and "different results will be returned by BLAST when using different
  versions of the database."
- Its third claim is direct motivation for us: a new database release changes `max_target_seqs`
  output even when the best hit doesn't change.
- **Implication:** any BLAST+ replay with `-max_target_seqs` is coupled across entries (C2/C3). It
  should be **refused**, or the contract should forbid that flag. That's a clean, citable refusal
  boundary for the follow-up.

### PASTIS (Selvitopi et al., SC 2022; arXiv 2303.01845)
- Single relevant passage: existing tools "do not have a global view of these replicas/chunks,"
  with parameters set per replica, so sensitivity changes with parallelism. DIAMOND's
  documentation is quoted: "this [block size] parameter affects the algorithm and results will not
  be completely identical for different values of the block size." PASTIS "give[s] identical
  results irrespective of the amount of parallelism utilized and the blocking size chosen."
- PASTIS gets that invariance **by designing a new search algorithm** (sparse-matrix, GPU) for one
  all-vs-all run. It does not wrap an unmodified binary or reuse anything across releases. It never
  mentions a seed window crossing entry boundaries.
- **Implication:** cite it as the documented-phenomenon reference (DIAMOND's split sensitivity),
  and contrast it: we make the *unmodified* DIAMOND exact across *releases*.

### MegaBLAST indexing (Morgulis et al., Bioinformatics 2008; PMC2696921)
- Verified: "Special prefixes are used in the offset lists by the seed search algorithm **to ensure
  that reported seeds never cross the boundary of a seed-eligible interval**." Sequences are
  concatenated and padded to byte boundaries, and the index "stores the true lengths … so the seed
  search algorithm will not treat the padding … as part of a nucleotide encoding." Long sequences
  become overlapping chunks (default 5 Mb, 100 bp overlap).
- **Implication:** a clean design contrast. BLAST's indexed seed search explicitly guards entry
  boundaries; DIAMOND 2.2.5's fingerprint window (16 B before, 32 B after) does not. That supports
  calling the DIAMOND behavior a *boundary leak* rather than intended semantics.

### Mukhopadhyay & Nalla, "Reusing Assurance Evidence in AI Pipelines" (arXiv 2610.27672, Oct 2026)
- Domain: governance controls and stage reuse in **DVC ML pipelines** (38,083 commits, 714 repos).
  Unit of reuse is a pipeline *stage* keyed by declared dependencies. That's a build-system-style
  cache, not entry-level replay of a coupled binary.
- **Proposition 1 (Decision equivalence):** incremental equals exhaustive *if* declarations are
  sound, inputs are versioned by digest, and decisions are deterministic. Same structure as TARE's
  Prop. 1 (conditional exactness under stated assumptions), at stage granularity.
- **Shadow re-execution:** re-run a fraction ρ of reused stages; an unsound declaration exercised in
  n releases escapes with probability (1−ρ)^n. Same form as TARE's (1−κ)^s audit bound.
- **Their result undercuts sampling as a defense:** at 10% shadow rate, patching exposed deps cut
  stale reuse only 22% (12% conservative). They conclude: "Shadow runs are best used to detect that
  declarations are unsound, not to compensate for it." Fail-closed full rerun avoided only 45.3% of
  executions. Static import-closure declarations did best (stale reuse 3.3% → 0.4%).
- **Overlap with TARE:** conceptual (exactness under assumptions, sampled re-execution bound,
  fail-closed fallback). **No overlap** with release-diff selection, pinning, pads, or coupled
  scientific binaries.
- **Implication:** cite in TARE v2 and the follow-up as concurrent, independent evidence for the
  same pattern in a different domain. Their finding that sampling detects but doesn't compensate
  matches TARE's stance (refuse on any audit difference). For **direction 3**, novelty must come
  from something they lack: entry-level pads aimed at a coupling mechanism, adaptive/sequential
  audits, or bounds below κ. "Sampled re-execution with a (1−ρ)^n bound" is now prior art.

### Bottom line after full-text reading

| Direction | Risk | What changed |
|---|---|---|
| 1. Order-aware exact replay | **Low** | Confirmed. iBLAST is hit/E-value equality, growth-only; PASTIS is a new algorithm for one run; MegaBLAST guards boundaries. Nobody makes unmodified DIAMOND exact across releases. **New risk:** BLAST+ CBS on a limited subject set and `max_target_seqs` order dependence. Test before claiming BLAST+. |
| 2. General framework | Medium | Unchanged (Caruca, Semisolates, SaSh still to read). |
| 3. Audit / assurance | **Medium** | The (1−ρ)^n sampled-shadow bound and fail-closed gate are concurrent prior art (Oct 2026). |
| 4. Catalog-scale | Low | Unchanged. |

**Concrete additions to the follow-up's experiment plan:**
1. BLAST+: replay exactness with `-comp_based_stats 0` versus default, and with/without
   `-max_target_seqs`; expect refusal when `-max_target_seqs` is set.
2. DIAMOND: replay across several `--block-size` values (PASTIS quotes DIAMOND's documentation
   saying block size changes results). The replay subset must hold block partitioning fixed, or the
   contract must pin it.

## Gaps in this check

- Scholar snippets only; the top ~6 hits (Caruca, Semisolates, SaSh, GeStore FGCS, iSeqSearch,
  Chen 2009) should be read in full before submission.
- Direction 3 needs a dedicated sweep (PL/verification venues: translation validation,
  probabilistic program checking, result checkers à la Blum–Kannan).
- Not covered: arXiv/bioRxiv preprints from the last ~2 months that Scholar may not have indexed;
  DIAMOND GitHub issues; NCBI/JGI technical reports.
