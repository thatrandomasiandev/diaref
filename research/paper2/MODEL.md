# Model for grouped replay

This note records the definitions, the conditional proposition, the open obligations, and the results that bear on them. TARE (arXiv 2611.02182) established pin-and-replay for entry-local tools and refused DIAMOND where a row depends on neighboring records. The obligations below are the ones that proposition still uses.

## Scope

Development EXACT is not O1. A self-check is not a pass. A finished exploratory run is not a pass. \(\tau = 0\) does not discharge O1, O6, O8, or O9. `--dbsize` pins \(L\); it does not select the algorithm. This note makes no speed claim.

## Definitions

θ_nr is the command `THETA_NR` in `halo/contract.py`: `blastp` with `--min-score 40`, `-k 0`, `--motif-masking 0`, `-b 2.0`, `--comp-based-stats 1`, `--threads 2`, `--outfmt 6` on the twelve fields `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, and `bitscore`, and `--no-ranking`.

The letter pin is `--dbsize` set to \(L\), the letter count of the full reference. For Swiss-Prot 2026_03, \(L = 209017843\) and \(n = 575748\). Subset discovery and replay pass that \(L\). The stock search of the full file in `halo/update.py` does not.

The source radii at DIAMOND commit `6dc57174369ba131d35a21db9735a48ac01e6610` are \(\rho_Q = (16, 31)\) and \(\rho_E = (48, 36)\). The ungapped window sets the reference pair (\(48-0=48\) before; span-12 seed at \(\mathrm{length}-12\) gives \(48-12=36\) after). `verify_hit` sets the after-query radius (\(32-1=31\)). The before-query radius is 16. These four integers are the Radii sentence in `research/phase2/CONTEXT_SOURCE.md`. The walk is `halo` in `engineering/fast_update.py`. The maintained updater still calls it with 16 and 32; experiment drivers that need the source radii parse the Radii sentence.

Discovery returns the subjects a search prints. Queries with a nonempty subject set are split into groups. Each group is one `blastp` under θ_nr with `--dbsize` \(L\), on \(U_G \cup H_{\rho_E}(U_G)\) with query file \(G \cup H_{\rho_Q}(G)\), both in input order. Publication concatenates the kept per-query buffers in query order. A kept row has its query in the group and its subject in \(U_G\). Out is the tabular output of one θ_nr search of the full query file against the full reference.

## Proposition

Fix DIAMOND at commit `6dc57174369ba131d35a21db9735a48ac01e6610` and the command θ_nr.

If every cross-record read under that command lies within \((\rho_Q, \rho_E)\), and the enumeration of those reads is complete, then the grouped replay equals Out under θ_nr. Equality is ordered bytes of the published file and of Out.

### Obligations

**O1. Bounded locality at the source radii.** Every cross-record read under θ_nr at that commit stays within \(\rho_Q\) on the query and within \(\rho_E\) on the reference. Open. The updater’s call with 16 and 32 is not this statement.

**O6. Completeness of the source enumeration, including its undischarged global-dependency part.** The enumeration of cross-record reads, and of every reference-wide quantity the same commit reads under θ_nr, is complete. Open. `--dbsize` \(L\) pins the letter total; the global-dependency part of the enumeration is undischarged.

**O8. Determinism.** The same inputs under θ_nr produce the same bytes. Open.

**O9. Group-candidate completeness.** Every pair in Out has its subject in the \(U_G\) of that query’s group, on the subset file that group searches. Open. The manuscript’s completeness lemma concludes the analogous property for a release update under determinism, global pinning, locality, and per-record representation, but its cross-release application of locality sits outside that lemma’s written quantifiers. O9 is the next free identifier after O8 in `paper/PROOF_OBLIGATIONS.md` (that file was not edited). The publisher does not check O9.

Per-record masking is discharged for this configuration by the existing source argument. That discharge is not O1 and does not complete O6. Inside one run, row order given equal row content is discharged for the one-block contract.

### Lemma (replay covers vanishing pairs)

**Hypotheses.** \(Q_0 = Q_1\) or, more generally, \(q \notin \Delta Q^{+} \cup N_{Q_1}(\Delta Q)\); \(E_1\) is the later reference; \(U_q\) is built by the full rule (reuse of \(\mathrm{targets}_q(\mathrm{Out}(Q_0,E_0))\) outside the discovery neighborhood, discovery on \(\Delta^{+}\) and \(N(\Delta)\)); discovery and replay use θ_nr with `--dbsize` equal to the counted \(L\) of the release they search; O8 holds for the compared runs.

**\(N(\Delta^-)\).** Records of \(E_1\) whose \(\rho_E\) letter window differs from their window on \(E_0\) (same accession, retained sequence). This replaces the mapped-site letter-halo used in job 14455793. See `research/phase2/RDEL_DIAGNOSIS.md`.

**Claim.** Given the proposition's hypotheses, for such a \(q\), every target in \(\mathrm{targets}_q(\mathrm{Out}(Q_0,E_0)) \cap E_1\) is in \(U_q\). Therefore a line that vanishes or changes for an unchanged query is handled by replay of already-known targets. The discovery clauses are needed only for appearing targets

\[
A_q = \mathrm{targets}_q\bigl(\mathrm{Out}(Q_1,E_1)\bigr) \setminus \mathrm{targets}_q\bigl(\mathrm{Out}(Q_0,E_0)\bigr).
\]

A control that omits a discovery clause is exercised only when some \(A_q \neq \varnothing\) is caused by that omission. Registration 14395472 had \(A_q = \varnothing\) by construction; that is a design error in the predictions, not a defect in the rule.

### Restricted command versus DIAMOND’s distributed mode

Multi-block and chunked `--multiprocessing` are exact under θ_nr on Swiss-Prot (jobs 14375516 and 14384991), so the executor’s claim is the checked guarantee, both axes, and incremental updates under the scoped rule below, not sharding alone. Incremental rule \(W \cup H_{\rho_E}(W)\) (maintained updater's selection) exact on three single-edit synthetic releases of Swiss-Prot 2026_03, and development-exact on real Swiss-Prot pair 2026_03→2026_04 (\(T_E\), W1; job 14458824). Job 14455793 remains a registered failure: \(R^{\mathrm{del}}\) \(T_E\) full \(d=1\), cause H_side (driver-only), diagnosis `research/phase2/RDEL_DIAGNOSIS.md`. O1, O6, O8, and O9 stay open.

## Evidence

| Claim | Job id or commit | Registered or exploratory | Development or measured |
|---|---|---|---|
| S0 halo ablation: both axes LOAD_BEARING; KILL false. Axis E: \(T_E\) \(d=6\) (\(\nu=5\)), W1 U-E \(d=5\). Axis Q: \(T_Q\) \(d=44\) (\(\nu=9\)), refused with \(\tau=2\). | 14370248 at `9650dfd` | registered | development |
| S0 θ_nr distance: θ_nr vs θ_nr,25 missing 94476 rows; further arms as in PATH_FORWARD §0.1; first-25 prefix 0 failures. | 14370249 | registered | development |
| S1 selection: \(K_{Q1}=\) KILL; only `-k 0` partitions. | `research/partition/S1_K.md` | registered | development |
| S1 merge: \(K_{Q2}^{\mathrm{merge}}=\) KILL; \(K_{Q2}^{\mathrm{one-run}}=\) PASS. | `research/partition/S1_S4_REVIEW.md` | registered | development |
| S2 sharding grid 36/36 EXACT; dependency cuts EXACT^dep 4/4; halo-off hit 8/11 of \(M\); unpinned \(d=208416\); naive-merge extras on \(T_E\) targeted \(=6,16,37=\sum h\). | `5a31816`; controls `24d7858` (14375515, 14375516) | registered | development |
| S2 stock multi-block under θ_nr: \(d=0\) at \(B\in\{2,4,8\}\). | 14375516 | registered | development |
| Chunked `--multiprocessing`: 12/12 cells under θ_nr with 3, 5, and 9 chunks. | 14384991 | registered | development |
| Two-axis window test: 255 contexts; \(P_{\mathrm{win2}}\) held (1062 runs). Phase (c) minimal windows are not sufficiency. | 14387477 | exploratory (predictions committed, `39b1693`) | development |
| Boundary factorial: \(H_{\mathrm{win}}\) survives; \(H_{\mathrm{end}}\) and \(H_{\mathrm{align}}\) rejected; 16 disagree cells. | 14387494 | exploratory (predictions committed, `356b2e1`) | development |
| S4 prior art: PASS. | `b6b07a8` | registered | development |
| 11716 of 575748 reference records in the (16, 32) gap; query-stream gap count 2 on W1, TE, and Q. | 14393023 | exploratory | development |
| Grid exactness record 36/36 in `carc/shard/RESULT_GRID.md`. | 14373825 | registered | development |
| Recount: overlap 0; `replay_violations: 0` on 90 pairs from the 14373825 directory. | `extend-g1-out/result.txt` | exploratory | development |
| Both VHUA edits have pair \(d=1\); not registered; main cells not run. | 14394740 | exploratory | development |
| Gap test: outcome `gap not exercised`, `passed` false, \(P_\rho\) holds; not a pass. Gap-half controls empty; rho-half controls each had one replacement and no changed line. | 14394751 | exploratory | development |
| Seed cover: `covered` true; no stage named. | 14393507 | exploratory | development |
| Stage ties for CH10, VHUA, ATP6 between stage-1 and `verify_hit`; separating searches not run. | `carc/attrib/STAGES.md` | exploratory | development |
| S2b flip registration: \(d=0\) on all 8 cells; outcome UNEXERCISED. \(A_q=\varnothing\) by construction (vanishing-line edits); design error in the predictions. \(L(E_1)=209017525\), \(\lvert\Delta^\pm\rvert=1\), \(\sum_q\lvert U_q\rvert\) is 31377 on TE and 107092 on W1. | 14395472 | registered | development |
| BLAST+ C0 on \(T_E\) and \(W_1\): `halo_empty` \(d=0\) at \(k\in\{2,4,8\}\); grids EXACT. R1-A conditions met at aggregation; heap \(d=34296\) (TE) / \(156185\) (W1) on tasks 10∪11 merged. | 14396279 ∪ 14432682 | registered (ruling 1; `review_completed_after_submission: true`) | development |
| Q0: \(\theta^{*}_{\mathrm{nr}}=\theta_{\mathrm{nr}}+\texttt{--algo 0}\) on \(W_1\) and \(T_E\); `outcome=pass`, ordered \(d=0\) on the recorded arms. Not an S3 cell and not O1. | 14433386 | registered | development |
| Reversed S2b verify: `outcome=edits_remain`, `verification=true`, survivors \(R^{\mathrm{ins}}\), \(R^{\mathrm{mod}}\), \(R^{\mathrm{del}}\); main cells not run in that job. | 14432706 | exploratory | development |
| Reversed S2b main: \(R^{\mathrm{del}}\) \(T_E\) full \(d=1\) (missing VHUA line); `outcome=unexplained`. Registered failure, cause H_side (experiment driver only; maintained updater already used E₁ window-differs). Diagnosis `research/phase2/RDEL_DIAGNOSIS.md`. | 14455793 | registered failure | development |
| Reversed S2b nwindow mains (`a78fc47`): full cells EXACT 6/6 (\(R^{\mathrm{ins}}\), \(R^{\mathrm{mod}}\), \(R^{\mathrm{del}}\) × \(T_E\), W1); controls EXERCISED on \(T_E\) (\(d=1\) each), UNEXERCISED on W1; VHUA cell from 14455793 has \(d=0\) under amended \(W \cup H_{\rho_E}(W)\). `outcome=prediction_holds`. | 14457639 | registered | development |
| Cut-Invariant qualify 14434127: false refusal by the guard (`--dbsize` full \(L\) compared to shard letters). Fix reviewed in `cutinv/REVIEW_DBSIZE.md`; resubmit 14455567 `cutinv-qualify: PASS`. | 14434127 / 14455567 | exploratory | development |
| Real-release incremental Swiss-Prot 2026_03→2026_04: development exact on \(T_E\), W1; reuse_only EXERCISED (\(d=82\), \(277\)); no_halo \(d=0\) exploratory, does not show \(H(W)\) unnecessary. `outcome=prediction_holds`. | 14458824 | registered | development |

Excluded from this table with reason: PATH_FORWARD §0.1 already lists every registered gate above; no further §0.1 row is omitted. BLAST+ job 14380067 has no finished audit row. UniRef extract 14384883/14396152 failed; 2026_04 sizing and listing are tracked separately. The adversarial gap test finished exploratory/registered under ruling 1 with `inside_failed` (not a pass).

## Refusal, and what an executor checks

DIAMOND is restricted to θ_nr (`-k 0`). Another command is refused before discovery as partition-unsafe.

On each admitted DIAMOND run the executor checks: record identity before any identifier map; `--dbsize` equal to \(L\) of the full reference on discovery and replay; letter bounds \(0 < L_{\mathrm{run}} \le 2000000000\), \(0 < Q < 2000000000\), \(L_{\mathrm{run}} < 268435456\); log progress, one query block, reference block \(1/1\), algorithm `Double-indexed`, block size \(2000000000\), target limit `unlimited`; one search per query group; \(\tau = 0\) on kept rows.

BLAST+ 2.14.1 is restricted (`-dbsize L`, `-max_target_seqs \ge n`, alias `STATS_NSEQ`, `MIN_SEQ_LENGTH`). C0 holds for both \(T_E\) (14396279) and \(W_1\) (14432682) under that contract after R1-A aggregation (see evidence table and `carc/blast_shard/RESULT.md`). MMseqs2 tag 18-8cc5c is refused: no parameter replaces the target residue count in the E-value.
