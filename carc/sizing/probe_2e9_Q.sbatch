#!/bin/bash
# EXPLORATORY. L'=2e9 under theta*_nr (--algo 0) with the largest S3 query group Q.
# Not S3. Not a speed claim. Not O1.
# Query letters = 69693739 (Q). W1 (308771) is query_underscaled and void for L*.
# --mem=240G so an OOM below the 230.4 GB RSS cut is not mistaken for L*.
#SBATCH --job-name=halo_uniref_probe_2e9Q
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=240G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/uniref-probe-2e9Q-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/uniref-probe-2e9Q-%j.err
set -euo pipefail
if [[ -z "${HALO_SIZING:-}" || ! -d "$HALO_SIZING" ]]; then
  echo "HALO_SIZING is unset" >&2
  exit 2
fi
CODE="$(realpath "$HALO_SIZING")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
SHARED_REAL="$SHARED"
if [[ -d "$SHARED" ]]; then
  SHARED_REAL="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "$SHARED" || "$CODE" == "$SHARED_REAL" ]]; then
  echo "refusing the shared checkout" >&2
  exit 2
fi
source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_SIZING="$CODE"
export HALO_PROBE_MEM=240G
export HALO_PROBE_QUERY=/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/Q.faa
unset PYTHONPATH
OUT="/scratch1/jjt_373/halo-carc/exploratory/uniref-probe-2e9Q-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"
echo "speed_claim=false"
echo "L_prime=2000000000"
echo "mem_request=240G"
echo "theta_star_nr=true"
echo "query=Q"
echo "query_letters=69693739"
python3 -I "$CODE/carc/sizing/uniref50_2026_04_driver.py" "$OUT" probe 2000000000
