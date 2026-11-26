#!/bin/bash
# Equivalence tests for pair_stream (§6). Exploratory. s3=false. speed_claim=false.
# SUITE=synthetic|swiss|prefix
#SBATCH --job-name=halo_pair_test
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/pair-stream-test-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/pair-stream-test-%j.err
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
SUITE="${SUITE:-synthetic}"
OUT="/scratch1/jjt_373/halo-carc/exploratory/pair-stream-test-${SUITE}-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
export OUT
export SUITE
export PREFIX_M="${PREFIX_M:-2000000}"
export SWISS_2026_01="${SWISS_2026_01:-/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_01.fasta.gz}"
export SWISS_2026_03="${SWISS_2026_03:-/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz}"
export UNIREF_FA03="${UNIREF_FA03:-/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948/from_xml_2026_03.fasta}"
export UNIREF_FA04="${UNIREF_FA04:-/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz}"
echo "s3=false"
echo "speed_claim=false"
echo "label=exploratory"
echo "suite=$SUITE"
echo "out=$OUT"
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
# sacct MaxRSS is the memory record; GNU time is not on this image.
python3 -I "$CODE/carc/sizing/test_pair_stream.py"
echo "test_pair_stream: done"
