#!/bin/bash
# CARC benchmark (N_rec + --no-ranking vs θ_nr stock). Usage: sbatch carc/jobs/bench.sbatch <prod_build> <outdir_label>
# Exclusive node; 8 CPUs requested for the task (makedb --threads 8 is the widest subprocess; searches use 2).
#SBATCH --job-name=halo_bench
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --exclusive
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/bench-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/bench-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
halo_node_facts
echo "modules: $(module -t list 2>&1 | tr '\n' ' ')"; echo "HALO_BENCH_SMOKE=${HALO_BENCH_SMOKE:-unset}"
cd "$HALO_CHECKOUT"; git rev-parse HEAD
P="$HALO_ROOT/build/diamond-$1"
python3 -I carc/bench/run_bench.py "$HALO_ROOT/$2-$SLURM_JOB_ID" "$P/diamond/build/diamond" "$P/MANIFEST.txt"
