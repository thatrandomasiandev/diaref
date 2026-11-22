# Real-release predictions: Swiss-Prot 2026_03 → 2026_04

Written before the cells. First real-release incremental test. Dry run for S3 Q4. Not O1. Not S3. Not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

Pair: 2026_03 (`bc9d398533e6df582b563c6c03093bd0`) → 2026_04 (`1be1a2a9a44d67f799bac78caa005a10`). Workloads \(T_E\) and \(W_1\) with \(Q_0=Q_1\). \(\rho_Q=(16,31)\), \(\rho_E=(48,36)\). \(L(E_1)=209202719\).

## full

On each workload, the cutinv executor update under maintained \(W \cup H_{\rho_E}(W)\) discovery (subjects kept in \(W\)) predicts:

The full cell has d = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.

ordered_equal is true against Out(Q, 2026_04).

publication_equals_stock is true.

The s2b_rev_nwindow cross-check body equals the cutinv published body byte for byte.

## reuse_only

Old targets only, no discovery. Predicts:

d >= 1 on at least one workload, where d is multiset_delta from carc/shard/compare.py on the full output lines.

Both workloads with d = 0 is UNEXERCISED, not a pass.

## no_halo

Discovery on \(W\) only. No prediction. Reported as exploratory.

## Stock replicates

The two independent Out(Q, 2026_04) stock bodies are byte-equal (O8 check). Differing replicates are an O8 finding; the run stops.

## Discipline

The driver does not edit the command and does not rerun the cell.

A full cell with d != 0 is a registered failure: kill the run, report differing lines as in RDEL §1, and fix nothing without approval.

Executor and driver disagreement on the full cell stops the run.

Timings are development timing, not a claim.
