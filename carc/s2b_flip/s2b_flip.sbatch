#!/bin/bash
# S2b flip releases. Two Swiss-Prot releases of the VHUA_METVO neighbor.
# Job 14394740 is the verification: exit 0, edits_remain, both d=1,
# registered false, run_main false. E1_del deletes the preceding neighbor.
# E1_mod keeps the accession and writes the flipping content.
# The measurement is the registration. The main cells have not run.
# Not O1. Not S3. Not a speed claim. Durations are not divided.
# This script does not submit a job and does not start S3.
# Submitter exports HALO_S2B_FLIP as the isolated clone.
# Verification is HALO_S2B_FLIP_VERIFY=1. This script does not pass
# --verify unless that variable is 1.
#SBATCH --job-name=halo_s2b_flip
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/s2b-flip-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/s2b-flip-%j.err
set -euo pipefail

# Non-exclusive: this script does not pass --exclusive.
# 8 CPUs are makedb --threads 8. blastp stays at --threads 2.
# 32G is one Swiss-Prot search plus the parsed reference and the edited copy.
# 06:00:00 is the wall-clock bound for the protocol inventory.
# Experiment output: /scratch1/jjt_373/halo-carc/exploratory/s2b-flip-${SLURM_JOB_ID}/

if [[ -z "${HALO_S2B_FLIP:-}" ]]; then
  echo "HALO_S2B_FLIP is unset" >&2
  exit 2
fi
CODE="$HALO_S2B_FLIP"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_S2B_FLIP is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_S2B_FLIP must not be the shared checkout" >&2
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
export HALO_S2B_FLIP="$CODE"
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
if [[ "${HALO_S2B_FLIP_VERIFY:-}" == "1" ]]; then
  echo "registered=false"
else
  echo "registered=true"
fi

OUT="${HALO_ROOT}/exploratory/s2b-flip-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
mkdir -p -- "$OUT"
BIN="/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
ARGS=("$OUT" "$BIN")
if [[ "${HALO_S2B_FLIP_VERIFY:-}" == "1" ]]; then
  ARGS+=(--verify)
fi
if [[ -n "${HALO_S2B_FLIP_PAIRS:-}" ]]; then
  ARGS+=(--pairs "$HALO_S2B_FLIP_PAIRS")
fi
python3 -I "$CODE/carc/s2b_flip/driver.py" "${ARGS[@]}"
