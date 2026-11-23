# Prediction: combined UniRef XML→FASTA formatting

Written before re-validation. Exploratory. Not S3. Not a speed claim.

After confirming the XML is release 2026_04, convert with `fasta_name_from_xml`: strip leading `Cluster: ` when present, and replace each adjacent pair of backslash characters with one backslash.

Prediction: converted FASTA SHA-256 equals the decompressed official UniRef50 2026_04 FASTA whose gzip md5 is `0dd988dc772143255691f30c0fb9e396`.

Kill if byte identity fails. Report the first differing byte. Do not apply another fix without a new registration. Do not loosen the check.

If identity holds, convert 2026_03 and report \(n\), \(L\), md5, churn, and \(|W|\) causes. Timings are development timing, not a claim.
