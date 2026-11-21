# R1 review of carc/s2b_rev

## Verification path

Opened `PREDICTION.md`, `PROTOCOL.md`, `driver.py`, and `s2b_rev.sbatch`. Job 14395472 is recorded as UNEXERCISED because \(A_q\) was empty by construction.

Three releases: \(R^{\mathrm{ins}}\) from `E1_del.faa`, \(R^{\mathrm{mod}}\) from `E1_mod.faa`, \(R^{\mathrm{del}}\) with `random.Random(20261128)` insert between indices 526586 and 526587. \(E_1\) is stock. Halo at Radii integers via `fast_update.halo`. Control modes: `no_halo_plus`, `no_modified`, `no_deletion`.

Verification keeps a release only when VHUA is absent from Out(TE, E0) and present in Out(TE, E1). Budget capped at 12 blastp. `registered=false`, main cells not run. Measurement needs `--verified` pointing at `edits_remain`.

`python3 -I carc/s2b_rev/driver.py --self-check` exited 0. Shared checkout refused. Predictions require \(d_{\mathrm{full}}=0\) and \(d_{\mathrm{control}}\ge 1\).

This clearance is for verification only. Registration of the main cells needs a separate review after survivors are known.

s2b_rev_blocking_total: 1
s2b_rev_blocking_total: 0

## R1 independent path-parent pilot review

Reviewed the uncommitted `carc/s2b_rev/driver.py` diff from HEAD `ed30bfd` to the working tree for the path-parent regression gate. The patch creates the `blastp` output parent in `Engine.blastp` and routes every former `flip.search` call through the local `search` wrapper, which creates the output parent before calling DIAMOND. I did not find a fourth distinct missing-parent bug left unfixed; creating `work/` is present and counted as required setup, not a separate defect.

`PREDICTION.md` still states `d_full = 0` and `d_control >= 1`. I saw no change to the kept release definitions or to the search budget. The self-check now exercises `db/`, `m8/`, `logs/`, `tmp/`, and `work/` inside a temporary directory.

Required command from the repo root:

`python3 -I carc/s2b_rev/driver.py --self-check`

Result: exited 0 and printed `s2b-rev: self-check passed`.

s2b_rev_path_blocking_total: 0
