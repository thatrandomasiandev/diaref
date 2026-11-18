# Algorithm and test review

Read-only. Nothing was executed: no Python, no unit tests, no Slurm. The kill table was not edited. This note is not a Phase A result and not a speedup claim. O1, O8, and the undischarged global-dependency part of O6 stay open.

## Verdict

No blocking defect before registration.

`select_sets_frontier` returns the same \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\) as `select_sets`. It changes which retained indices are passed to `nrec.sigma`. \(N_{\mathrm{rec}}\subseteq F\). The W1 numbers are the protocol threshold. When both break counts are 0, the local run coordinate is the protocol predicate, including equality. No off-by-one showed up. The test file still has 26 methods, `SEED = 20261117`, and `TRIALS = 500`.

## 1. Sets

Intended equality, and what the code does:

\[
\Delta^{F}=\Delta^{\mathrm{full}},\qquad
R^{F}=R^{\mathrm{full}},\qquad
N_{\mathrm{rec}}^{F}=N_{\mathrm{rec}}^{\mathrm{full}},\qquad
N_{\mathrm{rec}}\subseteq F.
\]

\(N_{\mathrm{rec}}^{F}=\{i\in F:\sigma_{\mathrm{old}}(p_i)\ne\sigma_{\mathrm{new}}(i)\}\), with the same `nrec.sigma` call and the same byte comparison as `select_sets`.

- \(\Delta\) is `old.pos.get(digest) is None`. A position that is not an in-range `int` raises `ContractError` instead of being signed. `load_index` does not build that position.
- \(R\) is one scan of `old.identities` against one `set` of the new digests, in old-index order. Same construction as `H1` in `select_sets`.
- \(N_{\mathrm{rec}}\) is filled only inside the loop over \(F\). The inclusion is by construction. An interior index is omitted. A \(\Delta\) index is omitted.

`nrec.sigma` reads identities and lengths only. It does not read the focal identity or the focal length. On a certifying run the before walk stays in \([s(i_0), s(i))\) and the after walk stays in \([t(i), t(i_1))\). Every record those walks name has `old.identities[p] ==` the new digest and the same positive stored length, so the segment bytes match. An interior index is therefore in neither \(N_{\mathrm{rec}}\). The ten W1 frontier entries with equal signatures (\(16{,}865-16{,}855\)) stay in \(F\) and are still signed. That is the same rule, not a third set.

## 2. Kill table

The table in `carc/frontier/PROTOCOL.md` is the Phase A threshold, fixed before the first run. This review does not edit it. A mismatch on the run is the result.

The names match the code on the check the protocol actually applies.

| Name | Code |
|---|---|
| runs | One per maximal certifying run. A guard failure is not a run. |
| frontier, \(\|F\|\) | Retained indices that are not interior. |
| interior | Retained indices that pass both inequalities inside a certifying run. |
| frontier `sigma_calls` | `+= 2` once per frontier index, including equal signatures. That is \(2\|F\|\). |
| full `sigma_calls` | `select_sets`: two calls on every retained index. |

`length_breaks` and `identity_breaks` count retained entries that fail the corresponding guard. An entry that fails both increments both and is still one frontier index.

The protocol's independent predicate ignores those guards. The code does not. The two partitions are the same object when both counters are 0, because every retained entry then passed both guards, and a failure is counted on the outer visit rather than dropped. The table requires those two zeros, and the protocol already says not to reinterpret the predicate otherwise. Under that line: runs \(8657\), \(\|F\|=16865\), interior \(548644\), frontier calls \(33730=2\times16865\), full calls \(1131018=2\times565509\), and \(\|F\|+\) interior \(=565509\) retained. Those are identities among the frozen numbers, not a new measurement.

## 3. Local coordinates and the predicate

When both break counts are 0, the certifying runs are the maximal retained intervals with \(p_{i+1}=p_i+1\). On a run \([i_0,i_1]\), code half-open \([i,j)\), the locals are

\[
\mathrm{start}(k)=s(k)-s(i_0),\qquad
\mathrm{end}(k)=t(k)-s(i_0),\qquad
\mathrm{total}=t(i_1)-s(i_0).
\]

`total` is \(\sum L+(\mathrm{span}-1)\). That is the residues in the run plus the separators strictly between them. There is no separator before \(i_0\) and none after \(i_1\). Then

\[
\mathrm{start}-\mathrm{before}\ge 0 \iff s(k)-16\ge s(i_0),
\]
\[
\mathrm{end}+\mathrm{after}\le\mathrm{total} \iff t(k)+32\le t(i_1).
\]

Same inequalities as the protocol, including equality. Restarting each run at local 0 is \(s(k)-s(i_0)\); the file prefix cancels. This is the predicate, not a one-position shift of it.

The \(\pm 1\) mistakes that would still leave many equal signatures matching are already pinned, so they are not holes:

- `end + after <= total + 1`, or `total` computed with `span` separators, marks the appended-record case interior. \(t(Y)+32=b+1\), and the old side is `E` while the new side is `S`. `test_after_boundary_is_signed_when_the_edge_changes` requires that index in \(F\) and in \(N_{\mathrm{rec}}\).
- `start - before >= -1` marks the predecessor case interior. Local start of \(Y\) is 15, so \(s-16=-1\), and the right side still holds. `test_left_boundary_is_signed_when_the_edge_changes` requires that index in \(F\) and in \(N_{\mathrm{rec}}\). `before=7` on the length-5 pair requires an empty interior.
- A strict inequality drops the equality case. On 25 length-1 records only index 8 meets both sides with equality, and `test_exact_radius_boundary_on_length_one_records` requires interior `{8}`. `before=6` requires index 1 interior. Zero radii require the last record interior, where `end == total`.

No further off-by-one. No counterexample.

## 4. Tests

26 methods. `SEED = 20261117`. `TRIALS = 500`. Both constants are the protocol values.

Differential 18, Refusals 4, Randomized 1, Locks 3.

Every case the protocol assigns to this file has a method: identical releases; insertion, deletion (including index 15 of a length-1 run), replacement, move, and reversal; one-record and file-edge signatures; transitive length-3 records; the length-1 radius boundary and the length-5 separator boundary, both with a recorded `sigma` call list; the appended record one position past \(b\); the predecessor one position before \(a\) with the right side still inside the run; header-only and distant edits; equal sequences with distinct ids; a planted length disagreement at a run start and one in the middle of a run; a planted `pos`/`identities` disagreement; zero radii; empty releases; duplicate-id refusal; duplicate-hash refusal by patching `entry_hash`; `nrec.selection` duplicate refusal; negative radii and ragged arrays; the default `selection="full"`; the unmodified `select_sets` source. The randomized method is one method and 500 trials.

No protocol case for this file lacks a test. The W1 in-process partition and the Phase B byte checks are the registration run, not methods in this file.

## 5. The 500-trial matrix

The matrix is intact. `test_seeded_transformations_match_full_signatures` still draws from `random.Random(SEED)` until `done == TRIALS`, and it still calls `compare`. At radii 16 and 32, `compare` checks \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\) against the direct `sigma` loop and against `select_sets`. The other 25 methods are additional cases. They do not reduce `TRIALS`, change `SEED`, or replace that oracle.

## 6. What this does not close

No set-equality bug turned up, so nothing here has to be written into the matrix before registration. The docstring bound on frontier entries inside certifying runs is not a selection defect. O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open. Phase A is still the execution of the threshold as written.
