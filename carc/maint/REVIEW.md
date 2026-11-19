# A4 review — maintained revision r2

`maint-r2` at `1dcd023`, working tree clean. The tests were not executed. This directory is not a qualification. Digests are `shasum -a 256`.

| File | SHA-256 |
|---|---|
| `halo/maint_r2.py` | `58a56907cf100c4621df6cea174c765bf68a29fe1edcc7c67638d0feae35df00` |
| `halo/test_maint_r2.py` | `b3bcb4c4d5ae4cc407da46111be9685c68335944ea96d8e34506c0d6ede212f0` |
| `carc/maint/PROTOCOL.md` | `8761ee78553d8ebaca326c4d220c4005e264095e2792cccb26d322a7a1ce4a0c` |
| `carc/maint/run_tests.sh` | `7bed6a70753a58b9453a8cc6f1b0f71061d0a122b42af5d59cbde208f8b2dac3` |
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |

`maint_r2.py`, `test_maint_r2.py`, `PROTOCOL.md`, and `run_tests.sh` were read. `contract.py` was read for `THETA_NR`, `check_preconditions`, and `QUERY_INDEXED_MIN_DB`. `update.py` was read for the frozen `update` signature; its digest matches the file whose three `F.halo` calls use `B, A = 16, 32`. `nrec.py` and `fast_update.py` were hashed and the source was not re-read.

## Pin

The pinned-input diff does not touch this tree. `1dcd023` has no change to these files, and the working tree is clean. There is no TE path, no TQ path, and no query walk in this directory. The F1–F4 verdict stands. `halo/maint_r2.py` and `halo/test_maint_r2.py` were not edited.

## The four regressions

F1 through F4 live in `maint_r2.py`. They are not patched into `halo/update.py`. `run_tests.sh` changes to the clone root and execs `python3 -I halo/test_maint_r2.py`. The test writes its marker only inside a temporary directory. The script does not write under `/scratch1/jjt_373/halo-carc/checkout`.

`QUERY_INDEXED_MIN_DB` is `256 * (1 << 20)`. `check_preconditions` raises `ContractError` when database letters are at least that value, and the message contains `256 MiB` and the count. Database letters must satisfy `0 < n <= 2_000_000_000`. Query letters must satisfy `0 < n < 2_000_000_000`.

F1. `check_new_release_letters` calls `check_preconditions` on the full new-release letter count, then on each subset. The test uses integer counts, expects `ContractError` mentioning `256 MiB` and the full count when the full target is `QUERY_INDEXED_MIN_DB` and the subsets are the small positive pairs `(4, 5)` and `(6, 7)`, expects the call at one byte under that constant to return, and expects `ContractError` when a subset database count is 0.

F2. `completion_valid_for_run` returns true only when `early_refusal` is false and the marker's `run_id` is the same string as the caller's run id. An early refusal with marker `run-previous` and caller `run-next` is false. The same marker is also false for caller `run-next` when `early_refusal` is false, and true for caller `run-previous` only when `early_refusal` is false. The test compares the marker bytes before and after those calls. The function does not delete or rewrite the marker.

F3. The wrapper's `theta` default is a sentinel. Omitting `theta` raises `ContractError` before `import update`. The frozen `update` creates its work directory on entry, before it reads `theta`, and its default is `THETA`. The test calls the wrapper with `theta` omitted and requires that the work directory is absent, so the call does not reach that default. The wrapper forwards `theta=theta` when the argument is present.

F4. `pin_function` hashes `inspect.getsource` of the function and the raw top-level assignment line of each declared dependency. The stand-in is `STAND_IN_DELIMITERS` in `test_maint_r2.py`. The assignment regex keeps the rest of that line, including the quoted value, and does not normalize it. The test inserts a space before `=` on that line and requires the pin to change. A comment-only edit elsewhere in the file leaves the pin unchanged. The stand-in function source is a different function from `contract.diamond_id` and does not name `ID_DELIMITERS`.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open.

Registration is not blocked by this directory.

Blocking findings: 0
