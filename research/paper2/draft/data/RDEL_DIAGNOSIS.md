# R^del failure diagnosis (job 14455793)

Registered failure. Exploratory diagnosis. Not an explanation until this note is reviewed. Development data. Not O1. Not S3. Not a speed claim. The 14455793 tree is frozen.

Checkpoints verified 2026-11-21: `outcome=unexplained` on \(R^{\mathrm{del}}\) \(T_E\) full \(d=1\); Swiss-Prot fallback **2026_03 → 2026_04** usable (+332/−7/~25); in flight 14455855 RUNNING, 14455791 and 14455567 PENDING.

## §1 The line

| Field | Value |
|---|---|
| Cell | \(R^{\mathrm{del}}\) \(T_E\) full (`mode=main`) |
| Query | `WP_000107384.1` (TE index 23, group g0) |
| Subject | `sp\|Q00407\|VHUA_METVO` (E₁ index 526587) |
| Full stock line | `WP_000107384.1	sp\|Q00407\|VHUA_METVO	33.9	115	76	0	18	132	3	117	4.35e-14	78.2` |
| Kind | **missing** (stock only; candidate has no counterpart; `extra=0`, `value_changed=0`, \(d=1\)) |
| In \(U_q\)? | **No.** Subject absent from every replay `g*/r.faa`; candidate has 28 subjects for this query, not VHUA. |
| In replay group files? | Query in `g0/q.faa`; subject in no `g*/r.faa`. |
| Subject E₁ index | 526587 |
| Deletion junction | Between E₁ 526586 (`sp\|Q58592\|VHUA_METJA`) and 526587 (VHUA). Deleted E₀ record `S2BREV_DEL` at E₀ index 526587. |
| Letters from subject to junction | 0 (subject abuts the junction on the after side). |
| Letters from METJA end to junction | 0. |
| Letters from VHTJ_ECOL6 (526585) end to junction | 418 (METJA length). |

Artifacts: `stock/TE/e1.m8` vs `R_del/TE/main/candidate.m8` under `/scratch1/jjt_373/halo-carc/exploratory/s2b-rev-14455793/`.

### Replicate agreement

Main measurement does not run two replicates (`search` once per cell; `two_reps` is verify-only in `carc/s2b_rev/driver.py`). No r0/r1 pair exists for this cell. **Not an O8 finding.**

### Other \(R^{\mathrm{del}}\) cells

Job stopped at `stopped_before: R_del TE full`. \(R^{\mathrm{del}}\) W1 and the \(R^{\mathrm{del}}\) control were **not run**. Exactly one differing line in the one \(R^{\mathrm{del}}\) cell that ran. Elsewhere in the same job: \(R^{\mathrm{ins}}\) and \(R^{\mathrm{mod}}\) full cells \(d=0\) on TE and W1; their TE controls \(d=1\) (exercised).

## §2 Hypotheses

Code that builds the failing \(N(\Delta^-)\):

- `carc/s2b_flip/driver.py:702–708` `deletion_neighborhood`: map each \(\Delta^-\) site to the nearest preceding retained E₁ index, then `letter_halo` on E₁ (seeds excluded).
- `carc/s2b_rev/driver.py:130–140` `discovery_set`: `main` unions that set into discovery; `no_deletion` omits it.
- Halo primitive: `engineering/fast_update.py:75–84` (returns `out - keep`).

On this release, \(\Delta^-=\{526587\}\) (`S2BREV_DEL`), mapped seed \(=526586\) (`VHUA_METJA`), \(\Delta^+=\varnothing\), modified \(=\varnothing\).

| Set | Members (E₁ index, accession) |
|---|---|
| Driver \(N(\Delta^-)\) | 526585 `VHTJ_ECOL6`, 526587 `VHUA_METVO` |
| Window-differs \(N(\Delta^-)\) | 526586 `VHUA_METJA`, 526587 `VHUA_METVO` |
| Subject’s \(\rho_E\) reads | 526586 `VHUA_METJA`, 526588 `VHUB_METJA` |

Discovery DB was the driver set (`disc.faa`: VHTJ then VHUA). `disc.m8` is empty (0 bytes), so discovery did not admit VHUA into \(U_q\). VHUA is absent from Out(\(Q_0\),\(E_0\)), so replay reuse cannot supply it.

### H_side — **supported**

Driver \(N(\Delta^-)\) is the E₁ letter halo around the mapped preceding retained record (seed excluded), not the set of E₁ records whose \(\rho_E=(48,36)\) letter window differs between \(E_0\) and \(E_1\).

The subject is in both sets. The record whose window the subject reads at the junction, `VHUA_METJA` (526586), is in the window-differs set and **not** in the driver set. That is the H_side support criterion. Mechanism: discovery searched VHUA without its true left neighbor, so the stock line never entered \(U_q\). D3 confirmed with a throwaway θ_nr search on the frozen `disc_q.faa` (`--dbsize` \(L(E_1)\)): DB `[VHTJ,VHUA]` and `[VHUA]` print nothing; DB `[METJA,VHUA]` prints the missing line.

### H_pin — **rejected**

Discovery and replay pass `--dbsize` equal to counted \(L(E_1)=209017843\) (`carc/s2b_rev/driver.py:431–432`, `:462`, `:503`; `run_measurement` sets `l1 = s2b.E1_L`). `blast_argv` embeds that integer. Stock omits `--dbsize`. Result counts record `L_e1: 209017843`. No pin mismatch.

### H_query — **rejected**

\(Q_0=Q_1\). `delta_q` on TE is empty. Failing query index 23 is not in \(\Delta Q\) or \(N_{Q_1}(\Delta Q)\).

### H_mod — **rejected**

`partition.modified` is empty. No modified record lies within \(\rho_E\) of the junction.

### Stock replay under θ_nr (not run)

H_side is supported, so the exploratory full-\(E_1\) stock search under θ_nr with `--dbsize` \(L(E_1)\) was not started.

## Verdict

Registered failure. Leading cause: wrong \(N(\Delta^-)\) (H_side). Proposed rule: \(N(\Delta^-):=\) records of \(E_1\) whose \(\rho_E\) letter window differs from their \(E_0\) window. Implementation and re-prediction are under `carc/s2b_rev_nwindow/` (new path; 14455793 untouched). Not explained until D3 reviews this note and the new registration is approved for submit.

## Scope of the bug

The bug was in the **experiment driver only** (`carc/s2b_flip/driver.py:702–708` mapped-site letter halo, used by `carc/s2b_rev`). The **maintained updater already uses the E₁ window-differs rule**: `nrec/nrec.py:90–100` (`n_rec`) joined as `delta ∪ n_rec` in `halo/update.py:87–95`, with letter halo `engineering/fast_update.py:75–84` around that set. Amendment: `s2b_rev_nwindow` calls those maintained functions for \(W \cup H_{\rho_E}(W)\) and keeps subjects in \(W\).
