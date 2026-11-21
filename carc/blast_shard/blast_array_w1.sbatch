#!/bin/bash
# BLAST+ sharding W1 resubmission for timed-out odd indices only.
# Cell definitions and predictions are frozen; do not change science.
# blastp stays at -num_threads 1 with 2 CPUs. Not a speed claim. Not O1.
# Cell set is carc/blast_shard/CELLS.md (26 cells). Predictions unchanged.
# The coordinator submits this only after R1 reports
# {array tasks} = {registered cells} and blocking 0 for the array path.
#SBATCH --job-name=blast_shard_w1
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=08:00:00
#SBATCH --array=1,3,5,7,9,11,13,15,17,19,21,23,25
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/blast-shard-w1-%A_%a.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/blast-shard-w1-%A_%a.err
# Non-exclusive: do not pass --exclusive.
# blastp stays at -num_threads 1.
set -euo pipefail

if [[ -z "${BLAST_SHARD:-}" ]]; then
  echo "BLAST_SHARD is unset" >&2
  exit 2
fi
CODE="$BLAST_SHARD"
SHARED="/scratch1/jjt_373/halo-carc/checkout"
if [[ ! -d "$CODE" ]]; then
  echo "BLAST_SHARD is not a directory: $CODE" >&2
  exit 2
fi
CODE="$(realpath "$CODE")"
if [[ -d "$SHARED" ]]; then
  SHARED="$(realpath "$SHARED")"
fi
if [[ "$CODE" == "/scratch1/jjt_373/halo-carc/checkout" || "$CODE" == "$SHARED" ]]; then
  echo "BLAST_SHARD must not be the shared checkout" >&2
  exit 2
fi

if [[ -z "${SLURM_ARRAY_TASK_ID:-}" ]]; then
  echo "SLURM_ARRAY_TASK_ID is unset" >&2
  exit 2
fi

if [[ -f /etc/profile.d/modules.sh ]]; then
  # shellcheck disable=SC1091
  source /etc/profile.d/modules.sh
fi
module purge >/dev/null 2>&1 || true
# blast-plus/2.14.1 is available only after gcc/13.3.0 (module spider).
module load gcc/13.3.0
module load python/3.11.9
module load blast-plus/2.14.1
command -v python3 >/dev/null
command -v blastp >/dev/null
command -v makeblastdb >/dev/null

cd "$CODE"
echo "code=$CODE"
echo "array_task=${SLURM_ARRAY_TASK_ID}"
echo "development data; EXACT is not O1; no speed comparison"
OUT="/scratch1/jjt_373/halo-carc/exploratory/blast-shard-w1-${SLURM_ARRAY_JOB_ID}/${SLURM_ARRAY_TASK_ID}"
mkdir -p -- "$OUT"
python3 -I carc/blast_shard/driver.py --array-task "$SLURM_ARRAY_TASK_ID" "$OUT"
