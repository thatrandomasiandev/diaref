#!/bin/bash
# EXPLORATORY. Same rung as probe_2e9_Q / job 14455791, but --mem=128G.
# L'=2e9 under theta*_nr (--algo 0) with query Q. Not S3. Not a speed claim.
# Gate check: S3 needs only "2e9 fits". Exact L* unmeasured if this completes.
#SBATCH --job-name=halo_uniref_2e9Q_128
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=128G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/uniref-probe-2e9Q-128G-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/uniref-probe-2e9Q-128G-%j.err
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
export HALO_PROBE_MEM=128G
export HALO_PROBE_QUERY=/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/Q.faa
unset PYTHONPATH
OUT="/scratch1/jjt_373/halo-carc/exploratory/uniref-probe-2e9Q-128G-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"
echo "speed_claim=false"
echo "L_prime=2000000000"
echo "mem_request=128G"
echo "theta_star_nr=true"
echo "query=Q"
echo "query_letters=69693739"
echo "copy_of=14455791"
python3 -I "$CODE/carc/sizing/uniref50_2026_04_driver.py" "$OUT" probe 2000000000
