# Adversarial gap test

Exploratory test on development data. Not O1, not S3, and not a speed claim. O1, O8, and the global-dependency part of O6 stay open. Development equality is not O1. The result has no speed field.

`carc/gap/adversarial/PREDICTION.md` was written before this procedure. The driver refuses to search when any required sentence is missing. It does not choose a winner in that file.

Phase (c) of job 14387477 is not a sufficiency result. The driver does not open that job. A radius grid from that job is not treated as sufficient.

Job 14394751 is not a pass. The random-content test replaced whole neighbor proteins and changed no line. This procedure reads that job's draw file and does not read its alignments. It does not treat that outcome as a pass or as a result of this test.

## Radii

The driver reads the four integers from the Radii sentence in `research/phase2/CONTEXT_SOURCE.md`, the one sentence that names `rho_before_Q`, `rho_after_Q`, `rho_before_E`, and `rho_after_E`. A missing sentence, or two such sentences, exits 2. The driver does not store those integers as the rho source.

The review gate is the last line in `research/phase2/REVIEW_CONTEXT.md` that starts with `rho_blocking_total:`. That line must be `rho_blocking_total: 0`. An earlier `rho_blocking_total: 1` does not close the gate. A missing line, or a last line that is not zero, exits 2 before any fasta is opened.

The search stops unless that sentence parses to query 16 and 31, reference 48 and 36.

## Pairs

The pair list is the `gap` array and the `control` array in `/scratch1/jjt_373/halo-carc/exploratory/gap-test-14394751/draws.json`, each in that array's order. The driver does not construct `random.Random(20261125)` and does not redraw. A local copy of those two arrays is `carc/gap/adversarial/draws.json`. The scratch file must match that copy. A difference exits 2 before a fasta is opened.

An id is `workload`, query, subject, separated by single spaces. The record id is the first whitespace-delimited token of the FASTA header. The comparison does not split on `|`.

The inside arm and the gap arm search the 30 gap ids. The beyond arm searches those 30, in the same order, then the 30 control ids. A gap id whose subject is outside `G_E`, or a control id whose subject is inside `G_E`, exits 2. `G_E` is the gap-test coverage: `engineering/fast_update.py` `halo` at 16 before and 32 after, the seed excluded, and the record is in `G_E` when either side's sum of `len(sequence)+1` is strictly below reference rho. The driver calls that function. It does not reimplement the walk.

Each id must have exactly one stock row. The stock files are read. They are not searched again as a full database.

| Workload | Stock | SHA-256 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8` | `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857` |
| TE | `/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8` | `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a` |

## Coordinates

Around e, e's first letter is `p = 1` and its last is `p = |e|`. The delimiter before e is `p = 0`. The delimiter after e is `p = |e| + 1`. Preceding letters are `p ≤ -1`. Following letters are `p ≥ |e| + 2`. `|e|` is the number of letters in the reference FASTA record. `|q|` is the number of letters in the workload record q.

The twelve-field stock line has no CIGAR. The endpoints are the segment. The before side uses `delta = qstart - sstart`. The after side uses `delta = qend - send`. `i(p) = p + delta`.

Read positions on the before side are `p` from `-(rho_before_E - 1)` through `-1`. Read positions on the after side are `p` from `|e| + 2` through `|e| + rho_after_E`. With the reviewed sentence those intervals are `[-47, -1]` and `[|e| + 2, |e| + 36]`. A letter is written only where `1 ≤ i(p) ≤ |q|`. `match(p)` is the letter of q at `i(p)`, 1-based. `mismatch(p)` is the alphabet letter minimizing `BLOSUM62(a, q at i(p))`. Ties break toward the earlier letter of `ARNDCQEGHILKMFPSTWYV`. A query letter outside that alphabet stops the mismatch content. Letters at read positions with no query partner keep their original content. Record lengths stay unchanged. Delimiters are not letters and are not written.

The matrix in the driver is the 20 by 20 block of `pilots/pilot1_halo/inputs/diamond-src/src/stats/matrices/blosum62.h` at `6dc57174369ba131d35a21db9735a48ac01e6610`, rows and columns in `ARNDCQEGHILKMFPSTWYV`. The columns `B`, `J`, `Z`, `X`, and `*` are not used.

A pair is edited on the side its stock alignment reaches: `sstart ≤ rho_before_E` for before, `send ≥ |e| - rho_after_E` for after. With the reviewed sentence those cuts are 48 and `|e| - 36`. If both, both sides. If neither, the pair is a stop, not a skip.

## Where the letters go

One database per pair per content. Arms are not combined. Contents are not combined.

The gap arm writes a read position only when the record that contains it is in the reference-rho neighbor set and not in the `(16, 32)` neighbor set. That set is `halo` at the reference radii minus `halo` at 16 and 32. The seed is in neither set and is not written. A halo record that is not the adjacent record is not an inside target and is not an annulus target, so a read position that falls there keeps its letter in every arm.

The inside arm writes the same letters into the adjacent record on each reaching side: the predecessor for before, the successor for after. A missing adjacent record is a stop. The search database is the full Swiss-Prot 2026_03 stream with those records edited. The query file is the one workload record q. This arm is not an embedding.

The beyond arm writes match/mismatch into the first record beyond reference rho, using the same mapping \(i(p)=p+\delta\) on that record's own stream positions. Those positions lie outside the ρ_E read interval by design: \(p < -(\rho_{\mathrm{before},E}-1)\) on the before side, or \(p > |e|+\rho_{\mathrm{after},E}\) on the after side. Wherever \(1\le i(p)\le|q|\), the letter is match or mismatch; otherwise the beyond record keeps its original letter. Lengths are unchanged. The records inside the reference-rho window keep their original bytes. `first_beyond` is the record the before-walk refuses when the window does not start at index 0, and otherwise the after-walk's refusal. The arm edits that one record, on the side where it stands. The other side is not given a second beyond record. Remapping the ρ_E read letters onto the beyond record is a different edit and is not used.

The gap arm and the beyond arm embed the query window at query rho and the reference window at reference rho, the same windows as job 14394751. With the reviewed sentence the query call is 16 before and 31 after, and the reference call is 48 before and 36 after. These are letters passed to `halo`, not a record count. The beyond embedding adds `first_beyond`. The gap embedding does not.

## Arms and stops

The inside arm runs first, then the gap arm, then the beyond arm. The inside result is written before the gap arm starts.

Contents are `match` and `mismatch`, in that order. Each content is written once. Both replicates read those bytes. The two replicates are two `blastp` processes. A difference in the raw m8 bytes stops the job before the line comparison and before the next content.

The comparator is the unreplaced database of that arm, searched once per pair before the contents. The inside comparator is one unedited full stream, because every inside pair shares those reference bytes. Each pair still has its own query and its own two `blastp` processes. Edited databases are not shared. The comparator does not increment the 480.

A changed line is one content whose twelve-field list differs from that comparator. The inside arm fails when its changed-line count is 0. That failure sets `passed` false and makes the gap arm uninformative. The gap arm and the beyond arm still run. A gap arm whose changed-line count is 0 is not a pass. The beyond arm still runs.

A beyond-arm change stops the job at that content. Later contents and later pairs do not start. `P_rho^adv` fails. A replicate difference stops the job and does not call `P_rho^adv`.

A pass is the three predictions together, after the beyond arm finishes with zero changed lines.

## Command

`theta_nr` is the JSON list in `carc/mp/PROTOCOL.md`. Every `blastp` is that list plus `--dbsize 209017843` and one `--tmpdir`. `--threads 2` is the single `--threads` entry inside `theta_nr`. `-b` stays `2.0`. `-k` stays `0`. `--no-ranking` stays.

`create_tmpdir` creates the `--tmpdir` directory, including its parents, and returns only after the path is a directory. `subprocess.run` is after that call, for every `makedb` and every `blastp`. Replicates use `tmp1` and `tmp2`. `makedb` uses its own directory.

`makedb` is `--in` the cell reference FASTA, `--db` the cell prefix, `--threads 2`, and `--tmpdir`. It does not carry `-b` or `--dbsize`. `makedb` is not one of the 480 `blastp` runs.

The content plan is `(30 + 30 + 60) × 2 × 2 = 480` `blastp` runs: the inside arm, the gap arm, and the beyond arm, two contents, two replicates. The driver aborts before DIAMOND when a content `blastp` would be run 481. A stop can finish under 480. It cannot start 481.

## Pins

Binary: `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`

SHA-256: `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`

The driver does not recompile.

Reference: `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

md5 `bc9d398533e6df582b563c6c03093bd0`, `n = 575748`, `L = 209017843`. The driver checks the md5, then compares the parsed record count and the parsed letter total with those two integers.

| Workload | Query | md5 |
|---|---|---|
| W1 | `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |
| TE | `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa` | `a703200e3967517b57f8f7469bb1bd8c` |

The parse is `engineering/fast_update.py` `read_fasta_fast`. A path under `workloads-20261120`, and a `GCF_` `protein.faa` name, is refused. The fresh-proteome workloads are not called as a search. Q is not opened. The reference is not downloaded again.

## Resources

One task on one node. Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 4 CPUs, 32G, `24:00:00`. The job does not request the node exclusively. `32G` is the envelope for parsing the pinned reference. The time bound is the scheduler bound for this plan. It is not a measured duration.

`HALO_GAP_ADV` is an isolated clone. The script sources that clone's `carc/env.sh`, then sets `HALO_CHECKOUT` to the clone. It exits 2 when `realpath` of the clone is `/scratch1/jjt_373/halo-carc/checkout`.

Output is `/scratch1/jjt_373/halo-carc/exploratory/gap-adv-${SLURM_JOB_ID}/`.

Labels: `exploratory`, `development_data` true, `exact_is_not_O1` true. The result has no speed field.

Exit 2 is a stop before the procedure finishes: the gate, a draw mismatch, a pin failure, a pair that reaches neither side, a replicate difference, a beyond-arm change, or content run 481. Exit 0 is a finished beyond arm, including an inside-arm failure and a gap arm with no changed line. Those are results. They are not a pass.

## Self-check

`python3 -I carc/gap/adversarial/driver.py --self-check` exits 0. It uses a synthetic stream, reads no CARC fasta, and does not run DIAMOND. It checks the bound draw order, the read intervals, the tie break, the annulus, the adjacent record, the natural beyond record, the arm order, the rho gate, and the 480 cap.

This procedure does not submit the job.
