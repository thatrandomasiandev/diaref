#!/bin/bash
# EXPLORATORY. One single-block probe at L'=2e9 under theta*_nr (--algo 0).
# Not S3. Not a speed claim. Not O1.
# Memory: 1.3 * MaxRSS(1e9) * (2e9/1e9) = 1.3 * 1498103808 * 2 ≈ 3.9 GB;
# request 64G (same class as the first rung). Note: the 1e9 rung measured
# Query-indexed RSS (no --algo 0); this 2e9 rung forces Double-indexed.
#SBATCH --job-name=halo_uniref_probe_2e9
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/uniref-probe-2e9-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/uniref-probe-2e9-%j.err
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
OUT="/scratch1/jjt_373/halo-carc/exploratory/uniref-probe-2e9-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"
echo "speed_claim=false"
echo "L_prime=2000000000"
echo "mem_request=64G"
echo "theta_star_nr=true"
python3 -I "$CODE/carc/sizing/uniref50_2026_04_driver.py" "$OUT" probe 2000000000
