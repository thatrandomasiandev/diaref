#!/bin/bash
#SBATCH --job-name=halo_samp_t
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/sample-em-test-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/sample-em-test-%j.err
# exploratory. s3=false. speed_claim=false. Not an S3 search.
set -euo pipefail
CODE="$(realpath "${HALO_SIZING:?}")"
source "$CODE/carc/env.sh"; halo_modules
export LC_ALL=C
OUT="/scratch1/jjt_373/halo-carc/exploratory/sample-em-test-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"; export OUT
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
python3 -I "$CODE/carc/sizing/test_sample_em.py"
