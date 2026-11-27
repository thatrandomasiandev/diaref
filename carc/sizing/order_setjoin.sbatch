#!/bin/bash
#SBATCH --job-name=halo_setjoin
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/order-setjoin-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/order-setjoin-%j.err
# exploratory. s3=false. speed_claim=false.
set -euo pipefail
CODE="$(realpath "${HALO_SIZING:?}")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"; halo_modules
export LC_ALL=C
PRIOR="${PRIOR:-/scratch1/jjt_373/halo-carc/exploratory/order-uniref-14954459}"
OUT="/scratch1/jjt_373/halo-carc/exploratory/order-setjoin-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"; echo "speed_claim=false"; echo "label=exploratory"
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
python3 -I "$CODE/carc/sizing/order_setjoin.py" \
  --prior "$PRIOR" --out "$OUT" --before 8 --after 8 --uniref-gate
