# BLAST+ W1 resubmission runtime

Resubmits only the indices that timed out in job 14396279. Cell definitions and predictions are the frozen `CELLS.md` rows. This is not a speed claim. Development EXACT is not O1.

| Item | Value |
|---|---|
| Script | `carc/blast_shard/blast_array.sbatch` unchanged |
| W1 script | `carc/blast_shard/blast_array_w1.sbatch` |
| Array | 1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25 |
| Resources | 2 CPUs, 8 GB, 8 h |
| Review | `w1_resubmit_blocking_total: 0` |
| Runtime commit | `760012665c672233d489ebae4175b78e7825726d` |
| Isolated clone | `/scratch1/jjt_373/halo-carc/clones/blast-w1-760012665c672233d489ebae4175b78e7825726d` |
| Job | `14432682` array `1-25:2`, state PD at submit |
| Shared checkout | left at `054358295926d25abcc8b1da680a65a32298d805` |
| Output | `exploratory/blast-shard-w1-14432682/${TASK}` |

The header sentence that equates array length with the 26 registered cells is stale. The `#SBATCH --array` line is the submit check.
