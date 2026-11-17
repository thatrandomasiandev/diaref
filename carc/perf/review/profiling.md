# Profiling review: job 14320249 (EXPLORATORY_PROFILE, W1)

Reviewer pass over frozen code, `carc/perf/p0_profile.py`, and `carc/perf/results/p0.json`. **Corrected P0 rule:** instrument **actual** `contract.entry_hash` invocations; treat a mismatch against code-derived predictions as a **finding**; a counter that stays at zero when the wrapper should run is a **harness failure**. This note does not implement a driver.

---

## 1. `entry_hash` resolution and patch visibility

### Where `check_records` calls `entry_hash`

In `halo/contract.py`, when `hashes=True`, the second loop resolves the name `entry_hash` in **`contract`’s global namespace** (the module where `check_records` is defined), not via `update`:

```59:64:halo/contract.py
    if hashes:
        hs: dict[bytes, int] = {}
        for k, (i, h, s) in enumerate(records):
            j = hs.setdefault(entry_hash(h, s), k)
            if j != k:
                raise ContractError(f"{kind}: duplicate entry hash at records {j} and {k}")
```

Each iteration is one call to whatever object is bound to `contract.entry_hash` **at call time** (standard `LOAD_GLOBAL` / module `__dict__` lookup).

### What `halo/update.py` imports

`update` binds the function object by name from `contract`:

```29:29:halo/update.py
from contract import CONFIGS, THETA, ContractError, check_log, check_preconditions, check_records, verify_facts  # noqa: E402
```

Identity checks invoke that binding (queries use `hashes=False`; no `entry_hash` on that path):

```81:84:halo/update.py
        with S("identity_checks"):                                   # O7: before any indexed structure
            check_records(old, "old release", hashes=True)
            check_records(new, "new release", hashes=True)
            check_records(qrecs, "queries", hashes=False)
```

So `update.check_records` is the **same function object** as `contract.check_records`; only the **reference in the `update` module namespace** is separate from the **global lookup inside the function body**, which remains `contract.entry_hash`.

### Is patching `contract.entry_hash` visible to the imported `check_records`?

**Yes.** `check_records.__globals__` is `contract.__dict__`. Replacing `contract.entry_hash` (e.g. `C.entry_hash` after `import contract as C`) updates the global binding that the body at `contract.py:62` uses on every call, including calls reached as `check_records(...)` from `update.py:82–83`.

Patching only `update.check_records` (as in job 14320249 pass C) intercepts **calls to the check function** from `update`; it does **not** replace or wrap `contract.entry_hash`. The real body still calls the current `contract.entry_hash` unless that global is patched separately.

**Job 14320249 harness:** pass C saved `orig_check = U.check_records` and rebound `U.check_records` (`p0_profile.py:705`, `716–720`, `762`). C2 incremented `len(records)` when `hashes=True` inside that wrapper (`719–719`), **not** invocations of `entry_hash`. That measures wrapper arithmetic on record list sizes, not SHA-256 entry-hash calls.

---

## 2. C1–C8 in job 14320249: observed vs inferred

Pass C counts live in `p0.json` under `passC.counts` and residuals under `residuals.C` (all residuals 0). Classification is about **what the harness actually counted**, not whether zero residual implies a validated prediction.

| ID | Job 14320249 “measured” field | Observed call/item count? | Notes |
|----|------------------------------|---------------------------|--------|
| **C1** | `read_fasta_fast`: 3 | **Observed** | One increment per wrapped `F.read_fasta_fast` call (`p0_profile.py:709–714`). |
| **C2** | `entry_hash_entries`: 1,150,375 | **Inferred (not `entry_hash` calls)** | Wrapper adds `len(records)` when `hashes=True` (`716–720`), not `contract.entry_hash` invocations. Predicted `n₀+n₁` (`count_residuals` `841`) is the same sum the wrapper adds when old/new sizes match setup counts—**tautological** if sizes are correct, not independent confirmation of hash calls. |
| **C3** | `hashes_entries`: 1,150,375 | **Observed items** via `F.hashes` | `hashes_calls`: 2 (`p0.json`); entries summed per call (`722–725`). Matches `nrec.selection` calling `F.hashes` twice (`nrec/nrec.py:106`). |
| **C4** | 2,300,750 (= C2+C3 in `count_residuals`) | **Mixed** | **C3 half observed** (`hashes_entries`). **C2 half inferred** (`entry_hash_entries` as above). Predicted `2(n₀+n₁)` (`843`) is a **derived** identity from input sizes + selection path, not a direct read of total hash **calls** on both paths. |
| **C5** | `contexts_fast`: 2 | **Observed** | Per wrapped call (`731–733`); matches `nrec/nrec.py:111` (old + new). |
| **C6** | `diff_fast`: 1 | **Observed** | Per wrapped call (`735–737`); also pass D saw `diff_fast_calls`: 1 per rep (`p0.json` `993+`). |
| **C7** | `sigma`: 1,131,018 | **Observed calls** | Per wrapped `R.sigma` call (`727–729`). Predicted `2(n₁−|Δ|)` (`846`) is **inferred from code structure** (`nrec/nrec.py:99`); equality with observed is a real check (and held in 14320249). |
| **C8** | `halo`: 3 | **Observed** | Per wrapped call (`739–741`); matches three call sites in `update.py:95`, `126`, `127`. |

Also observed but not C1–C8: `check_records_calls`: 3 (`p0.json`); `run_diamond`: 4; `selection`: 1.

**C2 and C4 summary:** Under the old harness, C2 is **not** an observed `entry_hash` call count; it is **`len(records)` attributed inside the `check_records` wrapper** on the two `hashes=True` paths. C4’s residual 0 **does not prove** 2,300,750 distinct SHA-256 entry-hash **calls**; it proves the wrapper’s inferred C2 plus observed C3 entry totals match `2(n₀+n₁)`. A corrected driver must count **`contract.entry_hash` calls**; any deviation from `n₀+n₁` is a **finding**.

---

## 3. Reusing pass T and pass D without rerunning DIAMOND

**Answer: yes, for timing and ρ_diag purposes—the pass T and pass D series from job 14320249 may be reused without executing another DIAMOND-backed update for those passes.**

Reason:

- **Pass T** only replaced `U.run_diamond` with a timer (`p0_profile.py:528–550`, `589`; no `install_counters`). Three full updates already ran; walls, stage splits, log `Total time`, and publication checks are in `p0.json` `passT` (`58–418`).
- **Pass D** only replaced `F.diff_fast` (`603–615`, `601–634`). Three full updates already ran; `diff_fast_s`, `stages_diff_s`, and `diff_fast_calls: 1` are in `residuals.passD` (`990–1017`).
- Correcting C2 instrumentation is confined to **pass C’s counter bindings**; it does not change what pass T or pass D measured, and those passes did not patch `entry_hash` or `check_records` counting logic.

A follow-up job that **only** reruns a counting pass with `contract.entry_hash` instrumented may still need **one** full `U.update()` (four `run_diamond` calls) to reproduce publication and harness checks, but that is **not** “rerunning DIAMOND for pass T/D”—those medians can be taken from job 14320249’s JSON.

Pass C from 14320249 must **not** be reused for C2/C4 under the corrected rule; only the pass T / pass D timing series are reusable as-is.

---

## 4. Rebinding recipe (counting-only driver, specification only)

**Do not edit:** `halo/update.py`, `halo/contract.py`, `nrec/nrec.py`, `engineering/fast_update.py`, and everything under `carc/bench/`, `carc/nr/`, `carc/batch/`, `carc/osuite/`. Verify SHA-256 against `carc/bench/PROTOCOL.md` before/after as in the existing driver (`p0_profile.py:465–469`, `655–657`).

**Import discipline (match existing driver):** `sys.path` includes `engineering`, `nrec`, `halo`; `import contract as C`, `import update as U`, `F = U.F`, `R = U.R` (`p0_profile.py:24–32`, `463–464`).

**Identity proof before patching**

1. `U.check_records` is the callable used at `update.py:82–84` (same object as `C.check_records` after the star import).
2. Optionally assert `U.check_records.__globals__['entry_hash'] is C.entry_hash` (or that after patching `C.entry_hash`, a single controlled call through `U.check_records` increments the counter).

**Patch targets and what to count**

| Counter | Patch site (namespace looked up at call time) | Count |
|---------|-----------------------------------------------|--------|
| C2 | **`C.entry_hash`** (not inferred via `len(records)` in a `check_records` wrapper) | **+1 per call** (items = calls for this function). |
| `check_records` invocations (auxiliary) | `U.check_records` | +1 per call; optional, for “entered three times” cross-check. |
| C3 | `F.hashes` (`bind.set(F, "hashes", ...)`) | +1 call; **`+len(entries)` items** (`722–725`). |
| C5 | `F.contexts_fast` | calls. |
| C6 | `F.diff_fast` | calls. |
| C7 | `R.sigma` | calls. |
| C8 | `F.halo` | calls. |
| C1 | `F.read_fasta_fast` | calls (and paths if desired). |
| Selection / correctness | `R.selection` | calls; retain sets for frontier if needed (`743–752`). |

**Do not** treat `len(records)` when `hashes=True` as C2 under the corrected rule (`p0_profile.py:718–719` is the old, defective mapping).

**C4 (corrected):** `C2_observed_entry_hash_calls + C3_hashes_items` (or separate call counts for `entry_hash` and per-entry work inside `F.hashes` if both are tracked). Compare to predicted `2(n₀+n₁)`; **nonzero residual is a finding**.

**Prove the wrapper ran (harness failure if not)**

- Mirror `harness_zeros` (`818–832`): any counter that §4 predicts > 0 must be > 0 after the update. For C2 specifically, **`entry_hash` call count 0** with `hashes=True` paths executed is a **harness failure** (wrapper did not bind or check path did not run).
- For `selection`, require side channels such as `_n_rec_set` / `_delta_set` (`798–799`) so an unpatched `selection` cannot pass silently.

**What to run**

- One counting repetition: full `U.update(...)` with timers on `run_diamond` discarded or omitted (pass C pattern, `772–773`, `805–806`).
- Reuse pass T / pass D timings from job 14320249 JSON instead of re-executing those passes, unless policy requires a single-job bundle (see §5).

**Frozen path note:** `F.hashes` (`fast_update.py:58–60`) computes SHA-256 inline; it does **not** call `contract.entry_hash`. C2 and C3 remain distinct instrumentation points.

---

## 5. Disagreement on reusing pass T or pass D

| Reuse | Stance |
|-------|--------|
| **Pass T timings (T1–T4, M, ε, search/build walls)** | **Agree reuse** from `p0.json` when only fixing pass C. Pass T did not share counter patches with pass C; DIAMOND work for those three reps is already done and recorded. |
| **Pass D (ρ_diag)** | **Agree reuse** from `residuals.passD`. The diff_fast wrapper cannot have been affected by a never-applied `entry_hash` patch; `diff_fast_calls == 1` per rep already proves binding. |
| **Pass C counts from 14320249** | **Do not reuse** for C2/C4 (or ρ_hash derived from C4). Must rerun one counting pass with `C.entry_hash` instrumented. |
| **Pass M (memory)** | **Neutral / separate question.** Not pass T; job 14320249 kept sampler runs separate from pass T (`memory.shared_with_passT: false`, `p0.json` `905–908`). Reuse of VmHWM tables is independent of DIAMOND rerun for T/D. |
| **Atomic-job pedantry** | **Weak objection only:** a strict reading might want pass C on the **same** node/session as T/D for ρ correlations. That does not require **rerunning DIAMOND** for T/D if archival reuse of `p0.json` is accepted; it only bears on whether a new pass C alone is comparable to archived T/D medians (same job 14320249 node: `b05-17`). |

**Summary disagreement with reuse:** There is no technical objection to reusing pass T or pass D **without** another DIAMOND execution for those passes. The objection applies only to **reusing pass C’s C2/C4 numbers** without a corrected `contract.entry_hash` counter.

---

## Reference: predictions vs job 14320249

Original predictions (driver `count_residuals`, `835–847`): C1=3; C2=n₀+n₁=1,150,375; C3=1,150,375; C4=2,300,750; C5=2; C6=1; C7=1,131,018; C8=3. All residuals 0 in `p0.json` `1019–1067`. Under this review, **C2/C4 zero residuals do not validate entry-hash call paths**; they validate the old wrapper definition plus correct input sizes and the observed C3/C5–C8 counters.

**Next action (for Joshua):** Read this review against `research/prompts/P0_PROFILE.md` §2–§4 and decide whether the follow-up counting job may attach to job 14320249’s archived `passT`/`passD` JSON or must re-bundle everything in one Slurm job—then say **go** only for that decision, not for implementing the driver.