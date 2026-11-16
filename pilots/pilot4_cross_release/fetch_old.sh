#!/bin/bash
# Fetch Swiss-Prot 2026_01 (old release) into ../pilot1_halo/inputs, next to the pilot-1 inputs.
set -euo pipefail
IN="$(cd "$(dirname "$0")/../pilot1_halo/inputs" && pwd)"
cd "${IN}"
if [ ! -f uniprot_sprot_2026_01.fasta.gz ]; then
  URL=https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/release-2026_01/knowledgebase/uniprot_sprot-only2026_01.tar.gz
  curl -fL --retry 3 -sS -o sprot_2026_01.tar.gz "${URL}"
  tar -xzf sprot_2026_01.tar.gz uniprot_sprot.fasta.gz
  mv uniprot_sprot.fasta.gz uniprot_sprot_2026_01.fasta.gz
  rm -f sprot_2026_01.tar.gz
fi
test "$(md5 -q uniprot_sprot_2026_01.fasta.gz)" = "5245b19456d9a063b13c46602269bc5f" \
  || { echo "STOP: Swiss-Prot 2026_01 md5 differs from v1"; exit 2; }
echo "ok $(stat -f %z uniprot_sprot_2026_01.fasta.gz) bytes"
