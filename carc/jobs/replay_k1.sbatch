#!/bin/bash
# Draft replay k=1 qualification. Not a speedup. Not registered until
# carc/replay/REGISTERED.json exists; qualify.py then exits 2.
# Submitter exports HALO_REPLAY as the isolated clone.
#SBATCH --job-name=replay_k1
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/replay-k1-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/replay-k1-%j.err
set -euo pipefail

CODE="${HALO_REPLAY:?HALO_REPLAY must name the isolated clone}"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_REPLAY is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_REPLAY must not be the shared checkout" >&2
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
export HALO_REPLAY="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "HALO_REPLAY=$HALO_REPLAY"
lscpu | grep -m1 '^Model name' || true
squeue -w "$(hostname -s)" || true

OUT="${HALO_ROOT}/exploratory/replay-k1-${SLURM_JOB_ID:?}"
mkdir -p -- "$OUT"
python3 -I carc/replay/qualify.py "$OUT" "${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond"
