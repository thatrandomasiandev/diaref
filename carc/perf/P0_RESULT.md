# EXPLORATORY_PROFILE: P0 cost decomposition (W1, development)

Label: `EXPLORATORY_PROFILE`. One maintained N_rec update on W1, with θ_nr left unchanged. This file integrates job 14320249 (timings and the `diff_fast` diagnostic) with job 14320888 (observed `entry_hash` calls, exe-confirmed memory, frontier, and per-repetition budget arithmetic). It is a measurement record. It does not establish general correctness, novelty, or a 3× speedup.

The previous text of this file is commit `05093c2`. `carc/perf/results/p0.json` is still the byte record of job 14320249 (SHA-256 `c3b22da8…`). The correction record is `carc/perf/results/p0_corrected.json` (SHA-256 `1208aaf9…`), copied from `/scratch1/jjt_373/halo-carc/exploratory/p0corr-14320888/`.

## Jobs

| Job | Role | Node | Checkout | Result |
|---|---|---|---|---|
| 14320178 | first attempt | a01-18 | `aa0f441` | Failed at 34 s. `passT/0` had no parent directory. No timings. Directory kept. |
| 14320249 | pass T and pass D | b05-17, EPYC 7513, non-exclusive, 8 CPUs, 16 GB | `3a07b45` | Completed in 3 min 26 s. Timings reused below. |
| 14320888 | counts, memory, frontier, budget | a04-05, EPYC 7513, non-exclusive, 8 CPUs, 16 GB | `b6de072` | Completed in 1 min 47 s, exit 0. |

Both measurement scripts requested `--constraint=epyc-7513`, account `biyik_1165`, partition `main`. `lscpu` on each node reports AMD EPYC 7513. `SLURM_JOB_CONSTRAINTS` was unset inside the job environment. Pass T and the correction ran on different nodes. Counts and memory are not a remeasurement of the pass T walls.

## What was reused, and why

Pass T and pass D were not rerun. Their timers wrap `run_diamond` and `diff_fast` only, so the defective entry-hash counter did not enter them.

Job 14320249’s C2 added `len(records)` inside a wrapper of `update.check_records`. That is an inferred size. `check_records` calls `entry_hash` through `contract`’s globals (`halo/contract.py`). Job 14320888 wrapped `contract.entry_hash` and required, before the update, that `update.check_records` resolve that same function. A zero count would have stopped the job.

Job 14320249’s child VmHWM is unmeasured for claims. Its control required VmHWM under 50 MB. Those samples stay in `p0.json` as readings taken after `comm == "diamond"`.

Reviews and the resolution of the disagreements are in `carc/perf/review/`. The operative rules are `carc/perf/P0_SPEC.md`.

## Identities

Pre-run and post-run SHA-256 of `halo/contract.py`, `halo/update.py`, `nrec/nrec.py`, and `engineering/fast_update.py` match `carc/bench/PROTOCOL.md` on job 14320888, as they did on job 14320249.

| Check | Result |
|---|---|
| E₀, E₁, Q md5 | `5245b194…`, `bc9d3985…`, `73885735…` |
| Parse lengths on the counting update | 574,627; 575,748; 1,000 |
| Binary | `598df3d1…` |
| Δ, R, N_raw, N_rec, Δ⁺ | 10,239; 9,118; 6,046; 16,855; 27,094 |
| Output SHA-256 on the counting update and on all three memory updates | `4a2dc9c1…`, the preserved stock file |
| Publication | PUBLISHED, τ = 0 |

Pass T and pass D, already recorded, published the same output. W1 sizes on the memory updates: discovery 42,417; replay 92,582; U = 75,284; 869 queries with candidates; query halo 123.

The cache fill is untimed. No cold-cache claim. DIAMOND log totals cited as 1.680 s and 4.698 s are the medians from job 14309142. This profile only re-observes them.

## Timing (pass T, job 14320249, three repetitions)

`M` is parse + identity + diff + select + halo + write. `b_d`, `b_r`, `s_d`, `s_r` are the outer subprocess walls of discovery build, replay build, discovery search, and replay search. φ is the filter stage. ε = T_U − Σ stages, so the status write and the unstaged work inside `update` sit in ε. The median row is the median of each column. Those medians are not one repetition.

| Rep | T_U | parse | identity | diff | select | halo | write | M | b_d | b_r | s_d | s_r | φ | ε |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 17.429 | 2.923 | 2.470 | 3.952 | 0.349 | 0.055 | 0.123 | 9.872 | 0.182 | 0.318 | 1.711 | 4.739 | 0.107 | 0.500 |
| 1 | 17.277 | 2.920 | 2.429 | 3.929 | 0.342 | 0.057 | 0.182 | 9.860 | 0.152 | 0.383 | 1.651 | 4.669 | 0.105 | 0.456 |
| 2 | 17.213 | 2.889 | 2.391 | 3.922 | 0.346 | 0.056 | 0.121 | 9.725 | 0.161 | 0.335 | 1.715 | 4.680 | 0.105 | 0.492 |
| median | 17.277 | 2.920 | 2.429 | 3.929 | 0.346 | 0.056 | 0.123 | 9.860 | 0.161 | 0.335 | 1.711 | 4.680 | 0.105 | 0.492 |

Build and search stage buckets agree with the subprocess walls to within 0.1 ms on every repetition (the stored absolute residuals are 56–79 µs). DIAMOND’s own `Total time` on the three discovery searches is 1.704, 1.644, and 1.708 s, against subprocess walls 1.711, 1.651, and 1.715 s. Replay is 4.730, 4.658, and 4.671 s against 4.739, 4.669, and 4.680 s. The gaps from the historical medians 1.680 s and 4.698 s are left as observations. Nothing was rerun to chase them.

`T_U − total_s` on the three repetitions is about 0.225, 0.235, and 0.216 s. That gap is the status write after `total_s` is stamped, and it is inside ε.

## `diff_fast` (pass D, job 14320249, walls discarded as timings)

One `diff_fast` call per repetition. Times 0.313, 0.317, and 0.318 s, against diff-stage times 3.879, 3.891, and 3.887 s. Ratios 0.0807, 0.0814, and 0.0818. The median ratio is 0.0814. The other ~3.57 s of the diff stage is the second full hash, the two context builds, and the sigma calls. Those pieces were not timed separately.

## Counts (job 14320888, one update, walls discarded)

The counting update’s wall was 19.607 s on a04-05 and is not a pass T sample.

| Id | What was counted | Measured | Predicted | Residual |
|---|---|---:|---:|---:|
| C1 | `read_fasta_fast` calls | 3 | 3 | 0 |
| C2 | `contract.entry_hash` calls | 1,150,375 | n₀ + n₁ = 1,150,375 | 0 |
| C3 | items passed to `fast_update.hashes` (2 calls) | 1,150,375 | n₀ + n₁ | 0 |
| C4 | C2 + C3, a sum of the two counts | 2,300,750 | 2(n₀ + n₁) | 0 |
| C5 | `contexts_fast` calls | 2 | 2 | 0 |
| C6 | `diff_fast` calls | 1 | 1 | 0 |
| C7 | `nrec.sigma` calls | 1,131,018 | 2(n₁ − \|Δ\|) | 0 |
| C8 | `halo` calls | 3 | 3 | 0 |

C2 is an observed call count. The same update also recorded 1,150,375 inferred hash slots (`len(records)` on the two `hashes=True` checks). On this pair the observed call count and the inferred size are equal. C3 does not go through `entry_hash`; `fast_update.hashes` hashes inline. C4 is their sum, so its residual is not a third measurement. Agreement with the prediction is a finding for this input. It is not a proof for other releases.

Also observed: `check_records` 3, `selection` 1, `run_diamond` 4, removed 9,118.

## Memory (job 14320888)

Sampling of `/proc/<pid>/status` starts only after `realpath(/proc/<pid>/exe)` equals the production binary. The first kept sample is at confirmation, then every 10 ms. The reported VmHWM is the last sample. A peak between samples can be missed. A process that exits before the path matches contributes no child VmHWM.

The long control is `makedb --threads 1` on the first 50,000 records of E₁. It ran 0.849 s, the exe path matched, and 85 post-identity samples were taken. Last VmHWM and max VmRSS were both 38,592 kB. Parent VmRSS at spawn was 888,232 kB. The pre-registered rule was: identity matched, at least 10 post-identity samples, and child VmRSS max below half the parent VmRSS at spawn, with no 50 MB cutoff and no requirement that `wait4` be inflated. That rule passed.

A status read taken immediately after `Popen` on that control was VmHWM 12 kB and VmRSS 12 kB. It does not show the parent’s 888 MB, so this run did not catch a pre-exec image. The short control (`makedb` on 10 records, 0.0125 s, 3 samples, identity matched, last VmHWM 10,448 kB) is recorded and is not a gate.

`wait4` `ru_maxrss` was 1,741,456 kB on both controls and about 2,175,000 kB on the update children, in the same range as the Python process. Those values are diagnostics. They are not the child peaks.

Child VmHWM after the exe check, three sampler updates, medians of the last sample:

| Role | VmHWM samples (kB) | Median (kB) | Median max VmRSS (kB) | Post-identity samples |
|---|---|---:|---:|---|
| build_d | 70,060; 70,016; 70,244 | 70,060 | 70,060 | 23, 20, 21 |
| search_d | 67,012; 67,012; 67,012 | 67,012 | 67,004 | 167, 167, 169 |
| build_r | 98,752; 98,724; 98,440 | 98,724 | 98,724 | 41, 40, 38 |
| search_r | 137,856; 137,852; 137,668 | 137,852 | 137,724 | 471, 469, 467 |

Python `RUSAGE_SELF.ru_maxrss` at the end of the job was 2,175,592 kB. It is separate. Simultaneous parent-plus-child VmRSS samples (medians 1,791,524; 1,788,468; 1,831,652; 1,870,660 kB) are not a job peak, and the four role peaks are not added together. Sampler-run walls (18.474, 18.226, 18.347 s) are not pass T.

## Frontier (same counting update)

Maximal unchanged runs with p_{i+1} = p_i + 1, interior predicate s_i − 16 ≥ a and t_i + 32 ≤ b.

| Quantity | Value |
|---|---:|
| \|F̂\| | 16,865 |
| Runs | 8,657 |
| Retained | 565,509 |
| Interior | 548,644 |
| \|F̂\| / retained | 0.02982 |
| N_rec ⊆ F̂ | yes (16,855 ⊆ 16,865) |
| Δ and removed | 10,239 and 9,118, matching selection |

Inclusion holds, so the work-count factor is reportable. Ten retained frontier entries are outside N_rec. No counterexample was required.

Signature-work reduction factor = C7 / (2 \|F̂\|) = 1,131,018 / 33,730 = 33.531514971835165, the value stored by the job. That counts one old and one new signature per frontier entry. It is a work count. Sigma was not timed, so the factor is not a number of seconds.

## Budget arithmetic (from pass T, computed on CARC inside job 14320888)

Preserved inputs: T̃_F = 21.924 s, T* = 7.308 s, M′ = 1.5 s.

For each pass T repetition,

T_metadata only = T_U − M + M′,

T_floor = M′ + b_d + b_r + s_d + φ + ε,

s_r* = T* − T_floor.

The summary is the median of the three results. It is not the result of plugging column medians into the formulas. The earlier column-median metadata figure, 8.917 s, was the median repetition’s own metadata value and is repetition 1 below. Every line is arithmetic on measured walls plus the hypothetical 1.5 s. None of it is a prediction.

| Rep | T_U | T_metadata only | T_floor | s_r* | s_r / s_r* | T̃_F / metadata | T̃_F / floor | closure (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 17.429208 | 9.057654 | 4.318046 | 2.989954 | 1.585130 | 2.420494 | 5.077296 | 0.000141 |
| 1 | 17.276535 | 8.916969 | 4.247373 | 3.060627 | 1.525656 | 2.458683 | 5.161779 | 0.000132 |
| 2 | 17.213364 | 8.987892 | 4.307922 | 3.000078 | 1.559909 | 2.439282 | 5.089228 | 0.000122 |
| median of these | 17.276535 | 8.987892 | 4.307922 | 3.000078 | 1.559909 | 2.439282 | 5.089228 | |

The closure column is T_U − (M + b_d + b_r + s_d + s_r + φ + ε). It equals the build and search stage buckets minus the four subprocess walls, 0.12–0.14 ms. No stage is omitted. The residual is that bucket disagreement, already bounded above.

s_r* is positive on every repetition, so under M′ = 1.5 s the arithmetic still has room in replay search: the measured s_r would have to come down by a factor of about 1.53 to 1.59, median 1.560. The historical replay log median 4.698 s is context from job 14309142. The ratios above use each repetition’s own s_r.

Setting replay search to zero while leaving the measured M in place leaves 12.690, 12.607, and 12.534 s, all above T*. That second line is also arithmetic. Replay search is not a sufficient single lever while metadata stays at the measured ~9.86 s.

T̃_F / T_metadata only is about 2.44 at the median, which is short of 3. T̃_F / T_floor is about 5.09, so the floor with M′ = 1.5 s and replay search removed sits under T*.

## Measured next priority

The largest measured term is metadata: median M is 9.860 s inside median T_U of 17.277 s. Inside M, the median diff stage is 3.929 s and median `diff_fast` is 0.317 s, so deleting `diff_fast` does not remove that stage. Identity checks are 2.429 s at the median and are the 1,150,375 `entry_hash` calls. Parse is 2.920 s at the median. The time sits in repeated reading and hashing of the two releases. That is the first optimization to design.

Frontier invalidation is the second measured lever only as a work count: most retained entries are interior (\|F̂\| / retained = 0.0298), and the signature factor is 33.53 relative to two signatures on the frontier. The seconds those sigma calls occupy were not isolated from the rest of the diff stage.

Replay grouping is the third. Median s_r is 4.680 s, the second largest single wall. The arithmetic above says it has to reach about 3.000 s after metadata is already 1.5 s, and that it cannot carry the target on its own.

No index, frontier filter, or grouping was implemented in this job.
