#!/bin/bash
# EXPLORATORY. Streaming pair analysis 2026_03→2026_04 on pre-converted FASTA.
# Does not re-download or re-convert. Reads frozen 14470948 outputs read-only.
# Not S3. Not O1. No speed claim. ≤8h, 16G, predicted peak ≤12 GiB.
#SBATCH --job-name=halo_pair_stream
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/pair-stream-full-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/pair-stream-full-%j.err
set -euo pipefail
if [[ -z "${HALO_SIZING:-}" || ! -d "$HALO_SIZING" ]]; then
  echo "HALO_SIZING is unset" >&2
  exit 2
fi
CODE="$(realpath "$HALO_SIZING")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"
halo_modules
export HALO_SIZING="$CODE"
cd "$CODE"

PRIOR="${HALO_PAIR_PRIOR:-/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948}"
FA03="$PRIOR/from_xml_2026_03.fasta"
XML03="$PRIOR/uniref50_2026_03.xml.gz"
FA04="${HALO_PAIR_FA04:-/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz}"
OUT="/scratch1/jjt_373/halo-carc/exploratory/pair-stream-full-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"

echo "s3=false"
echo "speed_claim=false"
echo "label=exploratory"
echo "task=pair_stream_full_2026_03_2026_04"
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
echo "prior=$PRIOR"
echo "out=$OUT"

# Refuse if 2026_04 identity did not hold (same guard as the old afterok path).
if [[ ! -f "$PRIOR/COMPARE_2026_04.txt" ]] || ! grep -q 'byte_identity: true' "$PRIOR/COMPARE_2026_04.txt"; then
  echo "2026_04 byte identity did not pass; refusing pair analysis" >&2
  exit 2
fi
test -f "$FA03" && test -f "$XML03" && test -f "$FA04"

# sacct MaxRSS is the memory record; GNU time is not on this image.
python3 -I "$CODE/carc/sizing/pair_stream.py" \
  --fa03 "$FA03" --fa04 "$FA04" --xml03 "$XML03" --out "$OUT" \
  --before 48 --after 36 \
  --pair-name PAIR_2026_03_2026_04.txt

echo "pair_stream_full: done"
