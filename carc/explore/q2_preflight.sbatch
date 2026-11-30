#!/bin/bash
#SBATCH --job-name=q2_pre
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=47G
#SBATCH --time=00:40:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/exploratory/evidence-round/logs/q2pre-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/exploratory/evidence-round/logs/q2pre-%j.err
# 1000-query slice of every arm. HALO_S3_SUBMIT is not set.
set -euo pipefail
unset HALO_S3_SUBMIT
source /etc/profile.d/modules.sh
module load gcc/13.3.0 python/3.11.9
unset PYTHONPATH
OUT="/scratch1/jjt_373/halo-carc/exploratory/evidence-round/q2-preflight-${SLURM_JOB_ID}"
mkdir -p "$OUT/tmp"
export TMPDIR="$OUT/tmp"
SCRIPT=/scratch1/jjt_373/halo-carc/exploratory/evidence-round/q2_localize.py
BIN=/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond
DB=/scratch1/jjt_373/halo-carc/exploratory/s3-q2-15013727/db
Q=/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/Q.faa
for arm in a0 a1 a2 a3 a4; do
  python3 -I "$SCRIPT" --arm "$arm" --limit 1000 --binary "$BIN" --db "$DB" --query "$Q" --out "$OUT/$arm"
done
python3 - << PY
import json
from pathlib import Path
root = Path("$OUT")
rows = [json.loads((root/a/"result.json").read_text()) for a in ["a0","a1","a2","a3","a4"]]
assert all("d_rep" in r and "d_blk" in r for r in rows)
# a0 and a1 share theta_def; a2 and a4 share theta_nr.
assert rows[0]["argv"] == rows[1]["argv"]
assert rows[2]["argv"] == rows[4]["argv"]
print("PREFLIGHT_OK", [(r["arm"], r["d_rep"], r["d_blk"]) for r in rows])
PY
