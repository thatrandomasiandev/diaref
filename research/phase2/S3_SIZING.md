# S3 sizing

## Z1 sizing round, 2026-11-20

This section is the sizing record for the current round. It supersedes the older
withdrawn-probe plan below without deleting that history. This round does not
submit jobs, does not download UniRef, does not run DIAMOND locally, and does not
start S3. The scripts are exploratory only. Durations in the sbatch files are
descriptive caps, not speed claims, not O1, and not S3.

### Fixed 2026_04 object

`carc/sizing/README.md` records the staged current FASTA at
`/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz`.
This round treats that path as the fixed UniRef50 2026_04 object. The driver
checks:

- bytes: `9182717121`
- md5: `0dd988dc772143255691f30c0fb9e396`
- release-note cluster count: `41,243,524`

The cluster count is not \(n\), not \(L\), and not \(|\Delta|\). \(n\) is the
FASTA record count. \(L\) is the sum of sequence letters with separators
excluded.

### Scripts written

`carc/sizing/list_uniref50_inner.sbatch` is one listing job. It streams the
same 2026_03 outer archive named by `carc/sizing/stream_uniref50_nested.sh`,
`uniref2026_03.tar.gz`, extracts only the nested tar stream `uniref50.tar`, and
writes the full inner listing to
`/scratch1/jjt_373/halo-carc/exploratory/uniref50-list-${SLURM_JOB_ID}/listing.tsv`.
The TSV columns are `name`, `size`, and `type`. The job does not extract a
FASTA, does not run `gzip -t` on a FASTA, and does not measure anything. It
exits 0 even when no member ends in `uniref50.fasta.gz`; it exits 2 only for
refusal, a missing archive, or tar/pipeline failure.

`carc/sizing/uniref50_2026_04.sbatch` is an array over the staged 2026_04 FASTA
only. It never reads 2026_03. Its output directory is
`/scratch1/jjt_373/halo-carc/exploratory/uniref50-2026-04-${SLURM_ARRAY_JOB_ID}`.
Every array task uses account `biyik_1165`, partition `main`, constraint
`epyc-7513`, non-exclusive, `--time=08:00:00`, and `--cpus-per-task=8`. The
job sets `HALO_SIZING` to the realpath clone and exits 2 if that realpath is
the shared checkout `/scratch1/jjt_373/halo-carc/checkout`.

Array map:

| Index | Label | Measurement |
|---:|---|---|
| 0 | A | Count \(n\) and \(L\) for UniRef50 2026_04. Identity is not required. |
| 1 | B | Gap census at `(16,32)` and at \(\rho_E=(48,36)\). Because the fixed `carc/gap/census` driver does not accept an arbitrary FASTA and radii, this task records that the full-file census was not run under the 8h cap and counts a declared prefix. |
| 2 | C | Halo-cost ratio \(|H|_{\rho_E}/|H|_{(16,32)}\), with records and letters per target, on the same declared prefix. The ratio is written only because both halos are computed on the same targets. |
| 3 | D0 | Single-block probe on \(L'=1\times10^9\) letters, `-b=1`. |
| 4 | D1 | Single-block probe on \(L'=2\times10^9\) letters, `-b=2`. |
| 5 | D2 | Single-block probe on \(L'=4\times10^9\) letters, `-b=4`. |
| 6 | D3 | Single-block probe on \(L'=8\times10^9\) letters, `-b=8`. |
| 7 | D4 | Single-block probe on \(L'=16\times10^9\) letters, `-b=16`. |

The D tasks use W1 at
`/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`,
the path recorded in `carc/mp/PROTOCOL.md`, and `theta_nr` from
`halo/contract.py` with only `-b` overwritten. The rule is
`-b >= L'/1e9`. The driver records wall time, `/usr/bin/time -v` MaxRSS for
`makedb` and `blastp`, and Slurm submit/start timestamps when `scontrol show
job` exposes them. \(L^\star = \max\{L' : \mathrm{MaxRSS}(L') \le
0.9\times256\times10^9\}\) is written only after all feasible rungs have
completed; otherwise it is `unmeasured`. The memory request is `240G` because a
request below `230400000000` bytes cannot observe that threshold. A `240G`
request may queue.

### Submitted 2026-11-20

Runtime commit `d21b989f076d7a01e60c06b7eafe1089468bbea3`. Isolated clone `/scratch1/jjt_373/halo-carc/clones/sizing-d21b989f076d7a01e60c06b7eafe1089468bbea3`. Shared checkout left at `0543582`. The listing time cap was raised from 4 h to 8 h before submit. Count, census, and ratio tasks were given 16 GB and 2 CPUs so they do not wait on the 240 GB probe.

| Job | What |
|---|---|
| `14432988` | Inner `uniref50.tar` listing only. No extract. |
| `14432989` | Array 0–2: \(n\), \(L\), prefix census, prefix halo-cost ratio. 16 GB, 2 CPUs, 8 h. |
| `14432990` | Array 3–7: single-block probes. **Cancelled before start** on 2026-11-21. Replaced by one rung at a time, beginning at \(10^9\) letters and 64 GB. |
| `14432989_1`, `14432989_2` | Prefix census and ratio. **Cancelled before start.** The full-file count replaces them. |
| `14433098` | First probe only: \(L'=10^9\), 64 GB, 2 CPUs, 8 h. Later rungs are not submitted. |
| `14433099` | Full-file gap census and halo-cost ratio. Counts only. 16 GB, 2 CPUs, 8 h. |

No \(n\), \(L\), census count, ratio, MaxRSS, or \(L^\star\) is filled in from these jobs yet.

### Unknown until jobs finish

The following are pending until the array tasks run: \(n\), \(L\), the prefix
gap counts, the prefix halo-cost ratio, the per-rung wall times, per-rung
MaxRSS, queue-wait timestamps, and \(L^\star\). This note does not invent any
of them.

### Release-pair rule

Job `14396152` failed because `uniref50.tar` had no member ending
`uniref50.fasta.gz`; this round does not invent that name. The listing job is
only a listing job. If `listing.tsv` shows a usable FASTA member, a later
extract may measure \(|\Delta^-|\), \(|\Delta^+|\), and the modified count by
record identity `(accession, SHA-256(sequence))`. This round does not extract.

If the listing shows no usable FASTA member, the alternative pair is UniRef50
2026_04 against the next UniProt release. The expected date is not in the local
release note.

This note records the UniRef50 pair 2026_03 and 2026_04 and the exploratory measurement that replaces the withdrawn memory probe. It is not a registered measurement. It is not the S3 speed campaign. No fresh proteome was run. Development-data exactness is not O1.

O1 is open. O8 is open. The global-dependency part of O6 is undischarged. Nothing below closes any of them. `--dbsize` does not select the algorithm.

## Objects

HEAD on 2026-11-19, `Content-Length` only, except the publisher md5 below.

| Object | URL | HEAD | Bytes |
|---|---|---|---|
| UniRef50 FASTA, current release | `https://ftp.uniprot.org/pub/databases/uniprot/uniref/uniref50/uniref50.fasta.gz` | 200 | 9182717121 |
| UniRef50 FASTA, release 2026_03 | `https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/release-2026_03/uniref/uniref50/uniref50.fasta.gz` | 404 | none |
| UniRef archive, release 2026_03 | `https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/release-2026_03/uniref/uniref2026_03.tar.gz` | 200 | 146491863897 |

The current file is release 2026_04. `current_release/knowledgebase/complete/reldate.txt` says UniProt Knowledgebase Release 2026_04 of 04-Nov-2026. The current `uniref50.release_note` says Release 2026_04, 04-Nov-2026. Its `Last-Modified` is Wed, 04 Nov 2026 18:00:00 GMT, the same timestamp as the FASTA HEAD. The current FASTA `Content-Length` seen earlier is 9182717121. Its cluster count in that note is 41,243,524.

The 2026_03 standalone FASTA URL 404s. The 2026_03 member comes from `uniref2026_03.tar.gz`. The metalink size of that archive is 146491863897, the same integer as the HEAD length. The publisher md5 of the whole tar is `acf1b0d68c432320a2b419836fba20be`. That md5 was not recomputed: the tar is streamed and not stored. Job `14379136` piped the archive into `extract_uniref50.py`. That script keeps an outer member only when the member's final path component is `uniref50.fasta.gz`. The outer listing has no such member. The job outcome is below.

## What is not L and not |Δ|

Release notes, opened as text before this staging job, not as sequences:

| Release | Note | Clusters |
|---|---|---|
| 2026_03 | `uniref50.release_note`, 02-Sep-2026 | 38,840,027 |
| 2026_04 | `uniref50.release_note`, 04-Nov-2026 | 41,243,524 |

The difference of those counts is 2,403,497. That difference is not \(|\Delta|\). A cluster count is not \(L\). \(L\) is the sum of sequence lengths with no separators. Those counts stay notes. The measurement script does not assign them to \(n\) or to \(L\).

## Quota recheck

Free space was rechecked before the download. For `/scratch1/jjt_373`, used was 1.525 TiB and the limit was 9.766 TiB, so free was 8.241 TiB at that display precision.

The authorized bound is

\[
3 \times \bigl(9.18 + 146.5 + 5 \times (9.18 + 146.5)\bigr)\ \mathrm{GB}.
\]

The product is 2802.24 GB, recorded as 2802 GB = 2.8 TB. Taking the displayed 8.241 TiB as exact, that is \(8.241 \times 2^{40} = 9.061075324502016 \times 10^{12}\) bytes, and 2802.24 GB is \(2.80224 \times 10^{12}\) bytes. 2.8 TB is below 8.241 TiB. The third displayed decimal does not close that gap.

That recheck is what allowed the download. Exploratory staging job `14379136` was submitted from `carc/sizing/download_uniref.sbatch`. This note does not submit another download.

## One check of job 14379136

One `ssh discovery` check, not repeated. `squeue` showed `14379136` in `R` on `b05-02` at elapsed `5:03`. `sacct` showed `RUNNING`, elapsed `00:05:07`, exit `0:0`.

The stage directory `/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/` existed. `STAGE.txt` (56 bytes) and both release-note files (311 bytes each) were present. `tar_members.txt` was absent. `uniref50_2026_03.fasta.gz` was absent. `uniref50_current.fasta.gz` was present at 9084461056 bytes, below Content-Length 9182717121, so the current download was still open. The listing showed no tar archive. The release notes were not opened. No checksum was read from the node.

\(n\), \(L\), \(|\Delta^-|\), \(|\Delta^+|\), the modified count, \(|\Delta|/n\), and the \(|\Delta^+_{\mathrm{rec}}|\) estimate were pending at that check. `carc/sizing/measure_uniref.sbatch` had not run. The identity section below is the definition the driver implements. The values are still pending.

A later read, while `14379136` was still running at 20 minutes, found the current file complete: `9182717121` bytes, md5 of those bytes `0dd988dc772143255691f30c0fb9e396`. That md5 is the digest of the download. The release note does not publish an md5. The current release note says UniRef50 release `2026_04`, 04-Nov-2026, 41,243,524 clusters. The 2026_03 release note, fetched from the previous-release path, says UniRef50 release `2026_03`, 02-Sep-2026, 38,840,027 clusters. Those cluster counts are not \(n\) and not \(L\). `uniref50_2026_03.fasta.gz` was not present yet. The tar member list was still empty. The 2026_03 archive md5 `acf1b0d68c432320a2b419836fba20be` remains the publisher value of the whole tar and was not recomputed.

`uniref50_2026_03.fasta.gz` was absent from that directory when job `14379136` exited 2. `carc/sizing/measure_uniref.py` exits 2 when that member is absent. The measure sbatch was not submitted. \(n\), \(L\), \(|\Delta^-|\), \(|\Delta^+|\), the modified count, \(|\Delta|/n\), the \(|\Delta^+_{\mathrm{rec}}|\) estimate, and \(L^{\star}\) are pending.

## Job 14379136 exited 2

Job `14379136` exited 2. The directory `/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/` stays in place. `tar_members.txt`, `STAGE.txt`, both release notes, and `uniref50_current.fasta.gz` stay there. The current file is 9182717121 bytes, md5 `0dd988dc772143255691f30c0fb9e396`. The logs `uniref-stage-14379136.out` and `uniref-stage-14379136.err` are not deleted. The nested extract below does not write into that directory and does not delete those files.

`tar_members.txt` lists three outer members: `uniref100.tar`, `uniref90.tar`, `uniref50.tar`. There is no outer member named `uniref50.fasta.gz`. The tar was not stored.

## Nested stream

`carc/sizing/stream_uniref50_nested.sh` is the extract. `carc/sizing/stream_uniref50_nested.sbatch` is the launch file. This note does not submit it. The sbatch does not call `measure_uniref.py` or `measure_uniref.sbatch`. `memory_probe.sbatch` stays withdrawn. `download_uniref.sbatch` and `extract_uniref50.py` are unchanged.

The output directory is `/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-${SLURM_JOB_ID}/`. The script downloads a new copy of the current FASTA and both release notes into that directory and checks the current file against 9182717121 bytes and md5 `0dd988dc772143255691f30c0fb9e396`. The 14379136 copy stays where it is.

The outer name `uniref50.tar` is the name in the outer listing. The inner member name is not known until the inner `tar -t` listing is written in the new directory. The script records the outer `tar -t` listing and the inner `tar -t` listing before it writes the fasta. It accepts the fasta only when the inner listing contains one member whose name ends in `uniref50.fasta.gz`. Any other inner listing exits 2. The script does not invent a member name. It does not store `uniref50.tar` or `uniref2026_03.tar.gz`.

The stream is `curl` of `uniref2026_03.tar.gz`, then `tar -xzO uniref50.tar`, then `tar -xO` of the inner member from that listing, into `uniref50_2026_03.fasta.gz`. After that write, the script runs `gzip -t` on the fasta.gz and records the exit code. A nonzero `gzip -t` exits 2 and does not start the measurement.

Free space was 8.229 TiB of 9.766 TiB when last read. The coordinator rechecks the bound 3*(9.18+146.5+5*(9.18+146.5)) GB ≈ 2.8 TB before submit.

Taking those displayed figures as exact, used space is \(9.766 - 8.229 = 1.537\) TiB, and free space is \(8.229 \times 2^{40} = 9047881184968.704\) bytes. The bound is 2802.24 GB, which is \(2.80224 \times 10^{12}\) bytes. 2.8 TB is below 8.229 TiB. That arithmetic is the last reading. It is not a `df` from the nested script. The sbatch exits 2 when its own comments do not contain the free-space sentence and the coordinator-recheck sentence. The job also aborts when `HALO_SIZING` realpath is `/scratch1/jjt_373/halo-carc/checkout`.

The identity, \(|\Delta| = |\Delta^-| + |\Delta^+|\) with \(n\) of the current file, the \(|\Delta^+_{\mathrm{rec}}|\) estimate, and the \(L'\) probe are unchanged. \(|\Delta^+_{\mathrm{rec}}|\) remains the `nrec.selection` estimate. It is not S2b's \(\Delta^+\). The probe remains prefixes of the current file, \(L' \in \{1, 2, 4, 8, 16\} \times 10^9\), with \(-b \ge L' / 10^9\), query W1, theta_nr with `-b` overwritten, `--mem=240G`, `--time=24:00:00`, and the \(L^{\star}\) cut at 230400000000 bytes. Those values stay pending. The measure sbatch was not submitted. No speed is compared. This is not O1. S3 does not start.

## Identity

A record identity is the pair (accession, SHA-256 of the sequence). For UniRef50, accession means the FASTA header's first whitespace-delimited token. That token is the cluster id, such as `UniRef50_P99999`. It is not a protein accession and it is not the `RepID` later in the header.

The sequence is the FASTA body with newline bytes removed, the same bytes as `engineering/fast_update.py` `read_fasta_fast`. Carriage returns, if any, stay in the sequence. The driver imports `read_fasta_fast`. It does not edit that file.

A modified record is the same accession with a different sequence hash. It counts in both \(|\Delta^-|\) and \(|\Delta^+|\). A pure deletion is an accession only in 2026_03. A pure addition is an accession only in the current file.

\[
|\Delta| = |\Delta^-| + |\Delta^+|.
\]

A modified record contributes two identities, one on each side. \(|\Delta|/n\) uses \(n\) of the current file. \(n\) is the FASTA record count. \(L\) is the sum of those sequence lengths, with separators not included.

\(n\) and \(L\) for both releases, \(|\Delta^-|\), \(|\Delta^+|\), the modified count, and \(|\Delta|/n\) are pending. `uniref50_2026_03.fasta.gz` is not extracted. This note does not invent them.

## |Δ⁺_rec| estimate

The estimate is \(|\mathrm{delta} \cup N_{\mathrm{rec}}|\) from `nrec.selection` at letter radii (16, 32). The driver imports `nrec.selection`. It does not edit `nrec/nrec.py`. The label on that number is estimate.

This estimate is not S2b's \(\Delta^+\). S2b's \(\Delta^+\) is added identities only. \(N_{\mathrm{rec}}\) stays outside it. `nrec.selection` uses the full-header hash, SHA-256 of the header, a newline, and the sequence. That hash is not the (accession, sequence-hash) identity above. A UniRef description change with the same cluster id and the same sequence is a new full-header identity and is not a new record identity.

The number is an estimate because Claim 2 in `nrec/PROTOCOL.md` assumes one reference block and layout (K). This cardinality is the rule applied to these two files. It is not a claim that a multi-block UniRef search depends on exactly those records.

The driver calls `halo.contract.check_records` with `hashes=True` on each release, the same switch `halo/update.py` uses for an old release and a new release. If `check_records` would refuse the file, the script writes `delta_plus_rec_estimate: unavailable` and the reason, and it does not emit a count. No count was invented in this note. The estimate is pending because `uniref50_2026_03.fasta.gz` is not extracted.

## Withdrawn probe

`carc/sizing/memory_probe.sbatch` is withdrawn. Do not submit it. The file stays in place.

`int(0.25e9) = 250000000` already exceeds Swiss-Prot \(L = 209017843\). That probe keeps the reference at the pinned Swiss-Prot file, so the rungs `-b` 0.25, 0.5, 1.0, 2.0, and 4.0 do not change the letter count. `--mem=64G` is not the 256 GB node (`sinfo -p main` reported `%m` 256000 on the `epyc-7513` nodes). An RSS under the 64 GB cgroup is not \(L^{\star}\).

## L*

\(L^{\star}\) is the largest letter count whose single-block \(\theta_{nr}\) DIAMOND run fits in memory:

\[
L^{\star} = \max \{L' : \mathrm{MaxRSS}(L') \le 0.9 \times 256\ \mathrm{GB} = 230.4\ \mathrm{GB}\}.
\]

The cut is 230400000000 bytes. That integer is \(0.9 \times 256 \times 10^9\). The gigabyte in that product is the SI gigabyte, \(10^9\) bytes, not the gibibyte \(2^{30}\). The probe requests `--mem=240G` so that cut is inside the allocation. The job is one non-exclusive node, account `biyik_1165`, partition `main`, constraint `epyc-7513`. `--time=24:00:00` is a bound, not a measurement. A 16e9-letter `makedb` plus one W1 search can be many hours.

The prefixes are of the current UniRef50 FASTA only, with \(L' \in \{1, 2, 4, 8, 16\} \times 10^9\) letters. `-b` equals \(L' / 10^9\), so `-b \ge L' / 10^9\). The `-b` values are 1, 2, 4, 8, and 16. The query is W1 at `/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa`, md5 `73885735a402007a416ddcc7ef8b694a`. The command is theta_nr from `carc/mp/PROTOCOL.md`: `blastp` with `--db`, `--query`, and `--out`, then THETA_NR with `-b` overwritten by that rung value and every other THETA_NR flag kept. `--dbsize` is not added. `check_preconditions` is not applied: that fence refuses `db_letters >= 268435456`, and these prefixes are larger. The script records the algorithm DIAMOND prints. A feasible prefix is one with \(L' \le L\). It counts toward \(L^{\star}\) only when every feasible prefix finished as one reference block, with `makedb` and `blastp` both exiting 0 and a per-rung MaxRSS. \(L^{\star}\) is then the largest such \(L'\) whose MaxRSS is at most 230400000000 bytes. If any feasible prefix was not run, \(L^{\star}\) is unmeasured and is not invented. MaxRSS(\(L'\)) is the maximum of the two `/usr/bin/time -v` readings. `sacct` is stored as the job-level reading and is not substituted for a rung. The script reports whether the full current \(L\) is \(\le L^{\star}\). The full file is not itself a memory rung. There is no interpolation. \(L^{\star}\) is pending because the measure job was not submitted.

Output is `/scratch1/jjt_373/halo-carc/exploratory/uniref-measure-${SLURM_JOB_ID}/`, labeled exploratory. The driver reads the staged paths from `UNIREF_STAGE`, defaulting to `/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136`. It aborts when the checkout realpath is the shared checkout `/scratch1/jjt_373/halo-carc/checkout`. `measure_uniref.sbatch` was not submitted.

THETA_NR in `halo/contract.py` is still `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2`, twelve outfmt fields, and `--no-ranking`. This probe overwrites `-b` and does not pass `--dbsize`. DIAMOND's own block cap at `-b 2.0` is 2e9 letters (`contract.BLOCK_LETTERS = 2000000000`). The 256 MiB fence is `db_letters < 268435456`. `--dbsize` does not select the algorithm, and this probe does not use it.

`sinfo -p main` on the earlier ssh session: 116 nodes with feature `epyc-7513`, every one reporting `%m` 256000 and `%c` 64. Of those, 26 are `epyc-7513,hdr100` and 90 are `epyc-7513,hdr200`. That is the node memory reading. It is not \(L^{\star}\).

## What this does not close

O1 stays open. O8 stays open. The global-dependency part of O6 stays undischarged. The cluster counts are not \(L\) and not \(|\Delta|\). No speed is compared. The fresh proteomes are not run. S3 does not start in this note.
