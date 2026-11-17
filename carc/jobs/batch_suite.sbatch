#!/bin/bash
# Batch-intervention suite. Usage: sbatch carc/jobs/batch_suite.sbatch <prod_build> <diag_batch_build> <outdir_label>
#SBATCH --job-name=halo_batch
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/batch-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/batch-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
halo_node_facts
cd "$HALO_CHECKOUT"; git rev-parse HEAD; echo "HALO_BATCH_SMOKE=${HALO_BATCH_SMOKE:-unset}"
P="$HALO_ROOT/build/diamond-$1"; D="$HALO_ROOT/build/diag-batch-$2"
python3 -I carc/batch/run_batch.py "$HALO_ROOT/$3-$SLURM_JOB_ID" "$P/diamond/build/diamond" "$P/MANIFEST.txt" \
  "$D/diamond-diag-batch/build/diamond" "$D/MANIFEST.txt"
