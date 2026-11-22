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

---

# Amendment review: maintained \(W \cup H_{\rho_E}(W)\) discovery (commit a78fc47)

Reviewer: independent. Date: 2026-11-21. Edited only this file. No commit, push, or sbatch. The section above reviews the earlier window-differs revision; this section supersedes its trailer.

## Checks

| Item | Result |
|---|---|
| Maintained code untouched | `git diff e596150 HEAD -- nrec halo engineering` is empty; `git status` shows only untracked `nrec/run.log` (a log). The amendment commit touches only `PREDICTION.md`, `PROTOCOL.md`, `driver.py`, `RDEL_DIAGNOSIS.md`. |
| W and halo not reimplemented | `maintained_W` (`driver.py:134-141`) is `nrec.selection(e0,e1,before_e,after_e)["delta"] \| ["n_rec"]`. `letter_halo` (`:126-130`) wraps `fast_update.halo`. `maintained_discovery_db` (`:144-148`) is `W \| halo(W)`. `w_and_discovery` (`:151-178`) calls only these. This matches `halo/update.py:87-95` (`sel = delta \| n_rec`, `sel \| F.halo(new, sel, B, A)`), with \(\rho_E\) in place of (16,32). The old mapped-site `deletion_neighborhood` is gone. |
| Subject ∈ W filter | `one_cell_rev` (`:544-551`) keeps only subjects whose name is in `w_names = {e1[i][0] for i in w_keep}`, the same filter as `halo/update.py:107-108`. Controls use their own `w_keep` (delta for `no_halo_plus`/`no_deletion`, empty for `no_modified`). |
| Equality refuse | `require_maintained_equality` (`:195-218`) loops over R_ins, R_mod, R_del, recomputes maintained W and discovery DB, and raises `Invalid` on any difference. It is called in `verify` (`:403`), `run_measurement` (`:614`), and `self_check` (`:778-780`, only when stock is present). |
| Gates | `verify` and `run_measurement` both run `refuse_shared`, `require_prediction`, `radii_from_context`, then equality, before any DIAMOND call. `run_measurement` also needs `outcome == edits_remain` in the verified JSON. |
| Predictions unchanged | The `PREDICTION.md` sentences required by `SENTENCES` (`d_full = 0`, `d_control >= 1`, UNEXERCISED, no rerun) are present. The `a78fc47` diff there is one line (2 changed lines): the registration framing. The \(R^{\mathrm{del}}\) \(T_E\) \(d=0\) line stands. |
| PROTOCOL | Amendment paragraph states W from `nrec.selection` (`nrec/nrec.py:90-100`), halo from `fast_update.halo` (`:75-84`), the subject-in-W filter, the unchanged predictions, and the self-check refusal. The mapped-site halo is named as unused. |
| RDEL_DIAGNOSIS | Line 80 states the bug was in the experiment driver only (`carc/s2b_flip/driver.py:702-708`) and that the maintained updater already uses E₁ window-differs. |
| Local self-check | `python3 -I carc/s2b_rev_nwindow/driver.py --self-check`: exit 0; `maintained_W_equality: skipped (stock absent)`; `self-check passed`. The skip is expected: the stock file is not on this machine. |
| CARC self-check | `ssh discovery`, python 3.11.9, in clone `clones/s2b-rev-nwindow-a78fc47` (HEAD a78fc47, clean): exit 0, `maintained_W_equality: ok on R_ins, R_mod, R_del`, `self-check passed`. |
| Submit | None by me. The existing `exploratory/s2b-rev-nwindow-14456769` is a completed verify run from 21:10, before the amendment commit at 21:39. It is pre-amendment and is not evidence for this amendment. |

## Non-blocking

- The equality check compares driver functions with maintained functions, but the driver's `main` path calls those same functions. The check therefore catches drift in how the driver composes W, halo, and DB (mode logic, empty-set handling). It does not independently validate the maintained selectors. That is acceptable: the claim is "uses maintained code", not "maintained code is right".
- The equality is checked for the `main` mode only. Control modes are subsets built from the same selectors.
- The rule was still chosen after seeing 14455793 fail. The \(R^{\mathrm{del}}\) \(d=0\) prediction is a repair check, not independent confirmation. Keep that framing in any writeup.
- The verify run 14456769 predates the amendment. Rerun `--verify` from a clone at or after a78fc47 before any main submit, and have the coordinator approve submit.
- The local self-check proves nothing about equality; cite the CARC run instead.

s2b_rev_nwindow_blocking_total: 0
