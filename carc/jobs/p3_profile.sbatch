#!/bin/bash
# EXPLORATORY_INDEXED_PROFILE. Not a speedup measurement.
#SBATCH --job-name=halo_p3
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/p3-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/p3-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
halo_node_facts
cd "$HALO_CHECKOUT"
echo "EXPLORATORY_INDEXED_PROFILE commit $(git rev-parse HEAD)"
echo "shared node; other jobs:" 
squeue -w "$(hostname -s)" -h -o "%i %u %j %t %M" || true
BIN="$HALO_ROOT/build/diamond-14307442/diamond/build/diamond"
OUT="$HALO_ROOT/exploratory/p3-$SLURM_JOB_ID"
python3 -I carc/perf/p3_profile.py "$OUT" "$BIN"
