#!/bin/bash
# S2 exact-sharding grid. Development data. Not a speedup. Not O1.
# Requires carc/shard/cuts.json in this clone, written after the cut job.
#SBATCH --job-name=halo_shard_grid
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/shard-grid-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/shard-grid-%j.err
set -euo pipefail

if [[ -z "${HALO_SHARD:-}" ]]; then
  echo "HALO_SHARD is unset" >&2
  exit 2
fi
CODE="$HALO_SHARD"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_SHARD is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_SHARD must not be the shared checkout" >&2
  exit 2
fi

# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_SHARD="$CODE"
unset PYTHONPATH
cd "$CODE"
halo_node_facts
echo "code=$CODE"
echo "development data; not a speedup; EXACT is not O1"

CUTS="$CODE/carc/shard/cuts.json"
if [[ ! -f "$CUTS" ]]; then
  echo "INVALID_INPUT: cuts.json is not in this clone" >&2
  exit 2
fi
OUT="${HALO_ROOT}/exploratory/shard-grid-${SLURM_JOB_ID:?}"
mkdir -p -- "$OUT"
python3 -I carc/shard/execute.py "$OUT" \
  "${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond" \
  "$CUTS"
