#!/bin/bash
# EXPLORATORY batch probe (not registered). Usage: sbatch carc/jobs/explore_batch.sbatch <prod_build> <diag_batch_build>
#SBATCH --job-name=halo_explore_batch
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/explore-batch-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/explore-batch-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
halo_node_facts
cd "$HALO_CHECKOUT"; git rev-parse HEAD
python3 -I carc/batch/explore_batch.py "$HALO_ROOT/exploratory/batch-$SLURM_JOB_ID" \
  "$HALO_ROOT/build/diamond-$1/diamond/build/diamond" "$HALO_ROOT/build/diag-batch-$2/diamond-diag-batch/build/diamond"
