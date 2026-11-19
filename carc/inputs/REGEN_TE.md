# Pilot-1 query regeneration

Generator commit: `8356043ed725064f32e62aefa2cc8d3f6995d218`.
Seed: `20261017`.

`carc/inputs/regen_te.py` imports `read_fasta` from `pilots/pilot1_halo/halo_pilot1.py` in the checkout the job passes as argv[1]. It refuses any other HEAD. It does not search and it does not call DIAMOND. The draw is `sorted(random.Random(20261017).sample(range(len(genome)), 300))`. Each chosen record is written as `>{head}\n{seq}\n`.

Input path: `/scratch1/jjt_373/halo-carc/inputs/GCF_002853805.1_protein.faa.gz`
Required md5: `b170d133266427c46d87d99284e1fda3`

Output path: `/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa`

Required pins:
- md5 `a703200e3967517b57f8f7469bb1bd8c`
- sha256 `93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8`
- bytes `114470`

Job `14370078` checked out `8356043ed725064f32e62aefa2cc8d3f6995d218` and ran this script. Python was `3.11.9 (main, Jun  4 2024, 14:22:24) [GCC 13.3.0]`. The genome had 5117 records. All three pins matched. The output is mode `0444`.

observed_md5 = a703200e3967517b57f8f7469bb1bd8c
observed_sha256 = 93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8
observed_bytes = 114470
job_id = 14370078
python = 3.11.9 (main, Jun  4 2024, 14:22:24) [GCC 13.3.0]
genome_records = 5117

O1 stays open. O8 stays open. The undischarged global-dependency part of O6 stays open.
