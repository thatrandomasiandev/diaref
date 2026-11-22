# BLAST+ shard array result (R1-A)

Development data. Not O1. Not a speed claim. `review_completed_after_submission: true`.

## R1-A step 1 — `BLAST_MINSEQ.md` before any 14432682 read

| Fact | Value |
|---|---|
| Path | `research/phase2/BLAST_MINSEQ.md` |
| Commit | `d33ca77163cf0b28fdd196820e0aa1a561709021` |
| Message | Commit BLAST_MINSEQ and independent R1/R3/R4 review before reading outputs. |
| SHA-256 of file at HEAD | `ee82ebf129b583306100fb647bf42cbefe649fd8cdd4579fb5ff49aae4d29d49` |
| Timing | Committed before any science read of 14396279; still committed before any open of 14432682 |

**14432682 outputs were not opened in collection round 3.** CARC SSH to `discovery` (10.72.0.13/14) timed out, so steps 2–5 for the W1 array could not run.

## Workload \(T_E\) (job 14396279; local `research/phase2/results/TASK_SUMMARY.json`)

Stock consistency for the TE half was recorded as `ok` in the partial aggregate (`research/phase2/results/AGGREGATE.json`). Heap cell for TE alone is index 10 (`d=34296`, mechanism `default max_target_seqs heap cut`); merged 10∪11 scoring waits on W1 index 11.

| Cell | \(k\) | \(d\) | ordered_equal | mechanism |
|---|---:|---:|---|---|
| halo_empty | 2 | 0 | true | — |
| halo_empty | 4 | 0 | true | — |
| halo_empty | 8 | 0 | true | — |
| grid (\(g\in\{1,4\}\)) | 2,4,8 | 0 | true | — |

**C0 for \(T_E\): holds** (`halo_empty` \(d=0\) at \(k\in\{2,4,8\}\); grid EXACT at those \(k\)).

## Workload \(W_1\) (job 14432682)

| Step | Status |
|---|---|
| 2 stock consistency | **not run** (outputs not opened) |
| 3 heap on 10∪11 merged | **not run** |
| 4 score indices 0–25 with stop rule | **not run** |
| 5 TIMEOUT handling | prior W1 tasks on 14396279 were TIMEOUT; 14432682 is the resubmit; completion unknown while CARC is unreachable |

**C0 for \(W_1\): unknown.**

## Stop

No C4 stock mismatch was observed on the opened TE half. No unexplained EXACT failure was scored on TE. Aggregation of 14432682 resumes only after CARC is reachable and step 1 remains satisfied.
