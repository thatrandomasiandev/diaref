#!/bin/bash
# EXPLORATORY. Convert UniRef50 2026_03 XML after 2026_04 byte-identity PASS.
# Requires HALO_XML_STRIP_OUT pointing at the PASS directory with from_xml_2026_04.fasta.
# Not S3. Not a speed claim. ≤8h.
#SBATCH --job-name=halo_xml_03
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/xml-cluster-strip-03-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/xml-cluster-strip-03-%j.err
set -euo pipefail

if [[ -z "${HALO_SIZING:-}" || ! -d "$HALO_SIZING" ]]; then
  echo "HALO_SIZING is unset" >&2
  exit 2
fi
if [[ -z "${HALO_XML_STRIP_OUT:-}" || ! -d "$HALO_XML_STRIP_OUT" ]]; then
  echo "HALO_XML_STRIP_OUT unset or missing" >&2
  exit 2
fi
CODE="$(realpath "$HALO_SIZING")"
PRIOR="$(realpath "$HALO_XML_STRIP_OUT")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"
halo_modules
export HALO_SIZING="$CODE"
cd "$CODE"

if [[ ! -f "$PRIOR/COMPARE_2026_04.txt" ]] || ! grep -q 'byte_identity: true' "$PRIOR/COMPARE_2026_04.txt"; then
  echo "2026_04 byte identity did not pass; refusing 2026_03 convert" >&2
  exit 2
fi

OUT="$PRIOR"
FASTA_GZ="/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz"
TAR_URL="https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/release-2026_03/uniref/uniref2026_03.tar.gz"
XML03="$OUT/uniref50_2026_03.xml.gz"

echo "s3=false"
echo "speed_claim=false"
echo "task=xml_cluster_strip_convert_2026_03"
echo "prior=$PRIOR"
if git -C "$CODE" rev-parse HEAD >/dev/null 2>&1; then
  echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
  dirty="$(git -C "$CODE" status --porcelain)"
  if [[ -n "$dirty" ]]; then
    echo "clone_dirty=yes"
    echo "clone_diff:"
    printf '%s\n' "$dirty"
  else
    echo "clone_dirty=no"
  fi
else
  echo "clone_sha=unavailable"
fi

curl -fsSL --retry 5 --retry-delay 30 "$TAR_URL" \
  | tar -xzO uniref50.tar \
  | tar -xO uniref50.xml.gz \
  > "$XML03"

export OUT FASTA_GZ XML03 CODE
python3 - <<'PY'
import gzip
import os
from pathlib import Path
xml = Path(os.environ["XML03"])
with gzip.open(xml, "rt", encoding="utf-8", errors="replace") as handle:
    head = handle.read(4096)
if 'version="2026_03"' not in head:
    raise SystemExit(f"2026_03 XML head unexpected: {head[:400]!r}")
print("xml_release_ok 2026_03")
PY

python3 -I "$CODE/carc/sizing/xml_to_fasta.py" --xml "$XML03" --out "$OUT/from_xml_2026_03.fasta" \
  | tee "$OUT/convert_2026_03.txt"

python3 - <<'PY'
from __future__ import annotations
import hashlib
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

out = Path(os.environ["OUT"])
code = Path(os.environ["CODE"])
sys.path[:0] = [str(code), str(code / "engineering"), str(code / "nrec")]
import fast_update as F
import nrec as maintained_nrec
from carc.sizing.xml_to_fasta import fasta_name_from_xml, local, open_text

def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()

# Raw 2026_03 XML <name> stats (before formatting).
xml03 = Path(os.environ["XML03"])
n_name = 0
n_not_cluster = 0
n_has_doubled_backslash = 0
with open_text(xml03) as xml_handle:
    for _event, elem in ET.iterparse(xml_handle, events=("end",)):
        if local(elem.tag) != "entry":
            continue
        for child in elem:
            if local(child.tag) == "name" and child.text:
                raw = child.text.strip()
                n_name += 1
                if not raw.startswith("Cluster: "):
                    n_not_cluster += 1
                if "\\\\" in raw:  # two backslash chars in the XML text
                    n_has_doubled_backslash += 1
                break
        elem.clear()
print(
    f"xml03_names={n_name} not_starting_Cluster={n_not_cluster} "
    f"containing_doubled_backslash={n_has_doubled_backslash}"
)

fa03 = out / "from_xml_2026_03.fasta"
official04 = Path(os.environ["FASTA_GZ"])
e0 = F.read_fasta_fast(fa03)
e1 = F.read_fasta_fast(official04)
n0 = len(e0)
L0 = sum(len(r[2]) for r in e0)
md5_03 = md5_file(fa03)
print(f"2026_03 n={n0} L={L0} md5={md5_03}")

old_by = {r[0]: r for r in e0}
new_by = {r[0]: r for r in e1}
added = set(new_by) - set(old_by)
removed = set(old_by) - set(new_by)
common = set(new_by) & set(old_by)
seq_changed_ac = [a for a in common if old_by[a][2] != new_by[a][2]]
print(
    f"AC_churn added={len(added)} removed={len(removed)} "
    f"sequence_changed={len(seq_changed_ac)}"
)

sel = maintained_nrec.selection(e0, e1, 48, 36)
W = set(sel["delta"]) | set(sel["n_rec"])
delta = set(sel["delta"])
n_rec = set(sel["n_rec"])
old_token = {r[0]: r for r in e0}
seq_changed = header_only = added_w = window_only = 0
header_only_format_only = 0  # differ only by Cluster: and/or backslash pairing
for i in W:
    acc, header, seq = e1[i]
    if i in n_rec and i not in delta:
        window_only += 1
        continue
    old = old_token.get(acc)
    if old is None:
        added_w += 1
    elif old[2] != seq:
        seq_changed += 1
    elif old[1] != header:
        header_only += 1
        o_h, n_h = old[1], header

        def norm(h: str) -> str:
            x = h
            if x.startswith("Cluster: "):
                x = x[len("Cluster: ") :]
            return x.replace("\\\\", "\\")

        # Differ only by backslash pairing and/or a leading Cluster: prefix.
        if norm(o_h) == norm(n_h):
            header_only_format_only += 1
    else:
        raise SystemExit(f"unclassified delta index {i} {acc}")
print(
    f"W abs={len(W)} sequence_changed={seq_changed} header_only_changed={header_only} "
    f"added={added_w} window_only={window_only}"
)
print(f"W_header_only_format_only={header_only_format_only}")
(out / "PAIR_2026_03_2026_04.txt").write_text(
    "\n".join([
        "label: exploratory",
        "pair: 2026_03 -> 2026_04",
        f"2026_03_n: {n0}",
        f"2026_03_L: {L0}",
        f"2026_03_md5: {md5_03}",
        f"xml03_names: {n_name}",
        f"xml03_not_starting_Cluster: {n_not_cluster}",
        f"xml03_containing_doubled_backslash: {n_has_doubled_backslash}",
        f"AC_added: {len(added)}",
        f"AC_removed: {len(removed)}",
        f"AC_sequence_changed: {len(seq_changed_ac)}",
        f"W_abs: {len(W)}",
        f"W_sequence_changed: {seq_changed}",
        f"W_header_only_changed: {header_only}",
        f"W_header_only_format_only: {header_only_format_only}",
        f"W_added: {added_w}",
        f"W_window_only: {window_only}",
    ]) + "\n",
    encoding="utf-8",
)
print("pair_report_written")
PY

echo "xml_cluster_strip_2026_03: done"
