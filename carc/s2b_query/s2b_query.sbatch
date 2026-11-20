#!/bin/bash
# S2b query axis. E0 = E1 = Swiss-Prot 2026_03; Q0 is W1; only Q changes.
# Not O1. Not S3. Development equality only. No timing is recorded.
# This script does not submit a job.
# Submitter exports HALO_S2B_QUERY as an isolated clone, never the shared checkout.
# Verification is HALO_S2B_QUERY_VERIFY=1 (--verify) or
# HALO_S2B_QUERY_VERIFY_REVERSE=1 (--verify-reverse). Neither runs the main cells.
# The main cells need HALO_S2B_QUERY_VERIFIED, the path of a verification
# result.json whose outcome is EDITS_REMAIN.
#SBATCH --job-name=halo_s2b_query
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/s2b-query-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/s2b-query-%j.err
set -euo pipefail

# Non-exclusive: the allocation does not request whole nodes.
# 8 CPUs are makedb --threads 8. blastp stays at --threads 2.
# 32G is one Swiss-Prot search plus the parsed reference and the edited copy.
# Output: /scratch1/jjt_373/halo-carc/exploratory/s2b-query-${SLURM_JOB_ID}/

if [[ -z "${HALO_S2B_QUERY:-}" ]]; then
  echo "HALO_S2B_QUERY is unset" >&2
  exit 2
fi
CODE="$HALO_S2B_QUERY"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "HALO_S2B_QUERY is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "HALO_S2B_QUERY must not be the shared checkout" >&2
  exit 2
fi

# Modules and HALO_ROOT only. env.sh assigns HALO_CHECKOUT; override it below.
# shellcheck source=../env.sh
source "$CODE/carc/env.sh"
halo_modules
halo_node_facts || true
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "${HALO_CHECKOUT:-}" ]]; then
  echo "refusing to run from the shared checkout" >&2
  exit 2
fi
if [[ -d "${HALO_CHECKOUT:-}" && "$CODE" == "$(realpath "$HALO_CHECKOUT")" ]]; then
  echo "refusing to run from the shared checkout" >&2
  exit 2
fi
export HALO_CHECKOUT="$CODE"
export HALO_S2B_QUERY="$CODE"
unset PYTHONPATH
cd "$CODE"

echo "code=$CODE"
echo "HALO_ROOT=${HALO_ROOT:?}"
echo "HALO_CHECKOUT=$HALO_CHECKOUT"
echo "label=exploratory"
echo "development_data=true"
echo "exact_is_not_O1=true"
echo "s3=false"
if [[ "${HALO_S2B_QUERY_VERIFY:-}" == "1" || "${HALO_S2B_QUERY_VERIFY_REVERSE:-}" == "1" ]]; then
  echo "registered=false"
  echo "main_cells=not_run"
else
  echo "registered=true"
fi

OUT="${HALO_ROOT}/exploratory/s2b-query-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "output directory already exists: $OUT" >&2
  exit 2
fi
BIN="/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
ARGS=("$OUT" "$BIN")
if [[ "${HALO_S2B_QUERY_VERIFY_REVERSE:-}" == "1" ]]; then
  ARGS+=(--verify-reverse)
elif [[ "${HALO_S2B_QUERY_VERIFY:-}" == "1" ]]; then
  ARGS+=(--verify)
else
  if [[ -z "${HALO_S2B_QUERY_VERIFIED:-}" ]]; then
    echo "HALO_S2B_QUERY_VERIFIED is unset; the main cells need a verification result" >&2
    exit 2
  fi
  ARGS+=(--verified "$HALO_S2B_QUERY_VERIFIED")
fi
python3 -I "$CODE/carc/s2b_query/driver.py" "${ARGS[@]}"
