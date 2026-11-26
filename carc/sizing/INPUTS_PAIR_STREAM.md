# Input digests for pair_stream (exploratory)

Recorded before UniRef-scale run. Recompute in Slurm (not on the login node).

| Path | Field | Expected |
|---|---|---|
| `.../xml-cluster-strip-14470948/from_xml_2026_03.fasta` | size_B | `16956977217` |
| same | sha256 | `75b84190495cfa2585767c6e09e001cf9cd18b5200d921b0fbbbcdd0d0c3d6bc` |
| same dir `uniref50_2026_03.xml.gz` | size_B | `20587679812` |
| `.../uniref50-pair-14379136/uniref50_current.fasta.gz` | size_B | `9182717121` |
| same | md5 | `0dd988dc772143255691f30c0fb9e396` |

Slurm verify job **14873619** (`halo_pair_hash`, COMPLETED 00:00:32, Exit 0:0): all five fields matched.
Stdout: `/home1/jjt_373/slurm-14873619.out`. Checkpoint stop if any field differs.
