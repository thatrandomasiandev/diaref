# EXPLORATORY_PROFILE specification (corrected)

Label every artifact `EXPLORATORY_PROFILE`. This file supersedes the counting, memory, frontier-factor, and budget rules used for job 14320249. It does not authorize an optimization, a speedup claim, or a claim of general correctness.

The original procedure is `research/prompts/P0_PROFILE.md` when that file is present, and otherwise the P0 prompt in the session that produced job 14320249. Where they disagree with this file, this file wins.

## What job 14320249 already measured

Kept, not rerun:

- Pass T (three timing repetitions, `run_diamond` timer only) and pass D (three runs wrapping only `diff_fast`) in `carc/perf/results/p0.json`, job 14320249, node `b05-17`.
- Publication, output SHA-256, and the selection sizes on those runs.
- The geometric frontier from that job is retained as a prior observation. The correction job recomputes it beside the new signature count.

Not kept as observed counts:

- C2 and the C2 half of C4. The driver added `len(records)` inside a wrapper of `update.check_records`. That is an inference from input size. `check_records` calls `contract.entry_hash` through `contract`’s globals (`halo/contract.py`).

Not kept as measured child memory:

- Role VmHWM from 14320249. The control required VmHWM under 50 MB and an inflated `wait4` value. The correction drops both requirements. Those readings stay in `p0.json` as exploratory samples after `comm == "diamond"`.

Job 14320178 failed before any repetition because `passT/0` had no parent directory. It has no timings. Its directory stays.

## Correction job

One non-exclusive Slurm job: `--constraint=epyc-7513`, `--cpus-per-task=8`, `--mem=16G`, `--time=00:45:00`, account `biyik_1165`, partition `main`. Passes run sequentially. Fresh directory `exploratory/p0corr-<jobid>/`. Do not write into `exploratory/p0-14320249/` or `experiments/`.

Protected files, hashed before and after against `carc/bench/PROTOCOL.md`: `halo/contract.py`, `halo/update.py`, `nrec/nrec.py`, `engineering/fast_update.py`. No edits under `carc/bench/`, `carc/nr/`, `carc/batch/`, `carc/osuite/`. Production binary `598df3d1…`. Configuration `THETA_NR` unchanged.

Inputs: Swiss-Prot 2026_01 (`5245b194…`) and 2026_03 (`bc9d3985…`), W1 `q1000.faa` (`73885735…`). Required sizes: |Δ| = 10,239, |R| = 9,118, |N_raw| = 6,046, |N_rec| = 16,855, |Δ⁺| = 27,094. Every update output equals `experiments/bench-14309142/W1_dev/pair_0/F/out.m8` by SHA-256, with τ = 0 and status PUBLISHED.

### Counting (one update; walls discarded)

Rebind the names looked up at call time. C2 is the number of calls to `contract.entry_hash`. Before the update, require `update.check_records.__globals__["entry_hash"]` to be that function, and after the patch to be the wrapper. A zero `entry_hash` count is a harness failure. A nonzero difference from n₀ + n₁ is a finding.

Also record, separately, the inferred slot count `len(records)` on `hashes=True` checks, so observed calls and inferred sizes can be compared.

C1, C3, C5–C8 use the same call-site rebinding as job 14320249 (`fast_update.read_fasta_fast`, `hashes`, `contexts_fast`, `diff_fast`, `halo`, `nrec.sigma`). C4 = observed `entry_hash` calls + observed `hashes` items. C3’s hash is inline in `fast_update.hashes` and does not go through `entry_hash`.

### Memory

Confirm `/proc/<pid>/exe` realpath equals the production binary before any `/proc/<pid>/status` sample is kept. `comm == "diamond"` is not sufficient. If the process exits before that match, the call’s VmHWM and VmRSS are unmeasured.

After confirmation, sample VmRSS and VmHWM immediately and then every 10 ms. Report the last VmHWM and the maximum sampled VmRSS. A peak between samples can be missed.

Controls, with no 50 MB cutoff and no requirement that `wait4` be inflated:

- Short: `makedb --threads 1` on 10 records. Record samples and wall time. It does not decide validation.
- Long: `makedb --threads 1` on the first 50,000 records of E₁. The method is validated only if identity matched, at least 10 post-identity samples were taken, and the child’s maximum post-identity VmRSS is below half the parent’s VmRSS at spawn.

If that fails, child memory is unmeasured. Timing and count results still stand. Python `RUSAGE_SELF.ru_maxrss` is reported alone. Role peaks are not summed into a job peak.

Three further updates carry the sampler. Their walls are not pass T.

### Frontier and budget

Recompute maximal runs with p_{i+1} = p_i + 1 and the 16/32 interior predicate. Report |F̂|, the run count, and whether N_rec ⊆ F̂. On failure, keep one counterexample and do not draw an optimization conclusion from the factor.

Signature-work reduction factor = C7 / (2 |F̂|). It counts old and new signatures on the frontier. It is not a runtime.

Budget arithmetic uses each pass-T repetition from job 14320249, then the median of those per-repetition results. T̃_F = 21.924 s, T* = 7.308 s, M′ = 1.5 s.

- T_metadata_only = T_U − M + M′
- s_r* = T* − (M′ + b_d + b_r + s_d + φ + ε)
- T_floor = M′ + b_d + b_r + s_d + φ + ε

M is parse + identity + diff + select + halo + write. φ is the filter stage. ε = T_U − Σ stages. If s_r* ≤ 0, replay search alone cannot reach T* under that budget. Otherwise report that repetition’s s_r / s_r*. Do not insert a sum of column medians in place of the median of the totals. Label the arithmetic as arithmetic.
