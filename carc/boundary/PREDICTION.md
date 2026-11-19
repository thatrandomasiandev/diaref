# Prediction

Written before any search. This is an exploratory factorial on development data. It is not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

No hypothesis is selected in this file.

H_end survives if and only if every outcome is a function of (first_q, last_q, first_e, last_e) alone, across both r draws and all ell.

H_align survives if and only if there exists w in {8,16,32,64} such that the outcome over ell is periodic with a period that divides w, and the outcome is not constant.

H_win is the remaining description: neighbor content changes the outcome. It is not a third statistical test. Report it only when H_end fails because the two r draws disagree.

A replicate difference stops the job before any hypothesis call.

If H_align survives, the outcome is H_align. The driver writes that and stops. It does not start another experiment.
