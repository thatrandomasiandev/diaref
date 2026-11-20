# Reversed S2b protocol

Exploratory measurement on development data. Not O1, not S3, not a speed claim. O1, O8, and the global-dependency part of O6 stay open.

## Releases

\(E_1\) is Swiss-Prot 2026_03 stock in every release. \(Q_0 = Q_1\). Workloads are TE and W1. Halo calls `engineering.fast_update.halo` at the Radii-sentence integers \(\rho_Q = (16, 31)\) and \(\rho_E = (48, 36)\).

| Release | \(E_0\) | Edit \(E_0\to E_1\) | Control |
|---|---|---|---|
| \(R^{\mathrm{ins}}\) | `E1_del.faa` from job 14395472 | insertion of the VHUA neighbor (restore stock) | without \(H_{\rho_E}(\Delta^+)\) |
| \(R^{\mathrm{mod}}\) | `E1_mod.faa` from job 14395472 | modification restoring the neighbor sequence | without the modified-record rule |
| \(R^{\mathrm{del}}\) | stock with one 100-residue record inserted between VHUA's preceding neighbor and \(e\) | deletion of that record | without \(N_{E_1}(\Delta^-)\) |

The insert body for \(R^{\mathrm{del}}\) is `random.Random(20261128)`, length 100, alphabet `ARNDCQEGHILKMFPSTWYV`, accession `S2BREV_DEL`. Paths:

- `/scratch1/jjt_373/halo-carc/exploratory/s2b-flip-14395472/E1_del.faa`
- `/scratch1/jjt_373/halo-carc/exploratory/s2b-flip-14395472/E1_mod.faa`
- stock `/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz`

VHUA: TE query `WP_000107384.1`, subject `sp|Q00407|VHUA_METVO`, stock index 526587, preceding neighbor index 526586.

## Verification

`--verify` (env `HALO_S2B_REV_VERIFY=1`): for each release, two replicates of Out(Q0, E0) and Out(Q1, E1) on the TE query file alone is not used; the search is the TE workload query file against each database, and the VHUA pair line is read. VHUA \(\in A_q\) means the subject is absent from the E0 output for that query and present in the E1 output. Budget at most \(3\times 2 = 6\) blastp with replicates counting as two each toward a hard cap of 12 process starts if both reps are separate — the driver uses two replicates per search and stops before the 13th blastp. Drop any release that fails. `registered=false`, `run_main=false`.

## Measurement

Without `--verify`, after R1 blocking 0: for each surviving release, full rule and control on TE and W1. Stock blastp omits `--dbsize`. Discovery and replay pass `--dbsize` equal to counted \(L(E_1)\). `create_tmpdir` before every DIAMOND subprocess. Shared checkout refused.

Control modes:

- \(R^{\mathrm{ins}}\): discovery = \(\Delta^+\) only (omit \(H_{\rho_E}(\Delta^+)\) and \(N(\Delta^-)\)).
- \(R^{\mathrm{mod}}\): `modifications_are_retained=True` (omit the modified-record rule).
- \(R^{\mathrm{del}}\): discovery omits \(N_{E_1}(\Delta^-)\).

## Resources

Account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, 32G, 8h, non-exclusive. Output `/scratch1/jjt_373/halo-carc/exploratory/s2b-rev-${SLURM_JOB_ID}/`.

## Self-check

`python3 -I carc/s2b_rev/driver.py --self-check` exits 0. It does not run DIAMOND.
