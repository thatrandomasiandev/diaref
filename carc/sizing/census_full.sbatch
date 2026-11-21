#!/bin/bash
# EXPLORATORY. Full-file gap census and halo-cost ratio. Counts only.
# No DIAMOND, no prefix. Not S3. Not a speed claim. Not O1.
#SBATCH --job-name=halo_uniref_census_full
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/uniref-census-full-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/uniref-census-full-%j.err
set -euo pipefail
if [[ -z "${HALO_SIZING:-}" || ! -d "$HALO_SIZING" ]]; then
  echo "HALO_SIZING is unset" >&2
  exit 2
fi
CODE="$(realpath "$HALO_SIZING")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
SHARED_REAL="$SHARED"
if [[ -d "$SHARED" ]]; then
  SHARED_REAL="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "$SHARED" || "$CODE" == "$SHARED_REAL" ]]; then
  echo "refusing the shared checkout" >&2
  exit 2
fi
source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_SIZING="$CODE"
unset PYTHONPATH
OUT="/scratch1/jjt_373/halo-carc/exploratory/uniref-census-full-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"
echo "alignment=none"
echo "prefix=false"
python3 -I "$CODE/carc/sizing/uniref50_2026_04_driver.py" "$OUT" full
