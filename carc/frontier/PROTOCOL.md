# Draft qualification: frontier invalidation

**Not registered. Not submitted. Tests have not been executed. Qualification has not occurred.**

This file is the protocol a later registration commit would freeze. It is not that commit. Do not submit a job from it. Do not write a runner that changes the kill thresholds below. Do not run it on the Mac.

The paired control is a same-job `selection="full"` indexed update. Job 14322894's wall of 16.158741315826774 s is one historical run of the full selector, on another checkout. It is context, not the control, and it is not a \(3\times\) measurement. W1 is development data. W2 is not in this protocol. No new holdout is drawn.

## What a pass does not mean

A pass says that, on the cases below, the frontier selector produced the same \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\) as `select_sets`, and that the frontier update published the same candidates, ordered subset FASTAs, m8 bytes, tripwire, next index, and completion marker as the full indexed update and as `halo.update`.

It does not discharge O1, O8, or the undischarged global-dependency part of O6. O1 stays open. O8 stays supported by finite tests only; this protocol has no second DIAMOND seed and does not claim determinism. Ranking remains off because the caller passes \(\theta_{nr}\). Single-block layout and the 256 MiB algorithm bound remain refusals in `check_preconditions` and `check_log`. Finite byte equality is not universal exactness.

## Kill thresholds, fixed before the first run

Phase A stops, keeps the directory, and does not start Phase B if any of these fail. Do not edit the numbers after the first Phase A attempt. A mismatch is the result.

On Swiss-Prot 2026_01 \(\to\) 2026_03, using the loaded index and the one new-release scan, with `length_breaks = 0`:

| Quantity | Required value |
|---|---:|
| \(\|\Delta\|\) | 10239 |
| \(\|R\|\) | 9118 |
| \(\|N_{\mathrm{rec}}\|\) | 16855 |
| retained | 565509 |
| runs | 8657 |
| \(\|F\|\) | 16865 |
| interior | 548644 |
| frontier `sigma_calls` | 33730 |
| full `sigma_calls` | 1131018 |
| `length_breaks` | 0 |
| `identity_breaks` | 0 |

The check is set equality of \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\) between `select_sets` and `select_sets_frontier`, plus \(N_{\mathrm{rec}}\subseteq F\). The counts identify this pair. They are not a substitute for the sets. If `length_breaks` or `identity_breaks` is not 0, stop as an index-invariant failure and do not reinterpret the P0 counts.

`halo.update` returns \(\Delta\) and \(N_{\mathrm{rec}}\) as counts and does not return the sets. Phase B compares those counts, the candidate lists, and the output bytes. The set comparison for the two indexed updates is against `select_sets` on the Phase A arrays. Phase B calls `update` with the qualified `I0.idx` only after `build_index` of \(E_0\) is byte-identical to that file.

When both break counts are 0, Phase A also builds the P0 predicate on the same arrays and requires the frontier sets to be equal, not only the counts. That predicate is: \(s(0)=0\), \(s(i+1)=s(i)+L_i+1\), \(t(i)=s(i)+L_i\); maximal runs of retained indices with \(p_{i+1}=p_i+1\), ignoring the length and identity guards; interior when \(s(k)-16\ge s(i_0)\) and \(t(k)+32\le t(i_1)\); \(F\) is retained minus interior. A count-preserving swap of equal-signature entries between \(F\) and the interior fails this check. It cannot by itself change \(N_{\mathrm{rec}}\).

`halo/test_frontier.py` must exit 0. Its constants are `SEED = 20261117` and `TRIALS = 500`. A source change to either constant is a different protocol. The file has 26 test methods. The methods added for the review are the in-run length break, the after-side and left-side boundary edits, the mid-file deletion, and the planted `pos`/`identities` disagreement.

## Cases

Phase A, no DIAMOND, on a compute node:

- `python3 -I halo/test_frontier.py`. Twenty-six methods. The randomized method is 500 deterministic trials, not 500 methods. The methods cover identical releases; insertion, deletion (including a deletion at index 15 of a length-1 run), replacement, move, and reversal; one-record and file-edge signatures; transitive length-3 records; the length-1 radius boundary and the length-5 separator boundary, including a recorded `sigma` call list so an equal signature cannot hide a skipped edge; an appended record that changes the marker one position past \(b\); a predecessor that changes the marker one position before \(a\), with the right side of that entry still inside the run; header-only and distant edits; equal sequences with distinct ids; a planted length disagreement at a run start and one in the middle of a run; a planted disagreement between `pos` and `identities`; zero radii; empty releases; duplicate-id refusal; duplicate-hash refusal by patching `entry_hash` in memory; `nrec.selection` duplicate refusal; negative radii and ragged arrays; the default `selection="full"`; and the unmodified `select_sets` source.
- Then the W1 partition, in process, against `select_sets` on the same arrays. Build \(I(E_0)\) first. `sigma` from the loaded index must match `sigma` from the parsed old release at all 574627 positions before the partition is treated as the kill check. That comparison is outside \(T_U\).

Phase B, only after Phase A passes, same node, \(\theta_{nr}\), production binary SHA-256 prefix `598df3d1`:

One frontier indexed update, one full indexed update, and one `halo.update`, same query, cache, and releases.

Required equalities, sets or bytes, not counts alone:

- \(\Delta\), \(R\), \(N_{\mathrm{rec}}\) across all three;
- candidate pairs;
- bytes of `P_disc.faa`, `P_q.faa`, and `P_rep.faa` in the order written;
- m8 bytes, and those bytes' SHA-256 equal to `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`;
- tripwire 0, `PUBLISHED`, and `load_completed` accepting the marker, on both indexed updates;
- the two next indexes byte-equal to each other and to `build_index` of the new release.

A `PUBLISHED` frontier status must report `selection = frontier`, `sigma_calls = 33730`, `frontier_entries = 16865`, `length_breaks = 0`, and `identity_breaks = 0`. Full status must not contain `selection`. Its `sigma_calls` must be 1131018. `operations.new_entry_hash` is the scan length 575748, not a tracer, and `query_entry_hash` is 0.

`sigma_calls` is written only on the `PUBLISHED` dict, from `chosen["sigma_calls"]`. It is not part of `frontier_note`. A later `REFUSED` or `INCOMPLETE` copies `frontier_note` (`selection`, `frontier_entries`, `interior_entries`, `runs`, `n_retained`, `length_breaks`, `identity_breaks`, `frontier_build_s`, `signature_s`) and does not carry `sigma_calls`. This qualification does not change that refusal shape. The pass checks above apply to `PUBLISHED` statuses. The W1 counts, the 500 trials, and the fixtures are unchanged.

The registration commit that authorizes a run stores `sha256(inspect.getsource(ri_format.select_sets))` and Phase A stops if the running function does not match. This draft does not embed that digest. Hashing `ri_format.py` is not a substitute for the function-source pin, and the substring check in the unit test is not that pin either.

Do not monkeypatch `read_fasta_fast`, `entry_hash`, `sigma`, `check_records`, or `diamond_id` during Phase B. Those source pins are load refusals if the function text changes. The in-memory patch in the unit test is restored before the process exits and is not used on the W1 process.

## Clocks

Record separately, for the frontier update: `frontier_build_s`, `signature_s`, the `selection` stage, and `total_s`. Record `total_s` and the `selection` stage for the full indexed update, and `total_s` for `halo.update`. `frontier_build_s + signature_s` is not required to equal the stage. The residual is reported. None of these clocks is a pass condition and none is a speedup. Do not divide \(1{,}131{,}018\) by \(33{,}730\) and call the quotient a time ratio.

## Inputs

| File | md5 prefix |
|---|---|
| Swiss-Prot 2026_01 | `5245b194` |
| Swiss-Prot 2026_03 | `bc9d3985` |
| `q1000.faa` | `73885735` |

The cache is the \(\theta_{nr}\) W1 cache, with `reference_sha256` and `reference_n`. The binary is the production binary. No diagnostic binary.

## Frozen hashes that must match before and after

From `carc/bench/PROTOCOL.md`. The runner recomputes them. A difference stops the job before Phase A.

| File | SHA-256 |
|---|---|
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |

Also hash, and write into the result, without treating them as frozen: `halo/frontier.py`, `halo/test_frontier.py`, `halo/ri_update.py`, `halo/ri_format.py`, `halo/release_index.py`, and this protocol. The registration commit that later authorizes a run stores those hashes in a new `REGISTERED.json`. This draft does not.

## Resources, when a run is separately authorized

One non-exclusive EPYC 7513, `--constraint=epyc-7513`, 8 CPUs, 16 GB, 60 minutes, account `biyik_1165`, partition `main`. Output under `/scratch1/jjt_373/halo-carc/exploratory/frontier-<jobid>/`.

Use a clone of branch `frontier-invalidation`. Do not merge into, write into, or submit against `/scratch1/jjt_373/halo-carc/checkout`. Do not cancel or modify job 14328870. Do not write under `experiments/`. Do not edit `carc/bench`, `carc/nr`, `carc/batch`, `carc/osuite`, or `carc/ri`.

## Stopping

Stop on the first failed equality, nonzero tripwire, refusal, DIAMOND failure, hash mismatch, or kill-count mismatch. Keep the directory. Do not retry, redraw, or drop a case. A Phase A failure does not start Phase B. An infrastructure failure is kept and is not repaired inside the same job.
