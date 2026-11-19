#!/bin/bash
# S2b targeted synthetic pair. The registered replay rule on one edited Swiss-Prot.
# Not O1. Not S3. Not a speed claim. Durations are not divided.
# The coordinator submits this script. This script does not submit and does not recompile.
# Submitter exports HALO_S2B_TARGETED as the isolated clone.
#SBATCH --job-name=halo_s2b_targeted
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/s2b-targeted-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/s2b-targeted-%j.err
set -euo pipefail

# Non-exclusive: this script does not pass --exclusive.
# 8 CPUs are makedb --threads 8. blastp stays at --threads 2.
# 32G is one Swiss-Prot search plus the parsed reference and the synthetic copy.
# 06:00:00 is the wall-clock bound for the protocol inventory.
# Experiment output: /scratch1/jjt_373/halo-carc/exploratory/s2b-targeted-${SLURM_JOB_ID}/

if [[ -z "${HALO_S2B_TARGETED:-}" ]]; then
  echo "HALO_S2B_TARGETED is unset" >&2
  exit 2
fi
CODE="$HALO_S2B_TARGETED"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_S2B_TARGETED is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_S2B_TARGETED must not be the shared checkout" >&2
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
export HALO_S2B_TARGETED="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "label=exploratory"
echo "development_data=true"
echo "exact_is_not_O1=true"
echo "s3=false"
echo "speed_claim=false"

OUT="${HALO_ROOT}/exploratory/s2b-targeted-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
mkdir -p -- "$OUT"
BIN="/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
python3 -I "$CODE/carc/s2b_targeted/driver.py" "$OUT" "$BIN"
