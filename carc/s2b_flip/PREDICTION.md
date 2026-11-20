# S2b flip predictions

Written before the main cells of these two releases. Development data. Not O1. Not S3. Not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

The measurement is the registration. It is the invocation without `--verify`. That payload says `registered` true and `run_main` true. The main cells have not run.

Job 14394740 is the verification. It completed with exit 0. The outcome is `edits_remain`. That payload says `registered` false and `run_main` false. Both edits have pair \(d = 1\). \(E_1^{\mathrm{del}}\) deletes the preceding neighbor. \(E_1^{\mathrm{mod}}\) keeps that accession and writes the flipping content. That job is not amended here. Job 14392854 is the earlier verification. It is not amended here.

`d` is `multiset_delta` from `carc/shard/compare.py` on the full output lines of the candidate and of stock `(Q1, E1)`. The full cell predicts ordered bytes equal to that stock, which has `d_full = 0`. A control is scored on that same `d`.

The deletion release has d_full = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.

The deletion release without N_E1(delta-minus) gives d > 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.

The modification release has d_full = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.

The modification release without the modified-record rule gives d > 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.

A control with d = 0 is UNEXERCISED, not a pass.

The driver does not edit the command and does not rerun the cell.
