# Phase-2 round results (close-out)

Review status uses ruling 1: registered iff registration commit ≺ submit, commit unchanged, and independent blocking = 0. Review completed after submission is recorded where applicable.

| Job | Role | Slurm | Review status | Artifact |
|---|---|---|---|---|
| 14396279 | BLAST+ array | 13 COMPLETED (TE), 13 TIMEOUT (W1) | registered (R1-A = 0); aggregation partial | `AGGREGATE.json`, `TASK_SUMMARY.json`, `REGISTRATION.json` |
| 14396179 | Adversarial gap | COMPLETED | registered (R3 = 0); not a pass (`inside_failed`) | `gap-adv-14396179.result.json`, `…BEYOND_SIDE_REPORT.json` |
| 14396278 | s2b_rev verify | FAILED | exploratory (pre-fix) | prior; see RUNTIME |
| 14396462 | s2b_rev verify | FAILED | exploratory (argv miss) | `s2b-rev-14396462.out` |
| 14396700 | s2b_rev verify | FAILED | exploratory (m8 parent missing) | `s2b-rev-14396700.out`, `blastp-R_ins-e0-r0.log` |
| — | s2b_rev main cells | not run | n/a | verify never cleared |
| 14396327 | query main (old table) | COMPLETED | exploratory | `s2b-query-14396327.result.json` |
| 14396463 | query main (corrected) | COMPLETED | registered (R1-C = 0); modify control BELOW_THRESHOLD | `s2b-query-14396463.result.json` |
| 14396152 | UniRef50 nested extract | FAILED | exploratory (`registered: false`) | `uniref50-pair-14396152.STAGE.txt` |

Independent review: `research/phase2/REVIEW_INDEPENDENT.md` (`independent_r1_blocking_total: 0`, `independent_r3_blocking_total: 0`, `independent_r4_blocking_total: 2` then MODEL fixes in `6ecfba9`, re-check pending).
`BLAST_MINSEQ.md` committed in `d33ca77` before BLAST science was read.
