# Outline: exact replay for neighbor-coupled search tools

Status: direction 1 locked (2026-11-16). Venue class: systems.
Follow-up to Terranova & Zhang, arXiv 2611.02182 (TARE).

## Venue plan (checked 2026-11-16)
- **Primary: EuroSys 2028, spring cycle.** Expected mid-May 2027, based on EuroSys 2027's May 14
  deadline; confirm when the 2028 call for papers is posted. EuroSys 2027's fall deadline
  (Sep 24, 2026) has passed.
- **Alternative: ACM SIGOPS ATC 2027.** USENIX ended ATC after 2025, and SIGOPS took it over;
  ATC 2026 had a June deadline. No 2027 call for papers found yet. Third-party trackers list
  "Jan 22, 2027," but that looks like a stale USENIX-era entry (usenix.org/atc27 returns 404).
  Don't plan around it unless an official page appears.
- **EuroSys rules that bind us** (from the 2027 call for papers):
  - 12 pages of technical content plus unlimited references; two columns, 10pt; SIGPLAN template
    → `acmart` `sigplan` format.
  - Double-blind. Cite TARE in the **third person**. No identifying code links (no GitHub URL for
    TARE or this work in the submission).
  - **An arXiv version is allowed, but the submitted paper needs a substantially different title and
    system name** from any arXiv post. "TARE" is already the arXiv paper's system name. Call
    this work by its own name (working name: **Halo**) and describe it as built on TARE, cited in
    the third person.
  - Possible revise-and-resubmit to the next cycle. A rejected revision can't go to the following
    cycle.
  - Optional artifact evaluation (Available / Functional / Reproduced). Plan for all three; v1
    already ships a versioned artifact.

## Timeline sketch (assuming a mid-May 2027 deadline, about 26 weeks)
- Weeks 1–3 (to early Dec): five de-risking pilots (bottom of this file). Go/no-go on BLAST+ scope.
- Weeks 4–9 (Dec–mid Jan): implement Halo in the TARE codebase: halo builder, Δ⁺, radius probe,
  R7, option gate. Pilot on separate data.
- Weeks 10–11: freeze pre-registered protocols in git.
- Weeks 12–17 (Feb–Mar): measured campaign on the EPYC cluster.
- Weeks 14–22: write in parallel (sections 2–5 early, 6 as results land).
- Weeks 23–26: internal review, anonymization pass, artifact packaging.

## Working titles
- *Halo Replay: Exact Re-annotation for Search Tools That Read Their Neighbors*
- *Beyond the Pin: Exact Cross-Release Replay Under Bounded Neighbor Coupling*
- *When the Database Order Matters: Exact Incremental Search for DIAMOND*

## One-sentence thesis
TARE refused DIAMOND because DIAMOND's output for one database entry depends on bytes of the
entry beside it in the file. We show that this coupling is *bounded*: it only reaches a fixed
number of bytes. If the replay subset carries a **halo** of the original neighbors, the unmodified
binary prints exactly what a full run prints. The halo radius can be inferred and tested
at runtime, and the tool refuses when the coupling is unbounded.

## ⚠ Finding from TARE v1's own data (2026-11-16): the boundary-check flag
v1's option sweep (`tare/pipeline/results/diamond_order/g2_options.json`, PILOT) tested 35
DIAMOND options. **`--hamming-dist-boundary-check` makes subset replay match the full database.**
It does so by changing the output: it drops 40 of 31,377 default rows, including the 6 that subset
replay lost. No option kept the *default* output and also made subset replay exact. So:
- **A flag-based alternative exists, and reviewers will raise it.** Plain TARE plus
  `--hamming-dist-boundary-check` in the contract is exact replay of a *different* output.
- **Halo's claim is narrower and has to be argued:** exact replay of the **default** (stock,
  as-published) output. Motivation: pipelines and provenance records pin the default command,
  and switching flags changes results (40 rows here) and forces a full re-annotation anyway.
  Pilot arm BC quantifies this.
- The evaluation must include "TARE + boundary-check flag" as a baseline: its speed, and its
  divergence from default output.
- v1 used `-k 0` in all DIAMOND runs, so the top-N concern doesn't apply to v1's configuration.
  Keep `-k 25` as a refusal case only.
- v1 also drafted an upstream issue (`results/diamond_order/upstream_issue_draft.md`, not
  posted). If DIAMOND fixes the window upstream, halo still matters for pinned versions
  (2.2.5 and earlier), but the paper must say so.

## ⚠ Pilot results so far (2026-11-16)
- **Pilot 1 PASS:** reference halo makes single-release subset replay byte-identical
  (`pilots/pilot1_halo/RESULT.md`).
- **Pilot 4 KILL, cause found:** cross-release replay lost 2 of 105,900 rows. The cause is **query-side**
  neighbor coupling: DIAMOND's output for a query depends on its file-order neighbors *in the
  query file*. Dropping queries without candidates removed those neighbors. A post-hoc query halo
  made it byte-identical (`pilots/pilot4_cross_release/RESULT.md`).
- **Model change:** the halo is **two-axis**, H_ref and H_query, from one mechanism (the
  fingerprint window reads across entry boundaries in both packed streams). Assumption (I),
  record-subset invariance, **fails for DIAMOND**. It is restored only under a query halo. TARE
  v1's sample-only audit oracle is affected for DIAMOND.
- Δ⁺ (neighbor-changed reference entries) was **not exercised** in pilot 4. Its necessity is open.
- **Pilot 4b INCONCLUSIVE** (`pilots/pilot4b_two_axis/RESULT.md`): two-axis replay byte-identical on a
  fresh draw (107,092 lines, tripwire 0). The reference halo was necessary (5 rows), but the query
  axis was not exposed in this draw, and Δ⁺ was again not exercised. The full update was only 1.41× faster
  than stock (search-only 2.71×) because the pure-Python diff takes 4.4 s. Query-side coupling still
  rests on pilot 4's post-hoc diagnosis. It needs a targeted, registered test.
- **Pilot 4c PASS** (`pilots/pilot4c_query_axis/RESULT.md`; reuses 4b's queries, full reference in
  every arm): dropping every other query changed 32 lines across 11 queries in both halves. All 32
  touch the query's first 16 or last 32 residues, and there were both losses and gains. Restoring
  the neighbors restores exact output. The alternating halo equals the full query file, so this
  shows dependence and restoration, **not** radius sufficiency. That needs a separate registration.
- **Pilot 4e PASS** (`pilots/pilot4e_query_halo_sufficiency/RESULT.md`; same query file): blocks of
  four with a 16/32 query halo that left ~25% of Q out (ρ≈1.5). No halo: 4 queries affected across
  9 lines, all at block edges on the predicted side. With the halo: byte-identical for both halves.
  This supports sufficiency of this construction for these subsets, not a universal radius or
  minimality.
- **Pilot 4d PASS** (`pilots/pilot4d_delta_plus/RESULT.md`; controlled deletion-only update, every 8th
  entry, Δ = ∅): neighbor change created 2 new required pairs, both at the subject boundary on
  the predicted side. Δ-only missed both; Δ⁺ candidate set = T exactly. Δ⁺ is *necessary in
  principle*; it was never exercised in the real releases tested (pilots 4 and 4b).
- **Performance engineering + frozen benchmark** (`benchmark/RESULT.md`): profiling found 4.0 s of a
  4.27 s diff in one loop-invariant set rebuild. The optimized path is 27/27 equivalent to the frozen
  path (Δ, N, all C_q, byte-identical subset files and output). Five paired runs, all exact with
  tripwire 0: **median s_warm 1.88×, s_cold 1.53×** (manifest T_M ≈ 2.3 s, 48 MB). DIAMOND search
  is now 6.2 of ≈10.1 s; batching the replay is the next lever. This is the development workload,
  not held out.
- **Still open:** replay batching / search reduction;
  an independent query draw for 4c/4e-style interventions; UniRef scale.

## Claim boundaries (decide wording now, keep it all paper)
- **Not claimed:** first exact incremental BLAST. iBLAST reports 100% hit and E-value match for
  growth-only databases. Not claimed: discovering DIAMOND's order or block sensitivity (it's in
  DIAMOND's docs, quoted by PASTIS SC'22). Not claimed: the byte-window root cause (TARE v1
  published it).
- **Claimed:** (1) a coupling class, *bounded neighbor coupling*, with an exactness condition;
  (2) halo replay, which makes an unmodified order-coupled binary byte-identical across releases
  that edit, delete, and re-threshold; (3) declared radii with falsification probes (probes cannot establish sufficiency; see paper/CLAIM_CHANGES.md);
  (4) a mapped refusal boundary for BLAST+/DIAMOND options with unbounded coupling
  (`max_target_seqs`, possibly CBS); (5) a pre-registered evaluation.
- Keep TARE's split: conditional exactness under a contract ≠ probabilistic audit.

---

## 1. Introduction (~1.25 pages)
- Problem: re-annotation after every reference release. Cite RefSeq rolling re-annotation and
  UniRule recomputing at every release. Keep it short and point to TARE for the full motivation.
- What TARE did, in two sentences, third person. What it couldn't do: DIAMOND and BLAST+ were refused.
- Why that matters: DIAMOND is the default aligner in metagenomic pipelines (cite usage: Bakta,
  eggNOG-mapper, SqueezeMeta). Refusal means a full rerun every release for the most-used tool.
- Key idea box: "the window is finite." Coupling reaches ≤ w bytes, so carry the neighbors.
- Contributions list (matches the claim boundaries above).
- Headline numbers: TBD after the measured campaign. Exactness (lines, 0 differ), speedup on
  Swiss-Prot or UniRef pairs, refusal controls.

## 2. Background (~1 page)
- 2.1 TARE in one paragraph: diff, pin, candidate replay, pads, audit, refuse. Taxonomy C0–C4.
  Summarize; don't copy text or figures.
- 2.2 How DIAMOND searches: double indexing, seed filters, the 16 B-before / 32 B-after fingerprint
  window (`src/search/hamming/finger_print.h`, 2.2.5), single-byte separators, block size, and the
  default `--max-target-seqs 25`. **Check:** which `-k` TARE v1's DIAMOND runs used.
- 2.3 Order dependence is known (one paragraph): Shah et al. 2019 (`max_target_seqs`); Madden et al.
  2019 (order as tie-breaker; CBS on a limited subject set); PASTIS (block-size sensitivity);
  MegaBLAST 2008 (explicit boundary guard: the contrast).

## 3. Problem model: bounded neighbor coupling (~1.5 pages)
- Refine C2 into:
  - **C2-b (bounded neighbor):** the row for (r, e) depends on E′ only through e, the pinned g, and
    the bytes within distance w of e's boundaries in file order.
  - **C2-u (unbounded order):** depends on rank or position among all entries (e.g. top-N lists,
    tie-breaks across the database). Refuse.
- **Halo** H_w(e): the minimal run of file-order neighbors whose concatenated bytes cover w on each
  side. It's transitive when neighbors are shorter than w, and it includes the separator bytes.
- **Proposition 2 (exact halo merge):** C2-b with radius ≤ w plus TARE's (D), (P), (K), (O), (C), (I),
  and a new assumption **(H) halo fidelity**: the replay database reproduces, byte for byte, each
  candidate's w-neighborhood as in E′. Then replay over C_r ∪ H_w(C_r), keeping only rows of
  candidates, gives body(P(R, E′, o)).
  - Subtlety: rows *of halo entries* are dropped, because their own outer neighbors are wrong.
    A halo entry that is also a candidate must have its own halo.
  - Subtlety: order-preserving subset. The replay DB keeps E′'s relative order (needed for
    tie-breaks under (O)).
- Candidate completeness (C) for DIAMOND: new hits arise only on changed entries **or on stable
  entries whose neighbors changed**. Selection must include stable entries next to Δ.
  Formalize: Δ⁺ = Δ ∪ {e ∈ S : H_w(e) ∩ (Δ ∪ removed-boundary) ≠ ∅}. That's a new term in the
  cost model.
- Refusal rules: keep R1–R6 and add **R7: halo radius not established or exceeded** (a probe at
  radius 2w still changes lines).

## 4. Design (~2 pages)
- 4.1 Diff and **neighbor-change set**: stable entries whose file-order neighborhood changed are
  treated as changed for selection (Δ⁺).
- 4.2 **[Superseded 2026-11-16: radii are declared, probes only falsify; see paper/sections/model.tex] Radius inference:** probe with halos of radius w ∈ {0, 8, 16, 32, 64, …} bytes (or entries).
  The smallest w where replay equals stock on the probe sample is ŵ. Ship with a safety margin
  (e.g. 2ŵ) and record ŵ in the contract. Static hint: the binary's documented or known window
  (16/32) can seed the search, but the probe must confirm it.
- 4.3 **Halo construction:** emit an order-preserving subset FASTA, rebuild the `.dmnd` (prep cost),
  pin `--dbsize`, and fix `--block-size`/chunking so blocking matches the full run, or show that
  it doesn't matter under the halo (experiment E5).
- 4.4 **Check:** the neighbor pad becomes the *halo-escalation pad* (radius 2w′); random pads and
  the s=299 audit are unchanged from TARE. New tripwire: a row on a halo-only entry that survives
  filtering → refuse.
- 4.5 **Option gate:** declared-as-data list of options with unbounded coupling: DIAMOND
  `--max-target-seqs N>0`, `--top`; BLAST+ `-max_target_seqs`, possibly default CBS. These refuse
  at contract time (R1/R2 style), never guessed.

## 5. Implementation (~0.5 page)
- Changes to TARE's `acts` core: halo builder, Δ⁺ selection, radius probe, R7. Keep "no program
  names in the core": radius and option gate are declared data.
- Report LoC added versus TARE v1 and new test count.

## 6. Evaluation (~4 pages, pre-registered as in v1)
Lock designs and pass/fail rules in git before measured runs. Every test needs a must-pass case,
a must-fail case, and a line floor.

- **Q1 Exactness (DIAMOND).** Swiss-Prot 2026_01→2026_03 (TARE v1's pair), plus a release chain,
  plus a UniRef50 or larger pair if compute allows. Fresh genomes drawn by seed. Report lines
  compared and lines differing. Ablation: halo off reproduces v1's 6/31,377 and 22/227,223 losses.
- **Q2 [Superseded: now "Do probes falsify undersized bounds?"] Radius inference.** Does ŵ match the source-code window? Sweep w and plot differing lines
  versus w (expect a step at the true window). Synthetic tools with known radii (extend v1's
  synthetic scorer with a configurable window) for ground truth.
- **Q3 Speed and cost model.** Extend Eq. (2) with Δ⁺ inflation and a halo/prep term:
  T ≈ a·f_{Δ⁺}·T_stock + c·T_stock + p·(|C ∪ H|). Report the median S_g with bootstrap CI, C/B
  certificate cost, and break-even f.
- **Q4 Refusal boundaries.**
  - DIAMOND with default `-k 25` versus `-k 0`/`--max-target-seqs 0`: expect refuse versus replay.
  - DIAMOND across `--block-size` values (E5): exact under the halo with blocking fixed? Refuse if not.
  - BLAST+ (2.14.1): pinned probe (v1's open item); `-comp_based_stats 0` versus default; with and
    without `-max_target_seqs`. Expected outcome unknown. Report whichever holds.
  - Undersized halo (w < true window) must refuse (R5/R7). Known-bad controls as in v1 Table 3.
- **Q5 Comparison.** iSeqSearch's incremental DIAMOND (approximate) versus halo replay (exact) on
  the same pair, now *with* a speed comparison, since TARE no longer refuses. Full rerun baseline.
  Expert-script baseline: state up front whether it's attempted (v1 left it inconclusive).

## 7. Discussion (~0.75 page)
- Generality: which other tools have bounded neighbor coupling (MMseqs2 prefilter? k-mer tools
  with concatenated DBs?). Say what we checked, not what we hope.
- Halo versus tool fixes: a one-line patch to DIAMOND (stop the window at separators) would remove
  the coupling. Discuss why a wrapper still matters (unmodified binaries, pinned versions in
  provenance pipelines) and whether to report it upstream (likely yes; mention it).
- Threats to validity: Swiss-Prot ≠ UniRef/nr scale; DIAMOND version pinning; audit still has the
  κ=1% floor.

## 8. Related work (~0.75 page)
- Incremental search: iBLAST (hit/E-value equality, growth-only), iSeqSearch, GeStore (Euro-Par
  2013 **and FGCS 2017**).
- Split-invariant search: mpiBLAST, ScalaBLAST, PASTIS.
- Order dependence and reproducibility: Shah 2019, Madden 2019, Lesack & Wasmuth 2024, Baykal 2024.
- Opaque-component systems: INCR, Caruca, Semisolates/Try (OSDI'26), SaSh, KumQuat/PaSh, gg.
- Assurance by re-execution: Mukhopadhyay & Nalla 2026 (sampled shadow re-execution, fail-closed
  gate); metamorphic testing (Chen et al. 2009 for bioinformatics).
- TARE (third person) as the direct predecessor.

## 9. Conclusion (~0.25 page)

---

## Figures and tables (planned)
1. Halo diagram: full DB versus v1 subset (neighbor lost) versus halo subset (neighbor kept).
   Redraw; don't reuse v1 Fig. 7.
2. Differing lines versus halo radius (step at the true window), DIAMOND plus synthetic tools.
3. Speedup versus f_Δ⁺ with the cost model (like v1 Fig. 5).
4. Table: exactness experiments (lines / differ / halo-off differ).
5. Table: refusal and safety controls (DIAMOND -k, block size, BLAST+ CBS and max_target_seqs,
   undersized halo).
6. Table: iSeqSearch versus halo replay versus stock (identity, stale hits, time).

## Experiments to run first (de-risking, before any writing)
1. **Halo pilot on v1's failing case:** 300 proteins, Swiss-Prot 2026_01→03, DIAMOND 2.2.5, halo
   radius = 1 entry. Do the 6 lost lines return, with 0 extra? (pilot data only, disjoint from
   measured draws)
2. **Check `-k`:** rerun the pilot with `--max-target-seqs 0` versus default 25. If default `-k 25` is
   unbounded coupling, decide the supported configuration now.
3. **Short-entry check:** count Swiss-Prot entries shorter than 48 residues. These force transitive
   halos and set how big H gets.
4. **Δ⁺ size:** on 2026_01→03, how much does neighbor-change inflate Δ? This decides whether
   speedup survives.
5. **BLAST+ CBS:** pinned replay, `-comp_based_stats 0` versus 2, on 300 proteins.

## Open decisions
- ~~Venue~~ → systems: EuroSys 2028 spring primary, SIGOPS ATC 2027 alternative.
- **System name.** "Halo" is a working name; it must differ from TARE (EuroSys arXiv rule).
- **BLAST+ scope.** Include it as a second success, or as a mapped refusal boundary only (depends
  on experiment 5).
- **Scale.** Swiss-Prot only, or add UniRef50/nr (compute budget on the EPYC cluster?).
- **Upstream report.** Tell DIAMOND maintainers about the boundary window before or after submission?
- **TARE v2 on arXiv** with the missing citations, so this paper cites the corrected version.
