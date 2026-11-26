# Review: pair_stream registration

Reviewer: independent (wrote none of the implementation). Date: 2026-11-25.
Commit reviewed tip: `9619e5bf890c5894fbaf817f7696cb217bd71f18` (includes GNU-time drop).
Reference semantics: `fb738fd:carc/sizing/xml_cluster_strip_2026_03.sbatch` lines 85–210.

## Blocking checks

| Check | Result |
|---|---|
| PAIR 17 fields match fb738fd labels/order/computation | **PASS** |
| W rule order: window_only → added → seq_changed → header_only (+ format_only) | **PASS** |
| `norm` identical (one `Cluster: ` strip, then `\\`→`\`) | **PASS** |
| O7 refuse texts agree with `selection` | **PASS** |
| Radii (48,36) on full-job path | **PASS** |
| §6 coverage complete (synthetic edges, parser, Swiss both radii, prefix 2e6) | **PASS** |
| Frozen modules unchanged vs fb738fd (`fast_update.py`, `nrec.py`, `xml_to_fasta.py`) | **PASS** |
| §6 CARC runs all_ok (14873742/43/44) | **PASS** |

## Minors

- First test wave 14873724–26 failed with `/usr/bin/time: No such file or directory`; fixed in `9619e5b` (sacct MaxRSS only). Not a semantic issue.
- Code is parameterized for test radii; production sbatch pins `--before 48 --after 36`.

## Bound file hashes (tip `9619e5b`)

```
8d420ee4df73e8066790e51f63a89f27e5fbccb2ee2dd0e8dc920f53b436df55  carc/sizing/pair_stream.py
d599bd43bdb2c31a0088542ac4312e572fc3082e0ae45c27cdfcc4755c7240c9  carc/sizing/test_pair_stream.py
e32d9bb003ab702f36d46d13d19cd3b6733606ba90d0cd5699b4eb34e46380a2  carc/sizing/PROTOCOL_PAIR_STREAM.md
e45ff93b515453daf7f29e4af1332699d5db3eabaec27db89546c3580d241bcf  carc/sizing/PREDICTION_PAIR_STREAM.md
96c528b61c51426e64f3d6fe93f3bf031ce8e3da9f866e1570e5da4e7720b1d6  carc/sizing/xml_cluster_strip_2026_03_stream.sbatch
5a9c98144c1c86c2f48a68667ed73311fd65f49cad9f266d09267cb161089fe6  carc/sizing/test_pair_stream.sbatch
```

pair_stream_blocking_total: 0
