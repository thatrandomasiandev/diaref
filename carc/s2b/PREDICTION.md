# S2b control predictions

Written before any search. Development data. The main cell predicts ordered bytes equal to the stock, or the job stops. These two lines are the control commitments. A later mismatch is a finding. The controls run only after the main cell's ordered bytes match and \(\tau = 0\). If the main cell stops, these predictions are not tested.

`d` is `compare.multiset_delta` of the control candidate against \(\mathrm{Out}(Q_1, E_1)\). \(d > 0\) is that integer.

C_no_deletion: d>0 = no

The omitted set is \(N_{E_1}(\Delta^-)\), the record window around deletion sites. The bit-score gate at `score_matrix.cpp:239-240` does not read \(L\), so a retained subject does not cross `--min-score 40` because the database length changed. The swipe score that gate reads is the score of that subject (`banded_swipe.h:342`). Assumption: that score does not read another record, so a deletion does not change the bitscore of a retained sequence. A retained subject that clears 40 was already printed by \(\mathrm{Out}(Q_0, E_0)\) and is already in the intersection. A retained subject that does not clear 40 is absent from the stock. After the main cell matches, dropping \(N_{E_1}\) leaves those rows in place. The sign is no under that assumption. A neighbor-created hit would falsify it. That failure is a finding.

C_no_modified: d>0 = yes

The omitted placement is the modified accession in both \(\Delta^-\) and \(\Delta^+\). The control treats that accession as retained, so the new sequence is not a discovery target and the old identity is not a deletion site. The intersection still carries the accession when the old sequence was printed. It does not carry the accession when the old sequence was not printed. Assumption: TE or W1 has a stock row on a modified accession that \(\mathrm{Out}(Q_0, E_0)\) did not print for that query. The new sequence can clear the bit-score gate when the old sequence did not, because the score is a function of the sequence. The admission premise does not decide the sign. The omitted set can drop that row, and the prediction is that it does. A modified count of zero, or a stock whose every modified subject was already an old target, falsifies it. That failure is a finding.
