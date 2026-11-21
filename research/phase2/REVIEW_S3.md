# R5 independent S3 review

Reviewer: R5
Scope: `research/phase2/S3_DESIGN.md`, `carc/s3/PROTOCOL.md`, every `carc/s3/*.sbatch`, the F3 sentence in `research/PATH_FORWARD.md`, and `HANDOFF_P2.md` only for the rule that S3 is not started.

## Blocking checks

1. **Sbatch approval guard:** PASS. All three sbatch files check `[[ "${HALO_S3_SUBMIT:-}" != "APPROVED" ]]` immediately after `set -euo pipefail` and exit 2 before any installed search. With `HALO_S3_SUBMIT` unset, empty, or any value other than exactly `APPROVED`, the templates refuse before search. Even with approval, the current templates only print scaffold messages and exit 3.
2. **No development W1 or TE as S3 data:** PASS. The design restricts S3 evidence to the fresh workload lists `Q`, `Q_1e4`, and `Q_1e3`, and explicitly says W1 and `T_E` may inform mechanics only, not S3 evidence.
3. **No invented sizing or release-pair values:** PASS. The draft keeps `n`, `L`, `L*`, `|Delta|`, `|Delta^+_rec|`, and the halo-cost ratio unknown until sizing. The UniRef50 2026_04 release-note cluster count is explicitly not treated as `n` or `L`; 2026_03 remains unresolved.
4. **No speed result claimed:** PASS. Q3 says no speedup prediction, and Q4 is framed as a conditional prediction on `|Delta|`, candidate-set size, and equal CPU-hours, not as an observed result.
5. **Q4 failure trigger matches F3:** PASS. The design quotes the F3 action from `research/PATH_FORWARD.md`: "Keep the paper and change its claim: exactness and reproducibility at scale with measured cost, not speed."
6. **Not already registered:** PASS. Both the design and protocol state that S3 is a draft/unsubmitted/unregistered scaffold and must not be submitted until approval and R5 blocking 0. `HANDOFF_P2.md` also says S3 was not started.

## Non-blocking observations

- CPU-hour totals remain symbolic because sizing has not landed. This is acceptable under the requested review standard.
- UniRef50 2026_03 is not extracted. This is acceptable as a blocker to running release-pair cells, not a blocker to leaving the draft unsubmitted.

s3_design_blocking_total: 0
Verdict: do not submit.
