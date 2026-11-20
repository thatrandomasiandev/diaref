# Prediction

Written before any search. This is an exploratory test on development data. It is not O1, not S3, and not a speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. The result has no speed field.

Phase (c) of job 14387477 is not a sufficiency result. This test does not open that job and does not treat that grid as sufficient.

The line of a pair is the ordered list of twelve-field lines whose `qseqid` is q and whose `sseqid` is e. The twelve fields are `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`. A line changes when that list differs from the unreplaced embedding of the same half. Absence versus presence is a change. A replicate difference is not scored as a changed line.

at least one pair with e in G_E changes its line under a replacement outside Halo's halo and inside reference rho.

no pair with e not in G_E changes.

P_rho: zero changed lines when the halo is built at reference rho and the replacement is the first record beyond that halo.

A control-pair change stops the job before the rho half.

A replicate difference stops the job.

If no gap pair changes, the outcome is "gap not exercised", not a pass, and the rho half still runs only when no control changed.

A pass is those three predictions together. A control change, a replicate difference, and gap not exercised are not a pass. P_rho is reported only when the rho half finishes. Zero changed lines there is P_rho. Any changed line there is a failure of P_rho.
