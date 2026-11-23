#!/bin/bash
# EXPLORATORY. Re-validate xml_to_fasta after Cluster: strip. Not S3.
# Prediction: SHA-256 byte identity vs official 2026_04 FASTA (md5 0dd988dc…).
# Kill if identity fails; no second fix in this job.
#SBATCH --job-name=halo_xml_strip
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/xml-cluster-strip-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/xml-cluster-strip-%j.err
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
cd "$CODE"

OUT="/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-${SLURM_JOB_ID:?}"
if [[ -e "$OUT" ]]; then echo "output exists: $OUT" >&2; exit 2; fi
mkdir -p "$OUT"

FASTA_GZ="/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz"
EXPECTED_MD5="0dd988dc772143255691f30c0fb9e396"
PRIOR_XML="/scratch1/jjt_373/halo-carc/exploratory/xml-val-2026_04-14455855/uniref50.xml.gz"
XML_URL="https://ftp.uniprot.org/pub/databases/uniprot/uniref/uniref50/uniref50.xml.gz"

echo "s3=false"
echo "speed_claim=false"
echo "task=xml_fasta_format_byte_identity_2026_04"
echo "registered_fix=cluster_strip_plus_backslash_pair"
echo "code=$CODE"

got_md5=$(md5sum "$FASTA_GZ" | awk '{print $1}')
if [[ "$got_md5" != "$EXPECTED_MD5" ]]; then
  echo "official FASTA md5 $got_md5 != $EXPECTED_MD5" >&2
  exit 2
fi
echo "official_fasta_md5_ok $got_md5"

if [[ -f "$PRIOR_XML" ]]; then
  XML="$PRIOR_XML"
  echo "xml_source=prior_14455855"
else
  curl -fsSL --retry 5 --retry-delay 10 "$XML_URL" -o "$OUT/uniref50_2026_04.xml.gz"
  XML="$OUT/uniref50_2026_04.xml.gz"
  echo "xml_source=ftp_download"
fi

export OUT FASTA_GZ EXPECTED_MD5 XML CODE

python3 - <<'PY'
import gzip
from pathlib import Path
import os
xml = Path(os.environ["XML"])
out = Path(os.environ["OUT"])
with gzip.open(xml, "rt", encoding="utf-8", errors="replace") as handle:
    head = handle.read(4096)
# Root attributes span multiple lines; do not stop at the XML declaration's ?> .
if 'version="2026_04"' not in head:
    raise SystemExit(f"XML head is not release 2026_04: {head[:400]!r}")
print("xml_release_ok 2026_04")
(out / "XML_RELEASE.txt").write_text(f"release: 2026_04\nxml: {xml}\n", encoding="utf-8")
PY

python3 -I "$CODE/carc/sizing/xml_to_fasta.py" --self-check
python3 -I "$CODE/carc/sizing/xml_to_fasta.py" --xml "$XML" --out "$OUT/from_xml_2026_04.fasta" \
  | tee "$OUT/convert_2026_04.txt"

python3 - <<'PY'
import gzip
import hashlib
import os
from pathlib import Path

out = Path(os.environ["OUT"])
official = Path(os.environ["FASTA_GZ"])
expected_md5 = os.environ["EXPECTED_MD5"]
conv = out / "from_xml_2026_04.fasta"

def sha256_stream(path, gzipped=False):
    digest = hashlib.sha256()
    opener = gzip.open if gzipped else open
    with opener(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()

off = sha256_stream(official, gzipped=True)
got = sha256_stream(conv, gzipped=False)
ok = off == got
lines = [
    "label: exploratory",
    "task: xml_fasta_format_byte_identity_2026_04",
    "registered_fix: cluster_strip_plus_backslash_pair",
    "xml_release: 2026_04",
    f"official_fasta_gz: {official}",
    f"official_gz_md5: {expected_md5}",
    f"official_decompressed_sha256: {off}",
    f"converted_sha256: {got}",
    f"byte_identity: {str(ok).lower()}",
]
(out / "COMPARE_2026_04.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("byte_identity", ok)
print("official", off)
print("converted", got)
if ok:
    raise SystemExit(0)

off_i = 0
first = None
with gzip.open(official, "rb") as a, conv.open("rb") as b:
    while True:
        ca = a.read(1 << 20)
        cb = b.read(1 << 20)
        if not ca and not cb:
            break
        n = min(len(ca), len(cb))
        for i in range(n):
            if ca[i] != cb[i]:
                first = off_i + i
                break
        if first is not None:
            break
        if len(ca) != len(cb):
            first = off_i + n
            break
        off_i += len(ca)
    if first is None:
        first = off_i

def ctx(path, offset, gzipped=False, before=200, after=200):
    opener = gzip.open if gzipped else open
    start = max(0, offset - before)
    with opener(path, "rb") as handle:
        handle.seek(start)
        return start, handle.read(before + after)

oa_s, oa = ctx(official, first, True)
_, ob = ctx(conv, first, False)
report = [
    f"first_diff_offset: {first}",
    f"context_start: {oa_s}",
    "OFFICIAL_REPR: " + repr(oa),
    "CONVERTED_REPR: " + repr(ob),
]
(out / "FIRST_DIFF.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
print("\n".join(report))
raise SystemExit(1)
PY

echo "identity_holds=true"
echo "xml_cluster_strip_2026_04: PASS"
# 2026_03 convert is a separate ≤8h task (xml_cluster_strip_2026_03.sbatch),
# submitted by the coordinator with --dependency=afterok on this job.
