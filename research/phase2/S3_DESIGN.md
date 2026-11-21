# S3 design draft, unregistered

This design is not registered and must not be submitted until the user approves it and R5 reports blocking 0. It does not start S3, does not claim a speed result, and does not close O1, the global-dependency part of O6, O8, or O9. Development EXACT is not O1.

## Scope and objects

S3 uses only the fresh workloads registered by commit `f64577f5141e8f4b909ea0a16e0f2095cea281e2` ("Register the measured proteome index lists"). The fresh query lists are \(Q\), \(Q_{10^4}\), and \(Q_{10^3}\), recorded in the repo as `Q`, `Q_1e4`, and `Q_1e3`.

| Object | Measured | Arithmetic | Prediction |
|---|---|---|---|
| \(Q\) | Count 100000, SHA-256 `f49bad96c33ce3bf2cec56b22f4bbaa3458cc85a40d2cfb58bd5bb7a7cf3240d`; path `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q.json` | Drawn from concatenated fresh proteomes with \(n_Q=287956\), seed 20261120 | Used for Q4 value test only after approval |
| \(Q_{10^4}\) | Count 10000, SHA-256 `faf20044ea9c73a8d73ef1fad43ad68e878a0db1532b6b1a76c5ade12e26fcc2`; path `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e4.json` | Prefix \(Q[:10000]\) | Sizing-independent exactness/cut cells where feasible |
| \(Q_{10^3}\) | Count 1000, SHA-256 `6657d9ee40e7fdb6566d8a9bd48820d7ce54b36220a32fec8ccea5b7610655a0`; path `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e3.json` | Prefix \(Q[:1000]\) | Small computable cells and refusal cells |
| UniRef50 2026_04 | On disk, md5 `0dd988dc772143255691f30c0fb9e396`, release note count 41243524 clusters | Cluster count is not \(n\) and not \(L\) | Current side of the release pair |
| UniRef50 2026_03 | Not extracted; job `14396152` failed | Path unresolved until nested extraction succeeds | No release-pair S3 cell can run yet |
| Sizing | \(n\), \(L\), \(L^*\), halo-cost ratio, \(|\Delta|\), \(|\Delta^+_{\mathrm{rec}}|\): unknown | Unknown until `carc/sizing` jobs finish | Every formula keeps these as symbols |

No S3 data may be drawn from development workloads W1 or \(T_E\). Existing W1/\(T_E\) results may only inform mechanics and are not S3 evidence.

## Questions, cells, predictions, and stops

### Q1. Exactness

Partitioned and incremental output is compared against stock under \(\theta_{nr}\), byte for byte, everywhere stock is computable: either the reference letter count \(L \le L^*\), or a \(10^9\)-letter prefix cell.

| Cell | Measured | Arithmetic | Prediction | Kill or fallback |
|---|---|---|---|---|
| \(Q_{10^3}\), 2026_04 prefix \(10^9\), partitioned \(\theta_{nr}\) vs stock \(\theta_{nr}\) | None yet | \(d=\mathrm{dist}(\mathrm{partitioned},\mathrm{stock})\) | \(d=0\) | \(d>0\) with no named mechanism kills exactness for this cell |
| \(Q_{10^4}\), 2026_04 prefix \(10^9\), partitioned \(\theta_{nr}\) vs stock \(\theta_{nr}\) | None yet | Same distance, larger query set | \(d=0\) | \(d>0\) with no named mechanism kills exactness for this cell |
| \(Q\), 2026_04 if \(L \le L^*\), partitioned \(\theta_{nr}\) vs stock \(\theta_{nr}\) | None yet | Feasible only if sizing proves \(L \le L^*\) | \(d=0\) if feasible | If \(L>L^*\), stock whole-release cell is not computable and must not be invented |
| \(Q\), release-pair candidate-only incremental replay vs stock \(\theta_{nr}\) where stock is computable | None yet | Requires extracted 2026_03 and sizing | \(d=0\) on computable cells | \(d>0\) with no named mechanism kills incremental exactness for this cell |

### Q2. Cut-dependence of stock

This measures stock \(\theta_{def}\) multi-block against stock \(\theta_{def}\) single-block at UniRef50 scale. A nonzero distance is not a Halo failure; it is the measurement.

| Cell | Measured | Arithmetic | Prediction | Kill or fallback |
|---|---|---|---|---|
| \(Q_{10^3}\), 2026_04 prefix \(10^9\), \(\theta_{def}\) multi-block vs single-block | None yet | Report \(d\) and \(\phi=\#\{\mathrm{queries\ with\ any\ differing\ output}\}/1000\) | No numeric prediction until sizing and feasible cuts are known | Do not treat \(d>0\) as a Halo failure |
| \(Q_{10^4}\), 2026_04 prefix \(10^9\), \(\theta_{def}\) multi-block vs single-block | None yet | Report \(d\) and \(\phi\) over 10000 queries | No numeric prediction until sizing and feasible cuts are known | If single-block stock is not computable, mark the cell unresolved |
| \(Q\), UniRef50 2026_04 full current release if \(L \le L^*\) | None yet | Report \(d\) and \(\phi\) over 100000 queries | No numeric prediction until sizing; \(L^*\) unknown | If \(L>L^*\), no full single-block comparator exists |

### Q3. Cost of exactness

Compare sharded \(\theta_{nr}\) against DIAMOND `--multiprocessing` at equal CPU-hours. This is not a speedup claim.

| Cell | Measured | Arithmetic | Prediction | Kill or fallback |
|---|---|---|---|---|
| \(Q_{10^4}\), 2026_04 prefix \(10^9\), sharded \(\theta_{nr}\) vs `--multiprocessing` | None yet | Report CPU-hours for both arms; require equality by allocation | No speedup prediction | Unequal CPU-hours voids the comparison |
| \(Q\), 2026_04 full current release if feasible under sizing | None yet | Report CPU-hours for both arms; exactness is checked separately under Q1 | No speedup prediction | Unequal CPU-hours voids the comparison |

### Q4. Incremental value

Candidate-only replay is compared with a full rerun on the UniRef50 release pair for \(Q\) at equal resources. This is the only permitted value prediction, and it is a prediction rather than a result.

| Cell | Measured | Arithmetic | Prediction | Kill or fallback |
|---|---|---|---|---|
| \(Q\), 2026_03 to 2026_04, candidate-only replay vs full rerun, equal CPU-hours | None yet; 2026_03 path unresolved because job `14396152` failed | \(R=T_{\mathrm{full\ rerun}}/T_{\mathrm{incremental}}\). Value iff \(R \ge 1.5\) at equal CPU-hours, with exactness verified on the same cells | Conditional: if \(|\Delta|\) and the candidate set are small enough after sizing, predict \(R \ge 1.5\); if \(|\Delta|\) is large, the prediction is unresolved | If \(R<1.5\), trigger F3: "Keep the paper and change its claim: exactness and reproducibility at scale with measured cost, not speed." |

### Q5. Refusal

Every partition-unsafe command must be refused before any search starts.

| Cell | Measured | Arithmetic | Prediction | Kill or fallback |
|---|---|---|---|---|
| Adaptive ranking/default `-k` command marked partition-unsafe | None yet | Check refusal path before scheduler launches search | Refusal before search | A search starts |
| MMseqs2 default prefilter or any unpinned global-statistic command marked partition-unsafe | None yet | Check refusal path before scheduler launches search | Refusal before search | A search starts |
| Any S3 sbatch submitted without `HALO_S3_SUBMIT=APPROVED` | None yet | Runtime guard exits 2 before search | Exit 2 before search | A search starts |

## Scheduler and CPU-hours

All S3 work is arrays of jobs with `--time` at most `08:00:00`. The observed queue prior is qualitative: expected queue wall is unknown; 1 h tasks have started immediately and 48 h tasks have waited days.

| Component | Measured | Arithmetic | Prediction |
|---|---|---|---|
| Q1 exactness arrays | None yet | \(C_{Q1}=\sum_{q\in\{10^3,10^4,10^5\}}\sum_{p\in P_{Q1}} a_{q,p} t_{q,p}\), where \(a\) is allocated CPUs and \(t\le8\) h per array task; \(P_{Q1}\) depends on \(L^*\) and feasible prefixes | Unknown until sizing |
| Q2 stock cut-dependence arrays | None yet | \(C_{Q2}=\sum_{q\in\{10^3,10^4,10^5\}}\sum_{c\in C_{\theta def}(L,L^*)} a_{q,c} t_{q,c}\) | Unknown until sizing |
| Q3 equal-CPU comparison | None yet | \(C_{Q3}=2\sum_i a_i t_i\) with paired sharded and `--multiprocessing` arms equal by construction | CPU-hours reported, no speedup claim |
| Q4 incremental value | None yet | \(C_{Q4}=2 A_Q T_{\mathrm{full}}\) allocation budget if the candidate-only arm is capped at equal CPU-hours to full rerun; observed value uses \(T_{\mathrm{full}}/T_{\mathrm{incremental}}\) | Conditional on \(|\Delta|\), \(|\Delta^+_{\mathrm{rec}}|\), and halo-cost ratio |
| Q5 refusal checks | None yet | Numeric fixed budget: 3 commands \(\times\) 1 task \(\times\) 1 CPU \(\times\) at most 1 h = at most 3 CPU-hours | Refusal before search |

Total planned CPU-hours:

\[
C_{\mathrm{S3}} =
C_{Q1}(L^*, Q, Q_{10^4}, Q_{10^3})
+ C_{Q2}(L, L^*, Q, Q_{10^4}, Q_{10^3})
+ C_{Q3}(L, L^*)
+ C_{Q4}(|\Delta|, |\Delta^+_{\mathrm{rec}}|, \mathrm{halo\ cost})
+ C_{Q5}.
\]

The only numeric total independent of \(L^*\), \(L\), and the release-pair sizing is \(C_{Q5}\le3\) CPU-hours, and it must perform no search.

## Non-claims

This draft does not claim speed, except for the pre-registered Q4 value inequality as a conditional prediction. It does not claim default DIAMOND exactness, default BLAST+/MMseqs2 exactness, universal locality, or completion of O1/O6/O8/O9. It does not treat development workloads W1 or \(T_E\) as S3 data.
