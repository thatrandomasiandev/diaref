#!/bin/bash
#SBATCH --job-name=halo_samp_u
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/sample-order-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/sample-order-%j.err
# exploratory. s3=false. speed_claim=false. Not an S3 search. HALO_S3_SUBMIT is not read.
set -euo pipefail
CODE="$(realpath "${HALO_SIZING:?}")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"; halo_modules
export LC_ALL=C
FA0="${FA0:-/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948/from_xml_2026_03.fasta}"
FA1="${FA1:-/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz}"
OUT="/scratch1/jjt_373/halo-carc/exploratory/sample-order-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"; echo "speed_claim=false"; echo "label=exploratory"
echo "m_D=8"
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
# input digests before any sampling
python3 -I - <<PY
import hashlib, sys
from pathlib import Path
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for c in iter(lambda: f.read(1<<20), b""):
            h.update(c)
    return h.hexdigest()
def md5(p):
    h=hashlib.md5()
    with open(p,"rb") as f:
        for c in iter(lambda: f.read(1<<20), b""):
            h.update(c)
    return h.hexdigest()
s0=sha("$FA0"); m1=md5("$FA1")
print("sha256_0", s0)
print("md5_1", m1)
exp0="75b84190495cfa2585767c6e09e001cf9cd18b5200d921b0fbbbcdd0d0c3d6bc"
exp1="0dd988dc772143255691f30c0fb9e396"
if s0!=exp0 or m1!=exp1:
    print("INPUT_SHA_MISMATCH", file=sys.stderr)
    sys.exit(2)
print("INPUT_SHA_OK")
PY
python3 -I "$CODE/carc/sizing/sample_em.py" --source "$FA0" --m 8 --dest "$OUT/E8_2026_03.fa"
python3 -I "$CODE/carc/sizing/sample_em.py" --source "$FA1" --m 8 --dest "$OUT/E8_2026_04.fa"
python3 -I "$CODE/carc/sizing/order_stream.py" \
  --fa0 "$OUT/E8_2026_03.fa" --fa1 "$OUT/E8_2026_04.fa" --out "$OUT/order"
python3 -I "$CODE/carc/sizing/order_letters.py" \
  --prior "$OUT/order" --out "$OUT/letters"
echo "sample_order_done"
