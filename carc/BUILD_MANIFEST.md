# CARC build manifest (production and diagnostic DIAMOND)

| Job | Outcome | Cause |
|---|---|---|
| 14307409 | FAILED (exit 2) | `sqlite3.h` missing on node image (`src/data/blastdb/blastdb.cpp:22`); fixed by loading `sqlite/3.43.2` |
| 14307427 | FAILED (exit 1) | both CMake builds completed; manifest `grep` (no match) aborted the script under `pipefail` |
| 14307442 | FAILED (exit 2) **after both binaries were built, linked and hashed** | the final runtime probe step grepped `diamond.log`, which `--log` does not create (it writes to stderr). Superseded by the separate probe jobs 14307529/14307534 |

**Production executable** (all experiments): `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`,
SHA-256 `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`.
**Diagnostic executable** (separately identified; used only for the layout dump in qualification):
`…/diamond-diag/build/diamond`, SHA-256 `986c7a58a21fc5d5df66216227d7997ddeb1cce79a77754f8172d9a47c8ec7c9`
(same source + `diagnostics/raw_vs_internal/diag.patch`, SHA-256 `47b9a6fe…`).

Summary:
- **Source:** DIAMOND v2.2.5, commit `6dc57174369ba131d35a21db9735a48ac01e6610`, tree `0315bcd4…`. The commit and
  tree hashes equal the Mac's pinned tree. It was fetched from GitHub on CARC (the local clone was shallow), and
  the build used `git archive` of a clean tree. No source changes in the production build.
- **Toolchain:** gcc/g++ 13.3.0, cmake 3.29.4, GNU ld 2.30 (Rocky 8.10). Modules `gcc/13.3.0 cmake/3.29.4 python/3.11.9
  sqlite/3.43.2` (`carc/env.sh`).
- **Flags:** `CMAKE_BUILD_TYPE=Release` gives `-O3 -DNDEBUG -std=gnu++23 -ffp-contract=off`, with no `-march`. Definitions
  `-DLEFTMOST_SEED_FILTER -DMAX_SHAPE_LEN=19 -DSEQ_MASK -DSTRICT_BAND -DWITH_AVX2 -DWITH_SSE4_1`; `WITH_AVX512=OFF`.
  Dispatch objects:
  - `ARCH_GENERIC`: `-mtune=generic`;
  - `ARCH_SSE4_1`: `-mssse3 -mpopcnt -msse4.1`;
  - `ARCH_AVX2`: `-mssse3 -mpopcnt -msse4.1 -msse4.2 -mavx -mavx2 -mfma`.
- **Linked:**
  - SQLite 3.43.2, **statically** (`…/sqlite-3.43.2-mqdebdq/lib/libsqlite3.a`);
  - zlib from the system (`/usr/lib64/libz.so`);
  - libstdc++ and libgcc_s from `/apps/generic/gcc/13.3.0/lib64` (the module must be loaded at run time);
  - glibc, libm, libpthread, libdl from the system.
- **Build node:** a01-02, AMD EPYC 7513 32-core (2 sockets), x86_64; flags `avx avx2 bmi2 fma popcnt sse4_1 sse4_2 ssse3`, no avx512.
  All runs are constrained to `epyc-7513`.

## Raw manifest (job 14307442; CMake cache filtered to release entries)
```
== build job 14307442 2026-11-16T18:18:22-08:00
host=a01-02.hpc.usc.edu job=14307442 cpus_per_task=8 mem_per_node=16384 constraint=?
Architecture:        x86_64
CPU(s):              64
Thread(s) per core:  1
Core(s) per socket:  32
Socket(s):           2
NUMA node(s):        2
Model name:          AMD EPYC 7513 32-Core Processor
L3 cache:            32768K
avx avx2 bmi2 fma popcnt sse4_1 sse4_2 ssse3 
== source
6dc57174369ba131d35a21db9735a48ac01e6610
0315bcd4b43ec180d45f8a6ed680558d55607420
== toolchain
gcc (GCC) 13.3.0
g++ (GCC) 13.3.0
cmake version 3.29.4
GNU ld version 2.30-128.el8_10
== modules
gcc/13.3.0
cmake/3.29.4
python/3.11.9
sqlite/3.43.2
== diamond 
AARCH64:BOOL=OFF
BUILD_STATIC:BOOL=OFF
CMAKE_BUILD_TYPE:STRING=Release
CMAKE_CXX_FLAGS:STRING=
CMAKE_CXX_FLAGS_RELEASE:STRING=-O3 -DNDEBUG
CMAKE_EXE_LINKER_FLAGS:STRING=
CMAKE_EXE_LINKER_FLAGS_RELEASE:STRING=
LEFTMOST_SEED_FILTER:BOOL=ON
SEQ_MASK:BOOL=ON
STRICT_BAND:BOOL=ON
WITH_AVX512:BOOL=OFF
WITH_ZSTD:BOOL=OFF
X86:BOOL=ON
ZLIB_LIBRARY_RELEASE:FILEPATH=/usr/lib64/libz.so
-- distinct compile flag sets (dispatch objects):
DDISPATCH_ARCH=ARCH_AVX2 -DARCH_ID=2 -mssse3 -mpopcnt -msse4.1 -msse4.2 -mavx -mavx2 -mfma -MD
DDISPATCH_ARCH=ARCH_GENERIC -DARCH_ID=0 -mtune=generic -fno-stack-protector -fcf-protection=none -MD
DDISPATCH_ARCH=ARCH_SSE4_1 -DARCH_ID=1 -mssse3 -mpopcnt -msse4.1 -MD
-- one full compile line (non-dispatch object):
-- ldd
	linux-vdso.so.1 (0x00007ffe0a0b0000)
	libdl.so.2 => /lib64/libdl.so.2 (0x00007f81767c6000)
	libz.so.1 => /lib64/libz.so.1 (0x00007f81765ae000)
	libpthread.so.0 => /lib64/libpthread.so.0 (0x00007f817638e000)
	libstdc++.so.6 => /apps/generic/gcc/13.3.0/lib64/libstdc++.so.6 (0x00007f8175f2a000)
	libm.so.6 => /lib64/libm.so.6 (0x00007f8175ba8000)
	libgcc_s.so.1 => /apps/generic/gcc/13.3.0/lib64/libgcc_s.so.1 (0x00007f8175984000)
	libc.so.6 => /lib64/libc.so.6 (0x00007f81755ae000)
	/lib64/ld-linux-x86-64.so.2 (0x00007f81769ca000)
-- sha256
598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e  /scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond
-- version
diamond version 2.2.5
== diamond-diag (patch 47b9a6fee2f3c57e252c47c90e7df95533c060c29a861a3ba469817a3743ecd5)
AARCH64:BOOL=OFF
BUILD_STATIC:BOOL=OFF
CMAKE_BUILD_TYPE:STRING=Release
CMAKE_CXX_FLAGS:STRING=
CMAKE_CXX_FLAGS_RELEASE:STRING=-O3 -DNDEBUG
CMAKE_EXE_LINKER_FLAGS:STRING=
CMAKE_EXE_LINKER_FLAGS_RELEASE:STRING=
LEFTMOST_SEED_FILTER:BOOL=ON
SEQ_MASK:BOOL=ON
STRICT_BAND:BOOL=ON
WITH_AVX512:BOOL=OFF
WITH_ZSTD:BOOL=OFF
X86:BOOL=ON
ZLIB_LIBRARY_RELEASE:FILEPATH=/usr/lib64/libz.so
-- distinct compile flag sets (dispatch objects):
DDISPATCH_ARCH=ARCH_AVX2 -DARCH_ID=2 -mssse3 -mpopcnt -msse4.1 -msse4.2 -mavx -mavx2 -mfma -MD
DDISPATCH_ARCH=ARCH_GENERIC -DARCH_ID=0 -mtune=generic -fno-stack-protector -fcf-protection=none -MD
DDISPATCH_ARCH=ARCH_SSE4_1 -DARCH_ID=1 -mssse3 -mpopcnt -msse4.1 -MD
-- one full compile line (non-dispatch object):
-- ldd
	linux-vdso.so.1 (0x00007ffc628aa000)
	libdl.so.2 => /lib64/libdl.so.2 (0x00007f384093b000)
	libz.so.1 => /lib64/libz.so.1 (0x00007f3840723000)
	libpthread.so.0 => /lib64/libpthread.so.0 (0x00007f3840503000)
	libstdc++.so.6 => /apps/generic/gcc/13.3.0/lib64/libstdc++.so.6 (0x00007f384009f000)
	libm.so.6 => /lib64/libm.so.6 (0x00007f383fd1d000)
	libgcc_s.so.1 => /apps/generic/gcc/13.3.0/lib64/libgcc_s.so.1 (0x00007f383faf9000)
	libc.so.6 => /lib64/libc.so.6 (0x00007f383f723000)
	/lib64/ld-linux-x86-64.so.2 (0x00007f3840b3f000)
-- sha256
986c7a58a21fc5d5df66216227d7997ddeb1cce79a77754f8172d9a47c8ec7c9  /scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond-diag/build/diamond
-- version
diamond version 2.2.5
== runtime features (diamond --log)
```
