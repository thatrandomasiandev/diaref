#!/bin/bash
# Cut-Invariant qualification. Development data. Not S3. Not O1. Not a speed claim.
# Submitter exports HALO_CUTINV as an isolated clone, never the shared checkout.
#SBATCH --job-name=cutinv_qualify
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/cutinv-qualify-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/cutinv-qualify-%j.err
# Non-exclusive: this file does not pass --exclusive.
set -euo pipefail
if [[ -z "${HALO_CUTINV:-}" || ! -d "${HALO_CUTINV}" ]]; then
  echo "HALO_CUTINV is unset" >&2
  exit 2
fi
CODE="$(realpath "$HALO_CUTINV")"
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
OUT="/scratch1/jjt_373/halo-carc/exploratory/cutinv-qualify-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"
echo "speed_claim=false"
echo "development_exact_is_not_O1=true"
python3 -I carc/cutinv_qualify/driver.py "$OUT"
