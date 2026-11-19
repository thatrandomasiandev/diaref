#!/bin/bash
# Exploratory letter-window diagnostic on development data.
# Not O1. Not S3. Not a speed claim. O1, O8, and the global-dependency part of O6 stay open.
# The coordinator submits this script. This script does not submit, does not recompile,
# does not download the reference, and does not call the fresh proteome workloads.
#SBATCH --job-name=halo_window2
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/window2-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/window2-%j.err
set -euo pipefail

# Non-exclusive: this script does not pass --exclusive.
# Experiment output: /scratch1/jjt_373/halo-carc/exploratory/window2-${SLURM_JOB_ID}/

if [[ -z "${HALO_WINDOW2:-}" ]]; then
  echo "HALO_WINDOW2 is unset" >&2
  exit 2
fi
CODE="$HALO_WINDOW2"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_WINDOW2 is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_WINDOW2 must not be the shared checkout" >&2
  exit 2
fi

# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_WINDOW2="$CODE"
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
BASE="${HALO_ROOT}/exploratory/window2-${SLURM_JOB_ID:?}"
mkdir -p -- "$BASE"
python3 -I carc/window2/driver.py "$BASE" "$DIAMOND"
