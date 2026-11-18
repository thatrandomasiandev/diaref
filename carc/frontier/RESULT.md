# Frontier qualification

Qualification of record: job **14332666**, exit 0, `passed=true`. Snapshot `/scratch1/jjt_373/halo-carc/frontier-qualify` at **`91c464247dda567a133dac93f6efc7b27df2b5b3`**. Shared checkout left at `0543582`. Frontier selection stayed opt-in.

The raw qualification record is `carc/frontier/results/frontier-14332666.json`. The later source-pin record is `carc/frontier/results/frontier-pin-14345272.json`.

## Identity and order

| Item | Value |
|---|---|
| Implementation | `700d18b2a31fae5353c31195781c7a886f25150d` |
| Parent | `70824a807195d9a5362777cd111630c31f1daab8` |
| Registration commit | `91c464247dda567a133dac93f6efc7b27df2b5b3` |
| Registration preceded job 14332666 | yes |
| Qualification job | 14332666, `halo_frontier`, 2026-11-18 00:00:51–00:02:08, elapsed 00:01:17 |
| Node | `a02-09`, AMD EPYC 7513, shared |
| Source-pin job | 14345272, `halo_frontier_pin`, elapsed 00:00:01, after the qualification |
| Binary | `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` |
| \(\theta_{nr}\) | `contract.THETA_NR` (`THETA` plus `--no-ranking`) |
| Output | `/scratch1/jjt_373/halo-carc/exploratory/frontier-14332666` |

`select_sets` source pin, SHA-256 of `inspect.getsource` on the compute node: `c1baebbd8512cb8bd5c8b848afde8dc187848b5fcadf28439476620e5dad8e85`. Job 14332666 compared that digest to the registration and recorded `equal: true`. Job 14345272 imported `ri_format` from `/scratch1/jjt_373/halo-carc/frontier-qualify/halo/ri_format.py` under Python 3.11.9 and recorded the same digest. The file hashes it recorded match the registration.

The digest placed in `REGISTERED.json` was taken from the function text before a Slurm pin job existed. Job 14345272 is the scheduler record of the import. It did not precede registration or job 14332666, and it did not run tests or searches. No second qualification was submitted.

## Reviews

`carc/frontier/ALGO_REVIEW.md`: no blocking defect. The kill table was left as written. `carc/frontier/PROVENANCE.md`: `selection="full"` remains the default and `ri_format.select_sets` was not edited. The one integration mismatch, `sigma_calls` absent from a refused frontier status, was written into the protocol before registration. The pass checks apply to `PUBLISHED` statuses. `halo/ri_update.py` was not changed for that decision.

## Phase A

`halo/test_frontier.py` exited 0. The registered file has 26 methods, seed `20261117`, and 500 trials. The job records the exit code, not a separate method count.

On the built index, byte-identical to the qualified `I0.idx`:

- parsed identities and lengths matched the index
- `sigma` matched at all 574627 old positions, outside the update timer
- \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\) were equal as sets, and the removed lists were equal in order
- \(N_{\mathrm{rec}}\subseteq F\)
- length breaks 0, identity breaks 0
- the independent P0 predicate matched the frontier partition, including runs

| Quantity | Required | Observed |
|---|---:|---:|
| \(\|\Delta\|\) | 10239 | 10239 |
| \(\|R\|\) | 9118 | 9118 |
| \(\|N_{\mathrm{rec}}\|\) | 16855 | 16855 |
| retained | 565509 | 565509 |
| runs | 8657 | 8657 |
| \(\|F\|\) | 16865 | 16865 |
| interior | 548644 | 548644 |
| frontier `sigma` calls | 33730 | 33730 |
| full `sigma` calls | 1131018 | 1131018 |
| length breaks | 0 | 0 |
| identity breaks | 0 | 0 |

## Phase B

Order on the same inputs: frontier indexed update, then default full indexed update, then `halo.update`. All three returned `PUBLISHED`. Tripwire was 0. Every predicate was true. `load_completed` accepted both indexed markers.

`halo.update` exposes \(\Delta\) and \(N_{\mathrm{rec}}\) as counts, 10239 and 16855, and has no set fields. The indexed statuses carried the Phase A sets. Candidate lists were equal: 107092 pairs, SHA-256 `4433f482533f9c2a092262d47e35899fae09ebfa6caf61ffe5d26ef4b6ccc93a`.

`P_disc.faa`, `P_q.faa`, and `P_rep.faa` matched the qualified bytes on all three arms. All three m8 files had SHA-256 `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`. The two next indexes were byte-equal to each other and to `build_index` of the new release (`n=575748`, 36900867 bytes).

Both indexed updates reported `new_entry_hash=575748` and `query_entry_hash=0`. Frontier status reported `selection=frontier`, `sigma_calls=33730`, `frontier_entries=16865`, and both break counts 0. The full status had no `selection` key and `sigma_calls=1131018`.

## Selector cost

One run on a shared node. Label: `descriptive_single_run`. These walls are not a speedup and are not a paired comparison with P3.

| Component | Seconds |
|---|---:|
| Frontier construction | 0.41515394765883684 |
| Frontier signature comparisons | 0.05804052297025919 |
| Other frontier selector work | 0.011137145571410656 |
| Frontier selection stage | 0.4843316162005067 |
| Full selection stage | 1.812926216982305 |

The three frontier components sum to the frontier selection stage (`sum_minus_frontier_stage=0`). The signature-call counts are 33730 and 1131018. That ratio is not the ratio of the stage walls. Construction is most of the frontier selector time.

## Complete update

`T_complete` is the outer wall of `update()`, from `mkdir` through `status.json`. `total_s` stops before `status.json`.

| Arm | `T_complete` (s) | `total_s` (s) |
|---|---:|---:|
| Frontier indexed | 17.034682357683778 | 16.862763334065676 |
| Full indexed | 16.45691279321909 | 16.285725535824895 |
| `halo.update` | 17.75521577242762 | 17.53593805618584 |

On this run the frontier update’s complete wall was longer than the full indexed update’s. The run order was frontier, then full, then maintained.

## What stays open

O1 stays open. O8 stays supported by finite tests only; this protocol had no second DIAMOND seed. The undischarged global-dependency part of O6 stays open. W1 is development data. One shared-node run does not establish a universal selector or a \(3\times\) end-to-end improvement.

## Decision

Leave frontier mode opt-in. This qualification does not justify putting it on the maintained path: the published sets matched, and the one measured complete wall did not improve on the contemporaneous full indexed update.

The next measured bottleneck is the update outside selection. On this run the full indexed selection stage was 1.813 s inside a 16.457 s complete wall. P3’s replay search, about 4.61–4.64 s on another shared node, remains the largest previously measured stable stage. It was not remeasured here. Grouping, publication optimization, and another benchmark were not started.
