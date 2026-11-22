#!/bin/bash
# Real-release incremental Swiss-Prot 2026_03 → 2026_04. Dry run for S3 Q4.
# Not O1. Not a speed claim. Do not touch S3.
# Do not submit until A2 REVIEW.md blocking total is 0 and coordinator submits.
#SBATCH --job-name=halo_real_rel
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/real-release-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/real-release-%j.err
set -euo pipefail

if [[ -z "${HALO_REAL_RELEASE:-}" ]]; then
  echo "HALO_REAL_RELEASE is unset" >&2
  exit 2
fi
CODE="$HALO_REAL_RELEASE"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_REAL_RELEASE is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_REAL_RELEASE must not be the shared checkout" >&2
  exit 2
fi

# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
halo_node_facts || true
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "${HALO_CHECKOUT:-}" ]]; then
  echo "refusing to run from the shared checkout" >&2
  exit 2
fi
export HALO_CHECKOUT="$CODE"
export HALO_REAL_RELEASE="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "development_data=true"
echo "exact_is_not_O1=true"
echo "s3=false"
echo "speed_claim=false"
echo "pair=2026_03_to_2026_04"
echo "timing_label=development timing, not a claim"

OUT="${HALO_ROOT}/exploratory/real-release-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
BIN="/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
python3 -I "$CODE/carc/real_release/driver.py" "$OUT" "$BIN"
