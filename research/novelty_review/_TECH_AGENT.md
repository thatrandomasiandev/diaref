# Technical challenge: what Halo adds beyond TARE

Independent reading of the Halo checkout and of TARE’s paper at `Continuation to TARE/tare/pipeline/paper/tare/main.tex`. Static only. No runs. Measurements below are copied from the cited result files. Where two documents disagree, both are quoted.

`research/THIRD_PAPER_DIRECTION.md`, `research/THIRD_PAPER_LITERATURE.md`, and `research/THREE_X_ALGORITHM.md` (main checkout, untracked relative to the Halo worktree) are drafts. They say so themselves. They are not results and not reviewed findings. `novelty_check.md` is a Scholar screen from titles, snippets, and a few full texts; it is not a Halo experiment.

The manuscript body is not the claim record. `paper/sections/model.tex`, part of `discussion.tex`, the abstract, and one paragraph of `evaluation.tex` are written. Introduction, background, design, implementation, related work, conclusion, and Q1, Q2, Q4, Q5 are `\todo` placeholders (`introduction.tex`, `background.tex`, `design.tex`, `implementation.tex`, `related.tex`, `conclusion.tex`, `evaluation.tex:9–15, 29–36`). `outline.md` still states contribution language the written model has already narrowed. `paper/CLAIM_CHANGES.md` and `paper/PROOF_OBLIGATIONS.md` are the claim boundaries that match the later results. The evidence-table caption in `model.tex:246` still says “All runs: DIAMOND 2.2.5, fixed options, Swiss-Prot, one laptop,” while rows of the same table report a CARC x86 suite.

---

## 1. What TARE already published

TARE is a wrapper around unmodified binaries. The published contributions (`tare/pipeline/paper/tare/main.tex:196–202`) are:

1. Release-diff selection, candidate-only **batched** pinned replay, a probe gate, a fallback when replay cannot pay, and a sampled audit.
2. A root cause for refusing DIAMOND: the first filter reads bytes of the neighboring database entry, so results depend on database order.
3. A pre-registered evaluation on HMMER and Infernal (715,704 lines, none different) and refusals of DIAMOND and BLAST+.

What that implementation already contained:

- **Diff.** Strict per-entry hash. Stable entries are those whose hash appears in the old release (`main.tex:358–365`).
- **Candidates.** Cached hits on stable entries, plus a discovery search of every record against changed entries Δ only, with the pin set (`main.tex:404–418`, equation at 409–411). No neighbor-changed set.
- **Pin.** A declared database-size option so subset runs print full-database statistics (`main.tex:383–388`). DIAMOND’s pin, when tried, was `--dbsize`.
- **Batched replay.** Records are grouped against the union of their own candidates and stitched in record order. The cost model is `T = αk + βΣ|U_b| + γΣ|B_b||U_b|` (`main.tex:420–434`). Tripwire R4: a pair outside `C_r` refuses.
- **Probes and pads.** Neighbor pad and three random pads (`main.tex:436–442`). The audit samples records and reruns stock (`main.tex:450–455`, bound in the abstract at 96–98).
- **Refuse.** R1–R6. Every refusal runs the stock program in full, so the user still receives the program’s own output (`main.tex:186–187`, `341–342`).
- **DIAMOND neighbor-byte root cause.** Published, with the 16-before / 32-after window in `finger_print.h`, on the **reference** side (`main.tex:742–747`, `773–781`). The measured failure that forced the neighbor pad: pinned replay on 300 proteins lost 6 of 31,377 lines; random pads passed; each lost line was restored by exactly one file-order neighbor (`main.tex:773–780`). A fresh 2,000-protein sample differed in 22 of 227,223 lines and was a safe refusal (`main.tex:786–787`). BLAST+ was refused at contract inference (R1); a pinned pilot was byte-identical and was **not** shipped (`main.tex:792–794`).

**Neighbor-pad purpose, quoted.** The pad does not exist to emit exact DIAMOND output. It exists to detect coupling and refuse:

> “The neighbor pad adds file-order neighbors of every candidate (R5; catches C2 as in DIAMOND” (`main.tex:440–441`).

> “The neighbor pad adds A back, the file-order neighbor of every candidate; B’s line then reappears, the check sees a line change, and TARE refuses (R5). Each of the six lines DIAMOND lost was restored by exactly one such neighbor.” (`main.tex:746–747`).

`research/perf/GROUPING_DESIGN.md:27` records the same contract on a later sample: stock 37,211 rows, replay 37,208, replay not written, labeled SAFE-REFUSE. That refusal is TARE’s, and the grouping note says it is not a Halo result.

Order dependence of DIAMOND was also measured outside the replay wrapper (`tare/pipeline/docs/DIAMOND_ORDER_PROTOCOL.md`). The protocol’s command is already `-k 0`, `--min-score 40`, `--motif-masking 0`, `-b 2.0`, `--comp-based-stats 1`, `--threads 2`, the same 12 columns, **no** `--dbsize` and **no** `--hamming-dist-boundary-check` (`DIAMOND_ORDER_PROTOCOL.md:27`). The paper reports five shuffles of one 2,000-query sample changing 322 of 210,460 lines (`main.tex:783`).

`outline.md:109–112` already concedes the right boundary: not first exact incremental BLAST; not the discovery of DIAMOND’s order or block sensitivity; **not the byte-window root cause**, which TARE published. Anything Halo claims inside that boundary has to be a construction TARE did not ship.

---

## 2. What Halo code and registered results actually do

### Implemented and measured

The maintained update is `halo/update.py`. It parses both releases and the queries, checks identities, selects `Δ ∪ N_rec` via `nrec.selection` (`update.py:86–89`), builds a reference halo around that set, searches the **full** query file against it with `--dbsize` equal to the new release’s letter count (`update.py:99–105`), builds `C_q` from cache hits on stable subjects plus discovery hits on the selected subjects (`update.py:109–120`), builds a two-axis halo (`update.py:125–127`), searches that subset, keeps rows with query in `A` and subject in `U`, counts a tripwire, and renames the provisional m8 only if the tripwire is 0 and the predicates pass (`update.py:145–159`). There is no pad, no sampled audit, and no stock fallback in this file. On failure the status stays `REFUSED` and nothing is published (`update.py:8–10`, `167–169`).

`halo/contract.py:13–19` fixes two option lists, `THETA` and `THETA_NR = THETA + ["--no-ranking"]`. Both are legal (`CONFIGS`). The **default argument** of `update` and of `ri_update.update` is `THETA`, the list **without** `--no-ranking` (`update.py:63`, `ri_update.py:110`). The paper’s guarantee is the other one.

Registered byte-equality, all on Swiss-Prot 2026_01→2026_03 or on constructed derivatives of 2026_03, DIAMOND 2.2.5:

| Record | What matched | Configuration actually used |
|---|---|---|
| Pilot 1 | Halo subset byte-identical on v1’s 31,377-row case; subset alone missed 6; random pad of equal size missed 6 | v1 command, `-k 0`, no `--no-ranking`. Single release, 300 queries (`pilots/pilot1_halo/RESULT.md:19–24`, `PROTOCOL.md:26–31`) |
| Pilot 4 | Pre-registered cross-release run **killed** (2 of 105,900 rows lost). Post-hoc query halo restored them | Same family of flags. Query coupling diagnosed after the kill (`pilot4/RESULT.md:22–57`) |
| Pilot 4b | Both halos: 107,092 lines, tripwire 0. Outcome **INCONCLUSIVE** because the query axis was not exposed. Reference halo was necessary (5 rows). Δ-only also exact on this draw | (`pilot4b/RESULT.md:12–25`) |
| Pilot 4c | Dropping every other query changed 32 lines on 11 queries; restoring neighbors restored output. Halo union **was the whole query file** | Dependence and restoration only (`pilot4c/RESULT.md:12–41`) |
| Pilot 4e | Blocks of four, 16/32 query halo leaving ~25% of Q out: byte-identical on both halves; 9 lines changed without the halo | Two subsets of the **same** 4b query file (`pilot4e/RESULT.md:20–47`) |
| Pilot 4d | Δ = ∅ by construction. Δ-only missed 2 pairs; Δ⁺ missed 0. Pair identity, not a byte-exact replay test | Deletion of every 8th entry (`pilot4d/RESULT.md:14–27, 55–62`) |
| Raw-vs-internal diagnostic | Implication falsified: 20/214 reference, 22/214 query. Focal output rows differed in **0** cases | Pinned flags, no `--no-ranking` (`diagnostics/raw_vs_internal/REPORT.md:72–85`) |
| N_rec evaluation | M = ∅ and byte-identical on 4/4 workloads for the record-level rule **and** for the raw rule | (`nrec/RESULT.md:48–56`) |
| CARC suite | P1 refusals 5/5; P2 multi-block log refused; P4 ties exact; P5 four workloads exact | θ, before θ_nr was required (`carc/osuite/RESULT.md:15–49`) |
| θ_nr qualification | W1–W5 update = θ_nr stock, τ = 0, M = ∅. θ stock = θ_nr stock on all five | Job 14308291 (`carc/nr/RESULT.md:14–30`) |
| CARC benchmark | 10/10 pairs exact, τ = 0, M = ∅. Median ratios **1.224×** (W1) and **1.238×** (W2) | N_rec + θ_nr, exclusive EPYC 7513 (`carc/bench/RESULT.md:17–42`) |
| Validation and Mac benchmark | 5/5 exact, median warm **1.873×** and **1.882×** | **Raw-context** optimized path with a warm manifest, not N_rec, not θ_nr (`validation/PROTOCOL.md:12–16`, `benchmark/RESULT.md:30–38`) |

The indexed publisher `halo/ri_update.py` repeats the same halo, filter, and tripwire and adds a release index. Frontier selection is a second function, default off (`ri_update.py:111–116`).

### Implemented, not in the written paper body

- Contract guards: identity checks, letter bounds, 256 MiB refusal, log checks for one block, double-indexed, unlimited targets (`contract.py:44–110`). `design.tex` is still a TODO, so the paper’s design section does not describe these guards.
- θ_nr as a required configuration. The abstract and discussion do state it (`abstract.tex:13–15`, `discussion.tex:25–38`). The design section does not.
- Release index, provisional publication, `load_completed` (`ri_update.py`, `ri_format.py`). Not in the paper.
- Frontier selector (`halo/frontier.py`), qualified and left opt-in. Not in the paper.
- SIMD batch intervention (177 variants). Discussed as an open O6 residue (`discussion.tex:33–38`), not as a result section.
- The evidence table (`model.tex:248–268`) is the only place the pilots, the diagnostic, N_rec, θ_nr, batching, and CARC are tabulated. The caption’s “one laptop” is false of that table.

### Proposed in `research/DESIGN.md` or the performance notes, not implemented

`research/DESIGN.md:1` is explicit: “for review; nothing implemented,” and the multi-block experiment is “proposed, not run” (`DESIGN.md:226`). That header is about revision 2 of the research design (R1–R4), not a claim that `halo/update.py` does not exist.

- Layout-faithful multi-block replay (fillers, a different `-b`, one invocation so DIAMOND’s own join runs). Section 5 of `DESIGN.md` is the experiment. It has no result file.
- R3a / R3b as paper propositions. They are not in `model.tex`.
- Query grouping at k ∈ {2, 4, 8} (`research/perf/GROUPING_DESIGN.md:1–5`: the note “does not answer” its own question; “No job starts with this document,” line 168). `COMBINED_PERFORMANCE_DESIGN.md:80` lists group planning as “none today.”
- Metadata fusion C2/C3. Adopted only as a future byte-identical change; C1 was rejected (`COMBINED_PERFORMANCE_DESIGN.md:57–61`).
- `--algo 0` for databases at or above 256 MiB. Named as a new configuration that “needs separate qualification” (`DESIGN.md:140–142`). Not in `CONFIGS`.
- Option gate for `-k 25`, BLAST+ `-max_target_seqs`, CBS (`design.tex:33–35`, still a TODO). `CONFIGS` simply does not contain those flags. That is an absence, not a mapped refusal experiment.
- Escalation pads, random pads, and a query-halo audit (`design.tex:26–31`, TODO). Absent from `halo/`.
- `research/THREE_X_ALGORITHM.md:1–3`: “proposed algorithm, not implemented or evaluated.”

### Prose that overclaims, if read without the later caveats

- `outline.md:43–46` and `outline.md:114–115`: the halo makes an unmodified binary print exactly the full-run output, and the radius “can be inferred.” `CLAIM_CHANGES.md:5` withdrew inference. The model says finite probes cannot establish the radius (`model.tex:227–236`).
- `outline.md:42–47`: “the coupling is bounded: it only reaches a fixed number of bytes.” That is hypothesis (L). O1 is open (`PROOF_OBLIGATIONS.md:28`, `discussion.tex:12–13`).
- Pilot 1’s own summary: “Halo replay reproduces the **default** output byte for byte” (`pilot1/RESULT.md:42`). The command is TARE’s `-k 0` command (`pilot1/PROTOCOL.md:25–31`), not DIAMOND’s default `--max-target-seqs 25`, and it has no `--no-ranking`. The abstract now says equality with the default command is an observation (`abstract.tex:13–15`).
- `introduction.tex:18–34` (all TODOs) still lists “proves exact replay,” a refusal map, and an iSeqSearch comparison as the contributions to write. Those sentences are not claims in the compiled sense, because they are red TODOs. They are the outline’s claim list sitting in the paper source. Filling them from `outline.md` would contradict `CLAIM_CHANGES.md` and `PROOF_OBLIGATIONS.md`.
- `nrec/RESULT.md:83–88` is earlier and staler than the CARC classification: it still says output ordering (O5) and block layout (O4) are not established. The discussion later marks O4 enforced and O5 discharged given content fidelity (`discussion.tex:18–24`). Both texts are in the tree.
- `research/frontier/ARGUMENT.md:3`: “Status: prepared, not executed, not qualified.” `carc/frontier/RESULT.md:3` records job 14332666 as `passed=true`. The argument note was not updated after the run.

The abstract (`abstract.tex:11–20`) is the careful text: conditional exactness, (L) and part of the global-dependency obligation open, guarantees aimed at `--no-ranking`, default-command equality observed, raw-residue detection insufficient, N_rec justified only under a layout condition and only on four workloads, probes cannot establish a radius. That paragraph should not be loosened back toward the outline.

---

## 3. Proposition 1: a translation of assumptions, not a usable exactness theorem

`model.tex:193–219` assumes **(D), (G), (L), (O), (R), and (CC)**, then concludes that the filtered halo replay equals `P(Q, E_1)` byte for byte and that τ = 0.

The four proof steps:

1. Every stock row has its subject in `C_q`, by **assuming (CC)**.
2. For every pair in `A × U`, the halo makes raw contexts match; **(R)** upgrades that to internal contexts; **(G)** and **(L)** give equal row bytes.
3. The filter drops halo-only rows. Retained rows match stock by (1) and (2).
4. **(O)** puts those rows in the same order. τ = 0 because a tripwire row would contradict (CC).

Step 2 is the entire empirical content. It says: if the tool’s rows for a pair are determined by the internal window, and the subset preserves that window, the rows match. The halo construction is the file operation that tries to preserve the window. The proposition does not show that DIAMOND’s search is local. It consumes that statement as (L).

`research/DESIGN.md` already downgrades the corresponding claim. Revision 1’s “composition theorem” is restated as a **translation lemma** (`DESIGN.md:16–18`). The honest rating is in the same section:

> “Honest rating: a lemma, not a theorem. Its value is the translation, and the fact that the registered tantan counterexample shows the obvious translation (raw windows) is wrong.” (`DESIGN.md:66–67`)

What the lemma adds, on that page, is that one signature object can drive both invalidation and replay, and that a raw-byte window is the wrong object for tantan (`DESIGN.md:62–67`). `DESIGN.md:223` then says R1, R2, and R3 “are not claimed as novel results.”

### (L)

Written form (`model.tex:51–60`): for subsets of **one** pair of files `(Q, E)`, if internal contexts match the full files, the pair’s rows match the full output. O1 asks for this on the internal representation for **all** inputs at radii (16, 32). Status: **OPEN** (`PROOF_OBLIGATIONS.md:28`: fingerprint radius re-established for AVX2 at `finger_print.h:59–78`; “other boundary reads untraced”). The discussion repeats that (`discussion.tex:12–13`).

`DESIGN.md:37–40` rewrites (L) as something stronger and more honest: locality of **every** stage (seeding, gapped filter, ungapped extension, chaining, banded DP including batching, traceback), and marks it “assume; O1.” The fingerprint is source-traced. The other stages are not.

Lemma 1’s stable-entry case applies (L) **across two releases** (`model.tex:118–121`: rows against `E_0` equal rows against `E_1`). The quantifiers in (L) do not say that. They say subsets of a fixed `(Q, E)`. The cross-release step needs the functional form `DESIGN.md` wrote and `model.tex` did not. That is a gap in the written proof, not a disagreement about the intended meaning.

### (CC)

Lemma 1 (`model.tex:109–122`) derives (CC) from (D), (G), (L), (R), and raw-context sufficiency. Raw-context sufficiency was **falsified** (`REPORT.md:85–86`: 20/214 and 22/214). With `N_rec`, the manuscript says O3 is replaced by layout condition (K) (`model.tex:112–113`, `157–158`). Proposition 1 then **assumes** (CC) again. The replay proof does not produce completeness. `DESIGN.md:47–48` says (CC) “follows from the conclusion below via Lemma 1,” which is the wrong direction if read literally: Lemma 1 is prior, and the replay conclusion uses (CC). The proof sketch underneath (`DESIGN.md:56–60`) is the cleaner order: locality gives equal rows; (CC) supplies the pairs.

On the four N_rec workloads, missing pairs were empty (`nrec/RESULT.md:48–53`). The raw rule had the same empty set. So the evaluation does not show that the lemma’s extra invalidations were required for completeness on those inputs.

### (O)

Proposition 1 assumes it. The later source argument (`carc/O_REPORT.md:112–132`) is: within a query, `Match::cmp_evalue` sorts by e-value, then score, then target block id; across queries, a `ReorderQueue` emits input order; `--max-hsps` default 1 gives one row per pair; the halo subset keeps relative order, so ties between candidates break the same way. The discharge is explicitly **given content fidelity**. P4 exercised ties: 18 groups, 4 of 6 constructed groups shifted between `E_1` and the replay database, output byte-identical (`carc/osuite/RESULT.md:35–41`). That is a test of one ordering case under the single-block contract. It is not a proof that content is faithful, and it does not cover the multi-block join, whose keys are an internal double e-value and the raw score (`DESIGN.md:147–152`).

`nrec/RESULT.md:88` still says output ordering is not established. `discussion.tex:22–24` says it is discharged within the contract given content fidelity. The later text is the one that cites the source and P4. The earlier text was not revised. Neither text discharges (O) without content fidelity, and content fidelity is (L).

### (R)

(R)(i): encoding is per residue; tantan under `--comp-based-stats 1` masks each record separately and reads only that record (`model.tex:65–71`, `REPORT.md:33–46`). That part is the best source argument in the project. `REPORT.md:57` also says tantan’s floating-point behavior across architectures was not traced. `PROOF_OBLIGATIONS.md:29` marks O2 discharged as architecture-independent code. Both sentences are in the tree. A per-record algorithm can still numerically disagree across CPUs; that was not checked.

(R)(ii) is “assumed” in the model (`model.tex:71`) and later “enforced as a contract restriction” (`discussion.tex:18–21`): letter bounds before the search, every progress line must show one query block and reference block 1/1. That makes (K) true of runs that publish. It does not prove DIAMOND uses one block outside the bound. Multi-block is defined to be outside the contract.

The diagnostic’s positive residue (`REPORT.md:108–110`): because masking is per record, a halo of **whole unchanged** neighbor records preserves the fingerprint-visible bytes. Proposition 1 part 2 needs that, plus (L) for every other read. The halo argument is in good shape for the traced fingerprint. It is not an argument that the rest of the search is local.

### (G)

The model’s (G) (`model.tex:47–50`) says every reference-wide quantity is pinned or absent, and then names `--dbsize` and `--min-score` as the reason a row’s existence does not depend on database size. `O_REPORT.md:85–104` is the actual list. Several rows are pinned or locally constant. The adaptive-ranking row was left **OPEN** under θ (`O_REPORT.md:92`). Under θ_nr that one row is discharged by source (`O_REPORT.md:142–148`) and O6 as a whole is still not discharged, because the enumeration is not shown complete and SIMD batching was untraced at the time of that report (`O_REPORT.md:150–155`). After the batch study, batching is “supported by finite tests only” and O6 is still not discharged (`PROOF_OBLIGATIONS.md:60–62`, `discussion.tex:37–38`).

Proposition 1 assumes the strong (G). The wrapper enforces a subset of it.

**O1 remains open** after every later qualification (`PROOF_OBLIGATIONS.md:50`, `63`; `carc/nr/RESULT.md:74`; `carc/frontier/RESULT.md:95`). No result file claims to have closed it.

---

## 4. What the dependency model covers

`N_rec` compares `sigma` (`nrec/nrec.py:24–58`). For entry `i`, the before-region is the `before` stream positions immediately left of its first residue, and the after-region is the `after` positions immediately right of its last residue. Each region is a sequence of segments: file-edge padding (`E`), one separator (`S`), or a slice of a **whole record** named by identity and length (`R`). Short records are walked until the radius is consumed. The serialized signature does not contain masked bytes, scores, or seeds. It contains identities, lengths, slice bounds, separators, and edge widths.

Lemma 2 (`model.tex:146–156`) says: under per-record transform (R)(i) and single-block layout (K), equal signatures imply equal internal before- and after-regions. The next sentence limits the lemma:

> “Lemma 2 covers only the fingerprint’s boundary read. It says nothing about untraced reads, other masking modes or algorithms, multi-block layout, algorithm switching, or output order.” (`model.tex:157–159`)

`sigma`’s `E` segment is emitted only at the ends of the **file** (`nrec.py:41–42`, `50–51`). A block boundary in the middle of a multi-block database is invisible to it. `DESIGN.md:187–191` says recording block-edge flags would be a different signature, and executing a replay that reproduces those edges is an untested plan.

**Untraced or only finitely tested, from the project’s own lists:**

- Gapped-filter loads near target ends, and seed-index composition (`PROOF_OBLIGATIONS.md:63`; `carc/batch/RESULT.md:83`).
- Ungapped extension at delimiters, and `Util::Seq::clip` in the left-most filter (`REPORT.md:55–58`).
- Traceback, chaining, and banded DP beyond the lane-isolation argument (`DESIGN.md:37–40`).
- SIMD batching: lane isolation “argued, not proven” (`carc/batch/RESULT.md:76–81`). 177 variants, 0 focal content changes (`RESULT.md:35–39`). Not exercised: task splitting; shared band wider than the target’s own band on the int8 and reversed paths (`RESULT.md:65–66`; `PROOF_OBLIGATIONS.md:58–59`).
- Per-block capacity limits (`DESIGN.md:157–158`, `182`).
- Adaptive ranking whenever `--no-ranking` is absent (`O_REPORT.md:92`).
- Other masking: SEG, motif masking, query-indexed lazy masking, other sensitivity modes (`REPORT.md:55–58`, `PROOF_OBLIGATIONS.md:10`).
- Tantan numerics across CPUs (`REPORT.md:57`), against the O2 discharge noted above.
- Single-block printing versus the multi-block `join_blocks` path (`DESIGN.md:147–152`).
- Query cuts measured in raw FASTA bytes (`DESIGN.md:137–139`).
- Completeness of the O6 table (`O_REPORT.md:155`).

The dependency model is a fingerprint-window certificate under a single-block layout assumption. The rest of the search is outside it.

---

## 5. What the runtime checks enforce, and what they miss

Publication in the maintained update is `I ∧ A ∧ K ∧ (τ = 0) ∧ completed` (`update.py:66–67`, `154–157`). `PROOF_OBLIGATIONS.md:37–38` says these guards do not establish candidate completeness or bounded locality.

**Tripwire** (`update.py:145–153`; definition `model.tex:187–191`). After rows whose query is outside `A` or whose subject is outside `U` are removed, τ counts remaining rows whose subject is not in that query’s `C_q`. Those rows are kept in the body and the run fails. The model states the miss (`model.tex:221–225`):

- τ > 0 falsifies (CC) or (L) for a pair **inside** `A × U`.
- τ = 0 is not evidence of completeness.
- A missed stock pair whose subject is outside `U`, or whose query is outside `A`, produces no row in the replay and cannot trip τ.

Further misses, from the same design:

- Wrong **bytes** on a pair whose subject **is** in `C_q` do not increment τ. The tripwire is a membership count, not a comparison to stock. Nothing in `update.py` diffs the published m8 against a full run.
- `DESIGN.md:113–114` (R3b sketch): an extra row on a cached subject that stock suppressed fires no tripwire, because the subject is in `C_q`.
- Halo-only hits are dropped before the count (`model.tex:209–211`). That is correct when the retained pairs are faithful. It also deletes the symptom if a halo subject’s hit was the only sign that a context was wrong, unless a retained pair also changes.
- There is no neighbor pad, no random pad, and no audit in `halo/`. TARE’s check compared a padded rerun to the replay and refused on any line change (`tare main.tex:436–441`). Halo’s publisher will ship a wrong body whose pairs all sit in `C_q`.

**`--no-ranking`.** In source it makes the ranking chunk the whole target list, so extension is one pass and the early-stop test is not reached (`O_REPORT.md:142–148`, citing `extend.cpp:117–118`). The qualification showed one chunk and zero early stops under θ_nr on W1, W2, and W5 (`carc/nr/RESULT.md:33–48`). That discharges the ranking **item** inside θ_nr. It does not discharge O6 (`carc/nr/RESULT.md:71–73`). It does not apply to the default argument of `update`, which is `THETA`.

What the flag buys in practice on the tested inputs is small. θ and θ_nr stock outputs were byte-identical on W1–W5 (`carc/nr/RESULT.md:28–30`). The early stop did execute under θ: 1 of 960 W1 queries, 288 seeded targets left unextended, and the output still matched θ_nr (`RESULT.md:44–46`). The targeted W5 control reached the multi-chunk path (38 of 60 queries) and stopped early **zero** times (`RESULT.md:42–43`). So the configuration change is motivated by a source dependence that, on these workloads, did not move a byte.

**Single-block checks.** Before the search, reference letters must lie in `(0, 2×10^9]` and query letters must be **strictly** under `2×10^9` (`contract.py:68–76`). After the search, every progress line must be query block 1 and reference block 1/1, algorithm Double-indexed, block size 2×10^9, targets unlimited (`contract.py:85–109`). P2 forced `-b 0.0002` and the log check refused two query blocks and five reference blocks (`carc/osuite/RESULT.md:23–25`). That is a real detector for a log that admits multiple blocks.

What it does not buy:

- The query bound is a sum of **sequence lengths** (`update.py:93`, `99`, `133`). `DESIGN.md:137–139` says DIAMOND cuts query blocks on **raw FASTA bytes**, headers included. A query file can pass the letter check and still be split on bytes. The qualified query files are about a thousand proteins, so this hole was not exercised.
- The check trusts DIAMOND’s progress lines. Together with the letter bound it is a reasonable single-block gate for Swiss-Prot. `DESIGN.md:133–134` says the log’s “/n” is `ceil(letters / c)`, not the greedy block count, and is not a reliable count when those differ. That warning is about using the log to **reproduce** cuts. It is not a claim that the 1/1 check failed on the qualified runs. Every qualified stock and subset log cited in `nrec/RESULT.md:18` and `carc/bench/RESULT.md:24–25` reported one block.
- It does not make a multi-block run exact. It refuses it.

**256 MiB refusal.** `contract.py:21`, `77–79`: if database letters are at least `256 * 2^20` = 268,435,456, refuse, because automatic `--algo` uses actual letters, not `--dbsize`. The control ran: a 417,500,417-letter database was Query-indexed both with θ and with θ plus `--dbsize 209017843` (`carc/osuite/RESULT.md:27–30`). Swiss-Prot 2026_03 is 209,017,843 letters (`pilot1/PROTOCOL.md:22`), so it passes, with about 59 million letters of room under the cutoff.

What the refusal buys: published runs stay on the double-indexed, eager-tantan path that was read. What it costs: any database at or above the cutoff is out of contract, including the databases that would make a 20-second Swiss-Prot search an uninteresting special case. `--algo 0` is not a qualified substitute (`DESIGN.md:140–142`).

---

## 6. Exact output order under subset execution

**Proved, conditionally.** Given identical row content, one block, and the subset preserving the relative order of queries and of subjects, `O_REPORT.md:118–128` concludes that DIAMOND’s total order reproduces stock order. The halo writer emits original index order (`update.py:95`, `127–131`). Relative order of `U` is preserved by construction. Tie-break by target block id then agrees, because block id follows file order inside one block.

**Tested.** Byte-identical outputs in the exact runs, which include order. One registered tie case (P4, above). The batch study separately reported 0 ordering violations, with the explicit limit that printed-value rounding limits the check (`carc/batch/RESULT.md:41–42`).

**Not proved.** Content fidelity, which is (L). Order of a multi-block merge: `join_blocks` uses an internal double e-value and the raw score; the 12-column output has e-value to 3 significant digits and no raw score (`DESIGN.md:147–152`, `166`). Single-block and joined printing are “not yet shown to be byte-equivalent” (`DESIGN.md:151–152`). `nrec/RESULT.md:88` still lists O5 as open; the later discharge does not delete that sentence.

Subset execution has been shown to preserve order on the tested single-block inputs when the bytes already matched. It has not been shown to preserve order because the bytes must match.

---

## 7. Is `N_rec` more than conservative invalidation?

No, not as an algorithm. It is record-granularity invalidation of a fixed syntactic window.

`sigma` marks a stable entry changed when the identities or lengths of records overlapping its 16-before / 32-after reach differ, including short records walked transitively (`nrec.py:24–58`, `model.tex:138–145`). `N ⊆ N_rec` because the raw context is a rendering of the same segments (`model.tex:144–145`). That inclusion was checked on three transitions, with `N_raw \ N_rec` empty (`nrec/RESULT.md:23–30`).

`DESIGN.md:69–84` withdraws “minimal under opacity.” The replacement is a read-set remark: for an **unknown** length-preserving per-record transform, any sound invalidator must drop an entry whose overlapping identity changed, because some transform could push that change into the window. The same paragraph says this is not semantic minimality for DIAMOND’s fixed tantan. A byte can be read and not affect output. `REPORT.md:125` already offered the simpler superset: treat every entry adjacent to a changed or removed record as changed.

The part that is real, and that a generic “hash the records you read” slogan does not by itself supply, is the **negative** result: comparing raw residues in the window is the wrong read set when the neighbor is masked by a whole-record algorithm. That is established for this configuration (`REPORT.md:48–53`, `85–86`). Lemma 2 is the corresponding repair, and it is conditional on (R)(i) and (K), and only for the fingerprint window (`model.tex:157–159`).

**Did the defect change any real output?** The project’s own answer is no, on the inputs it ran.

- Diagnostic: 0 focal records had their own bytes changed; 0 focal output rows differed (`REPORT.md:83–84`). “Fingerprint differences do not always flip the stage-1 decision” (`REPORT.md:91`).
- N_rec evaluation: raw and record-level outputs were both byte-identical to stock on W1–W4, and both had `M = ∅` (`nrec/RESULT.md:48–56`). The real release grew `|Δ⁺|` from 16,285 to 27,094 and discovery letters by 27%, with **no new candidate pairs** (`nrec/RESULT.md:63–64`).
- `CLAIM_CHANGES.md:39` and `nrec/RESULT.md:56` both forbid reading that as “the repair is unnecessary.” That prohibition is correct. It also means the paper does not have an output-level example in which raw-window selection lost a hit. The 20/214 and 22/214 figures are internal-byte counterexamples. They are not annotation changes.

W4 was the masking counterexample set, and still no focal output differed (`nrec/RESULT.md:56`). The cases were not redesigned to force an output difference.

---

## 8. Frontier selection

`halo/frontier.py:1–11` and `research/frontier/ARGUMENT.md:3–5` describe the same object: `select_sets` remains the oracle; `select_sets_frontier` calls `nrec.sigma` only for retained entries that are not interior to a certifying run of unchanged identities, equal lengths, and consecutive old positions. Interior means the 16/32 window lies inside the run (`frontier.py:25–33`). The claimed equality is `N_rec^frontier = N_rec^full`, not a new changed-set (`ARGUMENT.md:9–22`). `ARGUMENT.md:26` says it is not a new selection rule.

This is a domain-specific skip. The certificate is “this run’s window only touches records whose identities and lengths match, in the same order,” which is exactly when `sigma` cannot differ. High churn empties the optimization: “High churn can put every retained entry on the frontier. Nothing here is a sublinear or 3× claim.” (`frontier.py:10–11`). If every retained entry is its own run, the signature work matches the full selector (`ARGUMENT.md:29`).

**Qualified, on the project’s own terms.** Job 14332666, commit `91c4642`, shared EPYC node, `passed=true` (`carc/frontier/RESULT.md:3–15`). Phase A: Δ, removed, and `N_rec` matched (10,239 / 9,118 / 16,855); frontier `sigma` calls 33,730 against full 1,131,018 (`RESULT.md:43–55`). Phase B: three publishers, including `halo.update`, produced the same m8 SHA-256 `4a2dc9c1…`, tripwire 0, 107,092 candidate pairs (`RESULT.md:57–65`).

**End-to-end speedup: not shown.** One shared-node run (`RESULT.md:67–91`):

| Arm | Selection stage (s) | Complete wall (s) |
|---|---:|---:|
| Frontier indexed | 0.484 | 17.035 |
| Full indexed | 1.813 | 16.457 |
| `halo.update` | — | 17.755 |

The selector gap is about 1.33 s. The frontier update’s complete wall was **longer**. `RESULT.md:99–101` leaves frontier opt-in and says this qualification does not justify the maintained path. `COMBINED_PERFORMANCE_DESIGN.md:51–53` repeats that the two facts are not an end-to-end benefit and not an end-to-end harm. `ARGUMENT.md:3` still says the work was not qualified. The result file wins on the fact of the run; the argument file’s header is stale.

`selection="full"` remains the default (`ri_update.py:111`, `COMBINED_PERFORMANCE_DESIGN.md:19`).

---

## 9. Grouping, batching, and the 3× target

TARE already batches. The planner sorts records by rarest candidate, then candidate id, then input position, cuts equal chunks, searches each chunk against its own candidate union, and merges in input order (`GROUPING_DESIGN.md:9–27`, matching `tare main.tex:420–434`). DIAMOND was refused on that path because the neighbor pad fired (37,211 vs 37,208). Halo grouping, as specified, would reuse **only the sort key**, not `plan_batches`, and would add the current query and reference halos inside each group (`COMBINED_PERFORMANCE_DESIGN.md:89–103`). That is an adaptation of TARE’s batcher to a tool TARE refused. It is not a new batching algorithm, and it is not implemented (`COMBINED_PERFORMANCE_DESIGN.md:80`: “Group planning | none today”).

No grouped-replay measurement exists. `GROUPING_DESIGN.md:45` says P3’s numbers are not grouped-replay measurements. The rejection rule for a future run is written; the run is not.

**3× is not established.** The number 7.308 s is `21.924 / 3`, taken from one historical stock wall (`COMBINED_PERFORMANCE_DESIGN.md:47`). It is a planning target. `research/THREE_X_ALGORITHM.md:1–11` proposes routes to `T_update ≤ T_full / 3 ≈ 7.30 s` and says the algorithm is not implemented. The later combined note says the optimizations it is willing to allow do not have a path to that target on the measured repetition (`COMBINED_PERFORMANCE_DESIGN.md:123–133`, `184–188`).

The Mac “ceiling roughly 3×” sentence (`benchmark/RESULT.md:77–78`) is about a different system: raw-context `N`, warm manifest, θ with ranking, laptop, search 6.2 s of about 10.1 s. `CLAIM_CHANGES.md:39` and `carc/bench/PROTOCOL.md:7–8` both say that 1.88× does not transfer to N_rec + θ_nr.

**The registered CARC benchmark** (`carc/bench/RESULT.md`, job 14309142, exclusive EPYC 7513, registration `3c3566e`):

- Method: maintained `halo/update.py` with `theta=THETA_NR`, N_rec, two-axis 16/32 halos, no manifest (`PROTOCOL.md:17–22`).
- Workload: Swiss-Prot 2026_01→2026_03, two 1,000-query sets (pilot 4b’s queries and the validation queries). The result file’s own note (`RESULT.md:96`): `W2_heldout` is a frozen name; under the protocol both sets are development data, not held out. Page cache was not purged (`PROTOCOL.md:34–35`). No cold-cache claim.
- Five pairs per set, frozen order, all 10 updates byte-identical to θ_nr stock, τ = 0, M = ∅ (`RESULT.md:17–25`).
- Median `T_F / T_U`: **1.224** on W1 (range 1.223–1.238) and **1.238** on W2 (range 1.232–1.246) (`RESULT.md:41–42`). `evaluation.tex:22–23` repeats 1.224× and 1.238×, with `T_F ≈ 21.9 s` and `T_U ≈ 17.6–18.0 s`. Pair-0 W1 in the table is 22.281 s versus 18.001 s (`RESULT.md:30`).
- Stock search on those pairs is about 19.1 s of a ~21.9 s full run. The update’s two searches are 6.37 s (W1 pair 0) and 6.19 s (W2 pair 0) (`RESULT.md:55–65`). The result text’s summary (`RESULT.md:69–71`): searches are about 36% of `T_U` (6.3 s against 19.1 s); about 9.8 s is Python on the full releases (parse, identity checks, signature diff). That 9.8 s is the sum of the three Python stages in the same table (3.16 + 2.53 + 4.08 on W1).
- Cache fill, not in the ratio: 24.4 s (W1) and 24.1 s (W2), each a θ_nr stock search of the queries against 2026_01 (`RESULT.md:48–50`).
- Storage: full-run directory 1.2 GB, update directory 226 MB, cache fill 296 MB (`RESULT.md:92–93`). Python RSS about 1.74 GB. DIAMOND child peaks were **not** measured; the recorded child maxima include memory inherited at fork (`RESULT.md:82–91`). No DIAMOND memory claim.

A search-only ratio near 19.1 / 6.3 is visible in those columns. The registered end-to-end ratio is 1.22–1.24×. `COMBINED_PERFORMANCE_DESIGN.md:49` says setting replay search to zero on the P3 median repetition still leaves 11.618 s, which is already above 7.308 s. Grouping cannot delete the candidate subjects. P3’s replay FASTA is 92,582 entries, of which 75,284 are candidate subjects and 17,298 are the halo (`carc/perf/P3_RESULT.md:81`). The same split is in the benchmark (`carc/bench/RESULT.md:77–78`). Most of the replay database is the cached hit set, not the changed neighborhood.

---

## 10. Layout-faithful multi-block replay

`DESIGN.md:128–191` is a feasibility reading of DIAMOND 2.2.5 `6dc5717` under θ_nr and `-k 0`. It is not an implementation and not a result. The decisive experiment is “proposed, not run” (`DESIGN.md:226`). The decision section says feasibility is unknown and the plan introduces explicit layout deviations (`DESIGN.md:294–300`).

What would have to be true, on that document’s own list (`DESIGN.md:160–170`):

- Stock reference cuts for `E_1` are a deterministic function of the length sequence and `-b`, and a diagnostic build confirms them. The production log’s “/n” is not that count (`DESIGN.md:133–134`, `163`).
- A smaller replay can reproduce **edge status**, not cut positions, by changing `-b` and inserting filler records. Both are deviations from θ. Filler neutrality (“all `X` produces no seeds and no hits”) is “unverified in source” (`DESIGN.md:164`).
- One replay group must not span both edges of a stock block, or the run is `INFEASIBLE_LAYOUT` (`DESIGN.md:259`).
- The replay must be **one** multi-block invocation so DIAMOND’s join sees the internal keys. Separate per-block runs use a different printing path (`DESIGN.md:176–178`).
- Single-block direct printing and joined printing are not shown to be byte-equivalent (`DESIGN.md:151–152`). The experiment is supposed to stay on the join path and not rely on that equivalence (`DESIGN.md:168`).
- Per-block capacity limits were not traced (`DESIGN.md:157–158`).
- Query files stay inside one query block. Large query sets “depend on header bytes” and are out of scope (`DESIGN.md:169`).
- The wrapper cannot verify edge placement from production logs (`DESIGN.md:170`, `184–185`).

`DESIGN.md:137–139` already flags the query-cut fact the single-block checker does not implement: cuts are counted in raw FASTA bytes, headers included, at minichunk granularity. `DESIGN.md:147–152` flags the two printing paths. `DESIGN.md:133–134` flags the log’s block count. Those three are open inside the feasibility note. They are not residual doubts about a passed experiment. There is no experiment.

The fallback the same note already accepts if the experiment fails: “a single-block-scope paper: Swiss-Prot-size databases, refusal above that” (`DESIGN.md:292`). That is the scope the qualified system already has.

---

## 11. A third tool

There is no third tool with a distinct mechanism in this tree.

BLAST+ status is unchanged from TARE. TARE refused it at contract inference because an unpinned probe row fit no column rule; a pinned pilot was byte-identical and was not moved under the pin (`tare main.tex:787–794`). Halo’s outline still lists BLAST+ CBS and `-max_target_seqs` as open (`outline.md:203–205`, `254–260`). `design.tex:35` says “CBS pending” inside a TODO. No BLAST+ result file, protocol, or code path exists under `halo/`, `pilots/`, `carc/`, or `nrec/`. `CONFIGS` is DIAMOND-only (`contract.py:13–19`).

MMseqs appears as a question in `outline.md:212–213` (“MMseqs2 prefilter?”) and as clustering-update prior art in `novelty_check.md:69–70`. No MMseqs run, contract, or refusal map is in the Halo results.

`research/THIRD_PAPER_DIRECTION.md:3–5` (draft) proposes exact incremental maintenance of a **pipeline** of unmodified tools across changing intermediate inputs. It says “proposed design and pilots, not an implemented system or an established novelty claim.” `research/THIRD_PAPER_LITERATURE.md:3` says it is “a first-pass novelty screen, not a systematic review.” Repeating the Halo method on another binary would be a second data point for the same contract pattern. It would not be a new mechanism. The draft’s own nearest neighbor is GeStore, which already builds incremental inputs for unmodified genomics tools (`THIRD_PAPER_LITERATURE.md:22–30`). That comparison is unresolved in the draft, and it is not a Halo result.

---

## 12. Practical significance

**Byte equality versus hit agreement.** Halo’s exactness predicate is ordered bytes of a 12-column m8, including numeric formatting (`model.tex:19–22`). That is stronger than iBLAST’s hit and E-value match, and `DESIGN.md:194–205` is right to say so: iBLAST is growth-only and deliberately reports additional hits that NCBI BLAST’s pruning drops; iSeqSearch reports “nearly identical” results. TARE already measured iSeqSearch at 407 of 31,377 shared lines byte-identical and 133 hits to deleted sequences (`tare main.tex:165–167`). Halo does not add a new iSeqSearch measurement. Q5 is a TODO (`evaluation.tex:35–36`).

The byte predicate is also brittle in a way the hit predicate is not. `DESIGN.md:166` notes that the 12-column e-value is printed to 3 significant digits and the raw score is absent. A method that matched hits and scores could still fail Halo’s predicate on formatting, and a method that matched printed bytes could still hide an internal score difference the join would have used. On the qualified single-block path the printed bytes are the contract, so this is a caveat about comparing systems, not a failed Halo run.

**Does the qualified command preserve the motivating workflow?** The qualified flags are in section 14. They are not DIAMOND’s default invocation.

- `-k 0` asks for unlimited targets. `check_log` requires the log line “unlimited” (`contract.py:106–107`). Outline and the background TODO both say DIAMOND’s default is `--max-target-seqs 25` (`outline.md:137–138`, `background.tex:11–12`). TARE’s DIAMOND runs already used `-k 0` (`DIAMOND_ORDER_PROTOCOL.md:27`, `outline.md:62–63`). Halo’s exactness results reproduce that command, plus, for the guarantee, `--no-ranking`.
- `-k 25` is not a registered refusal test. It is simply not in `CONFIGS`. Q4, which was supposed to compare `-k 25` with `-k 0`, is a TODO (`evaluation.tex:31–33`).
- `--no-ranking` is not part of the motivating command. On W1–W5 it did not change stock output (`carc/nr/RESULT.md:28–30`). The guarantee does not cover the command without it (`abstract.tex:13–15`).
- Single block and `< 256 MiB` exclude nr-scale and UniRef-scale databases. Swiss-Prot fits (209,017,843 letters). The outline’s reason to care was that TARE’s refusal forces a full rerun “for the most-used tool” (`outline.md:125–127`). The qualified system refuses the database sizes at which that rerun is expensive, and on the database size it allows, the measured saving is about four seconds on a ~22 s run (`carc/bench/RESULT.md:30`: 22.281 s versus 18.001 s on W1 pair 0; the reported medians are the ratios 1.224 and 1.238).
- Threads are fixed at 2 for `blastp`. `makedb` uses 8 (`carc/bench/PROTOCOL.md:19–20`). A pipeline that uses a different thread count is a different θ, and O8 is finite tests only.

**Boundary-check flag.** `outline.md:49–61`: v1’s option sweep found `--hamming-dist-boundary-check` makes subset replay match the full database **by changing the output**, dropping 40 of 31,377 default rows, including the 6 the subset lost. No tested option kept the unmodified output and made the subset exact. Pilot 1 remeasured the flag: 40 rows missing from the unmodified output (`pilot1/RESULT.md:25`, `53–54`). The outline says reviewers will raise “TARE plus this flag” and that the evaluation must include it. That baseline is not in `evaluation.tex`. The written evaluation has the CARC timing paragraph and TODOs. Halo’s reply, if it stays at Swiss-Prot and `-k 0`, is that the flag’s output is a different command. That reply is available from pilot 1. It has not been turned into a speed comparison, and it does not answer the question for `-k 25` or for a database above 256 MiB.

**Costs the results do state.**

- Cache fill is a full old-release search: ~24 s on CARC, outside `s_i` (`carc/bench/RESULT.md:48–50`). The Mac manifest was 48.3 MB and 2.28–2.45 s to build (`benchmark/RESULT.md:47–52`); that manifest is the raw-context path.
- The release index on the qualified new release is 36,900,867 bytes (`carc/frontier/RESULT.md:63`).
- Update process RSS is about 1.74 GB because both releases are held in memory (`carc/bench/RESULT.md:83–84`). N_rec’s earlier single runs were about 2.0–2.2 GiB (`nrec/RESULT.md:68`).
- Refusal does not return stock. TARE’s refusal does (`tare main.tex:186–187`). Halo’s refusal leaves the caller with no m8 (`update.py:152–169`).
- Discovery still searches every query against `Δ⁺ ∪ halo` (`update.py:103–105`). On the real release that database is 42,417 entries (`carc/bench/RESULT.md:76`). Replay then searches 92,582 entries (W1) because `U` is 75,284 cached subjects (`RESULT.md:77`).

**Swiss-Prot scale.** One release pair. 575,748 entries, 209,017,843 letters. `f_Δ = 10,239 / 575,748 = 1.78%` (`pilot4/RESULT.md:14`). Record-level `Δ⁺` is 27,094 entries, 4.7% of the new release (`nrec/RESULT.md:28`). The replay subject count is much larger than `Δ⁺` because cached hits on stable entries dominate. `evaluation.tex:25–26` says the timing “does not transfer” beyond this database, this release pair, and this machine, and that larger databases are outside the contract (`evaluation.tex:29`).

**High churn, as stated.** Pilot 4d’s every-8th-entry deletion made 113,628 of 503,780 retained entries neighbor-changed (22.6%) and a discovery database of 242,386 entries, 48% of `E_1` (`pilot4d/RESULT.md:16`, `47–54`). That pilot did not time a full update against stock. On CARC, the same deletion workload’s θ_nr update wall was 26.2 s, against a stock **search** wall of 16.7 s (θ) or 17.9 s (θ_nr) (`carc/nr/RESULT.md:19`, `55–56`). Those are single runs, not a paired benchmark, and the stock figure is search wall rather than `T_F`. They are not evidence that the update stays ahead when many neighborhoods change. `frontier.py:10–11` states the matching selector fact: high churn puts every retained entry on the frontier. No result file states a high-churn speedup.

---

## 13. Top-k

Do not treat top-k as impossible. `DESIGN.md:20` **withdraws** “adaptive / top-k selection makes exact bounded replay impossible.” The counterexample given there is ordinary: if pairwise scores are fixed and the tie order is total, `TopK(E) ⊆ C ⊆ E` implies `TopK(C) = TopK(E)`.

Two replacements, both rated minor, neither in the manuscript:

**R3a, final truncation after alignment** (`DESIGN.md:87–97`). If every candidate is aligned, scores are fixed, and the cache keeps the old top-`K'` with `K' ≥ k + d_q` (`d_q` = deleted or changed members of that list), the new top-k sits in the surviving cache plus discovery on `Δ⁺`. The sketch’s reason is rank displacement: at most `d_q` better elements disappeared. iBLAST’s 2k rule is the growth-only special case, acknowledged in the same paragraph. This is a lemma about tools that truncate **after** full alignment. It is not a theorem about DIAMOND. The sketch also assumes scores do not depend on neighbors. Halo’s own neighbor results say scores, or at least which seeds pass, can depend on neighbors (pilot 4d’s two new pairs). R3a does not carry that hypothesis. Halo’s qualified command sets `-k 0`, so this lemma is not what the measured system uses.

**R3b, pre-alignment pruning** (`DESIGN.md:99–126`). Tool class: seeded targets are ranked by an ungapped score, extended in chunks, and extension can stop when a score-drop rule fires. Wrapper class: black box, subsets no larger than `g(|Δ⁺| + Σ|C_q|)`, cannot see seeded targets that produced no hit. Claim: for every such `g` and wrapper, **there exists a chunk size** and an instance with `|Δ⁺|` and `|C_q|` constant where the wrapper’s output differs from stock, and the tripwire stays silent because the false row’s subject is in `C_q`.

That is a sketch about a class, not a proof about DIAMOND 2.2.5.

- The quantifiers choose the chunk size (`DESIGN.md:106–108`). DIAMOND’s chunk is 400, not chosen by the adversary (`O_REPORT.md:92`, after the overflow claim was retracted).
- Step 1 says “place `m > g` hitless targets ahead of `e`” (`DESIGN.md:110–111`). For a fixed chunk `c`, the first chunk is hitless only if those targets occupy the chunk, so `m` has to cover `c`, not only `g`. The sketch does not say that. If `c` is existential and can be 1, the written `m > g` is enough for the class and still not an instance of DIAMOND.
- No input is exhibited. The observed early stop (1 of 960 queries, 288 targets unextended) is explicitly “not an output-changing counterexample” (`DESIGN.md:121–122`).
- The construction treats ungapped rank as independent of file neighbors. The fingerprint work says the stage-1 decision can depend on neighbors. The sketch does not reconcile those.
- `DESIGN.md:122–126` rates the proposition minor and says to drop it if reviewers call it folklore. The useful residue is narrower: under ranking, a cached subject can be printed by a subset and suppressed by the full database, and τ does not see it. That is why `--no-ranking` is in the contract. It is not a general impossibility of top-k replay. R3a is the positive statement for truncation that happens after alignment.

---

## 14. Configuration that was actually qualified

From `halo/contract.py:13–18` and `carc/bench/PROTOCOL.md:17–20`. Not from memory.

`THETA` / θ_CARC, every stock, discovery, and replay invocation:

```
--min-score 40
-k 0
--motif-masking 0
-b 2.0
--comp-based-stats 1
--threads 2
--outfmt 6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore
```

`THETA_NR` is that list plus `--no-ranking`.

Subset searches add `--dbsize` equal to the letter count of the **new** release, not the subset (`update.py:104`, `138`; `carc/bench/PROTOCOL.md:19`). `makedb` uses `--threads 8` (`PROTOCOL.md:19–20`). That thread count is not part of `THETA`.

The CARC benchmark, the θ_nr qualification (W1–W5), and the discussion’s guarantee are **θ_nr**. The CARC suite P1–P5 and the Mac pilots, validation, and 1.88× benchmark are **θ**, without `--no-ranking`. The code default is θ (`update.py:63`).

Also required by the publisher, though they are not argv flags: unique identifiers equal to DIAMOND’s printed id; unique entry hashes within a release; reference letters in `(0, 2×10^9]` and strictly under 268,435,456; query sequence-letters strictly under `2×10^9`; every progress line showing query block 1, reference block 1/1, `Algorithm: Double-indexed`, block size 2000000000, targets unlimited (`contract.py:44–110`). Radii are the constants `B, A = 16, 32` (`update.py:31`).

Binary on the CARC results: SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`, DIAMOND 2.2.5 commit `6dc5717`, gcc 13.3, AVX2 path observed (`carc/bench/PROTOCOL.md:15–16`, `carc/O_REPORT.md:9–18`). The Mac pilots used a different binary (`pilot1/RESULT.md:8–10`).

Not qualified: `-k 25`, `--top`, `--algo 0`, `--hamming-dist-boundary-check`, any block size other than 2.0 as a **passing** configuration (0.0002 was a refusal control), BLAST+, MMseqs, more than two threads for `blastp`, databases at or above 256 MiB, multi-block replay, any release pair other than Swiss-Prot 2026_01→2026_03 and the constructed edits of 2026_03.

---

## Implemented, proposed, observed, unsupported

| Statement | Class |
|---|---|
| TARE already diffs entries, pins `--dbsize`, replays candidates, batches on HMMER, pads, audits, and refuses DIAMOND because the fingerprint reads the neighbor. The pad’s job is to detect and refuse. | Published (`tare main.tex:196–202`, `420–447`, `742–747`) |
| Two-axis halo replay under the flag list in section 14, filter `A × U`, tripwire, N_rec selection, single-block and 256 MiB guards | Implemented. Byte-equal to the matching stock on the registered workloads cited in section 2 |
| Proposition 1 | Conditional bookkeeping under (D)(G)(L)(O)(R)(CC). `DESIGN.md` calls the analogous statement a translation lemma and declines to claim it as a result |
| (L) for the whole search at (16, 32) | Open assumption (O1). Fingerprint radius is source-traced for the AVX2 and NEON loads. Other reads are not |
| Lemma 2 / `N_rec` | Proved only for the fingerprint window under (R)(i) and single-block (K). Measured superset of raw `N` on three transitions |
| Raw-window invalidation is false for tantan | Established at the internal-byte level (20/214, 22/214). No output change on the focal rows or on W1–W4 |
| O5 order | Source argument given content fidelity, plus one tie test. Stale `nrec/RESULT.md:88` still says not established |
| Ranking dependence removed by `--no-ranking` | Source plus a production probe and the θ_nr qualification. O6 as a whole not discharged |
| θ and θ_nr print the same bytes | Observation on W1–W5, not a guarantee. Early stop executed once and did not change that output |
| SIMD lane isolation | 177 variants, no focal change. Argued, not proved. Some mechanisms unexercised |
| Frontier selector equals full `N_rec` and the qualified m8 | Qualified once (job 14332666). Opt-in. Complete wall not improved (17.035 s vs 16.457 s) |
| CARC end-to-end speedup 1.224× and 1.238× | Observation on one exclusive node, two already-used 1,000-query sets, N_rec + θ_nr, cache not purged. In `evaluation.tex:17–28` |
| Mac 1.882× / validation 1.873× | Observation on the raw-context warm-manifest path under θ. Different method |
| End-to-end ≥ 3× | Not established. `THREE_X_ALGORITHM.md` proposes it. `COMBINED_PERFORMANCE_DESIGN.md` says the allowed cuts do not reach 7.308 s on the P3 repetition |
| Grouped replay, metadata fusion, `--algo 0`, multi-block fillers | Proposed. Not implemented. No job result |
| Radius inference, option-gate experiments, BLAST+ CBS, iSeqSearch rerun, pads, audit | Outline or TODOs. Not in `halo/update.py` |
| “The halo radius can be inferred,” “the coupling only reaches a fixed number of bytes,” “proves exact replay” as an unconditional claim | Unsupported relative to O1 and to `CLAIM_CHANGES.md`. Still present as outline text and as paper TODOs |
| Evidence-table caption “one laptop” | Unsupported by the table’s own CARC rows (`model.tex:246`) |
| A third search tool, or a pipeline composition theorem | Drafts only (`THIRD_PAPER_*`). No implementation |

---

## Three objections

### 1. The exactness proof assumes the fact it would have to establish

**Objection.** Proposition 1 is true if (L) is true, and (L) is the claim that DIAMOND’s rows for a pair depend only on a (16, 32) internal window. O1 is open. Lemma 2 covers the fingerprint read only. The cross-release half of Lemma 1 uses (L) on two different databases, which the written quantifiers do not state.

**What partially answers it.** The fingerprint load is the same 48 bytes on NEON, SSE, and AVX2 (`REPORT.md:12–18`, `O_REPORT.md:19–22`). Per-record tantan is source-established, so whole-record halos preserve masked neighbor bytes for that stage (`REPORT.md:108–110`). Under θ_nr, on the qualified single-block Swiss-Prot workloads, the filtered replay matched stock in ordered bytes, with τ = 0 and M = ∅ (section 2). Query-side dependence is real on the reused 4b query file (pilots 4, 4c, 4e), and a reference halo was necessary in pilots 1 and 4b. Those are finite exactness results. The abstract already calls them conditional.

**Remaining gap.** No source argument covers gapped filter, extension, chaining, DP, traceback, or seed-index composition. Batching is a finite test. Ranking is removed only by changing the command. A finite pile of byte-identical m8 files does not discharge (L); the model says so (`model.tex:232–236`), and the pilots that saw the coupling saw it in 0–2 of 1,000 queries under natural selection (`discussion.tex:46–47`). The proposition does not reduce that gap. It packages it.

### 2. The qualified system does not serve the workflow that would make the result matter, and the measured speedup is 1.22–1.24×

**Objection.** The contract requires `-k 0`, two threads, one block, under 256 MiB, and, for the guarantee, `--no-ranking`. The registered end-to-end ratio on Swiss-Prot is 1.224× and 1.238×. About 9.8 s of a ~17.6–18.0 s update is whole-release Python; the two searches are ~6.3 s against ~19.1 s of stock search. Zeroing replay search on the P3 median repetition still leaves 11.618 s, above the 7.308 s planning target. The replay database is mostly cached subjects (75,284 of 92,582).

**What partially answers it.** On this release pair the edit rate is low (1.78% strict edits; 4.7% after `N_rec`), the output matched, and the search portion did shrink. `--dbsize` is doing the job TARE already used it for: subset E-values can match full-database E-values when the tool honors it. The 256 MiB refusal is a real bugfix relative to “pin `--dbsize` and hope,” because the 417,500,417-letter control switched to query-indexed anyway. Cache fill, index size, and the memory-measurement defect are disclosed in `carc/bench/RESULT.md`. The evaluation paragraph does not claim more than this database and this machine (`evaluation.tex:25–28`).

**Remaining gap.** The motivating text is a full rerun of DIAMOND on the databases metagenomic pipelines actually search. Those databases sit above the refusal line, and the default target cap is a different command that was never run. The boundary-check flag remains an unbenchmarked alternative that changes 40 rows and then allows ordinary subset replay of **that** output (`outline.md:49–61`, `pilot1/RESULT.md:25`). Absolute time saved on the qualified workload is on the order of the W1 pair-0 gap, 22.281 − 18.001 = 4.28 s, after a ~24 s cache fill that is not in the ratio. No payback is reported. A 1.23× wrapper that refuses the scale where search dominates, and that spends most of its own time parsing and hashing the full FASTA, is an engineering result about a 22-second command.

### 3. The safety net is weaker than TARE’s, and the two defects used to justify the new machinery did not move output

**Objection.** TARE refuses when a padded rerun changes a line, and the user receives a full stock run. Halo publishes when τ = 0. τ misses missed pairs outside `U`, misses wrong bytes on pairs inside `C_q`, and misses the R3b false positive. There is no audit. The raw-context bug changed internal fingerprint bytes in 20/214 and 22/214 constructed cases and changed 0 focal outputs; on the real release, `N_rec` added 10,809 entries and 0 candidate pairs, and the raw rule was also exact. Ranking’s early stop ran once and changed 0 bytes. `--no-ranking` and `N_rec` are source repairs for failures the evaluation did not see in the output.

**What partially answers it.** The internal-byte counterexamples are registered, controls passed, and the source explanation (whole-record tantan) is specific (`REPORT.md:33–53`). Shipping the raw rule would have left Lemma 1’s hypothesis false, which the authors documented instead of patching the proof. The tripwire’s limits are written down (`model.tex:221–225`), which is better than a silent filter. θ_nr’s removal of the early stop is a one-line source fact, confirmed by the probe (chunk 400 versus the target count). Pilot 4d shows that a constructed deletion can create two hits Δ-only selection misses. Identity checks refuse duplicates before any search (P1, 7/7).

**Remaining gap.** A repair can be sound and still not be a result. The paper’s distinctive selection claim is that raw windows are the wrong invalidation and that record-level windows are required for completeness. The second half is a proof obligation under (L) and (K). It is not an observed annotation difference. The distinctive safety claim relative to TARE would be that carrying the halo lets the wrapper **publish** where TARE refused. That is what pilots 1 and 4b show, for this command, on these query files. The publisher that does the publishing no longer has TARE’s padded comparison, and the failures that would distinguish `N_rec` from raw `N`, or θ_nr from θ, were not present in the outputs that were published. Until an output-changing input exists, a reviewer can treat both mechanisms as unexercised defenses of a conditional lemma.

---

## Work that is unlikely to move a paper enough to justify its cost

Judged only from what is already written down.

- **Frontier micro-optimization.** Qualified, same sets, same bytes, selector 0.484 s versus 1.813 s, complete wall not improved, selection is about 1.8 s of a 16.5 s wall (`carc/frontier/RESULT.md:84–91`). Another pass on the certificate does not touch O1, the 9.8 s of Python, or the 6.3 s of candidate-subject search.
- **Repeating the method on BLAST+ or MMseqs** without a new coupling mechanism. BLAST+ is still TARE’s open pinned-probe item. A second binary that is either refused or made exact by the same halo would be a table row. `THIRD_PAPER_*` is a pipeline proposal with no implementation. GeStore is already the pipeline-shaped prior art in that draft.
- **Multi-block replay as a feasibility study.** `DESIGN.md` already lists the ways it can come back `INFEASIBLE_LAYOUT`, `INVALID`, or a printing-path mismatch, and already accepts a Swiss-Prot-only fallback. A single MATCH on 60,000 entries at `-b 0.005` would not put nr in contract. The cost is a diagnostic build, a new θ, and fillers whose neutrality is unverified. That is a large experiment in the service of a scope the refusal line already states.
- **3× engineering inside the current contract.** `COMBINED_PERFORMANCE_DESIGN.md:123–133` already computes that zeroing scan, next-index, and replay search together is an illegal lower bound, and that zeroing replay search alone leaves 11.618 s against a 7.308 s target. The candidate subjects are the search. The contract forbids the databases where that search would be large enough for a 3× wrapper to matter, and on Swiss-Prot the non-search work is larger than the search that remains. `THREE_X_ALGORITHM.md` should be read as a proposal that the later arithmetic already pressures.

---

## Disagreements and uncertainties

These are unresolved by the files. They are not reconciled here.

1. **`research/frontier/ARGUMENT.md:3`** says the frontier work is “prepared, not executed, not qualified.” **`carc/frontier/RESULT.md:3`** says job 14332666 passed. The result is a real qualification of set equality and of one shared-node timing. It is not an end-to-end speedup, which both files agree on.
2. **`nrec/RESULT.md:86–88`** says block layout and output order are not established. **`discussion.tex:18–24`** and **`PROOF_OBLIGATIONS.md:31–32`** say O4 is enforced and O5 is discharged given content fidelity. The later writeup has the source argument and P4. The N_rec result file was not updated. O5 still depends on content fidelity.
3. **`benchmark/RESULT.md:77–78`** says search is now 6.2 s of about 10.1 s and the ceiling is roughly 3× if searches shrink. **`carc/bench/RESULT.md:69–71`** says searches are about 36% of the N_rec + θ_nr update and Python on the full release is about 9.8 s. **`COMBINED_PERFORMANCE_DESIGN.md:49`** says zeroing replay search still leaves 11.618 s. These are different methods and machines. The 3× sentence does not apply to the qualified CARC system.
4. **`pilot1/RESULT.md:42`** says the halo reproduced “the default output.” **`abstract.tex:13–15`** says the conditional result is the command with ranking disabled, and equality with the default command is an observation. Pilot 1’s command (`PROTOCOL.md:26–31`) is `-k 0` without `--no-ranking`. “Default” in the pilot means “unmodified relative to TARE’s DIAMOND command,” not DIAMOND’s default target cap.
5. **`REPORT.md:57`** says tantan floating point across architectures was not traced. **`PROOF_OBLIGATIONS.md:29`** discharges O2 as architecture-independent code. The algorithmic structure was read. Cross-CPU numerical agreement was not an experiment. CARC outputs matched the Mac’s on the suite’s reused inputs as an observation (`model.tex:266`), which is not a tantan numeric audit.
6. **`model.tex:246`** captions the evidence table as one laptop. The same table’s later rows are CARC. The caption is wrong; the rows are the evidence.
7. **Code default versus guarantee.** `update.py:63` and `ri_update.py:110` default to `THETA`. The discussion’s guarantee is `THETA_NR`. A caller who does not pass `--no-ranking` is on the configuration whose ranking item is still open, and can still publish if τ = 0.
8. **`W2_heldout`.** The benchmark table uses that name. `carc/bench/RESULT.md:96` and `PROTOCOL.md:28–29` say both query sets have been used repeatedly and neither is held out.
9. Whether raw-window selection ever loses a published hit on a real release is **unknown**. The files record that it did not happen on W1–W4, and they forbid treating that as evidence the repair is unnecessary. No later file fills the hole.
10. Whether `--no-ranking` ever changes DIAMOND output under this flag list is **unknown** beyond W1–W5. On those five it did not. The early-stop mechanism ran without an output effect. W5’s attempt to force the effect did not fire.
11. Multi-block behavior is **unknown**. The feasibility note is explicit that several of its steps are untested. Nothing in `carc/` is a multi-block exactness result. P2 is a refusal.
12. BLAST+ under a pin, with and without composition-based statistics, is **unknown**. TARE left it unshipped. Halo has not touched it.
13. `outline.md` dates and venue plans, and `novelty_check.md`’s “low novelty risk,” are not evidence about the mechanism. The novelty check did not read the later obligations. `DESIGN.md:217–224` is stricter and should be preferred where they differ: the surviving claims it is willing to state are the tantan falsification and conditional byte-identical reproduction under edits and deletions, both narrow and both limited to Swiss-Prot-size databases, with R1–R3 not claimed as results.
