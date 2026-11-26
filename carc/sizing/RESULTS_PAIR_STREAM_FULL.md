# Results: full UniRef50 2026_03→2026_04 streaming pair analysis

exploratory. s3=false. speed_claim=false. Not O1.

## Clone

- Path: `/scratch1/jjt_373/halo-carc/clones/pair-stream-face7d6f797cc`
- SHA: `face7d6f797cc263e038d9725e3300bce795b4f0` (*measured* from job stdout `clone_sha=…`, `clone_dirty=no`)
- Six bound file hashes matched at snapshot; clone then `chmod -R a-w`.

## Jobs

### Verify 14874900 (*measured*)

| Field | Value |
|---|---|
| State / Elapsed / ExitCode | COMPLETED / 00:00:28 / 0:0 |
| StdOut | `/scratch1/jjt_373/halo-carc/logs/pair-input-verify-14874900.out` |

Five computed input values from that log (quoted):

```
fa_size_B=16956977217
fa_sha256=75b84190495cfa2585767c6e09e001cf9cd18b5200d921b0fbbbcdd0d0c3d6bc
xml_size_B=20587679812
gz_size_B=9182717121
gz_md5=0dd988dc772143255691f30c0fb9e396
input_verify=PASS
```

### Full 14874901 (*measured*)

| Field | Value |
|---|---|
| State / Elapsed / ExitCode | COMPLETED / 02:29:50 / 0:0 |
| Start / End | 2026-11-25T22:47:36 / 2026-11-26T01:17:26 |
| MaxRSS / MaxVMSize (batch) | 9622972K / 9885032K |
| StdOut / StdErr | `/scratch1/jjt_373/halo-carc/logs/pair-stream-full-14874901.{out,err}` |
| OUT | `/scratch1/jjt_373/halo-carc/exploratory/pair-stream-full-14874901/` |

Spooled script sha256 (*measured* via `scontrol write batch_script 14874901`):  
`96c528b61c51426e64f3d6fe93f3bf031ce8e3da9f866e1570e5da4e7720b1d6`  
(= bound `xml_cluster_strip_2026_03_stream.sbatch`).

## PAIR_2026_03_2026_04.txt (verbatim)

sha256 (*measured*): `8eb81ddc36d2f60adb7588e876865e903fc1fa3ac32815c897d333ca6a4d61bb`

```
label: exploratory
pair: 2026_03 -> 2026_04
2026_03_n: 38840027
2026_03_L: 12182780325
2026_03_md5: 3335185404eb1b72dba3ac3d3a0f3936
xml03_names: 38840027
xml03_not_starting_Cluster: 0
xml03_containing_doubled_backslash: 161
AC_added: 4909196
AC_removed: 2505699
AC_sequence_changed: 10
W_abs: 39347736
W_sequence_changed: 10
W_header_only_changed: 4001496
W_header_only_format_only: 0
W_added: 4909196
W_window_only: 30437034
```

## §4 checks

### Shape — PASS

17 lines; labels/order match `fb738fd` 188–207; `label: exploratory`; `pair: 2026_03 -> 2026_04`.

### Known n/L — PASS (*measured*)

`2026_03_n = 38840027`, `2026_03_L = 12182780325`.

### Partition — PASS (*measured*)

\[
39347736 = 30437034 + 4909196 + 10 + 4001496,\qquad 0 \le 4001496.
\]

(`W_abs = W_window_only + W_added + W_sequence_changed + W_header_only_changed`;  
`W_header_only_format_only ≤ W_header_only_changed`.)

### Identity implications — PASS (*measured*)

From stage_index_new: \(n_1 = 41243524\).

\[
\texttt{W\_added}=4909196=\texttt{AC\_added},
\]
\[
\texttt{W\_sequence\_changed}=10=\texttt{AC\_sequence\_changed},
\]
\[
\texttt{AC\_added}-\texttt{AC\_removed}=4909196-2505699=2403497=n_1-n_0=41243524-38840027.
\]

## Memory (*measured* vs prediction)

| Quantity | Value | Label |
|---|---|---|
| MaxRSS (batch) | 9622972K ≈ 9.18 GiB | *measured* (sampled; lower bound on true peak) |
| Scaled prefix | ≈ 8.36 GiB | *arithmetic* |
| Predicted peak | ≤ 12 GiB | *arithmetic* |
| Request | 16G | |

MaxRSS is above the 8.36 GiB scale-up and below 12 GiB / 16G — **report and continue** (not a stop).

## Stage wall times (*measured*) vs prediction

| Stage | wall_s | vs prediction |
|---|---|---|
| xml03 | 4903.0 (~1.36 h) | within ~1.5–2 h band |
| index old | 876.3 | — |
| index new | 974.0 | indexes ×2 ~2–4 h predicted; actual ~0.51 h combined |
| O7 old | 485.0 | — |
| O7 new | 508.3 | — |
| Δ/N_rec | 547.0 | — |
| AC | 566.3 | — |
| W | 110.6 | — |
| **Sum / job Elapsed** | ~8970 s / **02:29:50** | under 8 h request; under ≤8 h prediction |

Stage JSON paths under `…/pair-stream-full-14874901/work/`. Logs cited above (not copied into the repo).
