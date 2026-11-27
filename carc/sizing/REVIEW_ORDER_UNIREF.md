# Independent review: UniRef induced-order measurement

exploratory. s3=false. speed_claim=false.

Reviewer wrote none of this code. No code edited, no Python run, no job
submitted, nothing pushed, protocol/prediction drafts not committed, no SSH.
Everything below is from reading source and hand-tracing; nothing was executed.
The first review (below, sections 1–5, written against `8524389`) did not
consult job 14953700. The coordinator has since reported that 14953700 failed
with the `AssertionError` on `s_tie == 0.5` that M1 predicted; this review takes
that as reported and has not read the log.

Branch `p2-pilots`. Two review rounds:

- Round 1: code `8524389c7d32279bd5a98b2224655558629dc652` (parent `54fb6ba`),
  review commit `13f82ac`.
- Round 2 (re-bind): code `502bda46048d30b5ad70e95ea7d522d453390ced`, a
  test-only fix. `git diff 8524389 502bda4 -- carc/sizing` changes exactly two
  files, `test_order_stream.py` (+5/−2) and `test_order_stream.sbatch` (±1 line).
  `order_stream.py` and `order_stream.sbatch` are byte-identical to round 1.

Drafts reviewed uncommitted, as they sat in the working tree.

## 1. sha256 of reviewed files

`git show <commit>:<path> | shasum -a 256`:

| File | At `8524389` (round 1) | At `502bda4` (current) |
|---|---|---|
| `carc/sizing/order_stream.py` | `8c2999deda646f8297c5ce8e512a2c09a947d7ea8d491a7f252ebb8fbcd26bce` | same |
| `carc/sizing/order_stream.sbatch` | `ee57817cec6936ffc2cb0280b3791016b26ba304b8e82202a1ece392069ca306` | same |
| `carc/sizing/test_order_stream.py` | `1a19f64355b09903d3786ca7ba27077e99bc83ee1d08fb108df483cc0f98db2e` | **`17a24ead2f23a66d55929fdc8c39ed5e8f4ce3a8f80d5ffcb551268bc78daea8`** |
| `carc/sizing/test_order_stream.sbatch` | `6f95df1deb91d43321767b3a5e29c21be282c152616b303d88f1dd8f2830c76a` | **`a3851fc59033f8a4460133b560c9a0e08bd564e16304acb2966100d0141129ee`** |

Drafts (working tree, uncommitted, `shasum -a 256`):

| File | Round 1 | Current |
|---|---|---|
| `carc/sizing/PROTOCOL_ORDER_UNIREF.md` | `a403bf63482268f412763b10eb2a63515900c98a31d28d003c5e915d96526f15` | **`ad8aea3b1e0ea4655f5072ba4dddf98226f2657a2a370bde2bf65d4beac31743`** |
| `carc/sizing/PREDICTION_ORDER_UNIREF.md` | `63ab94acd99e59a9c80673365561b060c551c55c780ec747a9429a9edbaa3d90` | same (unchanged) |

Imported, not frozen, not in the commit: `carc/sizing/pair_interpret_b1.py`
(`parse_uniref_header`), sha256
`52213bc6cdd85ebc0785cfcf7dbe4a7930db612d6a051e255a647c457cee4774`,
unchanged `54fb6ba..8524389`.

## 2. Counts

| Severity | Round 1 (`8524389`) | Round 2 (`502bda4`, current) |
|---|---:|---:|
| Blocking | 0 | **0** |
| Major (open) | 3 | **0** (M1, M2, M3 each resolved; see section 7) |
| Minor | 7 | **8** (m7 extended; m8 added) |

## 3. Frozen files and memo

Re-checked in round 2: `git diff 54fb6ba --stat` (working tree, which includes
`502bda4`) is empty for every file below, and for `pair_interpret_b1.py`.
`shasum -a 256 carc/sizing/pair_stream.py` is still the expected value. Round 1
check, kept: `git diff 54fb6ba 8524389` empty; blob ids identical at `54fb6ba`,
`8524389`, and the working tree.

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

## 5. Findings (round 1, as written; round-2 status is in section 7)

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
  case for T3. None changes the verdict. (Round 2 adds: the accession level of K
is still untested, since no fixture has equal `n` and equal length.)

## 6. Verdict (round 1, superseded by section 7)

**Blocking == 0.** Majors M1–M3 were open.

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

## 7. Round 2: re-bind after `502bda4`

Still read-only: no code edited, no Python run, no job submitted, nothing
pushed, drafts not committed. Hand-traces only.

### M1 — resolved in the test; gate pass still required

The coordinator reports job 14953700 failed on `s_tie == 0.5` with the old
fixture, which is what M1 predicted. That outcome also shows the code was right
and the test was wrong, as stated in round 1; it does not change the code
verdict.

New fixture, file order `B (n=5, len 60)`, `A (n=5, len 80)`, `C (n=1, len 80)`;
release 1 is the reverse (`C, A, B`). Hand trace with
`K = (-n, -length, acc)`:

| Stream | Pair | `m_j >= m_{j+1}` | `K_j <= K_{j+1}` |
|---|---|---|---|
| s0 (B, A, C) | (B, A) | 5≥5 yes | (-5,-60,B) ≤ (-5,-80,A)? −60 ≤ −80 **no** |
| s0 | (A, C) | 5≥1 yes | (-5,-80,A) ≤ (-1,-80,C)? −5 ≤ −1 yes |
| s1 (C, A, B) | (C, A) | 1≥5 **no** | (-1,-80,C) ≤ (-5,-80,A)? −1 ≤ −5 **no** |
| s1 | (A, B) | 5≥5 yes | (-5,-80,A) ≤ (-5,-60,B)? −80 ≤ −60 yes |

So `s0 = 1`, `s_tie0 = 1/2`, `s1 = 1/2`, `s_tie1 = 1/2`, which equals the four
new assertions. `a_U = 0` (ranks in old order are 2, 1, 0), so T3 runs; `q0 = 0`
because all lengths are ≥ 48. The fixture now discriminates `s` from `s_tie`
(s0 = 1 versus s_tie0 = 1/2) and the length level of K. The rest of
`test_tie_and_short` (the `short0` case, `q = 0.5`, `C0 == 2`) is unchanged and
traced correct in round 1. No other test, and neither `order_stream.py` nor
`order_stream.sbatch`, changed (shas in section 1).

Status: **resolved** at the code level. The gate is not closed until a fresh
synthetic job from `502bda4` (or a descendant with these four file shas) ends
`ORDER_TESTS_PASS` with `COVERAGE.json` `ok: true`. I have not seen that job.

### M2 — closed by the protocol draft (sha `ad8aea3b…`)

Round 1 asked for the exact C rule, the OR and ⊥ treatment, the consequence
for H_R, and "not changed after the run". The draft now states:

- `N_t(x) = (λ_t(x), ρ_t(x))` with ⊥ at a file edge; ⊥ is not a member of Δ or
  Rm (earlier section, unchanged).
- `C0 = {N0 = N1}`; `CΔ = {N0 ≠ N1 ∧ (N1∩Δ ≠ ∅ ∨ N0∩Rm ≠ ∅)}`;
  `CR = U \ (C0 ∪ CΔ)`.
- A record that touches Δ or Rm is CΔ, not CR, so `|CR|/|U| ≥ 0.30` is stricter
  than `a_U` alone. "The rule is not changed after the run."
- `PARTITION_FAIL` and the report-only one-hop check, unchanged.

Compared with `classify_reasons` in `order_stream.py`: `n0 == n1` is C0;
`_in_sorted(delta, n1[0]) or _in_sorted(delta, n1[1])` is `N1∩Δ`;
`_in_sorted(rm, n0[0]) or _in_sorted(rm, n0[1])` is `N0∩Rm`; anything else is
CR; `_in_sorted` returns False for ⊥ (empty string). The draft's gloss of CR
("every old and new neighbour is an unchanged identity or ⊥, but the pair
differs") is exact, because failing both set tests leaves only U members or ⊥.
Code and draft agree. The draft states the property qualitatively, not the
≈ 0.43 figure from round 1; I do not require the figure (see m8).

### M3 — resolved

`test_order_stream.sbatch` is now `--time=01:00:00` (sha in section 1). The
draft says "Test job requests 1 h. Full job requests 8 h. Neither raises `--mem`
or `--time` above 16G / 8 h." That matches both sbatch files (`16G`, `01:00:00`
and `08:00:00`). The earlier 14953700 request was 8 h under the old file; the
protocol does not claim otherwise.

### Items unchanged from round 1

- Prediction draft: byte-identical to round 1; its H_D, H_R, one-hop text and
  the `f_L` arithmetic agree with the protocol.
- m1–m6 unchanged and still open. Of these, m3 (scratch quota) and m6 (pin the
  sha of `pair_interpret_b1.py`, `52213bc6…4774`, in the protocol) are cheap and
  worth doing before registration, but they do not gate it.
- m7 now also notes that K's accession level has no fixture.
- **m8 (new).** The protocol states that H_R is stricter than `a_U` but not by
  how much. Under a uniform reorder with independent Δ placement, CR ≈ 0.43 of
  U (round 1 arithmetic, not a measurement), so `CR/|U| ≥ 0.30` needs roughly
  70% of U reordered. Stating this would make the "mixed" region legible; the
  thresholds are already fixed, so omitting it does not make the result
  tunable.

### Verdict, round 2

**Blocking == 0. Major == 0. Minor == 8.**

Is a passing synthetic job plus a registration commit of the current drafts
enough to submit the full job? **Yes, provided these checks hold:**

1. The synthetic job's log shows `ORDER_TESTS_PASS`, and the `clone_sha` in that
   log is `502bda4` or a descendant in which `order_stream.py`,
   `order_stream.sbatch`, `test_order_stream.py`, and `test_order_stream.sbatch`
   have the four shas in section 1 (`clone_dirty=no`).
2. The registration commit adds the two drafts as they are now (protocol sha
   `ad8aea3b…`, prediction sha `63ab94ac…`) and changes no code file. If the
   drafts are edited again before committing, the changed file needs a
   re-check; this review is bound to those shas.
3. The full job's printed `clone_sha` is that registration commit or a
   descendant with the same four code-file shas and `pair_stream.py` still
   `8d420ee4…df55`, with `clone_dirty=no`.

Not enough, and not claimed: a pass says only that the fixtures behave as
traced. It does not say anything about UniRef, and it does not decide H_D,
H_R, or mixed. Minor items m1–m8 remain and may be fixed in a later commit
without invalidating this review, provided no reviewed sha changes.

## 8. Round 3: ORDER memo (`3d58a26`) and unapplied amend draft (`3167bf8`)

Read-only again: no code or memo edited, nothing pushed, no job submitted. One
slip, disclosed: a no-op `python3 -c "print(1)"` was included in a shell call
by mistake. It touched no repo code and its output was discarded. The
arithmetic below was done with `awk` and by hand. Job 14954459 facts were read
from `ORDER_PAIR_UNIREF.md` only; no log, no SSH.

Files read: `ORDER_PAIR_UNIREF.md`, `INTERPRET_PAIR_UNIREF_AMEND.md`,
`PROTOCOL_ORDER_UNIREF.md`, `PREDICTION_ORDER_UNIREF.md`, `RESULTS_ORDER_TEST.md`,
`RESULTS_PAIR_INTERPRET_B2.md`, the frozen `INTERPRET_PAIR_UNIREF.md`.

### Binding of the job to what was reviewed

Registration commit `ae775c9` contains exactly the two drafts, at the shas this
review bound (protocol `ad8aea3b…`, prediction `63ab94ac…`). At `ae775c9` the four
code files have the shas of section 1 (`order_stream.py` `8c2999de…`,
`order_stream.sbatch` `ee57817c…`, `test_order_stream.py` `17a24ead…`,
`test_order_stream.sbatch` `a3851fc5…`). ORDER says job 14954459 ran from a clone
at `ae775c9` with `clone_dirty=no`, so the job ran the reviewed code. The
synthetic gate record (`8bd2cfb`, job 14953925, from `502bda4`) says
`ORDER_TESTS_PASS` with coverage `ok: true`. I took both records as written.
Nothing changed in the four code files or the two drafts after `ae775c9`
(`git diff ae775c9 HEAD` empty for them).

### Frozen files and the amend's status

- `git diff 54fb6ba HEAD` is empty for `INTERPRET_PAIR_UNIREF.md`,
  `RESULTS_PAIR_STREAM_FULL.md`, `pair_stream.py`, `nrec/`, `halo/`,
  `engineering/`, `xml_to_fasta.py`, and `paper/` (including `paper/main.tex`).
  `CLAIMS.md` and the GATES file are not tracked in this repo.
- The amend is titled "(not applied)", and its status line says draft, frozen
  memo not edited, `main.tex` not edited, "Do not apply until approved". It is
  not presented as applied. `paper/main.tex` has no match for `0.954`, `f_L`,
  `F3`, `reorder`, `dense`, `interleav`, `saturat`, `density`, or `window`, so
  "does not state this claim" holds for these terms (keyword check, not a read of
  the full manuscript).

### Verdict against the registered inequalities

| Registered | Measured (from ORDER) | Result |
|---|---|---|
| H_R: `a_U < 0.5` and `|CR|/|U| ≥ 0.30` | `a_U = 0.10523`; `19,503,303 / 32,332,822 = 0.6032` | both hold, H_R **holds** |
| H_D: `a_U ≥ 0.99` ∧ `ℓ ≥ 0.99` ∧ `|CR|/|U| ≤ 0.01` ∧ `|CΔ|/|U| ≥ 0.90` | `0.105`, `0.0499`, `0.6032`, `0.3381` | all four fail, H_D **fails** |
| Mixed | only if neither | not mixed, correct |

ORDER's verdict and the amend's restatement agree with the registered
predicates. No threshold was moved. Arithmetic spot checks, all consistent:
partition sums to `|U|` (1,896,863 + 10,932,656 + 19,503,303 = 32,332,822);
`|CΔ ∪ CR| = 10,932,656 + 19,503,303 = 30,435,959`; difference from 30,437,034 is
1,075; the tolerance `n1(q0+q1)` with `q0 = 682,520/n0`, `q1 = 875,695/n1` is
≈ 1.60 × 10^6, so the one-hop check holds; the three `via` counts sum to
`|CΔ|`; `a_U` and `ℓ` match the stated adjacency and LIS counts; accessions in
both releases equal `n0 − AC_removed = 36,334,328` and also equal
`|U| + 4,001,496 + 10`; `3,125,115 − 3,125,107 = 8`; `(8,8)` `W_window_only` is
30,435,959 in `RESULTS_PAIR_INTERPRET_B2.md`, as ORDER says; `1/f_L = 1.04818`.
The one-hop check is report-only under the protocol, and it held.

### Set equality versus equal counts

ORDER: "The sets were not joined; the cardinalities match." Amend: "Cardinalities
match; the sets were not joined." Neither the ORDER verdict nor the paper-ready
sentence asserts set equality of `CΔ ∪ CR` and `W_window_only`. This is not a
blocking issue. (Both are subsets of U, so equal size is a strong coincidence,
but size alone does not identify the sets.) See A2 for a related sentence in
the amend that leans on it.

### Blocking: 0

None of the stated blocking conditions holds: verdict agrees with the registered
inequalities; no set-equality claim; the frozen memo and `main.tex` are
unedited; the amend is explicitly unapplied.

### Do any amend sentences overclaim? Yes: two major, three minor

Reference arithmetic (mine, from ORDER's counts): of the 30,435,959
window-only records, `CR` is 0.6408 and `CΔ` is 0.3592; as a fraction of
`n1`, `CR` is 0.4729 and `CΔ` is 0.2651, next to `|Δ|/n1 = 0.216`. Together
`0.216 + 0.738 = 0.954`.

**A1 (major). "…and that reordering is what these measurements support for
f_L = 0.954."** (Amend, final section; also ORDER's paper-ready sentence.)
The first clause, "releases reorder unchanged records", is what the registered
rule allows under H_R. The second clause reads as reorder being *the* cause of
`f_L`. The measurements say reorder is the larger part of the window-only share
(about 64%, or 0.47 of `n1`), `CΔ` supplies about 36% (0.27 of `n1`), and `Δ`
itself is 0.216 of `n1`. They do not say reorder accounts for `f_L` alone, and
the ORDER run does not test what `f_L` would be without reorder. Suggested form
that the data support: "Releases reorder unchanged records (a_U = 0.105,
|C_R|/|U| = 0.603); `C_R` is about 64% of the window-only records and about
0.47 of n1, with `C_Δ` and Δ supplying the rest of f_L = 0.954; consequently
R_m ≤ 1/f_L = 1.04818 < 1.5, so F3." The F3 conclusion does not depend on the
cause, so this change does not weaken it.

**A2 (major). "The plateau from (8,8) to (48,36) is the immediate-neighbour
change already seen by an 8-letter window, not an anti-clustered Δ."**
Two problems. (i) It reads a mechanism from equal counts (30,435,959 at `(8,8)`
and `|CΔ ∪ CR|`); the sets were not joined, as the amend itself says one
sentence earlier. "Is consistent with" is what the evidence supports. (ii) "Not
an anti-clustered Δ" is about Δ spacing, which ORDER did not measure. H_D's
registered conjuncts were order preservation and `|CΔ|/|U| ≥ 0.90`; their failure
rejects H_D, not the statement that Δ is dense. `CΔ` is still 0.338 of `|U|`
(0.359 of the window-only count), and the frozen memo's Part A reports Δ
interleaved with a median gap of 2. The amend should say H_D is rejected as
registered and that reorder is the larger component, not that Δ density is
irrelevant.

**A3 (minor). Tense.** Inside a draft marked "not applied", the table says
"superseded by this draft" and "withdrawn" in the present tense. Say "would be
superseded if approved" so a reader of the table alone does not take it as done.

**A4 (minor, ORDER and amend). "60.3% are a pure reorder."** `CR` is the
registered residual: neighbour pair differs, every neighbour is an unchanged
identity or ⊥. "Reorder of unchanged identities" is accurate; "pure" should
point to that definition, since 64-bit truncation (≈ 1.7 × 10⁻⁴ expected
colliding pairs) is the only caveat and is already recorded.

**A5 (minor, ORDER). Two wordings.** (i) "the only shared accessions outside the
header-only set" should read "outside `U` and the header-only set"; `U` also
contributes shared accessions, with `n=` difference 0 by construction. The
arithmetic (8 ≤ 10) is correct and ORDER already says it is not a per-record
join. (ii) "The file is not ordered by cluster size" rests on `s = 0.853` and
`s_tie = 0.552`; ties inflate `s`, and no numeric threshold was registered. "Not
sorted by `n=`" with the two numbers is enough.

### What the amend gets right

The withdrawal of "density saturation" as the cause follows from the registered
H_D failing on all four conjuncts. "Sequence change remains 10 records", "claim
(a) unchanged", and "claim (c) about 0.009 of n1 untouched" are consistent with
the frozen memo and B2 and are not affected by ORDER. The `R_m ≤ 1/f_L` step
uses the frozen PAIR quotient and does not use this job's `W`, as the protocol
requires.

### Round 3 verdict

**Blocking: 0. Open majors: 2 (A1, A2), both wording in an unapplied draft.
Minor: 3 new (A3–A5), plus m1–m8 from earlier rounds.**

ORDER's measurement and verdict stand. The amend should not be approved as
drafted: change A1 and A2, and tidy A3. ORDER's paper-ready sentence carries
the same A1 wording; it is a memo of a measurement, not the frozen memo, but
any approved sentence should use the corrected form.
