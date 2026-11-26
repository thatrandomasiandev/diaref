# Independent review: PAIR interpretation B1–B3

exploratory. s3=false. speed_claim=false. Not O1. Reviewer wrote none of the code under review. Findings only; no fixes applied.

- Implementer tip reviewed: `09908fb222325059fba1fd77b93c2b76eba569df` (branch `p2-pilots`)
- Registration commit: `3483bb665edba6052b5b269c74cf20ac0c4b3656`
- Bound `pair_stream.py` lineage: `face7d6` (ancestor of `09908fb`: yes)

## 1. Binding (sha256 of file contents at `09908fb`)

Computed with `git show 09908fb:<path> | shasum -a 256`.

| File | sha256 |
|---|---|
| `carc/sizing/PROTOCOL_PAIR_INTERPRET.md` | `f930054b381ec11b7b310ed7e6e700962b744c259f24cbc2d38f90b1e6053fd8` |
| `carc/sizing/pair_interpret_b1.py` | `0172e66e86fa49c2405d3ab3f9cd53535de69432d86c0a5a97800efc61dae535` |
| `carc/sizing/pair_interpret_b1.sbatch` | `f2ff4f78d75271af2abbeda97ce9c452fa6e3f41ae1908fd2c8d588b2a5fc24a` |
| `carc/sizing/pair_interpret_b2.sbatch` | `231eeaf0d8ceebd5b0e1ddd79ab269d4341af6372e94d51114326eee154bbcea` |
| `carc/sizing/pair_interpret_b3.py` | `cfe79fbf766fadc4f571c29c03a99173ba452c4042db352ea8646a42b0f179cc` |
| `carc/sizing/pair_interpret_b3.sbatch` | `2b8af5446cb121667fe0bd11d288712b1c2c6a61eeb1f343ecf2762f3b888300` |
| `carc/sizing/test_pair_interpret_b3.py` | `01000ec092e6343eb11d6e9ba3f662e6106b95188f9feddc6db4b175a087a6cf` |
| `carc/sizing/test_pair_interpret_b3.sbatch` | `e8ec22ab28b822bbb7419056b8576f4e389e6fa35ff6c8a6c00f35e2988df9af` |

Cross-reference (not under review): bound `carc/sizing/pair_stream.py` = `8d420ee4df73e8066790e51f63a89f27e5fbccb2ee2dd0e8dc920f53b436df55` (git blob `8eee8db0870987fccaf817f21d31681d928e0cea`).

`PROTOCOL_PAIR_INTERPRET.md` at `09908fb` is byte-identical to the registration commit `3483bb6` (`git diff --quiet 3483bb6 09908fb -- <file>` → unchanged; sha256 of `3483bb6` blob matches the table).

## 2. Findings

**Counts: blocking = 1, major = 3, minor = 6.**

Method: read all eight files line by line; cross-read bound `pair_stream.py` (`index_release`, `check_o7`, `compute_delta_nrec`, `accession_churn`, `classify_w`, `write_pair_report`, `reference_pair`, `ReleaseIndex`) and frozen `nrec.sigma`; `bash -n` on all four sbatch files (all pass); local probes in `/tmp` only (no repo writes, no jobs). Swiss-Prot and UniRef-scale inputs were not available locally, so those paths are **not verified** by this review.

### Blocking

**BL-1. `pair_interpret_b3.py` raises `NameError` before any record is indexed (`array` never imported).**
`index_release_mode` calls `array.array("I")` (line 42), but the module imports only `argparse, hashlib, json, sys, time, Path` (lines 13–18) and `pair_stream as PS`. `import array` is absent, and `array` is not exposed as a bare name. *Measured* locally (Python 3.11.9): `hasattr(B3, "array") == False`, and `B3.run_mode(..., mode="stock", ...)` on a 3-record synthetic pair prints `NameError: name 'array' is not defined` immediately after `stage_index_old_start`.
Consequence: the registered equivalence gate (`test_pair_interpret_b3.py` / `.sbatch`) and the UniRef-scale B3 job cannot run in either mode, so "stock mode ≡ PAIR_R on synthetic+Swiss" is currently unestablished (blocking criterion: B3 stock not shown comparable to PAIR_R). This is a crash, not a silent wrong-result bug, but it must be fixed before any CARC submit.
Reviewer probe (not a fix; repo untouched): injecting `array` into the B3 module namespace in a throwaway process, stock mode was byte-equal to `PS.reference_pair` PAIR_R on three synthetic cases (`ins_del`, `header_format`, header-only-with-neighbors) at both (48,36) and (0,0), and `cf` mode gave `Δ'=0` on both header-only cases with `counterfactual_identity=true` in `B3_SUMMARY.json`. This indicates the remaining stock/cf logic is consistent on those cases; it does **not** substitute for the Swiss gate or a re-run after the file is actually corrected.

### Major

**MJ-1. B2 stop rules (invariance, (0,0) prediction) are registered but not enforced by `pair_interpret_b2.sbatch`.**
Protocol B2 stop: "any invariant quantity moves" and predicate 2 (`AC_*`, `W_added`, `W_sequence_changed`, `W_header_only_changed` identical to 14874901; `W_window_only` only moves) plus predicate 3 (at (0,0), `W_window_only=0`, `W=Δ`). The sbatch only gates byte-reproduction for (48,36) (lines 36–47). The three other radius jobs run to completion and exit 0 with no comparison against the 14874901 values. Violations would be detectable only by a human reading PAIR files afterward. Rated major (not blocking) because all inputs to the check are written to each `PAIR_*.txt` and the check is cheap; the stop rule exists in the protocol but not in the executable.

**MJ-2. No in-job integrity assertion on bound/frozen code or input digests; dirty-clone state is echo-only.**
Protocol lists input digests (`from_xml_2026_03.fasta` sha256 `75b84190…`, official gz md5 `0dd988dc…`) and requires bound `pair_stream.py` unchanged. None of the four sbatch files verifies `pair_stream.py`/frozen-module hashes or the input digests; `pair_interpret_b1/b2` print `clone_dirty` but do not fail on `yes`; `pair_interpret_b3` and `test_pair_interpret_b3` omit even `clone_dirty`. Assurance for B2 therefore rests on the (48,36) byte-repro only (which covers `pair_stream.py` at that one radius); B1 and B3 rely on the implicit count gates (header-only=4,001,496; |Δ'|=4,909,206). Compare 14874901, whose provenance recorded six bound hashes at clone snapshot.
Clean-state fact (verified here, *measured* via `git rev-parse`): `pair_stream.py`, `fast_update.py`, `nrec.py`, `update.py`, `contract.py`, `xml_to_fasta.py` blob ids are identical at `face7d6` and `09908fb`; this review does not extend to the CARC clone used at run time.

**MJ-3. B1 `parse_uniref_header` mis-splits names containing `=`, biasing `c_name` downward in the direction of H1.**
Name text is "tokens before the first token containing `=`". *Measured* probe: `"UniRef50_P1 Kinase (EC=2.7.1) n=2 Tax=X TaxID=1 RepID=Q"` → name `"Kinase"`, spurious field `"(EC": "2.7.1)"`. A change in text after an in-name `=` is counted under a spurious key, not under `c_name`, so `c_name` is undercounted exactly when H1's prediction ("name small relative to n/Tax/TaxID/RepID") is at stake. Union coverage is unaffected (spurious keys still enter `covered`), so the registered union predicate would not detect it. Spurious keys do appear in `c_k` output, but no reconciliation of "other"-key mass against `c_name` is specified. Prevalence of `=` in UniRef50 names is unknown to this reviewer.

### Minor

- **MN-1. H1 has no quantitative falsifier.** "c_name is small relative to…" has no threshold; the only registered stop is union < 4,001,496 / OOM / TIMEOUT. No B1 (or B3) memory/time prediction is registered. *Arithmetic estimate only, unmeasured:* B1 holds ~4.9M-row `delta_rows` dict plus two ~4M-entry header dicts; plausible peak is a few GiB, below 16G, but not registered.
- **MN-2. Whitespace-only header differences are invisible to B1.** `hdr.split()` collapses whitespace; a header-only Δ whose headers differ only in whitespace would yield an empty `diffs`, fall out of `covered`, and trip `B1_UNION_FAIL` (spurious stop). Cannot be distinguished from a real union failure without extra reporting.
- **MN-3. `PAIR_B3_cf.txt` is not labeled counterfactual inside the file.** Bound `write_pair_report` emits only `label: exploratory` and `xml03_* : 0` (xml skipped). Labeling (`counterfactual_identity=true`) lives in stdout, the sbatch echo, and `B3_SUMMARY.json`; the file name carries `cf`. Not presented as method identity anywhere reviewed, but the PAIR file alone could be misread as a stock result with zero xml03 stats.
- **MN-4. B3 equivalence test is narrow.** Only two synthetic cases plus Swiss (reusing `T.write_fa`), not the bound `test_pair_stream.py` suite; no (0,0) case, no `cf` sanity check (e.g., header-only change ⇒ Δ'=0). Swiss cases are included because the sbatch always supplies default paths (inputs not checked here).
- **MN-5. B3/test sbatch lack shared-checkout refusal** present in B1/B2, and nothing chains "stock gate PASS" to the UniRef-scale `cf` job; the protocol's "gate before UniRef-scale" is procedural only.
- **MN-6. Protocol §1 wording for (0,0).** "σ is only edge padding" is inaccurate: with `before=after=0` frozen `sigma` returns the constant `b"B:;A:"` (no `E<n>` segments), so `W_window_only=0` at (0,0) is near-tautological rather than an empirical test of H2. (B2 (8,8) and (16,32) are the informative points.)

### Checked and found sound (no finding)

- **Identity.** `identity_stock` = `sha256(utf8(hdr+"\n"+seq))`, identical to bound `index_release`. `identity_cf` = `sha256(utf8(acc+"\n"+seq))` is only reachable via `--mode cf`; summary and sbatch set `counterfactual_identity=true` only for cf.
- **Column layouts.** B1 reads `old.acc.by_acc` as `idx, acc, identity, seq_sha, hdr_sha, norm_sha` (uses `parts[1], [3], [4]`) and `w_delta_rows.by_acc` as `acc, seq_sha, hdr_sha, norm_sha, idx`; both match `index_release`/`classify_w`. B1's header-only rule (same seq_sha, different hdr_sha) matches `classify_w`. B3's `index_release_mode` writes the same six columns; `PS.ReleaseIndex(n, L, digests, lens, md5, acc_tsv, path)` argument order matches the class.
- **B2 uses bound `pair_stream.py`.** Invokes `python3 -I carc/sizing/pair_stream.py --before/--after/--pair-name` unmodified, with `--xml03`; (48,36) is compared against sha256 `8eb81ddc…61bb` and fails closed (`B2_REPRO_FAIL`, exit 2). Radii in the sweep are exactly (48,36)/(16,32)/(8,8)/(0,0) as registered (via `BEFORE`/`AFTER` env; one job per radius is operator-driven).
- **B3 arithmetic gate.** `pair_interpret_b3.sbatch` fails (`B3_DELTA_FAIL`, exit 2) if `delta_n != 4909206` in cf mode; expected value equals `AC_added + AC_sequence_changed` = 4,909,196 + 10 from `RESULTS_PAIR_STREAM_FULL.md`. B3 skips xml03 and passes xml zeros (same as `reference_pair(skip_xml=True)`), which is what the stock-vs-R test compares.
- **Resources.** All four sbatch files: `--cpus-per-task=2`, `--mem=16G`, `--partition=main`, `--constraint=epyc-7513`, `--account=biyik_1165`; time 8:00:00 (B1/B2/B3) and 2:00:00 (test). No raise above limits. Prior 14874901: 2:29:50 elapsed, MaxRSS 9.18 GiB (sampled lower bound) incl. xml03; B3/B1 omit or partly omit xml03.
- **Labels.** `s3=false`, `speed_claim=false`, `label=exploratory` present in B1/B2/B3/test outputs.

## 3. Frozen / bound file integrity (explicit check)

Commands (run in `/Users/joshuaterranova/Desktop/halo-p2-pilots`):

- `git merge-base --is-ancestor face7d6 09908fb` → yes.
- `git diff --stat face7d6 09908fb -- carc/sizing/pair_stream.py engineering/fast_update.py nrec/nrec.py halo/update.py halo/contract.py carc/sizing/xml_to_fasta.py` → **empty** (exit 0).
- `git log --oneline face7d6..09908fb -- carc/sizing/pair_stream.py` → **empty** (no commit touches it).
- `git diff --name-only 09908fb~1 09908fb` (implementer commit vs parent `3483bb6`) lists only the seven new files: `pair_interpret_b1.{py,sbatch}`, `pair_interpret_b2.sbatch`, `pair_interpret_b3.{py,sbatch}`, `test_pair_interpret_b3.{py,sbatch}`.
- `git rev-parse face7d6:<path>` vs `09908fb:<path>` identical for all six: `pair_stream.py` `8eee8db0…`, `fast_update.py` `ed4e49b7…`, `nrec.py` `a995f93e…`, `update.py` `d820a12b…`, `contract.py` `c030009b…`, `xml_to_fasta.py` `efa5e1e1…`.

**Result: `pair_stream.py` and the five frozen modules are untouched at `09908fb` relative to `face7d6` (and to the `09908fb` parent).** New code only imports them (`pair_stream` helpers: `iter_fasta_records`, `norm_header`, `_mark`, `_atomic_write_text`, `check_o7`, `compute_delta_nrec`, `accession_churn`, `classify_w`, `write_pair_report`, `ReleaseIndex`).

## 4. Verdict

**blocking == 0? NO (blocking = 1).**

Must change before CARC submit:

1. **BL-1:** `pair_interpret_b3.py` must import `array` (or otherwise define it) so `index_release_mode` runs; then re-run the stock-vs-R gate (`test_pair_interpret_b3.sbatch`: synthetic + Swiss) to green, and re-bind the corrected file hash for the UniRef-scale B3 job. The current `pair_interpret_b3.py` hash above is **not** approved for UniRef-scale.

Not blocking, but should be resolved or explicitly accepted by the owner before spending CARC hours: MJ-1 (automate B2 invariance/(0,0) checks or commit to a post-hoc check on the four PAIR files), MJ-2 (hash/digest/clean-clone assertions), MJ-3 (B1 name-vs-`=` handling or a registered caveat). B1 and B2 (`pair_interpret_b1.{py,sbatch}`, `pair_interpret_b2.sbatch`) have no blocking issue by the stated criteria; B3 cf must not be run until BL-1 clears.

Status: B1, B2: no blocking items. B3 (+test): blocked on BL-1.
