# Chunked multiprocessing predictions

Written before any run. These lines are the registration. `d` is the integer from `carc/shard/compare.py` `multiset_delta`. Out_mp in the first two distances is multiprocessing run 1. A distance that disagrees with a committed value is a finding. The driver records the finding, leaves the command as written, and does not rerun the cell.

Under theta_nr, d(Out_mp, Out_single), d(Out_mp, Out_multi), and d(Out_mp run 1, Out_mp run 2) are 0.

Under theta_def, d(Out_mp, Out_single) may be >0, and d(Out_mp, Out_multi) is 0.

The theta_def run-to-run distance is recorded and is not predicted.

theta_nr keeps `--no-ranking` and `-k 0` on every output. Out_single uses `-b 2.0`. Out_multi and Out_mp use the cell `-b`. The three distances are predicted to be 0. A nonzero value on any of the three is a finding.

theta_def Out_single has no `-b`. Out_multi and Out_mp set `-b` to the cell value. The default target cap can retain different rows when the reference blocks differ, so the distance against single may be greater than 0. A zero on that distance agrees with the sentence. A positive value agrees with the sentence. The distance against multi is predicted to be 0, because those two outputs use the same command, including that `-b`. A nonzero value there is a finding.

The theta_def run-to-run distance has no committed value. A nonzero value stays on that comparison. It is not copied onto the distance against single or the distance against multi.
