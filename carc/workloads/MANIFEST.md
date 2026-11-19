# Proteome index manifest

Drawn on CARC host `discovery` with CPython 3.11.9 (`module load python/3.11.9`). The protein FASTA files are on scratch. This directory records the rule, the md5 values, the index SHA-256 values, and the counts.

No search was run. The S2 dependency-cut rule remains the Swiss-Prot rule in `carc/shard/PROTOCOL.md`.

## Rule

Records are enumerated by `parse_fasta` in `carc/ablation/construct_tq.py`. The file order is P1, P2, P3. `n` is the number of records in that concatenation. Positions are `0 .. n-1`.

One `random.Random(20261120)` calls `sample(range(n), 100000)`. `Q` is that sample sorted. `Q_1e4 = Q[:10000]`. `Q_1e3 = Q[:1000]`.

Each index file is a UTF-8 JSON array with separators `","` and `":"` and a trailing newline. The SHA-256 is the hash of those bytes. The script is `carc/workloads/draw.py`.

## Assembly directories

The parent FTP listings name these assembly directories:

| Accession | Directory |
|---|---|
| `GCF_000001405.40` | `GCF_000001405.40_GRCh38.p14` |
| `GCF_000001635.27` | `GCF_000001635.27_GRCm39` |
| `GCF_000002035.6` | `GCF_000002035.6_GRCz11` |

## Proteomes

Scratch root: `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120`.

Concatenated `n = 287956`. Offsets are 0, 137108, and 234447.

| Order | Accession | `n` | Bytes | Publisher md5 | Downloaded md5 | In `Q` |
|---|---|---:|---:|---|---|---:|
| P1 | `GCF_000001405.40` | 137108 | 28511388 | `b488aaefa148fc4e8336ce340ea1f5b1` | `b488aaefa148fc4e8336ce340ea1f5b1` | 47767 |
| P2 | `GCF_000001635.27` | 97339 | 23647097 | `234563084013b9e3ebe68e4f5a92fd53` | `234563084013b9e3ebe68e4f5a92fd53` | 33804 |
| P3 | `GCF_000002035.6` | 53509 | 17428217 | `809dc62df1c766d05566e412dd2ae888` | `809dc62df1c766d05566e412dd2ae888` | 18429 |

FASTA paths:

- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/GCF_000001405.40_GRCh38.p14_protein.faa.gz`
- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/GCF_000001635.27_GRCm39_protein.faa.gz`
- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/GCF_000002035.6_GRCz11_protein.faa.gz`

Publisher checksum files:

- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/checksums/GCF_000001405.40_GRCh38.p14.md5checksums.txt`
- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/checksums/GCF_000001635.27_GRCm39.md5checksums.txt`
- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/checksums/GCF_000002035.6_GRCz11.md5checksums.txt`

The zebrafish checksum file also lists `./Gnomon_models/GCF_000002035.6_GRCz11_gnomon_protein.faa.gz` with md5 `ac3a57930f01fa13d54878a2ae03b552`. That file is outside the proteome list. `GCF_002853805.1` and `GCF_023657995.1` are outside this directory.

## Index files

| List | Count | Min | Max | Bytes | SHA-256 |
|---|---:|---:|---:|---:|---|
| `Q` | 100000 | 0 | 287955 | 661175 | `f49bad96c33ce3bf2cec56b22f4bbaa3458cc85a40d2cfb58bd5bb7a7cf3240d` |
| `Q_1e4` | 10000 | 0 | 28425 | 56067 | `faf20044ea9c73a8d73ef1fad43ad68e878a0db1532b6b1a76c5ade12e26fcc2` |
| `Q_1e3` | 1000 | 0 | 2812 | 4611 | `6657d9ee40e7fdb6566d8a9bd48820d7ce54b36220a32fec8ccea5b7610655a0` |

Paths:

- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q.json`
- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e4.json`
- `/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/indices/Q_1e3.json`

`Q_1e4` and `Q_1e3` are the first 10000 and 1000 indices of sorted `Q`. Both prefixes lie in P1.

## Pins

| Object | SHA-256 |
|---|---|
| `carc/workloads/draw.py` | `26333a6ecb7f221f5dc5a7ce3307072cf2165d4b61a7ca500398607f3f055928` |
| `carc/ablation/construct_tq.py` | `7622b2bfc3ed720d78d031f1b5bab1adb63e1094eb64ffb5d5e499bcb90406af` |
| `parse_fasta` source | `a4ac135528eef80f3a44de05eb7054259e73f71b69d5c294d78bcb04408435fd` |
