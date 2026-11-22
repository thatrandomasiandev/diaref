# D3 review: `carc/s2b_rev_nwindow/` (window-differs \(N(\Delta^-)\))

Reviewer: D3. Date: 2026-11-21. No file in the 14455793 tree, `RDEL_DIAGNOSIS.md`, `MODEL.md`, the driver, `PREDICTION.md`, or `PROTOCOL.md` was edited. No commit, push, or sbatch.

## Checks

| Item | Result |
|---|---|
| Self-check: `python3 -I carc/s2b_rev_nwindow/driver.py --self-check` | Exit 0, prints `s2b-rev-nwindow: self-check passed`. |
| Diff vs `carc/s2b_rev/driver.py` | Only label/docstrings, new `deletion_neighborhood` (`driver.py:132-161`), the `discovery_set` call site (`:169`), extra self-check asserts (`:731-743`), and messages. The shared `carc/s2b_flip` and `carc/s2b_rev` files are tracked and unmodified. |
| `deletion_neighborhood` vs PROTOCOL L7 | Matches: retained accessions whose `contexts_fast(·,before_e,after_e)` differs between E0 and E1. On the frozen R_del release it returns `[526586 VHUA_METJA, 526587 VHUA_METVO]`, equal to an independent all-E1 window scan (clone `s2b-rev-441df3db…`, python 3.11.9). |
| \(d=0\) for the 14455793 R^del TE cell under the new rule | **Present**: `PREDICTION.md:17`. Support: with the new discovery DB `[METJA, VHUA]` the θ_nr DIAMOND search at `--dbsize 209017843` on the frozen `disc_q.faa` returns the missing line byte-for-byte; `[VHTJ, VHUA]` (old rule) returns none. |
| Reuse of the 14455793 tree | None. Only `s2b-flip-14395472/E1_*.faa` and stock inputs are read (`driver.py:38-39`). Output is `exploratory/s2b-rev-nwindow-${SLURM_JOB_ID}` with an exists-guard (`s2b_rev_nwindow.sbatch:58-62`). The string 14455793 appears only in docstring/echo (`driver.py:2-7`, sbatch `:56`). |
| Submit | None. The sbatch carries the "do not submit" notice and requires `HALO_S2B_REV` (and `HALO_S2B_REV_VERIFIED` for the main run). |
| PREDICTION/PROTOCOL consistency | Required sentences present (`require_prediction`); resources in `PROTOCOL.md:17` match the sbatch header (`:5-15`). |

## Non-blocking

- `driver.py:731-733` comment says the old halo "picks up a far neighbor"; the assert at `:743` only tests that the mapped seed is excluded from the old set. Comment wording only.
- Self-check does not assert that unchanged records are excluded from the window set. The independent scan above covers the frozen case.
- The rule was chosen after seeing the failure. `PREDICTION.md:17` is therefore a repair check, not independent confirmation; the window-differs set on R^del is two records, so the other R^del/R^ins/R^mod cells mostly test non-regression. Keep that framing in any writeup.
- `HALO_S2B_REV` must point to a fresh clone that contains `carc/s2b_rev_nwindow/` and a passing REVIEW gate; clone `s2b-rev-441df3db…` predates this directory.
- The driver does not itself reject an OUT path equal to the 14455793 tree; the sbatch job-id naming plus exists-guard does.

s2b_rev_nwindow_blocking_total: 0
