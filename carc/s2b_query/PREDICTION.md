# S2b query axis: registered prediction

Written before any run. Only the query axis changes: E0 = E1 = Swiss-Prot 2026_03 and Q0 is W1.

d is `multiset_delta` from `carc/shard/compare.py` on the full output lines of the stock search of (Q1, E) against the publication.

If an edit survives verification, the registered prediction is:

Targeted surviving edit: d_full = 0.
Targeted surviving edit without N_Q1(Delta Q): d > 0.

A control with d = 0 is UNEXERCISED. It is not a pass.

If no edit survives, the targeted outcome is UNCONSTRUCTIBLE and the driver does not build the untargeted file.

The untargeted file is a separate path and stays unbuilt: 10 deletions, 10 insertions and 10 modifications from `random.Random(20261127)`. Its only prediction:

Untargeted file (unbuilt): d_full = 0 only.

## What this prediction does not say

- Development equality is not O1. O1, O8 and the global-dependency part of O6 stay open.
- Phase (c) of job 14387477 is not a sufficiency result for the four distances.
- No speed claim. The result carries no timing field.
- Verification is registered false. It does not run the main cells and cannot support or kill the prediction above.

## What kills it

- d_full > 0 on any surviving edit kills "d_full = 0" for that kind.
- d without N_Q1(Delta Q) = 0 does not kill it. The control is UNEXERCISED and says nothing about whether N_Q1 is necessary.
