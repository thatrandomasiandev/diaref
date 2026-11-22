# Review: XML→FASTA `Cluster: ` strip registration

Reviewer: independent. Date: 2026-11-22. No sbatch by the reviewer.

## Blocking checks

| Check | Result |
|---|---|
| Only change is strip of leading `Cluster: ` when present (`xml_to_fasta.py` after `<name>` read) | **PASS** |
| Self-check covers Cluster: strip and non-Cluster name | **PASS** (`python3 -I carc/sizing/xml_to_fasta.py --self-check`) |
| PREDICTION: SHA-256 identity vs official 2026_04 (md5 `0dd988dc…`); kill + first-diff report; no second fix | **PASS** |
| PROTOCOL: confirm XML 2026_04 before convert; 2026_03 is separate ≤8h task after identity | **PASS** |
| sbatch: exploratory labels, refuse shared checkout, ≤8h, 2 CPUs, 16G | **PASS** |
| No S3 | **PASS** |

xml_cluster_strip_blocking_total: 0
