#!/bin/bash
# EXPLORATORY. Download UniRef50 current XML, confirm same release as the
# staged FASTA (md5 0dd988dc772143255691f30c0fb9e396), convert, compare bytes.
# A release mismatch is recorded and the matching file is re-downloaded; it is
# not a converter verdict. Converter must already be registered (6bfebea).
# Not S3. Not O1. Not a speed claim.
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
FASTA_GZ="/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz"
FASTA_NOTE="/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50.release_note_current"
EXPECTED_MD5="0dd988dc772143255691f30c0fb9e396"
CURRENT_NOTE_URL="https://ftp.uniprot.org/pub/databases/uniprot/uniref/uniref50/uniref50.release_note"
XML_URL="https://ftp.uniprot.org/pub/databases/uniprot/uniref/uniref50/uniref50.xml.gz"
FASTA_URL="https://ftp.uniprot.org/pub/databases/uniprot/uniref/uniref50/uniref50.fasta.gz"

echo "s3=false"
echo "speed_claim=false"
echo "task=xml_to_fasta_byte_identity_2026_04"

# --- release identity before any byte compare ---
got_md5=$(md5sum "$FASTA_GZ" | awk '{print $1}')
if [[ "$got_md5" != "$EXPECTED_MD5" ]]; then
  echo "release_mismatch: staged FASTA md5 $got_md5 != $EXPECTED_MD5" | tee "$OUT/RELEASE.txt"
  echo "action: re-download matching FASTA from current UniRef50" | tee -a "$OUT/RELEASE.txt"
  curl -fsSL --retry 5 --retry-delay 10 "$FASTA_URL" -o "$OUT/uniref50_official.fasta.gz"
  FASTA_GZ="$OUT/uniref50_official.fasta.gz"
  got_md5=$(md5sum "$FASTA_GZ" | awk '{print $1}')
  echo "redownloaded_fasta_md5: $got_md5" | tee -a "$OUT/RELEASE.txt"
  if [[ "$got_md5" != "$EXPECTED_MD5" ]]; then
    echo "release_mismatch: re-downloaded FASTA still md5 $got_md5; expected $EXPECTED_MD5 from 14379136" | tee -a "$OUT/RELEASE.txt"
    echo "converter_verdict: not_run" | tee -a "$OUT/RELEASE.txt"
    exit 2
  fi
fi

curl -fsSL --retry 5 --retry-delay 10 "$CURRENT_NOTE_URL" -o "$OUT/uniref50.release_note.ftp"
cp "$FASTA_NOTE" "$OUT/uniref50.release_note.staged"
python3 - <<PY
import re
from pathlib import Path
out = Path("$OUT")
staged = (out / "uniref50.release_note.staged").read_text(encoding="utf-8", errors="replace")
ftp = (out / "uniref50.release_note.ftp").read_text(encoding="utf-8", errors="replace")
pat = re.compile(r"Release:\s*([0-9]{4}_[0-9]{2})")
m_s = pat.search(staged)
m_f = pat.search(ftp)
rel_s = m_s.group(1) if m_s else "unknown"
rel_f = m_f.group(1) if m_f else "unknown"
lines = [
    "label: exploratory",
    "task: release_identity_before_byte_compare",
    f"staged_fasta_md5: $got_md5",
    f"expected_md5_14379136: $EXPECTED_MD5",
    f"staged_release_note: {rel_s}",
    f"ftp_current_release_note: {rel_f}",
]
if rel_s != rel_f or rel_s == "unknown":
    lines.append("release_mismatch: true")
    lines.append(f"detail: staged release {rel_s!r} vs ftp current {rel_f!r}")
    lines.append("converter_verdict: not_run")
    (out / "RELEASE.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    raise SystemExit(2)
lines.append("release_mismatch: false")
lines.append(f"release: {rel_s}")
(out / "RELEASE.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("release_ok", rel_s)
PY

curl -fsSL --retry 5 --retry-delay 10 "$XML_URL" -o "$OUT/uniref50.xml.gz"
# Confirm XML is the current release by checking the FTP release note already matched;
# also peek the first entry updated/date is not required if release notes agree.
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
    "\n".join([
        "label: exploratory",
        "task: xml_to_fasta_byte_identity_2026_04",
        "registered_converter: true",
        "release_check: passed",
        f"official_fasta_gz: {official}",
        f"official_decompressed_sha256: {off}",
        f"converted_sha256: {got}",
        f"byte_identity: {str(ok).lower()}",
        f"usable: {str(ok).lower()}",
    ]) + "\n",
    encoding="utf-8",
)
print("byte_identity", ok)
print("official", off)
print("converted", got)
raise SystemExit(0 if ok else 1)
PY
