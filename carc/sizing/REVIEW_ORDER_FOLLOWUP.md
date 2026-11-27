# Review: UniRef letter bound (T1) and set join (T2)

exploratory. s3=false. speed_claim=false.

Independent reviewer. I wrote none of this code. Read-only: no code edited, no
Python run, no job submitted, nothing pushed. Only this file is committed. The
prediction draft was read and is **not** committed here.

- Repo `halo-p2-pilots`, branch `p2-pilots`, code commit
  `41f99713f7204e33d33c0773ef96f844f0e9b1c5` (= `HEAD` when reviewed).
- Everything below was read with `git show 41f9971:<path>`. Findings that say
  "by reading" were derived by hand, not by execution.

## Verdict

**No blocking finding. Three major findings. Do not call the code or the draft
clean.** T1 and T2 may be submitted only after the synthetic jobs pass. At
`41f9971` I expect `test_order_letters` to fail (M1), so "after the synthetic
jobs pass" means after a test-only fix and a re-run on the new commit. The T2
number in the draft is not a discriminating test of the inclusion (M2).

## File hashes at `41f9971` (`git show 41f9971:path | shasum -a 256`)

| File | sha256 |
|---|---|
| `carc/sizing/order_letters.py` | `97bfa6781dfac9874e95a21aaa7f62213f2bcfb68f3b3b75f2dbd83fc1c7d922` |
| `carc/sizing/order_setjoin.py` | `a546b5b6fd574c77e3012ea59b4b31b752e2d1a86c6fa4f75eb17d3a12f19d82` |
| `carc/sizing/test_order_letters.py` | `3dd732234b25fc143534c02c192c8522e00f2fa9e11b0245989a22ccfc5e7ce9` |
| `carc/sizing/test_order_setjoin.py` | `25cf238e8fe1de7ae6897bebb234725490f8941b369fde91d1c0a9085e7321e3` |
| `carc/sizing/order_letters.sbatch` | `d1eb984b6faa903e2b082277d7accaeb3fa7bce01c3b0023da0951e48583709c` |
| `carc/sizing/order_setjoin.sbatch` | `e791a1fe12a4d3b469d37e6a5a331aa89836343895bc1e5db75334d88511c3b1` |
| `carc/sizing/test_order_letters.sbatch` | `db8c7c6be429ddedeb8ba199728e15d970fe07456dba6c785855b4efe3c5d751` |
| `carc/sizing/test_order_setjoin.sbatch` | `7326d24215cf10dafd254f61b7a843465aaf27babcb9628eb150b36bb9713643` |
| `carc/sizing/PREDICTION_ORDER_FOLLOWUP.md` (working tree, uncommitted) | `6a1ccebb8c3100f06caebc8cdee962cf79de329c3e2f1ecd971ef4762edcb1e1` |

## Frozen files

| Item | Required | Found | Result |
|---|---|---|---|
| `carc/sizing/order_stream.py` git blob | same as `83adaac:carc/sizing/order_stream.py` | both `bde97340238d1fd20a8f079be557eba6a995dec4` (sha256 `8c2999deda646f8297c5ce8e512a2c09a947d7ea8d491a7f252ebb8fbcd26bce` at `22045ef` and `41f9971`) | identical |
| `carc/sizing/pair_stream.py` sha256 | `8d420ee4…436df55` | `8d420ee4df73e8066790e51f63a89f27e5fbccb2ee2dd0e8dc920f53b436df55` | identical |
| `nrec/nrec.py` | same as `22045ef` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` at both | identical |
| `carc/sizing/ORDER_PAIR_UNIREF.md` | same as `22045ef` | `9e6beb0c254ab79367964c6ec3f83a1c063122fdbe391605bc89eb5799d9895a` at both | identical |
| `carc/sizing/INTERPRET_PAIR_UNIREF.md` | same as `22045ef` | `638c9c2ee72788e6d7585a48404983fbcfdea243e37d817f45d13061dbf730e4` at both | identical |

`git diff --name-only 22045ef 41f9971` lists exactly the eight new files
(four `.py`, four `.sbatch`). Nothing frozen was touched.

## Science checks

1. **T1 reuses the order classifier and does not write into the prior OUT: pass.**
   `order_letters.letter_masses` reads `work/raw1.tsv`, `work/u_by_o1.tsv`,
   `work/delta64.txt`, `work/rm64.txt` and calls `OS.classify_reasons(n0, n1,
   delta, rm)` per retained record. Records of `raw1` absent from
   `u_by_o1` are Δ. The only writes are `LETTERS.json` under `--out`, and
   the sbatch gives a fresh `order-letters-${SLURM_JOB_ID}`. Column indices in
   `_parse_u` match `order_stream.merge_sets` (`o0,o1,lam0,rho0,lam1,rho1,…`).
   `--uniref-gate` recomputes the three class counts and checks them against
   job 14954459 (1,896,863 / 10,932,656 / 19,503,303 sum to |U| = 32,332,822;
   with |Δ| = 8,910,702 they sum to n1 = 41,243,524). That is a strong
   integrity check on the recomputation.
2. **Sigma argument in the draft: pass.** `nrec.py` lines 37–57: with
   `rem = before`, the loop appends `E<rem>` at an edge, otherwise appends `S`
   and decrements; if `rem` is then 0 it breaks **before** the `R<id-hex>`
   segment. So B = 1 emits `S` alone and carries no identity; A = 1 likewise.
   The draft says this and withdraws "B,A ≥ 1". For B ≥ 2 the `S` leaves
   `rem ≥ 1` and the `R<id-hex>/…` segment is emitted (even for a length-0
   record the id is still written). Both-neighbours-present differing ids give
   different hex; one at the file edge gives `E<B>` against `S`. The corrected
   claim "B ≥ 2 and A ≥ 2 ⇒ N₀ ≠ N₁ implies σ differs" is right. The radii
   used are (48,36) and (8,8), so B = 1 never occurs. The draft's 64-bit
   caveat is honest: σ carries the full 32-byte identity, `C_*` uses 64-bit
   prefixes, expected colliding pairs ≈ 1.7e-4.
3. **T2 uses the public join and the merge precondition holds: pass, with a
   note.** `order_setjoin` calls `PS.compute_delta_nrec(old, new, before,
   after, work)` and constructs `PS.ReleaseIndex(...)` with `bytes.fromhex`
   digests (same identity bytes as `index_release`) and `array('I')` lengths
   (`LEN_FMT = "I"`). `pair_stream.py` is not edited. `compute_delta_nrec`
   writes `n_rec_indices.txt` from `sorted(n_rec)`, so it is ascending;
   `c_changed.txt` is written in `u_by_o1.tsv` order, which
   `order_stream` produced with `sort -k2,2n`, so ascending. Both index files
   are in new-release ordinals. `_symdiff` documents the sorted assumption but
   does not assert it (m4). `n_rec` excludes Δ and `c_changed` is the retained
   non-C0 set, so the two sets are comparable.
4. **Resources: pass.** All four sbatch files: 2 CPUs, `--mem=16G`, 
   `epyc-7513`, `biyik_1165`, `main`. Times: tests 01:00:00, letters 04:00:00,
   setjoin 08:00:00. All ≤ 16G and ≤ 8h. They keep the shared-checkout
   refusal, `LC_ALL=C`, `python3 -I`, fresh OUT per job. The setjoin peak is
   dominated by `compute_delta_nrec`, measured at 9.37–9.62 GB MaxRSS in the
   B2 jobs (14925727–14925729, sampled so a lower bound), 2 h 27 m wall. No
   resource finding beyond m5.
5. **Predictions contain no measured letter fraction: pass.** The draft states
   L(C0)/L1 ≤ 0.10, 1/f_L < 1.12 and symmetric difference ≤ 1,600,451.
   The only measured input it names is the record fraction 1,896,863 /
   41,243,524 = 0.046, and it says so. `L1 = 12,727,386,480` appears in code as
   a gate constant, not in the draft; it is a length total, not an L(C0).
   I found no L(C0) anywhere in the repo at `41f9971`. The draft's arithmetic
   is right (1/0.90 = 1.111…; 1/f < 1.5 iff L(C0) < L1/3). The flags in
   `LETTERS.json` use the same constants (0.10, 1.12) as the draft.

## Blocking

None. Specifically:

- No wrong inclusion is treated as true for B = 1.
- No frozen file is edited (table above).
- Nothing writes into the prior OUT.
- No prediction contains a measured L(C0)/L1.

## Major

**M1. `test_order_letters.test_removal` fails by reading.**
`test_removal` asserts `m["one_over_underline_f_L_ceil4"] == "1"`. The
payload value is `ceil_sig_ratio(L1, L1 - lc0, 4)` = `ceil_sig_ratio(30, 30, 4)`.
`Decimal(1).quantize(Decimal(10) ** (0 - 3), ROUND_CEILING)` formatted with
`"f"` is `"1.000"`. `test_ceil` in the same file asserts
`ceil_sig_ratio(2, 2, 4) == "1.000"`, which confirms the format. So the
removal fixture raises `AssertionError` and the letters synthetic job cannot
print `LETTER_TESTS_PASS`. This is a test defect, not an `order_letters.py`
defect. Fix by changing the expected string to `"1.000"`. Because the
reviewed test hash changes, the gate must be re-run on the new commit and the
diff checked to be test-only (`order_letters.py` still
`97bfa678…c7d922`). I did not execute anything; if the job passes, my reading
is wrong and this finding is withdrawn.

**M2. The T2 tolerance does not test the inclusion that the draft proves.**
The order memo already records |C_Δ ∪ C_R| = 30,435,959 and the frozen B2
`W_window_only` at (8,8) = 30,435,959 (`ORDER_PAIR_UNIREF.md`,
`RESULTS_PAIR_INTERPRET_B2.md`). The draft's own result
W₍₈,₈₎ ⊇ R₁∖C₀ says C ⊆ W^wo. Equal cardinalities and C ⊆ W^wo force
W^wo = C, so the draft's argument predicts `only_C = 0`, `only_window = 0` and
symmetric difference 0, up to 64-bit label collisions. With equal sizes,
|W^wo ∖ C| = |C ∖ W^wo|, so symmetric difference = 2·|C ∖ W^wo|. A bound of
1,600,451 therefore tolerates up to about 800,000 records of C outside W^wo,
which the theorem excludes. The number is carried over from the (48,36) T2
tolerance `n₁(q₀+q₁)`, where q counts length < 48. The spill at (8,8) needs a
neighbour shorter than 7, so it is a much weaker constraint. A pass at
≤ 1,600,451 would not confirm the inclusion. The draft is to be committed
unchanged, so a result of 0 would be consistent with the theorem and known
counts but would not be a pre-registered outcome. T2 may still run, but see
the conditions at the end.

**M3. Synthetic gates are weaker than the jobs they gate.**
(a) `test_order_letters` has no fixture that mixes Δ, C0 and CR with distinct
lengths. `test_identity` has Δ = CR = 0; `test_removal` has Δ = C0 = CR = 0.
The `else` branch that assigns a `raw1` record absent from `u_by_o1` to Δ, the
CR branch, and the two-stream alignment of `u_by_o1` against `raw1` are never
exercised, and that alignment is the part most likely to hide an off-by-one on
41 M rows. The `--uniref-gate` path is also untested. Only C0 letters, which
T1 needs, are summed in a non-trivial case (identity, 10/20/30).
(b) `test_order_setjoin.test_long_swap` asserts `symmetric_difference == 0`,
`only_C == 0`, `only_window == 0` but does not assert `n_changed == 4` or
`n_window_only == 4`. It would pass if both sets were empty. By reading, all
four records are CR and all four σ differ, so a correct run gives 4 and 4;
the test should say so. `test_spill` is non-vacuous (`only_window == 1`,
long, B changed in both sets).

## Minor

- **m1.** `L1 = 12,727,386,480` in `UNIREF_COUNTS` has no committed
  provenance. It is fail-closed (a wrong value aborts with `COUNT_FAIL`), but
  record where it came from (job 14954459 `SUMMARY.json`, `section1.L1`).
- **m2.** Neither script checks that `--out` is not inside `--prior` or equal
  to it. The sbatch makes a fresh OUT, so nothing writes into the prior OUT
  today. A one-line guard would make that a property of the code.
- **m3.** Under `--uniref-gate`, `order_setjoin` checks only `|Δ| = 8,910,702`,
  and only after the long computation. It does not check `n_changed =
  30,435,959` (the order job) or `n_window_only = 30,435,959` (B2 at (8,8)).
  Those two numbers are cheap integrity gates and would have caught a label or
  index-space error early. They must not be used to alter the result.
- **m4.** `_symdiff` assumes sorted input and does not assert strict increase.
  By construction both inputs are sorted (check 3); an assert would cost
  nothing.
- **m5.** Setjoin peak memory is the B2 figure, 9.37–9.62 GB sampled, in a
  16G allocation. The margin is about 6 GB on a lower-bound measurement. An
  out-of-memory kill is loud, not silent, so this is minor.
- **m6.** Missing prior files (`u_by_o1.tsv`, `delta64.txt`, …) raise an
  uncaught `FileNotFoundError`, not `LetterFailure`/`JoinFailure`. Exit is
  non-zero, so it is fail-closed.
- **m7.** The draft's two T1 predictions are one: L(C0)/L1 ≤ 0.10 implies
  1/f_L ≤ 1.111… < 1.12. The draft says so, but it is one prediction, not two
  independent ones. The 0.10 was chosen after the record fraction 0.046 was
  known; the draft discloses that.
- **m8.** `one_over_underline_f_L` in the JSON is a float. The exact ratio is
  recoverable from the integer fields `L1` and `L.C0`; the draft's "exact
  ratio" should be read as that quotient.
- **m9.** The sbatch files print `clone_sha` and `clone_dirty` but do not
  fail on a dirty clone or require a registered commit. Same as
  `order_stream.sbatch`. Submit from a clean clone at the committed sha.

## Submission answer

Question: may the UniRef T1 and T2 jobs be submitted after the synthetic jobs
pass and the prediction draft is committed unchanged?

- **T1 (`order_letters`): yes, once its synthetic job prints
  `LETTER_TESTS_PASS`.** At `41f9971` I expect it not to (M1). After a
  test-only fix, a re-run on the new commit and a diff check that
  `order_letters.py` is unchanged, T1 may be submitted. M3(a) leaves the
  Δ/CR alignment untested. Add a mixed fixture first if you want that
  covered before a 4 h job.
- **T2 (`order_setjoin`): yes, once its synthetic job prints
  `SETJOIN_TESTS_PASS`.** The job reads the prior OUT only, uses the public
  join, and fits the resources. With the draft unchanged, report `only_C` and
  the symmetric difference as measured. A pass at ≤ 1,600,451 must not be
  written up as confirming the inclusion (M2). Only `only_C = 0` and a
  symmetric difference of 0 bear on it, and the draft did not register that.
- Neither job may be submitted on the basis of this review alone if the
  synthetic jobs fail. The review does not cover results.

## Scope and limits

- Not run: any Python, any test, any job. M1 and the M3(b) expectation are
  derived by reading.
- Not reviewed: the contents of the prior OUT on `/scratch1`, job logs, or any
  UniRef result. The three class counts and cardinalities used above are the
  ones recorded in the committed memos.
- No theorem is added here; the inclusion argument is the draft's, checked
  against `nrec.py` lines 37–57.
