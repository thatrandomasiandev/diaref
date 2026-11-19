# S0 command distance

Stock searches only. This protocol measures how four DIAMOND 2.2.5 `blastp` command lines differ in their m8 output on the same database. It does not call `halo.update`. It does not compile DIAMOND. It does not download or draw queries. It is not a speedup.

O1 stays open. O8 stays supported by finite tests only; this protocol has no second DIAMOND seed and does not claim determinism. The undischarged global-dependency part of O6 stays open. Ranking is on for `theta_25` and `theta_def`, and off for `theta_nr` and `theta_nr_25`, because those two commands pass `--no-ranking`. Measuring the distance does not discharge any of those obligations.

`halo.update` accepts only `contract.CONFIGS` (`theta_carc` = `THETA`, `theta_nr` = `THETA_NR`) and `stock` raises when `check_log` fails (`halo/update.py` lines 55–59 and 72–73). `theta_nr_25`, `theta_25`, and `theta_def` are not those configurations. `-k 25` and the default target limit log a number, and `check_log` requires the text `unlimited` (`halo/contract.py` lines 106–107). The driver invokes the production binary itself, records the `check_log` verdict, and still compares the m8.

No count below is a pass threshold.

## Binary and database

Production binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

Database, one `makedb` per workload, then four `blastp` searches of that database:

`/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`. Pilot 1 recorded 575,748 sequences and 209,017,843 letters for this file (`pilots/pilot1_halo/PROTOCOL.md`). This protocol does not re-count them. The search log is the record of algorithm, block size, and target limit.

`makedb` uses `--threads 8`. Each `blastp` uses `--threads 2`. The two workloads do not share a database directory.

## Argument vectors

These vectors are the commands. The driver runs these tokens and does not add search flags. `$BIN` is the production binary. `$DB` is the `makedb --db` prefix (DIAMOND appends `.dmnd`; `blastp --db` uses the same prefix). `$QUERY` is the workload query. `$OUT` is the m8 path. `$TMP` is that search's temporary directory. `--tmpdir` is the same frame `stock` uses (`halo/update.py` line 57). It is not a θ flag, and it is identical across the four searches.

`makedb`, once per workload, before any `blastp`:

```json
["makedb", "--in", "/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz", "--db", "$DB", "--threads", "8"]
```

`theta_nr`, `contract.THETA_NR` in `halo/contract.py` lines 13–18, including `--no-ranking`:

```json
["blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "--tmpdir", "$TMP", "--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0", "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore", "--no-ranking"]
```

`theta_nr_25`, the same vector with `-k 25` in place of `-k 0`, still `--no-ranking`:

```json
["blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "--tmpdir", "$TMP", "--min-score", "40", "-k", "25", "--motif-masking", "0", "-b", "2.0", "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore", "--no-ranking"]
```

`theta_25`, `theta_nr_25` without `--no-ranking`:

```json
["blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "--tmpdir", "$TMP", "--min-score", "40", "-k", "25", "--motif-masking", "0", "-b", "2.0", "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore"]
```

`theta_def`, DIAMOND 2.2.5 `blastp` defaults, plus `--threads 2` and the same `--outfmt 6` column list. The vector does not contain `--min-score`, `-k`, `--motif-masking`, `-b`, `--comp-based-stats`, `--no-ranking`, `--evalue`, `--max-hsps`, `--matrix`, `--gapopen`, `--gapextend`, `--masking`, `--algo`, `--dbsize`, `--freq-masking`, `--top`, or `--index-chunks`:

```json
["blastp", "--db", "$DB", "--query", "$QUERY", "--out", "$OUT", "--tmpdir", "$TMP", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send", "evalue", "bitscore"]
```

Search order is `theta_nr`, then `theta_nr_25`, then `theta_25`, then `theta_def`. The twelve field names are twelve arguments. Source of the default column list, which this protocol still passes explicitly: `src/basic/config.cpp` line 344, `src/output/output_format.cpp` lines 181–188, `src/output/blast_tab_format.cpp` lines 647–650. Header lines are off when `--header` is omitted (`blast_tab_format.cpp` lines 631–632). `--threads 2` is passed, so the hardware-concurrency fallback (`config.cpp` line 792) is not the thread count.

## Defaults `theta_def` relies on

Source tree: `pilots/pilot1_halo/inputs/diamond-src`, commit `6dc57174369ba131d35a21db9735a48ac01e6610`. Omitted options take `T()` (`src/util/command_line_parser.h` line 211) unless the `add` call supplies a default. `set_default` runs before the command's own tokens are read (`src/util/command_line_parser.cpp` lines 95–96).

| Omitted option | Value the search uses | Source |
|---|---|---|
| `--max-target-seqs` / `-k` | 25. An explicit `0` is what becomes unlimited | `src/basic/config.h` line 55; `src/output/output_format.cpp` lines 242–244; help text `src/basic/config.cpp` line 272 |
| `--min-score` | `min_bit_score` 0, so the cutoff is the e-value | `src/basic/config.cpp` line 301; `src/stats/score_matrix.cpp` lines 238–242 |
| `--evalue` | 0.001 | `src/basic/config.cpp` line 262 |
| `--motif-masking` | empty string, then MOTIF at default sensitivity | `src/basic/config.cpp` line 263; `src/search/setup.cpp` lines 539–540; `Sensitivity::DEFAULT` has `motif_masking` true at `src/search/setup.cpp` lines 118–120 |
| `--block-size` / `-b` | parser value 0, then 2.0 because sensitivity is not very-sensitive or ultra-sensitive | `src/basic/config.cpp` line 307; `src/run/double_indexed.cpp` lines 818–821; `set_option` `src/basic/config.h` line 458 |
| `--comp-based-stats` | 1 (`CBS::HAUSER`) | `src/stats/cbs.h` lines 193–194 and 209; `src/basic/config.cpp` line 708 |
| `--masking` | tantan, because HAUSER selects tantan | `src/run/config.cpp` lines 128–140; `src/stats/cbs.h` lines 177–181 |
| `--no-ranking` | false. Ranking stays on. The early-stop chunk is the whole target list only when the flag is set | `src/basic/config.cpp` line 404; `src/align/extend.cpp` lines 117–118 |
| `--max-hsps` | 1 | `src/basic/config.cpp` line 298 |
| `--matrix` | `blosum62` | `src/basic/config.cpp` line 260 |
| `--gapopen`, `--gapextend` | −1, replaced by BLOSUM62's 11 and 1 | `src/basic/config.cpp` lines 258–259; `src/stats/score_matrix.cpp` lines 52–53; `src/stats/standard_matrix.h` line 51; `src/stats/matrices/blosum62.h` line 26 |
| sensitivity | `DEFAULT` (1), extension banded-fast. Shapes are `shape_codes` for that sensitivity | `src/basic/config.cpp` line 869; `src/basic/config.h` line 29; `src/align/extend.cpp` line 106; `src/search/setup.cpp` lines 596–600 and 581 |
| `--algo` | empty string maps to `AUTO` | `src/basic/config.cpp` lines 90 and 881. The switch is `src/run/double_indexed.cpp` lines 283–291, threshold `MIN_QUERY_INDEXED_DB_SIZE` line 65 (`256 * MEGABYTES`, `src/util/io/file.h` line 32, 268435456). The recorded letter count 209017843 is below that threshold and below \(2\times10^9\) |
| `--freq-masking` | false | `src/basic/config.cpp` line 425 |
| `--dbsize` | 0, so e-values use the database's own letter count | `src/basic/config.cpp` line 405; `src/run/double_indexed.cpp` line 926 |
| `--top` | absent, so the target cap is the `-k` branch | `src/basic/config.cpp` line 273; `src/output/output_format.cpp` lines 241–245 |
| `--index-chunks` | 0 at parse. After the algorithm is chosen, double-indexed default sensitivity uses 4 and a query-indexed choice uses 1 | `src/basic/config.cpp` line 308; `src/run/double_indexed.cpp` line 313; `src/search/setup.cpp` line 126; four-argument `set_option` `src/basic/config.h` line 460 |

## Workloads

W1 query: `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`, md5 `73885735a402007a416ddcc7ef8b694a`.

TE is one path. `p_TE` is `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa`. `m_TE` is `a703200e3967517b57f8f7469bb1bd8c`. `h_TE` is `93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8`. The byte count is 114470. `pilots/pilot1_halo/halo_pilot1.py` writes `work/q300.faa`, and `pilots/pilot1_halo/results/pilot1.json` records this md5. Job 14370078 regenerated that file from commit `8356043` at `p_TE`. Before any `makedb` or `blastp`, the driver reads `p_TE` once and requires `md5(bytes(p_TE)) = m_TE`, `SHA256(bytes(p_TE)) = h_TE`, and `len(bytes(p_TE)) = 114470`. A missing file, an unreadable file, a different md5, a different sha256, or a different byte count writes `result.json` with outcome `INVALID_INPUT` and does not start `makedb` or `blastp`. When the three equalities hold, the result records `h_TE` and `te_bytes`. The driver reads `p_TE` only. It does not walk a directory and does not substitute another FASTA.

A wrong binary, database, or W1 md5 writes `result.json` and does not start `makedb`.

## What is compared

For each workload that ran, the adjacent pairs are `(theta_nr, theta_nr_25)`, `(theta_nr_25, theta_25)`, and `(theta_25, theta_def)`. Left is the earlier command. Right is the later one. Empty lines are dropped. Every remaining line is the full m8 line, with no newline.

**Delta.** Multiset of those lines.

- Equal multisets and equal order: `missing`, `extra`, and `value_changed` are empty, and `reorder_only` is false.
- Equal multisets and different order: those three are empty, and `reorder_only` is true.
- Unequal multisets: `reorder_only` is false. The raw left excess is every copy of a full line whose left count exceeds its right count. The raw right excess is the opposite. A line with at least ten tab fields has coordinate key `(qseqid, sseqid, qstart, qend, sstart, send)`, fields 0, 1, 6, 7, 8, 9. Within one key, left-excess lines sorted lexicographically pair with right-excess lines sorted the same way. Each pair is `value_changed` (same key, full lines differ, so some other column differs). Unpaired left excess is `missing`. Unpaired right excess, including lines with fewer than ten fields, is `extra`. The sidecar files are that partition. Counts satisfy `missing + value_changed = raw left excess` and `extra + value_changed = raw right excess`.

**Phi.** Query ids are DIAMOND's printed ids: the FASTA header with the `>` removed, cut at the first character in space, `\a`, `\b`, `\f`, `\n`, `\r`, `\t`, `\v`, or `\x01` (`halo/contract.py` lines 22–37). The denominator is the number of distinct ids in the query file, first-seen order. Duplicate ids are pooled into one ordered row tuple and listed. Phi is the fraction of those ids whose ordered row tuple differs between the two files. A query with no rows on either side has two empty tuples. A `qseqid` that appears in an m8 and not in the query file is an orphan: it stays in the multiset delta and is listed apart from phi.

**Prefix, only for `(theta_nr, theta_nr_25)`.** For each distinct query id, the `theta_nr_25` ordered rows equal the first 25 `theta_nr` rows of that query, or the whole `theta_nr` list when it is shorter than 25. The reported count is the number of query ids for which that equality fails. Orphan ids are counted separately. The count is a measurement. It is not a pass or a fail.

`check_log` is called on each search's stderr and the exception or the facts are stored. A raised `check_log` does not skip the m8 comparison. If `makedb` returns nonzero or `$DB.dmnd` is absent, the four searches are not started and the pairs are `compared: false`.

Wall seconds are a single run's descriptive times. They are not a speedup and not a ratio.

## Registration, checkout, resources

`carc/distance/REGISTERED.json` is not part of this writing step. Until that file exists, `carc/distance/qualify.py` exits 2 and writes no `result.json`. A later registration commit is what authorizes a run. The file is an object with `label` = `REGISTERED_DISTANCE` and `sha256` of at least:

- `carc/distance/PROTOCOL.md`
- `carc/distance/qualify.py`
- `carc/distance/distance.sbatch`

A hash mismatch writes `result.json` with outcome `REGISTRATION_MISMATCH` and exits 2 without `makedb`.

The job refuses `/scratch1/jjt_373/halo-carc/checkout`. The submitter sets `HALO_DISTANCE` to an isolated clone. Output is a new directory `/scratch1/jjt_373/halo-carc/exploratory/distance-$SLURM_JOB_ID`. One node, account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, 16 GB, 1 hour. This does not write under `experiments/` and does not edit `halo/`, `carc/bench`, `carc/nr`, `carc/batch`, `carc/osuite`, `carc/ri`, or `carc/frontier`.

## Exit codes

| Condition | `result.json` | Exit |
|---|---|---|
| Missing or unreadable `REGISTERED.json`, shared checkout, missing job id, output directory not the fresh `distance-$SLURM_JOB_ID` | absent | 2 |
| Registration hash mismatch, or binary / database / W1 identity mismatch | written, no DIAMOND | 2 |
| Missing `p_TE`, unreadable `p_TE`, `md5(bytes(p_TE))` not equal to `m_TE`, `SHA256(bytes(p_TE))` not equal to `h_TE`, or the byte count not equal to 114470 | written, outcome `INVALID_INPUT`, no DIAMOND | 2 |
| Driver finished the measurements, including a nonzero DIAMOND status | written | 0 |
| Uncaught driver exception after those refusals | written when the directory is writable | 1 |

Exit 0 means the measurements were written. It does not mean the m8 files agree.
