# S0 halo ablation under \(\theta_{nr}\)

This protocol measures whether the qualified update's halos move output rows. It is not a speedup measurement. It does not report a timing result. Walls that `halo.update.update` writes into its own `status.json` are that function's record. This protocol does not use them.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open. Two matching stock runs are a control for this job. They do not discharge O8. Finite byte equality is not universal exactness. Ranking stays off because every call passes `contract.THETA_NR`. The distance from \(\theta_{nr}\) to DIAMOND's default command is a different measurement and is not this protocol.

`carc/ablation/REGISTERED.json` is not created here. Until that file exists, `qualify.py` exits 2 and writes no `result.json`. A job that exits that way is not a run of this protocol.

The qualified update is `halo/update.py` `update`. The driver rebinds `update.F.halo` in memory for the duration of one call, then restores it. It does not edit `halo/contract.py`, `halo/update.py`, `nrec/nrec.py`, or `engineering/fast_update.py`.

## Configuration

\[
\theta_{nr} = \texttt{contract.THETA\_NR} = \texttt{THETA} + [\texttt{--no-ranking}]
\]

`THETA` remains the default parameter of `stock` and `update`. This protocol does not use that default. Every `stock` call and every `update` call passes `theta=contract.THETA_NR` as an explicit argument.

Radii are the qualified pair \((b, a) = (16, 32)\).

The binary is `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`, SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`.

Pinned file SHA-256, checked before the first search and again after every arm:

| File | SHA-256 |
|---|---|
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |

## Halo

A record is \((\mathrm{id}, \mathrm{header}, s)\). \(H(E, K)\) is `engineering/fast_update.py` `halo(E, K, 16, 32)`.

For each index \(i \in K\), walk \(j = i-1, i-2, \ldots\) while \(j \ge 0\) and the residue-plus-separator total already accepted on that walk is \(< 16\). Accept \(j\), then add \(|s_j| + 1\). Walk \(j = i+1, i+2, \ldots\) the same way with bound \(32\), while \(j < |E|\). \(H(E, K)\) is the set of accepted indices minus \(K\). The focal index is not counted in the walk total. A short record continues the walk into the next record.

An ablated call does not execute this function. It returns \(\emptyset\).

Inside `update`, after \(\mathrm{sel} = \Delta \cup N_{\mathrm{rec}}\) and after the candidate map has been built, the qualified function calls `F.halo` three times, in this order:

1. Discovery reference. `entries` is the new release `new`. `keep` is `sel`. The discovery index is \(\mathrm{sorted}(\mathrm{sel} \cup H_1)\).
2. Query halo. `entries` is the query records `qrecs`. `keep` is `keep_q = \{ i : \mathrm{cand}(q_i) \ne \emptyset \}\). The replay query index is \(\mathrm{sorted}(\mathrm{keep\_q} \cup H_2)\).
3. Replay reference. `entries` is `new` again. `keep` is `U`, the index set of candidate subjects. The replay reference index is \(\mathrm{sorted}(U \cup H_3)\).

Calls 1 and 3 receive the same release object. The driver distinguishes them by this order, and accepts a call only when the caller is `halo.update.update` and the objects are those locals. Radii on every accepted call are \(16, 32\). Any other caller, any other objects, or any count other than three, is a rebinding failure.

`check_preconditions` is unchanged and is not skipped by an ablation. Discovery always checks the discovery index's database letters against the full query's letters. Replay checks the replay index's database letters against the replay query index's letters when the replay index is non-empty. A check refuses when database letters are outside \(0 < n \le 2\,000\,000\,000\), query letters are outside \(0 < n < 2\,000\,000\,000\), or database letters are \(\ge 256\,\mathrm{MiB}\).

## Publication

\[
\mathrm{publish} \iff I \land A \land K \land (\tau = 0) \land \mathrm{completed}
\]

The update writes `update_output.provisional.m8` before the tripwire can refuse. It renames that file to `update_output.m8` only when it publishes. Otherwise the status is `REFUSED` and the provisional file stays in place when it was written. The driver copies those bytes for every arm: the provisional path when it remains, otherwise the renamed `update_output.m8`. It records `status`, `tripwire`, and `reasons`. A refusal that names `tripwire N` in `reasons` is recorded as tripwire \(N\). A missing body is not \(d = 0\).

## Arms

| Arm | Call 1, discovery reference | Call 2, query halo | Call 3, replay reference |
|---|---|---|---|
| U | \(H\) | \(H\) | \(H\) |
| U-E | \(H\) | \(H\) | \(\emptyset\) |
| U-Q | \(H\) | \(\emptyset\) | \(H\) |
| U-EQ | \(H\) | \(\emptyset\) | \(\emptyset\) |
| U-D | \(\emptyset\) | \(H\) | \(H\) |

Axis E is call 3, the replay reference halo. Axis Q is call 2, the query halo. Call 1, the discovery reference halo, is reported as \(d\) of U-D and is not an input to the axis predicates or to KILL.

U runs first. The off-arms run only after U has passed on that workload.

## Row difference

This definition is fixed before any run.

Let \(L(X)\) be the multiset of non-empty lines of body \(X\). Lines are the file bytes decoded as UTF-8, split on `\n`, with one trailing empty piece from a final newline removed, and with any other empty line removed. A line is the full outfmt text. The fields are the qualified 12 columns: `qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`.

\[
d(X, Y) = \sum_{\ell} \bigl| m_{L(X)}(\ell) - m_{L(Y)}(\ell) \bigr|
\]

\(d\) is the cardinality of the multiset symmetric difference of full lines. The stock side of a comparison is F1 of that workload. F1 and F2 are byte-identical before any \(d\) is interpreted.

The excess copies, stock minus arm and arm minus stock, are split as follows. The coordinate key of a line with at least ten columns is

\[
(\texttt{qseqid}, \texttt{sseqid}, \texttt{qstart}, \texttt{qend}, \texttt{sstart}, \texttt{send}).
\]

A line with fewer than ten columns has no key. Sort each excess by \((\mathrm{key\ or\ the\ line}, \mathrm{full\ line})\). Walk the stock excess in that order. Pair a stock line with the first still-unpaired arm line that has the same key. Each pair is one value-changed pair: the full lines differ, and the pair accounts for one excess line on each side. Unpaired stock excess lines are missing. Unpaired arm excess lines are extra.

\[
d(X, Y) = n_{\mathrm{missing}} + n_{\mathrm{extra}} + 2\, n_{\mathrm{value\text{-}changed}}
\]

Reorder-only: \(L(X) = L(Y)\) as multisets and the sequences of lines differ. Then \(d = 0\), and the three split counts are 0.

\(\nu\) is not an input to the predicates below.

- When \(d > 0\), \(\nu\) is the number of distinct `qseqid` values on a missing line, an extra line, or either line of a value-changed pair.
- When the comparison is reorder-only, the query block of a `qseqid` is the subsequence of lines with that `qseqid`, and the positions of those lines. The block is reordered when that subsequence differs or those positions differ. \(\nu\) is the number of distinct `qseqid` values with a reordered block.
- When the sequences are equal, \(\nu = 0\).

Byte equality of arm U is the raw file bytes, including the final newline. It is a separate predicate from \(d\). Equal bytes imply \(d = 0\) and not reorder-only. The axis predicates and KILL use \(d\), including the clause that reorder-only has \(d = 0\).

Up to five example lines may be stored. The counts are the result. The examples are not.

## Predicates

Let \(S_W\) be F1 of workload \(W\), after F1 and F2 have equal bytes. \(d(\mathrm{arm}, W)\) is \(d\) between that arm's copied body and \(S_W\).

For every workload whose arms are interpreted,

\[
\mathrm{bytes}(U_W) = \mathrm{bytes}(F1_W) = \mathrm{bytes}(F2_W)
\quad\text{and}\quad
\tau(U_W) = 0
\quad\text{and}\quad
\mathrm{status}(U_W) = \texttt{PUBLISHED}.
\]

Otherwise the driver outcome is `CORRECTNESS_FAILURE`. It writes `result.json` and stops. It does not start later arms or later workloads.

\[
\begin{align*}
\mathrm{LOAD\_BEARING}(E) &\iff d(\mathrm{U\text{-}E}, \mathrm{TE}) > 0 \\
\mathrm{UNEXERCISED}(E) &\iff d(\mathrm{U\text{-}E}, \mathrm{TE}) = 0 \\
\mathrm{LOAD\_BEARING}(Q) &\iff d(\mathrm{U\text{-}Q}, \mathrm{TQ}) > 0 \\
\mathrm{UNEXERCISED}(Q) &\iff d(\mathrm{U\text{-}Q}, \mathrm{TQ}) = 0 \\
\mathrm{KILL} &\iff d(\mathrm{U\text{-}EQ}, \mathrm{TE}) = 0 \land d(\mathrm{U\text{-}EQ}, \mathrm{TQ}) = 0
\end{align*}
\]

KILL is not evaluable when `INVALID_INPUT` stops the job before TE or TQ runs. KILL is also not evaluable when TE or TQ stock is `INVALID`, when either U-EQ body is missing, or when an earlier stop prevented either U-EQ from running. A missing body is not \(d = 0\). \(\nu\) does not change these predicates. Status is recorded beside \(d\) and does not change them.

On TQ, \(\chi_Q\) is computed in Workloads after F1 equals F2 and before any arm. \(\chi_Q < 100\) records that workload as UNEXERCISED by construction. That record is not a failure and it does not stop the arms. It does not change the equation for KILL. The result says that a zero on an unexercised-by-construction TQ is not evidence for that conjunction.

\(d\) of U-D is reported for each workload whose arms were interpreted. It is not an axis outcome.

On W1, \(d = 0\) for an off-arm is recorded as "not exercised naturally". That sentence is not a failure. \(d > 0\) on W1 is reported as a number. It is not a driver failure and it is not \(\mathrm{LOAD\_BEARING}\).

## Workloads

Releases, for every workload that runs: old `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_01.fasta.gz` (md5 `5245b19456d9a063b13c46602269bc5f`), new `.../uniprot_sprot_2026_03.fasta.gz` (md5 `bc9d398533e6df582b563c6c03093bd0`).

W1, labelled development. Query `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`, md5 `73885735a402007a416ddcc7ef8b694a`. Before any search the driver requires that file and that md5. A missing file or another md5 is `INVALID_INPUT`. The cache is the qualified \(\theta_{nr}\) stock already at `/scratch1/jjt_373/halo-carc/exploratory/ri-14322894/w1/stock/S0.m8`. The driver reads it and does not rebuild it. `cache_meta` has the fields the indexed update requires:

- `binary_sha256`, the production binary
- `theta`, the object `contract.THETA_NR`
- `cache_sha256`, SHA-256 of that `S0.m8`
- `query_sha256`, SHA-256 of the query file
- `stock_layout`, `contract.check_log` of `S0.log` in that same directory
- `reference_sha256`, SHA-256 of the old release
- `reference_n`, \(574627\)

The cache file and `S0.log` stay read-only.

TE is one path. `pilots/pilot1_halo/halo_pilot1.py` wrote `work/q300.faa`, and `pilots/pilot1_halo/results/pilot1.json` records its md5 `a703200e3967517b57f8f7469bb1bd8c`. Job 14370078 regenerated that file from commit `8356043`. That is the file this protocol runs. v1's `e1_q.faa` md5 `3e5efa5cbd22b83c5533d5c0bec6f9e9` is a different file and is not accepted. The CARC path is `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa`. The required sha256 is `93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8` and the required byte count is 114470. Before `prepare_w1_cache` and before any `stock`, the driver requires that path to exist and its md5, sha256, and byte count to equal those values. A missing file, an unreadable file, or a mismatch on md5, sha256, or byte count is `INVALID_INPUT`. The driver does not walk, does not substitute another file, and does not draw a query set. The W1 cache does not bind TE. The driver then makes one cache fill: `stock` of the old release against that query, `theta=contract.THETA_NR`, with the same meta fields and `reference_n` \(574627\). That fill is not F1, F2, or an arm.

TQ is the constructed file, not W1. The result records `same_file_as_W1` false and `independent_draw` false. The only path the driver reads for TQ is `/scratch1/jjt_373/halo-carc/inputs/s0_qt_20261119.faa`. The driver does not use the W1 cache for TQ.

`carc/ablation/construct_tq.py` builds that file. It is run on CARC before this job, as `python3 -I carc/ablation/construct_tq.py OUTPUT`, with OUTPUT that path. The ablation driver does not run it. It reads W1 at `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa` with the rules of `engineering/fast_update.py` `read_fasta_fast`: gzip only when the suffix is `.gz`, strict UTF-8, split on `\n>`, identifier `header.split()[0]`, newlines removed from the sequence. It requires md5 `73885735a402007a416ddcc7ef8b694a` and exactly 1000 records. Otherwise it writes nothing and exits nonzero.

One `random.Random(20261119)` shuffles each query. It is not reseeded. For \(i\) from 1 to 1000, the constructor copies \(q_i\)'s sequence to a list of characters and shuffles that list once. \(z_i\) is that permutation. A permutation equal to \(q_i\) is kept. There is no redraw. The decoy identifier and the decoy header are both `tqz` and four digits, `tqz0001` through `tqz1000`, with no spaces. `diamond_id` of that header is the header, because the header contains none of `contract.ID_DELIMITERS`. The output order is \(q_1, z_1, q_2, z_2, \ldots, q_{1000}, z_{1000}\). Each \(q_i\) keeps its original header and sequence. The bytes are `>{header}\n{sequence}\n` for each record, which is `write_fasta`'s layout.

Before writing, the constructor builds the 2000 records and calls `contract.check_records(records, "TQ", hashes=False)`. That is the O7 identifier pass: non-empty id, `diamond_id(header) == id`, non-empty sequence, unique ids. If it raises, the constructor writes nothing and exits nonzero. It prints the md5 and the sha256 of the output bytes on stdout, as `TQ_MD5 = ` and `TQ_SHA256 = ` followed by the hex digits.

TQ_MD5 = 32d2d414cc393336a9f1d05aff3f51c9

TQ_SHA256 = e3f8bed805c2de85e20a8b380d909be6a7da37d2b50598087bcac289a4e71847

Those two lines are the constructor's stdout for this path. Both digests are required. A missing file, an unreadable file, or a digest that does not match is `INVALID_INPUT` before any search. Before any search the driver also requires 2000 records in the order \(q_1, z_1, \ldots, q_{1000}, z_{1000}\), decoy id and header `tqz0001` through `tqz1000`, and `contract.check_records(records, "TQ", hashes=False)`. A failure of that shape is `INVALID_INPUT`. The driver does not walk and does not accept another path.

Before any ablation arm, the driver fills one \(\theta_{nr}\) stock cache of this file against the old release, with the same meta fields the W1 cache uses and `reference_n` \(574627\). That fill is not F1, F2, or an arm. The oracle \(F\) is two `stock` runs of this file against the new release, each with `theta=contract.THETA_NR`. If those two bodies differ, TQ is `INVALID`. Its arms are not started and are not interpreted.

After F1 equals F2 and before any arm, the driver computes the following from \(F = \mathrm{F1}\). A row is a non-empty line under the same line rule as \(L\). \(A\) is the set of the 2000 identifiers that have at least one row. \(z_{\mathrm{hit}}\) is the number of decoys `tqz0001` through `tqz1000` that have at least one row. The result lists those decoy identifiers in file order. They stay in the file.

\[
\chi_Q = \bigl|\{ i \in \{1,\ldots,1000\} : q_i \in A \land (z_{i-1} \notin A \lor z_i \notin A) \}\bigr|
\]

There is no \(z_0\), so \(z_0 \notin A\), and \(q_1\) with a hit is counted. Decoys that have hits stay in the file. The constructor does not redraw, and the driver does not delete them.

If \(\chi_Q < 100\), the result records TQ as UNEXERCISED by construction. That is not a failure and it does not stop the arms. KILL remains \(d(\mathrm{U\text{-}EQ}, \mathrm{TE}) = 0\) and \(d(\mathrm{U\text{-}EQ}, \mathrm{TQ}) = 0\). The result also says that a zero on an unexercised-by-construction TQ is not evidence for that conjunction.

TQ is not a second copy of W1, and it is not pilot 4e's subset partition \(A_j, B_j\). The arms run on the full constructed file. The query-axis arm is still U-Q. U-EQ is still the KILL arm.

F1 and F2, for each workload that actually runs, are two `stock` calls of the new release against that workload's query, each with `theta=contract.THETA_NR`. They are the oracle. The old-release cache is not an oracle. If F1 and F2 differ in output bytes, the workload is `INVALID`. Its arms are not started and are not interpreted. Later workloads still start.

Order is W1, then TE, then TQ. U, then U-E, U-Q, U-EQ, U-D.

## Stop rules

Exit 2 writes no `result.json` and starts no search:

- `carc/ablation/REGISTERED.json` is missing, unreadable, or not a JSON object
- `HALO_ABLATION` is unset, does not resolve to this clone, or is `/scratch1/jjt_373/halo-carc/checkout`
- `HALO_ROOT` is not `/scratch1/jjt_373/halo-carc`, or `SLURM_JOB_ID` is unset
- the output path is not an empty `/scratch1/jjt_373/halo-carc/exploratory/ablation-$SLURM_JOB_ID`
- the binary argument is not the production path named above

After that directory is accepted, a stop writes `result.json`, keeps the directory, and does not continue:

| Outcome | Condition |
|---|---|
| `FROZEN_HASH_MISMATCH` | a pinned file does not have the SHA-256 above, before any search |
| `PROTECTED_FILE_CHANGED` | a pinned file's bytes change during the run |
| `PROTOCOL_CHANGED` | `PROTOCOL.md`, `qualify.py`, or `ablation.sbatch` changes during the run |
| `BINARY_MISSING` / `BINARY_HASH_MISMATCH` | the production binary is missing or its SHA-256 differs |
| `INPUT_IDENTITY` | a release md5 differs |
| `INVALID_INPUT` | the W1 query, TE, or TQ is missing or unreadable; the W1 query md5 is not the 32 hex digits named for that file; TE's md5, sha256, or byte count is not the value named for that file; TQ's md5 or sha256 differs from the two digests named above; or TQ is not 2000 records ordered \(q_1, z_1, \ldots, q_{1000}, z_{1000}\) with decoy ids `tqz0001` through `tqz1000`, or `check_records` on those records raises. No search starts |
| `CACHE_ABSENT` / `CACHE_LAYOUT` | the qualified W1 `S0.m8` or `S0.log` is missing, or `check_log` / `verify_facts` refuses the log |
| `CACHE_CHANGED` | that cache or log changes during the run |
| `REBINDING_FAILURE` | an arm does not make exactly the three calls above; the directory is kept |
| `CORRECTNESS_FAILURE` | arm U is not byte-equal to stock, tripwire is not 0, or status is not `PUBLISHED` |
| `EXECUTION_FAILURE` | `stock` or `update` raises outside the update's own refusal path |
| `ROW_DIFFERENCE` | the split does not sum to \(d\), or equal bytes produce \(d \ne 0\) |

`INVALID` stock does not use those outcomes. The workload is marked `INVALID` and left uninterpreted. `INVALID_INPUT` stops before any search.

Exit 0 means the driver finished under these rules. `KILL`, `LOAD_BEARING`, `UNEXERCISED`, UNEXERCISED by construction, and "not exercised naturally" are results inside that exit. They are not softened. UNEXERCISED by construction does not stop the arms.

## Resources

One job: account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, 16 GB, `01:30:00`. Logs are `/scratch1/jjt_373/halo-carc/logs/ablation-%j`. The job sources this clone's `carc/env.sh` for modules, then sets `HALO_CHECKOUT` to the clone. The interpreter is `python3 -I`.

## What a finished result does not decide

It does not decide O1, O8, or the undischarged global-dependency part of O6. It does not decide a speedup. W1 is development data. TQ is the constructed file at `/scratch1/jjt_373/halo-carc/inputs/s0_qt_20261119.faa`. `same_file_as_W1` is false. TE is the pilot-1 `q300.faa` on this cross-release update, not a replay of pilot 1's single-release arm B. A zero on an unexercised-by-construction TQ is not evidence for KILL. `INVALID_INPUT` means a named file was missing or unreadable, or a required digest or the TE byte count did not match. Two matching stock runs do not discharge O8.
