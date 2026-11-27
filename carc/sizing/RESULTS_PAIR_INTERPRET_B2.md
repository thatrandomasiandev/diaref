# Results: PAIR interpret B2 radius sweep

exploratory. s3=false. speed_claim=false.

Clone: `/scratch1/jjt_373/halo-carc/clones/pair-interpret-6c8004afe160` @ `6c8004a`.
Bound `pair_stream.py` unchanged. \(n_1=41{,}243{,}524\).

## Jobs

| \((B,A)\) | Job | Elapsed | MaxRSS | Exit | Gates |
|---|---|---|---|---|---|
| (48,36) | 14925727 | 02:28:17 | 9373064K | 0 | B2_REPRO_PASS, B2_INVARIANT_PASS |
| (16,32) | 14925728 | 02:27:03 | 9507600K | 0 | B2_INVARIANT_PASS |
| (8,8) | 14925729 | 02:27:19 | 9624728K | 0 | B2_INVARIANT_PASS |
| (0,0) | 14925730 | 02:24:48 | 6431076K | 0 | B2_INVARIANT_PASS; `W_window_only=0` |

Out dirs: `/scratch1/jjt_373/halo-carc/exploratory/pair-interpret-b2-{B}-{A}-{job}/`.

## Radius curve (*measured*)

| \((B,A)\) | \(\|W\|\) | `W_window_only` | \(\|W\|/n_1\) | `W_window_only`/\(n_1\) |
|---|---:|---:|---:|---:|
| (48,36) | 39,347,736 | 30,437,034 | 0.9540 | 0.7380 |
| (16,32) | 39,347,033 | 30,436,331 | 0.9539 | 0.7380 |
| (8,8) | 39,346,661 | 30,435,959 | 0.9539 | 0.7379 |
| (0,0) | 8,910,702 | 0 | 0.2160 | 0.0000 |

## Invariance (*measured*)

At every radius: `AC_added=4909196`, `AC_removed=2505699`, `AC_sequence_changed=10`,
`W_added=4909196`, `W_sequence_changed=10`, `W_header_only_changed=4001496`,
`W_header_only_format_only=0`, \(\|\Delta\|=8{,}910{,}702\). Only `W_window_only` / `W_abs` move.

(48,36) PAIR sha256 `8eb81ddc…61bb` — byte identity with 14874901.
