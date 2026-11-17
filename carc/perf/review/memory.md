# Memory sampler review (job 14320249 / P0 exploratory)

**Production binary:** `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`  
**SHA-256 prefix:** `598df3d1`

This review applies the corrected rules to `p0_profile.py` (`sample_child`, `run_child`, `run_control`) and the recorded artifacts in `P0_RESULT.md` and `results/p0.json`. It does not approve the existing control gate or the `memory.validated: true` flag in `p0.json`.

---

## 1. Can the role VmHWM figures be reported as measured child memory?

**Verdict: no — label child memory *unmeasured* for reporting; retain the role VmHWM numbers only as exploratory readings with explicit caveats.**

### Why the validation gate fails under corrected rules

The driver sets `memory.validated` from `run_control`’s boolean `separated`, which requires simultaneously:

- `VmHWM_kB < HWM_LIMIT_KB` (50 MiB), and  
- `wait4` `ru_maxrss_kb > HWM_LIMIT_KB`, and  
- `ru_maxrss_kb > VmHWM_kB`.

That is exactly the arbitrary 50 MiB cutoff the corrected rules forbid. The control therefore does **not** validate the method, regardless of `separated: true` in `p0.json`.

Recorded control (`memory.control`):

| Field | Value |
|---|---:|
| Wall | 9.5 ms |
| `post_exec_samples` | 2 |
| Last `VmHWM_kB` | 12 |
| `ru_maxrss_kb` | 1,742,412 |
| `parent_vmrss_kB` at spawn | 506,192 |

The 12 kB last `VmHWM` with only two 10 ms samples is consistent with a `makedb` that finished inside one sampling interval; it is **not** evidence that `/proc/<pid>/status` VmHWM tracks the child rather than inherited parent state. Corrected rules explicitly warn that short-lived peaks may be missed at 10 ms cadence. Treating opposite sides of an invented 50 MiB line as “separation” is not validation.

Corrected rule: **if controls do not validate the method, child memory is unmeasured.** That does not invalidate pass T timings or counts elsewhere in P0.

### Identity check used in the exploratory sampler

`sample_child` waits until `/proc/<pid>/comm` reads `diamond`, then begins sampling `/proc/<pid>/status` (immediate, then every 10 ms). On missing `comm`, it sets `ended_before_exec` and returns.

```120:137:carc/perf/p0_profile.py
def sample_child(pid: int, stop: threading.Event, box: dict) -> None:
    """Last VmHWM and max VmRSS after exec. Samples at 0, 10, 20, ... ms once comm is diamond.
    ...
    """
    ...
        comm = proc_comm(pid)
        if comm is None:
            box["ended_before_exec"] = True
            return
        if comm == "diamond":
            break
```

`comm` is the 15-byte task name from `prctl(PR_SET_NAME)` or the basename of the executable. It does **not** prove the process is the production build at the path above; any binary named `diamond` satisfies the gate. Under corrected rules, executable identity must be confirmed before `/proc/<pid>/status` samples count as child memory.

### What the role numbers still mean (exploratory only)

For sampler runs with 17–463 `post_exec_samples`, medians were:

| Role | Median last VmHWM (kB) |
|---|---:|
| build_d | 75,172 |
| search_d | 69,292 |
| build_r | 102,796 |
| search_r | 138,564 |

Each child’s `ru_maxrss_kb` was ~1.74 GB (parent peak via `wait4`, consistent with Python `ru_maxrss` ~1,743,024 kB). The VmHWM column is orders of magnitude smaller and plausibly reflects post-exec child high water **if** identity and validation were sound—but without a valid control and without exe-path confirmation, these must not be reported as **measured** child memory. They may be quoted as **exploratory VmHWM after `comm == "diamond"`** with sampling limitations noted below.

### Sampling limitations (apply even after a future valid pass)

- **10 ms cadence:** memory spikes shorter than one interval can be missed; last `VmHWM` is “last observed,” not guaranteed global peak.
- **Pre-exec hazard:** sampling immediately after `Popen` without identity confirmation can observe the pre-exec child still mapped in the parent’s address space; this run avoided that only via `comm` wait, not via exe verification.
- **Python `ru_maxrss`:** separate from per-child VmHWM; do not sum role peaks into a job peak.

Pass T timings were not taken with the sampler attached (`shared_with_passT: false`); memory figures do not alter timing conclusions.

---

## 2. Concrete post-exec identity check (required before status sampling)

Prefer the executable path, not `comm` alone.

### Primary check: `/proc/<pid>/exe`

1. After `Popen`, poll until one of: identity confirmed, process gone, or timeout (record which).
2. Read `os.readlink(f"/proc/{pid}/exe")` (on Linux, symlink to the loaded executable; may show ` (deleted)` if unlinked after exec).
3. **Compare** the resolved path to the job’s known production path  
   `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`  
   using normalized absolute paths. Optional corroboration: SHA-256 prefix `598df3d1` of that file on disk at job start (store once in the result document, not per sample).
4. **Begin** `/proc/<pid>/status` sampling only after a successful match (or document `exe` mismatch and mark the call unmeasured).

### Secondary signals (diagnostic, not sufficient alone)

- `/proc/<pid>/cmdline`: first NUL-terminated field should be the same binary path or a consistent argv0.
- `/proc/<pid>/comm`: may read `diamond`; use only as a fast hint while waiting for `exe` to become readable.

### If the process exits before confirmation

- If `readlink` or `status` raises `ProcessLookupError` / `FileNotFoundError` before identity is confirmed: set `identity_confirmed: false`, `ended_before_exec: true` (or `ended_before_identity: true`), **do not** publish `VmHWM_kB` / `VmRSS_max_kB` as child memory for that invocation.
- Still record `wall_s`, exit status, and optional `ru_maxrss_kb` as parent-accounting diagnostics.

### Inherited parent address space

Even after `exec`, the first status read should occur only after `exe` matches. Optionally log one **discarded** pre-confirmation sample flag if the sampler ever reads `status` early (for audits); corrected rules treat pre-confirmation readings as invalid for child peak reporting.

---

## 3. Control design without 50 MiB cutoff and without assuming `wait4` inflation

Goal: show that **after exe-path confirmation**, `/proc/<child>/status` VmHWM/VmRSS reflect the child workload, and that **pre-confirmation** sampling (if exercised) reflects parent-dominated RSS—not to force `wait4` above an arbitrary threshold.

### Control family A — pre-exec vs post-exec discrimination (parent inheritance)

1. Spawn the production `diamond` binary with a **long enough** invocation (e.g. `makedb` on more than 10 records, or a search that runs ≥200 ms at `--threads 1`) so ≥20 post-identity samples are expected.
2. In a **diagnostic** mode only: record one optional `/proc/<pid>/status` read **immediately after `Popen`** before `exe` confirms (labeled `pre_identity_sample`). Expect child VmRSS comparable to parent VmRSS at spawn (~500 MB–1.3 GB in P0), not tens of MB.
3. After `exe` matches, sample every 10 ms as in production. Expect VmHWM/VmRSS to stabilize in a band consistent across repetitions (not necessarily &lt; any fixed MiB cap).
4. **Pass criterion (example):** post-identity median VmRSS is **below** parent VmRSS at spawn minus a documented margin, *or* post-identity VmHWM is stable across samples while parent VmRSS stays high—i.e. structural separation without a 50 MiB constant. Failure: post-identity child VmRSS tracks parent spawn RSS within noise → method invalid for that environment.

### Control family B — duration sensitivity (missed short peaks)

1. Repeat a **short** control (`makedb` on 10 records, as in P0) and a **long** control (same binary, larger input).
2. Report `post_exec_samples`, wall time, and last VmHWM for both. Do **not** interpret 12 kB on a 9.5 ms run as success or failure; interpret it as **insufficient sampling density** for peak claims.
3. Validation uses the **long** control’s sample count and stability, not the short run’s last VmHWM.

### Control family C — `wait4` as diagnostic only

1. Record `ru_maxrss_kb` beside VmHWM for every control and child.
2. **Do not** require `ru_maxrss` &gt; VmHWM or &gt; 50 MiB for pass. In P0, ~1.74 GB `ru_maxrss` with tens-of-MB VmHWM is consistent with parent peak attribution to `wait4`; that pattern supports interpreting VmHWM as the child-local field **only when** families A and B pass.
3. Store `parent_vmrss_at_spawn_kB` and optional simultaneous parent VmRSS during sampling (as in `joint_parent_plus_child_rss_max_kB`) for interpretation, not summation into job peak.

### Outcome encoding

Replace boolean `separated` with structured control results: `identity_check_passed`, `pre_identity_leakage_observed`, `post_identity_sample_count`, `post_identity_VmHWM_last`, `post_identity_VmRSS_max`, plus diagnostics. Set `memory.validated` only from explicit criteria above, not from a single short `makedb` and a 50 MiB inequality.

---

## 4. New memory-only Slurm pass — record vs do not change

### Must record

- Job id, node, and immutable **binary path** + **SHA-256 prefix** `598df3d1` (full hash if cheap).
- **Controls:** full family A/B/C fields; no reliance on `hwm_limit_kB: 51200`.
- **Per DIAMOND child:** `role`, argv summary, `wall_s`, `identity_confirmed` (+ resolved `exe` path or mismatch reason), `post_exec_samples`, `ended_before_exec` / `ended_before_identity`, last `VmHWM_kB`, max `VmRSS_kB`, `joint_parent_plus_child_rss_max_kB` (if sampled), `ru_maxrss_kb` (diagnostic), `parent_vmrss_at_spawn_kB`.
- **Aggregates:** per-role medians only if `memory.validated` is true under the new control schema; otherwise `reported: "unmeasured"` and null or exploratory-role tables clearly labeled.
- **Driver Python** `RUSAGE_SELF.ru_maxrss` at end, stored separately (`python_ru_maxrss_kb`).
- **Reference** to existing pass T medians for overhead comparison (read from frozen `p0.json` / `P0_RESULT.md`); do not re-derive timings on that pass.
- Explicit note that role VmHWM values are **not** summed into a job peak; pass T timings are **not** from sampler runs.

### Must not change

- **No frozen files** — do not rewrite `p0.json`, `P0_RESULT.md`, or other published P0 artifacts; write a new results file (e.g. `results/p0_memory.json` or job-scoped name).
- **No pass T rerun** — do not re-execute pass T for timing; memory-only pass uses dedicated sampler invocations (e.g. existing `passM`-style loop) only.
- **No conflation** — do not set `shared_with_passT: true` or replace pass T timing fields with sampler-run `T_U_s`.

### Implementation boundary

This document specifies review requirements only. It does **not** implement sampler changes in `p0_profile.py`.

---

## Summary table (P0 as-run vs corrected reporting)

| Item | P0 recorded | Corrected reporting |
|---|---|---|
| `memory.validated` | `true` | **false** (control used 50 MiB gate) |
| Role median VmHWM | Reported in `P0_RESULT.md` | **Unmeasured** for claims; exploratory numbers retained with caveats |
| Control 12 kB / 2 samples | Treated as validation | **Non-diagnostic** for peak; illustrates missed short peak |
| Identity | `comm == "diamond"` | Require `/proc/<pid>/exe` match to production path |
| `ru_maxrss` ~1.74 GB | Contrasted with VmHWM via 50 MiB | Diagnostic only; no inflation required |
| Pass T | Unchanged (correct) | Must stay unchanged in a memory-only pass |