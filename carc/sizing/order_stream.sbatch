#!/bin/bash
# UniRef50 induced-order measurement. exploratory. s3=false. speed_claim=false.
#SBATCH --job-name=halo_order_u
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/order-uniref-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/order-uniref-%j.err
set -euo pipefail
CODE="$(realpath "${HALO_SIZING:?}")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"; halo_modules
export LC_ALL=C
FA0="${FA0:-/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948/from_xml_2026_03.fasta}"
FA1="${FA1:-/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz}"
OUT="/scratch1/jjt_373/halo-carc/exploratory/order-uniref-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"; echo "speed_claim=false"; echo "label=exploratory"
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
python3 -I "$CODE/carc/sizing/order_stream.py" \
  --fa0 "$FA0" --fa1 "$FA1" --out "$OUT" \
  --uniref-gate \
  --expect-sha256-0 75b84190495cfa2585767c6e09e001cf9cd18b5200d921b0fbbbcdd0d0c3d6bc \
  --expect-md5-1 0dd988dc772143255691f30c0fb9e396 \
  --expect-size-0 16956977217 \
  --expect-size-1 9182717121
