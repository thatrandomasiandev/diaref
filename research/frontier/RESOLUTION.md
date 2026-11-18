# Resolution of the frontier review

The review is `research/frontier/REVIEW.md`. Nothing in that review was executed, and nothing here was executed after it.

## Accepted and changed

**D-cond.** A `ReleaseIndex` whose `pos` is not the inverse of `identities` could certify an entry whose old `sigma` reads a different identity than the new digest. `load_index` does not build that object. The length guard already refused the same class of planted array. The identity link now has the same rule: a run starts or extends only when `old.identities[p]` equals the new digest and the lengths match. A failure is in \(F\) and is signed. `identity_breaks` counts it. On a well-formed index the count is 0, so the W1 kill counts are unchanged.

**T1.** `test_length_break_inside_a_run` plants the disagreement at index 15 of a length-1 run and requires indices 8 through 13 to be in both \(N_{\mathrm{rec}}\) and \(F\).

**T2.** `test_after_boundary_is_signed_when_the_edge_changes` is the reviewer's appended-record input. `Y` satisfies \(t+A=b+1\).

**T3.** `test_midfile_deletion_is_not_one_run` deletes `s15` from thirty length-1 records and requires an empty interior and index 12 in \(N_{\mathrm{rec}}\).

**T4.** `test_identity_map_disagreement_is_not_certified` is the D-cond input.

**P1.** The draft protocol now stops Phase A unless the registration commit's `sha256(inspect.getsource(select_sets))` matches. This draft does not embed that digest. Computing it would import the module, which this preparation does not do. The substring test remains a tripwire, not the pin.

**P2.** When both break counts are 0, Phase A must set-compare \(F\) with the P0 predicate on the same arrays, not only compare counts.

**P3.** The in-run length break is in the unit file, which Phase A runs. W1 itself is still expected to have zero breaks.

**P4.** The frontier scalars are stored as soon as selection returns and are copied onto a later refusal. They are not part of the m8 or the index.

**Doc bound.** The selector docstring no longer says \(|F|\le r\cdot(\ldots)\) when guard failures sit outside the runs.

## Not accepted as written

The review's left-side sketch, old `X`(14), `Y`(40) and new `W, X, Y`, does not isolate a left off-by-one. `Y` is the last record of that run, so \(t(Y)+A\le b\) already fails and a bug `start - before >= -1` would not mark `Y` interior. The added test gives `Y` a successor long enough that the right side passes. Only the left inequality keeps it in \(F\), and the old `E1` versus the new separator makes it an \(N_{\mathrm{rec}}\) entry.

## Left unchanged

The review's verdict on reachable inputs stands: with `load_index` and `bind_records`, interior signatures match, and the default update still calls `select_sets`. No coordinate change. No kill-count change. `select_sets` was not edited.
