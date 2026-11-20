#!/bin/bash
# HALO_GAP_ADV. Exploratory adversarial gap test on development data.
# Not O1. Not S3. O1, O8, and the global-dependency part of O6 stay open.
# Development equality is not O1. The result has no speed field.
# Phase (c) of job 14387477 is not a sufficiency result. This script does not open that job.
# Job 14394751 is not a pass. This script does not open that job's alignments.
# The driver calls create_tmpdir before every DIAMOND process.
# This script does not submit, does not recompile, does not download the reference,
# and does not call the fresh proteome as a search.
# Non-exclusive: this script does not pass --exclusive.
# 4 CPUs, 32G, 24:00:00. The time bound is the scheduler bound for this plan.
# Output: /scratch1/jjt_373/halo-carc/exploratory/gap-adv-${SLURM_JOB_ID}/
#SBATCH --job-name=HALO_GAP_ADV
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=24:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/gap-adv-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/gap-adv-%j.err
set -euo pipefail

if [[ -z "${HALO_GAP_ADV:-}" ]]; then
  echo "HALO_GAP_ADV is unset" >&2
  exit 2
fi
CODE="$HALO_GAP_ADV"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_GAP_ADV is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_GAP_ADV must not be the shared checkout" >&2
  exit 2
fi

# Modules and HALO_ROOT only. env.sh assigns HALO_CHECKOUT; override it below.
# shellcheck source=../../env.sh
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
export HALO_GAP_ADV="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "label=exploratory"
echo "development_data=true"
echo "exact_is_not_O1=true"
echo "fresh_proteome_search=false"
echo "O1=open"
echo "O8=open"
echo "O6_global_dependency=open"
echo "development_equality_is_not_O1=true"
echo "phase_c_job=14387477"
echo "phase_c_sufficiency=false"
echo "random_content_job=14394751"
echo "random_content_passed=false"
echo "registered=false"

DIAMOND="${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond"
OUT="${HALO_ROOT}/exploratory/gap-adv-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
mkdir -p -- "$OUT"
python3 -I "$CODE/carc/gap/adversarial/driver.py" "$OUT" "$DIAMOND"
