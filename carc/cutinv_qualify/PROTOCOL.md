# Cut-Invariant CARC Qualification Protocol

Development data only. This qualification is not O1 and makes no speed claim.
O1, the global-dependency part of O6, O8, and O9 remain open.

## Claim

`cutinv` reproduces the registered development exact bodies when run with the
qualified DIAMOND command shape `theta*_nr = theta_nr + --algo 0 --dbsize L`,
explicit groups, and explicit registered shard boundaries.

## Preconditions

- Run from an isolated checkout. The shared checkout
  `/scratch1/jjt_373/halo-carc/checkout` is refused before Python starts.
- `HALO_CUTINV` names that isolated checkout.
- `HALO_S3_SUBMIT` is not set by the batch script.
- The run is on development data. `development_exact_is_not_O1=true`.
- DIAMOND and BLAST+ are not run by `--self-check`.
- The qualification run uses DIAMOND at
  `/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond`
  and refuses before the first search unless its SHA-256 is
  `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`.

## S2 Grid

The S2 grid is the 36-cell grid from job `14373825` in
`/scratch1/jjt_373/halo-carc/exploratory/shard-grid-14373825`.

Cells are the Cartesian product:

- `k in {2, 4, 8}`
- `cut in {natural, targeted}`
- `g in {1, 4}`
- `workload in {W1, T_E, T_Q}`

Shard boundaries are the registered integer boundaries from
`carc/shard/RESULT_GRID.md`, passed explicitly to `cutinv search --shards`.
There is no default group count and `--groups` is always passed.

For each cell:

1. Run `cutinv search --engine diamond`.
2. Run `cutinv check --run` on the completed cell directory.
3. Require `published.m8` SHA-256 to equal the pinned workload hash.
4. Compare `published.m8` byte-for-byte to the stored stock body and stored
   `Fhat` body from job `14373825`.
5. If either stored body is absent, mark the cell `UNMEASURED` and fail the
   qualification. A missing stored comparison file is never a pass.

Pinned published body SHA-256 values:

- `W1`: `4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`
- `T_E`: `6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a`
- `T_Q`: `1b07f06533c8f4c9bd1147ce17061913a1bce0625c79e42913358b9322626547`

Q0 previously showed `--algo 0` matches `theta_nr` bytes on `W1` and `T_E`.
`T_Q` was not in Q0. This qualification predicts `T_Q` also matches. On a
`T_Q` mismatch, stop that cell, write the observed and expected hashes, and do
not rerun with a different command.

## Query Main

The query-axis cells are the four registered main cells from job `14396463` in
`/scratch1/jjt_373/halo-carc/exploratory/s2b-query-14396463`:

- `modify:match`, `full`
- `modify:match`, `without_mod`
- `delete:none`, `full`
- `delete:none`, `without_N`

The two `full` cells are reproduced with `cutinv update --engine diamond` using
the stored `q0.faa`, `q1.faa`, and `out_q0.m8` files from the corresponding
cell directory. The reference is Swiss-Prot 2026_03 on both sides. The driver
uses the registered targeted `k=4` shard boundaries explicitly and `--groups 4`.

For the two full cells:

- `d` must be `0`.
- `published.m8` must be byte-equal to the stored `stock_q1.m8`.

For the two controls:

- `without_mod` must have `d=1`.
- `without_N` must have `d=1`.
- A control with `d=0` is `UNEXERCISED` and fails the qualification.
- No threshold of `3` is used for this qualification.

## Non-Claims

This is not a speed claim, not S3, and not a proof of O1. It does not close O1,
the global-dependency part of O6, O8, or O9.
