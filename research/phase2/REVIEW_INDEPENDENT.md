# Independent review: R1, R3, R4 (2026-11-19)

**Reviewer.** Claude, acting in the planner role, working in the Mac checkout. I am a separate agent from the CARC coordinator, and I wrote none of the reviewed code or registrations.
- **Disclosure:** I wrote the prompts that specified these experiments and their predictions. This review is independent of the *implementation*, not of the *design*.
- **Scope:** read-only, against commits on `p2-pilots` up to `824251c`.
- **Blinding:** no job output was opened. In particular, no BLAST+ output, no adversarial output, and no result from 14396327 was read.

**Ruling applied (coordinator ruling 1).** A job submitted before this review counts as registered if three conditions hold:
- its registration commit predates submission;
- the commit is unchanged since;
- this review's blocking count is 0.

Each such result file records `review_completed_after_submission: true`.

---

## R1-A. BLAST+ array, job 14396279

| Item | Finding |
|---|---|
| Predictions | `carc/blast_shard/PROTOCOL.md` is unchanged from registration `e633d89` to `feae0be`. The diff touches only `driver.py`, the two sbatch files, `CELLS.md`, `REVIEW.md` and `RUNTIME.md`. |
| Cell set | `REGISTERED_CELLS` (26 entries) matches `CELLS.md` and the loop order in `run()`: determinism ×2; halo_empty for k ∈ {2,4,8} × {TE, W1}; unpinned ×2; default_max_target_seqs ×2; multivolume ×2; grid for k ∈ {2,4,8} × g ∈ {1,4} × {TE, W1}. `run_array_task` refuses to run if the frozen tuple drifts from `registered_cell_specs()`. {array tasks 0–25} = {registered cells}. |
| gcc fix (`feae0be`) | Adds `module load gcc/13.3.0` before `python/3.11.9` and `blast-plus/2.14.1`, and changes nothing else. The driver records `blastp -version` and `makeblastdb -version` in each task. |
| Timeline | Cells and array defined in `cf8ad37` (21:02), gcc fix `feae0be` (21:07), runtime `5cfc9bc` (21:07). Submitted after `5cfc9bc`. |
| `MIN_SEQ_LENGTH` scope | Computed from the full reference E, not from the subset (`min_seq_length_scope: "full E, not the subset"`), as `BLAST_MINSEQ.md` requires. |

**Blocking: 0.**

**Conditions that bind the aggregation step:**
1. **`BLAST_MINSEQ.md` is untracked.** Its only date is a filesystem mtime (19:23). Commit it, or commit its SHA-256, **before** opening any task output, so that "written before reading" can be checked.
2. **The heap prediction spans two tasks.** "Default `-max_target_seqs`: d > 0 on some query" was evaluated across both workloads in `run()` (`heap_expectation`). In the array, tasks 10 and 11 each hold one cell. Evaluate `heap_expectation` on the merged pair, never per task.
3. **Apply the stop rule in index order.** `run()` stopped at the first EXACT failure that no named mechanism explained, but array tasks cannot stop one another. At aggregation, walk the cells in index order. Every cell after the first unexplained failure is reported as `ran_past_stop` and not scored.
4. **Check stock consistency across tasks.** Each task rebuilds stock Out for its workload. Before scoring any cell, the stock bytes for a workload must be identical in every task that built them. A mismatch is a C4 finding and outranks everything else.
5. **Resource risk, not blocking.** Each task gets 2 CPUs, 4 GB and 1 h, and BLAST runs at `-num_threads 1`. A W1 grid task builds two databases and runs stock, halo_empty and grid passes over 1,000 queries, so W1 tasks may time out. Resubmitting timed-out indices with more time or memory is a resources-only change, and cell definitions stay frozen. A TIMEOUT is not a result.

---

## R1-B. Reversed S2b verification, resubmission of 14396278 (`803eb70`, `--verify`)

- **The `makedb` fix is minimal.** `803eb70` adds `db.parent.mkdir(parents=True, exist_ok=True)` before `makedb`, and nothing else in `carc/s2b_rev/driver.py`.
- **Each release's control matches the clause its edit exercises:**
  - \(R^{\mathrm{ins}}\): discovery on \(\Delta^+\) only, omitting \(H_{\rho_E}(\Delta^+)\);
  - \(R^{\mathrm{mod}}\): `modifications_are_retained=True`;
  - \(R^{\mathrm{del}}\): omits \(N_{E_1}(\Delta^-)\).
- **Stock searches omit `--dbsize`; discovery and replay pass the counted \(L(E_1)\)** (driver lines 309–311 and 390–461).
- **The full cell is judged as ordered equality plus \(d=0\)** (`ordered_equal` at line 472; stop at line 583), which matches EXACT.

**Blocking: 0. Clear to resubmit `--verify`.**

**Notes, not blocking:**
- `PREDICTION.md` states \(d\) as `multiset_delta` only. The driver also requires ordered equality, so the report should state both.
- The verification budget is 3 releases × 2 sides × 2 replicates = 12 searches, which the protocol's cap covers. The prompt's "6" counted pairs of searches.
- The protocol says "Stock blastp"; it means DIAMOND `blastp`.

---

## R1-C. Query-change main cells, corrected registration `803eb70` with runtime `824251c`

- **Edit roles match the coordinator's ruling-2 table.** In `run_main`, `modify` uses plans `full` and `without_mod` (`blind_modified=True`, which reuses the old \(U_q\) for the modified index); `delete` uses `full` and `without_N`.
- **`judge` applies matched thresholds:** \(d_{\neg\mathrm{mod}}\ge3\) for modify and \(d_{\neg N}\ge1\) for delete. A \(d=0\) control is UNEXERCISED.
- **`delta_q` puts a modified query in both \(\Delta Q^-\) and \(\Delta Q^+\).** The self-check confirms it (`p_idx == {2}` for a modification).
- **The predictions file states the reversed roles,** and its timestamp predates any main-cell submission under the corrected table.

**Blocking: 0. Clear to submit the main cells under the corrected table.** Job 14396327 stays exploratory: it ran the old table, with no `without_mod` cell.

**Condition:** `judge` scores the full cell on \(d\) alone. `run_cell` records `publication_equals_stock` (line 758). The report must state it, and a full cell counts as EXACT only if both \(d=0\) and `publication_equals_stock` hold.

---

## R3. Adversarial gap test, job 14396179 (registration `63f04ce`)

- **The earlier block (beyond-arm placement) is resolved.** The protocol now writes diagonal content into `first_beyond` at its own stream positions. Those positions lie outside the \(\rho_E\) read interval by design, and the records inside \(\rho_E\) keep their bytes.
- **Post-registration changes are a path fix only.** `63f04ce` → `c880094`: `load_bound_draws` now refuses only the scratch file of job 14394751, not every `/scratch1/` path. No logic, prediction or arm changed.
- **The spec checks out against the prompt:** coordinates, read intervals \([-47,-1]\) and \([|e|+2,|e|+36]\), the BLOSUM62 source, ties broken by `ARNDCQEGHILKMFPSTWYV` order, inside arm run first, the 480-run cap, stops on replicate difference and on any beyond-arm change.

**Blocking: 0.**

**Caveat to carry into the result.** `first_beyond` is chosen from the before-walk unless the window starts at index 0, and it is edited on that side only. For a pair whose stock alignment reaches only the after side, the beyond edit can sit on the opposite side from the gap edit, which weakens the test of \(\mathbf{P_\rho^{adv}}\) for that pair. Report the beyond side per pair. State \(\mathbf{P_\rho^{adv}}\) support separately for pairs whose beyond edit is on an edited side.

---

## R4. `research/paper2/MODEL.md` (84 lines, `cf8ad37` plus later edits)

**Blocking: 2.**
1. **Evidence row "Two-axis window test" (job 14387477) is labeled `registered`.** `carc/window2/PREDICTION.md` and `PROTOCOL.md` call it an exploratory diagnostic with predictions committed before submission (`39b1693`). Relabel it "exploratory (predictions committed, `39b1693`)".
2. **Evidence row "Boundary factorial" (job 14387494) has the same problem.** `carc/boundary/PREDICTION.md` says exploratory, with predictions committed in `356b2e1`. Relabel it the same way.

**Not blocking:**
- **Lemma claim.** "A line that vanishes or changes for an unchanged query is handled by replay" holds only under the proposition's hypotheses (O1, O6, O8, O9). The lemma proves \(U_q\) membership, not output equality. Add "given the proposition's hypotheses".
- **O9.** It is the correct next identifier after O8 in `paper/PROOF_OBLIGATIONS.md`, and that file was not edited.
- **Omission check against PATH_FORWARD §0.1.** Every registered gate row is present. The exploratory context runs (14379673, 14381799, 14385030, 14385750, 14385951) have no rows. They are the history of the \(\mathbf{P_{win2}}\) design error and are worth one combined row, but they are outside the §0.1 criterion.

---

## Summary

| Review | Target | Blocking | Effect |
|---|---|---:|---|
| R1-A | BLAST+ 14396279 | 0 | Registered under ruling 1, subject to conditions 1–4 at aggregation |
| R1-B | s2b_rev `--verify` resubmission | 0 | Resubmit |
| R1-C | s2b_query main cells (corrected table) | 0 | Submit; 14396327 stays exploratory |
| R3 | adversarial 14396179 | 0 | Registered under ruling 1, with the beyond-side caveat |
| R4 | `MODEL.md` | 2 | Relabel two rows, then re-check |

`independent_r1_blocking_total: 0`
`independent_r3_blocking_total: 0`
`independent_r4_blocking_total: 2`
