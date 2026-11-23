# S3 design draft, unregistered

Revision 2026-11-21, amended the same night for the fence, the two moduli, and Q0. This file supersedes the question list in commit `3401bc7` and the single-modulus text in `fedfc3c` where they differ. It is not registered and must not be submitted until the user approves it and R5 reports blocking 0 on this amendment. It does not start S3. O1, the global-dependency part of O6, O8, and O9 stay open. Development EXACT is not O1.

## §0. Planner ruling (2026-11-21): D1.5 decided

Planner ruling of 2026-11-21. This supersedes PATH_FORWARD §0.6 on CARC. The CARC copy of PATH_FORWARD lacks §0.6a. That section reads, verbatim:

> S3 is no longer gated on D1.5. It is gated only on the conditional approval: \(L^\star\) measured at \(2\times10^9\), \(m_D\) fixed, an integer \(C_{\mathrm{S3}} \le 3000\) CPU-hours, every task \(\le 8\) h, and R5 blocking 0. Q4 waits for a usable release pair.

From 2026-11-21 onward, the S3 gate is exactly that list and nothing else. Submission still requires `HALO_S3_SUBMIT=APPROVED` in the environment. Q4 is not on the S3 gate.

**Gate status (collection round 3, 2026-11-21):**

| Gate item | Status |
|---|---|
| \(L^\star\) measured at \(2\times10^9\) | missing (\(10^9\) MaxRSS known but was Query-indexed, not \(\theta^{*}_{\mathrm{nr}}\); \(2\times10^9\) \(\theta^{*}_{\mathrm{nr}}\) probe submitted) |
| \(m_D\) fixed | missing (waits on \(L^\star\)); arithmetic candidate remains \(m_D=8\), \(m_B=32\) |
| integer \(C_{\mathrm{S3}}\le 3000\) CPU-hours | missing (not an integer until \(L^\star\) and the planned task table are fixed) |
| every task \(\le 8\) h | design constraint holds; not confirmed on measured UniRef walls |
| R5 blocking 0 | holds on the current draft (`research/phase2/REVIEW_S3.md`: `s3_design_blocking_total: 0`) |
| `HALO_S3_SUBMIT=APPROVED` | not set; no S3 submit |

**Q4 release pair (not on the S3 gate).** Job `14432988` listed `uniref50.tar` from 2026_03: members are `README`, `uniref50.release_note`, `uniref50.xml.gz`, `uniref.xsd`. **No usable FASTA.** Pair 2026_03→2026_04 is not available from that archive.

**Fallback pair: UniRef50 2026_04 → 2026_05.** We hold the 2026_04 FASTA (md5 `0dd988dc772143255691f30c0fb9e396`). Download the 2026_05 FASTA as soon as it is current. As of 2026-11-22, FTP `current_release` is still **2026_04 (04-Nov-2026)** (`uniref50.release_note`); 2026_05 is not published yet. Swiss-Prot 2026_03→2026_04 (job 14458824) is the Q4 dry run only and is not the UniRef Q4 pair.

Job `14432989_0` measured UniRef50 2026_04: \(n=41243524\), \(L=12727386480\). \(L^\star\) is unknown (probe `14433098` FAILED for missing `/usr/bin/time`; resubmit `14433390` was pending when CARC became unreachable). \(m_D\) and \(m_B\) below are arithmetic from that \(L\) and are confirmed only after \(L^\star\). Every other CPU-hour is labeled arithmetic. Nothing in the arithmetic column is a UniRef timing. Q0 job `14433386` reported `outcome=pass` on Swiss-Prot under \(\theta^{*}_{\mathrm{nr}}\).

## Fresh inputs

S3 uses only the lists from commit `f64577f`: \(Q\) (100000), \(Q_{10^4}\) (10000), \(Q_{10^3}\) (1000). Paths are under `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/`. W1 and \(T_E\) are not S3 data. They are the calibration workloads only.

UniRef50 2026_04 is the staged file, md5 `0dd988dc772143255691f30c0fb9e396`. The release-note cluster count 41,243,524 is not \(n\) and not \(L\). 2026_03 is not extracted (job 14396152).

## Two samples, and the fence

`halo/contract.py` keeps two different limits, and this draft previously collapsed them.

\[
\texttt{BLOCK\_LETTERS}=2\times10^9,\qquad \texttt{QUERY\_INDEXED\_MIN\_DB}=256\times2^{20}=2^{28}=268{,}435{,}456.
\]

`BLOCK_LETTERS` is the `-b 2.0` single-block budget (`contract.py:20`). `QUERY_INDEXED_MIN_DB` is the automatic-algorithm fence (`contract.py:21`, `double_indexed.cpp:65`). `check_preconditions` refuses any database at or above \(2^{28}\) letters (`contract.py:77`). \(2\times10^9\) letters is not under that fence. It is about six times past it. An \(E^{(m)}\) with \(L\ge 2^{28}\) is outside the maintained contract: stock and replay can choose different automatic algorithms. This draft does not edit `halo/contract.py`.

Every S3 DIAMOND command, stock, `--multiprocessing`, discovery, and replay, uses

\[
\theta^{*}_{\mathrm{nr}}=\theta_{\mathrm{nr}}+\texttt{--algo 0}.
\]

`Algo::DOUBLE_INDEXED` is 0 (`config.h:402`). Every log must contain `Algorithm: Double-indexed`. Q0 qualifies this configuration on Swiss-Prot before any S3 DIAMOND search. S3 drivers build the argv themselves.

For a modulus \(m\) and the SHA-256 of the accession, in stream order,

\[
E^{(m)}=\bigl[\,e\in E:\ \mathrm{SHA256}(\mathrm{acc}(e))\bmod m=0\,\bigr],\qquad L\bigl(E^{(m)}\bigr)\approx L/m .
\]

DIAMOND and BLAST+ use different moduli, with \(m_D\mid m_B\), so the BLAST+ sample is a subset of the DIAMOND sample:

\[
E^{(m_B)}\subseteq E^{(m_D)},\qquad L/m_D\le\min(L^\star,\,2\times10^9,\,L^{D}_{8\mathrm{h}}),\qquad L/m_B\le L^{B}_{8\mathrm{h}}.
\]

The same pair \((m_D, m_B)\) is applied to 2026_03 and to 2026_04. Churn on each sample is the real release churn on that fixed subset. The check is \(|\Delta|/n\) on the sample against the full-release rate. Both rates wait on a 2026_03 FASTA. A mismatch is reported and does not by itself kill exactness.

With the measured \(L=12727386480\), the arithmetic candidates are \(m_D=8\) and \(m_B=32\):

| Modulus | \(L/m\) | Against the caps |
|---|---|---|
| \(m_D=8\) | \(1{,}590{,}923{,}310\) | under \(2\times10^9\); above \(2^{28}\), so only legal under \(\theta^{*}_{\mathrm{nr}}\); still subject to \(L^\star\) and to the Q0 thread result |
| \(m_B=32\) | \(397{,}730{,}827.5\) | under the BLAST+ ceiling \(5.09\times10^8\); \(8\mid 32\) |

\(L^{B}_{8\mathrm{h}}=5.09\times10^8\) is the letter count at which \(t_{\mathrm{blast}}(1000, L)=8\,\mathrm{h}\), from the ceiling below. \(L^{D}_{8\mathrm{h}}\) is not fixed until Q0 reports the wall at the thread count S3 will use. The 19.1 s figure is 2 threads. If Q0 finds a nonzero thread distance, stock stays at `--threads 2` and \(m_D\) is increased until that 2-thread arithmetic fits in 8 h. If \(L^\star<1.59\times10^9\), \(m_D\) is increased the same way, and \(m_B\) stays a multiple of the new \(m_D\).

Q1–Q4 and Q7 use \(E^{(m_D)}\). Q6 uses \(E^{(m_B)}\).

| Calibration | Source | Value | What it is not |
|---|---|---|---|
| BLAST+ ceiling | job 14396279, task 14, `sacct` elapsed `00:59:09` | 0.9858 h for 300 queries on Swiss-Prot \(L=209017843\), 2 CPUs, `-num_threads 1` | not a mean, not UniRef |
| DIAMOND search | `carc/bench/RESULT.md` W1 cache fill | 19.1 s search for 1000 queries, 2 threads, same \(L\) | not makedb, not UniRef, not 8 or 24 threads |

\[
t_{\mathrm{blast}}(n_Q,L)=0.9858\,\mathrm{h}\times\frac{n_Q}{300}\times\frac{L}{209017843},\qquad
t_{\mathrm{diamond}}(n_Q,L)=19.1\,\mathrm{s}\times\frac{n_Q}{1000}\times\frac{L}{209017843}.
\]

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

## Q0. Qualification of \(\theta^{*}_{\mathrm{nr}}\)

Registered pilot, Swiss-Prot, development calibration. Not an S3 cell and not O1. The driver is `carc/q0/`. It does not edit `halo/contract.py`. It appends `--algo 0` itself. Independent R1 must report blocking 0 before the job is submitted.

On \(W_1\) and on \(T_E\), each arm run twice, ordered bytes:

\[
d\bigl(\mathrm{Out}_{\theta^{*}_{\mathrm{nr}}},\ \mathrm{Out}_{\theta_{\mathrm{nr}}}\bigr)=0,\qquad
d\bigl(\mathrm{Out}_{\theta_{\mathrm{nr}},\,t},\ \mathrm{Out}_{\theta_{\mathrm{nr}},\,2}\bigr)=0\quad t\in\{8,24\}.
\]

A nonzero distance on the `--algo 0` arm kills \(\theta^{*}_{\mathrm{nr}}\) for S3. A nonzero thread distance is a finding, not a rerun: stock stays at `--threads 2`, and \(m_D\) is resized so the 2-thread arithmetic fits in 8 h. Wall times are recorded and are not a speed claim.

## Q1. Exactness

Partitioned and incremental \(\theta^{*}_{\mathrm{nr}}\) against single-block \(\theta^{*}_{\mathrm{nr}}\) stock, byte for byte, on \(E^{(m_D)}\). Prediction: \(d=0\). Kill: \(d>0\) with no named mechanism. Every log must read `Algorithm: Double-indexed`. A full-release stock search that does not fit in 8 h is not split by query. It stays on \(E^{(m_D)}\) after \(m_D\) is increased, or it uses `--multiprocessing` under \(\theta^{*}_{\mathrm{nr}}\) only with \(A_{\mathrm{mp}}\). The cell says which.

## Q2. Cut-dependence of stock

\(\theta_{\mathrm{def}}\) multi-block against \(\theta_{\mathrm{def}}\) single-block on \(E^{(m_D)}\). Report \(d\) and \(\phi\). A nonzero \(d\) is the measurement, not a Halo failure. This question does not use \(\theta^{*}_{\mathrm{nr}}\). If single-block \(\theta_{\mathrm{def}}\) does not fit in 8 h, \(m_D\) is increased for this cell as well. It is not called a full-UniRef50 cut measurement. Q2 needs only 2026_04.

## Q3. Cost of exactness

Sharded \(\theta^{*}_{\mathrm{nr}}\) against DIAMOND `--multiprocessing` under the same \(\theta^{*}_{\mathrm{nr}}\), at equal CPU-hours, on \(E^{(m_D)}\). No speedup prediction. Unequal CPU-hours voids the comparison. Needs only 2026_04.

## Q4. Incremental value

Value on a scale iff that scale's ratio is at least 1.5. The denominator is the same on both scales: discovery, halo, replay, and bookkeeping.

\[
R_{m}=\frac{\mathrm{CPUh}\bigl(\text{single-block stock }\theta^{*}_{\mathrm{nr}}\text{ on }E^{(m_D)},\text{ including every makedb}\bigr)}{\mathrm{CPUh}\bigl(\text{discovery}+\text{halo}+\text{replay}+\text{bookkeeping},\text{ including every makedb}\bigr)},
\]
\[
R_{\mathrm{full}}=\frac{\mathrm{CPUh}\bigl(\texttt{--multiprocessing}\ \theta^{*}_{\mathrm{nr}}\text{ on the release pair},\text{ including every makedb}\bigr)}{\mathrm{CPUh}\bigl(\text{discovery}+\text{halo}+\text{replay}+\text{bookkeeping},\text{ including every makedb}\bigr)}.
\]

On \(E^{(m_D)}\) the numerator is the single-block stock under \(\theta^{*}_{\mathrm{nr}}\). `--multiprocessing` is not that numerator. It is the \(A_{\mathrm{mp}}\) check against that stock, also under \(\theta^{*}_{\mathrm{nr}}\).

| Scale | Numerator | Ground truth | Exactness claim |
|---|---|---|---|
| \(E^{(m_D)}\) | single-block stock \(\theta^{*}_{\mathrm{nr}}\) | that same stock | the value cell and the exactness cell are the same run |
| release pair | `--multiprocessing` \(\theta^{*}_{\mathrm{nr}}\) | none, if single-block stock of the full new release does not fit in 8 h | conditional on \(A_{\mathrm{mp}}\) |

**Q4 depends on a second release.** The denominator's discovery set is the churn between 2026_03 and 2026_04 on \(E^{(m_D)}\). Job `14432988` is listing the inner `uniref50.tar` from `uniref2026_03.tar.gz` and has not finished. If that listing has a usable FASTA member, the pair is 2026_03 → 2026_04. If it does not, Q4 uses 2026_04 → the next UniProt release. The local release notes record 2026_03 on 02-Sep-2026 and 2026_04 on 04-Nov-2026. They do not name the next release or its date. The gap between those two notes is 63 days. Repeating that gap is an extrapolation, not an announcement: early January 2027. The EuroSys date in `research/PATH_FORWARD.md` is an extrapolation to about mid-May 2027. An early-January release leaves about four months before that submission. A release after the submission date means this cycle's Q4 cannot use the new pair. Q1, Q2, Q3, Q5, Q6, and Q7 need only 2026_04 and do not wait.

**\(A_{\mathrm{mp}}\):** `--multiprocessing` under \(\theta^{*}_{\mathrm{nr}}\) equals single-block \(\theta^{*}_{\mathrm{nr}}\) stock. The Swiss-Prot evidence is job 14384991 under \(\theta_{\mathrm{nr}}\) without `--algo 0`: six cells, \(d=0\) against single and against multi. That is not \(A_{\mathrm{mp}}\) for \(\theta^{*}_{\mathrm{nr}}\) and not for UniRef50. The new check is multiprocessing against single-block stock on \(E^{(m_D)}\), both under \(\theta^{*}_{\mathrm{nr}}\). Prediction: \(d=0\). If it fails, the release-pair exactness claim is not made.

Context, not the numerator: CPU-hours of a full rerun under \(\theta_{\mathrm{def}}\), the command users run. PATH_FORWARD records that under \(\theta_{\mathrm{def}}\), `--multiprocessing` matches multi-block and can differ from single-block. That context is not used as \(R\).

Failing \(R_m\ge 1.5\), or \(R_{\mathrm{full}}\ge 1.5\) if that scale is run, triggers F3: "Keep the paper and change its claim: exactness and reproducibility at scale with measured cost, not speed."

### Q4 update-run instrumentation (reported, not gated)

For every Q4 **update** run (the incremental denominator on \(E^{(m_D)}\) and on the release pair), record and report—without using them as gates or as substitutes for \(R\):

| Field | Definition |
|---|---|
| discovery CPU-seconds, discovery wall | DIAMOND (and makedb) time charged to the discovery search only |
| replay CPU-seconds, replay wall | DIAMOND (and makedb) time charged to all replay-group searches only |
| \(\lvert A\rvert/\lvert Q\rvert\) | \(\lvert\{q\in Q:A_q\neq\varnothing\}\rvert/\lvert Q\rvert\), where \(A_q\) is the discovery-admitted subject set for query \(q\) (subjects newly kept after discovery ∩ \(W\), before merge with retained old targets) |
| \(\lvert W\rvert\) | maintained selection \(\lvert\Delta\cup n_{\mathrm{rec}}\rvert\) in records |
| \(\lvert W\cup H_{\rho_E}(W)\rvert\) | discovery reference set in **records** and in **letters**, each also as a fraction of \(L(E_1)\) |
| window-only share of \(W\) | \(\lvert n_{\mathrm{rec}}\rvert/\lvert W\rvert\) (retained identities whose window signature differs; not \(\Delta\)) |

Bookkeeping and stock/numerator timings stay in the existing \(R\) accounting. \(R_m\) and \(R_{\mathrm{full}}\) are computed exactly as above; these fields do not enter the 1.5 threshold. Development timings on Swiss-Prot (job 14458824) are calibration only and are not S3 measurements.

Arithmetic for the Q4 search of \(Q\) at \(L/m_D=1590923310\), 2 threads, search only:

\[
t_{\mathrm{diamond}}=19.1\,\mathrm{s}\times 100\times\frac{1590923310}{209017843}\approx 14540\,\mathrm{s}\approx 4.0\,\mathrm{h},
\]

about 8.1 CPU-hours at 2 CPUs. makedb is not in that figure. The ratio is not numeric until makedb and the incremental side are measured. The \(4650\,\mathrm{s}\) figure is \(t_{\mathrm{diamond}}(10^5, 5.09\times10^8)\) and is not the \(m_D=8\) sample.

## Q5. Refusal

Every partition-unsafe command is refused before search. Prediction: exit before a search. Kill: a search starts. The unsubmitted `carc/s3` scripts already exit 2 unless `HALO_S3_SUBMIT` is exactly `APPROVED`.

## Q6. BLAST+ at scale

On \(E^{(m_B)}\), with \(Q_{10^3}\), under \(\theta^{\mathrm{blast}}_{\mathrm{safe}}\): the C0 cells (halo empty at \(k\in\{2,4,8\}\)) and the grid. Prediction: \(d=0\). Kill: \(d>0\) with no named mechanism. At \(L/m_B\approx 3.98\times10^8\), \(t_{\mathrm{blast}}(1000, L/m_B)\approx 6.3\,\mathrm{h}\) by the ceiling above. That is arithmetic. The cell is not split into query pieces. Needs only 2026_04.

## Q7. Changing query set at scale

Needs only 2026_04 and \(E^{(m_D)}\).

**Q7a.** Random 10% churn of \(Q_{10^4}\): \(10^3\) deletions, insertions, and modifications in total, from `random.Random(20261201)`. Full rule only. Prediction: \(d=0\). Kill: \(d>0\) with no named mechanism.

**Q7b.** A few targeted edits, each verified to make a line appear for an unchanged query, as in job 14396463. Controls `without_N` and `without_mod`. Prediction: \(d\ge 1\) on each control. A control with \(d=0\) is UNEXERCISED. The \(\ge 3\) prediction that failed on 14396463 is not reused.

## CPU-hours

No task exceeds 8 h of wall time. A stock run that cannot is moved by increasing \(m_D\) or \(m_B\), as specified above. It is never split by query. Both the numerator and the denominator of \(R_m\) and of \(R_{\mathrm{full}}\) include every `makedb` they need.

Q0 is in (`14433386`, `outcome=pass`). \(L^\star\) is not. \(C_{\mathrm{S3}}\) is therefore not an integer yet: the gate requires one integer equal to \(\sum (\mathrm{CPUs}\times\mathrm{requested\ hours})\) over the planned tasks, \(\le 3000\), after \(m_D\) is fixed.

| Piece | Measured | Arithmetic | Prediction |
|---|---|---|---|
| \(n\), \(L\) | job `14432989_0`: \(n=41243524\), \(L=12727386480\) | — | — |
| Q0 \(\theta^{*}_{\mathrm{nr}}\) | job `14433386`: `outcome=pass` | — | configuration admitted for design arithmetic |
| \(L^\star\), confirmed \(m_D\), \(m_B\) | probe not finished | candidates \(m_D=8\), \(m_B=32\) | unconfirmed |
| Q6 BLAST+ stock, \(Q_{10^3}\), \(L/32\) | none | \(\approx 6.3\,\mathrm{h}\) wall, 12.5 CPU-hours at 2 CPUs | fits in one 8 h task if the ceiling holds |
| Q4 numerator search of \(Q\) on \(L/8\), 2 threads, no makedb | none | \(\approx 4.0\,\mathrm{h}\) wall, 8.1 CPU-hours at 2 CPUs | makedb unknown |
| Q5 | none | \(\le 3\) CPU-hours, no search | refusal |
| Total \(C_{\mathrm{S3}}\) | none | not an integer | largest single task, on this arithmetic, is the Q6 BLAST+ stock; a \(E^{(m_D)}\) `makedb` could exceed it and is unmeasured |

The integer total is filled after \(L^\star\) fixes \(m_D\), and only then. Calibrations stay labeled arithmetic.

## What this revision does not do

It does not submit S3. It does not claim \(A_{\mathrm{mp}}\) on UniRef50. It does not treat the 19.1 s or the 59 min figures as UniRef rates. It does not fill \(L^\star\) from a rung that has not run.
