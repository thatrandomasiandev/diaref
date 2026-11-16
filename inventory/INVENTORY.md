# Working-file inventory (read-only; nothing deleted)

Generated at commit `349c584`. Full per-file list with SHA-256: `working_files.json`.

## Registrations

| Folder | Registration commit |
|---|---|
| `pilots/pilot1_halo` | `8356043` |
| `pilots/pilot4_cross_release` | `2c3413f` |
| `pilots/pilot4b_two_axis` | `1c2fd64` |
| `pilots/pilot4c_query_axis` | `dee17be` |
| `pilots/pilot4e_query_halo_sufficiency` | `a3d8186` |
| `pilots/pilot4d_delta_plus` | `f53bcd0` |
| `benchmark` | `997aa81` |

## By folder

| Folder | Files | GB |
|---|---|---|
| `benchmark/work` | 62 | 2.50 |
| `engineering/work_baseline_check` | 2 | 0.30 |
| `engineering/work_cli_smoke` | 10 | 0.15 |
| `engineering/work_equivalence` | 20 | 0.45 |
| `engineering/work_profile_1` | 9 | 0.15 |
| `engineering/work_profile_2` | 9 | 0.15 |
| `paper/main.aux` | 1 | 0.00 |
| `paper/main.bbl` | 1 | 0.00 |
| `paper/main.blg` | 1 | 0.00 |
| `paper/main.fdb_latexmk` | 1 | 0.00 |
| `paper/main.fls` | 1 | 0.00 |
| `paper/main.log` | 1 | 0.00 |
| `paper/main.out` | 1 | 0.00 |
| `paper/main.pdf` | 1 | 0.00 |
| `pilots/pilot1_halo` | 426 | 1.21 |
| `pilots/pilot4_cross_release` | 58 | 1.76 |
| `pilots/pilot4b_two_axis` | 79 | 2.06 |
| `pilots/pilot4c_query_axis` | 16 | 0.62 |
| `pilots/pilot4d_delta_plus` | 15 | 1.37 |
| `pilots/pilot4e_query_halo_sufficiency` | 21 | 0.63 |

## By class

| Class | Files | GB | How to reproduce |
|---|---|---|---|
| build_tree | 381 | 0.03 | fetch_inputs.sh |
| built_binary | 2 | 0.02 | fetch_inputs.sh: build DIAMOND tag v2.2.5 (source commit 6dc5717) |
| derived_database | 69 | 5.99 | rerun the folder's registered runner (database md5s recorded in results) |
| derived_fasta_or_manifest | 115 | 4.50 | rerun the folder's registered runner (deterministic construction) |
| downloaded_input | 3 | 0.19 | pilots/pilot1_halo/fetch_inputs.sh or pilot4_cross_release/fetch_old.sh (md5-checked) |
| evidence_metadata | 31 | 0.02 | keep |
| other | 7 | 0.00 | inspect before deleting |
| search_output_evidence | 127 | 0.62 | rerun registered runner; searches were shown deterministic (S = S') |

**Total ignored working data: 11.36 GB.**

## Cleanup (2026-11-16; appended, original inventory unchanged)

Script: `cleanup.py`. Full record: `cleanup_record.json` (every deleted path, bytes, inventory SHA-256),
dry run: `cleanup_dry_run.json`.

- **Deletion set:** inventory classes `derived_database` and `derived_fasta_or_manifest`, minus protected files.
  Each file was checked before deletion: not a symlink, resolved path inside an allowed working directory
  (`pilots/*/work`, `engineering/work*`, `benchmark/work`), and current SHA-256 equal to the inventory.
  Files were deleted one by one; no directory was removed.
- **Deleted:** 183 files, **10,488,750,169 bytes** (10.49 GB). **Skipped:** none (no mismatches, no symlinks, none missing).
- **Protected beyond the class rule:** `pilots/pilot4b_two_axis/work/q1000.faa` (md5 `73885735…`). Registered
  runners for pilots 4c/4d/4e and the benchmark read it directly. Downloaded inputs, the DIAMOND binary and build
  tree, search outputs (`.m8`), logs, diagnostics, results, protocols, runners, tests and this inventory were not
  candidates.
- **Free space:** 17.96 GB before → 21.54 GB after (+3.58 GB), less than the 10.49 GB of file data removed.
  *(Corrected 2026-11-16.)* Time Machine local snapshots of `/` were present at cleanup time and are a
  **possible** explanation, because snapshots can keep deleted blocks allocated. The checks performed (one
  `tmutil listlocalsnapshots` listing and two free-space readings) **do not establish the cause.** Other APFS
  accounting effects weren't ruled out. The snapshots were not touched.
- **Remaining ignored working data:** ≈ 0.6 GB of search outputs and metadata in work dirs, plus the inputs
  (≈ 0.2 GB) and the DIAMOND build tree.
- **To regenerate a deleted file:** *(corrected 2026-11-16)* "rerun the registered runner" was too loose.
  Several runners require an empty work directory, some would overwrite preserved outputs in place, and some have
  hard-coded paths. Exact commands, dependencies, hazards, and **where checksum equality is and isn't
  established** are in `REGENERATION.md`.
