# Handoff: Halo Phase-2 round (close-out)

Branch `p2-pilots`. Coordinator work only; agent agreement is not validation. Development EXACT is not O1. S3 was not started.

## Per job

### BLAST+ array — 14396279
- **Slurm:** 13 COMPLETED (all TE indices 0,2,…,24), 13 TIMEOUT (all W1 indices 1,3,…,25) at 1 h.
- **Review:** registered under ruling 1 (independent R1-A blocking 0). `review_completed_after_submission: true`. `BLAST_MINSEQ.md` committed in `d33ca77` before outputs were read.
- **Aggregation (R1-A):** stock consistency OK; no unexplained EXACT stop on completed TE cells; heap prediction incomplete (task 11 TIMEOUT — merge of 10+11 not scorable yet). TE highlights: determinism/halo_empty/grid EXACT; unpinned `d=165271` (mechanism unpinned); default heap TE `d=34296` (heap cut); multivolume TE EXACT.
- **Meaning:** TE half of the pilot is in; W1 must be resubmitted with more time only (cell definitions frozen). Not a finished array result until timeouts are filled and heap is scored on 10∪11.

### Adversarial gap — 14396179
- **Slurm:** COMPLETED (~58 min).
- **Review:** registered under ruling 1 (independent R3 blocking 0).
- **Outcome:** `inside_failed` (`inside_changed_lines=0`, `gap_changed_lines=0`, `beyond_changed_lines=0`), `passed=false`. Field `p_rho_adv` holds.
- **Beyond side:** for the 30 gap-role pairs, inferred `beyond_side=before` (24 with beyond edit on an alignment side, 6 not). Control-role pairs have empty inside `targets` in the payload, so beyond side was not recovered for those 30. \(\mathbf{P_\rho^{adv}}\) support on edited-side gap pairs: beyond changed on 0/24.
- **Meaning:** not a pass (inside arm did not fire). Beyond arm did not break \(\mathbf{P_\rho^{adv}}\) on this run.

### Reversed S2b verify — 14396278 / 14396462 / 14396700
- **Main cells:** not run (verify never survived).
- **Review:** exploratory (procedure cleared by R1-B; runs failed).
- **Failures:** (1) `db/` parent missing; (2) `blastp` missing from argv; (3) `m8/` parent missing for `--out`. Same mkdir-parent class as (1).
- **Meaning:** no VHUA∈A_q measurement yet; do not treat as exercising discovery controls.

### Query-change main cells — 14396327 (old) / 14396463 (corrected)
- **14396327:** COMPLETED; exploratory (no `without_mod`; wrong table).
- **14396463:** COMPLETED; registered (R1-C blocking 0). Direction reverse. Full cells EXACT (`d=0` and `publication_equals_stock`) for modify:match and delete:none. Delete `without_N`: `d=1` EXERCISED. Modify `without_mod`: `d=1` **BELOW_THRESHOLD** (need ≥3).
- **Meaning:** neighborhood clause exercised on delete; modified-query control moved `d` but not to the registered threshold. Prediction for `d_¬mod≥3` is not met on this cell.

### UniRef50 nested extract — 14396152
- **Slurm:** FAILED (~3.5 h), exit 2.
- **Review:** exploratory (`STAGE.txt` has `registered: false`).
- **Reason:** inner tar had no single member ending in `uniref50.fasta.gz` (`inner_fasta_candidate_count: 0`). Current gzip on disk matched expected md5; 2026_03 extract path refused.
- **Meaning:** UniRef50 release pair for S3 is not ready from this job.

## Open obligations
- **O1, O6 (global-dependency), O8, O9** remain open.
- **S3** not started.

## Queue
`squeue -u jjt_373` was **empty** at close-out. Nothing from this round is still pending.

## Exact next step
1. Resubmit BLAST+ **W1 timeouts only** (indices 1,3,…,25) with more time; then finish R1-A aggregation (stock check already OK; score heap on tasks 10∪11; apply stop rule).
2. Fix s2b_rev `m8/` parent mkdir; re-verify; only then register main cells if survivors remain.
3. **S3 registration** on the fresh workloads and the **UniRef50 release pair** — after UniRef extract is repaired and the BLAST W1 gaps are closed. Do not start S3 in this handoff.

## Key commits
| Hash | What |
|---|---|
| `d33ca77` | `BLAST_MINSEQ.md` + `REVIEW_INDEPENDENT.md` (before BLAST read) |
| `6ecfba9` | `MODEL.md` R4 relabels + lemma hedge |
| `803eb70` | s2b_rev makedb parent; query reclassification |
| `03fa92e` | s2b_rev blastp argv via `blast_argv` |
| `e28f339` | s2b_rev RUNTIME after argv fix |
| *(this close-out commit)* | `HANDOFF_P2.md` + `research/phase2/results/*` |
