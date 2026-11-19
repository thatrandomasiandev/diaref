#!/bin/bash
# S2b development pair. Ordered bytes or stop. EXACT is not O1.
# Durations are descriptive. This script does not divide them.
# The coordinator submits only after a reviewer reports blocking count 0.
# Submitter exports HALO_S2B as the isolated clone.
#SBATCH --job-name=halo_s2b
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/s2b-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/s2b-%j.err
set -euo pipefail

# Non-exclusive: this script does not pass --exclusive.
# 8 CPUs are makedb --threads 8. blastp stays at --threads 2.
# 32G is one Swiss-Prot search plus both parsed releases.
# 06:00:00 is the wall-clock bound for the protocol inventory.

if [[ -z "${HALO_S2B:-}" ]]; then
  echo "HALO_S2B is unset" >&2
  exit 2
fi
CODE="$HALO_S2B"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_S2B is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_S2B must not be the shared checkout" >&2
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
export HALO_S2B="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "development EXACT is not O1; descriptive wall times; durations are not divided"

OUT="${HALO_ROOT}/exploratory/s2b-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
mkdir -p -- "$OUT"
BIN="/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
python3 -I "$CODE/carc/s2b/driver.py" "$OUT" "$BIN"
