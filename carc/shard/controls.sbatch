#!/bin/bash
# S2 controls: halo-off, unpinned, stock multi-block.
# Naive merge is a separate invocation after the grid, with HALO_GRID set.
# Not a speedup.
#SBATCH --job-name=halo_shard_controls
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/shard-controls-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/shard-controls-%j.err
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
echo "controls; not a speedup"

CUTS="$CODE/carc/shard/cuts.json"
if [[ ! -f "$CUTS" ]]; then
  echo "INVALID_INPUT: cuts.json is not in this clone" >&2
  exit 2
fi
DIAMOND="${HALO_ROOT}/build/diamond-14307442/diamond/build/diamond"
BASE="${HALO_ROOT}/exploratory/shard-controls-${SLURM_JOB_ID:?}"
mkdir -p -- "$BASE"

if [[ -n "${HALO_GRID:-}" ]]; then
  python3 -I carc/shard/controls.py naive "$BASE/naive" "$DIAMOND" "$CUTS" "$HALO_GRID"
  exit 0
fi

set +e
python3 -I carc/shard/controls.py dependency "$BASE/dependency" "$DIAMOND" "$CUTS"
dependency_status=$?
set -e
if [[ "$dependency_status" -eq 3 ]]; then
  echo "EXACT failure; remaining controls were not started"
  exit 0
fi
if [[ "$dependency_status" -ne 0 ]]; then
  exit "$dependency_status"
fi
python3 -I carc/shard/controls.py halo-off "$BASE/halo-off" "$DIAMOND" "$CUTS"
python3 -I carc/shard/controls.py unpinned "$BASE/unpinned" "$DIAMOND" "$CUTS"
python3 -I carc/shard/controls.py multiblock "$BASE/multiblock" "$DIAMOND" "$CUTS"
