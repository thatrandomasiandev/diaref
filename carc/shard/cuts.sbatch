#!/bin/bash
# S2 cut registration. Parses the pinned reference and the S0 TE stock.
# No DIAMOND search. Not a speedup.
#SBATCH --job-name=halo_shard_cuts
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/shard-cuts-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/shard-cuts-%j.err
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
echo "not a search; not a speedup"

OUT="${HALO_ROOT}/exploratory/shard-cuts-${SLURM_JOB_ID:?}"
mkdir -p -- "$OUT"
python3 -I carc/shard/split.py "$OUT/cuts.json"
cp -a "$OUT/cuts.json" "$OUT/cuts.json.done"
