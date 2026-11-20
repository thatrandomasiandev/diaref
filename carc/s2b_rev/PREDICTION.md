# Reversed S2b predictions

Written before the main cells. Development data. Not O1. Not S3. Not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

Job 14395472 registered two VHUA-neighbor releases and got \(d = 0\) on all eight cells. \(A_q\) was empty by construction: the edits removed or changed lines that already existed, and replay alone handles vanishing pairs. That is a design error in those predictions, not a defect in the rule. These reversed releases make VHUA appear.

Every surviving release predicts, on \(T_E\) and \(W_1\) with \(Q_0 = Q_1\), \(\rho_Q = (16, 31)\) and \(\rho_E = (48, 36)\):

The full rule has d_full = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.

The control cell has d_control >= 1, where d is multiset_delta from carc/shard/compare.py on the full output lines.

A control with d = 0 is UNEXERCISED, not a pass.

The driver does not edit the command and does not rerun the cell.

Verification (--verify) keeps a release only when VHUA is in \(A_q\): absent from Out(Q0, E0) and present in Out(Q1, E1). At most six searches with replicates. Dropped releases are listed. Verification sets registered false and does not run the main cells.
