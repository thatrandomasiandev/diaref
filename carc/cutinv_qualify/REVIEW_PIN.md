# DIAMOND Binary Pin Re-Review

Reviewer: R6

Scope:

- `cutinv/discovery.py`
- `cutinv/replay.py`
- `carc/cutinv_qualify/driver.py`
- `carc/cutinv_qualify/PROTOCOL.md`
- `cutinv/contract.py` basename admission check only

Required DIAMOND binary:

`/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

Required SHA-256:

`598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

## Verdict

No blocking pin issues found.

## Checks

### Absolute DIAMOND pin in discovery and replay

PASS. `discovery.py` and `replay.py` both define `DIAMOND_BINARY` as the required absolute path. Their DIAMOND `makedb` and `blastp` paths are built and executed through `build_makedb_argv`, `run_makedb`, `build_blastp_argv`, and `run_blastp` with `diamond=DIAMOND_BINARY`. I did not find a DIAMOND `makedb` or `blastp` call in these files using the bare name `diamond`.

### Driver hash gate before search

PASS. `driver.py` pins `DIAMOND_BINARY` to the required absolute path and `DIAMOND_SHA256` to the required digest. `run()` calls `verify_diamond_binary()` before iterating over S2 cells, before loading query controls, and before any `run_cutinv(...)` call that can start a search or update. A hash mismatch raises `QualificationError`, is recorded as `FAIL`, and returns `1`; there is no continuation into job work after the mismatch.

### Self-check side effects

PASS. `self_check()` does not call `verify_diamond_binary()` or `sha256_file()`, so it does not open the DIAMOND binary. It also monkey-patches `subprocess.run` to raise before importing the relevant modules, so a subprocess attempt during self-check would fail immediately. The self-check does read the local query result JSON for control validation, but that is not the DIAMOND binary and is not a subprocess.

### Command contract and theta pin

PASS. The reviewed contract admits DIAMOND `makedb` only when `Path(argv[0]).name == "diamond"` and `argv[1] == "makedb"`, so the required absolute path is not rejected by basename. For `blastp`, the same basename check accepts the absolute path, and `validate_diamond_argv()` requires `theta*_nr` to include `--algo 0` and `--dbsize L`; missing or changed values refuse before the search subprocess in the reviewed call sites.

### Protocol consistency

PASS. `PROTOCOL.md` requires the same absolute DIAMOND path and SHA-256, states that the qualification refuses before the first search unless the hash matches, preserves the qualified `theta*_nr = theta_nr + --algo 0 --dbsize L` command shape, and states that DIAMOND and BLAST+ are not run by `--self-check`.

pin_recheck_blocking_total: 0
