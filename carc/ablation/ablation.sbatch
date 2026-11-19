#!/bin/bash
# S0 halo ablation. Not a speedup. Not a timing result.
# Submitter exports HALO_ABLATION as this clone. Without carc/ablation/REGISTERED.json
# the driver exits 2 and writes no result.json.
#SBATCH --job-name=halo_ablation
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/ablation-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/ablation-%j.err
set -euo pipefail

if [[ -z "${HALO_ABLATION:-}" ]]; then
  echo "HALO_ABLATION is unset" >&2
  exit 2
fi
CODE="$HALO_ABLATION"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_ABLATION is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_ABLATION must not be the shared checkout" >&2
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
export HALO_ABLATION="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "not a speedup; not a timing result"

OUT="${HALO_ROOT}/exploratory/ablation-${SLURM_JOB_ID:?}"
mkdir -p -- "$OUT"
python3 -I carc/ablation/qualify.py "$OUT" \
  "${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond"
