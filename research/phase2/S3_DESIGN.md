# S3 design draft, unregistered

Revision 2026-11-21. This file supersedes the question list in commit `3401bc7` where they differ. It is not registered and must not be submitted until the user approves it and the second R5 review reports blocking 0. It does not start S3. O1, the global-dependency part of O6, O8, and O9 stay open. Development EXACT is not O1.

Sizing is still running. UniRef \(n\), \(L\), \(L^\star\), and \(|\Delta|\) are unknown. Every CPU-hour below that uses those symbols, or a Swiss-Prot calibration labeled **arithmetic**. Nothing in the arithmetic column is a UniRef measurement.

## Fresh inputs

S3 uses only the lists from commit `f64577f`: \(Q\) (100000), \(Q_{10^4}\) (10000), \(Q_{10^3}\) (1000). Paths are under `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/`. W1 and \(T_E\) are not S3 data. They are the calibration workloads only.

UniRef50 2026_04 is the staged file, md5 `0dd988dc772143255691f30c0fb9e396`. The release-note cluster count 41,243,524 is not \(n\) and not \(L\). 2026_03 is not extracted (job 14396152).

## Hash sample \(E^{(m)}\)

For a modulus \(m\) and the SHA-256 of the accession, in stream order,

\[
E^{(m)}=\bigl[\,e\in E:\ \mathrm{SHA256}(\mathrm{acc}(e))\bmod m=0\,\bigr],\qquad L\bigl(E^{(m)}\bigr)\approx L/m .
\]

The same \(m\) is applied to 2026_03 and 2026_04. Churn on \(E^{(m)}\) is the real release churn restricted to that fixed subset. The check is \(|\Delta|/n\) on \(E^{(m)}\) against the full-release rate. Both rates are unmeasured until 2026_03 exists. A mismatch is reported; it does not by itself kill exactness.

\(m\) is the smallest integer such that

\[
L/m \le \min\bigl(L^\star,\ 2\times10^9,\ L_{8\mathrm{h}}\bigr).
\]

\(2\times10^9\) letters is one block under the 256 MiB fence Halo already enforces (the automatic algorithm follows the actual database size). \(L_{8\mathrm{h}}\) is the largest letter count whose calibrated stock wall is at most 8 h. It is arithmetic, from the heaviest completed BLAST+ \(T_E\) cell:

| Calibration | Source | Value | What it is not |
|---|---|---|---|
| BLAST+ ceiling | job 14396279, task 14, `sacct` elapsed `00:59:09` | 0.9858 h for 300 queries on Swiss-Prot \(L=209017843\), 2 CPUs, `-num_threads 1` | not a mean, not UniRef |
| DIAMOND search | `carc/bench/RESULT.md` W1 cache fill | 19.1 s search for 1000 queries, 2 threads, same \(L\) | not makedb, not UniRef |

\[
t_{\mathrm{blast}}(n_Q,L)=0.9858\,\mathrm{h}\times\frac{n_Q}{300}\times\frac{L}{209017843},\qquad
t_{\mathrm{diamond}}(n_Q,L)=19.1\,\mathrm{s}\times\frac{n_Q}{1000}\times\frac{L}{209017843}.
\]

For \(n_Q=1000\), \(t_{\mathrm{blast}}\le 8\,\mathrm{h}\) gives \(L\le 5.09\times10^8\). That ceiling, not the 2-billion-letter fence, binds Q6 until a UniRef probe says otherwise. \(m\) stays unchosen until \(L\) is measured. No cell is given a fake \(m\).

## Node size

`sinfo -o "%P %m %c %l"` on 2026-11-21:

| Partition | Memory field | CPUs | Timelimit |
|---|---|---|---|
| debug | 128000+ | 20+ | 1:00:00 |
| main | 94000+ | 24+ | 2-00:00:00 |
| gpu | 128000+ | 20+ | 2-00:00:00 |
| oneweek | 64000+ | 20+ | 7-00:00:00 |
| largemem | 1024000+ | 64 | 7-00:00:00 |
| htcondor | 63400 | 16 | 2-00:00:00 |

The node list's largest memory is **1536000 MB** (`largemem`, epyc-9354). The largest epyc-7513 node is **1024000 MB** (`largemem`). A projection above 1536000 MB is not submitted. A projection above 1024000 MB cannot keep `--constraint=epyc-7513`.

The 240 GB probe array **14432990** was cancelled before it started. The replacement starts at \(L'=10^9\) with **64 GB**. The next rung is submitted only after that MaxRSS exists, with memory at most \(1.3\times\mathrm{MaxRSS}\times L'_{\mathrm{next}}/L'_{\mathrm{prev}}\). The ladder stops at the first projection that exceeds 1536000 MB.

## Q1. Exactness

Partitioned and incremental \(\theta_{\mathrm{nr}}\) against single-block stock, byte for byte, on \(E^{(m)}\) (ground truth) and on a \(10^9\)-letter prefix when \(L^\star\) allows it. Prediction: \(d=0\). Kill: \(d>0\) with no named mechanism. A full-release stock search that does not fit in 8 h is not split by query. It moves to \(E^{(m)}\), or to `--multiprocessing` only under assumption \(A_{\mathrm{mp}}\) below, and the cell says which.

## Q2. Cut-dependence of stock

\(\theta_{\mathrm{def}}\) multi-block against \(\theta_{\mathrm{def}}\) single-block. Report \(d\) and \(\phi\). A nonzero \(d\) is the measurement, not a Halo failure. If single-block \(\theta_{\mathrm{def}}\) does not fit in 8 h, the cell is run on \(E^{(m)}\) and is not called a full-UniRef50 cut measurement.

## Q3. Cost of exactness

Sharded \(\theta_{\mathrm{nr}}\) against DIAMOND `--multiprocessing` at equal CPU-hours. No speedup prediction. Unequal CPU-hours voids the comparison.

## Q4. Incremental value

Value on a scale iff that scale's ratio is at least 1.5. The denominator is the same on both scales: discovery, halo, replay, and bookkeeping.

\[
R_{m}=\frac{\mathrm{CPUh}\bigl(\text{single-block stock }\theta_{\mathrm{nr}}\text{ on }E^{(m)}\bigr)}{\mathrm{CPUh}\bigl(\text{discovery}+\text{halo}+\text{replay}+\text{bookkeeping}\bigr)},
\]
\[
R_{\mathrm{full}}=\frac{\mathrm{CPUh}\bigl(\texttt{--multiprocessing}\ \theta_{\mathrm{nr}}\text{ on full UniRef50}\bigr)}{\mathrm{CPUh}\bigl(\text{discovery}+\text{halo}+\text{replay}+\text{bookkeeping}\bigr)}.
\]

On \(E^{(m)}\) the numerator is the single-block stock. That run fits in the 8 h cap by the choice of \(m\), and it is the exact full rerun. `--multiprocessing` is not the value baseline there. It is only the \(A_{\mathrm{mp}}\) check against that stock.

| Scale | Numerator | Ground truth | Exactness claim |
|---|---|---|---|
| \(E^{(m)}\) | single-block stock \(\theta_{\mathrm{nr}}\) | that same stock | the value cell and the exactness cell are the same run |
| full UniRef50 | `--multiprocessing` \(\theta_{\mathrm{nr}}\) | none, if single-block stock does not fit in 8 h | conditional on \(A_{\mathrm{mp}}\) |

**\(A_{\mathrm{mp}}\):** `--multiprocessing` under \(\theta_{\mathrm{nr}}\) equals single-block stock. Evidence already in hand is job 14384991: six Swiss-Prot \(\theta_{\mathrm{nr}}\) cells, \(d=0\) against single and against multi (`carc/mp_chunked/REVIEW.md`). The new check is the same comparison on \(E^{(m)}\). Prediction of that check: \(d=0\). If it fails, full-UniRef50 exactness is not claimed. The Swiss-Prot result does not by itself establish \(A_{\mathrm{mp}}\) on UniRef50.

Context, not the numerator: CPU-hours of a full rerun under \(\theta_{\mathrm{def}}\), the command users run. PATH_FORWARD records that under \(\theta_{\mathrm{def}}\), `--multiprocessing` matches multi-block and can differ from single-block. That context is not used as \(R\).

Failing \(R_m\ge 1.5\), or \(R_{\mathrm{full}}\ge 1.5\) if that scale is run, triggers F3: "Keep the paper and change its claim: exactness and reproducibility at scale with measured cost, not speed."

Arithmetic at the BLAST 8 h letter cap \(L=5.09\times10^8\), \(Q\) of \(10^5\) queries, DIAMOND search only:

\[
t_{\mathrm{diamond}}=19.1\,\mathrm{s}\times 100\times\frac{5.09\times10^8}{209017843}\approx 4650\,\mathrm{s}\approx 1.29\,\mathrm{h}.
\]

At 2 CPUs that is about 2.6 CPU-hours for the search. makedb, discovery, halo, replay, and bookkeeping are not in that figure. Their UniRef CPU-hours are unknown until the \(10^9\) probe returns. Neither \(R_m\) nor \(R_{\mathrm{full}}\) is numeric yet.

## Q5. Refusal

Every partition-unsafe command is refused before search. Prediction: exit before a search. Kill: a search starts. The unsubmitted `carc/s3` scripts already exit 2 unless `HALO_S3_SUBMIT` is exactly `APPROVED`.

## Q6. BLAST+ at scale

On \(E^{(m)}\), with \(Q_{10^3}\), under \(\theta^{\mathrm{blast}}_{\mathrm{safe}}\): the C0 cells (halo empty at \(k\in\{2,4,8\}\)) and the grid. Prediction: \(d=0\), the same C0 statement as the Swiss-Prot pilot. Kill: \(d>0\) with no named mechanism. This cell is why \(L(E^{(m)})\) is held to the 8 h BLAST ceiling above. It is not split into query pieces.

## Q7. Changing query set at scale

\(Q_{10^4}\) to \(Q'_{10^4}\) with 10% churn: \(10^3\) deletions, insertions, and modifications in total, drawn by `random.Random(20261201)`, against \(E^{(m)}\). The edits are built so lines appear, as in the construction checked by job 14396463.

| Cell | Prediction |
|---|---|
| Full rule | \(d=0\) |
| `without_N` | \(d\ge 1\) |
| `without_mod` | \(d\ge 1\) |

Job 14396463 got \(d=1\) for `without_mod` against a prediction of \(\ge 3\). That stronger threshold is not reused. A control with \(d=0\) is UNEXERCISED, not a pass. Kill of the full rule: \(d>0\) with no named mechanism.

## CPU-hours

No task exceeds 8 h of wall time. A stock run that cannot is moved, as specified above. It is never split by query.

| Piece | Measured on UniRef | Arithmetic | Prediction |
|---|---|---|---|
| \(n\), \(L\), \(L^\star\), \(m\), \(\|\Delta\|\) | unknown (jobs 14432988, 14432989_0, and the resized probe and census) | — | unchosen |
| One BLAST+ \(Q_{10^3}\) stock on \(E^{(m)}\) at \(L=5.09\times10^8\) | none | \(t_{\mathrm{blast}}=8\,\mathrm{h}\) by the ceiling; CPUh \(=16\) at 2 CPUs | fits in one task only at or below this \(L\) |
| One DIAMOND search of \(Q\) on that same \(L\) | none | \(19.1\,\mathrm{s}\times 100\times(5.09\times10^8/209017843)\approx 4650\,\mathrm{s}\); about 2.6 CPU-hours at 2 CPUs | makedb unknown |
| Q4 ratio | none | not numeric | \(R_m\ge 1.5\) and, if run, \(R_{\mathrm{full}}\ge 1.5\) are pass lines, not results |
| Q5 | none | \(\le 3\) CPU-hours, no search | refusal |
| Total \(C_{\mathrm{S3}}\) | none | \(C_{Q1}+\cdots+C_{Q7}\), each a sum of allocated CPUs times wall, each wall \(\le 8\,\mathrm{h}\) | the largest single task is the BLAST+ \(Q_{10^3}\) stock on \(E^{(m)}\), sized to 8 h by \(m\) |

\(C_{\mathrm{S3}}\) gets a single integer only after \(L\) and the probe wall exist. Until then the total is that sum, and the largest task is the one the modulus is chosen to keep inside 8 h.

## What this revision does not do

It does not submit S3. It does not claim \(A_{\mathrm{mp}}\) on UniRef50. It does not treat the 19.1 s or the 59 min figures as UniRef rates. It does not fill \(L^\star\) from a rung that has not run.
