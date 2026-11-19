# A4 review — maintained revision r2

Read `halo/maint_r2.py`, `halo/test_maint_r2.py`, `carc/maint/PROTOCOL.md`, and `carc/maint/run_tests.sh`. `halo/contract.py` was read for `THETA_NR`, `check_preconditions`, and `QUERY_INDEXED_MIN_DB`. `halo/update.py` was read for the frozen `update` signature and its three `F.halo` calls. The tests were not executed. This directory is not a qualification.

## New files, pinned bytes

`maint_r2.py` and `test_maint_r2.py` are additional modules. The four pinned files in this tree have the same SHA-256 as the ablation pins:

| File | SHA-256 |
|---|---|
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |

F1 through F4 live in `maint_r2.py`. They are not patched into `halo/update.py`. `run_tests.sh` changes to the clone root and execs `python3 -I halo/test_maint_r2.py`. The test writes its marker only inside a temporary directory. The script does not write under `/scratch1/jjt_373/halo-carc/checkout`.

`QUERY_INDEXED_MIN_DB` is `256 * (1 << 20)`. `check_preconditions` raises `ContractError` when database letters are at least that value, and the message contains `256 MiB` and the count. Database letters must satisfy `0 < n <= 2_000_000_000`. Query letters must satisfy `0 < n < 2_000_000_000`.

## The four regressions

F1. `check_new_release_letters` calls `check_preconditions` on the full new-release letter count, then on each subset. The test uses integer counts, expects `ContractError` mentioning `256 MiB` and the full count when the full target is `QUERY_INDEXED_MIN_DB` and the subsets are the small positive pairs `(4, 5)` and `(6, 7)`, expects the call at one byte under that constant to return, and expects `ContractError` when a subset database count is 0.

F2. `completion_valid_for_run` returns true only when `early_refusal` is false and the marker's `run_id` is the same string as the caller's run id. An early refusal with marker `run-previous` and caller `run-next` is false. The same marker is also false for caller `run-next` when `early_refusal` is false, and true for caller `run-previous` only when `early_refusal` is false. The test compares the marker bytes before and after those calls. The function does not delete or rewrite the marker.

F3. The wrapper's `theta` default is a sentinel. Omitting `theta` raises `ContractError` before `import update`. The frozen `update` creates its work directory on entry, before it reads `theta`, and its default is `THETA`. The test calls the wrapper with `theta` omitted and requires that the work directory is absent, so the call does not reach that default. The wrapper forwards `theta=theta` when the argument is present.

F4. `pin_function` hashes `inspect.getsource` of the function and the raw top-level assignment line of each declared dependency. The stand-in is `STAND_IN_DELIMITERS` in `test_maint_r2.py`. The assignment regex keeps the rest of that line, including the quoted value, and does not normalize it. The test inserts a space before `=` on that line and requires the pin to change. A comment-only edit elsewhere in the file leaves the pin unchanged. The stand-in function source is a different function from `contract.diamond_id` and does not name `ID_DELIMITERS`.

O1 stays open. O8 stays open. The undischarged part of O6 stays open.

Blocking findings: 0

Registration is not blocked by this directory.
