# S2b flip predictions

Written before any search. Development data. Not O1. Not S3. Not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

This file is not a registration. Registration waits for a blocking review and for a verification run in which every edit that remains has changed its pair's line.

`d` is `multiset_delta` from `carc/shard/compare.py` on the full output lines of the candidate and of stock `(Q1, E1)`. The full cell predicts ordered bytes equal to that stock, which has `d = 0`. A control is scored on that same `d`.

The full rule gives d = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.

The control that omits N_E1(delta-minus) gives d > 0, where d is multiset_delta from carc/shard/compare.py.

The control that treats modified accessions as retained gives d > 0, where d is multiset_delta from carc/shard/compare.py.

A control with d = 0 is UNEXERCISED, not a pass.

The driver does not edit the command and does not rerun the cell.
