#!/bin/bash
# EXPLORATORY UniRef50 2026_04 sizing. Not S3. Not a speed claim. Not O1.
# This array does not read the 2026_03 archive and does not download UniRef.
# It reads only the already staged 2026_04 FASTA:
# /scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz
# The file identity checked by the driver is 9182717121 bytes and md5
# 0dd988dc772143255691f30c0fb9e396, with 41,243,524 clusters in the local note.
#
# Array map:
#   0  A   Count n and L for the 2026_04 FASTA. Identity is not required.
#   1  B   Gap census at (16,32) and rho_E=(48,36). The full-file census is
#          not claimed under the 8h cap; the driver records a declared prefix.
#   2  C   Halo-cost ratio |H|_rho_E / |H|_(16,32) on the same declared prefix.
#   3  D0  Single-block probe L'=1e9 letters, -b=1.
#   4  D1  Single-block probe L'=2e9 letters, -b=2.
#   5  D2  Single-block probe L'=4e9 letters, -b=4.
#   6  D3  Single-block probe L'=8e9 letters, -b=8.
#   7  D4  Single-block probe L'=16e9 letters, -b=16.
#
# The DIAMOND rungs use query W1 as read from carc/mp/PROTOCOL.md and
# halo.contract.THETA_NR with -b overwritten. -b is at least L'/1e9.
# L* = max {L' : MaxRSS(L') <= 0.9*256*10^9}. The driver writes L* only when
# every feasible rung has completed; if a rung did not run, L* is not invented.
# --mem=240G places the 230400000000-byte cut inside the allocation. A smaller
# memory request cannot observe L*. This 240G request may queue.
# Time is a descriptive cap, not a speed claim, not O1, and not S3.
# Submitter exports HALO_SIZING as an isolated clone. The job aborts when that
# checkout's realpath is /scratch1/jjt_373/halo-carc/checkout.
# Non-exclusive: this file does not pass --exclusive.
#SBATCH --job-name=halo_uniref50_2026_04
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=240G
#SBATCH --time=08:00:00
#SBATCH --array=0-7
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/uniref50-2026-04-%A_%a.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/uniref50-2026-04-%A_%a.err
set -euo pipefail

if [[ -z "${HALO_SIZING:-}" ]]; then
  echo "HALO_SIZING is unset" >&2
  exit 2
fi
if [[ ! -d "$HALO_SIZING" ]]; then
  echo "HALO_SIZING is not a directory: $HALO_SIZING" >&2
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

DRIVER="$CODE/carc/sizing/uniref50_2026_04_driver.py"
if [[ ! -f "$DRIVER" ]]; then
  echo "missing driver: $DRIVER" >&2
  exit 2
fi
DRIVER="$(realpath "$DRIVER")"
case "$DRIVER" in
  "$CODE"/carc/sizing/uniref50_2026_04_driver.py) ;;
  *)
    echo "driver is outside HALO_SIZING" >&2
    exit 2
    ;;
esac

source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_SIZING="$CODE"
unset PYTHONPATH

mkdir -p /scratch1/jjt_373/halo-carc/logs
ARRAY_JOB="${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:?}}"
OUT="/scratch1/jjt_373/halo-carc/exploratory/uniref50-2026-04-${ARRAY_JOB}"
mkdir -p "$OUT"

echo "out=$OUT"
echo "array_task=${SLURM_ARRAY_TASK_ID:?}"
echo "label=exploratory"
echo "s3=false"
echo "speed_claim=false"
echo "O1=open"
echo "time_request=08:00:00"
echo "cpus_per_task=${SLURM_CPUS_PER_TASK:-8}"
echo "mem_request=240G"

python3 -I "$DRIVER" "$OUT" "$SLURM_ARRAY_TASK_ID"
