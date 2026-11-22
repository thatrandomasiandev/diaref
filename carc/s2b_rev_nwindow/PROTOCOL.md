# Reversed S2b protocol (window-differs \(N(\Delta^-)\))

Exploratory measurement on development data. Not O1, not S3, not a speed claim. O1, O8, and the global-dependency part of O6 stay open. New driver path after registered failure 14455793. Does not write into the 14455793 tree.

## Rule change

\(N(\Delta^-):=\) the set of \(E_1\) indices of retained records whose \(\rho_E=(48,36)\) letter window (`fast_update.contexts_fast`) differs from the window of the same accession on \(E_0\). Implemented in `carc/s2b_rev_nwindow/driver.py` `deletion_neighborhood`. The mapped-site letter-halo in `carc/s2b_flip/driver.py:702–708` is not used here.

## Releases

Same three reversed releases as `carc/s2b_rev/PROTOCOL.md`: \(R^{\mathrm{ins}}\), \(R^{\mathrm{mod}}\), \(R^{\mathrm{del}}\). \(E_1\) is Swiss-Prot 2026_03 stock. \(Q_0=Q_1\). Workloads TE and W1. Halo at Radii-sentence integers for query/reference replay halos and for \(H_{\rho_E}(\Delta^+)\).

Control modes unchanged: `no_halo_plus`, `no_modified`, `no_deletion` (omits window-differs \(N(\Delta^-)\)).

## Resources

Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, 32G, 8h, non-exclusive. Output `/scratch1/jjt_373/halo-carc/exploratory/s2b-rev-nwindow-${SLURM_JOB_ID}/`.

## Self-check

`python3 -I carc/s2b_rev_nwindow/driver.py --self-check` exits 0. It does not run DIAMOND.

## Submit gate

Do not submit until the coordinator has approval after independent review. Job 14455793 stays frozen.
