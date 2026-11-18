# Replay k = 1 qualification

The commit that adds `carc/replay/REGISTERED.json` freezes this protocol. As of that commit the unit file has not been executed and no qualification job has been submitted. A run that exits because `REGISTERED.json` is missing is neither a pass nor a failure of the update. A passing `result.json` from the registered job is the qualification. Do not run `k > 1`. There is no second strategy in this round. The review in `research/perf/REPLAY_K1_REVIEW.md` is not a test result.

`replay_strategy.k1` builds `used`, `keep_q`, `rep_idx`, and `rq_idx`. `ri_update.update` still builds `cand` as it does now, then calls `k1` with radii 16 and 32 and `k=1`. Discovery, θ, `--dbsize`, the thread counts, the filter, the tripwire, and publication stay where they are. `selection="full"` stays the default. `k1` builds its own id-to-index map from the new release. A subject id that is not in that release raises `KeyError` and is not dropped. A candidate key that is not a query id still contributes its subjects.

`query_halo` in the published status remains the number of query indexes in `rq_idx` that are outside `keep_q`. That set is what `fast_update.halo` returns, because `halo` subtracts its keep set before the caller unions the kept indexes back. The call sits in the halo stage. Stage times are written down and are not a pass condition. They are not a speedup.

O1, O8, and the undischarged global-dependency part of O6 stay open. This is not a \(3\times\) claim. W1 is development data.

## Registration gate

`carc/replay/qualify.py` is run as `python3 -I`. If `carc/replay/REGISTERED.json` is missing, unreadable, or not a JSON object, the process exits 2. It does not start Phase 0, does not start Phase 1, and does not write `result.json`. The same exit 2 is used for a bad argument list, an output directory that is missing, nonempty, or not a fresh `exploratory/replay-k1-$SLURM_JOB_ID/` directory, `HALO_ROOT` other than `/scratch1/jjt_373/halo-carc`, or `HALO_REPLAY` unset, different from the directory that contains this driver, or equal to `/scratch1/jjt_373/halo-carc/checkout`.

A present registration file must contain `registration_commit` (a non-empty string, the commit that adds the file) and `sha256`, an object whose keys are exactly the paths below and whose values are the SHA-256 of those files at that commit. The driver recomputes the hashes. A mismatch stops, writes `result.json`, and does not start Phase 0.

| Path | Role |
|---|---|
| `halo/contract.py` | Frozen. SHA-256 `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | Frozen. SHA-256 `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | Frozen. SHA-256 `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | Frozen. SHA-256 `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |
| `halo/replay_strategy.py` | This seam |
| `halo/test_replay_k1.py` | Phase 0 |
| `halo/ri_update.py` | Indexed update |
| `halo/ri_format.py` | Index and `select_sets` |
| `halo/frontier.py` | Imported by the update. Not selected |
| `carc/replay/PROTOCOL.md` | This file |
| `carc/replay/qualify.py` | The driver |
| `carc/jobs/replay_k1.sbatch` | The job |

The four frozen hashes are checked against those constants even when `REGISTERED.json` repeats them. A registration that moves a frozen hash does not become the new frozen file.

## Phase 0

`python3 -I halo/test_replay_k1.py` in the clone. Exit 0 is required. The file is exploratory until this protocol is registered: a hand run before `REGISTERED.json` exists is not this qualification. The cases are the orphan candidate key, the zero-query-letter refusal through `check_preconditions` with nothing published, an empty candidate map, a missing subject (`KeyError`, map unchanged), `k` other than 1 (`ContractError` before the map is read), a two-query file-order recomputation, and `selection` defaulting to `full`.

A nonzero exit writes `result.json` and the stdout and stderr paths. Phase 1 does not start.

## Phase 1

One indexed update. `k=1` only, because that is the only legal `k` and because the driver calls `ri_update.update` once. The driver does not call `k1` itself and does not pass `selection`. The default is `full`. `theta` is `contract.THETA_NR`. The binary is the production DIAMOND at `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`, SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`.

Inputs are the qualified W1 artifacts under `/scratch1/jjt_373/halo-carc/exploratory/ri-14322894/w1/`, not a rebuild:

- `I0.idx`, `stock/S0.m8`, `stock/S0.log`
- `diff/indexed/update_output.m8`, whose SHA-256 must already be `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`
- `diff/indexed/P_disc.faa`, `P_q.faa`, `P_rep.faa`, `release_index.idx`
- `diff/indexed/P_disc.log`, `P_rep.log`

The old release, new release, and `q1000.faa` are the W1 files under `HALO_ROOT`. The index header must be schema-1 magic `HRIDX001`, `n = 574627`, and `source_sha256` equal to the old file. The stock log must pass `check_log`. Any of those checks failing does not start the update.

After that one update, stop at the first mismatch. Keep the directory. Do not launch another update and do not launch another `k`.

1. Status `PUBLISHED`, tripwire `0`, and no `selection` key. `load_completed` accepts the marker.
2. The new m8 SHA-256 equals the constant above and the qualified m8.
3. Byte equality of `P_disc.faa`, `P_q.faa`, `P_rep.faa`, and `release_index.idx`, in that order, against `diff/indexed/`.
4. The four DIAMOND argument vectors, in order: `makedb` on `P_disc` with `--threads 8` and no `--dbsize`; `blastp` on `P_disc` with `--threads 2`, `--dbsize`, and `--no-ranking`; the same pair on `P_rep`. The two `--dbsize` values are the same positive integer. A fifth invocation is refused before `exec`.

DIAMOND v2.2.5 (`6dc5717`) writes `#CPU threads: N` to stderr, and writes the joined argv to `log_stream`. At default verbosity that stream is not stderr, so `P_disc.log` and `P_rep.log` do not contain the spelling `--threads` or `--dbsize`. `makedb` is called without a log path, so its stderr is not a file. The thread and `--dbsize` checks are the argument vectors. The log comparison is the stderr line: both the new file and the qualified file contain exactly one `#CPU threads:` line, and that line is `#CPU threads: 2`, for `P_disc.log` and for `P_rep.log`. The logs are not compared as bytes. They contain timings.

A mismatch writes `result.json` with `passed` false and `differing` set to the paths that differed. The output directory is not deleted.

## Resources, when registration has authorized a run

One non-exclusive EPYC 7513, `--constraint=epyc-7513`, 8 CPUs, 16 GB, 45 minutes, account `biyik_1165`, partition `main`. The job sources `carc/env.sh` from the clone named by `HALO_REPLAY`. That variable must not be `/scratch1/jjt_373/halo-carc/checkout`. The output directory is a fresh `/scratch1/jjt_373/halo-carc/exploratory/replay-k1-$SLURM_JOB_ID/`. Do not write into the qualified `ri-14322894` tree or into `experiments/`.

## Not this protocol

`k > 1`, a second replay, frontier selection, a new index build, `stock`, `halo.update` as a same-job oracle, and any edit under `carc/bench`, `carc/nr`, `carc/batch`, `carc/osuite`, or `carc/ri`.
