# Sample pair \(E^{(8)}\): UniRef50 2026_03 → 2026_04

exploratory. s3=false. speed_claim=false. Not an S3 search. `HALO_S3_SUBMIT` was not set.

Rule, same on both releases: SHA-256 of the UTF-8 accession, as a big-endian integer, modulo 8 equals 0, in stream order. Neighbours in the letter bound are neighbours in that sample order. `order_stream.py` and `order_letters.py` were not edited.

| | |
|---|---|
| Job | 14962116 |
| Clone | `/scratch1/jjt_373/halo-carc/clones/order-f2bc4bff1f14` at `f2bc4bf`, `clone_dirty=no` |
| Elapsed | 00:11:01 |
| MaxRSS | 59816K |
| MaxVMSize | 524816K |
| Exit | 0 |
| OUT | `/scratch1/jjt_373/halo-carc/exploratory/sample-order-14962116/` |
| Gate | 14962091 `SAMPLE_TESTS_PASS` |

Input digests matched before sampling (`INPUT_SHA_OK`).

## Sample sizes (*measured*)

| | \(n_{\mathrm{in}}\) | \(\|E^{(8)}\|\) | \(L(E^{(8)})\) |
|---|---:|---:|---:|
| 2026_03 | 38,840,027 | 4,855,094 | 1,523,433,613 |
| 2026_04 | 41,243,524 | 5,153,834 | 1,590,332,395 |

## Churn (*measured*)

\(|\Delta^{(8)}|=1{,}113{,}330\). Rate \(1{,}113{,}330/5{,}153{,}834=0.216020\).
Full-release rate \(8{,}910{,}702/41{,}243{,}524=0.216051\).
The rates differ by \(3.1\times 10^{-5}\). Reported, not adjusted.

## Letter bound (*measured*)

| Set | Letters | / \(L(E^{(8)}_1)\) | Records |
|---|---:|---:|---:|
| \(\Delta\) | 366,971,795 | 0.2308 | 1,113,330 |
| \(C_\Delta\) | 515,436,121 | 0.3241 | 1,438,177 |
| \(C_R\) | 672,278,557 | 0.4227 | 2,467,084 |
| \(C_0\) | 35,645,922 | 0.02241 | 135,243 |

The four letter masses sum to \(L(E^{(8)}_1)\).

\[
\underline f^{(8)}_L=0.9775858669,\qquad 1/\underline f^{(8)}_L=1.022928045.
\]

Ceiling to 4 significant figures: **1.023**. This is \(<1.5\), so the pass predicate holds. The point prediction \(\underline f^{(8)}_L\ge 0.90\) holds. A four-decimal lower statement of the fraction is 0.9775.
