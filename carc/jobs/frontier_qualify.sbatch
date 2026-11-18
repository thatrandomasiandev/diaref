#!/bin/bash
# Frontier qualification. One descriptive run. Not a speedup.
# Submitter exports HALO_FRONTIER as the isolated clone.
#SBATCH --job-name=halo_frontier
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/frontier-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/frontier-%j.err
set -euo pipefail

CODE="${HALO_FRONTIER:?HALO_FRONTIER must name the isolated clone}"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_FRONTIER is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_FRONTIER must not be the shared checkout" >&2
  exit 2
fi

# Modules and HALO_ROOT only. env.sh assigns HALO_CHECKOUT; override it below.
# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "${HALO_CHECKOUT:-}" ]]; then
  echo "refusing to run from the shared checkout" >&2
  exit 2
fi
if [[ -d "${HALO_CHECKOUT:-}" && "$CODE" == "$(realpath "$HALO_CHECKOUT")" ]]; then
  echo "refusing to run from the shared checkout" >&2
  exit 2
fi
export HALO_CHECKOUT="$CODE"
export HALO_FRONTIER="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
lscpu | grep -m1 '^Model name' || true
squeue -w "$(hostname -s)" || true

OUT="${HALO_ROOT}/exploratory/frontier-${SLURM_JOB_ID:?}"
mkdir -p -- "$OUT"
python3 -I carc/frontier/qualify.py "$OUT" "${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond"
