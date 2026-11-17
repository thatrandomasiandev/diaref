#!/bin/bash
# Separately identified DIAGNOSTIC build: pinned source + carc/batch/diag_batch.patch (batch/lane logging).
# Never used for behavioral conclusions; the production executable (build 14307442) is untouched.
#SBATCH --job-name=halo_build_diagbatch
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/build-diagbatch-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/build-diagbatch-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
OUT="$HALO_ROOT/build/diag-batch-$SLURM_JOB_ID"; W="$OUT/diamond-diag-batch"; mkdir -p "$W/src"
test "$(git -C "$HALO_DIAMOND_SRC" rev-parse HEAD)" = "$DIAMOND_COMMIT"
git -C "$HALO_DIAMOND_SRC" diff --quiet
git -C "$HALO_DIAMOND_SRC" archive HEAD | tar -x -C "$W/src"
P="$HALO_CHECKOUT/carc/batch/diag_batch.patch"
(cd "$W/src" && patch -p1 < "$P")
cmake -S "$W/src" -B "$W/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc -DCMAKE_CXX_COMPILER=g++ > "$W/cmake.log" 2>&1
cmake --build "$W/build" -j "$SLURM_CPUS_PER_TASK" > "$W/build.log" 2>&1
{ echo "== diag-batch build $SLURM_JOB_ID $(date -Is)"; halo_node_facts
  echo "source $(git -C "$HALO_DIAMOND_SRC" rev-parse HEAD) patch $(sha256sum "$P" | cut -d' ' -f1)"
  gcc --version | head -1; sha256sum "$W/build/diamond"; echo BUILD_OK; } > "$OUT/MANIFEST.txt"
cat "$OUT/MANIFEST.txt"
