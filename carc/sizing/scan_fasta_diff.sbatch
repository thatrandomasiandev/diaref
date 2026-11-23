#!/bin/bash
# EXPLORATORY. Full official-vs-converted FASTA record scan. Not S3. ≤8h.
#SBATCH --job-name=halo_fasta_scan
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/fasta-scan-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/fasta-scan-%j.err
set -euo pipefail
if [[ -z "${HALO_SIZING:-}" || ! -d "$HALO_SIZING" ]]; then
  echo "HALO_SIZING unset" >&2
  exit 2
fi
CODE="$(realpath "$HALO_SIZING")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"
halo_modules
cd "$CODE"
OUT="/scratch1/jjt_373/halo-carc/exploratory/fasta-scan-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"
echo "speed_claim=false"
OFFICIAL="/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz"
CONVERTED="/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14464678/from_xml_2026_04.fasta"
python3 -I "$CODE/carc/sizing/scan_fasta_diff.py" "$OFFICIAL" "$CONVERTED" "$OUT" | tee "$OUT/SCAN.json"
