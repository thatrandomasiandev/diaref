#!/bin/bash
# Build pinned DIAMOND v2.2.5 (6dc5717) on a compute node, unmodified, plus the diagnostic build
# (same source + diagnostics/raw_vs_internal/diag.patch) in a separate tree. Fresh directory per job.
#SBATCH --job-name=halo_build
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/build-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/build-%j.err
set -eo pipefail
source "$(dirname "$(readlink -f "$0")")/../env.sh" 2>/dev/null || source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
OUT="$HALO_ROOT/build/diamond-$SLURM_JOB_ID"
mkdir -p "$OUT"
M="$OUT/MANIFEST.txt"
{
  echo "== build job $SLURM_JOB_ID $(date -Is)"
  halo_node_facts
  echo "== source"; git -C "$HALO_DIAMOND_SRC" rev-parse HEAD 'HEAD^{tree}'
  echo "== toolchain"; gcc --version | head -1; g++ --version | head -1; cmake --version | head -1; ld --version | head -1
  echo "== modules"; module -t list 2>&1
} > "$M"
test "$(git -C "$HALO_DIAMOND_SRC" rev-parse HEAD)" = "$DIAMOND_COMMIT"
test "$(git -C "$HALO_DIAMOND_SRC" rev-parse 'HEAD^{tree}')" = "$DIAMOND_TREE"
git -C "$HALO_DIAMOND_SRC" diff --quiet

build() {  # $1 = name, $2 = optional patch
  local W="$OUT/$1"; mkdir -p "$W/src"
  git -C "$HALO_DIAMOND_SRC" archive HEAD | tar -x -C "$W/src"
  if [[ -n "${2:-}" ]]; then (cd "$W/src" && patch -p1 < "$2"); fi
  cmake -S "$W/src" -B "$W/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=gcc -DCMAKE_CXX_COMPILER=g++ > "$W/cmake.log" 2>&1
  cmake --build "$W/build" -j "$SLURM_CPUS_PER_TASK" -- VERBOSE=1 > "$W/build.log" 2>&1
  {
    echo "== $1 ${2:+(patch $(sha256sum "$2" | cut -d' ' -f1))}"
    grep -E "^(CMAKE_BUILD_TYPE|CMAKE_CXX_FLAGS|CMAKE_CXX_FLAGS_RELEASE|CMAKE_EXE_LINKER_FLAGS|X86|AARCH64|WITH_AVX512|WITH_ZSTD|SEQ_MASK|STRICT_BAND|LEFTMOST_SEED_FILTER|BUILD_STATIC|ZLIB_LIBRARY)" "$W/build/CMakeCache.txt"
    echo "-- distinct compile flag sets (dispatch objects):"
    { grep -oE "DDISPATCH_ARCH=ARCH_[A-Z0-9_]+ -DARCH_ID=[0-9]+[^/]* -MD" "$W/build.log" || true; } | sort -u
    echo "-- one full compile line (non-dispatch object):"; { grep -m1 -E "g\+\+ .* -c .*/src/run/double_indexed.cpp" "$W/build.log" || true; } | sed "s#$W#<W>#g"
    echo "-- ldd"; ldd "$W/build/diamond"
    echo "-- sha256"; sha256sum "$W/build/diamond"
    echo "-- version"; "$W/build/diamond" version 2>&1 | head -2
  } >> "$M"
}
build diamond
build diamond-diag "$HALO_CHECKOUT/diagnostics/raw_vs_internal/diag.patch"
# Which SIMD implementation this node selects at runtime (DIAMOND's own --log line), on a tiny input.
T="$OUT/arch_probe"; mkdir -p "$T"; cd "$T"
printf ">a\nMKVLAAGIVGLLLAAPQSGG\n>b\nMKTAYIAKQRQISFVKSHFSRQ\n" > t.faa
"$OUT/diamond/build/diamond" makedb --in t.faa --db t > /dev/null 2>&1
"$OUT/diamond/build/diamond" blastp --db t --query t.faa --out t.m8 --log > /dev/null 2>&1 || true
{ echo "== runtime features (diamond --log)"; grep -h "CPU features\|Arch\|arch" diamond.log | head -5; } >> "$M"
echo "BUILD_OK" >> "$M"
cat "$M"
