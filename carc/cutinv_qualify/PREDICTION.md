# Cut-Invariant CARC Qualification Prediction

Development data only. Not O1. Not S3. Not a speed claim.

## S2 Grid

Prediction: all 36 S2 cells pass exact byte equality under `cutinv search` with
DIAMOND `theta*_nr`, `--algo 0`, and `--dbsize 209017843`.

Expected workload body hashes:

- `W1`: `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`
- `T_E`: `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a`
- `T_Q`: `1b07f06533c8f4c9bd1147ce17061913a1bce0625c79e42913358b9322626547`

The `T_Q` prediction is new relative to Q0: Q0 established the `--algo 0`
byte match on `W1` and `T_E`, while `T_Q` was not in Q0. If a `T_Q` cell
mismatches, the cell stops after writing the observed and expected hashes; no
alternate command is tried.

## Query Main

Prediction for the four registered query-axis cells from job `14396463`:

| kind | content | cell | expected `d` | byte equality |
|---|---|---|---:|---|
| `modify` | `match` | `full` | 0 | `published.m8 == stock_q1.m8` |
| `modify` | `match` | `without_mod` | 1 | control exercised |
| `delete` | `none` | `full` | 0 | `published.m8 == stock_q1.m8` |
| `delete` | `none` | `without_N` | 1 | control exercised |

`d=0` in either control is `UNEXERCISED` and fails the qualification. The
previous threshold of `3` is not reused.

## Open Items

O1, the global-dependency part of O6, O8, and O9 remain open regardless of a
qualification pass.
