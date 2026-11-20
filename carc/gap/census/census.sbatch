#!/bin/bash
# HALO_GAP_CENSUS. Counting only. The counts are arithmetic.
# O1 stays open. O8 stays open. The global-dependency part of O6 stays open.
# Development equality is not O1. The result has no speed field.
# This script does not call diamond, does not download, and does not start S3.
# Non-exclusive: this script does not pass --exclusive.
# 2 CPUs, 16G, 02:00:00. One python3 process.
# Output: /scratch1/jjt_373/halo-carc/exploratory/gap-census-${SLURM_JOB_ID}/
#SBATCH --job-name=HALO_GAP_CENSUS
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/gap-census-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/gap-census-%j.err
set -euo pipefail

if [[ -z "${HALO_GAP_CENSUS:-}" ]]; then
  echo "HALO_GAP_CENSUS is unset" >&2
  exit 2
fi
CODE="$HALO_GAP_CENSUS"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_GAP_CENSUS is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_GAP_CENSUS must not be the shared checkout" >&2
  exit 2
fi

# Modules and HALO_ROOT only. env.sh assigns HALO_CHECKOUT; override it below.
# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
halo_node_facts || true
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "${HALO_CHECKOUT:-}" ]]; then
  echo "refusing to run from the shared checkout" >&2
  exit 2
fi
if [[ -d "${HALO_CHECKOUT:-}" && "$CODE" == "$(realpath "$HALO_CHECKOUT")" ]]; then
  echo "refusing to run from the shared checkout" >&2
  exit 2
fi
export HALO_CHECKOUT="$CODE"
export HALO_GAP_CENSUS="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "label=exploratory"
echo "counting_only=true"
echo "arithmetic=true"
echo "search_binary=false"
echo "download=false"
echo "s3=false"
echo "O1=open"
echo "O8=open"
echo "O6_global_dependency=open"
echo "development_equality_is_not_O1=true"
echo "registered=false"

OUT="${HALO_ROOT}/exploratory/gap-census-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
mkdir -p -- "$OUT"
python3 -I "$CODE/carc/gap/census/driver.py" "$OUT"
cat "$OUT/result.txt"
