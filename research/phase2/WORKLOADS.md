# Phase 2 workloads

The three protein FASTA files are on scratch. Each downloaded md5 matches the publisher md5 below. The index list has been drawn. No search was run. Counts and hashes are in the drawn-index section. The index JSON is not in this file.

O1, O8, and the global-dependency part of O6 stay open.

## Development data

These stay development data.

| Name | Identity |
|---|---|
| W1 | `q1000.faa`, md5 `73885735a402007a416ddcc7ef8b694a` |
| Swiss-Prot 2026_03 | reference, md5 `bc9d398533e6df582b563c6c03093bd0`, \(n = 575748\), \(L = 209017843\) |
| \(T_E\) | md5 `a703200e3967517b57f8f7469bb1bd8c` |
| \(T_Q\) | md5 `32d2d414cc393336a9f1d05aff3f51c9` |
| Query genome | `GCF_002853805.1`, protein FASTA md5 `b170d133266427c46d87d99284e1fda3` |
| TARE refusal sample | `GCF_023657995.1`, seed `20261017` |

## Accessions already in the repository

A repository grep for `GCF_` followed by digits found two assembly accessions: `GCF_002853805.1` and `GCF_023657995.1`. Both are named above and are excluded from the fresh list.

A repository grep for a UniProt proteome accession, `UP` followed by nine digits, found none. None is excluded, and none is added.

## Fresh proteomes

Three RefSeq assemblies. Each protein-FASTA md5 was read from the publisher `md5checksums.txt` in that assembly's FTP directory. The assembly report was opened for the organism name and the accessions. The assembly report does not publish the protein-FASTA md5. Those checksum lines were read again before the download. The record counts are in the drawn-index section.

The zebrafish checksum file also lists `./Gnomon_models/GCF_000002035.6_GRCz11_gnomon_protein.faa.gz` with md5 `ac3a57930f01fa13d54878a2ae03b552`. That file is not a member of the proteome list.

| Order | RefSeq accession | Assembly report | Protein FASTA | Publisher md5 | Checksum file opened |
|---|---|---|---|---|---|
| \(P_1\) | `GCF_000001405.40` | GRCh38.p14, *Homo sapiens*, GenBank `GCA_000001405.29` | `GCF_000001405.40_GRCh38.p14_protein.faa.gz` | `b488aaefa148fc4e8336ce340ea1f5b1` | yes |
| \(P_2\) | `GCF_000001635.27` | GRCm39, *Mus musculus*, GenBank `GCA_000001635.9` | `GCF_000001635.27_GRCm39_protein.faa.gz` | `234563084013b9e3ebe68e4f5a92fd53` | yes |
| \(P_3\) | `GCF_000002035.6` | GRCz11, *Danio rerio*, GenBank `GCA_000002035.4` | `GCF_000002035.6_GRCz11_protein.faa.gz` | `809dc62df1c766d05566e412dd2ae888` | yes |

Checksum URLs:

- `https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/000/001/405/GCF_000001405.40_GRCh38.p14/md5checksums.txt`
- `https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/000/001/635/GCF_000001635.27_GRCm39/md5checksums.txt`
- `https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/000/002/035/GCF_000002035.6_GRCz11/md5checksums.txt`

Each checksum line that was read is the `md5sum` line whose filename is the protein FASTA in the table. The md5 is the first field of that line.

## Sampling rule

The proteome list is \(P = (P_1, P_2, P_3)\) in the order above. The seed is \(s = 20261120\). That seed is the seed of this rule. The S3 size is \(m = 100000\).

Records are enumerated by `parse_fasta` in `carc/ablation/construct_tq.py`, which states the same rules as `engineering/fast_update.py` `read_fasta_fast`: gzip only when the suffix is `.gz`, strict UTF-8, split on a newline followed by `>`, identifier `header.split()[0]`, newlines removed from the sequence. Files are concatenated in list order, and records keep file order inside each file. \(n\) is the number of records in that concatenation. Positions are \(0, \ldots, n-1\).

One `random.Random(s)` is created. It is not reseeded. There is no redraw.

\[
Q(P, s, m) =
\begin{cases}
\text{no index list} & \text{if any file's md5 differs from the publisher md5 above, or if } n < m, \\
\operatorname{sorted}(\texttt{random.Random}(s).\texttt{sample}(\texttt{range}(n), m)) & \text{otherwise.}
\end{cases}
\]

\(Q(P, 20261120, 100000)\) is the S3 query set. Its count and SHA-256 are in the drawn-index section. The index JSON is on scratch.

## Edge workload

The edge workload uses the S2 dependency-cut rule registered in `carc/shard/PROTOCOL.md`.

\(M\) is the union, over \(T_E\) and W1, of stock pairs absent from that workload's U-E body. The side of each subject is read from the S0 replay FASTA files: a neighbor present in the full-on `P_rep.faa` and absent from the U-E `P_rep.faa`. A left neighbor places the boundary at the subject's index. A right neighbor places the next index. The rule does not call `halo`. On Swiss-Prot 2026_03 only, that rule has 18 boundaries, \(k_{\mathrm{dep}} = 19\), and \(|M| = \chi_{\mathrm{cut}} = 11\).

That rule is not applied to \(P_1\), \(P_2\), or \(P_3\).

## Drawn index list

Scratch directory: `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120`. CPython 3.11.9. Enumeration is `parse_fasta` in `carc/ablation/construct_tq.py`. One `random.Random(20261120)` drew `sample(range(n), 100000)`, and that sample was sorted. No search was run.

\(n\) is the concatenation, in order \(P_1\), \(P_2\), \(P_3\). Per-file counts are 137108, 97339, and 53509. Concatenated \(n = 287956\). Offsets are 0, 137108, and 234447. Each downloaded md5 equals the publisher md5.

| Order | Accession | \(n\) | Publisher md5 | Downloaded md5 |
|---|---|---:|---|---|
| \(P_1\) | `GCF_000001405.40` | 137108 | `b488aaefa148fc4e8336ce340ea1f5b1` | `b488aaefa148fc4e8336ce340ea1f5b1` |
| \(P_2\) | `GCF_000001635.27` | 97339 | `234563084013b9e3ebe68e4f5a92fd53` | `234563084013b9e3ebe68e4f5a92fd53` |
| \(P_3\) | `GCF_000002035.6` | 53509 | `809dc62df1c766d05566e412dd2ae888` | `809dc62df1c766d05566e412dd2ae888` |

| List | Count | SHA-256 | Path |
|---|---:|---|---|
| \(Q\) | 100000 | `f49bad96c33ce3bf2cec56b22f4bbaa3458cc85a40d2cfb58bd5bb7a7cf3240d` | `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q.json` |
| \(Q_{1\mathrm{e}4}\) | 10000 | `faf20044ea9c73a8d73ef1fad43ad68e878a0db1532b6b1a76c5ade12e26fcc2` | `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e4.json` |
| \(Q_{1\mathrm{e}3}\) | 1000 | `6657d9ee40e7fdb6566d8a9bd48820d7ce54b36220a32fec8ccea5b7610655a0` | `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e3.json` |

\(Q_{1\mathrm{e}4} = Q[:10000]\) and \(Q_{1\mathrm{e}3} = Q[:1000]\). The largest index in those prefixes is 28425 and 2812. Both prefixes lie in \(P_1\).
