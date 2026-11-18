# Provenance

Commit `700d18b2a31fae5353c31195781c7a886f25150d` on `frontier-invalidation`, parent `70824a807195d9a5362777cd111630c31f1daab8`. Scope is `git diff 70824a8..700d18b` plus the sources named below. This note records no timing result.

## 1. Default is full

`halo/ri_update.py` defines `update(..., theta: list = C.THETA, selection: str = "full")`. Inside the `selection` stage, `selection == "full"` calls `ri_format.select_sets(old, new_digests, new_lengths)`. The other accepted value, `"frontier"`, calls `frontier.select_sets_frontier(..., before=B, after=A)` with the module radii `B, A = 16, 32`. Any other string raises `ContractError` before load and returns `REFUSED`.

`halo/release_index.py` sets `select_sets = ri_format.select_sets` and `update = ri_update.update`. It also re-exports `select_sets_frontier`. That re-export does not change the default argument, so frontier mode is opt-in.

## 2. Qualified selector

`git diff 70824a8..700d18b -- halo/ri_format.py` is empty. `select_sets` in that file is the same function as the parent: full `nrec.sigma` on every retained entry, radii 16 and 32 at the call.

## 3. Same path after the selector

The branch is only which function runs in the `selection` stage. Both returns supply `delta`, `n_rec`, `removed`, and `sigma_calls`. The following code is one path: name-set assembly, discovery and replay with `*theta`, `check_preconditions`, `check_log`, `ri_format.encode_index`, and the completion-marker rename. `theta` still defaults to `C.THETA`. In `halo/contract.py`, `THETA_NR = THETA + ["--no-ranking"]`. This commit does not edit that definition.

`frontier_note` is built only after `select_sets_frontier` returns. Its keys, and the only keys added for `selection=="frontier"`, are:

- `selection` (`"frontier"`)
- `frontier_entries`
- `interior_entries`
- `runs`
- `n_retained`
- `length_breaks`
- `identity_breaks`
- `frontier_build_s`
- `signature_s`

`status.update(frontier_note)` runs on the published dict and again in the `except` handler, so a later-stage `REFUSED` or `INCOMPLETE` carries those keys. The frontier and interior sets stay out of status. Full mode leaves `frontier_note` unset, so the returned status has no `selection` key. An unknown mode, and an exception inside `select_sets_frontier` before the note is assigned, also leave those keys off.

`sigma_calls` is the shared count on the `PUBLISHED` dict (`chosen["sigma_calls"]`). It is not a `frontier_note` key.

## 4. Files in this commit

Added:

- `carc/frontier/PROTOCOL.md`
- `halo/frontier.py`
- `halo/test_frontier.py`
- `research/frontier/ARGUMENT.md`
- `research/frontier/INTEGRATION.md`
- `research/frontier/RESOLUTION.md`
- `research/frontier/REVIEW.md`

Edited:

- `halo/release_index.py`
- `halo/ri_update.py`

Absent from the diff: the parser, the index format (`halo/ri_format.py`), publication optimization, and grouped replay.

## 5. Frozen files

These four must stay byte-identical. `carc/frontier/PROTOCOL.md` prints the digests from `carc/bench/PROTOCOL.md`. `shasum -a 256` on this checkout matches. None of the four paths is in the diff.

| File | SHA-256 |
|---|---|
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |

## 6. Isolated checkout

Do not merge into, write into, or submit against `/scratch1/jjt_373/halo-carc/checkout`. Do not enable frontier by default. Do not write under `experiments/`. Do not edit `carc/bench`, `carc/nr`, `carc/batch`, `carc/osuite`, or `carc/ri`.

## 7. Open obligations

`carc/frontier/PROTOCOL.md`: "It does not discharge O1, O8, or the undischarged global-dependency part of O6."

O1, O8, and the undischarged global-dependency part of O6 stay open. The next protocol sentence is: "O1 stays open. O8 stays supported by finite tests only; this protocol has no second DIAMOND seed and does not claim determinism."

## 8. Integration defect

One, before registration. `carc/frontier/PROTOCOL.md` said frontier status reports `sigma_calls`, and that those scalar fields are attached as soon as selection returns, including when a later stage refuses. The refusal path copies `frontier_note` only. `sigma_calls` is written on the `PUBLISHED` dict and is absent from a refused frontier status.

## 9. Decision

Registration freezes the prepared refusal status. The protocol sentence now limits the `sigma_calls = 33730` check to a `PUBLISHED` frontier status and names the keys a later refusal actually copies. `halo/ri_update.py` is not edited for this. The kill table and the 500 trials are unchanged.
