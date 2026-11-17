#!/bin/bash
# Registered θ_nr qualification. Usage: sbatch carc/jobs/nr_qualify.sbatch <prod_build_job> <diag_rank_build_job>
#SBATCH --job-name=halo_nr_qualify
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/nr-qualify-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/nr-qualify-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
halo_node_facts
cd "$HALO_CHECKOUT"; git rev-parse HEAD
P="$HALO_ROOT/build/diamond-$1"; D="$HALO_ROOT/build/diag-rank-$2"
python3 -I carc/nr/run_nr.py "$HALO_ROOT/experiments/nr-qualify-$SLURM_JOB_ID" "$P/diamond/build/diamond" "$P/MANIFEST.txt" \
  "$D/diamond-diag-rank/build/diamond" "$D/MANIFEST.txt"
