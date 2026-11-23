# A2 review: `carc/real_release/` (Swiss-Prot 2026_03 → 2026_04)

Reviewer: A2 (independent). Date: 2026-11-21. Edited only this file. No commit, push, or sbatch. Did not modify `PROTOCOL.md`, `PREDICTION.md`, `driver.py`, or `real_release.sbatch`.

## Blocking checks

| # | Check | Result |
|---:|---|---|
| 1 | **PREDICTION vs PROTOCOL cells** — full predicts `d = 0`, `ordered_equal`, `publication_equals_stock`, and byte-equal `s2b_rev_nwindow` cross-check; reuse_only predicts `d >= 1` on ≥1 workload and UNEXERCISED when both workloads `d = 0`; no_halo explicitly exploratory (no prediction); stock 2026_04 replicated twice with O8 stop; registered failure / executor≠driver stop rules; no speed claim; no S3 | **PASS** (`PREDICTION.md` lines 7–43 align with `PROTOCOL.md` cells L26–28, predictions L36–37, stop rules L60–66). Driver `SENTENCES` (`driver.py:37–43`) are a subset and all appear verbatim in `PREDICTION.md`. |
| 2 | **Driver: full cell** — cutinv discovery/replay/publish on maintained `W ∪ H_ρE(W)` with subjects filtered to `W` (`run_cutinv_full`, `:399–426`); `L(E_1)` pinned in replay (`:395–397`, `:415`); not calling cutinv stock/update CLI (library imports only `:381–386`) | **PASS** |
| 3 | **Driver: cross-check** — `nwindow.one_cell_rev(..., mode="main", blind_modified=False)` then byte-compare `published.m8` vs `full_nwindow/.../candidate.m8`; stop on mismatch (`:642–667`) | **PASS** |
| 4 | **Driver: reuse_only / no_halo** — reuse: old targets ∩ E1, no discovery (`:155–239`); no_halo: discovery DB = `W` only, subjects kept in `W` (`:242–367`); verdicts UNEXERCISED vs EXERCISED vs exploratory (`:694–707`, `:754–762`) | **PASS** |
| 5 | **Driver: stock** — `stock_search` uses `dbsize=None` (`:147`); 2026_03 once and 2026_04 twice (`:594–623`); O8 stop on replicate mismatch (`:621–622`) | **PASS** |
| 6 | **Driver: pair / guards** — E0/E1 paths, md5, n, L, churn pinned (`:24–35`); `refuse_shared()` (`:74–77`, `:531`); OUT must not exist (`:846–848`); workloads from `s2b.WORKLOADS` (`:556–558`) | **PASS** |
| 7 | **sbatch resources & discipline** — 2 CPUs, 8G, 8:00:00, `biyik_1165`, `main`, `epyc-7513`; `HALO_REAL_RELEASE` required and must not be shared checkout (`:18–44`); OUT `exploratory/real-release-${SLURM_JOB_ID}` with exists-guard (`:58–62`); log prefix `real-release-%j`; labels `s3=false`, `speed_claim=false`, development timing (`:51–56`) | **PASS** |
| 8 | **Frozen trees / S3 / timing labels** — driver only writes under user-supplied OUT; payload flags `s3: false`, `speed_claim: false`, `timing_label` / `stock_cpu_seconds.label` (`:565–566`, `:584`, `:717–718`, `:728`); no S3 calls in artifacts | **PASS** |
| 9 | **Self-check path** — `python3 -I carc/real_release/driver.py --self-check` documented in `PROTOCOL.md:58–59` and `driver.py:838–840`; checks prediction sentences, protocol needles, radii, toy `maintained_W`, cutinv import, optional on-disk pair (`:780–833`) | **PASS** (sane; see non-blocking for environments) |
| 10 | **Consistency with `s2b_rev_nwindow`** — same `maintained_W` recipe (`real_release:121–123` vs `nwindow:134–141`); discovery DB via `nwindow.maintained_discovery_db` (`:400`, `:540`); `one_cell_rev` mode `main` uses `W ∪ H(W)` and subject∈W filter (`nwindow:505–551`) matching cutinv filter (`real_release:421–426`) | **PASS** |

## Non-blocking notes

- **Local vs CARC self-check:** On this workstation, `--self-check` fails at cutinv import (`cutinv` not installed). Expected. CARC clone `real-release-20261121225131` already reported `pair_ok abs_W=12404 abs_W_union_H=19535` and pass; coordinator should treat CARC as authoritative for self-check and full run.
- **θ*_nr vs θ_nr:** Stock path uses `s2b.search(..., dbsize=None)` (`driver.py:141–151`), consistent with registered θ_nr without `--dbsize`. No independent cross-check that DIAMOND build flags match historical stock jobs; runtime O8 replicate check partially mitigates.
- **cutinv stock/update CLI:** `cutinv` package is not in this workspace tree; executor uses `discover_shards` / `replay_group` / `_publish` only. Do not wire `cutinv` CLI stock update (still tied to old N in some clones); current driver does not call it.
- **Cross-check body paths:** Compare is cutinv `published.m8` vs nwindow `candidate.m8` (`:647–660`). Equivalent only if `τ` and publish merge match `s2b.candidate_bytes`; cutinv fixes `tau=0` (`:456`). Disagreement is a registered stop, not a silent pass.
- **25 modified accessions:** Pair churn includes modifications (`CHURN`, `:35`). Full path relies on maintained `nrec` + cutinv target merge vs `one_cell_rev` `Partition(modifications_are_retained=False)`. Cross-check byte equality is the real gate; no extra `require_maintained_equality` loop as in `s2b_rev_nwindow` verify.
- **no_halo replay** still uses query/reference letter halos on replay groups (not discovery); matches exploratory “discovery on W only” registration.

## Artifacts read

- `carc/real_release/PROTOCOL.md`, `PREDICTION.md`, `driver.py`, `real_release.sbatch` (full)
- `carc/s2b_rev_nwindow/driver.py` (`maintained_discovery_db`, `one_cell_rev`) for W∪H consistency

real_release_blocking_total: 0