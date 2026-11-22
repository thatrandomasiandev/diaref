#!/bin/bash
# EXPLORATORY. Download UniRef50 current XML, convert, compare to official FASTA.
# Not S3. Not O1. Not a speed claim. Converter must already be registered.
#SBATCH --job-name=halo_xml_val_2026_04
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/xml-val-2026_04-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/xml-val-2026_04-%j.err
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
OUT="/scratch1/jjt_373/halo-carc/exploratory/xml-val-2026_04-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
XML_URL="https://ftp.uniprot.org/pub/databases/uniprot/uniref/uniref50/uniref50.xml.gz"
FASTA_GZ="/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz"
echo "s3=false"
echo "speed_claim=false"
echo "task=xml_to_fasta_byte_identity_2026_04"
curl -fsSL --retry 5 --retry-delay 10 "$XML_URL" -o "$OUT/uniref50.xml.gz"
python3 -I "$CODE/carc/sizing/xml_to_fasta.py" --xml "$OUT/uniref50.xml.gz" --out "$OUT/from_xml.fasta" \
  | tee "$OUT/convert.txt"
python3 - <<PY
import hashlib, gzip
from pathlib import Path
out = Path("$OUT")
official = Path("$FASTA_GZ")
conv = out / "from_xml.fasta"
h_off = hashlib.sha256()
with gzip.open(official, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h_off.update(chunk)
h_conv = hashlib.sha256()
with conv.open("rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h_conv.update(chunk)
off = h_off.hexdigest()
got = h_conv.hexdigest()
ok = off == got
(out / "COMPARE.txt").write_text(
    "\\n".join([
        "label: exploratory",
        "task: xml_to_fasta_byte_identity_2026_04",
        "registered_converter: true",
        f"official_fasta_gz: {official}",
        f"official_decompressed_sha256: {off}",
        f"converted_sha256: {got}",
        f"byte_identity: {str(ok).lower()}",
        f"usable: {str(ok).lower()}",
    ]) + "\\n",
    encoding="utf-8",
)
print("byte_identity", ok)
print("official", off)
print("converted", got)
raise SystemExit(0 if ok else 1)
PY
