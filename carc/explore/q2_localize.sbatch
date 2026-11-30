#!/bin/bash
#SBATCH --job-name=q2_loc
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=47G
#SBATCH --time=02:00:00
#SBATCH --array=0-4
#SBATCH --output=/scratch1/jjt_373/halo-carc/exploratory/evidence-round/logs/q2-%A_%a.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/exploratory/evidence-round/logs/q2-%A_%a.err
# Full Q2 query file. HALO_S3_SUBMIT is not set. Exploratory, not registered.
set -euo pipefail
unset HALO_S3_SUBMIT
source /etc/profile.d/modules.sh
module load gcc/13.3.0 python/3.11.9
unset PYTHONPATH
ARMS=(a0 a1 a2 a3 a4)
ARM=${ARMS[$SLURM_ARRAY_TASK_ID]}
OUT="/scratch1/jjt_373/halo-carc/exploratory/evidence-round/q2-${SLURM_ARRAY_JOB_ID}_$ARM"
mkdir -p "$OUT/tmp"
export TMPDIR="$OUT/tmp"
python3 -I /scratch1/jjt_373/halo-carc/exploratory/evidence-round/q2_localize.py \
  --arm "$ARM" \
  --binary /scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond \
  --db /scratch1/jjt_373/halo-carc/exploratory/s3-q2-15013727/db \
  --query /scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/Q.faa \
  --out "$OUT"
