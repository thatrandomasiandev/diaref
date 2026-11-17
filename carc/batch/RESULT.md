# Batch-intervention tests under θ_nr: result

**Registration.** `e975129` (`run_commit.txt`), committed 20:51:36. Job **14308900** was submitted at 20:51:41 PST
on 2026-11-16, with `--export=NONE` and without `HALO_BATCH_SMOKE` (its log shows `unset`). The checkout ran
`e975129`.

**Executables.** Production `598df3d1…` for content; diagnostic `c0d7061e…` for coverage.

**Job.** COMPLETED, exit 0, 2 min 47 s, 1 min 40 s of CPU, MaxRSS 654 MB.

**Record.** `results/result.json` (every variant, focal row and focal lane) and `results/job-14308900.out`.
One run; no reruns.

## Selected focal pairs (stage S, by the registered rule)
| Class | Pairs | Solo focal row (production) |
|---|---|---|
| C8 (int8 only) | b2_r5, b5_r5, b6_r1 | e.g. `q_b2 e_b2_r5 45.4 108 … 4.64e-18 81.6` |
| CO (int8 overflow → int16) | b16_r3 (only one CO candidate among 240) | `q_b16 e_b16_r3 38.9 234 … 3.68e-27 107` |
| C16 (int16 only) | b0_r0, b0_r1, b0_r4 | e.g. `q_b0 e_b0_r0 66.8 256 … 2.29e-104 306` |
| C32 (int32, bins 2 and 5) | C32_huge (15,000 aa identical pair) | `q_huge e_huge 100 15000 … 0.0 30790` |
| CB (big DP, reversed recomputation) | CB_long (8,000 aa) | `q_long e_long 69.7 7997 … 0.0 9641` |

Five of the selected pairs were also chosen in the harness smoke runs (disclosed in the protocol): b2_r5, b5_r5,
b0_r0, b0_r1 and b0_r4. Their smoke outcomes are not counted.

## Controls
All passed for every focal pair:
- solo production run 1 = run 2;
- solo diagnostic output = production output;
- in every variant, diagnostic output = production output, and the focal target mapped;
- `check_log` passed on every search (double-indexed, single block, unlimited targets).

No focal pair is INVALID. Agreement between the diagnostic and production builds supports these cases only; it
does not prove the instrumentation is neutral.

## Content (production): 177 variants, 0 mismatches
177 variants ran: similar 45, tied 48, long 42, wide 42. No variant was NOT_RUN: every companion pool reached L.
In every variant the focal pair's rows had the same presence, multiplicity (1) and exact serialized 12-field bytes
as the solo baseline.

**Ordering** (evaluated separately): 0 violations of the O5 rule across all variants. Printed-value rounding limits
this check.

## Mechanism coverage (diagnostic build)
| Mechanism | C8 | CO | C16 | C32 | CB |
|---|---|---|---|---|---|
| Focal shares a lane batch with companions | yes | yes | yes | **no** (lane width 1) | yes |
| Round task counts at L−1, L, L+1 | 31, 32, 33 | 15, 16, 17 | 15, 16, 17 | 1, 2 (+3) | 15, 16, 17 |
| Distinct focal lanes observed (max per pair) | 8 | 8 | 9 | 1 | 5 |
| Shared band > own band (with companions) | **no** | **no** | yes (b0_r0, b0_r1) | — | **no** |
| Tied sort keys (identical copies of e) | yes | yes | yes | yes | yes |
| Overflow carried into int16 together with own int16 companions | — | **yes** | — | — | — |
| int32 path executed | — | — | — | yes | — |
| Reversed recomputation with companions in the batch | — | — | — | — | **yes** |
| Task splitting (≥ 10⁸ cells) | UNEXERCISED (not instrumented) | | | | |

## Conclusions by mechanism
| Mechanism | Classification |
|---|---|
| int8 lane batching (L = 32), membership, lane position, tied keys, different column bins | **NO DIFFERENCE OBSERVED** (3 pairs, 72 variants) |
| int16 lane batching (L = 16), including a wider shared band | **NO DIFFERENCE OBSERVED** (3 pairs, 72 variants) |
| int8 → int16 overflow fallback merged with int16 companions | **NO DIFFERENCE OBSERVED** (1 pair, 24 variants). There was only one CO pair, and shared band > own was not exercised for it |
| Big-DP reversed recomputation in batches | **NO DIFFERENCE OBSERVED** (1 pair, 6 variants) |
| int32 batching | **SOURCE-ESTABLISHED WITHIN CONTRACT**: one target per kernel call (`ScoreTraits<int32_t>::CHANNELS = 1`), so there are no batch companions. The path executed (UNEXERCISED as a batching intervention, by construction) |
| Shared band > own band, int8 and reversed path | **UNEXERCISED** in those classes (exercised only for int16) |
| Thread-pool task splitting | **UNEXERCISED**. Source: HSPs are re-attached per target and ordered by a total order, so no content effect is argued (`SOURCE_TRACE.md`) |
| CBS matrix lanes, `target_max_len`, row-counter limit | **SOURCE-ESTABLISHED WITHIN CONTRACT** (inactive or unreachable under θ_nr) |

**No counterexample.** As the protocol states, matching finite cases do not establish batch independence universally.

## What is and isn't established about batching
- **Source.** Every per-target decision before DP is made one target at a time: the gapped filter, chaining, and the
  choice of bin (precision and algorithm). Saturation and overflow are decided per lane, and traceback is per channel.
- **Shared within a batch.** Only the matrix geometry: the band width (maximum over the batch) and the start row.
  `STRICT_BAND` masks each lane back to its own band, and `SUPER_HARD_MASK` pads a lane before its target starts.
- **The remaining source-level hypothesis** has two parts:
  - masked out-of-band cells (which floor at the local-alignment zero) are equivalent to the edge of the target's own
    solo band;
  - an int8 result without saturation equals the int16 result.
  
  These are argued, not proven. The tests are consistent with both on 177 exercised variants.
- **Remaining differences in end-to-end variants** (not attributed to batching): the focal block id and target index,
  and the seed-index composition. No content difference appeared, so no isolation was needed.
