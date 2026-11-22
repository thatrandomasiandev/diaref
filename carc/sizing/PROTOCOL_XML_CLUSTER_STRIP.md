# UniRef XML→FASTA: strip leading `Cluster: ` (registration)

Exploratory. Not S3. Not O1. Not a speed claim.

## Fix (only change)

In `carc/sizing/xml_to_fasta.py` `entry_to_record`, after reading `<name>`, if the stripped name starts with `Cluster: `, remove that prefix. Nothing else changes (wrap 60, field order, RepID rules, streaming).

## Prediction

See `PREDICTION_XML_CLUSTER_STRIP.md`. After confirming the XML root is release **2026_04**, convert and require SHA-256 byte identity with the official UniRef50 2026_04 FASTA (gz md5 `0dd988dc772143255691f30c0fb9e396`). Kill if identity fails; report the next first differing byte; no second fix without a new registration.

## If identity holds

Task 2 (`xml_cluster_strip_2026_03.sbatch`, afterok on task 1): convert UniRef50 **2026_03** from previous_releases (stream extract inner `uniref50.xml.gz`) and report \(n\), \(L\), md5 of the converted FASTA, id-token churn 2026_03→2026_04 (added / removed / sequence-changed), and \(|W|\) by the same four causes as Swiss-Prot.

## Resources

≤8 h per task, 2 CPUs, 16G. Account `biyik_1165`, partition `main`, constraint `epyc-7513`.
Task 1 output `/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-${SLURM_JOB_ID}/`.
