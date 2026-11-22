# Real-release incremental test: Swiss-Prot 2026_03 → 2026_04

First test of the incremental rule on a **real** UniProt Swiss-Prot release pair.
Dry run for S3 Q4. Development measurement. Not O1. Not a speed claim. Do not touch S3.

## Pair (pinned)

| Release | path | md5 | \(n\) | \(L\) |
|---|---|---|---:|---:|
| 2026_03 | `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz` | `bc9d398533e6df582b563c6c03093bd0` | 575748 | 209017843 |
| 2026_04 | `/scratch1/jjt_373/halo-carc/exploratory/swissprot-fallback-list/uniprot_sprot_current.fasta.gz` | `1be1a2a9a44d67f799bac78caa005a10` | 576073 | 209202719 |

Churn (accession identity; modified = same accession, different sequence): +332 / −7 / 25 modified.
Artifact: `/scratch1/jjt_373/halo-carc/exploratory/swissprot-fallback-list/PAIR.txt`.

Identity for the incremental rule: `(accession, SHA-256(sequence))`.

## Workloads

Same query files as job 14457639 / `carc/s2b` WORKLOADS: \(T_E\) and \(W_1\). \(Q_0 = Q_1\).

## Cells (registered before submit)

| Cell | Plan |
|---|---|
| full | \(W(E_0,E_1)\) from maintained `nrec.selection` (`delta ∪ n_rec`) at \(\rho_E=(48,36)\). Discovery on \(W \cup H_{\rho_E}(W)\) in \(E_1\) coordinates via `fast_update.halo`; keep subjects in \(W\). Replay per query group (\(G=4\)) with `--dbsize` \(L(E_1)=209202719\). Executor path: `cutinv` discovery/replay/publish. Cross-check: `carc/s2b_rev_nwindow` `one_cell_rev` (mode `main`) on the same pair; bodies must be byte-equal. |
| reuse_only | Old targets only (intersect \(E_1\)); no discovery. |
| no_halo | Discovery on \(W\) only (omit \(H_{\rho_E}(W)\)). Exploratory; no prediction. |

Stock: Out(Q, 2026_03) and Out(Q, 2026_04), each one \(\theta_{\mathrm{nr}}\) search without `--dbsize`. Replicate stock 2026_04 twice and compare bytes (O8 check).

Radii: \(\rho_Q=(16,31)\), \(\rho_E=(48,36)\) from `research/phase2/CONTEXT_SOURCE.md` (same as `s2b_rev_nwindow`).

## Predictions

See `PREDICTION.md`. Written before cells. A full cell with \(d \ne 0\) is a registered failure: kill, report differing lines as in RDEL §1, fix nothing without approval. reuse_only with both workloads \(d=0\) is UNEXERCISED, not a pass. Stock replicate mismatch is an O8 finding: stop. Executor ≠ driver on full: stop.

## Measurements (per workload, not a claim)

Record \(|W|\), \(|W \cup H(W)|\) in letters and as a fraction of \(L(E_1)\), \(\sum_q |U_q|\), \(|\{q : U_q \ne \varnothing\}|\), and CPU-seconds for the update path versus the stock rerun. Label timings "development timing, not a claim".

## Resources

Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 2 CPUs, 8G, ≤8 h, non-exclusive.
Output `/scratch1/jjt_373/halo-carc/exploratory/real-release-${SLURM_JOB_ID}/`.

## Agents

| Agent | Owns | Reviewer |
|---|---|---|
| A1 | `carc/real_release/*` | A2 |
| A2 | `REVIEW.md` | none |

Only the coordinator submits. Independent review blocking total must be 0.

## Self-check

`python3 -I carc/real_release/driver.py --self-check` exits 0. It does not run DIAMOND.

## Stop / do-not

- Do not edit frozen files or registered trees.
- Do not change cells after registration.
- Do not call reuse_only with \(d=0\) a pass.
- Do not state any speed result as a claim.
- Do not touch S3.
- UniRef converter job 14455855 is out of scope for this Swiss-Prot pair.
