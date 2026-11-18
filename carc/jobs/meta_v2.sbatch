#!/bin/bash
# Schema-2 qualification draft. One exploratory run. Not a speedup.
# Do not submit this draft. A registration file is required before a run.
# Submitter exports HALO_META as the isolated clone.
#SBATCH --job-name=halo_meta_v2
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/meta-v2-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/meta-v2-%j.err
set -euo pipefail

CODE="${HALO_META:?HALO_META must name the isolated clone}"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_META is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_META must not be the shared checkout" >&2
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
export HALO_META="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
lscpu | grep -m1 '^Model name' || true
squeue -w "$(hostname -s)" || true

OUT="${HALO_ROOT}/exploratory/meta-v2-${SLURM_JOB_ID:?}"
mkdir -p -- "$OUT"
python3 -I carc/meta/qualify.py "$OUT" "${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond"
