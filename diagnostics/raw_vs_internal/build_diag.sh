#!/bin/bash
# Build the DIAGNOSTIC DIAMOND (pinned source 6dc5717 + diag.patch) in a separate tree.
# The pinned binary pilots/pilot1_halo/inputs/diamond and its source tree are not touched.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SRC="$ROOT/pilots/pilot1_halo/inputs/diamond-src"
W="$HERE/work_build"
rm -rf "$W"; mkdir -p "$W"
git -C "$SRC" rev-parse HEAD | grep -q '^6dc57174369ba131d35a21db9735a48ac01e6610$'
git -C "$SRC" diff --quiet   # pinned tree must be clean
git -C "$SRC" archive HEAD | tar -x -C "$W" --one-top-level=src 2>/dev/null || { mkdir -p "$W/src"; git -C "$SRC" archive HEAD | tar -x -C "$W/src"; }
(cd "$W/src" && patch -p1 < "$HERE/diag.patch")
cmake -S "$W/src" -B "$W/build" -DCMAKE_BUILD_TYPE=Release > "$W/cmake.log"
cmake --build "$W/build" -j 8 > "$W/build.log" 2>&1
cp "$W/build/diamond" "$HERE/diamond-diag"
shasum -a 256 "$HERE/diag.patch" "$HERE/diamond-diag"
