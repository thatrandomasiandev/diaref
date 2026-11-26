#!/bin/bash
# B1 header attribution. exploratory. s3=false. speed_claim=false.
#SBATCH --job-name=halo_pair_b1
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/pair-interpret-b1-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/pair-interpret-b1-%j.err
set -euo pipefail
CODE="$(realpath "${HALO_SIZING:?}")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"; halo_modules
OUT="/scratch1/jjt_373/halo-carc/exploratory/pair-interpret-b1-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
export OUT
export PRIOR_WORK="${PRIOR_WORK:-/scratch1/jjt_373/halo-carc/exploratory/pair-stream-full-14874901/work}"
export FA03="${FA03:-/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948/from_xml_2026_03.fasta}"
export FA04="${FA04:-/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz}"
export EXPECT_HEADER_ONLY=4001496
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
python3 -I "$CODE/carc/sizing/pair_interpret_b1.py"
