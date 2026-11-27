# Independent review: UniRef induced-order measurement

exploratory. s3=false. speed_claim=false.

Reviewer wrote none of this code. No code edited, no Python run, no job
submitted, nothing pushed, protocol/prediction drafts not committed, no SSH.
Everything below is from reading source and hand-tracing; nothing was executed.
Job 14953700 (synthetic) was not consulted.

Branch `p2-pilots`. Code under review: `8524389c7d32279bd5a98b2224655558629dc652`
(parent `54fb6ba`). Drafts reviewed uncommitted, as they sat in the working tree.

## 1. sha256 of reviewed files

`git show 8524389:<path> | shasum -a 256`:

| File | sha256 |
|---|---|
| `carc/sizing/order_stream.py` | `8c2999deda646f8297c5ce8e512a2c09a947d7ea8d491a7f252ebb8fbcd26bce` |
| `carc/sizing/test_order_stream.py` | `1a19f64355b09903d3786ca7ba27077e99bc83ee1d08fb108df483cc0f98db2e` |
| `carc/sizing/order_stream.sbatch` | `ee57817cec6936ffc2cb0280b3791016b26ba304b8e82202a1ece392069ca306` |
| `carc/sizing/test_order_stream.sbatch` | `6f95df1deb91d43321767b3a5e29c21be282c152616b303d88f1dd8f2830c76a` |

Drafts (working tree, uncommitted, `shasum -a 256`):

| File | sha256 |
|---|---|
| `carc/sizing/PROTOCOL_ORDER_UNIREF.md` | `a403bf63482268f412763b10eb2a63515900c98a31d28d003c5e915d96526f15` |
| `carc/sizing/PREDICTION_ORDER_UNIREF.md` | `63ab94acd99e59a9c80673365561b060c551c55c780ec747a9429a9edbaa3d90` |

Imported, not frozen, not in the commit: `carc/sizing/pair_interpret_b1.py`
(`parse_uniref_header`), sha256
`52213bc6cdd85ebc0785cfcf7dbe4a7930db612d6a051e255a647c457cee4774`,
unchanged `54fb6ba..8524389`.

## 2. Counts

| Severity | Count |
|---|---:|
| Blocking | **0** |
| Major | **3** |
| Minor | **7** |

## 3. Frozen files and memo

`git diff 54fb6ba 8524389` and `git diff 54fb6ba` (working tree) are empty for
every file below. Blob ids are identical at `54fb6ba`, `8524389`, and the working
tree.

| File | Result |
|---|---|
| `carc/sizing/pair_stream.py` | untouched; sha256 `8d420ee4df73e8066790e51f63a89f27e5fbccb2ee2dd0e8dc920f53b436df55` matches expected (working tree and `8524389`) |
| `nrec/nrec.py` | untouched |
| `carc/sizing/xml_to_fasta.py` | untouched |
| `halo/update.py` | untouched |
| `halo/contract.py` | untouched |
| `engineering/fast_update.py` | untouched |
| `carc/sizing/INTERPRET_PAIR_UNIREF.md` | untouched |
| `carc/sizing/RESULTS_PAIR_STREAM_FULL.md` | untouched |

The commit touches exactly the four listed files (905 insertions, no deletions).
`order_stream.py` imports `pair_stream` only for `iter_fasta_records`; it does not
modify it.

## 4. Does the code match the drafts?

| Item | Verdict | Evidence |
|---|---|---|
| Identity | **Match** | `hashlib.sha256((hdr + "\n" + seq).encode())` in `emit_release`; same expression as `pair_stream.index_release` (same `iter_fasta_records`, so same `hdr`/`seq` strings). Test asserts the hex equals the rule. 64-bit neighbours are `raw[:8].hex()`; Δ/Rm lists use `digest[:16]`; the two truncations agree. Docstring says identity is "imported"; it is re-stated, not imported (minor m6). |
| §1 stop before T1 | **Match** | Order in `run`: `_check_inputs` → emit both → sort → `merge_sets` (duplicate digest raises `OrderFailure(2)` there) → `_section1` → raise `SECTION1_FAIL` → only then `compute_t1`. `_section1` checks both sums and, with `--uniref-gate`, `n0, n1, |U|, |Δ|, |Rm|` to the registered constants. SUMMARY.json is written before the raise, so the failing evidence is kept. The full sbatch passes `--uniref-gate` and all four `--expect-*` input checks, and the values equal `INPUTS_PAIR_STREAM.md`. `L0` mismatch is recorded, not a stop, as drafted. Only `n, L, q, short, u_n_mismatch` are computed before the gate; none is a T1/T2/T3 metric. Test covers duplicate, bad sha, and a UniRef-gate failure with `T1` absent from the summary. |
| T3 trigger | **Match** | `if t1["a_U"] < T3_TRIGGER` with `T3_TRIGGER = 0.99`; else `T3 = None`. Drafts: "runs only if a_U<0.99". Not unconditional. `parse_uniref_header` is imported, not rewritten (it is also called on every record during emit, which is harmless). |
| Tie-break | **Match** | `_key_tie = (-m, -length, acc)`, compared with Python tuple `<=`; `s` uses `m_j >= m_{j+1}`; missing or non-digit `n=` stays in the denominator and is not counted ordered. Matches protocol K. |
| Classifier (C0/CΔ/CR) | **Not checkable against the drafts** | Neither draft defines the partition. See M2. Code rule: C0 iff `(λ,ρ)` identical in both releases; else CΔ iff either new neighbour is in Δ or either old neighbour is in Rm; else CR. ⊥ is never a member. |
| One-hop check | **Match** | Report-only (`within_tolerance` recorded, run continues); tolerance `n1*(q0+q1)`; target 30,437,034. |
| Resources | **Match for full job** | 2 CPU, 16G, `epyc-7513`, `biyik_1165`, `main`, `08:00:00`, `sort -S 2G`, `python3 -I`, fresh `OUT` per job, shared-checkout refusal. Python peak by arithmetic is well under 2 GiB (ranks and tails ≈ 130 MB each; Δ/Rm lists ≈ 0.4 GB transient), so the ≤ 12 GiB target is not at risk. Stage wall time estimate is comfortably under 8 h given PAIR's 2.5 h for heavier work. |
| T1 | **Correct** | Ranks are positions in the o1-sorted U list, re-sorted by o0, so `ranks = ρ1∘u0` in old order. `a_U` denominator is `|U|-1`. LIS is strict via `bisect_left` on `array('I')`. |
| Merge | **Correct** | C-locale `sort` on lowercase hex equals Python string order. All four merge branches reachable; duplicates detected on adjacent equal digest in every branch. |

## 5. Findings

### Blocking (0)

None. Checked against the stated list: identity correct; no frozen edit; no
T1/T2/T3 metric before §1; T3 conditional; the C rule is fixed in a pinned
commit and thresholds are numeric and registered; full-job resources within the
cap; the independence calculation in the protocol is labelled a calculation used
to justify the H_D conjunct, not the method.

### Major (3)

**M1. The synthetic gate should fail on `test_tie_and_short` (hand trace; verify against the log).**
Records `A: n=5, len 80`, `B: n=5, len 60`, `C: n=1, len 80`, in that file order.
`K(A)=(-5,-80,"A")`, `K(B)=(-5,-60,"B")`, `K(C)=(-1,-80,"C")`.
`K(A)<=K(B)` holds (−80 ≤ −60) and `K(B)<=K(C)` holds (−5 ≤ −1), so
`s_tie = 2/2 = 1.0`. The test asserts `approx(t3["s0"]["s_tie"], 0.5)`. The
comment ("equal n makes s and s_tie disagree") would be true if A were *shorter*
than B; here longer comes first, which is exactly what K rewards. The code
matches the protocol; the test expectation is wrong. Consequence: job 14953700
should end with `AssertionError`, not `ORDER_TESTS_PASS`. I did not run it and
did not read the log. If it passed, this trace is wrong and I want to see why.
A fix is test-only (expect `1.0`, or make A shorter than B so the expectation of
`0.5` is right), but it changes the reviewed sha, so the changed file needs a
delta re-check and a fresh synthetic pass. All other test assertions were traced
by hand and hold.

**M2. The C0/CΔ/CR definition is in code only, and its behaviour is not stated in the drafts.**
The protocol and prediction use `C_0, C_Δ, C_R` in the verdict rule and in a
stop (`PARTITION_FAIL`) without defining them. The code's rule uses OR over four
neighbour tests, so any Δ or Rm hit labels a record CΔ even if the other side
changed because of a reorder. Under a pure uniform reorder with independent Δ
placement, roughly `(1-0.216)^2 (1-0.167)^2 ≈ 0.43` of U would still be CR, not
1.0 (rough arithmetic with `p=0.216` and `|Rm|/n0≈0.167`, not a measurement).
So H_R's `|C_R|/|U| ≥ 0.30` needs roughly 70% of U reordered, stricter than
`a_U < 0.5` suggests, and the "mixed" region is wider than it looks. This is
not blocking because the rule is frozen by the code sha and the thresholds are
registered, but a reader of the protocol cannot tell what was registered. Before
the registration commit, add to the protocol: the exact C rule (including the
OR and ⊥ treatment), the 0.43 consequence as a stated property, and the
statement that the rule will not change after the run.

**M3. The test sbatch requests 8 h; the protocol says test ≤ 1 h.**
`test_order_stream.sbatch` has `#SBATCH --time=08:00:00`; the protocol says
"Test job ≤ 1 h. Full job ≤ 8 h." The request is a ceiling, not a consumption,
and the task statement caps only the full job at 8 h, so I did not rate this
blocking. As it stands the draft and the sbatch disagree. Since the synthetic
job was likely submitted with this file, amend the protocol to say what actually
ran (≤ 1 h expected, 8 h requested) rather than editing the submitted script
silently; if the test is resubmitted after M1, set `--time` to ≤ 1 h.

### Minor (7)

- **m1.** `compute_t3` accession merge: `dup0`/`dup1` can be counted more than
  once per duplicate (counter increments at loop top while the other side
  advances), and the comment says a duplicate "aborts" while the code only
  reports. Does not affect a_U or the verdict. Duplicate accessions are not
  expected in UniRef50.
- **m2.** On `PARTITION_FAIL` the T1 result is only in the log; SUMMARY.json is
  not updated. On `INPUT_MISMATCH` there is no SUMMARY.json.
- **m3.** No disk estimate or cleanup for `OUT/work` (my arithmetic: raw, two
  sorted copies, U neighbour file, rank temporaries, T3 accession sorts ≈ 30–40
  GB). Check the `/scratch1` quota before submission.
- **m4.** A failing `sort` surfaces as an uncaught `CalledProcessError`
  traceback rather than `ORDER_FAIL` with a code.
- **m5.** The one-hop target equals `W_window_only = |N_rec \ Δ|` from the
  frozen PAIR; the equivalence with `|CΔ ∪ CR|` (immediate neighbours) is
  approximate for records of length ≥ 48 and is not derived in the drafts. It
  is report-only, so a miss is a finding, not an error. Say so once in the
  memo.
- **m6.** Module docstring says identity is "imported as the same bytes"; it is
  the same formula re-stated, as it must be since `index_release` writes files.
  Also: pin the sha of `pair_interpret_b1.py` (above) in the protocol; it is
  imported but not on the frozen list.
- **m7.** Test coverage gaps: no case at the `a_U = 0.99` boundary, no case that
  forces the sums-mismatch branch of `_section1`, and no duplicate-accession
  case for T3. None changes the verdict.

## 6. Verdict

**Blocking == 0.** Majors M1–M3 are open.

May the full UniRef job be submitted after the synthetic job passes and the
registration commit lands? **Conditional yes**, on all of:

1. The synthetic job actually ends `ORDER_TESTS_PASS`. By M1 it should not as
   committed, so expect a test fix and a rerun. A test-only fix needs a delta
   re-check of that file and a fresh pass; the full job runs from the final
   code sha.
2. The registration commit includes the M2 text (C rule, its 0.43 property, no
   later change) and the M3 correction, so the drafts describe what ran.
3. `clone_sha` printed by the full sbatch equals the registered commit and
   `clone_dirty=no`.

If the log shows the synthetic job passing against the committed test, tell the
reviewer, because that contradicts M1 and needs to be explained before anything
else.

No novelty claim is made or reviewed. This is a measurement of a known
algorithm (Fredman 1975 patience sorting) on two files, as the protocol says.
