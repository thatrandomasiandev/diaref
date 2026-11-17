# Coordinator resolution of the P0 reviews

Sources: [profiling review](9f14cdba-faf4-403c-b1b2-01b4d385dc7e) in `profiling.md`, [memory review](ddd56913-1f39-4274-9853-e232bade41b2) in `memory.md`, [independent review](ba725a5c-a77e-4547-bd57-9717e15c757c) in `independent.md`. Checked against `halo/contract.py` lines 59–64 and `halo/update.py` line 29.

## Accepted

- `check_records` resolves `entry_hash` in `contract`’s globals. Job 14320249 counted `len(records)` inside a wrapper of `update.check_records`. C2 and the C2 half of C4 from that job are inferred. Pass C is rerun with a wrapper on `contract.entry_hash`. A zero count stops the job as a harness failure. A nonzero mismatch with n₀ + n₁ is reported and kept.
- Pass T and pass D in `results/p0.json` are reused. They did not share the defective counter. They are not rerun. `p0.json` is not overwritten.
- Child memory from 14320249 is unmeasured under the corrected rule, because validation used a 50 MB cutoff. The role numbers remain in that JSON as exploratory samples after a `comm` check. The new job confirms `/proc/<pid>/exe` against the production binary and does not use the cutoff.
- Budget figures are computed per repetition from the archived pass T fields, and the summary is the median of those three results. The published K1 denominator 8.917 s was T_U − M + 1.5 at column-wise medians (the median row of repetition 1). The corrected summary is the median of the three per-repetition values. The independent review’s table is the right shape; the correction job recomputes it on CARC from the JSON so the report does not depend on hand arithmetic.
- The signature-work factor is C7 / (2 |F̂|), from the correction job’s own observed C7 and recomputed frontier. The old 67.06 was C7 / |F̂|.

## Rejected or narrowed

- Rebuilding pass T and pass D into the new job. The profiling note’s “same node” remark is a preference, not a defect in the recorded walls. Counts and the memory method do not need that node.
- Treating inclusion N_rec ⊆ F̂ as permission to implement frontier invalidation. Inclusion lets the work-count factor be reported. Implementation stays outside P0.
- Leaving `P0_RESULT.md` unchanged. The memory note asked for that so the exploratory VmHWM table would not be erased. The corrected report is the deliverable. The previous text remains at commit `05093c2`. `results/p0.json` stays the byte record of job 14320249.
- A pre-exec `/proc/status` read on every child. The memory note suggested one discarded pre-identity sample on the long control only. The driver does that on the long control and does not keep any pre-confirmation sample as a child peak.
