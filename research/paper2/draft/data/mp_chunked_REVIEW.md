# Chunked multiprocessing pilot review

Reviewer R1. This review read `carc/mp_chunked/PROTOCOL.md`, `PREDICTION.md`, `driver.py`, and `mp_chunked.sbatch`, and compared the init argv, the worker argv, the shared `--parallel-tmpdir`, and the body concatenation with `carc/mp/PROTOCOL.md`. It did not edit those files, did not edit `carc/mp`, did not submit a job, and did not run DIAMOND.

`python3 -I carc/mp_chunked/driver.py --self-check` exited 0:

```
self-check ok c(0.1)=3 c(0.05)=5 c(0.025)=9 chunk-count 1 at b=0.1 stops before workers theta_nr three distances are 0 theta_def run-to-run is not predicted
```

`L = 209017843`. `c(b) = ceil(L / (b * 1e9))`. The registered pairs are `P = 2` with `b = 0.1` and `c = 3`, `P = 4` with `b = 0.05` and `c = 5`, and `P = 8` with `b = 0.025` and `c = 9`. `driver.py:93-96` and `161-168` keep those pairs and that ceiling. `PROTOCOL.md:13-21` states the same table.

## Procedure

`carc/mp/PROTOCOL.md:60-67` is the init argv (`--multiprocessing --mp-init --parallel-tmpdir`) and the worker argv (`--multiprocessing --parallel-tmpdir`, without `--mp-init`). `carc/mp_chunked/PROTOCOL.md:76-86` copies both lists. `driver.py:281-293` builds them the same way as `carc/mp/driver.py:159-171`. Init is one `run_one` (`driver.py:676-679`). The `P` workers are a later `Popen` launch (`323-352`, `686-692`). A direct check of the builders put `--mp-init` on init and left it off the worker, with both argv values ending in the same `--parallel-tmpdir` path.

`carc/mp/PROTOCOL.md:86` passes `$PAR` and does not append a job id. `measure_mp` uses one `run_dir / "parallel"` for init and for every worker (`driver.py:675-689`). `launch_and_wait` starts the whole list, then waits (`323-352`). The source contains one call of `launch_and_wait`, inside the closure that `start_mp_workers` runs only when the gate is true (`430-434`, `686-692`).

`carc/mp/PROTOCOL.md:100-106` concatenates `$OUT_000000`, `$OUT_000001`, and so on in ascending query-chunk index, with no bytes inserted, and leaves the master `$OUT` out of the body. `driver.py:437-452` is the same join as `carc/mp/driver.py:266-281`. Indexes come from the six-digit `align_todo` selection (`108`, `380-392`), the same regex as `carc/mp/driver.py:89`. A two-chunk fixture joined to `b"A\nB\n"` while the master file stayed `b"MASTER"`.

## Checks

The chunk gate counts nonempty lines inside each six-digit `align_todo` file (`395-427`). Three files with one line each produced `observed_reference_chunks = 1`, `c_b = 3`, `b = 0.1`, and an empty worker launch. Two lines at `b = 0.1` likewise left the workers unstarted. `start_workers` is true only when every selected file has that same line count, no other `align_todo` name is present, and the count equals `c(b)` (`415-423`, `430-434`). `run_grid` raises `stop_for_gate` when the workers did not start (`797-803`, `732-745`). `main` returns 2 (`1082-1090`). `b` stays the cell value (`681-682`, `404-407`).

`PREDICTION.md:5` and `driver.py:37-39`, `513-520`, and `541-544` predict 0 for all three theta_nr distances. `PREDICTION.md:7-9` and `driver.py:521-528` predict theta_def against multi as 0, record the distance against single as `may be >0`, and set the theta_def run-to-run prediction to `not predicted`. `judge` returns the three distances on their own keys (`506-511`). A theta_def call with distances `(0, 0, 4)` kept `d_mp_single = 0`, `d_mp_multi = 0`, and `d_mp_run_to_run = 4`, with `prediction_holds` true and `run_to_run_prediction` equal to `not predicted`. `PREDICTION.md:13` states that a zero against single agrees with `may be >0`. That sentence allows 0, and it is not a block.

`THETA_NR` keeps `-b` `2.0` (`77`). `flags_for(..., None)` returns that tuple (`215-220`). `THETA_DEF` has no `-b` (`86-91`). `flags_for("theta_def", None)` still has no `-b`. Cell `-b` is applied only when a block is passed (`224-228`).

`mp_chunked.sbatch:34-40` realpaths `HALO_MP_CHUNKED` and exits 2 when that path is `/scratch1/jjt_373/halo-carc/checkout` or the realpath of the shared checkout. `48-54` repeats the refusal after `env.sh`. `56` then sets `HALO_CHECKOUT` to the clone. `driver.py:1020-1021` refuses a root that resolves to the same checkout. `bash -n carc/mp_chunked/mp_chunked.sbatch` accepted the script.

`seconds_since` subtracts the two timestamps of one invocation (`156-158`). `wall_s` is that duration (`317`, `348`, `652`, `705`). The result shell has `timing_claim` false and no speedup field (`1046-1049`). `sbatch:64` prints that the durations are not divided. The division in `c_b` (`168`, `830`) is the registered letter ceiling.

`PROTOCOL.md:3` and `146`, and `sbatch:3`, call the pilot a measurement of the flag. `driver.py:1047-1048` stores `closes_o1` false and `s3` false.

`apply_prediction` writes the finding and leaves the scored distances and the command flags in place (`533-559`). `run_grid` continues to the next cell after that write (`814-816`). A chunk-count mismatch raises before the next cell (`797-803`).

## Blocking

None.

blocking_total: 0

## Result of job 14384991

Read `/scratch1/jjt_373/halo-carc/exploratory/mp-chunked-14384991/result.json` on discovery. `outcome` is `measured`. `closes_o1` is false. This equality is not O1. This audit is not a speed result.

`PROTOCOL.md` registers the cells as `theta_nr` then `theta_def`, inside each command `W1` then `TE`, and inside each workload `P` of 2, then 4, then 8. That is 12 cells. `PREDICTION.md` registers the three distances for those cells and does not add a cell. The JSON `cells` array has 12 objects, and `cell_count` is 12. The integers are equal.

Every run stored one `reference_chunk_lines` row, query chunk 0. The line count is `c(b)` on both runs of every cell: 3 at `b = 0.1`, 5 at `b = 0.05`, and 9 at `b = 0.025`. `observed_reference_chunks` equals `c_b` on each of those runs, and `workers_started` is true. No line count differs from `c(b)`.

Under `theta_nr`, all six cells have `d` 0 against single, `d` 0 against multi, and `d` 0 from run 1 to run 2. `prediction_holds` is true. Under `theta_def`, `d` against multi is 0 on all six cells, and the run-to-run `d` is 0 and is not predicted. `d` against single is 0 for W1 at `P = 2`, 12 for W1 at `P = 4` and `P = 8`, and 2 for TE at each `P`. The 0 agrees with `may be >0`. The positive values agree with the same sentence. `prediction_holds` is true on each of those cells. `finding_count` is 0.

mp_chunked_cells_reported: 12
mp_chunked_cells_registered: 12
mp_chunked_result_blocking_total: 0
