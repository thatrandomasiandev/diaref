# A4 review — S0 ablation

Working tree against `6bda3a3`. The driver was not executed. Digests are `shasum -a 256`.

| File | SHA-256 |
|---|---|
| `carc/ablation/PROTOCOL.md` | `6f97693ad2334973d097e5ab6a91657cf0b7ff043a42255a69f84a83d5da19b6` |
| `carc/ablation/qualify.py` | `5812e41a8801fbe596870aff7954763dda9ac7470024da92dd35a7c3dbdbf9fa` |
| `carc/ablation/ablation.sbatch` | `e40699e6f73c4a292266f31c8b348c042b3d63b95da3f525311b42431b907c72` |
| `carc/ablation/REGISTERED.json` | `9695035c407f95e8d804b3ae645752d08a7dbc7243a1c8e047de013721ec4132` |
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |

`contract.py` was read for `THETA_NR`. `update.py` was read for `B, A = 16, 32` and the three `F.halo` calls. `nrec.py` and `fast_update.py` were hashed and the source was not re-read. `REGISTERED.json` records the same three digests for `PROTOCOL.md`, `qualify.py`, and `ablation.sbatch`.

## Verdict

`require_frozen` records the four pinned digests before the first search and again after every arm. A mismatch at the start is `FROZEN_HASH_MISMATCH`. A later mismatch is `PROTECTED_FILE_CHANGED`. The ablation writes under the exploratory directory. The `F.halo` rebinding is an in-memory assignment on the loaded module, restored in `finally` before the arm returns.

`halo/update.py` calls `F.halo` three times, in order: `F.halo(new, sel, B, A)`, `F.halo(qrecs, keep_q, B, A)`, and `F.halo(new, U, B, A)`, with `B, A = 16, 32`. `HaloCalls` accepts a call only when the caller is `halo.update.update` and the radii are 16 and 32. Call 1 must be `new` and `sel`. Call 2 must be `qrecs` and `keep_q`. Call 3 must be the same `new` object as call 1, and `U`. A fourth call, a wrong caller, or a wrong object raises `REBINDING_FAILURE` inside the call. A returned arm whose call count is not three raises `REBINDING_FAILURE` before the arm is interpreted.

`ARM_OFF` matches the protocol table. U leaves every call on. U-E returns the empty set from call 3. U-Q returns it from call 2. U-EQ returns it from calls 2 and 3. U-D returns it from call 1. The recorded ablated set has to equal that arm.

`check_preconditions` stays in the frozen update. The ablation rebinds only `F.halo`. Every `stock` and `update` call passes `theta=contract.THETA_NR`. The driver requires `THETA_NR` to be `THETA` plus `--no-ranking`, with that flag absent from `THETA`.

F1 and F2 are two `stock` calls of the new release with `theta=contract.THETA_NR`. Arms start only after those two bodies are byte-identical. A difference marks the workload `INVALID`, leaves its arms uninterpreted, and still allows a later workload to start.

For arm U the driver raises `CORRECTNESS_FAILURE` unless `status` is `PUBLISHED`, the tripwire is the integer 0 (or the `tripwire N` text in `reasons` when the field is absent), and `update_output.m8` is byte-identical to F1. That stop is inside the U iteration. A zero row distance on W1 is recorded as "not exercised naturally" and does not raise.

`ablation.sbatch` requests account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, and 16G. The output path is `/scratch1/jjt_373/halo-carc/exploratory/ablation-$SLURM_JOB_ID`. The script and the driver both refuse `/scratch1/jjt_373/halo-carc/checkout`. Missing, unreadable, or non-object `carc/ablation/REGISTERED.json` exits 2 before `result.json` exists. The protocol and the result set `timing_claim` false.

## Pin

The earlier acceptance of a directory walk is withdrawn.

TE is `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot1_halo/work/q300.faa`. The required md5 is `a703200e3967517b57f8f7469bb1bd8c`, the 32 hex digits recorded in `pilots/pilot1_halo/results/pilot1.json`. TQ is `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`, md5 `73885735a402007a416ddcc7ef8b694a`. No SHA-256 of either file is registered. `bind_targeted` runs for both paths before `prepare_w1_cache` and before any `stock`. A path that is not a file, a read that raises `OSError`, or any other md5 raises `INVALID_INPUT`, writes `result.json`, and does not call `stock`.

Each accepted path is read twice, once for md5 and once for SHA-256. Both digests are stored, and `save` writes them, before the first `stock`. v1 `e1_q.faa` md5 `3e5efa5cbd22b83c5533d5c0bec6f9e9` is absent from the driver. TE has one path constant. TQ has one path constant, the same object as W1. `qualify.py` has no `os.walk` and no md5 prefix test.

`axis_outcome` and `kill_outcome` still name `INPUT_ABSENT` and `AMBIGUOUS`. Nothing assigns those states. Both workloads are marked `PINNED`. Those branches do not select a file and do not start a search.

`REGISTERED.json` still describes W1 as `q1000.faa md5 prefix 73885735`. `qualify.py` does not read that sentence. The TQ check compares all 32 hex digits.

O1 stays open. O8 stays open: two matching stock runs are this job's control. The undischarged global-dependency part of O6 stays open.

Registration is not blocked by this directory.

Blocking findings: 0
