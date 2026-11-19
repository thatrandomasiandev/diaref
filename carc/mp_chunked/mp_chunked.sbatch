#!/bin/bash
# DIAMOND --multiprocessing with the registered block sizes.
# A measurement. Not a novelty claim, not O1, not S3, and not a speed claim.
# Durations are descriptive. This script does not divide them.
# The coordinator submits only after a reviewer reports blocking count 0.
# Submitter exports HALO_MP_CHUNKED as the isolated clone.
#SBATCH --job-name=halo_mp_chunked
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=128G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/mp-chunked-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/mp-chunked-%j.err
set -euo pipefail

# Non-exclusive: this script does not pass --exclusive.
# 16 CPUs = 8 workers x --threads 2. Memory is 128G.
# 08:00:00 is the registered bound. wall_s is descriptive.

if [[ -z "${HALO_MP_CHUNKED:-}" ]]; then
  echo "HALO_MP_CHUNKED is unset" >&2
  exit 2
fi
CODE="$HALO_MP_CHUNKED"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_MP_CHUNKED is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_MP_CHUNKED must not be the shared checkout" >&2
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
export HALO_MP_CHUNKED="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "descriptive wall times; durations are not divided"

OUT="${HALO_ROOT}/exploratory/mp-chunked-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
mkdir -p -- "$OUT"
BIN="/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
python3 -I "$CODE/carc/mp_chunked/driver.py" "$OUT" "$BIN"
