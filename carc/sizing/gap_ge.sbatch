#!/bin/bash
# EXPLORATORY |G_E| count. No alignment. Not S3. Not a speed claim. Not O1.
#SBATCH --job-name=halo_uniref_ge
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/uniref-ge-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/uniref-ge-%j.err
set -euo pipefail
if [[ -z "${HALO_SIZING:-}" || ! -d "$HALO_SIZING" ]]; then
  echo "HALO_SIZING is unset" >&2
  exit 2
fi
CODE="$(realpath "$HALO_SIZING")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "refusing the shared checkout" >&2
  exit 2
fi
source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_SIZING="$CODE"
unset PYTHONPATH
OUT="/scratch1/jjt_373/halo-carc/exploratory/uniref-ge-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
python3 -I "$CODE/carc/sizing/gap_ge.py" "$OUT"
