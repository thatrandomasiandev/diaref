# Results: pair_stream §6 equivalence (exploratory)

s3=false. speed_claim=false. label=exploratory.
Clone: `/scratch1/jjt_373/halo-carc/clones/pair-stream-9619e5bf890c` at `9619e5bf890c5894fbaf817f7696cb217bd71f18`.

## Checkpoint inputs (Slurm job 14873619)

| Field | Value |
|---|---|
| fa_size_B | 16956977217 |
| fa_sha256 | 75b84190495cfa2585767c6e09e001cf9cd18b5200d921b0fbbbcdd0d0c3d6bc |
| xml_size_B | 20587679812 |
| gz_size_B | 9182717121 |
| gz_md5 | 0dd988dc772143255691f30c0fb9e396 |

All match the registered expectations. (Stdout landed in `/home1/jjt_373/slurm-14873619.out` because the verify sbatch `#SBATCH --output` line was disrupted at submit; hashes themselves are from the compute node.)

## §6 jobs

| Suite | Job | State | Elapsed | Exit | MaxRSS (batch) |
|---|---|---|---|---|---|
| synthetic | 14873742 | COMPLETED | 00:00:04 | 0:0 | 5312K |
| swiss | 14873743 | COMPLETED | 00:02:45 | 0:0 | 940740K |
| prefix (stream+R combined) | 14873744 | COMPLETED | 00:09:13 | 0:0 | 10767000K |
| prefix stream-only | 14874008 | COMPLETED | 00:02:55 | 0:0 | 440792K |
| prefix R-only | 14874009 | COMPLETED | 00:00:59 | 0:0 | 10325736K |

Failed first wave 14873724–26: `/usr/bin/time: No such file or directory` (exit 127). Fixed in `9619e5b`; not an equivalence finding.

## Equivalence

All registered cases: `all_ok: true`. PAIR byte identity held; Δ and N_rec sha256 matched R; refusals agreed.

### Synthetic (14873742)

empty_to_one, short_records, edge_insert, ins_del, header_format_only, header_only, crlf, no_final_nl, dup_identity, dup_accession, gzip — all ok.

### Swiss-Prot (14873743)

| Case | delta_sha256 | n_rec_sha256 |
|---|---|---|
| swiss_48_36 | 3a0e13e2fd5fee874dcc5cd02d400b40ee73fdada30b8f2e91af0bd5112904a3 | df504205f1db2f1cdf4094d4c4764a1df5aa2c142cd76b5399a8a1cefe85e1c1 |
| swiss_16_32 | 3a0e13e2fd5fee874dcc5cd02d400b40ee73fdada30b8f2e91af0bd5112904a3 | 088286def59769091c20becfc49ac40b716ec493d56579d5a3d43a20cde19795 |

### UniRef prefix m=2e6 (14873744 / 14874008)

delta_sha256 `c7e5a3513a7db91bed1cae01b1b93f4f434ebbbe2ac52541c49538c8ea2bb277`  
n_rec_sha256 `46a999c322fe89f6c6d71443a517c0d1d18f6441aa78f141c348b156e1cabe86`

## Prefix MaxRSS and scaled \(\widehat{M}(n)\) (arithmetic)

\(m=2\times10^6\), \(n=n_0=38{,}840{,}027\).

| Impl | MaxRSS(m) | \(\widehat{M}(n)\approx\mathrm{MaxRSS}(m)\cdot n/m\) |
|---|---|---|
| stream | 440792K | \(440792\times 38840027/2000000 \approx 8.56\times10^6\,\mathrm{K} \approx 8.36\,\mathrm{GiB}\) |
| R | 10325736K | \(\approx 2.01\times10^8\,\mathrm{K} \approx 196\,\mathrm{GiB}\) |

Stream scale-up stays under the 12 GiB predicted peak. R cannot run at full \(n\) (expected).

## Full UniRef job

Ready and reviewed. **Not submitted.** See report item 6 for the exact `sbatch` command.
