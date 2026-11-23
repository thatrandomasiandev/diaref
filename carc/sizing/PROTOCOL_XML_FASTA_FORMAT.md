# UniRef XML→FASTA formatting fix (combined registration)

Exploratory. Not S3. Not O1. Not a speed claim.

## Scan basis (job 14470835)

Official 2026_04 FASTA vs `from_xml_2026_04.fasta` (Cluster: strip only):

| Diff class | Count |
|---|---:|
| (a) first token | 0 |
| (b) header rest | 162 |
| (c) sequence | 0 |
| (d) order | false |

All 162 (b) diffs are pattern `backslash_doubled_in_converted`. XML for `UniRef50_A0A813BK66` stores two `0x5c` bytes in `<name>`; official FASTA has one. Doubling is in the XML, not added by the converter.

## Formatting rules (only these)

In `fasta_name_from_xml`:

1. Strip a leading `Cluster: ` when present.
2. Replace each adjacent pair of backslash characters with one backslash.

Nothing else changes. No data-dependent branches beyond these fixed rules.

## Prediction

Confirm XML release 2026_04. Convert. SHA-256 equals decompressed official UniRef50 2026_04 FASTA (gz md5 `0dd988dc772143255691f30c0fb9e396`). Kill if identity fails; report first differing byte; no further fix without a new registration.

## If identity holds

Convert 2026_03 (separate ≤8h task) and report \(n\), \(L\), md5, id-token churn, and four-cause \(|W|\).
