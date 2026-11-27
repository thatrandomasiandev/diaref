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

---

# T3 review: amend v2 and the follow-up memo (round k=2)

exploratory. s3=false. speed_claim=false.

Independent reviewer; I wrote none of the measurement code. Read-only again: no
memo or amend edited, no Python run, nothing pushed or submitted. This section
is an addition to this file only. The T1 and T2 numbers below are taken from
the committed memo as given; I did not recompute them from the OUT directories
(`bc` was used only for arithmetic on the integers the memo quotes).

Read, at `HEAD = f9810ce4ecc020da091bcf93f8813a89d202022b`:

| File | Commit | sha256 |
|---|---|---|
| `carc/sizing/ORDER_FOLLOWUP_UNIREF.md` | `28fbcf4` | `e0c1f1a313238839d264ac864a0b7a16621e0fcffb3f54c09fb1d16dbc0bdf3b` |
| `carc/sizing/INTERPRET_PAIR_UNIREF_AMEND_v2.md` | `f9810ce` | `62c4f8f81069c7109be5931080456522e960463494b9de757086e0eb98e3c1d7` |
| `carc/sizing/PREDICTION_ORDER_FOLLOWUP.md` | `ca814f1` | `6a1ccebb8c3100f06caebc8cdee962cf79de329c3e2f1ecd971ef4762edcb1e1` |
| `carc/sizing/INTERPRET_PAIR_UNIREF_AMEND.md` (v1) | `3167bf8` | `16708e29d05d07f120986570c7b598a6eb33983c580e5b7b4cba5ad06a76ac38` |

## T3 verdict

**Blocking: 0. Major: 3. Minor: 5.** The sentence's substance survives
(60.3% of unchanged records; the 1.040 factor; the letter basis). **It does not
survive verbatim**: "at least 0.9623" is a lower bound rounded the wrong way
(M-T3-1), and "must be recomputed" claims necessity the signature rule does not
give (M-T3-3). Both are one-phrase fixes. The sentence should not go into the
paper until they are made and the provenance gap (M-T3-2) is closed.

## Blocking list, one by one

| Blocking condition | Finding |
|---|---|
| Amend uses \(|W|/n_1\) or 0.954 as the letter bound | **No.** 0.954 appears in the memo (line 6) and in v2 (lines 9, 45) only to disclaim it as a record fraction. The bound is \(1 - L(C_0)/L_1\), a letter quantity. |
| Bound written "≤ 1.048" | **No.** v2 line 25 writes "This is not \(\le 1.048\)". The bound is 1.040 (ceiling of 1.03918). |
| Set equality claimed without T2, or when the difference was not 0 | **No.** Equality is claimed only at (8,8), cited to T2 job 14961501, symmetric difference 0, short/long 0/0. The inclusion at other radii (48,36) is stated as an inclusion (\(\supseteq\)), not as equality. |
| v1, the frozen interpret memo, or `main.tex` edited | **No.** `git diff 22045ef HEAD` is empty for `INTERPRET_PAIR_UNIREF.md`, `INTERPRET_PAIR_UNIREF_AMEND.md`, `ORDER_PAIR_UNIREF.md`, `nrec/nrec.py`, `order_stream.py`, `pair_stream.py`, `paper/main.tex` (sha256 `2e853073…0260` at both `22045ef` and `f9810ce`). `order_letters.py`, `order_setjoin.py` and the sbatch files are unchanged since `41f9971`. Hashes in the table above and the first section match. |
| Sentence's 0.9623 or 1.040 disagrees with T1 | **No at the precision T1 reports; see M-T3-1 for the direction defect.** T1 records \(\underline f_L = 0.96230\) and ceiling 1.040. The sentence repeats those. The exact quotient disagrees with "at least 0.9623" in the seventh decimal. |

## B=1 argument

Checked against `nrec.py` lines 37–57. The memo's "Inclusion" section and v2
state it correctly: with `rem` equal to `before` (or `after`), a present
neighbour contributes `S` first and the loop breaks if `rem` is then 0, before
the `R<id-hex>` segment is written. So \(B=1\) and \(A=1\) emit no identity and
the "every \(B,A\ge 1\)" claim is false; the corrected claim is for
\(B\ge 2\) and \(A\ge 2\). v2 says the hole does not apply at (48,36) or
(8,8). No equality is inferred from the inclusion. This matches the check made
in the first section of this file. The memo's line citation (39–47 and 49–57,
the before and after setup plus loop) is accurate for the file as read.

## Numbers against T1 and T2

Integers from the memo, arithmetic with `bc`:

| Quantity | Memo | Recomputed from memo integers |
|---|---|---|
| \(L_1 - L(C_0)\) | (partition sums to \(L_1\)) | 12,247,557,683; the four letter masses sum to 12,727,386,480 |
| \(L(C_0)/L_1\) | 0.03770 | 0.0377004971 |
| \(\underline f_L\) | 0.96230 | **0.9622995029** |
| \(1/\underline f_L\) | 1.03918 | 1.0391775086 |
| 4-sig ceiling of \(1/\underline f_L\) | 1.040 | 1.040 (ceiling of 1.03917…) |
| \(L(\Delta), L(C_\Delta), L(C_R)\) over \(L_1\) | 0.2309, 0.3085, 0.4229 | 0.230924, 0.308463, 0.422912 |
| \(|C_R|/|U|\) | 0.603 | 19,503,303 / 32,332,822 = 0.603204 |
| \(|C_\Delta|+|C_R|\) | 30,435,959 | 10,932,656 + 19,503,303 = 30,435,959 |

All table values agree with the memo. The predictions in
`PREDICTION_ORDER_FOLLOWUP.md` were committed (`ca814f1`) before the results
memo (`28fbcf4`) and its sha256 equals the draft I reviewed in the first
section, so it was not altered. All three outcomes recorded (0.03770 ≤ 0.10;
1.03918 < 1.12; 0 ≤ 1,600,451) agree with the recorded predictions. As noted
in M2 above, the third was never a discriminating test; the measured 0 is the
sharper, theorem-consistent result and should be reported as measured, not as
having been pre-registered.

The test fix `58b8bf9` is test-only, matches M1 and the M3(b) assertion from
the first section, and leaves `order_letters.py` and `order_setjoin.py` as
reviewed. M3(a) (no mixed Δ/C0/CR letters fixture) was not addressed; T1
reproducing the three class counts of 14954459 under `--uniref-gate` is the
evidence that the alignment is right at full scale. I accept that as
sufficient for this exploratory result.

## Major

**M-T3-1. "At least 0.9623" is rounded in the wrong direction.**
\(\underline f_L = 12{,}247{,}557{,}683 / 12{,}727{,}386{,}480 = 0.9622995029\),
which is **below** 0.9623 by about \(5\times10^{-7}\). A lower bound may be
rounded down, not to nearest. So
"at least 0.9623 of letters" (memo line 93, v2 line 52) and
"\(L(W)/L_1 \ge 0.96230\)" (v2 line 23) are, read strictly, false at the
fifth decimal. The effect on the conclusion is nil: 0.9622 gives
\(1/0.9622 = 1.0393\), still ceiling 1.040, still < 1.05 and < 1.5. The
project already ceilings the upper bound for this reason; the lower bound needs
the matching floor. Fix: "at least 0.9622" (floor to 4 places), or give the
exact value "0.96229…". T1's recorded \(0.96230\) is a rounded display value
and may stay as such in the table. I classify this as major, not blocking,
because the number agrees with T1 as T1 reports it and no conclusion moves; if
the sentence is read as a theorem it is wrong by 5e-7 and must be changed
before it is applied.

**M-T3-2. The memo gives no provenance for the two measuring jobs.**
`ORDER_FOLLOWUP_UNIREF.md` cites jobs 14961500 and 14961501 but not the clone
commit and dirty flag, the OUT paths, elapsed time, MaxRSS, exit codes, or the
passing synthetic-gate job ids on the post-`58b8bf9` commit. Compare
`RESULTS_ORDER_TEST.md`, which records them for the earlier gate. I cannot,
from the repo, confirm that T1 and T2 ran from a clean checkout at or after
`58b8bf9`, that the synthetic jobs passed first, or that both jobs read the
unmodified order OUT. Add one table per job. This is the same class of gap as
a result without its run record; the numbers are not in doubt, their audit
trail is.

**M-T3-3. "Must be recomputed" claims necessity; the bound is on the
signature rule.** \(W\) is the set the N_rec signature \(\sigma\) invalidates.
\(\sigma\) is a sufficient dependency signature: identical \(\sigma\) implies an
unchanged record; a different \(\sigma\) means the rule recomputes it, not that
the output must differ. So 0.9622 of letters is a lower bound on what **this
invalidation rule** recomputes, and "incremental replay can save at most a
factor 1.040" holds for replay under that rule and a cost proportional to
letters recomputed. It is not a bound on any replay. A rule with a tighter
dependency set would not be covered. Suggested scope: "…at least 0.9622 of
letters are recomputed under the N_rec window rule, so replay under that rule
saves at most a factor 1.040." The bound is also exactly tight at (8,8): T2
equality plus \(\Delta\subseteq W\) give \(L(W)/L_1 = 0.9622995\) there, and it
is only a lower bound at (48,36), where \(W^{\mathrm{wo}}\) is 1,075 records
larger. The sentence names neither radius; adding "at (8,8) and (48,36)" would
help.

## Minor

- **m-T3-1.** v2 line 7 says `CLAIMS.md` and `main.tex` "live on `paper2-draft`,
  not in this repo". `paper/main.tex` is tracked on `p2-pilots` (an older
  manuscript, unchanged and containing no `f_L`, 0.954 or 1.048). `CLAIMS.md`
  is not tracked here. Reword to "the `paper2-draft` copies"; the non-edit
  claim is true either way.
- **m-T3-2.** The sentence says "gain new neighbours by reordering alone".
  \(C_R\) is defined as: neighbours changed, neither new neighbour in \(\Delta\),
  neither old neighbour in \(R_m\). "Reordering alone" is the correct reading of
  that definition, but it is of the identity-level \(U\), and 64-bit prefixes
  label the classes. The sentence is right to say "unchanged records" and
  should keep the percentage in records (60.3%), as v2 does in its prose.
- **m-T3-3.** "\(L(W\cup H)\)" in v2 is stated without defining \(H\)
  (header-only records) in this file. Header-only records are already in
  \(\Delta\), so \(W\cup H = W\) here and the clause adds nothing; define or
  drop it.
- **m-T3-4.** The memo's "Verify jobs, quoted, not reconciled" block is about
  input verification (jobs 14873619, 14874900), which is not what T1 and T2
  measure. I confirmed both quotes exist in `INPUTS_PAIR_STREAM.md` and
  `RESULTS_PAIR_STREAM_FULL.md`. It reads as stray context; either say why the
  inputs of 14954459 are the same files or drop it.
- **m-T3-5.** From the first section, still open and not blocking: no
  `--out`-versus-`--prior` guard (m2), no gate on `n_changed` or
  `n_window_only` (m3). The measured values made both moot for this result.

## Does the paper-ready sentence survive?

Current text, in both the memo and v2:

> Between UniRef50 2026_03 and 2026_04, 60.3% of unchanged records gain new
> neighbours by reordering alone; at least 0.9623 of letters must be
> recomputed, so incremental replay can save at most a factor 1.040.

- **60.3% of unchanged records:** survives (0.603204).
- **1.040:** survives (ceiling of 1.03918).
- **"at least 0.9623":** does not survive as written; use 0.9622 (M-T3-1).
- **"must be recomputed", "incremental replay can save":** scope to the
  N_rec window rule (M-T3-3).

Reviewer's minimal replacement, for the author to adopt or not:

> Between UniRef50 2026_03 and 2026_04, 60.3% of unchanged records gain new
> neighbours by reordering alone; under the N_rec window rule at least 0.9622
> of letters are recomputed, so replay under that rule saves at most a factor
> 1.040.

With those two edits the sentence agrees with T1 and T2, uses no record
fraction as a letter bound, and does not claim set equality beyond (8,8).
