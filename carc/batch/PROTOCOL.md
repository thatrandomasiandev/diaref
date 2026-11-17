# Batch-intervention tests under θ_nr (registered)

Registration is the git commit containing this file, `run_batch.py` and `carc/jobs/batch_suite.sbatch`, and
`run_commit.txt` names it. One Slurm run, without `HALO_BATCH_SMOKE`, into a fresh directory. No redraws, no case
revisions after results, no reruns. Every measurement is kept.

## Scope (frozen)
- **Production executable:** `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` (build 14307442).
  DIAMOND v2.2.5 `6dc5717`, unmodified; gcc 13.3.0, Release `-O3`, `STRICT_BAND`, AVX2 dispatch. Every behavioral
  (content) conclusion uses this executable.
- **Diagnostic executable** (mechanism coverage only): build 14308437, SHA-256
  `c0d7061e5029976c98dd55f5b9db2894ce4ceaf3091547731a4af6e361f435ab`. It is the same source plus
  `carc/batch/diag_batch.patch` (SHA-256 `a70bd3aa…`), which logs MAP (target index → block id), LANE (per lane:
  bin, lane width, reversed flag, batch serial, members, shared band, channel, target index, own band, best score,
  overflow, reported) and ROUND (per bin round: own tasks, carried-in overflow, overflow out). Logging is active
  only when `DIAMOND_DIAG_BATCH` is set.
- **Configuration:** θ_nr (`halo/contract.py: THETA_NR`), plus `--dbsize 209017843` in every run, so companions
  cannot change E-values through the database size. Threads: 2.
- **CPU and allocation:** `epyc-7513` (AMD EPYC 7513, AVX2, no AVX-512); 4 CPUs, 16 GB, 3 h; account `biyik_1165`.
- **Maintained Halo commit:** recorded as `checkout_commit` in the result.

## Hashes at registration
| File | SHA-256 |
|---|---|
| `carc/batch/run_batch.py` | `d6f332dffd475dba69c0cff80df7ca5a14c1acc289c9a9b049b24c88ad6c9eb8` |
| `carc/jobs/batch_suite.sbatch` | `9492e83dfb60102b10ec6c761ec061e310c30d1966a08151e2e6f5feec25082e` |
| `carc/batch/diag_batch.patch` | `a70bd3aa98c99bba5eb69979b3a29f688b5b6bd3c6b61a91e772f75b290ab5ee` |
| `carc/batch/SOURCE_TRACE.md` | `e3d77771a336ec155f87b6d2d822b5c7948cf1708328871cb3ef2d327717ae42` |
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `carc/env.sh` | `c29b55412651e2e6f5bde63196410156d57ddb56ec28b23a91dc2eca194bc303` |

## Property
R(q,e | B, θ_nr) = the serialized output row(s) of the focal pair when its DP task(s) are processed with batch
companions B. The source trace and the definitions of each batching layer are in `SOURCE_TRACE.md`.

## Thresholds from source (`SOURCE_TRACE.md`)
- **Lane width L (AVX2):** int8 (bins 0 and 3) = 32; int16 (bins 1 and 4) = 16; int32 (bins 2 and 5) = 1.
- **Precision thresholds:** 255 / 65535, and `ungapped_score > 240`.
- **Big-DP threshold:** DP size > 10⁶ cells.
- **Sort-key bins:** band / 24 and cols / 400.
- **Task split:** ≥ 10⁸ cells (not tested).

## Development before registration (disclosed; not evidence)
- **Exploratory job 14308438** (`exploratory/batch-14308438`, `explore_batch.py`) ran natural workloads plus synthetic
  probes, labeled EXPLORATORY. It found:
  - int8 → int16 overflow fallback is common;
  - shared band > own band in about half of all lanes;
  - no big-DP or int32 lanes in natural data;
  - one synthetic int8 overflow probe (`rate_2_60`), plus synthetic int32 and big-DP probes;
  - diagnostic outputs equal to production in every case.
- **Recipes taken from exploration:** the C32 recipe (15,000 aa identical pair from `sp[30000:30100]`) and the CB
  recipe (8,000 aa from `sp[20000:20040]`, mutation 0.3, seed 9) were taken unchanged from the exploratory probes.
- **Harness smoke runs:** 14308453 and 14308885 (`exploratory/batch-smoke*`) used `HALO_BATCH_SMOKE`: 6 bases, small
  pools, counts 2–3. They exposed and then confirmed fixes to lane–round association, class rules and the companion
  pool. Their focal pairs (b2_r5, b5_r5, b0_r0, b0_r1, b0_r4) were selected by the same rule over the first 6 bases,
  so the registered run may select them again. This is disclosed; their smoke outcomes (NO_DIFFERENCE_OBSERVED,
  0 ordering violations) are **not** counted.

## Case generation (deterministic)
**Stage S: focal selection** (diagnostic build, solo runs).
- *Database:* `[ctx_spacer_a, e, ctx_spacer_b]`. The spacers are 80 aa, uniform over the 20 amino acids, from
  `random.Random(20261201)`.
- *Query:* a single record q.
- *Bases:* the first 40 Swiss-Prot 2026_03 entries (file order) of length 180–260. q is the base sequence.
- *Recipes, in this order:* full-length mutation at 0.35, 0.5, 0.6, 0.65; and a half-length mutation at 0.4, 0.5
  (the first half mutated, followed by a random tail). The seed is `1000·j + r`.
- *Two extra candidates:* C32 (q = e, 15,000 aa) and CB (described above).
- *Classes,* from every focal lane in the log:
  - **C8:** only bin 0, reported, never overflowed;
  - **CO:** overflowed in bin 0 and appears in bin 1;
  - **C16:** only bin 1, reported;
  - **C32:** bin 2 or 5;
  - **CB:** a reversed (bins 3–5) lane.
- *Selection:* the first 3 candidates in order for each of C8, CO and C16, and the C32 and CB candidates if they
  are in their classes.

**Stage V: interventions,** per selected focal pair.
- *Solo baselines:* production twice, diagnostic once.
- *L* = the lane width of the focal pair's observed solo bin of interest.
- *Companion pool:* companions are generated on the same q with seeds `"{id}/comp/{i}"` and screened solo by the
  diagnostic build. A companion is kept if its bins meet the focal's bin of interest.
  - recipes: the focal's own recipe; C8 and CO cycle through it plus half 0.4, half 0.5, full 0.6 and full 0.65;
  - pool limits: C8 800, CO 150, C16 150, CB 40;
  - screening stops once L companions are kept.
- *Variants:* type × count × position.
  - **Types:**
    - `similar`: pool members;
    - `tied`: identical copies of e under distinct ids (identical sort keys);
    - `long`: pool members plus 500 random aa (a different cols bin);
    - `wide`: pool members with a 12 aa random insertion at the midpoint (a wider band).
  - **Counts n ∈ {L−2, L−1, L},** so the focal round holds **L−1, L or L+1** tasks when every companion falls in the
    focal bin. C32 uses {0, 1, 2}, with `tied` only.
  - **Positions:** companions after the context block (e is block 1) or before it (e is block n + 1). C32 and CB
    use `after`, and CB uses only `similar` and `tied`.
  - A variant that needs more pool members than were kept is recorded as NOT_RUN_POOL_TOO_SMALL.
- *What stays fixed in every variant:* q, e, e's flanking spacers (so its 16/32 context), the layout contract
  (`check_log` on every search), the algorithm, θ_nr, and the pinned database size.
- *Remaining differences* (documented, and not attributed to batching without isolation): e's block id and target
  index, the database's other records (seed index composition; an O1 question), and the number of targets per query.

## Comparisons (production executable)
- **Content**, per variant, against the solo baseline: the focal rows' presence, multiplicity, and exact serialized
  bytes (all 12 fields).
- **Ordering**, evaluated separately: every variant's rows are checked against the O5 rule. That is non-decreasing
  printed e-value, then non-increasing printed bit score, then increasing database position on exact printed ties.
  Printed rounding can hide internal ties, which is a limit of this check.

## Mechanism coverage (diagnostic executable)
For the focal task, from every LANE and ROUND line:
- the bin;
- batch membership (companions in the batch);
- the focal channel;
- whether the shared band exceeds the focal band;
- the round task counts, and which of L−1, L, L+1 were observed;
- overflow merges (CO: carried-in focal plus own companions in the bin-1 round);
- the int32 path (C32);
- reversed-path batching (CB);
- task splitting: **not instrumented, so UNEXERCISED**.

## Controls (any failure makes that focal pair INVALID)
- Solo production run 1 = run 2, byte for byte.
- Solo diagnostic output = production output.
- At least one solo focal row.
- In every variant, diagnostic output = production output, and the focal target maps in the log.
- `check_log` passes on every search: double-indexed, a single block, unlimited targets.

## Outcomes, per focal pair (precedence)
1. **INVALID:** a control fails, or infrastructure fails.
2. **COUNTEREXAMPLE:** a valid variant's focal content differs from the solo baseline. It is preserved and reported
   with its diagnostics. No repair is applied in this registration.
3. **UNEXERCISED:** the focal task never shared a batch with a companion.
4. **NO DIFFERENCE OBSERVED:** otherwise.

**Per mechanism:** any class whose coverage flag is false is UNEXERCISED for that mechanism. That includes overflow
merge without a CO pair, int32 or reversed paths that don't execute, task splitting, and missing boundary counts.

**Overall:** INVALID > COUNTEREXAMPLE > NO DIFFERENCE OBSERVED (with the unexercised mechanisms listed).

**Stopping rule:** none. Every focal pair runs. No finite set of matching cases establishes batch independence
universally.
