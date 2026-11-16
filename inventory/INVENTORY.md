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
