# Prediction

Written before any search. This is an exploratory test on development data. It is not O1, not S3, and not a speed claim. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. Development equality is not O1. The result has no speed field.

Phase (c) of job 14387477 is not a sufficiency result. This test does not open that job and does not treat that grid as sufficient.

Job 14394751 is not a pass. This test uses that job's draw file as the pair list. It does not treat that job's outcome as a result.

The line of a pair is the ordered list of twelve-field lines whose `qseqid` is q and whose `sseqid` is e. The twelve fields are `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`. A line changes when that list differs from the unreplaced database of the same arm. Absence versus presence is a change. A replicate difference is not scored as a changed line.

(i) the inside arm changes at least one line. If it does not, the gap arm is uninformative.

(ii) the gap arm changes at least one line.

(iii) P_rho^adv: the beyond arm changes no line.

A beyond-arm change stops the job.

A replicate difference stops the job.

An inside-arm failure is a result, not a pass, and the other arms still run.

The inside arm runs first. Its failure is known before the gap arm is interpreted.

A pass is (i), (ii), and (iii) together. An inside-arm failure, a gap arm with no changed line, a beyond-arm change, and a replicate difference are not a pass.
