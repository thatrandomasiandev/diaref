#!/bin/bash
# Download and build pilot-1 inputs into ./inputs (not run automatically; needs network).
#   1. DIAMOND v2.2.5 source -> build with cmake
#   2. UniProt Swiss-Prot release 2026_03 FASTA (from the previous_releases archive)
#   3. NCBI RefSeq GCF_002853805.1 protein FASTA
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
IN="${HERE}/inputs"
mkdir -p "${IN}"
cd "${IN}"

# 1. DIAMOND 2.2.5
if [ ! -x diamond ]; then
  git clone --depth 1 --branch v2.2.5 https://github.com/bbuchfink/diamond.git diamond-src
  cmake -S diamond-src -B diamond-build -DCMAKE_BUILD_TYPE=Release
  cmake --build diamond-build -j 8
  cp diamond-build/diamond ./diamond
fi
./diamond version

# 2. Swiss-Prot 2026_03. The archive tarball also holds the .dat flatfile; we keep only the FASTA.
if [ ! -f uniprot_sprot_2026_03.fasta.gz ]; then
  URL=https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/release-2026_03/knowledgebase/uniprot_sprot-only2026_03.tar.gz
  curl -fL --retry 3 -o sprot_2026_03.tar.gz "${URL}"
  tar -xzf sprot_2026_03.tar.gz uniprot_sprot.fasta.gz
  mv uniprot_sprot.fasta.gz uniprot_sprot_2026_03.fasta.gz
  rm -f sprot_2026_03.tar.gz
fi
test "$(stat -f %z uniprot_sprot_2026_03.fasta.gz)" = "93801562" \
  || { echo "STOP: Swiss-Prot 2026_03 size differs from v1 (93801562)"; exit 2; }

# 3. Query genome
if [ ! -f GCF_002853805.1_protein.faa.gz ]; then
  BASE=https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/002/853/805
  DIR=$(curl -fsL "${BASE}/" | grep -o 'GCF_002853805\.1_[^/"]*' | head -1)
  curl -fL --retry 3 -o GCF_002853805.1_protein.faa.gz "${BASE}/${DIR}/${DIR}_protein.faa.gz"
fi
test "$(stat -f %z GCF_002853805.1_protein.faa.gz)" = "1074926" \
  || echo "NOTE: query genome size differs from v1 (1074926); recorded, not fatal"

md5 -r diamond uniprot_sprot_2026_03.fasta.gz GCF_002853805.1_protein.faa.gz | tee input_md5.txt
