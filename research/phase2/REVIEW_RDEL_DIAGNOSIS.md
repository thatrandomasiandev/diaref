# D3 review: R^del diagnosis (job 14455793)

Reviewer: D3. Date: 2026-11-21. Read-only against `/scratch1/jjt_373/halo-carc/exploratory/s2b-rev-14455793/` and clone `…/clones/s2b-rev-441df3db040cce35a70fe05aed7e32988af5d866` (python 3.11.9). Artifact `result.json` mtime is the last write in the tree; nothing newer.

## Confirmed (artifact checks)

| Claim in `RDEL_DIAGNOSIS.md` | Result |
|---|---|
| Missing line: query `WP_000107384.1`, subject `sp\|Q00407\|VHUA_METVO`, full line as in §1 (L14) | **Confirmed.** `diff <(sort stock/TE/e1.m8) <(sort R_del/TE/main/candidate.m8)` is exactly one line, stock-only, byte-identical to L14. Stock has 29 lines for the query, candidate 28. `extra=0`, `value_changed=0`, `d=1` in `result.json`. |
| Query is TE index 23, group g0 (L12) | Confirmed (24th header in the TE input; query only in `g0/q.faa`). |
| Subject not in \(U_q\) / not in replay `r.faa` (L16, L50) | Confirmed: 0 hits of VHUA_METVO in `g0..g3/r.faa`; `disc.m8` is 0 bytes; VHUA_METVO and the query's hit are absent from `stock_e0.m8` (0 and 28 lines for the query, none to Q00407). |
| Main cells are single-run (L28) | Confirmed: `two_reps` appears only in verify (`carc/s2b_rev/driver.py:290,352-353`). |
| Other \(R^{\mathrm{del}}\) cells not run (L32) | Confirmed: `stopped_before: "R_del TE full"`, `control: null` for R_del, one R_del workload. R_ins/R_mod full d=0 (TE, W1), TE controls d=1, W1 controls d=0, as the note says (the note does not claim W1 controls). |
| Code citations (L38-L42, L60) | Confirmed: `s2b_flip/driver.py:702-708`, `s2b_rev/driver.py:130-140`, `fast_update.py:75-84`, `s2b_rev/driver.py:431-432,462,503`. Clone and workspace copies of `fast_update.py`, `s2b/driver.py`, `s2b_flip/driver.py`, `s2b_rev/driver.py` have identical md5. |

## Recomputed N sets (clone code, E0 = `R_del_e0.faa`, E1 = `E1_stock.faa`)

- Partition: \(\Delta^-=\{526587\}\) (`S2BREV_DEL`), \(\Delta^+=\varnothing\), modified \(=\varnothing\).
- Driver \(N(\Delta^-)\) = `flip.deletion_neighborhood` → `[526585 VHTJ_ECOL6, 526587 VHUA_METVO]`. Matches L46.
- Window-differs (the proposed function, and an independent all-E1 scan of `contexts_fast(·,48,36)`) → `[526586 VHUA_METJA, 526587 VHUA_METVO]`; the two computations agree. Matches L47.
- VHUA_METVO before-window (E1): last 47 letters of METJA plus separator; E0: tail of `S2BREV_DEL`. After-window unchanged. So the subject reads METJA (before) and VHUB_METJA (after), matching L48.
- E1 lengths 526585/6/7 = 68/418/420, so halo seed 526586 with before=48 reaches only 526585, as the note says.

## Verdicts

| Hypothesis | Verdict in note | D3 |
|---|---|---|
| H_side | supported | **Agree.** Set criterion holds (METJA in window-differs, not in driver set). I also tested the mechanism directly, which the note did not: `diamond blastp` with the θ_nr argv and `--dbsize 209017843` on the frozen `disc_q.faa`, tiny DBs built from E1 records (temp dir, deleted): `[VHTJ,VHUA]` → 0 lines (reproduces `disc.m8`); `[VHUA]` → 0 lines; `[METJA,VHUA]` → the exact missing line; `[VHTJ,METJA,VHUA]` → the exact missing line. The left neighbor is the cause at discovery. |
| H_pin | rejected | Agree (discovery/replay pass counted \(L(E_1)\); the probe used the same value). |
| H_query | rejected | Agree (\(Q_0=Q_1\), same TE file). |
| H_mod | rejected | Agree (`modified=0`). |

## Non-blocking

- The "Mechanism" sentence (L56) was an inference when written. The probe above now supports it; consider citing it. Wording only.
- H_side's support criterion is defined inside the note (post hoc). Acceptable given the probe; it is a repair of a registered failure, not an independent confirmation.
- Evidence is one line in one cell (n=1, no replicate). The note says so.

rdel_diagnosis_blocking_total: 0
