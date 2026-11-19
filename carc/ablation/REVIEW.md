# A4 review — S0 ablation

Read `carc/ablation/PROTOCOL.md`, `qualify.py`, and `ablation.sbatch`, the three `F.halo` calls in `halo/update.py`, and `THETA_NR` plus `check_preconditions` in `halo/contract.py`. The driver was not executed.

## Protected files

The pins in the protocol and in `FROZEN` are the bytes now on disk:

| File | SHA-256 |
|---|---|
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |

`require_frozen` records those digests before the first search and again after every arm. A mismatch at the start is `FROZEN_HASH_MISMATCH`. A later mismatch is `PROTECTED_FILE_CHANGED`. The ablation writes under the exploratory directory: `result.json`, copied m8 bodies, and a TE cache fill when a TE file is already present. The `F.halo` rebinding is an in-memory assignment on the loaded module, restored in `finally` before the arm returns.

## Rebinding and arms

`halo/update.py` calls `F.halo` three times, in order: `F.halo(new, sel, 16, 32)` for discovery, `F.halo(qrecs, keep_q, 16, 32)` for the query, and `F.halo(new, U, 16, 32)` for replay. Discovery and replay both receive the local `new`. `HaloCalls` accepts a call only when the caller is `halo.update.update` and the radii are 16 and 32. Call 1 must be that `new` and `sel`. Call 2 must be `qrecs` and `keep_q`. Call 3 must be the same `new` object as call 1, and `U`. The call index and the keep object separate discovery from replay. A fourth call, a wrong caller, or a wrong object raises `REBINDING_FAILURE` inside the call. A returned arm whose call count is not three raises `REBINDING_FAILURE` before the arm is interpreted.

`ARM_OFF` matches the protocol table. U leaves every call on. U-E returns the empty set from call 3. U-Q returns it from call 2. U-EQ returns it from calls 2 and 3. U-D returns it from call 1. The recorded ablated set has to equal that arm, and an ablated call must be the call that did not invoke the original halo.

`check_preconditions` stays in the frozen update. The ablation rebinds only `F.halo`. Every `stock` and `update` call passes `theta=contract.THETA_NR`. The driver also requires `THETA_NR` to be `THETA` plus `--no-ranking`, with that flag absent from `THETA`.

## Full-halo stop and the determinism control

F1 and F2 are two `stock` calls of the new release with `theta=contract.THETA_NR`. Arms start only after those two bodies are byte-identical. A difference marks the workload `INVALID`, leaves its arms uninterpreted, and still allows a later workload to start. There is no flag that interprets an arm without both stock calls.

For arm U the driver raises `CORRECTNESS_FAILURE` unless `status` is `PUBLISHED`, the tripwire is the integer 0 (or the `tripwire N` text in `reasons` when the field is absent), and `update_output.m8` is byte-identical to F1. That stop is inside the U iteration, so later arms and later workloads do not start. A zero row distance on W1 is recorded as "not exercised naturally" and does not raise. `LOAD_BEARING` is computed for U-E on TE and U-Q on TQ. W1 is development data beside those predicates.

## Workloads

W1 is `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`. The driver requires its md5 to start with `73885735` and reads the existing cache at `exploratory/ri-14322894/w1/stock/S0.m8`. It does not rebuild that cache.

TQ is that same path. The result records `same_file_as: W1` and `independent_draw: false`, and the run uses the W1 cache and the W1 meta. TQ is a second label of that file, with its own F1, F2, and U-Q.

TE is taken from an existing file. A candidate is an `e1_q.faa`, or a `q300.faa` or a recorded `.faa` or `.gz` path whose md5 starts with `a703200e`. A file whose sha256 is W1's is removed before the choice. `choose_te` binds one prefix match, or, when no prefix matches, one `e1_q.faa`. Two accepted hashes are `AMBIGUOUS`. No accepted file is `INPUT_ABSENT`. That state does not download, draw, or run a TE search. KILL returns `evaluable: false` with reason `TE INPUT_ABSENT` before any U-EQ distance is read. A missing body stays not evaluable, so it is not stored as `d = 0`.

## Job

`ablation.sbatch` requests account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, and 16G. The output path is `/scratch1/jjt_373/halo-carc/exploratory/ablation-$SLURM_JOB_ID`. The script and the driver both refuse `/scratch1/jjt_373/halo-carc/checkout`, including the `HALO_CHECKOUT` value `env.sh` assigns before the script overrides it. Missing, unreadable, or non-object `carc/ablation/REGISTERED.json` exits 2 before `result.json` exists. The protocol and the result set `timing_claim` false. Walls inside `status.json` are the update's own record.

O1 stays open. O8 stays open: two matching stock runs are this job's control. The undischarged global-dependency part of O6 stays open.

Blocking findings: 0

## Coordinator

Accepted. Registration is not blocked by this directory. TE binds one existing file whose md5 starts with `a703200e`, or one existing `e1_q.faa` when no such hash is present. Two distinct files are `AMBIGUOUS` and do not run. No file is `INPUT_ABSENT`. The driver does not draw a query set. `q300.faa` is not selected by name alone.

Registration is not blocked by this directory.
