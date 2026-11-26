#!/bin/bash
# B3 UniRef-scale counterfactual identity. exploratory. s3=false. speed_claim=false.
# counterfactual_identity=true. Skips xml03 (not needed for |W'|/n1).
#SBATCH --job-name=halo_pair_b3
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/pair-interpret-b3-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/pair-interpret-b3-%j.err
set -euo pipefail
CODE="$(realpath "${HALO_SIZING:?}")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"; halo_modules
FA03="${FA03:-/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948/from_xml_2026_03.fasta}"
FA04="${FA04:-/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz}"
OUT="/scratch1/jjt_373/halo-carc/exploratory/pair-interpret-b3-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
MODE="${MODE:-cf}"
echo "s3=false"; echo "speed_claim=false"; echo "label=exploratory"
echo "counterfactual_identity=$([[ $MODE == cf ]] && echo true || echo false)"
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
python3 -I "$CODE/carc/sizing/pair_interpret_b3.py" \
  --fa03 "$FA03" --fa04 "$FA04" --out "$OUT" --mode "$MODE" \
  --before 48 --after 36 --pair-name "PAIR_B3_${MODE}.txt"
# gate |Delta'| for cf mode
if [[ "$MODE" == "cf" ]]; then
  python3 - <<PY
import json, sys
from pathlib import Path
s=json.loads(Path("$OUT/B3_SUMMARY.json").read_text())
d=s["delta_n"]
exp=4909206
print(f"delta_n={d} expected={exp}")
if d!=exp:
    print("B3_DELTA_FAIL", file=sys.stderr); sys.exit(2)
print("B3_DELTA_PASS")
print(f"W_over_n1={s['W_over_n1']}")
PY
fi
echo "pair_interpret_b3: done"
