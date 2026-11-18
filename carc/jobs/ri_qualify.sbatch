#!/bin/bash
# Registered release-index qualification. A time is not a pass.
#SBATCH --job-name=halo_ri
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/ri-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/ri-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
halo_node_facts
cd "$HALO_CHECKOUT"
echo "REGISTERED_QUALIFICATION commit $(git rev-parse HEAD)"
BIN="$HALO_ROOT/build/diamond-14307442/diamond/build/diamond"
OUT="$HALO_ROOT/exploratory/ri-$SLURM_JOB_ID"
python3 -I carc/ri/qualify.py "$OUT" "$BIN"
