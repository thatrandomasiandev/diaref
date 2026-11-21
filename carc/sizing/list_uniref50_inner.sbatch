#!/bin/bash
# EXPLORATORY listing only. Not an extract. Not a measurement. Not S3.
# This job streams the 2026_03 outer archive path used by stream_uniref50_nested.sh:
# https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/release-2026_03/uniref/uniref2026_03.tar.gz
# It lists the inner uniref50.tar members as name, size, and type. It does not
# extract a FASTA, does not run gzip -t on a FASTA, and does not measure counts.
# Exit 0 does not require any member ending in uniref50.fasta.gz.
# Exit 2 is reserved here for a missing archive, a tar error, shared-checkout
# refusal, or invalid invocation.
# Submitter exports HALO_SIZING as an isolated clone. The job aborts when that
# checkout's realpath is /scratch1/jjt_373/halo-carc/checkout.
# Non-exclusive: this file does not pass --exclusive.
# Time is a descriptive bound for a streaming listing, not a speed claim, not O1,
# and not S3.
# Output: /scratch1/jjt_373/halo-carc/exploratory/uniref50-list-${SLURM_JOB_ID}/listing.tsv
#SBATCH --job-name=halo_uniref50_list
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/uniref50-list-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/uniref50-list-%j.err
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

HELPER="$CODE/carc/sizing/list_uniref50_inner.py"
if [[ ! -f "$HELPER" ]]; then
  echo "missing helper: $HELPER" >&2
  exit 2
fi
HELPER="$(realpath "$HELPER")"
case "$HELPER" in
  "$CODE"/carc/sizing/list_uniref50_inner.py) ;;
  *)
    echo "helper is outside HALO_SIZING" >&2
    exit 2
    ;;
esac

source "$CODE/carc/env.sh"
halo_modules
export HALO_CHECKOUT="$CODE"
export HALO_SIZING="$CODE"

mkdir -p /scratch1/jjt_373/halo-carc/logs
OUT="/scratch1/jjt_373/halo-carc/exploratory/uniref50-list-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then
  echo "refusing existing output directory: $OUT" >&2
  exit 2
fi
mkdir -p "$OUT"

TAR_URL="https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/release-2026_03/uniref/uniref2026_03.tar.gz"
OUTER_MEMBER="uniref50.tar"

set +e
curl -fsSL --retry 5 --retry-delay 10 "$TAR_URL" \
  | tar --force-local --warning=no-unknown-keyword --no-wildcards -xzO -f - -- "$OUTER_MEMBER" \
  | python3 -I "$HELPER" --out "$OUT/listing.tsv"
status=$?
set -e
if [[ "$status" -ne 0 ]]; then
  echo "listing pipeline exited $status" >&2
  exit 2
fi

echo "listing=$OUT/listing.tsv"
echo "extract=false"
echo "gzip_fasta_test=false"
echo "measurement=false"
