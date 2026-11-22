# Prediction: XML→FASTA `Cluster: ` strip

Written before the re-validation. Exploratory. Not S3. Not O1. Not a speed claim.

Confirm the input XML is UniRef50 release **2026_04** (root `version="2026_04"` / release note). Then convert with the registered strip of a leading `Cluster: ` on `<name>` only when present.

Prediction: the converted FASTA SHA-256 equals the decompressed official UniRef50 2026_04 FASTA whose gzip md5 is `0dd988dc772143255691f30c0fb9e396`.

Kill if byte identity fails. Report the offset of the first differing byte and ±200 bytes of context from both files. Do not apply a second fix without a new registration. Do not loosen the check.

If identity holds, convert 2026_03 and report \(n\), \(L\), md5, AC churn to 2026_04, and the four-cause \(|W|\) breakdown. Timings are development timing, not a claim.
