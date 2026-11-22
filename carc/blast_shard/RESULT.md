# BLAST+ shard array result (R1-A)

Development data. Not O1. Not a speed claim. `review_completed_after_submission: true`.

Merged roots: TE from job `14396279`, W1 from job `14432682` → `/scratch1/jjt_373/halo-carc/exploratory/blast-shard-merged-round3/AGGREGATE.json`.

## R1-A step 1 — `BLAST_MINSEQ.md` before any 14432682 read

| Fact | Value |
|---|---|
| Path | `research/phase2/BLAST_MINSEQ.md` |
| Commit | `d33ca77163cf0b28fdd196820e0aa1a561709021` |
| Message | Commit BLAST_MINSEQ and independent R1/R3/R4 review before reading outputs. |
| SHA-256 | `ee82ebf129b583306100fb647bf42cbefe649fd8cdd4579fb5ff49aae4d29d49` |
| Timing | Committed before science read of 14396279 and before any open of 14432682 |

## R1-A step 2 — stock consistency

`conditions.4_stock_consistency: ok`. `c4_stock_mismatch: false`. No C4 stop.

## R1-A step 3 — heap on tasks 10 ∪ 11 merged

Prediction: default `-max_target_seqs` yields \(d>0\) on some query.

| Workload | \(d\) | \(\nu\) | mechanism |
|---|---:|---:|---|
| TE | 34296 | 47 | default max_target_seqs heap cut |
| W1 | 156185 | 152 | default max_target_seqs heap cut |

`default_max_target_seqs_expectation_failed: false`.

## R1-A step 4 — cells in index order 0–25

`first_unexplained_failure_index: null`. Every completed cell scored. No `ran_past_stop`.

## R1-A step 5 — TIMEOUT

`timeouts: []` on the merged set. Prior W1 TIMEOUTs on 14396279 were replaced by 14432682.

## C0

| Workload | `halo_empty` \(d\) at \(k\in\{2,4,8\}\) | grid |
|---|---|---|
| \(T_E\) | 0, 0, 0 | EXACT at \(k\in\{2,4,8\}\), \(g\in\{1,4\}\) |
| \(W_1\) | 0, 0, 0 | EXACT at \(k\in\{2,4,8\}\), \(g\in\{1,4\}\) |

**C0 holds for both workloads.**

Controls (named mechanisms, not C0): unpinned and default-heap nonzero as predicted; multivolume and determinism \(d=0\).
