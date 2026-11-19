# A4 review — S0 command distance

Read `carc/distance/PROTOCOL.md`, `qualify.py`, and `distance.sbatch`, and `THETA_NR` in `halo/contract.py`. The driver was not executed. This protocol does not call `halo.update`.

## Commands

The executed `blastp` tokens are the protocol vectors. `blast_argv` places `blastp`, `--db`, `--query`, `--out`, and `--tmpdir` in front of the option tuple, and `run_diamond` prefixes the production binary. The option tuples are:

- `theta_nr`: `--min-score 40`, `-k 0`, `--motif-masking 0`, `-b 2.0`, `--comp-based-stats 1`, `--threads 2`, `--outfmt 6` and the twelve columns `qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore`, then `--no-ranking`.
- `theta_nr_25`: the same vector with `-k 25`.
- `theta_25`: `theta_nr_25` without `--no-ranking`.
- `theta_def`: `--threads 2` and that same `--outfmt 6` column list.

`theta_def` has no `--min-score`, `-k`, `--motif-masking`, `-b`, `--comp-based-stats`, or `--no-ranking`. `makedb` is `--in` the pinned `uniprot_sprot_2026_03.fasta.gz`, `--db`, and `--threads 8`. Those tuples match `contract.THETA` and `contract.THETA_NR` as written in `halo/contract.py` lines 13–18; the driver still launches the tuples above and records whether the contract lists agree. `check_log` is stored for each search, including a raised verdict, and the m8 comparison still runs.

The adjacent pairs are `(theta_nr, theta_nr_25)`, `(theta_nr_25, theta_25)`, and `(theta_25, theta_def)`. Delta, phi, and the prefix-25 count are written as measurements. None of them changes the exit code. Exit 0 means the measurements were written.

## Registration and identity

Missing or unreadable `carc/distance/REGISTERED.json` returns exit 2 before `result.json` is written. A parsed file whose label is not `REGISTERED_DISTANCE`, or whose `sha256` object misses or disagrees with `PROTOCOL.md`, `qualify.py`, or `distance.sbatch`, writes `result.json` with `REGISTRATION_MISMATCH` and returns 2 without `makedb`. A binary, database, or W1 md5 mismatch writes `result.json` with `IDENTITY_MISMATCH` and returns 2 without `makedb`.

W1 is `q1000.faa` and must have md5 `73885735a402007a416ddcc7ef8b694a`.

## TE

The walk stays under `/scratch1/jjt_373/halo-carc`, does not follow directory symlinks, and does not descend into `.git`, `diamond-src`, `diamond-build`, or `build`. A file is a candidate when its name is `e1_q.faa`, or when its name ends in `.faa`, `.fasta`, `.faa.gz`, or `.fasta.gz`, its size is at most 5,000,000 bytes, and its md5 starts with `a703200e`. A small FASTA whose md5 lacks that prefix is not a candidate. An `e1_q.faa` larger than 50,000,000 bytes still qualifies by name, and its md5 is recorded only at or below that size. Zero candidates is `INPUT_ABSENT` and runs no TE search. Two or more resolved paths is `AMBIGUOUS`, the paths are listed, and no TE search starts. The driver does not fetch, draw, or write a query FASTA.

## Job

`distance.sbatch` requests account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, and 16G. It refuses an output path that already exists, then creates `/scratch1/jjt_373/halo-carc/exploratory/distance-$SLURM_JOB_ID`. The driver accepts that directory only when it is empty and is that path. The script and the driver both refuse `/scratch1/jjt_373/halo-carc/checkout`. Result files, sidecars, and DIAMOND output are written under the exploratory directory. Recorded seconds are labelled as one run's descriptive walls.

O1 stays open. O8 stays open: this protocol has no second DIAMOND seed and does not discharge O8. The undischarged global-dependency part of O6 stays open.

Blocking findings: 0

## Coordinator

Accepted. Registration is not blocked by this directory. A TE candidate is an existing `e1_q.faa`, or an existing FASTA of at most 5,000,000 bytes whose md5 starts with `a703200e`. Zero candidates are `INPUT_ABSENT`. Two or more are `AMBIGUOUS`. Neither state starts a TE search, and the driver does not draw a query set.

Registration is not blocked by this directory.
