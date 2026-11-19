# Maintained revision r2

This revision is not a qualification. Frozen historical qualifications are not invalidated.

The checks in `halo/maint_r2.py` record four findings from the 2026-11-18 audit. They do not edit `halo/contract.py`, `halo/update.py`, `nrec/nrec.py`, or `engineering/fast_update.py`. They do not replace a registered result.

Existing indexes are not relabelled. `pin_function` hashes a function together with the source text of its declared dependencies. That pin is not written back onto indexes that already exist, and those indexes are not given a new qualification label.

O1, O8, and the undischarged part of O6 stay open.

## Checks

- **F1.** `check_new_release_letters` calls `check_preconditions` on the full new-release letter sum and on each subset. The counts are integers. A full target of at least 256 MiB is a `ContractError` when the subset letter counts are small and positive.
- **F2.** `completion_valid_for_run` binds `completion.json` to a run identity. An early refusal does not report a marker that names a different run as valid for the new run. The old marker is not deleted.
- **F3.** `theta` is a required argument of the wrapper that calls the frozen update. Omitting it refuses before that update is called. The wrapper does not use the frozen update's default.
- **F4.** `pin_function` hashes `inspect.getsource` of a function and the source text of its declared dependencies. The regression stand-in is in `halo/test_maint_r2.py`, not `contract.ID_DELIMITERS`.

## Tests

`halo/test_maint_r2.py` covers those four regressions. These tests have not been executed.

`carc/maint/run_tests.sh` runs `python3 -I halo/test_maint_r2.py` and exits with that process's status. Running that script is not a qualification.
