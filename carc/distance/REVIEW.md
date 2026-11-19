# A4 review — S0 command distance

Working tree against `6bda3a3`. The driver was not executed. This protocol does not call `halo.update`. Digests are `shasum -a 256`.

| File | SHA-256 |
|---|---|
| `carc/distance/PROTOCOL.md` | `96fa2a1a387f6a4aebea719aae14a877fede882009550a5acaa9df71c9620089` |
| `carc/distance/qualify.py` | `81434dc389d079f8508033f8d3900065779f9a0d8c102b1e452b6d27762de812` |
| `carc/distance/distance.sbatch` | `911bfe98142630b1fd5c041914925b0cb90a46cd9fa398a6f124d5341e2ae4be` |
| `carc/distance/REGISTERED.json` | `59b66578128ea5fdbf4e92dc4669b6f539743b7fafd237f6f587b5225192b294` |
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |

`contract.py` was read for `THETA` and `THETA_NR` at lines 13–18. `REGISTERED.json` records the same three digests for `PROTOCOL.md`, `qualify.py`, and `distance.sbatch`.

## Verdict

The executed `blastp` tokens are the protocol vectors. `blast_argv` places `blastp`, `--db`, `--query`, `--out`, and `--tmpdir` in front of the option tuple, and `run_diamond` prefixes the production binary. The option tuples are:

- `theta_nr`: `--min-score 40`, `-k 0`, `--motif-masking 0`, `-b 2.0`, `--comp-based-stats 1`, `--threads 2`, `--outfmt 6` and the twelve columns `qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore`, then `--no-ranking`.
- `theta_nr_25`: the same vector with `-k 25`.
- `theta_25`: `theta_nr_25` without `--no-ranking`.
- `theta_def`: `--threads 2` and that same `--outfmt 6` column list.

`theta_def` has no `--min-score`, `-k`, `--motif-masking`, `-b`, `--comp-based-stats`, or `--no-ranking`. `makedb` is `--in` the pinned `uniprot_sprot_2026_03.fasta.gz`, `--db`, and `--threads 8`. Those tuples match `contract.THETA` and `contract.THETA_NR` as written in `halo/contract.py` lines 13–18; the driver still launches the tuples above and records whether the contract lists agree. `check_log` is stored for each search, including a raised verdict, and the m8 comparison still runs.

The adjacent pairs are `(theta_nr, theta_nr_25)`, `(theta_nr_25, theta_25)`, and `(theta_25, theta_def)`. Delta, phi, and the prefix-25 count are written as measurements of m8 rows. The prefix-25 count compares the first 25 `theta_nr` rows of a query with `theta_nr_25`. It does not select an input file. None of them changes the exit code. Exit 0 means the measurements were written.

Missing or unreadable `carc/distance/REGISTERED.json` returns exit 2 before `result.json` is written. A parsed file whose label is not `REGISTERED_DISTANCE`, or whose `sha256` object misses or disagrees with `PROTOCOL.md`, `qualify.py`, or `distance.sbatch`, writes `result.json` with `REGISTRATION_MISMATCH` and returns 2 without `makedb`. A binary, database, or W1 md5 mismatch writes `result.json` with `IDENTITY_MISMATCH` and returns 2 without `makedb`.

W1 is `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` and must have md5 `73885735a402007a416ddcc7ef8b694a`. That comparison is the full 32 hex digits, inside `identity`, before `pin_te` and before `makedb`. This driver has no TQ workload.

`distance.sbatch` requests account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, and 16G. It refuses an output path that already exists, then creates `/scratch1/jjt_373/halo-carc/exploratory/distance-$SLURM_JOB_ID`. The driver accepts that directory only when it is empty and is that path. The script and the driver both refuse `/scratch1/jjt_373/halo-carc/checkout`. Result files, sidecars, and DIAMOND output are written under the exploratory directory. Recorded seconds are labelled as one run's descriptive walls.

## Pin

The earlier acceptance of a directory walk is withdrawn.

TE is `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot1_halo/work/q300.faa`. `m_TE` is `a703200e3967517b57f8f7469bb1bd8c`, the 32 hex digits recorded in `pilots/pilot1_halo/results/pilot1.json`. No SHA-256 of that file is registered. `pin_te` reads that path once. `FileNotFoundError` is `missing`. Any other `OSError` is `unreadable`. Any other md5 is `md5`. Each of those writes `result.json` with `INVALID_INPUT` and returns 2 before `makedb` or `blastp`. When the md5 matches, SHA-256 is taken from that same buffer, stored as `h_TE`, and written to `result.json` before `measure_workload`.

v1 `e1_q.faa` md5 `3e5efa5cbd22b83c5533d5c0bec6f9e9` is absent from the driver. `qualify.py` has one TE path, no `os.walk`, no basename test, and no md5 prefix test. The prefix-25 count remains a measurement of m8 rows after search.

O1 stays open. O8 stays open: this protocol has no second DIAMOND seed and does not discharge O8. The undischarged global-dependency part of O6 stays open.

Registration is not blocked by this directory.

Blocking findings: 0
