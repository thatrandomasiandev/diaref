# DiaRef — Exact and Incremental DIAMOND Searches Across Reference Releases

[![arXiv](https://img.shields.io/badge/arXiv-2612.12074-b31b1b.svg)](https://arxiv.org/abs/2612.12074)

Code, results, and paper for **DiaRef: Exact and Incremental DIAMOND Searches Across Reference Releases**.

Paper: [arXiv:2612.12074](https://arxiv.org/abs/2612.12074) · Project site: [sites.google.com/usc.edu/d-ref](https://sites.google.com/usc.edu/d-ref/home)

Laboratories keep DIAMOND search results against protein reference databases and must refresh them at every release. Updating the old results is cheaper than searching again, but the obvious shortcuts give silently different output: on a one-in-eight sample of UniRef50, keeping the old results changes 11,948,798 of 37,040,045 output lines, and using the new release's own database size changes 73,677,316. DiaRef is an incremental update whose output is identical, byte for byte and in order, to a full re-search, using the unmodified DIAMOND binary. It rests on three conditions the user accepts: a reference that keeps old records in place and appends new ones, a fixed database size for E-values, and an order-preserving insert of new hits.

Headline results (all from committed files under `nrec/results/` and `carc/bench/results/`):

- **2.19 to 2.28 times faster** than a full re-search on Swiss-Prot 2026_01→2026_03 (CPU time; measured on CARC exclusive allocation). Status: byte-identical output, τ = 0.
- On a one-in-eight UniRef50 sample the update uses **25% less CPU time**, with no wall-clock gain and higher peak memory, below the **1.5× target** pre-registered in advance.
- **Every repetition at both scales was byte-identical** to a full re-search.
- **Repaired neighbor-invalidation rule (N_rec):** 15/15 unit tests pass; N_rec correctly covers all 26 reference counterexamples and 2 exploratory cases where the raw-context rule missed internal changes.
- **Correctness: 10/10 benchmark pairs** passed all registered checks with τ = 0 and M = ∅.

## Layout

```
nrec/               # record-level neighbor invalidation (N_rec): the repaired rule
  nrec.py           # implementation (imports frozen fast_update.py)
  test_nrec.py      # construction checks (pure Python; no searches)
  run_arm.py        # ARM runner
  run_evaluation.py # registered evaluation driver
  results/          # committed measurements from the registered evaluation
  PROTOCOL.md       # registered protocol and rule definition
  RESULT.md         # evaluation outcomes
engineering/        # frozen earlier implementations
  fast_update.py    # frozen raw-context update (checksummed by nrec)
  equivalence.py    # exactness checks
  profile_4b.py     # profiling harness
  results/          # engineering measurements
carc/               # cluster experiments (CARC Slurm jobs)
  bench/            # benchmark: N_rec + --no-ranking vs θ_nr stock
  batch/            # batch-axis correctness exploration
  nr/               # θ_nr qualification
  ri/               # ranking-interactions qualification
  perf/             # performance measurements and profiling
  jobs/             # Slurm job scripts (.sbatch)
halo/               # earlier halo-based implementation (kept for reference)
paper/              # the paper (main.tex, refs.bib, sections/)
  sections/         # LaTeX sections (abstract, introduction, model, etc.)
pilots/             # pilot experiments (pilot1_halo, pilot4_cross_release, etc.)
diagnostics/        # diagnostic workloads and raw-vs-internal analysis
validation/         # validation queries and results
benchmark/          # laptop benchmark results
research/           # research logs and frontier experiments
inventory/          # release metadata and checksums
```

## Quick start

Requires Python 3.10+ (3.11+ for some cluster runners). DIAMOND v2.2.5 is needed for the experiments.

```bash
# Unit tests (N_rec construction checks; pure Python, no searches)
python3 -I nrec/test_nrec.py
# → 15/15 pass

# Run a simple update (requires DIAMOND on PATH)
# See nrec/PROTOCOL.md and carc/bench/PROTOCOL.md for full workload setup
```

Benchmark protocol and results: [`carc/bench/PROTOCOL.md`](carc/bench/PROTOCOL.md) and [`carc/bench/RESULT.md`](carc/bench/RESULT.md).

N_rec evaluation protocol and results: [`nrec/PROTOCOL.md`](nrec/PROTOCOL.md) and [`nrec/RESULT.md`](nrec/RESULT.md).

## Paper

| Build | Command / path |
|---|---|
| Anonymous build | `cd paper && latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex` |
| Clean | `cd paper && latexmk -C` |

The paper is structured across `paper/sections/` (abstract, introduction, background, model, design, implementation, evaluation, discussion, related, conclusion). Every number in the paper cites its source file.

## Citation

If you use DiaRef, please cite:

```bibtex
@misc{terranova2026diaref,
  title={DiaRef: Exact and Incremental DIAMOND Searches Across Reference Releases},
  author={Terranova, Joshua and Zhang, Jiapeng},
  year={2026},
  eprint={2612.12074},
  archivePrefix={arXiv},
  primaryClass={q-bio.GN},
  url={https://arxiv.org/abs/2612.12074}
}
```

## Authors

- Joshua Terranova, Thomas Lord Department of Computer Science, University of Southern California
- Jiapeng Zhang, Thomas Lord Department of Computer Science, University of Southern California
