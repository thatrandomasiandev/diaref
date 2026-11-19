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

## Registration integrity at 609d0bf

Checked only the tree at `609d0bf`. Both registration files were read from that commit. Repeated keys were counted by walking every object in the file text, including nested objects. A second count used `object_pairs_hook` on the raw pairs, before a dict could keep the last value. The two counts agree.

| File | Duplicate keys |
|---|---|
| `carc/ablation/REGISTERED.json` | 0 |
| `carc/distance/REGISTERED.json` | 0 |

Each path below is a key of that file's `sha256` object. The blob digest is `git show 609d0bf:f | shasum -a 256`.

| Path | Registered | Blob at `609d0bf` | Result |
|---|---|---|---|
| `carc/ablation/PROTOCOL.md` | `6f97693ad2334973d097e5ab6a91657cf0b7ff043a42255a69f84a83d5da19b6` | `6f97693ad2334973d097e5ab6a91657cf0b7ff043a42255a69f84a83d5da19b6` | pass |
| `carc/ablation/qualify.py` | `5812e41a8801fbe596870aff7954763dda9ac7470024da92dd35a7c3dbdbf9fa` | `5812e41a8801fbe596870aff7954763dda9ac7470024da92dd35a7c3dbdbf9fa` | pass |
| `carc/ablation/ablation.sbatch` | `e40699e6f73c4a292266f31c8b348c042b3d63b95da3f525311b42431b907c72` | `e40699e6f73c4a292266f31c8b348c042b3d63b95da3f525311b42431b907c72` | pass |
| `carc/distance/PROTOCOL.md` | `96fa2a1a387f6a4aebea719aae14a877fede882009550a5acaa9df71c9620089` | `96fa2a1a387f6a4aebea719aae14a877fede882009550a5acaa9df71c9620089` | pass |
| `carc/distance/qualify.py` | `81434dc389d079f8508033f8d3900065779f9a0d8c102b1e452b6d27762de812` | `81434dc389d079f8508033f8d3900065779f9a0d8c102b1e452b6d27762de812` | pass |
| `carc/distance/distance.sbatch` | `911bfe98142630b1fd5c041914925b0cb90a46cd9fa398a6f124d5341e2ae4be` | `911bfe98142630b1fd5c041914925b0cb90a46cd9fa398a6f124d5341e2ae4be` | pass |

`carc/ablation/qualify.py` as `5812e41a` is the added line in the diff from `35cecf8` to `609d0bf`. The full hex is the `sha256` entry at `609d0bf`, and it equals the blob at that commit.

`carc/ablation/qualify.py` as `68140364` is the removed line of that same diff. The full hex `68140364cebebdaf90a98f2ff141c469bc11b5da9bc935be06f48802b6b62496` is the `sha256` entry at `35cecf8`, and it equals `git show 35cecf8:carc/ablation/qualify.py`. Its place is that older commit.

`carc/distance/qualify.py` as `81434dc3` is the added line in the distance diff. The full hex is the `sha256` entry at `609d0bf`, and it equals the blob at that commit.

`carc/distance/qualify.py` as `f779642e` is the removed line of that diff. The full hex `f779642e5d5f5b3e72d9c80add40e26d2bd9477e52045680b2de4a61cd929392` is the `sha256` entry at `35cecf8`, and it equals `git show 35cecf8:carc/distance/qualify.py`. Its place is that older commit.

`PROTOCOL.md` appears twice in each `REGISTERED.json` diff because the unified diff prints the key on the removed line and again on the added line. For ablation those lines are `8d7f7e8585af6443c9e91de6b7692969ff31297cef1ead4ecc8a6ce01781024b` at `35cecf8` and `6f97693ad2334973d097e5ab6a91657cf0b7ff043a42255a69f84a83d5da19b6` at `609d0bf`. For distance they are `7d5725fe0713e31ad1f7e113914e36f31c1c432fa7461063d8a5730d08522213` at `35cecf8` and `96fa2a1a387f6a4aebea719aae14a877fede882009550a5acaa9df71c9620089` at `609d0bf`. Each of those digests equals the protocol blob at the commit it belongs to. Each `sha256` object at `609d0bf` contains its `PROTOCOL.md` key once.

Duplicate-key count: 0. Integrity: pass. Blocking count for this section: 0.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open.

## Diff review of c49a3ef

Reviewed `git diff 07748e3..c49a3ef` only. `c49a3efc71b91fb0a22ca162e36e63500265fbb5` has parent `07748e3a5c70ae10fc359b5d2f7f60ebb2df1af7`. The diff changes `carc/ablation/PROTOCOL.md`, `carc/ablation/REGISTERED.json`, `carc/ablation/construct_tq.py`, and `carc/ablation/qualify.py`. The constructor and the driver were not executed.

`construct_tq.py` reads `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`, requires md5 `73885735a402007a416ddcc7ef8b694a` and 1000 records, and parses by the `read_fasta_fast` rules. One `random.Random(20261119)` is created before the loop and is not reseeded. Each sequence is copied to a list of characters and shuffled once. A permutation equal to the source sequence is kept. The written order is \(q_1, z_1, \ldots, q_{1000}, z_{1000}\). Each \(q_i\) keeps its header and sequence. Decoy id and header are `tqz0001` through `tqz1000`. `contract.check_records(records, "TQ", hashes=False)` runs inside `build` before `publish` writes. `ContractError` and `Refuse` return before that write.

The driver reads TQ only at `/scratch1/jjt_373/halo-carc/inputs/s0_qt_20261119.faa`. It requires md5 `32d2d414cc393336a9f1d05aff3f51c9` and sha256 `e3f8bed805c2de85e20a8b380d909be6a7da37d2b50598087bcac289a4e71847`. Those constants are the same in `qualify.py`, `PROTOCOL.md`, and `REGISTERED.json`. TE stays `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot1_halo/work/q300.faa` with md5 `a703200e3967517b57f8f7469bb1bd8c`.

`load_tq_ids` runs before the W1, TE, and TQ workloads. It requires 2000 records, decoy id and header `tqz0001` through `tqz1000` in the \(z\) slots, and `contract.check_records(records, "TQ", hashes=False)`. The TQ call passes `None` as its cache. The W1 call still passes `CACHE_M8`. A TQ cache equal to `CACHE_M8` raises `EXECUTION_FAILURE`. After F1 equals F2, `tq_construction` stores `z_hit`, the decoy identifiers with hits in file order, and `chi_Q` from F1. `fill_old_cache` then runs one `stock` of this file against the old release with `theta=contract.THETA_NR`. `run_arms` is after that fill. `chi_Q < 100` records UNEXERCISED by construction. That branch does not raise, and the arms still run. `kill_outcome` still sets `kill` from both U-EQ distances equal to 0. On that record, `caveat` adds "a zero on an unexercised-by-construction TQ is not evidence for that conjunction" and leaves the predicate in place.

`halo/contract.py`, `halo/update.py`, `nrec/nrec.py`, and `engineering/fast_update.py` are unchanged from `07748e3`. Their hashes in `qualify.py` and in `frozen_sha256` are `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab`, `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d`, `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2`, and `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627`. `ablation.sbatch` is byte-identical to the parent, so its resources are unchanged. Its blob is `e40699e6f73c4a292266f31c8b348c042b3d63b95da3f525311b42431b907c72`.

Each value in the `sha256` object equals `git cat-file blob c49a3ef:path | shasum -a 256`.

| Path | Registered at `c49a3ef` | Blob |
|---|---|---|
| `carc/ablation/PROTOCOL.md` | `791f40acfc6d87273187881499855fa54cc9529a35016efce36e394ac82be13f` | `791f40acfc6d87273187881499855fa54cc9529a35016efce36e394ac82be13f` |
| `carc/ablation/qualify.py` | `c37f8f105929816e8a1e81dc172391633df98c026e1398b71fae98132ed7e753` | `c37f8f105929816e8a1e81dc172391633df98c026e1398b71fae98132ed7e753` |
| `carc/ablation/ablation.sbatch` | `e40699e6f73c4a292266f31c8b348c042b3d63b95da3f525311b42431b907c72` | `e40699e6f73c4a292266f31c8b348c042b3d63b95da3f525311b42431b907c72` |
| `carc/ablation/construct_tq.py` | `7622b2bfc3ed720d78d031f1b5bab1adb63e1094eb64ffb5d5e499bcb90406af` | `7622b2bfc3ed720d78d031f1b5bab1adb63e1094eb64ffb5d5e499bcb90406af` |

Blocking count: 0

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open.

## Diff review of the TE re-pin.

Reviewed the uncommitted diff of `carc/ablation/PROTOCOL.md`, `carc/ablation/qualify.py`, and `carc/ablation/REGISTERED.json` against HEAD `95fac2a`. The driver was not executed.

TE is `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa`. The required md5 is `a703200e3967517b57f8f7469bb1bd8c`. The required sha256 is `93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8`. The required byte count is 114470. `PROTOCOL.md`, `qualify.py`, and `REGISTERED.json` carry those four values.

`bind_targeted(TE_QUERY, TE_MD5, TE_SHA256, TE_BYTES)` runs after the W1 bind and before `prepare_w1_cache`. The TE call reads that one path. A path that is not a file, a read that raises `OSError`, or a mismatch on md5, sha256, or byte count raises `Stop` with outcome `INVALID_INPUT`. The handler writes that outcome and returns. `prepare_w1_cache` and `run_stock` sit later in the same `try`. `qualify.py` has no `os.walk` and no second TE path.

TQ stays `/scratch1/jjt_373/halo-carc/inputs/s0_qt_20261119.faa`, md5 `32d2d414cc393336a9f1d05aff3f51c9`, sha256 `e3f8bed805c2de85e20a8b380d909be6a7da37d2b50598087bcac289a4e71847`, in `qualify.py`, `PROTOCOL.md`, and `REGISTERED.json`. The TQ call remains `bind_targeted(TQ_QUERY, TQ_MD5, TQ_SHA256)`. The W1 call remains `bind_targeted(W1_QUERY, W1_MD5)`. `W1_QUERY` and `W1_MD5` are outside this diff. When `nbytes` is omitted, the function still uses `md5_file` and `sha256_file`, and it compares sha256 only when a sha256 argument is passed. The docstring says a named sha256 or byte count is required; the comparisons run for the arguments the caller passes.

`ARM_OFF` is U with every call on, U-E off on call 3, U-Q off on call 2, U-EQ off on calls 2 and 3, and U-D off on call 1. The `arms` object matches that table. `kill_outcome` still sets `kill` from `d` of U-EQ on TE equal to 0 and `d` of U-EQ on TQ equal to 0. `tq_construction` still records UNEXERCISED by construction when `chi < 100`, and that branch still leaves the arms running. `caveat` still attaches the unexercised-TQ note and leaves the predicate in place. The protocol KILL equation and the \(\chi_Q < 100\) sentence are outside this diff.

`ablation.sbatch` is byte-identical to `95fac2a`. It requests account `biyik_1165`, partition `main`, constraint `epyc-7513`, 8 CPUs, and 16G. The four frozen hashes are unchanged in `FROZEN` and in `frozen_sha256`: `halo/contract.py` `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab`, `halo/update.py` `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d`, `nrec/nrec.py` `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2`, `engineering/fast_update.py` `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627`.

`shasum -a 256` of each current file equals the `sha256` object.

| Path | Registered | `shasum -a 256` |
|---|---|---|
| `carc/ablation/PROTOCOL.md` | `3f18819e7eff24daf944feb87cadbfe9a29a071215886973a6baf117cdf3b390` | `3f18819e7eff24daf944feb87cadbfe9a29a071215886973a6baf117cdf3b390` |
| `carc/ablation/qualify.py` | `597b7a72cc9024b6b01c3b75f857a4ef5ad4bfaab922890503bc5cf1db90310f` | `597b7a72cc9024b6b01c3b75f857a4ef5ad4bfaab922890503bc5cf1db90310f` |
| `carc/ablation/ablation.sbatch` | `e40699e6f73c4a292266f31c8b348c042b3d63b95da3f525311b42431b907c72` | `e40699e6f73c4a292266f31c8b348c042b3d63b95da3f525311b42431b907c72` |
| `carc/ablation/construct_tq.py` | `7622b2bfc3ed720d78d031f1b5bab1adb63e1094eb64ffb5d5e499bcb90406af` | `7622b2bfc3ed720d78d031f1b5bab1adb63e1094eb64ffb5d5e499bcb90406af` |

Changed lines are the added and removed lines in `git diff 95fac2a`. This directory has 44: `PROTOCOL.md` 6, `REGISTERED.json` 9, `qualify.py` 29. Four replace the `sha256` entries of `PROTOCOL.md` and `qualify.py`, the two files this diff itself changed. The other 40 are the TE path, the md5, the sha256, the byte count, the `INVALID_INPUT` refusal of a miss on that file, or the single read that feeds that refusal. The retained `nbytes is None` branch is the other branch of that same function: W1 and TQ still omit the byte count. The two protocol lines that also name W1, TQ, or KILL differ by the TE sha256 and the TE byte count. Their W1, TQ, and KILL sentences are the text at `95fac2a`.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open.

Outside-TE line count: 0

Blocking count: 0
