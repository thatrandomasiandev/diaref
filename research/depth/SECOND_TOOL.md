# Second tool for Halo's contract: NCBI BLAST+ vs MMseqs2

Workstream T, 2026-11-18. This is a reading-only document. No installs, builds, runs, dataset downloads or commits were made. Source archives were fetched into `/tmp` and read there. Halo HEAD was `8b84162`.

**Bottom line.** Neither candidate tests the mechanism Halo was built around. Read at the pinned source, **neither blastp nor the MMseqs2 search path reads across a record boundary**. In both, masking and seeding are per record, and every SIMD or extension read is clamped to the record's length. So Δ⁺_rec collapses to Δ: N_rec is empty, and no halo is needed on either axis. Neither tool can confirm that whole-record dependency signatures generalize beyond DIAMOND 2.2.5.

What one of them can test is a different layer of the contract: the **global quantities**. In BLAST+ 2.14.1 `blastp`, the database residue total *n* and the sequence count *N* decide three things: which rows exist (the `-evalue` cut), which alignment is printed for a pair (the composition-based-statistics keep test), and the printed E-value. blastp has no size-independent score cutoff, so Halo's "G-inv by configuration" (DIAMOND's `--min-score`) cannot be reproduced. It has to be replaced by pinning both *n* and *N*. *N* has no command-line flag; it can only be pinned through BLAST's own database-alias metadata.

**I recommend BLAST+ 2.14.1 for a bounded qualification of that layer.** It is narrow, and part of the evidence already exists in TARE's pin pilot. MMseqs2 is the weaker and more expensive test. Under any configuration that permits replay, it reduces to a pairwise aligner whose E-value the replay gets for free. Its default configuration can only produce a refusal.

---

## 0. This file supersedes an earlier draft at the same path

An earlier version of this file (13:44 the same day, MMseqs2 `15-6f452`, mostly doc-based) recommended BLAST+ under `-comp_based_stats 0`. The source contradicts several of its premises, and the corrections change the recommended configuration.

| Earlier draft said | Source at the pinned version says | Consequence |
|---|---|---|
| blastp applies SEG to the query by default | blastp sets `kFilterByDefault = false` (`blastp_args.cpp:50`), and the help default is `-seg no` (`blast_args.cpp:3682–3684`) | No query masking in the common configuration |
| *N* is not an input under the default (Spouge) path | The CBS keep test uses `eff_search_space` = (n − Nℓ)(m − ℓ) (`redo_alignment.c:1406, 1464`; `blast_kappa.c:2324`; `blast_setup.c:836–843`) | *N* can change **which alignment is printed** under default CBS mode 2 |
| Restrict with `-comp_based_stats 0` | Mode 0 changes the alignment and the score itself; TARE measured bit score 23.9 instead of 25.0 (`tare/pipeline/results/blast_diagnosis/rootcause.md:218–222`). It also removes the mechanism worth testing | Keep the default mode 2. Remove only the rank pruning |
| `-max_target_seqs 100000` means no pruning | The preliminary list is 2h+50 and the compo heaps hold h (`blast_hits.c:44–70`; `blast_kappa.c:3126–3128`). With \|E\| = 575,748 > 100,000, removal of pruning is **not guaranteed by source** | Use `-max_target_seqs ≥ \|E₁\|` |
| blastp threads partition queries | The default MT mode is split-by-DB (`blastp_args.cpp:99`). The CBS redo uses per-thread heaps over a static split of the match list (`blast_kappa.c:3448`) | Thread count is part of θ |
| MMseqs2 cannot be pinned, so it must refuse | `align` accepts an injected prefilter DB. Aligning against the full E₁ target gives stock E-values with no pin (`Alignment.cpp:263`; `blastp.sh:22–33`). `--prefilter-mode 2` removes the prefilter (`Search.cpp:347–349`) | MMseqs2 does **not** refuse under restriction. It becomes a trivial transfer, which is the problem |
| MMseqs2 ties use a shuffle-dependent internal id | `align` sorts by (eval, score, dbLen, **dbKey**) (`Matcher.h:157–168`), and dbKey is the FASTA input index (`createdb.cpp:339–341`) | MMseqs2 alignment-stage ties are well defined |

---

## 1. Version pins and what was actually opened

| Item | Pin | What was opened |
|---|---|---|
| NCBI BLAST+ | **2.14.1**. Tarball `ncbi-blast-2.14.1+-src.tar.gz`, 28,258,487 bytes, SHA-256 `712c2dbdf0fb13cc1c2d4f4ef5dd1ce4b06c3b57e96dfea8f23e6e99f5b1650e`. Fetched from NCBI FTP; the hash was recomputed and **matches** `tare/pipeline/docs/REFERENCE_BOUNDARY_PROTOCOL.md:20–22`. | **Full source files**: `algo/blast/core/{blast_setup.c, blast_parameters.c, blast_hits.c, blast_kappa.c, aa_ungapped.c, blast_stat.c (selected functions)}`, `composition_adjustment/{redo_alignment.c, compo_heap.c}`, `blastinput/{blast_args.cpp, blastp_args.cpp, blast_input_aux.cpp, cmdline_flags.cpp}`, `api/{blast_prot_options.cpp, seqsrc_seqdb.cpp}`, `objtools/blast/seqdb_reader/{seqdbimpl.cpp, seqdbalias.cpp, seqdbfile.cpp, alias_files.txt}`, `seqdb_writer/writedb_files.cpp`. |
| Why 2.14.1 | This is the binary TARE actually ran on CARC (`module load blast-plus/2.14.1`, e.g. `tare/pipeline/jobs/reference_boundary.job:32`). `outline.md`'s mention of 2.14.1 is a plan; the pin rests on the tarball hash. | — |
| MMseqs2 | Release tag **`18-8cc5c`**, commit `8cc5ce367b5638c4306c2d7cfc652dd099a4643f` (2025-07-27). This is the newest numbered release; I chose a numbered release over master. | **Full source files**: `src/prefiltering/{Prefiltering.cpp, QueryMatcher.cpp, QueryMatcher.h, IndexBuilder.cpp, IndexTable.h, UngappedAlignment.cpp, SequenceLookup.cpp}`, `src/alignment/{Alignment.cpp, Matcher.cpp, Matcher.h, EvalueComputation.h}`, `src/commons/{Parameters.cpp, Masker.cpp}`, `src/workflow/Search.cpp`, `src/util/{createdb.cpp, createsubdb.cpp}`, `data/workflow/blastp.sh`. |
| MMseqs2 docs | GitHub wiki `Home.md`, fetched 2026-11-18 | Only the sections on `--max-seqs`, the split modes and disk use. |
| BLAST+ user manual (NBK279684) | — | **Not opened.** Every BLAST claim below rests on source. |
| DIAMOND | v2.2.5, commit `6dc5717`, as established in `carc/O_REPORT.md` | Not re-read. In this repository, DIAMOND is invoked as `blastp`/`makedb` subcommands. Those are DIAMOND, not NCBI. |

**Literature** (quality ratings follow `literature-first-novelty`):

| Work | How read | Rating |
|---|---|---|
| Madden, Busby, Ye, *Bioinformatics* 2019, PMC6662297 | Primary HTML read today | trust (maintainer statement; no experiment) |
| Shah, Nute, Warnow, Pop, *Bioinformatics* 2019, DOI 10.1093/bioinformatics/bty833 | **Not read.** Not open access; Europe PMC has no abstract | secondary only |
| Dash et al., iBLAST, *PLoS ONE* 2021 | Prior full-text note (`papers/2021-dash-iblast.md`) | trust |
| Yoo et al., iSeqSearch, *PeerJ* 2025 | Prior note | provisional (concordance, not byte identity) |
| Darling et al., mpiBLAST, 2003 | Prior note | trust (owns whole-DB length broadcast for segments) |
| `novelty_check.md` (2026-11-16) | Treated as abstract-level per instruction | — |

---

## 2. BLAST+ 2.14.1 `blastp`: mechanisms

### 2.1 Preprocessing and its dependency scope
- **Query masking is off in the common configuration.** `kFilterByDefault = false` (`blastp_args.cpp:50, 75`), and the `-seg` default is `no` for task blastp (`blast_args.cpp:3682–3684`). Database soft masking is not used unless `makeblastdb -mask_data` and `-db_soft_mask` are both given.
- **Composition-based statistics** default to mode 2 (`cmdline_flags.cpp:144`; `blastp_args.cpp:110`). The adjusted matrix depends on the query and on the subject's composition over the preliminary alignment window (`rootcause.md:245–260`). It is **local to the pair**. What is not local is the decision to keep the redone alignment (§2.3).
- **Database build.** `makeblastdb` writes records independently. Protein volumes put a NUL byte between sequences (`writedb_files.cpp:481–486`).

*Scope:* every transform of record r depends only on r. Nothing is like DIAMOND's tantan-plus-fingerprint coupling.

### 2.2 Record layout and boundary behavior
- **Subjects.** Each subject is scanned and extended as its own `BLAST_SequenceBlk`. Ungapped extension is clamped by `n = MIN(subject->length - s_off, query->length - q_off)` (`aa_ungapped.c:841`). No window can cross into the next subject.
- **Queries** are concatenated into batches of about 10,000 residues (`blast_input_aux.cpp:126–128`). The undocumented `BATCH_SIZE` environment variable overrides this (`:85–90`). Contexts are bounded per query, as in the same clamp above. Batching therefore creates no window coupling, but it does create **shared-state coupling** (§2.4).
- **Volumes and MT split.** The default MT mode is split-by-DB (`blastp_args.cpp:99`). The evidence on threading is TARE's stock-versus-stock runs at 2 and 4 threads, which were byte-identical (`BLAST_PIN_PROTOCOL.md:105–107`, `:214–215`; `rootcause.md:176–177`). There is no source proof.

*Consequence:* N_rec = ∅ on both axes. The halo is not exercised.

### 2.3 Database-wide and query-wide global quantities
| Quantity | Where it enters | Pin available |
|---|---|---|
| *n* (residue total) | Spouge E-value factor `gbp->db_length` (`blast_setup.c:909–922`; `blast_stat.c:5169, 5212`), and the effective length (`blast_setup.c:718–721`) | `-dbsize` (`blast_args.cpp:2226–2228, 2530–2531`) **or** the alias key `STATS_TOTLEN` (read via `GetTotLenStats`, `blast_setup.c:909`) |
| *N* (sequence count) | Effective database length n − Nℓ (`blast_setup.c:737–740, 836–843`). That length feeds `eff_searchsp`, which the CBS keep test uses (`blast_kappa.c:2324`; `redo_alignment.c:1406, 1464`) | **No CLI flag.** `dbseq_num` is reset to 0 by the options handle (`blast_prot_options.cpp:154`). Only the alias key `STATS_NSEQ` (read via `GetNumSeqsStats`, `blast_setup.c:926`; walker `seqdbalias.cpp:1232–1258`) pins it |
| ℓ (length adjustment) | Per query, from (m, n, N) | Query-local once *n* and *N* are fixed |
| DB minimum length | Preliminary Spouge cutoff `BLAST_SpougeEtoS(5·evalue, …, min_subject_length)` (`blast_setup.c:969–971`; `blast_parameters.c:935–937`) | **No pin.** For an **unfiltered** DB it is the constant 10: the volume index never stores a minimum (`seqdbfile.cpp:145`, so `seqdbimpl.cpp:131–136` falls back to `BLAST_SEQSRC_MINLENGTH`). A **filtered view** (`-seqidlist`, gilist, OID range) triggers a totals scan that returns the true subset minimum (`seqdbimpl.cpp:110–126`) |
| DB average length | Initial-word cutoffs and link-HSP cutoffs only (`blast_engine.c:1374`; `blast_parameters.c:956–957`) | Not used by gapped blastp. Its word cutoff is the gap trigger (`blast_parameters.c:340–367`) |
| `cutoff_score_min` (minimum over every query context in a batch) | Used in the CBS redo only when `do_link_hsps` is set (`blast_kappa.c:2450–2456`) | Inactive for blastp |
| `OLD_FSC` environment variable | Switches E-values from Spouge to Karlin (`blast_stat.c:922`) | Must be unset (environment check) |

Two pitfalls are not visible from the documentation:
- The alias-file documentation swaps the descriptions of `STATS_NSEQ` and `STATS_TOTLEN` (`alias_files.txt:279–297`). The code walkers are authoritative.
- A user ID list makes SeqDB ignore the alias `NSEQ`/`LENGTH` fields (`alias_files.txt:193–195`), though not the `STATS_*` fields.

### 2.4 Candidate generation and pruning
1. **Per subject.** Two-hit 3-mer words, gap trigger, then the preliminary gapped cutoff. With mode 2 that cutoff is relaxed ×5 (`blast_parameters.c:935–937`).
2. **Preliminary hit list.** This is a **cross-subject rank prune before final scoring.** Size: `1050` when h ≤ 500, otherwise `2h+50` (`blast_hits.c:44–70`). It is a heap keyed by (best E, score, oid) (`blast_hits.c:3070–3100, 3276–3290`). This is Madden et al.'s "limited number of sequences".
3. **CBS redo with early termination.** The matches are split statically across threads (`blast_kappa.c:3448`). Each thread holds per-query heaps of size h, with `ecutoff` = 0.002 (`blast_kappa.c:3074–3076, 3126–3128`; `blast_options.h:163`). A match is skipped when, **for every query in the batch**, that thread's heap holds ≥ h entries all at E ≤ 0.002, and the match's preliminary E exceeds 5 × 0.002 (`blast_kappa.c:3525–3530`; `redo_alignment.c:64, 1560–1580`; `compo_heap.c:405–409`). This prune couples subjects and couples queries that share a batch, and its outcome depends on how the thread partition falls over the match list.
4. **Keep test.** A redone Smith–Waterman alignment is kept only if its Karlin E-value, computed on `eff_search_space`, is below `-evalue` (`redo_alignment.c:1406, 1464`). This is the path behind TARE's `different_hsp` row (`rootcause.md:144–153, 196–212`).
5. **Final truncation** to h subjects (`blast_kappa.c:3782`, `s_FillResultsFromCompoHeaps`, then the hit-list sort).

**Disabling.** If `-max_target_seqs ≥ |E|`, then h ≥ |E| and 2h+50 > |E|. The preliminary heap never evicts, and no compo heap can reach h entries, so step 3 can never fire. Steps 2, 3 and 5 all become no-ops **by source**. No smaller value guarantees this.

### 2.5 Output ranking, ties and serialization
- **Order.** Best E ascending, treating all values below 1e-180 as equal (`blast_hits.c:1390–1405`); then score descending; then oid (`blast_hits.c:3087–3100`). This is a total order. Madden et al. state the same: "the order of the sequences in the database is used as the tie-breaker".
- **Tie keys.** The oid is **not printed**. It is recoverable only if the replay database keeps E₁'s relative record order. A fresh `makeblastdb` of a subset written in E₁ order does that.
- **Format.** The printed E-value and bit-score formats follow `align_format_util.cpp:841–869`. I did not re-open that file; the citation comes from TARE's protocol. Mode 2 can move an alignment's coordinates, not just its statistics (`rootcause.md:216–239`).

### 2.6 Controls and observability
- **Visible to the wrapper.**
  - Its own alias file: it writes it.
  - `blastp -version`.
  - The `OLD_FSC` and `BATCH_SIZE` environment variables.
  - Output bytes.
- **Not visible in tabular mode.**
  - The preliminary list size.
  - Whether a CBS early termination fired.
  - The effective search space. It is printed only in the pairwise report (`rootcause.md:226–227`), which TARE already used as a diagnostic.
- **Consequence.** The pruning restriction rests on source plus configuration, not on a runtime check. That is the same status as `--no-ranking` for DIAMOND.

---

## 3. MMseqs2 18-8cc5c (`search` → `prefilter` + `align` → `convertalis`): mechanisms

### 3.1 Preprocessing
- **Targets** are masked with tantan per sequence while the k-mer index is built (`IndexBuilder.cpp:131`; `Masker.cpp:15–31`). The defaults are `--mask 1` and `--mask-prob 0.9` (`Parameters.cpp:2401–2402`).
- **Queries** get a per-sequence composition-bias correction (`--comp-bias-corr 1`, `Parameters.cpp:2397`).
- *Scope:* per record.

### 3.2 Layout and boundaries
- **Records.** `createdb` writes one entry per record, with key = input index (`createdb.cpp:339–341`). `--shuffle 1` is the default (`Parameters.cpp:2460`), but it moves only the physical placement, not the key.
- **Boundaries.** Prefilter k-mers are extracted per sequence. The SIMD ungapped diagonal scoring reads targets from a concatenated `SequenceLookup`, but each lane's length is clamped to its own target (`UngappedAlignment.cpp:262–281`).
- **Alignment.** For proteins, `align` runs a full Smith–Waterman per pair and ignores the prefilter diagonal (`Matcher.cpp:70–85`).
- *Consequence:* N_rec = ∅.

### 3.3 Global quantities
| Quantity | Where | Pin |
|---|---|---|
| Target residue count | `EvalueComputation(tdbr->getAminoAcidDBSize())` (`Alignment.cpp:263`; `EvalueComputation.h:11–13, 30–38`) | **No flag**, but none is needed if `align` runs against the full E₁ target with an injected candidate list. `blastp.sh:22–33` (`fake_pref`) shows that this list is an accepted input |
| k-mer size | `-k 0` gives 6 below 3.35×10⁹ residues, otherwise 7 (`Prefiltering.cpp:352–353`; `IndexTable.h:439–441`) | `-k 6` |
| Capacities and code path | `foundDiagonalsSize = max(1e6, dbSize)` and `maxDbMatches = 2·max(1e6, dbSize)` (`QueryMatcher.cpp:42–45`). There is a path switch at `resultSize < foundDiagonalsSize/2`, and an overflow re-segmentation (`:158, 188, 280–314`) | Below 10⁶ sequences the constants hold. Overflow is logged as "N overflows" (`Prefiltering.cpp:963`), so require 0 |
| Target split | Chosen automatically from available RAM. In target-split mode, each split's list is capped at 300/s + 4·sqrt(300/s) (`Prefiltering.cpp:286–336, 357–360`), logged at `:363–365` | `--split 1` plus a log check. **Without it, the default output depends on the machine's memory** |
| Per-query adaptive threshold | §3.4 | — |

### 3.4 Candidate generation and pruning
- **Top-k with an adaptive threshold.** The diagonal threshold is `max(--min-ungapped-score 15, computeScoreThreshold(histogram over all targets, min(--max-seqs 300, dbSize)))` (`QueryMatcher.cpp:154–155`; `QueryMatcher.h:206–216`). This is whole-database rank pruning.
- **Truncation before the sort.** The cut is taken in a stable counting-sort order over an internal enumeration (`QueryMatcher.cpp:386–416, 498–523`). The explicit (score, seqId) sort runs **after** the cut (`QueryMatcher.cpp:203–208`; `QueryMatcher.h:38–48`). So which of the equal-score targets at the boundary survive is not fixed by any declared key.
- **Rescaling.** When the threshold saturates, scores are rescaled relative to the query's best hit (`QueryMatcher.cpp:162–170, 404–410`). A pair's printed prefilter score then depends on other targets.
- **Disabling.** `--prefilter-mode 2` (nofilter) aligns every target (`Parameters.cpp:172`; `Search.cpp:347–349`; `blastp.sh:58–60`). Alternatively, `--max-seqs ≥ |E|` makes the threshold the fixed 15 (`computeScoreThreshold` falls through to 0).
- **Alignment stage.** `--max-accept` and `--max-rejected` default to `INT_MAX` (`Parameters.cpp:2414–2415`), so the loop at `Alignment.cpp:346` never stops early by default.

### 3.5 Ranking and serialization
- **Within a query.** Sorted by (eval, score, dbLen, dbKey) (`Matcher.h:157–168`), which is a total order with recoverable keys.
- **Across queries.** Order in `convertalis` was **not traced**; it is an open analogue of O5.

### 3.6 Observability
Good. Logs report the k-mer threshold (`Prefiltering.cpp:758`), the split mode, the overflow count and the masked residues (`IndexBuilder.cpp:152`). The prefilter result is a materialized DB.

---

## 4. Common versus restricted configurations, and what each restriction costs

| | Common run | Replay configuration θ | Cost of the restriction |
|---|---|---|---|
| **BLAST+** | `blastp -evalue 10` (default), `-max_target_seqs 500` (or 1–25 in many pipelines), CBS 2, no `-dbsize` | **θ_B:** the defaults, plus `-max_target_seqs 1000000` (≥ \|E₁\|), a fixed `-num_threads`, a fixed outfmt, `OLD_FSC` unset, `BATCH_SIZE` unset. Replay DB = a fresh `makeblastdb` of the subset in E₁ order, plus an alias with `STATS_NSEQ = N(E₁)` and `STATS_TOTLEN = n(E₁)`. **No filtered views** | (i) Output differs from the default for any query with more than 500 qualifying subjects, or with enough preliminary candidates for the 1050-entry list or the compo heaps to bind. The difference is mostly extra rows; the size is unmeasured and is arm S_def in §7. (ii) There is **no byte compatibility** with pipelines that use `-max_target_seqs 1/5/25`: re-truncating θ_B output is not stock's pre-CBS-pruned top-k. (iii) More CBS redo work and more memory. (iv) No size-independent threshold exists (`-min_raw_gapped_score` is registered only for dc-megablast and rmblastn, `blast_args.cpp:694–697`), so row existence remains size-coupled |
| **MMseqs2** | `easy-search` with `-s 5.7`, `--max-seqs 300`, auto split, `-e 1e-3` | **θ_M:** `--prefilter-mode 2`, or `--max-seqs ≥ \|E₁\|` together with `-k 6`, `--split 1`, 0 overflows, and fewer than 5×10⁵ targets. The replay is `align` against the full E₁ target with a constructed prefilter DB | `--prefilter-mode 2` means \|Q\|·\|E\| Smith–Waterman alignments, which is the opposite of MMseqs2's design point. `--max-seqs ≥ \|E\|` inflates prefilter output (the wiki warns of TB-scale disk use) and raises sensitivity, so the output is not the published default. `--split 1` needs the whole index in RAM. Requiring 0 overflows can refuse ordinary inputs. No published pipeline runs θ_M |

**Scientific significance.**
- **BLAST.** θ_B removes only pre-final rank pruning. It keeps the default scoring (CBS 2), so the alignments and statistics users rely on stay intact. Its output is the "un-truncated" form of the default.
- **MMseqs2.** θ_M removes MMseqs2's defining heuristic, the prefilter top-k. What remains is a Smith–Waterman engine whose replay needs no contract machinery.

---

## 5. Comparison matrix

**Verdict codes.** *fits* means the contract transfers unchanged. *restricts* means it transfers only under a named restriction. *refuses* means no bounded replay through supported interfaces without changing the output.

| Mechanism | DIAMOND under θ_nr (`carc/O_REPORT.md`) | BLAST+ 2.14.1 blastp | MMseqs2 18-8cc5c | BLAST / MMseqs2 |
|---|---|---|---|---|
| Per-record transform | tantan per record (`O_REPORT.md:31–33`) | No query SEG by default; per-record DB build (§2.1) | tantan per target and query (§3.1) | fits / fits |
| Window crosses a record boundary | **Yes**: fingerprint q−16…q+31 over delimiter 31 (`:18–29`), hence N_rec and halos | **No** (`aa_ungapped.c:841`; NUL separators) | **No** (`UngappedAlignment.cpp:262–281`) | fits (not exercised) / fits (not exercised) |
| Blocks and chunks | Single block enforced, contract K (`:59–72`) | Query batches couple only via the CBS early stop (inactive under θ_B); DB volumes are per-subject | Target split by RAM changes the top-k cap | restricts (θ_B) / restricts (`--split 1`) |
| Database-wide sums | Letters, pinned by `--dbsize` (`:88`) | *n* by `-dbsize` or `STATS_TOTLEN`; *N* **only** by `STATS_NSEQ` | Residue count, no flag; obtained by aligning against full E₁ | restricts (alias metadata) / fits (via injected list) |
| Size-dependent constants and switches | Algorithm at 256 MiB; block multiplier (`:89–91`) | DB minimum length: constant 10 unfiltered, true value under filtered views | k at 3.35×10⁹; capacity at 10⁶; path switch at 5×10⁵ results | restricts (no filtered views) / restricts (bounds plus log) |
| Global changes **row existence** | No: `--min-score` makes existence size-independent (`:102`) | **Yes**: the `-evalue` cut, with no score-only flag | Yes: the `-e` cut | restricts (pin) / fits (automatic) |
| Global changes **alignment content** | Not under θ (bit-score threshold) | **Yes**: CBS keep test on (n − Nℓ)(m − ℓ); TARE observed `different_hsp` | No: SW content is independent of E | restricts (pin n, N) / fits |
| Rank pruning before final scoring | Adaptive ranking with early stop; disabled by `--no-ranking` (`:92, 142–148`) | Preliminary list 1050/2h+50 plus compo-heap early stop; disabled by `-max_target_seqs ≥ \|E\|` | Prefilter top-300 with adaptive threshold, implicit boundary ties and rescaling; disabled by nofilter or `--max-seqs ≥ \|E\|` | restricts / restricts; **default refuses** for both |
| Final truncation | `-k 0` | Same knob as above | `--max-accept`/`--max-rejected` at `INT_MAX` | fits under θ / fits |
| Tie order and recoverability | (e, score, block id); total (`:113–121`) | (E with sub-1e-180 values equal, score, oid); oid kept by an order-preserving subset DB | (eval, score, dbLen, dbKey); key = input index | fits (subset order) / fits |
| Threads | Fixed at 2; O8 finite tests | Per-thread compo heaps; stock-versus-stock identical at 2 and 4 threads | Not measured | restricts (fixed) / unknown |
| Wrapper-visible checks | Log lines for blocks and algorithm | Alias file, version, environment; no pruning log | Logs for split, overflow, k-mer threshold | weaker / stronger |
| **Overall** | Transfer under θ_nr; O1 open | **restricts** (θ_B); default **refuses** | **restricts** to a trivial pairwise form (θ_M); default **refuses** | |

---

## 6. Recommendation

**Run one bounded qualification on BLAST+ 2.14.1 `blastp` under θ_B.**

**The one mechanism it adds.** It tests a global quantity that decides row existence and the printed alignment, with no configuration that makes it size-independent. In DIAMOND, Halo meets G-inv by choosing `--min-score`, so `--dbsize` touches only the printed E-value. In blastp, (n, N) feed the `-evalue` cut and the CBS keep test. The study therefore tests whether **pinning both n and N through the tool's own DB-metadata interface** fully replaces G-inv, with the ordered output preserved through oid-order inheritance. Nothing in the DIAMOND evidence tests this.

**Why MMseqs2 is the worse test.**
- **Under θ_M**, every output-relevant step is per pair. The replay obtains the global for free by aligning against E₁ with an injected list. Ties use a printed-recoverable key. A transfer would re-test per-record transforms and pairwise scoring, which is exactly the weaker case the brief warns about.
- **Under the default**, the interesting mechanism is real: a top-300 cut with implicit boundary ties and score rescaling. But the source shows the cut precedes the explicit sort, so even the final-truncation lemma (R3a) does not apply. The outcome is a refusal, not a transfer.
- **Cost.** It is also more expensive: there is no pinned MMseqs2 binary or prior run in this project, and θ_M is costly to execute.

**Parked, with the fact that sinks it.** "MMseqs2's materialized prefilter makes pruning observable, so it escapes R3b." This fails on `QueryMatcher.cpp:386` versus `:203–208`: what survives truncation is not a function of declared per-pair keys.

**Strongest objection.** The added mechanism may be **invisible at print precision**. TARE's `-dbsize`-only pin already reproduced oracle-subset output with *N* left at the subset count: 15,498 lines, zero missing and zero extra (`rootcause.md:302–309`). On the 20-query probe it matched in whole-file order (`:208–211`). If *N* never moves a byte, BLAST adds nothing over DIAMOND's single pin except a stricter replication. The protocol makes that outcome explicit (MATCH_PIN_ONLY) and treats it as a kill for the "second mechanism" claim.

---

## 7. Qualification protocol (proposed; not run; nothing starts without a go)

**Claim (one sentence).** Under θ_B, unmodified `blastp` 2.14.1 is run on a fresh database of any oracle-complete, E₁-ordered subject subset C, with an alias declaring `STATS_NSEQ = N(E₁)` and `STATS_TOTLEN = n(E₁)`. It prints a body byte-identical, in order, to stock θ_B on E₁. With *n* pinned alone, it does not.

**Inputs (named, not fetched).**
- Reference: Swiss-Prot 2026_03 already on CARC (575,748 entries, 209,017,843 residues, MD5 `bc9d398533e6df582b563c6c03093bd0`; `rootcause.md:299–300`).
- Queries: 300 records of `GCF_001513615.1_protein.faa.gz`, already used by TARE, drawn with a new registered seed.
- Binary: the CARC module `blast-plus/2.14.1`.

**Fixed argv.**
```
blastp -query {Q} -db {DB} -out {O}
  -outfmt "6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore"
  -max_target_seqs 1000000 -num_threads 2
```
Default `-evalue 10`, CBS mode 2 and `-seg no`. `OLD_FSC` and `BATCH_SIZE` unset. `makeblastdb -dbtype prot` without `-parse_seqids`, matching TARE.

**Construction of C.** C = the subjects in stock S1 (the oracle), plus a registered 1% random sample of non-hit subjects, written in E₁ order. C is kept small on purpose: this maximizes the N(E₁)/|C| contrast.

**Arms.**
| Arm | Run | Required |
|---|---|---|
| S1, S2 | θ_B on full E₁, twice | Byte-identical (determinism) |
| S_def | Default `-max_target_seqs` 500 on E₁ | No pass/fail. Report the number of queries and rows that differ from S1: the **measured restriction cost** |
| R_none | θ_B on C, no pin | Must differ from S1 and include at least one row-content change (known-positive for global coupling). Otherwise INVALID |
| **R_full** | θ_B on C plus the `STATS_*` alias | **Primary.** Byte-identical to S1, in order |
| R_dbsize | θ_B on C with `-dbsize n(E₁)` only | Discriminator for *N*. Its difference from S1 is recorded |
| R_Qsplit | R_full with Q in two halves, run separately and concatenated | Byte-identical to S1 (tests cross-query batch coupling, predicted inactive) |
| R_tie | E₁ plus 25 duplicated records under new ids at registered positions, with stock and R_full on matching C | Ordered equality. Valid only if stock has at least 10 tied groups; otherwise UNEXERCISED_TIES |
| R_drop | R_full with 5% of the oracle subjects dropped | Must show missing rows (negative control). A byte-identical result is INVALID |

**Outcomes, in precedence order.**
1. **INVALID.** S1 ≠ S2, or R_none = S1, or R_drop = S1.
2. **CORRECTNESS_FAILURE.** R_full ≠ S1 or R_Qsplit ≠ S1, or R_tie order differs.
3. **MATCH_PIN_ONLY.** R_full = S1 and R_dbsize = S1.
4. **MATCH_N.** R_full = S1 and R_dbsize ≠ S1.

**What byte identity (MATCH_N) would show.** On this sample, blastp's existence, content and order under θ_B are functions of the pair, (n, N), and E₁ order. The global layer of Halo's contract then transfers to a tool where globals decide existence and alignment content. Every pin is delivered through a supported interface of an unmodified binary, and *N* is shown to be load-bearing. It would **not** show cross-release candidate completeness, O1, or anything about halos.

**What a refusal would show.** A CORRECTNESS_FAILURE would show that some output-relevant state lies outside the source-informed list (n, N, the min-length constant, batch, threads). That is boundary evidence that source-informed contracts for BLAST are incomplete. It is reported with the row class that differed, and **no pin is added afterwards**. It does not count as a transfer.

**Kill criteria (fixed now).**
- Any ordered-byte difference in R_full or R_Qsplit after the controls pass kills the BLAST transfer claim. The result is recorded as REFUSE.
- **MATCH_PIN_ONLY** kills the "second mechanism" claim. BLAST is then reported as a replication of TARE's pin, not as a second test of the contract.

**Cost.** Roughly 9 blastp runs, most of them on small subset databases, at 2 threads on CARC. TARE's 300-query run at `-evalue 1000` took 1:00:21 (`BLAST_PIN_PROTOCOL.md:240`); `-evalue 10` should be cheaper. No downloads.

**What this protocol does not settle: cross-release candidate completeness.** blastp's existence moves with (n, N), so cached rows from E₀ do not bound the hits in E₁. A slack E-value cutoff on E₀ would need a monotonicity premise that the source does not discharge. That is the next question, and only after a MATCH_N.

---

## 8. Prior-art tuple for the recommended transfer

- **Closest predecessor.**
  - **mpiBLAST** (Darling et al. 2003; trust) broadcasts whole-database length to segment searches within one release.
  - **iBLAST** (Dash et al. 2021; trust) handles growth-only incremental BLAST with E-value correction. It reports matching hits and E-values, plus deliberate extra hits relative to NCBI's pruned output.
  - TARE's unpublished 2.14.1 `-dbsize` pin pilot reproduced oracle-subset output as a multiset, and in order on a 20-query probe.
- **Technical difference.**
  - *N* is pinned as well as *n*, through alias `STATS_*` in an unmodified binary.
  - Pre-CBS rank pruning is removed by a source-justified bound (h ≥ |E|), not a large cap.
  - Replay uses a fresh, order-preserving subset DB instead of a filtered view, which keeps the min-length constant and the tie order.
  - Default CBS mode 2 is kept, and the comparison is ordered bytes rather than hit and E-value agreement.
- **New result required.** MATCH_N under the §7 protocol, with the tie and query-split controls valid.
- **Remaining uncertainty.**
  - Cross-release candidate completeness under size-coupled existence.
  - Per-subject locality across all stages, which is the BLAST analogue of O1. It is argued from the scan and extension bounds only, not discharged.
  - Determinism at other thread counts.
  - Scale beyond Swiss-Prot.

---

## 9. Non-claims

- Neither tool tests the halo, N_rec, two-axis replay context or the tripwire. Those rest on DIAMOND alone.
- **O1 is not discharged** for DIAMOND or for BLAST. The BLAST locality argument covers the scan and extension bounds I opened, not every stage.
- `--no-ranking` and single-block are DIAMOND names. The BLAST mechanisms mapped here are the preliminary hit list, the compo-heap early termination and h ≥ |E|. MMseqs2's are the prefilter top-k and nofilter or `--max-seqs`.
- No claim that `-max_target_seqs` misbehaves in 2.14.1. Madden et al. attribute Shah et al.'s case to a BLASTN bug fixed in 2.8.1, and I did not read Shah et al.
- iBLAST is not approximate. iSeqSearch reports concordance, not byte identity (provisional).
- No claim that MMseqs2 is defective. Its default refusal reflects design choices that favour speed.
- All BLAST claims are from 2.14.1 source; the manual was not read. All MMseqs2 claims are from 18-8cc5c source plus the wiki sections named in §1. Earlier MMseqs2 releases were not checked.
- Nothing here was run. All "predicted" outcomes are source arguments.

**Next action (awaiting go).** Write the §7 protocol as a pre-registered file in the TARE pipeline tree, with seeds, the C construction and the outcome precedence frozen. It would be submitted to CARC only after review. **Kill test:** if review finds that *N* cannot plausibly move a printed byte at Swiss-Prot scale, by a source bound on |Nℓ|/n against the print precision near the `-evalue` cut, drop the study before any run. **Not started:** any MMseqs2 install, any cross-release completeness design, any change to `acts/` or Halo code.
