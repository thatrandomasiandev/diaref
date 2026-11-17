# Qualification of θ_nr = θ_CARC + `--no-ranking` (registered)

Registration is the git commit containing this file, `run_nr.py` and `carc/jobs/nr_qualify.sbatch`, and
`run_commit.txt` names it. One Slurm run into a fresh directory. No redraws, no revisions after results, no
reruns. Every measurement is kept. The original configuration θ_CARC, its suite results (job 14307624) and every
earlier claim stay unchanged. **No benchmark is run.**

## Changed contract
- **Configuration:** θ_nr = θ_CARC + `--no-ranking`. The maintained code applies it to the cache fill, stock,
  discovery and replay alike (`halo/contract.py: THETA_NR`; `update(..., theta=THETA_NR)`).
- **Primary correctness target:** O_stock(Q, E_1; θ_nr) on CARC.
- **Agreement with θ_CARC:** a separate measurement (comparison 2), never assumed.
- **Caches:** a cache is accepted only if its metadata says it came from θ_nr and the same binary. A θ_CARC cache
  offered to a θ_nr update is refused (unit-tested). Every θ_nr cache here is produced fresh.
- **Production binary:** `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e` (build 14307442), unmodified.
  Every behavioral conclusion uses it.
- **Diagnostic build** (separately identified; mechanism controls only): build 14307986, SHA-256
  `8a5f80dbf583d3989593fb86a492d36e37f74fde403edb896b1122c20bbecc79`. It is the same source plus
  `carc/nr/diag_rank.patch` (SHA-256 `ef115bf1…`). When `DIAMOND_DIAG_RANK` names a file, it writes one line per
  query: block id, seeded-target count, chunk size, chunks processed, targets processed, and an early-stop flag.
  Its outputs must equal the production outputs byte for byte (build agreement), or the controls are INVALID.
- **Allocation:** 1 node (`epyc-7513`), 4 CPUs, 24 GB, 3 h, account `biyik_1165`. Everything runs sequentially in
  one job.

## Source argument (lightweight reading; see `carc/O_REPORT.md`, θ_nr section)
**What `--no-ranking` disables.**
- `config.no_ranking` is read in exactly one place, `align/extend.cpp:117`, where `ranking_chunk_size` returns
  `target_count`.
- So `chunk_size < target_count` is false, and the targets are not score-sorted (`:383`). The inner loop runs
  exactly one chunk covering all of a query's seeded targets (`:274`, `:300` `multi_chunk = false`), and the
  condition `i0 < cend` ends it with no `ranking_terminate` call (`:336`).
- The outer loop runs once, because `max_target_seqs_ = 0` with `-k 0` (`:346`).

**What remains target-set-dependent under θ_nr.**
- *Culling and output range* (`culling.cpp:96–114, 187–202`) with `max_target_seqs = INT64_MAX` (`-k 0`): no
  truncation. Trailing entries with `filter_evalue == DBL_MAX` are removed, which is a per-match property.
- *Sorting* is by a total order (O5).
- *DP batching of targets into SIMD lanes* (`dp/swipe`): **not traced**, so it stays part of O1.
- *Database size:* pinned for E-values; the algorithm switch is enforced. Both are unchanged from θ_CARC.
- **O6 is therefore not declared discharged by this change.** Only the adaptive-ranking item is removed by source.
  O1 (bounded locality) stays OPEN and O8 (determinism) stays an assumption, supported only by finite tests.

**The overflow expression, corrected.** The earlier report said `make_multiple(INT64_MAX, 32)` overflows. That
was **wrong**: `util/util.h:216–217` returns `x` when `max − d < x`.
- *Source level:* no undefined behavior. `ranking_chunk_size` under θ_CARC returns
  `max(128, min(INT64_MAX, 400)) × 1 = 400`.
- *Observed machine behavior* (unmodified production binary, probe 14307997): the arguments are
  (target_count = 8, ref_letters = 8,333,826, max_target_seqs = 9,223,372,036,854,775,807). The function returned
  **400** under θ_CARC and **8** (the target count) under θ_nr. The disassembly shows the guard's comparison and the
  constant 0x190.
- *Relevance:* under θ_CARC, queries with more than 400 seeded targets take the ranked, early-stopping path. Under
  θ_nr the expression is never reached.

## Development evidence before registration (disclosed)
- Build 14307986: the diagnostic ranking build.
- Probe 14307987: failed with a script error, after recording the arguments.
- Probe 14307997: completed, with the values above.

None of these ran a qualification workload or a mechanism control.

## Implementation and configuration hashes at registration
| File | SHA-256 |
|---|---|
| `carc/nr/run_nr.py` | `78c88dd6167f20874ac002dadd1ac9caf86d7d1e8c5d15c1caff4558b1cd4dd5` (Amendment 1; attempt 1 ran the earlier version) |
| `carc/jobs/nr_qualify.sbatch` | `8344b74658d29cdbac5eeff47c8fc5fc0ad13ef55de3a6445b71e5684b9a93da` |
| `carc/nr/diag_rank.patch` | `ef115bf154a6f3650089ca8e70b9cf3d532d60f8e0a8f5b3071ef64c89f2162d` |
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `halo/test_halo.py` | `e88fc8fa6d84b0bb50778014036a023bb669b40a23485c3125ea6843a8a7892a` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |
| `carc/env.sh` | `c29b55412651e2e6f5bde63196410156d57ddb56ec28b23a91dc2eca194bc303` |

θ_CARC and θ_nr are the literal lists `THETA` and `THETA_NR` in `halo/contract.py`, and the result records both.

## Matrix (frozen)
**Workloads.** W1–W4 are reused from the CARC suite (disclosed):
- W1: 2026_01 → 2026_03 with the development queries;
- W2: the same transition with the held-out queries;
- W3: the deletion update (md5 `d483be09…`);
- W4: the diagnostic X0 → X1 with the held-out queries.

**W5, targeted** (new; real transition 2026_01 → 2026_03). Its queries are generated by a fixed rule: from
Swiss-Prot 2026_03 in file order, the first 20 entries whose header description matches each of
`Serine/threonine-protein kinase`, `ABC transporter|ATP-binding cassette` and `Cytochrome P450`. Ids get the
prefix `tq_`, sequences are unchanged, and the families are concatenated in that order (60 queries). The intent is
seeded-target counts above the original chunk of 400. Whether that happens is measured, not assumed.

**Mechanism controls**, run first (diagnostic build, on 2026_03, for W5, W1 and W2, under both θ_CARC and θ_nr):
- per-query seeded-target counts;
- queries with target_count > chunk;
- queries that took more than one chunk;
- queries that **stopped early**, and the number of targets left unextended;
- the ids of early-stop queries;
- build agreement under both configurations.

Expected under θ_nr: one chunk per query and no early stops. The W5 control is **EXERCISED** if at least one
query stops early under θ_CARC; otherwise it is **UNEXERCISED**, and no claim is made that ranking was tested.

**Comparison 1** (θ_nr, every workload):
- fresh θ_nr stock on E0 as the cache;
- fresh θ_nr stock on E1, twice;
- the maintained θ_nr update.

EXACT requires all of: the two stock runs byte-identical, PUBLISHED (I ∧ A ∧ K ∧ τ = 0 ∧ completed), update
output = stock in exact ordered bytes, and M = ∅.

**Comparison 2** (every workload): fresh θ_CARC stock on E1 against the θ_nr stock from comparison 1. Recorded:
- byte equality;
- rows;
- pairs found only under θ_CARC, and only under θ_nr;
- changed lines on common pairs;
- whether the order of common pairs is equal;
- the affected queries, with examples.

A difference here is a configuration divergence, **not** a replay failure.

**Original-configuration observation** (W5 only): the θ_CARC update against θ_CARC stock, using the same procedure
as comparison 1. This is descriptive. It shows whether the original command's replay holds on the targeted
workload; its outcome does not affect θ_nr qualification.

**Costs** (descriptive): stock search wall time and peak RSS under both configurations (`/usr/bin/time`), the
θ_nr update wall time, and the job's scheduler accounting.

## Outcome precedence (θ_nr qualification)
1. **INVALID:** a binary identity mismatch, a unit-test failure, the deletion md5 not reproduced, nondeterministic
   stock, a build-agreement failure, or an infrastructure failure in a comparison-1 part.
2. **CORRECTNESS_FAILURE:** a PUBLISHED θ_nr update that is not exact, or a refusal because of the tripwire.
3. **UNEXPECTED_REFUSAL:** a supported θ_nr case refused for another contract reason. It is reported, and it is not
   a correctness failure.
4. **QUALIFIED:** all five workloads EXACT under θ_nr.

The mechanism control (EXERCISED or UNEXERCISED) and comparison 2 are reported separately and never change this
outcome.

## Limits
- One binary, one node type, two threads.
- W5 uses a fixed family rule, not a search for worst cases.
- A QUALIFIED outcome covers θ_nr on these inputs. Universal claims still rest on the open obligations
  (O1, O6 residue, O8).

## Amendment 1 (after attempt 1, job 14308010; registered before attempt 2)
**What happened.** Attempt 1 ran under registration `e135676`. Its three mechanism-control parts failed with
`FileNotFoundError: '/usr/bin/time'`, because the compute nodes lack that program. This is an infrastructure
failure, so build agreement was never evaluated. By the registered precedence, attempt 1's outcome is **INVALID**.
Its outcome and data are kept unchanged in `results/attempt1/`.

**Recorded but not used to decide anything:** comparison 1 (W1–W5 EXACT under θ_nr), comparison 2 (θ_CARC and
θ_nr stock byte-identical on all five workloads), and the original-configuration W5 update (EXACT). These are
attempt-1 observations.

**Change (measurement only).** `timed_search` now runs DIAMOND directly. It takes wall time from the clock and
peak RSS from `os.wait4`. Nothing else changes: arguments, configurations, workloads, generation rules, binaries,
controls and outcome precedence are all as registered.

**Attempt 2** runs the complete matrix again in a fresh directory, under the commit that `run_commit.txt` names.
That commit includes this amendment. Attempt 2's outcome is the qualification outcome.
