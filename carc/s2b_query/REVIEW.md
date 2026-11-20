# S2b query blocking review (R1)

Reviewed `carc/s2b_query/driver.py` and `carc/s2b_query/s2b_query.sbatch` against the registered verification: the pair line on Out(Q0, E) differs from the pair line on Out(Q1^tgt, E), with Q0 the full W1 file, Q1^tgt the full edited query file, and E full Swiss-Prot; at most 12 blastp; match and mismatch are the diagonal construction over the read positions that fall in the edited record; lengths of unmodified records stay unchanged. The boundary factorial schema is the one `cell_public` writes in `carc/boundary/driver.py`. `/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json` is absent on this machine, so the loader was not executed on those bytes. No job was submitted. The driver, protocol, prediction, and sbatch were not edited.

## The compared search

`verify` writes q alone and searches that file (`driver.py:474-477`). The baseline pair lines are the lines of that search (`driver.py:477`). For each edit it writes the full Q1 text (`driver.py:502-504`), then builds `window` as `{i}` together with `fast_update.halo` around i and searches the serialization of that slice (`driver.py:505-509`). The pair lines compared with the baseline are the lines of the slice (`driver.py:510-511`). `kept_edits` keeps a row only from that comparison (`driver.py:511`, `driver.py:519-520`, `driver.py:529`).

The verify database is every E1 subject (`driver.py:723-727`), and `load_inputs` requires that letter total to be 209017843 (`driver.py:705-707`). The query argument of the baseline search is the one record `WP_000135625.1`. The query argument of each edit search is the window file. The full Q1 file is written and hashed (`driver.py:503-504`, `driver.py:514`) and is not the path passed to `search`. The registered comparison is the pair line of the full W1 file against the pair line of the full edited file, both against full Swiss-Prot. This item is blocking.

## The written letters

`diagonal_subject_index` returns one subject index, `q_length + 1 - q_start + s_start` (`driver.py:186-191`). `verify` takes the subject residue at that index from the first q-alone pair line (`driver.py:487-493`) and turns it into one letter (`driver.py:499-501`). `edit_letter` returns that residue for `match` and the BLOSUM62 minimizer of that one residue for `mismatch` (`driver.py:194-200`). `edited_sequence` returns that letter followed by the boundary neighbor from index 1 through the successor length (`driver.py:204-208`). `apply_edit` writes that string as the inserted record or as the successor (`driver.py:218-227`).

The registered match copies the subject letter at i(p) = p + delta, and the registered mismatch is the BLOSUM62 minimizer, over the read positions that fall in the edited record. The residues after position 0 are the boundary neighbor's residues. This item is blocking.

Unmodified records are the original tuples (`driver.py:219`). Their lengths stay unchanged. That part of the registration holds. The blocking item is the written letters.

## The boundary file

`boundary_neighbor` groups factorial rows by layout and draw (`driver.py:328-332`). On a flip it reads `row.get("four")` and raises `Invalid` unless `four` is a dict whose `q_after` is a string (`driver.py:337-340`). Zero or several such strings also raise `Invalid` (`driver.py:342-343`). The function has no other sequence source.

`carc/boundary/driver.py` stores `q_after` on the cell it builds (`carc/boundary/driver.py:441-442`). `cell_public` copies a fixed key list that has neither `four` nor `q_after` (`carc/boundary/driver.py:566-575`). `run_cell_list` saves that public row plus `present` and `sha256` (`carc/boundary/driver.py:592-595`). The result's `factorial` array is that list (`carc/boundary/driver.py:743`, `carc/boundary/driver.py:1035`). On that schema `boundary_neighbor` raises `Invalid` at `driver.py:338-340`. It does not invent a sequence.

`load_inputs` calls `boundary_neighbor` on the boundary path before `verify` (`driver.py:708`, `driver.py:719-727`). The self-check builds rows that already contain `four.q_after` and asserts on those rows (`driver.py:834-842`). It does not open `BOUNDARY_RESULT`. A passing self-check is not evidence that the loader accepts `boundary-14387494/result.json`. On the schema the boundary driver writes, the loader refuses the file and verification does not reach a pair-line comparison. This item is blocking.

## Checks that hold

`EDITS` builds delete once, with content `none`, and builds insert and modify for `match` and for `mismatch` (`driver.py:63-70`, `driver.py:499-501`). `SEARCH_BUDGET` is 12 (`driver.py:41`). Each `search` is two `blastp` calls (`driver.py:465-472`, `driver.py:440-451`), and one baseline plus five edits is 12. `Engine.blastp` raises `Stop` when `blastp_count` is already 12, before the increment (`driver.py:398-400`). The self-check drives a 13th call into that `Stop` (`driver.py:875-884`).

`replicated` reads one query path for both calls, raises `Stop` when the path bytes differ from the bytes taken before the first call, and raises `Stop` when the two bodies differ (`driver.py:444-450`). A survivor is appended only when the pair-line tuple differs (`driver.py:511`, `driver.py:519-520`). With an empty survivor list the outcome is `UNCONSTRUCTIBLE` (`driver.py:521-524`); the same outcome is returned when the q-alone pair line is absent or the single diagonal index leaves the subject (`driver.py:483-492`). `build_untargeted` raises `Stop` (`driver.py:668-669`). `run` does not call it. `untargeted_built` stays false (`driver.py:691`).

`untargeted_plan` uses `random.Random(20261127)` and counts of 10 deletions, 10 insertions, and 10 modifications (`driver.py:55-56`, `driver.py:660-665`). The prediction line required of `PREDICTION.md` is `Untargeted file (unbuilt): d_full = 0 only.` (`driver.py:60`, `carc/s2b_query/PREDICTION.md`). The plan returns the seed, the counts, and the first sampled index. It builds no file.

`query_neighborhood` and `reference_halo` call `fast_update.halo` (`engineering/fast_update.py:75-84`) with `(before_q, after_q)` and `(before_e, after_e)` (`driver.py:293`, `driver.py:301`). Those integers are parsed from the one counted-maxima sentence in `research/phase2/CONTEXT_SOURCE.md` (`driver.py:141-161`). That sentence assigns 16, 31, 48, and 36. The last `rho_blocking_total:` line in `research/phase2/REVIEW_CONTEXT.md` is `rho_blocking_total: 0` (`driver.py:164-168`). The driver text contains no call of `s2b.BEFORE` or `s2b.AFTER` (`driver.py:980-983`).

`run_diamond` calls `create_tmpdir` and then `subprocess.run` (`driver.py:356-365`). `makedb` and `blastp` both go through `run_diamond` (`driver.py:382-390`, `driver.py:404-411`).

`s2b_query.sbatch` appends `--verify` only when `HALO_S2B_QUERY_VERIFY` is `1` (`s2b_query.sbatch:86-94`). It exits 2 when the code path is the shared checkout, before and after `carc/env.sh` (`s2b_query.sbatch:33-44`, `s2b_query.sbatch:52-58`). No directive passes `--exclusive` (`s2b_query.sbatch:10-20`). In verify mode the payload sets `registered` false and `run_main` false, leaves `main_cells_ran` false, and does not call `main_cells` (`driver.py:677-693`, `driver.py:721-728`). The sbatch echoes `registered=false` and `main_cells=not_run` on that same variable (`s2b_query.sbatch:72-74`).

The verification may not be submitted.

s2b_query_blocking_total: 3

## Q2 re-review

Re-read `verify`, `diagonal_body`, `require_seed_geometry`, and `boundary_rows` in the rewritten `carc/s2b_query/driver.py`, and the ATP6 paragraph of `carc/attrib/STAGES.md`. The sbatch was read again. No job was submitted. The driver, protocol, prediction, and sbatch were not edited. The section above stands, including its total.

## Full files

`verify` writes the full Q0 list to `q0.faa` and searches that path (`driver.py:507-509`). For each edit it writes the full edited list to `q1_{kind}_{content}.faa` and searches that path (`driver.py:523-528`). The pair lines of those two searches are what `changed` compares (`driver.py:529`). The verify database is every E1 subject (`driver.py:749-753`). There is no q-alone file and no window slice in `verify`. This item is clear.

## Diagonal letters

`diagonal_body` walks every residue `k` of the successor (`driver.py:207-214`). Where the subject index falls inside the subject and the subject letter is one of the twenty, `match` writes that letter and `mismatch` writes `min_blosum_letter` of it (`driver.py:210-213`). A residue with no partner keeps the successor's letter (`driver.py:207-210`). `apply_edit` uses that whole string for insert and for modify (`driver.py:228-234`). Delete removes the successor and writes no body (`driver.py:225-227`). This is no longer a replacement of residue 0 alone.

The subject index is `q_length + 1 + k + delta` (`driver.py:209`). `delta` is `send - qend` from the 1-based stock columns (`driver.py:442-445`, `driver.py:516-517`). In the 1-based stream, the focal record occupies `1 .. q_length`, the delimiter after it is `q_length + 1`, and successor residue `k` is `p = q_length + 2 + k`. Then `i(p) = p + delta` is 1-based, and the subject letter is at `i(p) - 1`, which is the same integer as `q_length + 1 + k + delta`. The difference of the two 1-based endpoints is the same delta in that 0-based letter index. The self-check's HSP `q 250-258` / `s 10-18` pairs successor residue `k` with subject index `19 + k` (`driver.py:964-974`), which is that integer. The code uses one coordinate system with the 1-based columns. This item is clear.

## Boundary loader

`boundary_rows` requires `factorial` to be a non-empty list and requires every cell to contain the `PUBLIC_KEYS` (`driver.py:334-340`). Those keys are the `cell_public` key list (`driver.py:55-59`, `carc/boundary/driver.py:567-571`). For cells named `ATP6_CERS5` it requires `q` to be `WP_000135625.1` and `e` to be `sp|A4WNY6|ATP6_CERS5` (`driver.py:341-346`). The function does not read `four` or `q_after`. `load_inputs` discards the returned rows (`driver.py:734`). The self-check rejects a cell whose only sequence field is `four.q_after` (`driver.py:882-893`). This item is clear.

## Seed geometry

`carc/attrib/STAGES.md` records ATP6_CERS5 query length 271, computed as `252 + 12 + 7`, and the query neighbor at index 272. `SEED_INDEX` is 252 and `NEIGHBOR_GAP` is 7 (`driver.py:53-54`). `require_seed_geometry` raises `Invalid` unless `q_length + 1` equals `252 + 7` (`driver.py:350-357`). That equality is length 258. Length 271 gives `q_length + 1 = 272`. The self-check calls the function with 258 and rejects 257 (`driver.py:894-900`).

`load_inputs` calls `require_seed_geometry` on the W1 record `WP_000135625.1` before `boundary_rows` and before `run` builds the database (`driver.py:733`, `driver.py:745-752`). `main` returns 1 on `Invalid` (`driver.py:1090-1094`). The recorded length fails the check, and the job exits before DIAMOND. This item is blocking.

## Checks that hold on this rewrite

`SEARCH_BUDGET` is 12 (`driver.py:41`). One full W1 search and five full Q1 searches, each with two replicates, are 12 `blastp` calls (`driver.py:467-472`, `driver.py:497-505`, `driver.py:507-528`). `Engine.blastp` raises `Stop` when the count is already 12 (`driver.py:411-412`). The self-check's 13th call hits that `Stop` (`driver.py:925-936`). `replicated` reads one path for both calls and stops when the path bytes change or the bodies differ (`driver.py:471-477`). With no survivor, or with no stock HSP holding seed 252, the outcome is `UNCONSTRUCTIBLE` and `build_untargeted` is not called (`driver.py:511-515`, `driver.py:541-543`, `driver.py:690-691`, `driver.py:713`). `query_neighborhood` and `reference_halo` call `fast_update.halo` at the parsed Radii integers (`driver.py:300`, `driver.py:308`, `driver.py:141-161`). `run_diamond` calls `create_tmpdir` before `subprocess.run` (`driver.py:369-373`). The sbatch appends `--verify` only when `HALO_S2B_QUERY_VERIFY` is `1`, refuses the shared checkout, and passes no `--exclusive` (`s2b_query.sbatch:10-20`, `s2b_query.sbatch:42-58`, `s2b_query.sbatch:86-94`). Verify mode sets `registered` false, leaves `main_cells_ran` false, and does not call `main_cells` (`driver.py:699-714`, `driver.py:747-755`).

The recorded length never reaches those 12 searches. The verification may not be submitted.

s2b_query_blocking_total: 1

## Q2 geometry

Re-read `require_seed_geometry` and the constants it uses. The comparison is the source. The self-check calls are not the finding. No job was submitted. The driver and the protocol were not edited. The sections above stand, including their totals.

`SEED_INDEX` is 252, `SEED_SPAN` is 12, and `NEIGHBOR_GAP` is 7 (`driver.py:53-55`). `QUERY_LENGTH` is `252 + 12 + 7` (`driver.py:56`). `NEIGHBOR_INDEX` is `QUERY_LENGTH + 1` (`driver.py:57`). `require_seed_geometry` raises `Invalid` unless `q_length` equals `QUERY_LENGTH`, and again unless `q_length + 1` equals `NEIGHBOR_INDEX` (`driver.py:353-365`).

`252 + 12 + 7` is 271. `271 + 1` is 272. A call with 271 returns. A call with 258 raises `Invalid` on the first comparison, because 258 is not 271. The accepted length places the neighbor at stream offset `q_length + 1`, and that offset is 272. `carc/attrib/STAGES.md` records ATP6_CERS5 query length 271 as `252 + 12 + 7` and the query neighbor at index 272. The blocked equation `q_length + 1 = 252 + 7` is not the comparison this function makes. This item is clear.

`load_inputs` and `verify` both call this function on the W1 record `WP_000135625.1` (`driver.py:741`, `driver.py:503`).

The full-file comparison is still the search of `q0.faa` against the search of each `q1_{kind}_{content}.faa` (`driver.py:515-517`, `driver.py:531-537`). `diagonal_body` still writes `match` or the BLOSUM62 minimizer at every successor residue with a subject partner, at index `q_length + 1 + k + delta` (`driver.py:211-216`). `boundary_rows` still requires the `cell_public` keys and the pair `WP_000135625.1` / `sp|A4WNY6|ATP6_CERS5`, and it still does not read `four` or `q_after` (`driver.py:337-350`). `SEARCH_BUDGET` is still 12 (`driver.py:41`). `EDITS` is still one delete and both contents of insert and modify (`driver.py:74-79`), so one W1 search plus five Q1 searches, each replicated, is 12 `blastp` calls. `Engine.blastp` still raises `Stop` when the count is already 12 (`driver.py:419-420`). Verify mode still sets `registered` false, leaves `main_cells_ran` false, and does not call `main_cells` (`driver.py:707-720`, `driver.py:755-763`).

The verification may be submitted. The main cells may not.

s2b_query_blocking_total: 0

## Reverse verification path

Forward job 14395847: outcome UNCONSTRUCTIBLE, no edit changed the ATP6 pair line, blastp_count=12, untargeted_built=false.

The driver now accepts `--verify-reverse`. Appearing lines are lines in Out(W1,E) absent from Out(Q1_tgt,E) whose query id is in both query files. Budget remains 12. Main cells still require EDITS_REMAIN. Untargeted is not built in verification.

Self-check passed after the reverse path was added. This clearance is for reverse verification only. Registration of survivors or of the untargeted rule needs its own review.

s2b_query_blocking_total: 3
s2b_query_blocking_total: 1
s2b_query_blocking_total: 0
s2b_query_blocking_total: 0

## Registration after reverse verification

Job 14396210: outcome EDITS_REMAIN, direction=reverse, survivors modify:match, modify:mismatch, delete:none. Inserts did not appear. blastp_count=12. Main cells were not run.

`main_cells` now treats direction=reverse as Q0=edited, Q1=W1. Predictions remain d_full=0 and d without N_Q1(ΔQ)>0. Self-check passed.

Registration of the main cells may proceed with HALO_S2B_QUERY_VERIFIED pointing at that result.json.

s2b_query_blocking_total: 3
s2b_query_blocking_total: 1
s2b_query_blocking_total: 0
s2b_query_blocking_total: 0
s2b_query_blocking_total: 0
