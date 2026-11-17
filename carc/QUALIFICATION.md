# CARC qualification and probe evidence (development/qualification; not the registered suite)

Every run used the production executable `598df3d1…` (build job 14307442) on `epyc-7513` nodes, under Slurm,
account `biyik_1165`, with fresh directories under `/scratch1/jjt_373/halo-carc/experiments/`.

## Runtime dispatch probes (unmodified production binary)
| Job | State | Result |
|---|---|---|
| 14307508 | FAILED (exit 2) | Symbols and the `--log` line were recorded; then a `grep` under `pipefail` aborted the job before gdb ran (script error) |
| 14307529 | COMPLETED | gdb on a θ search (3,000 entries, 50 queries): `Search::ARCH_AVX2::run_stage1` hit **512** times and `ARCH_AVX2::search_shape` **2** times. The `ARCH_GENERIC` and `ARCH_SSE4_1` variants were never hit. Output with and without gdb was byte-identical. `CPU features detected: ssse3 popcnt sse4.1 avx2` |
| 14307534 | COMPLETED | Disassembly of the stage-1 kernels. `ARCH_AVX2::stage1_*` (for example `stage1_query_lin`, `stage1_mutual_cov`) contain 7–8 `vpand` on ymm registers and 3–7 `vmovdqu` ymm loads. The `ARCH_SSE4_1::stage1_*` kernels contain none (xmm `pand` only) |

**Conclusion.** The production executable runs the AVX2 dispatch object. Its stage-1 code is compiled with
`__AVX2__` (`-mavx2`) and without `__AVX512BW__` (no `-mavx512bw`; `WITH_AVX512=OFF`). The
`FingerPrint::load` branch therefore selected at compile time is the AVX2 one (`search/hamming/finger_print.h:59–78`):
a 32-byte load at q−16 and a 16-byte load at q+16, each masked with `letter_mask` (`basic/value.h:90–96`). This
is the same 48-byte window as on the Mac, which ran NEON.

The runtime choice comes from `SIMD::init_arch` (`util/simd.cpp:52–120`). It was observed through the
breakpoint hits, not inferred from the CPU's AVX2 support alone.

## Qualification (`carc/qualify.py`)
| Job | Outcome | Explanation |
|---|---|---|
| 14307443 | CANCELLED (never started) | Its dependency on build 14307442 could never be satisfied |
| 14307509 | TEST_FAILURE (exit 1): **invalid control** | Every correctness check passed. The synthetic control had one stock row, so the tripwire fault injection had no eligible row (`NO_ELIGIBLE_ROW`) |
| 14307530 | TEST_FAILURE: **invalid control** | Query sequences were added to the reference and three queries duplicated (10 stock rows). Still no query with two candidates. Correctness checks passed |
| 14307535 | TEST_FAILURE: **invalid control** | Two reference copies per query were inserted at different positions in the two releases. Every copy changed whole-record neighbours, so N_rec selected all of them: correct selection, but no stable subject remained to inject. Correctness checks passed |
| **14307538** | **QUALIFIED** (COMPLETED, exit 0) | The copies were placed in an identical appended tail, so they are stable under N_rec |

The control inputs were changed between attempts. This is disclosed. Only the synthetic control's
composition changed, never the criteria.

**Qualified result (14307538):**
- **Identities:** the binary and the diagnostic SHA-256 appear in the build manifest; 0 mismatches in inputs or
  transferred files.
- **Unit tests:** `nrec/test_nrec.py` 15/15 and `halo/test_halo.py` 14/14.
- **x86 layout** (diagnostic build `986c7a58…`, dump just before stage 1; all checks true):
  - 16 bytes of delimiter 31 before the first record, and 32 after the last;
  - exactly one delimiter between records;
  - each record's bytes equal its encoding or the mask letter 23 (36 masked letters in a 40-Q low-complexity record);
  - a record's before-window equals its predecessor's last 15 residues followed by the delimiter.
- **End to end** (3,000 Swiss-Prot 2026_01 entries, plus 12 query copies in an identical tail; every 11th entry
  deleted and 20 edited; 63 queries; θ_CARC):
  - the two stock runs were byte-identical (19 rows);
  - every qseqid is a query and every sseqid a reference record; dbinfo agrees on the sequence count;
  - the update was PUBLISHED with I, A, K, τ = 0 and completed all true;
  - update output = stock byte for byte; M = ∅.
  - **Rejections:**
    - a duplicate query id gave CONTRACT_REFUSAL, no DIAMOND invocation and nothing published;
    - removing the cached pair (WP_000003377.1, ref_copy_0_a) gave `tripwire 1`, REFUSED, τ0 = false, nothing
      published, and `update_output.provisional.m8` kept as a diagnostic.

**Scheduler resources.** Each qualification job took 5–7 s elapsed and about 5 s of CPU. Slurm's `MaxRSS`
(3–5 MB) only sampled the batch shell for these very short jobs, so it does not measure the Python and DIAMOND
peaks. The allocation sizes for the suite come from the earlier Mac measurements: about 2 GiB Python peak and
under 0.5 GiB for DIAMOND children on full releases.

None of this inherits Mac exactness. Correctness comparisons here are CARC stock against CARC update under θ_CARC.
