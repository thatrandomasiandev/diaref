# EXPLORATORY_PROFILE: P0 cost decomposition (W1, development)

Not evidence for any paper claim. One maintained N_rec + `--no-ranking` update, measured on one shared node. No speedup is reported.

**Measurement job.** 14320249 on `b05-17` (AMD EPYC 7513), non-exclusive, 8 CPUs, 16 GB, partition `main`, account `biyik_1165`. The script requested `--constraint=epyc-7513`; the node’s model line is EPYC 7513. Checkout `3a07b45`. Elapsed 3 min 26 s, exit 0. Record: `carc/perf/results/p0.json` and `/scratch1/jjt_373/halo-carc/exploratory/p0-14320249/`.

**Earlier attempt, no timings.** Job 14320178 failed at 34 s while creating `passT/0`, after the untimed cache fill, because the parent directory did not exist. That directory is kept. Commit `3a07b45` creates the parent. Nothing below comes from 14320178.

## Identities and frozen hashes

Pre-run and post-run SHA-256 of `halo/contract.py`, `halo/update.py`, `nrec/nrec.py`, and `engineering/fast_update.py` match `carc/bench/PROTOCOL.md`.

| Check | Result |
|---|---|
| E₀, E₁, Q md5 | equal to the registered values |
| Counts | n₀ = 574,627, n₁ = 575,748, m = 1,000 |
| Binary | `598df3d1…` |
| Δ, R, N_raw, N_rec, Δ⁺ | 10,239, 9,118, 6,046, 16,855, 27,094 |
| Output SHA-256, every repetition including pass D, pass C, and the sampler runs | `4a2dc9c1…`, the frozen stock file `experiments/bench-14309142/W1_dev/pair_0/F/out.m8` |
| Publication | PUBLISHED, τ = 0, predicates true |
| W1 sizes | discovery 42,417; replay 92,582; U = 75,284; 869 queries with candidates; query halo 123 |

The setup parse that checked the counts was untimed and left the page cache warm. No cold-cache claim.

DIAMOND `Total time` values cited as s̃_d = 1.680 s and s̃_r = 4.698 s are the medians recovered from the preserved logs of job 14309142. This run only re-observes them.

## Timing (pass T, k = 3)

Walls are from the `run_diamond` timer. `M` is parse + identity + diff + select + halo + write. φ is the `filter` stage. ε = T_U − Σ stages. The median row is the median of each column. It is not one repetition, and the medians do not sum to the median of T_U.

| Rep | T_U | parse | identity | diff | select | halo | write | M | b_d | b_r | s_d | s_r | φ | ε |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 17.429 | 2.923 | 2.470 | 3.952 | 0.349 | 0.055 | 0.123 | 9.872 | 0.182 | 0.319 | 1.711 | 4.739 | 0.107 | 0.4995 |
| 1 | 17.277 | 2.920 | 2.429 | 3.929 | 0.342 | 0.057 | 0.182 | 9.860 | 0.152 | 0.383 | 1.651 | 4.669 | 0.105 | 0.4555 |
| 2 | 17.213 | 2.889 | 2.391 | 3.922 | 0.346 | 0.056 | 0.121 | 9.726 | 0.161 | 0.335 | 1.715 | 4.680 | 0.105 | 0.4922 |
| median | 17.277 | 2.920 | 2.429 | 3.929 | 0.346 | 0.056 | 0.123 | 9.860 | 0.161 | 0.335 | 1.711 | 4.680 | 0.105 | 0.4922 |

**(T1)** |(s_d + s_r) − stages[`search`]|. All three absolute residuals are under 0.1 ms. The 0.02 s bound holds.

**(T2)** |(b_d + b_r) − stages[`build`]|. All three absolute residuals are under 0.1 ms. The 0.02 s bound holds.

**(T3)** DIAMOND `Total time` from `P_disc.log` and `P_rep.log`, against s̃_d = 1.680 s and s̃_r = 4.698 s.

| Rep | discovery | replay | discovery vs 1.680 | replay vs 4.698 |
|---|---:|---:|---:|---:|
| 0 | 1.704 | 4.730 | +1.4% | +0.7% |
| 1 | 1.644 | 4.658 | −2.1% | −0.9% |
| 2 | 1.708 | 4.671 | +1.7% | −0.6% |

Every value is inside ±5%. This is a shared node, not the exclusive node of job 14309142.

**(T4)** ε is 0.4995, 0.4555, and 0.4922 s. All three are under 0.5 s. The gap splits in two measured pieces:

| Rep | ε | T_U − total_s | total_s − Σ stages |
|---|---:|---:|---:|
| 0 | 0.4995 | 0.225 | 0.274 |
| 1 | 0.4555 | 0.235 | 0.221 |
| 2 | 0.4922 | 0.216 | 0.276 |

`update()` stores `total_s` and then writes `status.json`. The driver’s T_U includes that write, which is the first column’s gap. The second gap is inside `total_s` and outside every stage: the binary, cache, and query checksums before `parse`, and construction of the candidate list before `total_s` is stored. Those pieces were not timed separately.

Per repetition, T_U − (M + b_d + b_r + s_d + s_r + φ + ε) is about 0.13 ms. That is the stage-timer minus the `run_diamond` timer. At the column-wise medians the same expression is −0.068 s, because a median of sums is not the sum of medians.

## Counts (pass C, one run; its walls are discarded)

| ID | Measured | Predicted | Residual |
|---|---:|---:|---:|
| C1 `read_fasta_fast` | 3 | 3 | 0 |
| C2 entry hashes in `check_records` | 1,150,375 | 1,150,375 | 0 |
| C3 entries through `fast_update.hashes` | 1,150,375 | 1,150,375 | 0 |
| C4 C2 + C3 | 2,300,750 | 2,300,750 | 0 |
| C5 `contexts_fast` | 2 | 2 | 0 |
| C6 `diff_fast` | 1 | 1 | 0 |
| C7 `sigma` | 1,131,018 | 1,131,018 | 0 |
| C8 `halo` | 3 | 3 | 0 |

The three reads are E₀, E₁, and Q. `check_records` was entered three times; the query call has `hashes=False` and adds nothing to C2. `selection` was entered once. `run_diamond` was entered four times. Every counter that §4 predicts to be positive was positive, so the rebinding took effect.

**ρ_hash** = C4 / n₁ = 3.99611, equal to 2(n₀ + n₁) / n₁. The prompt’s 3.998 is that expression rounded to three digits.

**ρ_parse** = 0.280, the ratio of the pass-T median parse time to the median of T_U − s_d − s_r − b_d − b_r. The three repetitions are 0.279, 0.280, and 0.280.

**ρ_diag**, from three separate runs that wrapped only `diff_fast`. Those T_U values are not pass T.

| Rep | diff_fast | stages[`diff`] | ratio |
|---|---:|---:|---:|
| 0 | 0.313 | 3.879 | 0.0807 |
| 1 | 0.317 | 3.891 | 0.0814 |
| 2 | 0.318 | 3.887 | 0.0818 |

The ratio of the medians is 0.0815. The historical raw diff is about 0.32 s. The rest of the ~3.9 s diff stage is the second full hash, the two context builds, and the 1,131,018 signature comparisons. Those three were not timed apart.

**ρ_σ** = C7 / |F̂| = 1,131,018 / 16,865 = 67.06. Section 7 ran, and N_rec ⊆ F̂.

## Memory

Method: after `exec`, read `/proc/<pid>/status` immediately and then every 10 ms. Report the last `VmHWM` and the maximum observed `VmRSS`. `ru_maxrss` is recorded beside them and is not used as the child’s peak.

**Control.** `makedb` on the first 10 records of Q, `--threads 1`. Last VmHWM 12 kB, two samples, wall 9.5 ms. `wait4` `ru_maxrss` 1,742,412 kB. Parent VmRSS at spawn 506,192 kB. The two child readings fall on opposite sides of 50 MB, which is the separation the method requires. Twelve kilobytes is the last sample of a process that finished inside one sampling interval. It is not a demonstrated `makedb` peak. The role figures below come from processes with 17 to 463 samples.

**Sampler runs and pass T.** Three sampler runs had median T_U 17.062 s. Pass T’s median is 17.277 s. The fractional gap is −0.0124: the sampler runs were faster. Pass T’s timings were not replaced. The absolute gap is larger than 1%, so the memory figures stay labeled as sampler-run measurements.

Median over the three sampler runs:

| Role | VmHWM (kB) | max VmRSS (kB) | joint parent+child VmRSS (kB) | samples per run |
|---|---:|---:|---:|---|
| build_d | 75,172 | 75,172 | 1,364,200 | 17 |
| search_d | 69,292 | 69,292 | 1,358,320 | 163–166 |
| build_r | 102,796 | 102,796 | 1,403,172 | 33–36 |
| search_r | 138,564 | 138,484 | 1,438,896 | 458–463 |

The joint column is the median of the maximum simultaneous parent VmRSS + child VmRSS during that child. It is not a sum of peaks and not a job peak.

Python `RUSAGE_SELF.ru_maxrss` at the end of the driver is 1,743,024 kB. Every sampled child’s `ru_maxrss` is 1,742,524–1,742,760 kB. That is the parent peak showing up in `wait4`. The VmHWM column is the child reading.

## Budget arithmetic

These use the column-wise pass-T medians, T̃_F = 21.924 s, T* = 7.308 s, and M′ = 1.5 s. They are arithmetic on this run. They are not expected runtimes.

T_U = M + b_d + b_r + s_d + s_r + φ + ε, with the median residual −0.068 s recorded above.

**(K1)** T_U − M + 1.5 = 8.917 s. T̃_F / 8.917 = 2.46. The ratio is below 3.

**(K2)** s_r* = T* − (1.5 + b_d + b_r + s_d + φ + ε) = 3.003 s. s̃_r / s_r* = 4.698 / 3.003 = 1.56.

**(K3)** T_floor = 1.5 + b_d + s_d + φ + ε + b_r = 4.305 s, with the replay search set to 0. T̃_F / T_floor = 5.09.

## Frontier size (read-only, after pass C)

Matching runs on the parsed releases, stream coordinates with one separator between records. Interior means s_i − 16 ≥ a and t_i + 32 ≤ b on the run’s span [a, b).

| Quantity | Value |
|---|---:|
| Runs r | 8,657 |
| Retained n₁ − \|Δ\| | 565,509 |
| Interior | 548,644 |
| \|F̂\| | 16,865 |
| \|F̂\| / retained | 0.02982 |
| N_rec ⊆ F̂ | holds (16,855 ⊆ 16,865; no counterexample) |
| Frontier Δ and R | 10,239 and 9,118, equal to selection |

\|F̂\| + interior = retained. The frontier Δ set equals selection’s Δ set.

## What this run does not say

One development query file, one release pair, one shared node, three timing repetitions. The counterfactuals are not predictions. Nothing here is a speedup, and nothing here is a new method.
