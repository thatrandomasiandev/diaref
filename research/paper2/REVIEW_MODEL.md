# R4 review of research/paper2/MODEL.md

Claims reviewer. Each result sentence must have an evidence-table row. Exploratory must not be stated as registered. Development must not be stated as O1. Omissions against PATH_FORWARD §0.1 are blocking.

## Recheck after independent R4 (blocking 2) — historical

Coordinator applied the two blocking fixes in `6ecfba9`:
1. Rows 14387477 and 14387494 relabeled `exploratory (predictions committed, 39b1693 / 356b2e1)`.
2. Vanishing-pair lemma claim now begins "Given the proposition's hypotheses".

## A4 re-check (collection round 3, 2026-11-21)

Scope: `research/paper2/MODEL.md` after the T_E C0 and Q0 rows were added. Reviewer did not edit MODEL.md in this pass except by prior coordinator edits already present. Did not submit. Did not open 14432682.

Checked:

- O1, O6 (global-dependency part), O8, and O9 remain open in the obligations section. \(\tau=0\) is not treated as discharge. Development EXACT is not O1.
- Evidence row for BLAST+ \(T_E\) C0 matches local `research/phase2/results/TASK_SUMMARY.json` (halo_empty and grid \(d=0\) at \(k\in\{2,4,8\}\)). Ruling-1 registration language matches `research/phase2/REVIEW_INDEPENDENT.md` R1-A. No W1 C0 claim is stated as finished.
- Prose that formerly said "shard pilot is pending" now points at the \(T_E\) C0 row and defers \(W_1\) to R1-A aggregation of 14432682.
- Evidence row for Q0 cites job 14433386, `outcome=pass`, \(\theta^{*}_{\mathrm{nr}}=\theta_{\mathrm{nr}}+\texttt{--algo 0}\). A live `result.json` read earlier in this session reported those fields; **re-open of that file failed** because CARC SSH timed out during this review. That is one blocking finding until the result is re-read or a local copy is committed.
- No speed claim. No exploratory result labeled registered in the new rows except where ruling 1 is named for BLAST+.

`independent_r4_blocking_total: 1`

Finding: the Q0 evidence-table row names job 14433386; the named `result.json` was not re-readable at review time.
