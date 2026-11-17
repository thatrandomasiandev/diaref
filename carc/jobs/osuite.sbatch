#!/bin/bash
# Registered CARC suite. Usage: sbatch carc/jobs/osuite.sbatch <build_job_id> <qualify_job_id>
#SBATCH --job-name=halo_osuite
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=02:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/osuite-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/osuite-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
BUILD="$HALO_ROOT/build/diamond-$1"
halo_node_facts
QJ="$HALO_ROOT/experiments/qualify-$2/qualify.json"
python3 -c "import json,sys; o=json.load(open('$QJ'))['outcome']; print('qualification', o); sys.exit(0 if o=='QUALIFIED' else 3)"
cd "$HALO_CHECKOUT"
git rev-parse HEAD
python3 -I carc/osuite/run_osuite.py "$HALO_ROOT/experiments/osuite-$SLURM_JOB_ID" "$BUILD/diamond/build/diamond" "$BUILD/MANIFEST.txt"
