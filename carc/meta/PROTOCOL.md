# Schema-2 qualification

The commit that adds `carc/meta/REGISTERED.json` freezes this protocol. As of that commit the unit file has not been executed and no qualification job has been submitted. A run that exits because `REGISTERED.json` is missing is neither a pass nor a failure of the update. A passing `result.json` from the registered job is the qualification. Do not run it on the Mac. The review in `research/perf/META_V2_REVIEW.md` is not a test result.

Schema 1 remains the qualified index. This protocol does not edit it. Frontier and grouping are absent. The run is one full-selection `meta_update`. It is not a speedup and it is not a \(3\times\) claim.

## What a pass does not mean

A pass says that, on the cases below, schema 2 produced the same records, identities, and lengths as `read_fasta_fast` and `contract.entry_hash`, the same \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\) as `ri_format.select_sets`, and that one full-selection update published the qualified m8, the three subset FASTAs, tripwire 0, and a marker `load_completed` accepts.

It does not say the schema-2 file bytes equal the schema-1 next index. Those bytes are not compared. Logical \(n\) and the identity list are. Lengths are compared with them, because `select_sets` reads that array too.

It does not discharge O1, O8, or the undischarged global-dependency part of O6. O1 stays open. O8 stays supported by finite tests only. Ranking remains off because the caller passes \(\theta_{nr}\). The 575,748 new-release digests stay inside scan. That hash is unmeasured. It is not a saving. Native code is not in this prototype.

## Phase A

Phase A stops, keeps the directory, and does not start Phase B if any check below fails. A mismatch is the result. Do not edit the counts after the first Phase A attempt.

`python3 -I halo/test_meta_v2.py` must exit 0. The file does not start DIAMOND. It covers a gzip buffer against `read_fasta_fast` and `contract.entry_hash`; a header whose first delimiter is in `contract.ID_DELIMITERS`; an interior newline; a missing final newline; a kept CR; empty records; a duplicate identifier before a duplicate digest; a duplicate digest; bad magic; a truncated body; trailing bytes; a header/body hash mismatch; a stale source hash; a wrong `n`; a pin mismatch; a schema integer other than 2; `HRIDX001` refused, including by the unchanged schema-1 loader on an `HRIDX002` file; an interrupted short file that is not renamed; and `select_sets` on a loaded schema-2 index against `select_sets` on a schema-1 `ReleaseIndex` built from the same arrays, for one hand-built pair, comparing \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\).

Then the W1 logical compare, in process, with no DIAMOND:

- Build a schema-2 index from the bytes of Swiss-Prot 2026_01. That build is setup. Its wall is `setup_s`, measured apart from `T_complete`. The qualified reparse that follows is not part of `setup_s` and not part of `T_complete`.
- Parse that same buffer with `parse_captured` and compare records, identities, and lengths to `read_fasta_fast` plus `contract.entry_hash`. \(n = 574627\).
- Read the new release once, outside the update, and compare the same three arrays to the qualified parser. \(n = 575748\).
- Call `ri_format.select_sets` on the loaded schema-2 old index and on a schema-1 `ReleaseIndex` built from the qualified old arrays, using the qualified new identities and lengths. Require equal \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\), and the pair identity below.

| Quantity | Required value |
|---|---:|
| \(\|\Delta\|\) | 10239 |
| \(\|R\|\) | 9118 |
| \(\|N_{\mathrm{rec}}\|\) | 16855 |
| `sigma_calls` | 1131018 |

The counts identify this pair. They are not a new measurement of selection. Set equality is the check. The counts are not a substitute for the sets.

## Phase B

Only after Phase A has passed. Same node, \(\theta_{nr}\), production binary SHA-256 prefix `598df3d1`.

One `meta_update` call. Full selection only. The old index is the schema-2 file from Phase A. It is not rebuilt inside the update.

Required:

- status `PUBLISHED`, tripwire 0, and `load_completed` accepting the marker;
- m8 SHA-256 `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`, and those bytes equal to the qualified indexed m8;
- byte equality of `P_disc.faa`, `P_q.faa`, and `P_rep.faa` with the qualified indexed update;
- logical \(n\) and the identity list of the published schema-2 index equal to the qualified schema-1 next index, along with the lengths;
- `sigma_calls` 1131018, `new_entry_hash` 575748, `query_entry_hash` 0, and `old_release_parsed` false.

The published schema-2 bytes are not compared to the schema-1 file. A difference in size is recorded and is not a failure.

`selection` and frontier fields are absent from the status. Grouping is absent.

## Clocks

Record separately:

- `setup_s`: the driver's read of the old release plus `build_schema2`. Outside `meta_update`.
- `T_complete`: the outer wall of `meta_update.update`, from the work directory through `status.json`.
- `total_s`: inside the update, stopping before `status.json`.
- `T_metadata`: the sum of the `load`, `scan`, `selection`, and `publish` stages.

The label on these clocks is `exploratory_single_run`. None of them is a pass condition. None of them is a speedup. Do not divide a qualified wall by `T_metadata` or by `T_complete`.

## Inputs

| File | md5 |
|---|---|
| Swiss-Prot 2026_01 | `5245b19456d9a063b13c46602269bc5f` |
| Swiss-Prot 2026_03 | `bc9d398533e6df582b563c6c03093bd0` |
| `q1000.faa` | `73885735a402007a416ddcc7ef8b694a` |

The cache is the \(\theta_{nr}\) W1 cache, with `reference_sha256` and `reference_n` 574627. The binary is the production binary. No diagnostic binary. The schema-1 old index is not loaded.

## Frozen hashes that must match before Phase A

From `carc/bench/PROTOCOL.md`, the same list as `carc/frontier/PROTOCOL.md`. The runner recomputes them. A difference stops the job before Phase A.

| File | SHA-256 |
|---|---|
| `halo/contract.py` | `9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab` |
| `halo/update.py` | `b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |

Also hash, and write into the result, without treating them as frozen in this draft: `halo/meta_v2.py`, `halo/meta_update.py`, `halo/test_meta_v2.py`, `halo/ri_format.py`, `halo/ri_update.py`, `carc/meta/qualify.py`, `carc/jobs/meta_v2.sbatch`, `research/perf/META_V2.md`, and this protocol. The registration commit that later authorizes a run stores those hashes, and `sha256(inspect.getsource(ri_format.select_sets))`, in a new `REGISTERED.json`. That file is a JSON object whose `label` is `REGISTERED_QUALIFICATION`. Without the file, or without that label, `qualify.py` exits 2 and writes nothing. This draft does not embed that function digest. Hashing `ri_format.py` is not a substitute for it.

Do not monkeypatch `read_fasta_fast`, `entry_hash`, `sigma`, `check_records`, or `diamond_id` during Phase A or Phase B. A source pin that does not match is a load refusal.

## Resources, when a run is separately authorized

One non-exclusive EPYC 7513, `--constraint=epyc-7513`, 8 CPUs, 16 GB, 60 minutes, account `biyik_1165`, partition `main`. Output under `/scratch1/jjt_373/halo-carc/exploratory/meta-v2-<jobid>/`.

The binary and the account match `carc/frontier/PROTOCOL.md`. The binary path is `${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond`.

Use a clone named by `HALO_META`. Abort if that path is `/scratch1/jjt_373/halo-carc/checkout`. Do not merge into, write into, or submit against the shared checkout. Do not write under `experiments/`. Do not edit `carc/bench`, `carc/nr`, `carc/batch`, `carc/osuite`, `carc/ri`, or `carc/replay`.

## Stopping

Stop on the first failed equality, nonzero tripwire, refusal, DIAMOND failure, hash mismatch, or count mismatch. Keep the directory. Do not retry, redraw, or drop a case. A Phase A failure does not start Phase B. An infrastructure failure is kept and is not repaired inside the same job.
