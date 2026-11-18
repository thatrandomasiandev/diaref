#!/bin/bash
# Source pin only. No unit tests, no selector comparisons, no DIAMOND.
#SBATCH --job-name=halo_frontier_pin
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:10:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/frontier-pin-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/frontier-pin-%j.err
set -euo pipefail

CODE="${HALO_FRONTIER:?HALO_FRONTIER must name the isolated snapshot}"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "$SHARED" ]]; then
  echo "refusing the shared checkout" >&2
  exit 2
fi

# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
export HALO_FRONTIER="$CODE"
unset PYTHONPATH

OUT="${HALO_ROOT}/exploratory/frontier-pin-${SLURM_JOB_ID:?}"
mkdir -p -- "$OUT"
python3 -I /scratch1/jjt_373/halo-carc/exploratory/frontier-pin-src/pin_select_sets.py "$OUT"
