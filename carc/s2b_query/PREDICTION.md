# S2b query axis: registered prediction

Written before any run. Only the query axis changes: E0 = E1 = Swiss-Prot 2026_03 and Q0 is W1.

d is `multiset_delta` from `carc/shard/compare.py` on the full output lines of the stock search of (Q1, E) against the publication.

If an edit survives verification, the registered prediction is:

Targeted surviving edit: d_full = 0.
Targeted surviving modify without the modified-query rule: d >= 3.
Targeted surviving delete without N_Q1(Delta Q): d >= 1.

A control with d = 0 is UNEXERCISED. It is not a pass.

Reversed-direction clauses (Q0 = edited, Q1 = W1): modify exercises the
modified-query rule (control reuses old U_q for the modified query);
delete:none is an insertion once reversed and exercises N_Q1(Delta Q)
(control omits the neighborhood).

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
