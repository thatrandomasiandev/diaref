# Prediction

Written before any search. This is an exploratory diagnostic on development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

For target e at index i in E, W_a,b(e) is the record tuple (E_{i-a}, ..., E_{i-1}, e, E_{i+1}, ..., E_{i+b}), with (a, b) <= (16, 32), in stock order, truncated at the ends of E. These are record offsets. The letter halo is a different construction.

P_win: if W_16,32(e) appears contiguously in context C, then line_q,e(Out_theta_nr(q, C; L)) equals line_q,e(Out_theta_nr(q, E)).

A present line equals stock only when the twelve fields match the recorded stock line. Absence on both sides is equality. A present-versus-absent difference, or different bytes, is a counterexample.

Prediction: P_win holds in all 51*5=255 runs. One counterexample falsifies it.

Prediction: (16,32) equals stock for all 11.

A difference between the two replicates of a radius cell is nondeterminism under --threads 2. It outranks P_win. The run records it and stops before the next cell. It does not retry.

No mechanism is claimed.
