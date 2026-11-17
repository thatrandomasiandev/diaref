#!/bin/bash
# EXPLORATORY_PROFILE P0 correction. Not evidence.
# Counting, exe-confirmed memory, frontier, and per-repetition budget arithmetic.
# Pass T and pass D are read from job 14320249 and are not rerun.
#SBATCH --job-name=halo_p0c
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/p0c-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/p0c-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
halo_node_facts
cd "$HALO_CHECKOUT"
echo "EXPLORATORY_PROFILE commit $(git rev-parse HEAD)"
BIN="$HALO_ROOT/build/diamond-14307442/diamond/build/diamond"
ARCHIVE="$HALO_ROOT/exploratory/p0-14320249/p0.json"
OUT="$HALO_ROOT/exploratory/p0corr-$SLURM_JOB_ID"
python3 -I carc/perf/p0_correct.py "$OUT" "$BIN" "$ARCHIVE"
