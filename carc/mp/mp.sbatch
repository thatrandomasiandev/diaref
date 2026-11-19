#!/bin/bash
# DIAMOND --multiprocessing against single-block stock.
# Durations are descriptive. This script does not divide them.
# The coordinator submits only after a reviewer reports blocking count 0.
# Submitter exports HALO_MP as the isolated clone.
#SBATCH --job-name=halo_mp
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=128G
#SBATCH --time=04:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/mp-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/mp-%j.err
set -euo pipefail

# Non-exclusive: this script does not pass --exclusive.
# 16 CPUs = 8 workers x --threads 2. 128G leaves half of a 256G node outside the request.
# 04:00:00 covers about 90 minutes of stock and multiprocessing rounds, with margin.

if [[ -z "${HALO_MP:-}" ]]; then
  echo "HALO_MP is unset" >&2
  exit 2
fi
CODE="$HALO_MP"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_MP is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_MP must not be the shared checkout" >&2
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
export HALO_MP="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "descriptive wall times; durations are not divided"

OUT="${HALO_ROOT}/exploratory/mp-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
mkdir -p -- "$OUT"
BIN="/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
python3 -I "$CODE/carc/mp/driver.py" "$OUT" "$BIN"
