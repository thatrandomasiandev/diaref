#!/bin/bash
# B2 radius sweep. exploratory. s3=false. speed_claim=false.
# Env: BEFORE AFTER (e.g. 48 36). Runs bound pair_stream.py with xml03.
#SBATCH --job-name=halo_pair_b2
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/pair-interpret-b2-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/pair-interpret-b2-%j.err
set -euo pipefail
CODE="$(realpath "${HALO_SIZING:?}")"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ -d "$SHARED" ]]; then SHARED="$(realpath "$SHARED")"; fi
if [[ "$CODE" == "$SHARED" ]]; then echo "refusing shared checkout" >&2; exit 2; fi
source "$CODE/carc/env.sh"; halo_modules
BEFORE="${BEFORE:?}"; AFTER="${AFTER:?}"
PRIOR="${HALO_PAIR_PRIOR:-/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948}"
FA03="$PRIOR/from_xml_2026_03.fasta"
XML03="$PRIOR/uniref50_2026_03.xml.gz"
FA04="${HALO_PAIR_FA04:-/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz}"
OUT="/scratch1/jjt_373/halo-carc/exploratory/pair-interpret-b2-${BEFORE}-${AFTER}-${SLURM_JOB_ID:?}"
mkdir -p "$OUT"
echo "s3=false"; echo "speed_claim=false"; echo "label=exploratory"
echo "task=pair_interpret_b2"; echo "before=$BEFORE"; echo "after=$AFTER"
echo "clone_sha=$(git -C "$CODE" rev-parse HEAD)"
echo "clone_dirty=$([[ -n $(git -C "$CODE" status --porcelain) ]] && echo yes || echo no)"
PAIR="$OUT/PAIR_${BEFORE}_${AFTER}.txt"
python3 -I "$CODE/carc/sizing/pair_stream.py" \
  --fa03 "$FA03" --fa04 "$FA04" --xml03 "$XML03" --out "$OUT" \
  --before "$BEFORE" --after "$AFTER" \
  --pair-name "PAIR_${BEFORE}_${AFTER}.txt"
# reproduction check for (48,36)
if [[ "$BEFORE" == "48" && "$AFTER" == "36" ]]; then
  exp=8eb81ddc36d2f60adb7588e876865e903fc1fa3ac32815c897d333ca6a4d61bb
  got=$(sha256sum "$PAIR" | awk '{print $1}')
  echo "PAIR_sha256=$got"
  echo "PAIR_expected=$exp"
  if [[ "$got" != "$exp" ]]; then
    echo "B2_REPRO_FAIL" >&2
    exit 2
  fi
  echo "B2_REPRO_PASS"
fi
# Invariance vs 14874901: AC_* and non-window W causes must not move with radius.
# Only W_window_only / W_abs may change. At (0,0) expect W_window_only=0.
python3 - <<PY
from pathlib import Path
import sys
pair = Path("$PAIR")
fields = {}
for line in pair.read_text().splitlines():
    if ": " in line:
        k, _, v = line.partition(": ")
        fields[k] = v.strip()
exp = {
    "AC_added": "4909196",
    "AC_removed": "2505699",
    "AC_sequence_changed": "10",
    "W_sequence_changed": "10",
    "W_header_only_changed": "4001496",
    "W_header_only_format_only": "0",
    "W_added": "4909196",
}
bad = []
for k, e in exp.items():
    g = fields.get(k)
    if g != e:
        bad.append(f"{k}: got={g!r} expect={e!r}")
wo = fields.get("W_window_only")
print(f"W_abs={fields.get('W_abs')} W_window_only={wo}")
if "$BEFORE" == "0" and "$AFTER" == "0":
    if wo != "0":
        bad.append(f"W_window_only at (0,0): got={wo!r} expect='0'")
if bad:
    print("B2_INVARIANT_FAIL", *bad, sep="\\n", file=sys.stderr)
    sys.exit(2)
print("B2_INVARIANT_PASS")
PY
echo "pair_interpret_b2: done"
