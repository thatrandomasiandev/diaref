#!/bin/bash
# EXPLORATORY. One single-block probe. Not S3. Not a speed claim. Not O1.
# First rung only: L'=1e9, --mem=64G. Later rungs are separate jobs, submitted
# only after this MaxRSS is known, at <= 1.3x that MaxRSS scaled by L'.
# Stop when the projection exceeds the largest node (1536000 MB, largemem).
#SBATCH --job-name=halo_uniref_probe_1e9
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/uniref-probe-1e9-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/uniref-probe-1e9-%j.err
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
export HALO_PROBE_MEM=64G
unset PYTHONPATH
OUT="/scratch1/jjt_373/halo-carc/exploratory/uniref-probe-1e9-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"
echo "speed_claim=false"
echo "L_prime=1000000000"
echo "mem_request=64G"
python3 -I "$CODE/carc/sizing/uniref50_2026_04_driver.py" "$OUT" probe 1000000000
