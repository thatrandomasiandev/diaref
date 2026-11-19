#!/bin/bash
# Unit tests for the unqualification r2 checks. Not a qualification.
# Existing indexes are not relabelled. Timing is not a claim.
#SBATCH --job-name=halo_maint_r2
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:20:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/maint-r2-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/maint-r2-%j.err
set -euo pipefail

CODE="${HALO_MAINT:?HALO_MAINT must name the isolated clone}"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_MAINT is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "refusing the shared checkout" >&2
  exit 2
fi
# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_MAINT="$CODE"
unset PYTHONPATH
cd "$CODE"
echo "code=$CODE"
echo "not a qualification"
shasum -a 256 halo/contract.py halo/update.py nrec/nrec.py engineering/fast_update.py
exec bash carc/maint/run_tests.sh
