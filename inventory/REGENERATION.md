# Regenerating deleted working files

The frozen runners are **not modified**. These instructions work around them. Run every command from the
project root, `/Users/joshuaterranova/Desktop/Continuation to TARE`.

## Shared dependencies (all kept, not deleted)
| Dependency | Path | Identity |
|---|---|---|
| DIAMOND 2.2.5 (source commit `6dc5717`) | `pilots/pilot1_halo/inputs/diamond` | md5 `f2671a9f9a3ab3e42c8e65bea223212b` (this Mac's build) |
| Swiss-Prot 2026_03 | `pilots/pilot1_halo/inputs/uniprot_sprot_2026_03.fasta.gz` | md5 `bc9d398533e6df582b563c6c03093bd0` |
| Swiss-Prot 2026_01 | `pilots/pilot1_halo/inputs/uniprot_sprot_2026_01.fasta.gz` | md5 `5245b19456d9a063b13c46602269bc5f` |
| Query genome | `pilots/pilot1_halo/inputs/GCF_002853805.1_protein.faa.gz` | md5 `b170d133266427c46d87d99284e1fda3` |
| Pilot 4b query file Q (protected) | `pilots/pilot4b_two_axis/work/q1000.faa` | md5 `73885735a402007a416ddcc7ef8b694a` |
| Pilot 4b cache and stock (kept) | `pilots/pilot4b_two_axis/work/S_old.m8`, `S_new.m8` | md5 `8464ceb4…`, `f113f1e4…` |

If the inputs are missing: `bash pilots/pilot1_halo/fetch_inputs.sh` and
`bash pilots/pilot4_cross_release/fetch_old.sh` (both md5-checked). The DIAMOND build from source
has only been done on this Mac; whether its binary md5 matches on other machines or toolchains
is **not established**.

## Hazards in the frozen runners
| Runner | Hazard | Safe usage |
|---|---|---|
| `pilots/pilot1_halo/halo_pilot1.py` | No empty-directory check. In its default `work/`, it **overwrites preserved outputs** (`A.m8` …, `pilot1.json`) and silently reuses any existing `.dmnd` | Always pass a new `--work` |
| `pilots/pilot4_cross_release/cross_release_pilot4.py` | Same: overwrites in place and reuses existing `full_*.faa` | Always pass a new `--work` |
| `pilots/pilot4_cross_release/exploratory_query_halo.py` | Work dir hard-coded to `pilot4_cross_release/work`. It needs that dir's `P_rep`/`P48_rep` databases, **which were deleted** | Not rerunnable as is. Would require regenerating pilot 4 *in place*, which would overwrite pilot 4's preserved outputs. Treat its committed result as the record |
| `pilots/pilot4b_two_axis/two_axis_pilot4b.py`, `pilot4c…`, `pilot4d…`, `pilot4e…` | Refuse a non-empty work dir (their defaults hold preserved outputs) | Pass a new, empty `--work` |
| 4c, 4d, 4e, benchmark | Read Q from `pilots/pilot4b_two_axis/work/q1000.faa` (fixed path) | Keep that file (it is protected) |
| `benchmark/run_benchmark.py` | `benchmark/work` hard-coded, must be empty, no `--work` option; it holds preserved outputs | Run from a separate copy (below) |
| `engineering/equivalence.py` | `engineering/work_equivalence` hard-coded and **recursively deleted at start** | Run from a separate copy (below) |
| `engineering/profile_4b.py` | Has `--work`; reads 4b's kept `q1000.faa`, `S_old.m8`, `S_new.m8` | Pass a new `--work` |

## Commands
```bash
# Pilot 1 (frozen 8356043)
python3 -I pilots/pilot1_halo/halo_pilot1.py --work regen/pilot1
# Pilot 4 (frozen 2c3413f)
python3 -I pilots/pilot4_cross_release/cross_release_pilot4.py --work regen/pilot4
# Pilot 4b (frozen 1c2fd64)
python3 -I pilots/pilot4b_two_axis/two_axis_pilot4b.py --work regen/pilot4b
# Pilot 4c (dee17be), 4e (a3d8186), 4d (f53bcd0)
python3 -I pilots/pilot4c_query_axis/query_axis_pilot4c.py --work regen/pilot4c
python3 -I pilots/pilot4e_query_halo_sufficiency/query_halo_sufficiency_pilot4e.py --work regen/pilot4e
python3 -I pilots/pilot4d_delta_plus/delta_plus_pilot4d.py --work regen/pilot4d
# Engineering profile
python3 -I engineering/profile_4b.py --work regen/profile
```
For the **benchmark** or **equivalence.py**, use a copy so that the hard-coded directories are empty and
nothing preserved is deleted:
```bash
C=$(mktemp -d)/tare-copy
git worktree add "$C" HEAD
mkdir -p "$C/pilots/pilot1_halo" "$C/pilots/pilot4b_two_axis/work"
ln -s "$PWD/pilots/pilot1_halo/inputs" "$C/pilots/pilot1_halo/inputs"
cp pilots/pilot4b_two_axis/work/{q1000.faa,S_old.m8,S_new.m8} "$C/pilots/pilot4b_two_axis/work/"
cp pilots/pilot4b_two_axis/results/query_indices.json "$C/pilots/pilot4b_two_axis/results/" 2>/dev/null || true
(cd "$C" && python3 -I engineering/equivalence.py)      # or: python3 -I benchmark/run_benchmark.py
```
(`regen/` is git-ignored. These commands are documented from the runners' code and were **not executed** as part of this write-up.)

## Where checksum equality is established, and where it isn't
"Established" means the same checksum was produced by independent builds or runs, recorded in
committed results, on this Mac with this DIAMOND binary.
| Artifact | Status | Evidence |
|---|---|---|
| Full 2026_03 `.dmnd` | **Established**: md5 `efb59b8b…` | Built separately in pilots 1, 4b, 4c, 4d, 4e and the baseline check (from FASTA written by Python and from the `.gz` directly), and matches v1's recorded md5 |
| Stock output of 4b's Q vs 2026_03 | **Established**: md5 `f113f1e4…` | Pilots 4b (S_new, S_new2), 4c, 4d, 4e, and all 5 benchmark F arms |
| Pilot 1 stock output (300 queries) | **Established**: md5 `9bb21f27…` | A = A2, and equal to TARE v1's recorded md5 |
| Pilot 4b arm P subset FASTAs (`P_disc/P_q/P_rep.faa`) | **Established** (byte-identical) | Frozen path vs optimized path, with and without the manifest (`engineering/results/equivalence.json`) |
| Generated query files (`q1000.faa`, `q300.faa`, `q_regen.faa`) | **Established** where an md5 was checked: 4b's Q `73885735…` regenerated by 4c, 4d, 4e | Pilot 1's `q300.faa` and pilot 4's `q1000.faa` md5s are recorded but were not regenerated |
| Full 2026_01 `.dmnd` | **Not established**: built in pilots 4 and 4b, md5 not recorded | Verify via search outputs instead |
| Subset `.dmnd` files (halo, replay, discovery, E₁) | **Not established**: single builds, md5 mostly unrecorded (pilot 1 recorded `db_md5` once per arm) | Verify via search outputs |
| Old-release manifests | **Not established**: sizes identical across 6 builds (48,268,983 bytes), checksums not compared | Verify by `load_manifest` validation plus equal update output |
| Search outputs other than the two stock files above (replays, discovery, N/R arms, S_old) | **Not established across runs** (most were single runs) | Within-run determinism was shown for stock searches only |
| Run JSONs | Never checksum-reproducible (they contain timings and timestamps) | Compare outcome and counts, not bytes |
