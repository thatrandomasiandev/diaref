# Independent correctness review: frontier invalidation

Reviewer did not author the implementation. Nothing was executed: no Python, no tests, no Slurm, no git. Every claim below comes from reading the source:
`halo/frontier.py`, `halo/test_frontier.py`, `halo/ri_update.py` (selection mode), `halo/ri_format.py` (`select_sets`, `ReleaseIndex`, `_load_index`, `bind_records`), `nrec/nrec.py` (`sigma`, `nrec`, `selection`), `research/frontier/ARGUMENT.md`, `carc/frontier/PROTOCOL.md`, `engineering/fast_update.py` (`contexts_fast`, `halo`, `hashes`), `carc/perf/p0_profile.py` (`frontier`).

Notation: run \([u,v)\), \(a=s(u)\), \(b=t(v-1)\). Code uses local coordinates, so `start` = \(s(i)-a\) and `total` = \(b-a=\sum L+(v-u-1)\).

---

## Verdicts on the eight claims

### 1. Stream coordinates. NOT A DEFECT.

Before walk in `sigma` (`k = i-1`, `rem = B`). Each step emits `S` for position \(t(k)=s(k+1)-1\). If `rem` reaches 0 it stops. Otherwise it emits residues \([L_k-\text{take},L_k)\) of record \(k\), which sit at positions \(t(k)-\text{take}\ldots t(k)-1\). The next step moves to \(k-1\). When \(k<0\) it emits `E<rem>` and never an `S`. So the walk consumes exactly \([s(i)-B,s(i))\), and the part left of 0 is `E`.

After walk (`k = i+1`). It emits `S` for position \(t(i)\), then residues \([0,\text{take})\) of \(k\) at \(s(k)\ldots\). When \(k\ge n\) it emits `E<rem>` with no `S`. So it consumes exactly \([t(i),t(i)+A)\), and positions at or beyond \(t(n-1)\) are `E`. There is no trailing separator. This matches the module docstring and ARGUMENT.

Equality at the run boundary:
- \(s(i)-B=a\): the last unit consumed is residue 0 of record \(u\) (position \(a\)). `rem` becomes 0 inside the `R` step, so the loop exits before emitting `S` for \(t(u-1)\).
- \(t(i)+A=b\): the last unit is residue \(L_{v-1}-1\) (position \(b-1\)). The loop exits before emitting `S` at \(b\).
- When a window's extreme position is a separator, that separator is \(t(k)\) with \(u\le k<v-1\). The `S` is emitted, `rem==0` triggers the `break`, and the next record is never named.

No off-by-one. Zero-length records cannot reach `sigma` because `_walk` refuses length 0 and `_matched_length` refuses ≤0. Even if one did, `take=0` emits a zero-width `R`, which still carries its identity.

### 2. Interior certificate. NOT A DEFECT on inputs where `old.identities[old.pos[d]] == d`.

Take \(i\) interior, so \(s(i)-B\ge a\) and \(t(i)+A\le b\). By claim 1, both walks visit only records \(u..v-1\) and the separators strictly between them. They emit no `E`, no `S` at \(a-1\), and no `S` at \(b\). For each visited \(k\), the run construction gives:
- \(p_k=p_u+(k-u)\);
- the length guard gives `old_lengths[p_k] == new_lengths[k]`, a positive int.

Each segment's `lo`/`hi` depends only on \(L_k\) and the remaining `rem`. The remaining `rem` evolves identically on both sides because it depends only on the same \(L\) sequence. So `S` positions, `L`, `lo`, and `hi` all match.

Identity is the one link that the code does not check. The `R` segment hex is `old_ids[p_k]` on the old side and `new_digests[k]` on the new side. The code assumes these are equal because `p_k = old.pos[new_digests[k]]`. That holds only if `pos` is the inverse of `identities`. `_load_index` guarantees this, because `pos = _unique(identities, ...)`. So do the test `materials`. `partition_frontier` does not check it (see Defects, D-cond).

Attacks:
- **Moved block.** Runs are defined by consecutive old positions, not by file offset. An interior window stays inside the block. Safe; worked out in claim 5.
- **Short-record chain.** The walk crosses as many records as the window covers. All of them are inside \([a,b)\) and therefore in the run. Safe.
- **File edge.** A run at file index 0 has \(a=0\). An interior entry needs \(s(i)\ge B\), so its walk never reaches \(k<0\). The aligned old run may start at \(p_u>0\), but the old walk also stops inside the old run. Safe. The same holds at the right edge.
- **Focal length.** `sigma` never reads \(L_i\) or the focal identity. The guard on the focal entry is therefore conservative only (see Conservative, C3).

### 3. Length guard. NOT A DEFECT in `frontier.py`. There is a test gap (T1).

`sigma` reads a length only for visited neighbors, and every visited neighbor of an interior entry is a run member. Run membership requires `_matched_length` both at run start (line 118) and at extension (line 128). So a planted disagreement on any visited neighbor puts that neighbor outside the run. The entry's window then reaches past \(a\) or \(b\), and the entry is in \(F\). `type(...) is int` excludes `bool` and `numpy` scalars. Those fall into \(F\), which is conservative. `_walk` yields Python `int` via `struct.unpack_from`, and `bind_records` yields `len()`, so on reachable data the guard is idle.

### 4. Set equality. NOT A DEFECT.

- `delta`: same `old.pos.get(digest) is None` branch as `select_sets`.
- `removed`: `present = set(new_digests)` is built once, outside the scan. The comprehension is the same as `select_sets` (`H1`), in the same order, and returns a list.
- `n_rec`: same `nrec.sigma(ids, lens, idx, before, after)` byte comparison. The loop is over `part["frontier"]`.

Each retained index is appended exactly once, because outer-loop positions are visited once and runs are disjoint. So `sigma` is called exactly twice for every frontier index and never for an interior index or a `delta` index. Given claim 2, \(N^F_{\text{rec}}=N^{\text{full}}_{\text{rec}}\).

The `RuntimeError` coverage check compares counts, not sets, but the construction makes the sets right.

### 5. Tests. The worked claims are TRUE. There are gaps (T1–T4).

**Reversal** (`test_reversal_has_no_certifying_interior`). New index \(i\) holds old record \(24-i\). Consecutive old positions decrease by 1, so every entry forms its own run (`runs = 25`). A one-record run has `total = 1`, and `0 - 16 < 0` puts it in \(F\). For all 25 entries the before signatures differ:
- \(i=0\): new before is `E16`. The old record is index 24, whose before is `S,R(s23),…`.
- \(1\le i\le 23\): the nearest new left neighbor is old \(25-i=j+1\). The nearest old left neighbor of \(j=24-i\) is \(j-1\). The identities differ.
- \(i=24\) (old \(j=0\)): new before is `S,R(s01),…`. Old before is `E16`.

So all 25 are in \(N_{\text{rec}}\). TRUE. The digests are distinct because the ids `s00..s24` are the headers.

**Moved block** (`Z` length 50, then `s00..s24`, moved to `s00..s24, Z`).
- New \(k\le 24\) maps to old \(k+1\). New 25 maps to old 0, and \(0\ne 25+1\). So `runs = 2`.
- Run 1: \(s(k)=2k\), \(t(k)=2k+1\), \(b=49\). Interior iff \(2k\ge16\) and \(2k+33\le49\), i.e. \(k=8\).
- New index 8. Before \([0,16)\) gives `S,R s07,…,S,R s00`: 8 S plus 8 R is 16, and it stops at s00 residue 0. After \([17,49)\) gives `S,R s09,…,S,R s24`: 16 plus 16 is 32, and it stops at position 48.
- Old index 9 has \(s=51+16=67\). Before \([51,67)\) covers the same records and stops at s00, position 51. After \([68,100)\) covers the same records, ending with s24 at 99, where old \(t(25)=100\).
- The bytes are equal, so 8 is not in \(N_{\text{rec}}\).
- Index 0: new before `E16` vs old `…,R Z/50/…,S`. Index 24: new after `S,R Z/50/0/31` vs old `E32`. Index 25 (Z): new before `…,S` vs old `E16`. All three are in \(N_{\text{rec}}\).

TRUE.

**Planted length** (30 length-1 records, `old.lengths[0] = 4`).
- Index 0 fails the guard: it goes to \(F\) and `length_breaks = 1`.
- Run \([1,30)\): local start of record \(k\) is \(2(k-1)\), and `total` \(=29+28=57\). Interior iff \(2(k-1)\ge16\) and \(2(k-1)+33\le57\), i.e. \(9\le k\le13\). So 8 is in \(F\).
- New index 8, before window: 7×(S,R) gives 14, then S gives 15, then the `R` of record 0 with `take = 1`. On the old side the segment is `R<h0>/4/3/4`. On the new side it is `R<h0>/1/0/1`. They differ, so 8 is in \(N_{\text{rec}}\).
- Index 9, before window: 8×(S,R) = 16 over records 8..1. It never reaches record 0. Equal, interior, and not in \(N_{\text{rec}}\).

TRUE.

Other hand arithmetic checks:
- Long-record test (\(L=60\)): \(b=304\). Index 1: \(61-16\ge0\) and \(121+32\le304\). Index 3: \(243+32\le304\). Index 4: \(336>304\). So interior is \(\{1,2,3\}\).
- Exact-radius edit: run \([1,25)\) has `total` 47. It needs \(k\ge9\) and \(k\le8\), so there is no interior. Index 8's before window reaches position 0, the edited s00.
- Separator test: \(b=11\). \((6,0)\) gives `R,S`. \((7,0)\) gives `E1,R,S`.
- Tiny test: `E29` = \(32-1-2\).
- Transitive test: \(4\times4=16\), covering t5..t2.

**Assertions that still pass if every retained entry is signed** (an empty interior, or a correct partition with signing ignoring it):
- every `compare()` assertion on `delta`, `n_rec`, and `removed`, plus \(N_{\text{rec}}\subseteq F\), disjointness, union, `n_retained`, `length_breaks`, and partition equality. `sigma_calls == 2|F|` also passes when \(F\) = retained.
- every `n_rec`/`delta`/`removed` membership assertion and every `runs` assertion;
- all of `Randomized`, `Refusals`, and `Locks`.

**These fail:**
- the interior-set equalities in the long-record, exact-radius, separator, moved-block, and zero-radius tests;
- `assertIn(…, interior)` in the distant-edit and planted-length tests;
- `sigma_calls == 4 / 48 / 0` and the `assertLess`;
- `signed_new`, which catches signing that ignores a correct partition.

So a no-skip implementation is caught.

**Assertions that still pass if an edge entry with equal signatures is skipped:** this depends on which edge.
- A before-side off-by-one (`start - before >= -1`) is caught by `got7["interior"] == set()` (start 6, \(6-7=-1\)).
- An after-side off-by-one (`end + after <= total + 1`, equivalently `total` counting a trailing separator) passes every hand test. Each test's arithmetic misses the boundary \(t(i)+A=b+1\):
  - length-1 runs: \(t+32\) is odd while \(b+1\) is even;
  - \(L=60\) runs: \(61(m-k)=92\) has no solution;
  - the separator test uses `after = 0`.

  Whether `Randomized` hits the boundary together with an edge-status change is not guaranteed. This is test gap T2, and that skip is not always safe (see T2).

### 6. Integration. NOT A DEFECT.

- `update(..., selection="full")` is the default and calls `ri_format.select_sets`.
- An unknown mode raises `ContractError` inside the `try`, which produces a refusal.
- Frontier keys are added only under `if selection == "frontier"`.
- The publication path consumes only `chosen["delta"]`, `["n_rec"]`, `["removed"]`, and `["sigma_calls"]`. `encode_index` takes the new arrays, and `theta` is untouched. The frontier and interior sets do not enter `status`.
- `select_sets` as read uses radii 16 and 32 at the call, builds `H1` once, and has no frontier reference.

What a reviewer can check: the only full-path change is the module-level `import frontier`, whose side effect is a `sys.path` insert of directories that are already present. If `frontier.py` fails to import, full mode fails too. That is a coupling, not a correctness defect.

I did not diff `select_sets` against the qualified commit (see protocol gap P1).

### 7. Protocol counts. NOT A DEFECT. They follow from the predicate under `length_breaks = 0`.

Arithmetic consistency:
- 575748 − 10239 = 565509 retained;
- 574627 − 9118 = 565509;
- 565509 − 16865 = 548644 interior;
- 2 × 16865 = 33730;
- 2 × 565509 = 1131018.

Predicate match with `p0_profile.frontier`:
- P0 tests `starts[k] - B >= starts[i0]` and `ends[k] + A <= ends[i1]` in global coordinates. Subtracting `starts[i0]` gives the code's `start - before >= 0` and `end + after <= total`, because `ends[i1] - starts[i0]` \(=\sum L+(\text{span}-1)\), which is `total`. The `off += len+1` step after the last record never enters `ends`.
- P0 runs are maximal consecutive-\(p\) intervals. With every length matched, the code's runs are identical.
- `F.hashes` and `contract.entry_hash` are the same function, sha256 of `header + "\n" + seq`.
- P0's `old_pos` keeps the last index and the code keeps the first. These agree because duplicates are refused.

No coordinate is baked in that the code lacks.

### 8. Complexity text. Doc defect only. The code does not use the bound.

The per-run bound \(\lfloor(B-1)/2\rfloor+\lfloor(A-1)/2\rfloor+2\) is correct for positive lengths:
- Starts increase by at least 2 from 0, so at most \(\lfloor(B-1)/2\rfloor+1\) starts fall in \([0,B)\).
- Ends decrease by at least 2 from \(b\), so at most \(\lfloor(A-1)/2\rfloor+1\) ends fall in \((b-A,b]\).
- At \(B=0\), \(\lfloor -1/2\rfloor+1=0\), which is correct.

But the `select_sets_frontier` docstring says "\(|F|\) … is also at most \(r\cdot(\ldots)\)". That is false when `length_breaks > 0`, because length breaks are in \(F\) and are not counted in \(r\). Counterexample: every retained entry is a length break, so \(r=0\) and \(|F|=n_{\text{retained}}\). The correct statement is \(|F|\le r(\ldots)+\texttt{length\_breaks}\). ARGUMENT's per-run phrasing is correct. No code path reads the bound, so it is not a selection defect.

---

## Defects: \(N^F_{\text{rec}}\ne N^{\text{full}}_{\text{rec}}\)

**None on inputs reachable through `load_index` + `bind_records` or the test `materials`.**

**D-cond (reachable only by violating the `ReleaseIndex` invariant `old.identities[old.pos[d]] == d`).**

The length guard was added so that planted inconsistent arrays are not certified. The identity link was not given the same treatment. Run membership uses `old.pos`, but `sigma` reads `old.identities`. Failing input:
1. Build 30 length-1 records `s00..s29` with `materials`.
2. Set `old.identities[0] = b"\x01" * 32` without touching `old.pos`. Pass the unmodified new release.
3. Every new digest resolves through `pos`, and the old positions are \(0..29\) consecutive with equal lengths. That gives one run, `total` = 59, and interior \(\{8,\ldots,13\}\) (\(2k\ge16\), \(2k+33\le59\)).
4. Index 8's before window reaches position 0. The old `sigma` emits `R0101…/1/0/1` and the new one emits `R<h_s00>/1/0/1`.
5. `select_sets` puts 8 in \(N_{\text{rec}}\). The frontier selector skips it.

`select_sets` would also report 0 as retained, so both selectors agree on `delta`. Only `n_rec` differs.

---

## Conservative extra comparisons (not defects)

- **C1.** Entries in \(F\) whose signatures match. On W1, ARGUMENT says there are 10 (16865 − 16855). They are signed by design.
- **C2. Window ending exactly on the separator just outside the run** (\(t(i)+A=b+1\) or \(s(i)-B=a-1\)). The predicate puts the entry in \(F\). `sigma` emits that `S` and stops without naming the neighbor, so when both releases have a record there, the signatures are equal. This is extra work, not an error. It is safe only when the predicate is strict, as written.
- **C3.** The focal entry's own length mismatch puts it in \(F\) and splits the run, even though `sigma` never reads the focal length.
- **C4.** Length-break or type-mismatch entries (e.g. `numpy` ints), which are always signed.

---

## Test gaps: bugs the current tests would not catch

- **T1. Length guard on run extension is never exercised.** The only planted disagreement is at old record 0, which is always a run start. Deleting the `_matched_length` check at line 128 would pass every test.

  Failing input: 30 length-1 records, `old.lengths[15] += 3`, new release unchanged.
  - Correct behavior: index 15 is a break. Run \([0,15)\) has `total` 29 and no interior (\(2k\ge16\) and \(2k+33\le29\) are incompatible). Run \([16,30)\) has `total` 27 and no interior.
  - With line 128 deleted: a single run with `total` 59 and interior \(\{8..13\}\).
  - Index 13's after window \([27,59)\) contains position 30, record 15, where the old segment is `/4/0/1` and the new is `/1/0/1`. The same holds for indices 8–12, since \(t(8)+32=49>30\).
  - So \(N_{\text{rec}}\) misses \(\{8..13\}\). Encode this case with `old_index=old` and assert `{8,…,13} <= n_rec` and `length_breaks == 1`.

- **T2. After-side off-by-one with an edge-status change is never hit.** A bug of the form `end + after <= total + 1` is not caught by any hand test (arithmetic in claim 5) and is not guaranteed by `Randomized`.

  Failing input, radii (16, 32):
  - old = `X`(40), `Y`(40), `Z`(30); new = `X, Y, Z, W`(any).
  - In the new release, run \([0,3)\): \(s(Y)=41\), \(t(Y)=81\), \(b=81+1+30=112\), \(t(Y)+32=113=b+1\).
  - Correct predicate: \(113>112\), so Y is in \(F\). Old `sigma` after is `S,R Z/30/0/30,E1`. New is `S,R Z/30/0/30,S`. They differ, so Y is in \(N_{\text{rec}}\).
  - The buggy predicate marks Y interior and misses it. Assert `1 in frontier` and `1 in n_rec`.
  - Mirror it on the left with old = `X`(14), `Y`(40) and new = `W, X, Y`. Then \(s(Y)-16=-1\), old before is `E1,R X/14/0/14,S`, and new before is `S,R X,S`. The existing (7,0) test already pins the left side for partition membership but not for an \(N_{\text{rec}}\) consequence.

- **T3. No deterministic interior-crossing deletion.** Every hand deletion is at index 0. A bug relaxing `j_next != old_position[j-1] + 1` to `j_next > old_position[j-1]` is caught only if `Randomized` happens to produce a mid-file deletion under an interior entry.

  Failing input: 30 length-1 records `s00..s29`; new release deletes `s15`.
  - Correct behavior: runs \([0,15)\) and \([15,29)\), neither with interior.
  - Buggy behavior: one run with interior \(\{8..12\}\) (`total` 57).
  - New index 12's after window covers the record at new position 15, which is old s16. Old index 12's window has s15 at that slot. So 12 is in \(N_{\text{rec}}\) and would be missed.

- **T4. The identity invariant (D-cond) is neither guarded nor tested.** If the repair below is adopted, encode the D-cond input.

- **Minor.** `Locks.test_select_sets_source_does_not_call_the_frontier` checks two substrings and two absences. A behavioral change to the `delta` or `removed` lines of `select_sets` would pass it (see P1).

---

## Protocol gaps

- **P1.** `halo/ri_format.py` is hashed but not frozen. "`select_sets` unchanged in behavior" therefore rests on the substring lock. Pin `sha256(inspect.getsource(ri_format.select_sets))` to the value from the qualified release-index commit, as a pre-Phase-A stop.
- **P2.** The kill thresholds pin \(|F|\), runs, and interior as counts. A predicate bug that moves equal-signature entries between \(F\) and interior in equal numbers would keep the counts and also keep \(N_{\text{rec}}\). Only C1-type entries can move silently, so this cannot change \(N_{\text{rec}}\), but it means the counts do not certify the partition. If the partition itself is meant to be checked, Phase A should compute P0's `frontier()` predicate in process on the same arrays and require set equality of \(F\).
- **P3.** `length_breaks = 0` on W1 means Phase A never exercises the guard on real data. The guard's only evidence is the unit test, which misses the extension branch (T1). Add T1 before registration.
- **P4.** Frontier diagnostics are written only on `PUBLISHED`. A Phase B refusal after selection loses `frontier_entries` and `length_breaks` from the status. This does not affect correctness, but the stop rule cannot report them.

---

## Verdict

Sound as written for every input that `ri_update` can construct. `load_index` builds `pos` from `identities` and refuses zero lengths. `bind_records` stores `len(seq)`. Under those invariants, an interior entry's two `sigma` walks visit the same aligned run records with equal identities and lengths. They emit no edge and no out-of-run separator, including at both equality boundaries, so \(N^F_{\text{rec}}=N^{\text{full}}_{\text{rec}}\), with `delta` and `removed` matching and `sigma` called exactly \(2|F|\) times. The protocol counts follow from the P0 predicate when no length breaks occur.

The one route to disagreement is a `ReleaseIndex` whose `pos` and `identities` disagree. The length guard was written to refuse exactly that kind of planted inconsistency, but identities get no such check. If the same standard is meant to apply, the single smallest repair is to require `old_ids[j] == new_digests[i]` alongside `_matched_length` at both run start and run extension, and to treat a mismatch as a break.

Independently of that, T1 and T2 should be added to the test file before registration, because the current tests would pass with the guard's extension check removed or with an after-side off-by-one.
