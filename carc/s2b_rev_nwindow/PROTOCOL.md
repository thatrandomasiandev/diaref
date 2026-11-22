# Reversed S2b protocol (maintained \(W \cup H_{\rho_E}(W)\))

Exploratory measurement on development data. Not O1, not S3, not a speed claim. O1, O8, and the global-dependency part of O6 stay open. New driver path after registered failure 14455793. Does not write into the 14455793 tree.

## Rule change

**Amendment (2026-11-21).** Discovery searches \(W \cup H_{\rho_E}(W)\) in \(E_1\) coordinates and keeps only rows whose subject is in \(W\). \(W\) is `nrec.selection(...)["delta"] | ["n_rec"]` at \(\rho_E=(48,36)\) (`nrec/nrec.py:90–100`, same join as `halo/update.py:87–95`); \(H_{\rho_E}\) is `fast_update.halo` (`engineering/fast_update.py:75–84`). Predictions are unchanged. The mapped-site letter-halo in `carc/s2b_flip/driver.py:702–708` is not used. Self-check refuses if driver \(W\) or the discovery DB differs from the maintained sets on \(R^{\mathrm{ins}}\), \(R^{\mathrm{mod}}\), and \(R^{\mathrm{del}}\).

## Releases

Same three reversed releases as `carc/s2b_rev/PROTOCOL.md`: \(R^{\mathrm{ins}}\), \(R^{\mathrm{mod}}\), \(R^{\mathrm{del}}\). \(E_1\) is Swiss-Prot 2026_03 stock. \(Q_0=Q_1\). Workloads TE and W1.

Control modes: `no_halo_plus` (delta only), `no_modified` (omit modified-record rule), `no_deletion` (omit \(n_{\mathrm{rec}}\); delta cup its letter halo).

## Resources

Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, 32G, 8h, non-exclusive. Output `/scratch1/jjt_373/halo-carc/exploratory/s2b-rev-nwindow-${SLURM_JOB_ID}/`.

## Self-check

`python3 -I carc/s2b_rev_nwindow/driver.py --self-check` exits 0. It does not run DIAMOND. It requires maintained equality on the three releases.

## Submit gate

Do not submit main cells until the coordinator approves after verify. Job 14455793 stays frozen.
