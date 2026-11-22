#!/bin/bash
# Reversed S2b with window-differs N(Delta-). Development data. Not O1. Not S3.
# Verification: HALO_S2B_REV_VERIFY=1. Measurement needs HALO_S2B_REV_VERIFIED.
# Do not submit until coordinator approval after review.
#SBATCH --job-name=halo_s2b_rev_nw
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/s2b-rev-nwindow-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/s2b-rev-nwindow-%j.err
set -euo pipefail

if [[ -z "${HALO_S2B_REV:-}" ]]; then
  echo "HALO_S2B_REV is unset" >&2
  exit 2
fi
CODE="$HALO_S2B_REV"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_S2B_REV is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_S2B_REV must not be the shared checkout" >&2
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
export HALO_S2B_REV="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "development_data=true"
echo "exact_is_not_O1=true"
echo "s3=false"
echo "speed_claim=false"
echo "n_delta_minus=window_differs"
echo "prior_failure=14455793"

OUT="${HALO_ROOT}/exploratory/s2b-rev-nwindow-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
BIN="/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
ARGS=("$OUT" "$BIN")
if [[ "${HALO_S2B_REV_VERIFY:-}" == "1" ]]; then
  echo "registered=false"
  echo "main_cells=not_run"
  ARGS+=(--verify)
else
  if [[ -z "${HALO_S2B_REV_VERIFIED:-}" ]]; then
    echo "HALO_S2B_REV_VERIFIED is unset" >&2
    exit 2
  fi
  echo "registered=true"
  ARGS+=(--verified "$HALO_S2B_REV_VERIFIED")
fi
python3 -I "$CODE/carc/s2b_rev_nwindow/driver.py" "${ARGS[@]}"
