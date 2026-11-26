#!/bin/bash
# B3 stock-mode equivalence gate. exploratory. s3=false. speed_claim=false.
#SBATCH --job-name=halo_pair_b3t
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/pair-interpret-b3-test-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/pair-interpret-b3-test-%j.err
set -euo pipefail
CODE="$(realpath "${HALO_SIZING:?}")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"; halo_modules
OUT="/scratch1/jjt_373/halo-carc/exploratory/pair-interpret-b3-test-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"; export OUT
export SWISS_2026_01="${SWISS_2026_01:-/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_01.fasta.gz}"
export SWISS_2026_03="${SWISS_2026_03:-/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz}"
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
python3 -I "$CODE/carc/sizing/test_pair_interpret_b3.py"
