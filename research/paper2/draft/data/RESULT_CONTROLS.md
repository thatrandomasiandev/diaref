# S2 control results

Development data. Ordered equality with a pinned single-block stock is not O1. O1 stays open. O8 stays open. The global-dependency part of O6 stays undischarged. No clock below is compared with another.

Jobs `14375515` and `14375516` ran from commit `f8a640860a9641104a80a10108ae8befbadcfa3f`. The registration is `17d82adc2d66097da069072ccbd8f11850ca7ded`. Both completed with exit 0. `14375515` elapsed `00:21:34`. `14375516` elapsed `00:02:16`. Neither was resubmitted. `14375515` did not stop on an EXACT failure: `dependency/result.json` has `stop_reason` null, and halo-off, unpinned, and multi-block each wrote a result.

`k_dep = 19`, `|M| = 11`, `chi_cut = 11`.

| Result | SHA-256 |
|---|---|
| `14375515` dependency | `2cc75a577822efe00776b8e52a97bb85164233251a53364d62b81e0db84907cf` |
| `14375515` halo-off | `3300008cd0bfe5f4f8ab83cee596b050ad0ec83393c1ef8245d0d61efaac1dc0` |
| `14375515` unpinned | `09e469e20310ae02e7117e730d13e2b8df1d73e960f7ba16400d104938643f80` |
| `14375515` multi-block | `8d3a6f756e09072590a7c6794b19fefbd714a432c6645c80516e0dfe752b52fd` |
| `14375516` naive | `f5317c7c0f70d35a82f014e0b42b6cc7440293e266cf078ee84005f03eaa6ceb` |

## Dependency

`EXACT^dep` is the cut halo present. `LB^dep` is the cut halo empty. `used_g` equals `requested_g` in every cell. `tau = 0` and `spur = 0` in every cell. The single-block stocks for `T_E` and `W_1` were each run twice, and each pair has `d = 0` with `processed = [1, 1]`.

| Cell | `d` | `miss` | `φ` | Ordered bytes |
|---|---:|---:|---|---|
| `EXACT` `T_E` `g = 1` | 0 | 0 | 0/300 | equal |
| `EXACT` `T_E` `g = 4` | 0 | 0 | 0/300 | equal |
| `EXACT` `W_1` `g = 1` | 0 | 0 | 0/1000 | equal |
| `EXACT` `W_1` `g = 4` | 0 | 0 | 0/1000 | equal |
| `LB` `T_E` `g = 1` | 4 | 4 | 4/300 | unequal |
| `LB` `T_E` `g = 4` | 4 | 4 | 4/300 | unequal |
| `LB` `W_1` `g = 1` | 4 | 4 | 3/1000 | unequal |
| `LB` `W_1` `g = 4` | 4 | 4 | 3/1000 | unequal |

Each LB difference is four missing lines, `extra = 0`, `value_changed = 0`. The registered prediction `miss ≥ 1` on `T_E` holds at both `g`. `d = 0` with `chi_cut = |M|` did not occur.

`hit = 8` out of 11. The same eight pairs are absent from `Fhat` at `g = 1` and at `g = 4`. No lost pair is outside `M`.

Lost from `T_E`: `WP_000107384.1` / `sp|Q00407|VHUA_METVO`; `WP_000137873.1` / `sp|Q31S42|RPAA_SYNE7`; `WP_000256438.1` / `sp|Q0WWW9|XYLL3_ARATH`; `WP_000493792.1` / `sp|Q39QB5|NUOI2_GEOMG`.

Lost from `W_1`: `WP_000106759.1` / `sp|P59394|CAIB_SHIFL`; `WP_000135625.1` / `sp|A0JY70|ATP6_ARTS2`; `WP_000135625.1` / `sp|A4WNY6|ATP6_CERS5`; `WP_000179819.1` / `sp|P41775|COX3_MYTED`.

Still present in both LB bodies: `WP_001026276.1` / `sp|A9BCC5|CH10_PROM4`; `WP_001026276.1` / `sp|Q5GST6|CH10_WOLTR`; `WP_000070491.1` / `sp|P26319|FIMZ_SALTY`.

## Halo-off

Every cell has `d = 0`, `miss = 0`, `τ = 0`, and ordered bytes equal to its pinned stock. Every cell is labeled `UNEXERCISED`. The natural cells have `sum h = 0`. The targeted cells have `d = 0`, so the registered rule labels them `UNEXERCISED` as well. Their recorded exposure is the targeted `sum h`: 6 at `k = 2`, 16 at `k = 4`, 37 at `k = 8`, on `T_E` and on `W_1`.

## Unpinned

`W_1`, natural, `k = 4`, requested `g = 1`, `used_g = 1`. Discovery and replay omit `--dbsize`. The comparison stock is `θ_nr` with `--dbsize 209017843`, and that stock's two runs have `d = 0`. The cell has `d = 208416`, missing 0, extra 0, value-changed 104208, reorder-only false, `ν = 853`, `φ = 853/1000`, pair `miss = 0`, `spur = 0`, `τ = 0`. `expectation_failed` is false.

## Naive merge

Job `14375516`. Twelve cells: `W_1` and `T_E`, `k` in {2, 4, 8}, both cut rules. `T_Q` is absent. Missing is 0 and value-changed is 0 in every cell.

| Workload | Cut | `k` | `d` | Extra | Reorder-only | `ν` | `φ` |
|---|---|---:|---:|---:|---|---:|---|
| `W_1` | natural | 2 | 0 | 0 | yes | 48 | 48/1000 |
| `T_E` | natural | 2 | 0 | 0 | yes | 13 | 13/300 |
| `W_1` | targeted | 2 | 22 | 22 | no | 11 | 48/1000 |
| `T_E` | targeted | 2 | 6 | 6 | no | 3 | 13/300 |
| `W_1` | natural | 4 | 0 | 0 | yes | 49 | 49/1000 |
| `T_E` | natural | 4 | 0 | 0 | yes | 13 | 13/300 |
| `W_1` | targeted | 4 | 55 | 55 | no | 15 | 49/1000 |
| `T_E` | targeted | 4 | 16 | 16 | no | 3 | 13/300 |
| `W_1` | natural | 8 | 6 | 6 | no | 3 | 52/1000 |
| `T_E` | natural | 8 | 0 | 0 | yes | 13 | 13/300 |
| `W_1` | targeted | 8 | 116 | 116 | no | 17 | 50/1000 |
| `T_E` | targeted | 8 | 37 | 37 | no | 6 | 16/300 |

## Stock multi-block

`processed` is the count of distinct reference-block indices in the progress lines. It equals the requested `B` in every cell. The log denominator is `B + 1` in every cell. That denominator is the `/n` upper bound. `check_log` raised on every multi-block cell and on every `θ_def` stock. Those raises are recorded and are not refusals. Each single-block stock pair, `θ_nr` and `θ_def`, `W_1` and `T_E`, has `d = 0` and `processed = [1, 1]`.

`θ_nr` at `B` in {2, 4, 8}, on `W_1` and on `T_E`: `d = 0`, missing 0, extra 0, value-changed 0, reorder-only false, `φ = 0`.

`θ_def`:

| Workload | `B` | `d` | Missing | Extra | Value-changed | Reorder-only | `φ` |
|---|---:|---:|---:|---:|---:|---|---|
| `W_1` | 2 | 0 | 0 | 0 | 0 | no | 0/1000 |
| `W_1` | 4 | 12 | 6 | 6 | 0 | no | 1/1000 |
| `W_1` | 8 | 12 | 6 | 6 | 0 | no | 1/1000 |
| `T_E` | 2 | 2 | 1 | 1 | 0 | no | 1/300 |
| `T_E` | 4 | 2 | 1 | 1 | 0 | no | 1/300 |
| `T_E` | 8 | 2 | 1 | 1 | 0 | no | 1/300 |

## Determinism

Every paired single-block stock in these four modes has `d = 0`. No `DETERMINISM_FAILURE` was raised.
