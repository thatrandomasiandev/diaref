#!/bin/bash
# Exploratory boundary factorial on development data.
# Not O1. Not S3. Not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
# The coordinator submits this script. This script does not submit, does not recompile,
# does not download the reference, and does not call the fresh proteome workloads.
#SBATCH --job-name=halo_boundary
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/boundary-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/boundary-%j.err
set -euo pipefail

# Non-exclusive: this script does not pass --exclusive.
# Experiment output: /scratch1/jjt_373/halo-carc/exploratory/boundary-${SLURM_JOB_ID}/

if [[ -z "${HALO_BOUNDARY:-}" ]]; then
  echo "HALO_BOUNDARY is unset" >&2
  exit 2
fi
CODE="$HALO_BOUNDARY"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_BOUNDARY is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_BOUNDARY must not be the shared checkout" >&2
  exit 2
fi

# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_BOUNDARY="$CODE"
if [[ "$(realpath "$HALO_CHECKOUT")" == "/scratch1/jjt_373/halo-carc/checkout" ]]; then
  echo "HALO_CHECKOUT is the shared checkout" >&2
  exit 2
fi
if [[ -d "$SHARED" && "$(realpath "$HALO_CHECKOUT")" == "$SHARED" ]]; then
  echo "HALO_CHECKOUT is the shared checkout" >&2
  exit 2
fi
unset PYTHONPATH
cd "$CODE"
halo_node_facts

echo "code=$CODE"
echo "label=exploratory"
echo "development_data=true"
echo "exact_is_not_O1=true"
echo "speed_claim=false"

DIAMOND="${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond"
BASE="${HALO_ROOT}/exploratory/boundary-${SLURM_JOB_ID:?}"
mkdir -p -- "$BASE"
python3 -I carc/boundary/driver.py "$BASE" "$DIAMOND"
