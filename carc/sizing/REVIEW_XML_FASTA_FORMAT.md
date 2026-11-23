# Review: combined XML→FASTA formatting registration

Reviewer: independent. Date: 2026-11-22. No sbatch by the reviewer.

## Blocking checks

| Check | Result |
|---|---|
| (a)/(c)/(d) zero on scan 14470835; only (b) pattern is backslash doubling | **PASS** |
| Rules justified: Cluster: from prior first-diff; backslash pair from XML hex `5c5c` vs official single `\` | **PASS** |
| Self-check covers Cluster: strip, plain name, and `\\\\`→`\` | run at submit |
| Prediction: byte identity; kill; no second fix | **PASS** |
| No S3 | **PASS** |

xml_fasta_format_blocking_total: 0
