# S2b targeted predictions

Written before any search. Development data. Not O1. Not S3. Not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

`d` for the full rule is `multiset_delta` from `carc/shard/compare.py` on the full output lines of the candidate and of stock \((Q_1, E_1)\). A pair is one row of the registered tuple in `carc/window/driver.py`. The pair body is the full output lines whose `qseqid` and `sseqid` are that row's query and subject. The control's `d` for a pair is `multiset_delta` on that pair body.

The full rule gives d = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.

Each control gives d > 0 on at least one of the 11 pairs.

If a control gives d = 0, the outcome for that control is UNEXERCISED, not a pass.

The driver does not edit the command and does not rerun the cell.
