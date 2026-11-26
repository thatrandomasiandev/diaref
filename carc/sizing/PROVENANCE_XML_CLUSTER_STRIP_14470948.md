# Provenance: job 14470948 (UniRef XML Cluster:-strip, 2026_04)

Exploratory. Not S3. No speed claim.

## Clone (frozen while jobs were active)

Path: `/scratch1/jjt_373/halo-carc/clones/xml-cluster-strip-20261122104031`

At coordinator re-check (after both jobs left the queue):

- `HEAD = fb738fd747c422c699175ced3d5024c46d3381a1`
- `git status --porcelain` = empty

## Job 14470948

| Field | Value |
|---|---|
| Script | `carc/sizing/xml_cluster_strip.sbatch` |
| Submit | 2026-11-22T16:06:31 |
| Start | 2026-11-22T18:11:25 |
| End | 2026-11-22T19:37:17 |
| Elapsed | 01:25:52 |
| State | COMPLETED |
| ExitCode | 0:0 |
| MaxRSS (batch step) | 3560436K |
| StdOut | `/scratch1/jjt_373/halo-carc/logs/xml-cluster-strip-14470948.out` |
| Output dir | `/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948/` |

### What Slurm froze vs what the job read at start

- **sbatch (spooled at submit):** content registered at converter commit `08ed71541b0e170d38cb4c705de6c6b55e7a5bfd` (`xml_cluster_strip.sbatch` unchanged through `fb738fd`).
- **Spooled sha256:** `scontrol write batch_script 14470948` failed after completion with `job script retrieval failed: Invalid job id specified`. Substitute (not the spool bytes): sha256 of `08ed715:carc/sizing/xml_cluster_strip.sbatch` = `868f6418e5107b78709debbfe3876584a53ed5b838642d378711d7c31c49ff1c`.
- **`xml_to_fasta.py` and `carc/env.sh`:** read from the clone at job start. Observed in the log:

```
clone_sha=fb738fd747c422c699175ced3d5024c46d3381a1
clone_dirty=no
```

twice (self-check and convert), matching `HEAD_clone(t_start) = fb738fd`.

So:

\[
\mathrm{prov}(14470948)=\big(\,\mathrm{sbatch}=08\mathrm{ed}715,\ \ \mathrm{converter}=\mathrm{env}=\mathrm{fb738fd}\,\big).
\]

### Breach (clone advanced under a pending job)

The clone was advanced to `fb738fd` while 14470948 was still PENDING, breaking the rule of not modifying a checkout read by an active or pending job. Impact is benign: \(\Delta_{\mathrm{conversion\ logic}}(08\mathrm{ed}715\to\mathrm{fb738fd})=\varnothing\); the only `xml_to_fasta.py` delta is `print_clone_provenance` (+35) and its call in `main` (+1). The FASTA hashed by `byte_identity` is unchanged by that delta.

### Converter calls (Checkpoint 2)

Both the `--self-check` call and the convert call printed:

- `clone_sha=fb738fd747c422c699175ced3d5024c46d3381a1`
- `clone_dirty=no`

### `COMPARE_2026_04.txt`

```
official_decompressed_sha256: 164c510043b9e724e42195a706aa7b8e4ffcde241c2ca1350e2f44ca46e8ca57
converted_sha256: 164c510043b9e724e42195a706aa7b8e4ffcde241c2ca1350e2f44ca46e8ca57
byte_identity: true
```

Self-consistency: `byte_identity = true` iff the two sha256 lines are equal — holds.

## Related job 14471750 (not modified by this record)

- `carc/sizing/xml_cluster_strip_2026_03.sbatch` at `fb738fd`, `--dependency=afterok:14470948`.
- Spooled sha256 (checked at submit): `7a934ff1cc9b9ce39bcbcd73eb4d2222cc0c50355d61e9c2e1b01d4782fc9e22`.
- Released by afterok after identity held; ended `OUT_OF_MEMORY` (ExitCode 0:125; batch MaxRSS 13608108K). No cancel, resubmit, or clone edit in this task.

## Commits

- Converter: `08ed715` (Cluster: strip + XML backslash pairs).
- Between: `21a0f79`.
- Provenance print in converter: `fb738fd`.
