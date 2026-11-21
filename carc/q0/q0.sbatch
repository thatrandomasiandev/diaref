#!/bin/bash
# Q0 qualification. Development data. Not S3. Not O1. Not a speed claim.
# Submit only after R1 reports q0_blocking_total: 0.
# Submitter exports HALO_Q0 as an isolated clone, never the shared checkout.
#SBATCH --job-name=halo_q0
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=24
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/q0-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/q0-%j.err
# Non-exclusive: this file does not pass --exclusive.
# 24 CPUs cover --threads 24. makedb uses 8. Durations are not divided.
set -euo pipefail
if [[ -z "${HALO_Q0:-}" || ! -d "${HALO_Q0}" ]]; then
  echo "HALO_Q0 is unset" >&2
  exit 2
fi
CODE="$(realpath "$HALO_Q0")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "refusing the shared checkout" >&2
  exit 2
fi
source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
unset PYTHONPATH
cd "$CODE"
OUT="/scratch1/jjt_373/halo-carc/exploratory/q0-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"
echo "speed_claim=false"
echo "development_exact_is_not_O1=true"
python3 -I carc/q0/driver.py "$OUT"
