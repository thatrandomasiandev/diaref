# Multiprocessing pilot review

Reviewer R1. Branch `p2-pilots`. DIAMOND source commit `6dc57174369ba131d35a21db9735a48ac01e6610` under `pilots/pilot1_halo/inputs/diamond-src`. This review did not edit the protocol, the driver, or the sbatch, and it did not submit the job.

## Re-opened

Coordinator change, re-read in the driver rather than taken from the protocol text:

- `carc/mp/driver.py:303-307` sets `coupling_class` to `C4` only when that report's `d` is nonzero.
- `carc/mp/driver.py:517-519` passes that label only into `run_to_run`. `versus_stock` and `versus_stock_run2` are called with the label off (`444-458`).
- `carc/mp/driver.py:480-484` writes `DETERMINISM_FAILURE` on `stock_vs_stock` when the two stock bodies were compared and `d` is nonzero. That object does not receive `C4`.
- `carc/mp/PROTOCOL.md:114-121` states the same three-way split. `carc/mp/PROTOCOL.md:124` records all three, including `DETERMINISM_FAILURE`, on exit 0. `carc/mp/driver.py:581-583` returns 0 after the grid.

Procedure:

- `carc/mp/driver.py:159-171` builds one init argv (`--multiprocessing --mp-init --parallel-tmpdir`) and `P` worker argvs with `--multiprocessing --parallel-tmpdir` and without `--mp-init`, `--mp-recover`, or `--mp-query-chunk`.
- `carc/mp/driver.py:190-206` starts every worker with `Popen`, then waits. `carc/mp/driver.py:395-405` runs init to completion before that launch.
- `pilots/pilot1_halo/inputs/diamond-src/src/run/double_indexed.cpp:637-639` builds the partition on init and on every worker. `667-695` writes one `align_todo_` file per nonempty query chunk and returns before search when `--mp-init` is set.
- `pilots/pilot1_halo/inputs/diamond-src/src/run/double_indexed.cpp:375` continues only while `FileStack::pop` is true. `filestack.cpp:205-247` returns the popped line length, 0 when the file is empty, with no retry. `filestack.cpp:257-268` takes the `fcntl` lock (`103-129`) for that read and returns. An empty stack does not wait for a later push. The join test at `double_indexed.cpp:523` is a single pop as well.
- `double_indexed.cpp:872-873` throws on a FASTA database under `--multiprocessing`. `data/blastdb/blastdb.cpp:331-333` throws from `BlastDB::create_partition_balanced`. `carc/mp/driver.py:359-368` builds one DMND and both arms search that prefix (`472-508`).
- `legacy/dmnd/dmnd.cpp:428-460` emits a chunk when accumulated letters exceed `max_letters` or the next sequence length is 0, then reverses the chunk list (`460`). `max_letters` is `chunk_size * 1e9` (`double_indexed.cpp:639`). `L = 209017843` is below `2e9`, so the end-of-file arm fires once. `basic/config.h:457-458` assigns the default 2.0 only when `chunk_size` is still 0; `double_indexed.cpp:818-821` is that assignment for a sensitivity below very-sensitive. `carc/mp/driver.py:60-79` keeps `-b 2.0` on `theta_nr` and leaves `-b` off `theta_def`. `P` is the process count (`81`, `403-405`).
- `halo/contract.py:13-18` is `THETA` plus `--no-ranking`. The driver copies it, including `-k 0`. `output/output_format.cpp:243-244` maps a present `-k 0` to unlimited targets. `align/extend.cpp:116-118` makes `--no-ranking` return the whole target list as the ranking chunk. `theta_def` is `--threads 2` and the twelve outfmt fields (`driver.py:74-79`). Every `blastp` argv is built from those tuples (`147-171`).
- `carc/shard/compare.py:88-170` and `173-204` supply `missing`, `extra`, `value_changed`, `reorder_only`, `d`, `nu`, and `phi`. The driver calls them at `284-300`. Cells are `{theta_nr, theta_def} × {W1, TE} × {P = 2, 4, 8}`, stock twice, multiprocessing twice (`472-521`).
- `carc/mp/driver.py:125-127` and `553` record one monotonic duration. No quotient of two durations is formed.
- `carc/mp/mp.sbatch:7-9` is account `biyik_1165`, partition `main`, constraint `epyc-7513`. The script has no `--exclusive` (`19`). `33-39` and `47-54` exit 2 when the checkout realpath is `/scratch1/jjt_373/halo-carc/checkout`. `carc/mp/driver.py:529-530` refuses the same path. `basic/config.cpp:918-926` requires `--parallel-tmpdir` and the job-id subdirectory is commented out. `util/system/system.cpp:282-293` ignores `EEXIST` on that directory.

## Blocking

None.

## Non-blocking

- `carc/mp/PROTOCOL.md:136-138` sizes the four-hour request with approximate durations. Those sentences are not a field in the result. `timing_claim` is false (`driver.py:552-553`).
- `sequence_file.cpp:105` and `search/hit_buffer.cpp:223` cap the I/O pools by `--threads`. `basic/config.cpp:422` defaults `load_threads` to 16. With `--threads 2` the pools stay inside that cap. The sbatch asks for 16 CPUs (`mp.sbatch:12`).
- A worker nonzero status with the chunk files present is still compared (`driver.py:407-419`). `PROTOCOL.md:124` includes a nonzero DIAMOND status in the exit-0 record.
- `versus_stock` omits `coupling_class`. The nonzero `d` against stock stays the measurement fields from `compare.py`.

## Blocking count

0

Pair blocking_total after the blast re-review: 0
