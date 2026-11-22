# A4 review notes — collection round 3 (2026-11-21)

Reviewer only. No submits. Shared checkout not moved.

## Checkpoint

- Branch `p2-pilots` and `BLAST_MINSEQ.md` at `d33ca771`: verified locally.
- Frozen files clean locally.
- Shared checkout at `0543582` and in-flight job states: **not verified** (SSH to discovery timed out). Treated as unverified, not as false.

## A1 / BLAST+

`carc/blast_shard/RESULT.md` records step 1 and TE C0 from 14396279. Steps 2–5 for 14432682 correctly refused while outputs are unopened. No C4 finding. No false W1 pass.

## A2 / S3 gate

§0 ruling recorded in `research/phase2/S3_DESIGN.md`. Gate items still missing: \(L^\star\) at \(2\times10^9\), fixed \(m_D\), integer \(C_{\mathrm{S3}}\le 3000\), `HALO_S3_SUBMIT=APPROVED`. R5 blocking 0 holds on the current draft. No S3 submit. No silent \(m_D\) change.

## A3 / gaps and papers

`GAP_COUNTS.md` separates \(\mathcal{G}_E\) from `stream_short_of_radius_*`. Both confirm/refute answers are supported by the cited predicates. Census field rename is reporting-only.

## Blocking totals this round

| Review | Total |
|---|---:|
| R5 (unchanged draft) | 0 |
| independent R4 on MODEL after Q0/TE rows | 1 (Q0 result.json not re-readable) |
