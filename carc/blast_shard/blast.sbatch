#!/bin/bash
# BLAST+ sharding pilot. Development data. Not a speed claim. Not O1.
# The coordinator submits this only after the reviewer reports blocking count 0.
#SBATCH --job-name=blast_shard
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/blast-shard-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/blast-shard-%j.err
# Non-exclusive: do not pass --exclusive. The eight CPUs are the allocation.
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
echo "development data; EXACT is not O1; no speed comparison"
OUT="/scratch1/jjt_373/halo-carc/exploratory/blast-shard-${SLURM_JOB_ID:?}"
mkdir -p -- "$OUT"
python3 -I carc/blast_shard/driver.py "$OUT"
