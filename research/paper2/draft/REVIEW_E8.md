# E8 review

Non-author reading of the Halo Replay draft. The author block was not scored. No paper section, `numbers.tex`, `CLAIMS.md`, or `main.tex` was edited.

Sources: `sections/abstract.tex`, `sections/introduction.tex`, `sections/evaluation.tex`, `sections/limits.tex`, `sections/conclusion.tex`, `sections/appendix.tex`, the `\Eeight`, `\Reorder`, and `\UniRefSlot` macros in `numbers.tex`, `CLAIMS.md` C9, `halo-s3-q4` `research/phase3/V2_RESULT.md`, and `research/phase3/STALL_15363305.md`.

## Checks

1. No sentence calls the UniRef50 v2 result a pass or a speedup. The sample sentence says it is not a pass against 1.5. The sentences that say faster name Swiss-Prot, including the title.

2. The sample sentence is `\UniRefSlot`: exact and ordered on every repetition, \(R_2=1.33\), stock CPU 2159.807 to 2193.437, update CPU 1576.029 to 1662.243, wall ratio 1.01, and not a pass against 1.5. Those are the half-up displays of the attempt-4 ledger.

3. The median row is stock CPU 2178.629, stock wall 1158.785, update CPU 1633.756, update wall 1149.684. Each is sorted index 1. The update median is repetition 0, not the middle row of the table.

4. The phase paragraph gives the clock cause. Stock-search wall is below stock-search CPU on all three repetitions. Fallback and insert wall exceed CPU by 1.191 to 1.752 seconds.

5. The controls passage says keep-old is the required failure, names the other five as not run, says the job was stopped at the compute budget, and says all six controls ran on Swiss-Prot. That matches the controls table in `V2_RESULT.md`.

6. The scan sentence uses 186.903 seconds and 1795 hours. The stall note's scan is 186.903070366 seconds, and \(186.903070366\times(100000\times 37040045)/(1000\times 107110)\) hours is 1795.376, which rounds to 1795.

7. C9 states the three-repetition sample result, \(R_2\), the CPU ranges, the wall ratio, the failed pass, keep-old, and the five controls that did not run. It does not say there is no registered sample result.

8. No Slurm job id appears in a section file outside a comment. No section file contains a job-id comment either.

paper_blocking_total: 0
