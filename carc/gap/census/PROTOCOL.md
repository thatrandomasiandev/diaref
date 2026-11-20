# Gap census

Counting only. The counts are arithmetic. There is no prediction file. This directory does not submit the job.

O1 stays open. O8 stays open. The global-dependency part of O6 stays open. Development equality is not O1. The result has no speed field.

## Radii

The driver reads the four integers from the Radii sentence in `research/phase2/CONTEXT_SOURCE.md`, the one sentence that names `rho_before_Q`, `rho_after_Q`, `rho_before_E`, and `rho_after_E`. A missing sentence, or two such sentences, exits 2. The driver does not store those integers as the rho source.

The review gate is the last line in `research/phase2/REVIEW_CONTEXT.md` that starts with `rho_blocking_total:`. That line must be `rho_blocking_total: 0`. An earlier `rho_blocking_total: 1` in the same file does not close the gate. A missing line, or a last line that is not zero, exits 2 before any fasta is opened. Job `14380067` is not opened.

The self-check stops unless the live sentence currently parses to 16, 31, 48, 36.

## Coverage

For one record `i`, the driver calls `engineering/fast_update.py` `halo` with `before=16` and `after=32`. It does not reimplement that loop. `cov_before` is the sum of `len(sequence)+1` over the indices `halo` returns that are less than `i`. `cov_after` is the same sum over indices greater than `i`. The seed is excluded.

A record is in `G` when `cov_before` is below that stream's `rho_before` or `cov_after` is below that stream's `rho_after`. The reference stream `E` uses `rho_before_E` and `rho_after_E`. Each query stream uses `rho_before_Q` and `rho_after_Q`.

The record id is the identifier `read_fasta_fast` stores: the first whitespace-delimited token of the FASTA header. A repeated id in a stream exits 2 before the gap walk. The comparison does not split on `|`.

## Streams

Every stream is parsed by `read_fasta_fast`. A pinned digest mismatch exits 2 before the gap walk.

| Stream | Path | Pin | Count |
|---|---|---|---|
| E | `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz` | md5 `bc9d398533e6df582b563c6c03093bd0` | n `575748` |
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | md5 `73885735a402007a416ddcc7ef8b694a` | parsed n |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | md5 `a703200e3967517b57f8f7469bb1bd8c` | parsed n |
| Q | the index below, over the three protein files | SHA-256 `f49bad96c33ce3bf2cec56b22f4bbaa3458cc85a40d2cfb58bd5bb7a7cf3240d` | 100000 |

Q concatenates, in this order, the GRCh38, GRCm39, and GRCz11 `protein.faa.gz` files under `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/`:

- `GCF_000001405.40_GRCh38.p14_protein.faa.gz`, n 137108
- `GCF_000001635.27_GRCm39_protein.faa.gz`, n 97339
- `GCF_000002035.6_GRCz11_protein.faa.gz`, n 53509

The index is `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q.json`. The stream is those records in the order of that index. The driver does not write a query fasta and does not pass a path to a search binary. `Q_1e4` and `Q_1e3` are not counted. Counting Q is the fresh-workload count. It is not a search.

## Stock rows

These files are read. They are not searched.

| Workload | Path | SHA-256 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8` | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |
| TE | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8` | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` |

A row has the twelve qualified columns. `qseqid` is field 1 and `sseqid` is field 2. A row's q is in a gap when `qseqid` is a record id in that workload's `G_Q`. A row's e is in a gap when `sseqid` is a record id in `G_E`. The result reports, for each stock file, the row count, the count whose q is in a gap, and the count whose e is in a gap.

## Job

`census.sbatch` is `HALO_GAP_CENSUS`. Account `biyik_1165`, partition `main`, constraint `epyc-7513`. The allocation is 2 CPUs, 16G, and 2 hours. The script does not request the node exclusively.

The submitter exports `HALO_GAP_CENSUS` as the isolated clone. The script sources that clone's `carc/env.sh` and calls `halo_modules`, which loads `python/3.11.9`. It then runs `python3 -I`. It exits 2 when `realpath` of the clone is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/gap-census-${SLURM_JOB_ID}/result.txt`. The script does not call diamond, does not download, and does not start S3.

## Self-check

`python3 -I carc/gap/census/driver.py --self-check` uses a synthetic stream and does not open the CARC fastas. It shows a record whose halo coverage reaches 16 and 32 outside `G` when rho is 16 and 31, the same record inside `G` when `rho_before` is 48, and an end record with coverage below rho inside `G`. The halo it calls is `fast_update.halo`.
