#!/bin/bash
#SBATCH --job-name=e8_window
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=64G
#SBATCH --time=01:30:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/exploratory/evidence-round/logs/window-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/exploratory/evidence-round/logs/window-%j.err
# Read-only classification. HALO_S3_SUBMIT is not set. No DIAMOND search.
set -euo pipefail
unset HALO_S3_SUBMIT
source /etc/profile.d/modules.sh
module load gcc/13.3.0 python/3.11.9
unset PYTHONPATH
OUT="/scratch1/jjt_373/halo-carc/exploratory/evidence-round/window-${SLURM_JOB_ID}"
mkdir -p "$OUT/tmp"
export TMPDIR="$OUT/tmp"
python3 -I /scratch1/jjt_373/halo-carc/exploratory/evidence-round/e8_window.py \
  /scratch1/jjt_373/halo-carc/clones/s3-v3-7c9049e \
  /scratch1/jjt_373/halo-carc/exploratory/sample-order-14962116/E8_2026_03.fa \
  /scratch1/jjt_373/halo-carc/exploratory/sample-order-14962116/E8_2026_04.fa \
  > "$OUT/window.json"
cp "$OUT/window.json" /scratch1/jjt_373/halo-carc/exploratory/evidence-round/window.json
