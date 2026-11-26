# Independent review: PAIR interpretation B1–B3

exploratory. s3=false. speed_claim=false. Not O1. Reviewer wrote none of the code under review. Findings only; no fixes applied by the reviewer.

- Revision history of this review:
  - Round 1: implementer tip `09908fb222325059fba1fd77b93c2b76eba569df`, review commit `19711ca` — blocking 1, major 3, minor 6.
  - **Round 2 (this file, current): implementer fix tip `6c8004afe160974ba415b9015a6c81b5af71e013`** — blocking 0, major 1, minor 6.
- Registration commit: `3483bb665edba6052b5b269c74cf20ac0c4b3656`
- Bound `pair_stream.py` lineage: `face7d6` (ancestor of `6c8004a`: yes)

## 1. Binding (sha256 of file contents at `6c8004a`)

Computed with `git show 6c8004a:<path> | shasum -a 256`. These supersede the round-1 hashes (`09908fb`).

| File | sha256 at `6c8004a` | Changed since `09908fb`? |
|---|---|---|
| `carc/sizing/PROTOCOL_PAIR_INTERPRET.md` | `f930054b381ec11b7b310ed7e6e700962b744c259f24cbc2d38f90b1e6053fd8` | no |
| `carc/sizing/pair_interpret_b1.py` | `52213bc6cdd85ebc0785cfcf7dbe4a7930db612d6a051e255a647c457cee4774` | yes (MJ-3 fix) |
| `carc/sizing/pair_interpret_b1.sbatch` | `f2ff4f78d75271af2abbeda97ce9c452fa6e3f41ae1908fd2c8d588b2a5fc24a` | no |
| `carc/sizing/pair_interpret_b2.sbatch` | `52e391bffd7d7fa6297399e6cc4756d5c1b35927c282abae0fb336079818c0fc` | yes (MJ-1 fix) |
| `carc/sizing/pair_interpret_b3.py` | `6121265a5eabd1e2b89521085387fb16a5340f0ab0549f629061c5b56088b45f` | yes (BL-1 fix) |
| `carc/sizing/pair_interpret_b3.sbatch` | `44ddd9b44e2fc6f42246c652a36ad5861b98526ddfb5bbf0837a716f53ed88b6` | yes (checkout refusal, clone_dirty) |
| `carc/sizing/test_pair_interpret_b3.py` | `01000ec092e6343eb11d6e9ba3f662e6106b95188f9feddc6db4b175a087a6cf` | no |
| `carc/sizing/test_pair_interpret_b3.sbatch` | `e9692278ed4e38c7f241da569bec5dad5cbc4b9e229bbb3f36d2a4c9dbe28444` | yes (checkout refusal, clone_dirty) |

Cross-reference (not under review): bound `carc/sizing/pair_stream.py` = `8d420ee4df73e8066790e51f63a89f27e5fbccb2ee2dd0e8dc920f53b436df55` (git blob `8eee8db0870987fccaf817f21d31681d928e0cea`), unchanged.

`PROTOCOL_PAIR_INTERPRET.md` at `6c8004a` is byte-identical to the registration commit `3483bb6` (`git diff --quiet 3483bb6 6c8004a -- <file>` → unchanged).

Files changed between `09908fb` and `6c8004a` (`git diff --name-only`): the five code files above plus `REVIEW_PAIR_INTERPRET.md` (round-1 review). Nothing else.

## 2. Findings (round 2)

**Counts: blocking = 0, major = 1, minor = 6.**

Method (round 2): read the full `git diff 19711ca 6c8004a` (63 insertions, 14 deletions across 5 files); `bash -n` on all four sbatch files (pass); pyflakes on the three Python files (only `tempfile` unused in the unchanged `test_pair_interpret_b3.py`); local probes in `/tmp` only (no repo writes, no jobs). Swiss-Prot and UniRef-scale inputs were not available locally, so those paths remain **not verified** by this review.

### Round-1 items: disposition

| ID | Round-1 rating | Status at `6c8004a` | Evidence |
|---|---|---|---|
| BL-1 `import array` missing in B3 | blocking | **Resolved** | `import array` now present (diff line in `pair_interpret_b3.py`). *Measured*, unpatched file, local: `test_pair_interpret_b3.py` with Swiss unset → `case=ins_del ok=True`, `case=header_format ok=True`, `all_ok: true`. Extra probe (no monkeypatching): stock ≡ `PS.reference_pair` PAIR_R byte-for-byte on a header-only-with-neighbors case and a sequence-change+added case, each at (48,36), (16,32), (8,8), (0,0). `cf` mode: header-only case → Δ'=0 (= `AC_added+AC_sequence_changed`=0); seq-change+added case → Δ'=2 (=2); `counterfactual_identity=true` in `B3_SUMMARY.json`. |
| MJ-1 B2 stops not enforced | major | **Resolved** | New heredoc gate in `pair_interpret_b2.sbatch` compares `AC_added/AC_removed/AC_sequence_changed`, `W_sequence_changed`, `W_header_only_changed`, `W_header_only_format_only`, `W_added` to the 14874901 values (4909196 / 2505699 / 10 / 10 / 4001496 / 0 / 4909196) and requires `W_window_only=0` at (0,0); exits 2 with `B2_INVARIANT_FAIL`. *Measured* by extracting the block verbatim and running it on constructed PAIR files: 14874901 PAIR at (48,36) → `B2_INVARIANT_PASS` rc=0; `W_added` off by one at (16,32) → `B2_INVARIANT_FAIL` rc=2; `W_window_only=5` at (0,0) → FAIL rc=2; `W_window_only=0` at (0,0) → PASS rc=0. The `\\n` in the unquoted heredoc reaches Python as `"\n"` (verified by output). |
| MJ-2 no in-job hash/digest assertion; dirty echo-only | major | **Open (partially addressed)** | `clone_dirty` is now echoed in all four sbatch files (B3 and test added), plus shared-checkout refusal in B3/test. Still no assertion on bound/frozen file hashes, no input-digest check, and `clone_dirty=yes` does not abort. See MJ-2 below. |
| MJ-3 B1 `=` in name mis-split | major | **Resolved** | `parse_uniref_header` now treats only `n`, `Tax`, `TaxID`, `RepID` as fields. *Measured*: `"… Kinase (EC=2.7.1) n=2 Tax=X TaxID=1 RepID=Q"` → name `"Kinase (EC=2.7.1)"`, fields `{n,Tax,TaxID,RepID}`; `"… Tax=Foo (strain K=12) TaxID=1 …"` → `Tax="Foo (strain K=12)"`; multi-word `Tax=Homo sapiens` still correct. Union predicate and `field_keys` handling unchanged. |
| MN-5 B3/test lack shared-checkout refusal | minor | **Partially resolved** | Refusal added; chaining of stock-gate PASS to cf job still procedural only (remaining MN-5). |

### Blocking

None.

### Major

**MJ-2 (open). No in-job integrity assertion on bound/frozen code or input digests; dirty-clone is echo-only.**
Protocol lists input digests (`from_xml_2026_03.fasta` sha256 `75b84190…`, official gz md5 `0dd988dc…`) and requires bound `pair_stream.py` unchanged. No sbatch verifies `pair_stream.py`/frozen-module hashes or those digests, and `clone_dirty=yes` does not fail the job. Remaining assurance: B2's (48,36) byte-repro and the new invariant gate (which together cover `pair_stream.py` behavior at each radius and the input pair via counts); B1's header-only=4,001,496 count gate; B3's |Δ'|=4,909,206 gate. Not blocking under the stated criteria (no frozen/bound file is edited; B2 does call the bound `pair_stream.py`), but the owner should either add the assertions or record that the run-time clone provenance (`clone_sha`, `clone_dirty` echoed in logs) is the accepted evidence. Repo-state fact, verified here: `pair_stream.py`, `fast_update.py`, `nrec.py`, `update.py`, `contract.py`, `xml_to_fasta.py` blob ids are identical at `face7d6` and `6c8004a`; this review does not extend to the CARC clone used at run time.

### Minor (unchanged from round 1 unless noted)

- **MN-1. H1 has no quantitative falsifier.** "c_name is small relative to…" has no threshold; only registered stops are union < 4,001,496 / OOM / TIMEOUT. No B1/B3 memory/time prediction is registered. *Arithmetic estimate only, unmeasured:* B1 peak a few GiB, below 16G.
- **MN-2. Whitespace-only header differences are invisible to B1.** `hdr.split()` collapses whitespace; such a Δ would fall out of `covered` and trip `B1_UNION_FAIL` (spurious stop). Unchanged by the MJ-3 fix.
- **MN-3. `PAIR_B3_cf.txt` is not labeled counterfactual inside the file.** Bound `write_pair_report` emits only `label: exploratory` and `xml03_*: 0`. Label lives in stdout, sbatch echo, `B3_SUMMARY.json`, and the file name.
- **MN-4. B3 equivalence test is narrow.** Two synthetic cases plus Swiss (not the bound `test_pair_stream.py` suite); no (0,0) case and no `cf` sanity case inside the test; `tempfile` imported unused. (My round-2 local probe covers (0,0), (8,8), (16,32) and a `cf` check, but is not part of the repo test.)
- **MN-5. Nothing chains "stock gate PASS" to the UniRef-scale `cf` job.** Protocol "gate before UniRef-scale" remains procedural (shared-checkout refusal now present).
- **MN-6. Protocol §1 wording for (0,0).** "σ is only edge padding" is inaccurate: with `before=after=0`, frozen `sigma` returns the constant `b"B:;A:"`, so `W_window_only=0` at (0,0) is near-tautological, not an informative test of H2. The B2 gate now enforces it, which is harmless but should not be reported as evidence for H2.

Observation (not a finding): the B2 gate also asserts `W_header_only_format_only=0` (a 14874901 value, radius-independent, not named in the registered predicate) and does not directly assert `W=Δ` at (0,0); `W_window_only=0` implies `W=Δ` by partition.

### Checked and found sound (no finding)

- **Identity.** `identity_stock` = `sha256(utf8(hdr+"\n"+seq))`, same as bound `index_release`. `identity_cf` = `sha256(utf8(acc+"\n"+seq))` only via `--mode cf`; `counterfactual_identity=true` only for cf (stdout, sbatch echo, `B3_SUMMARY.json`).
- **Column layouts.** B1 reads `old.acc.by_acc` as `idx, acc, identity, seq_sha, hdr_sha, norm_sha` and `w_delta_rows.by_acc` as `acc, seq_sha, hdr_sha, norm_sha, idx`; `PS.ReleaseIndex(n, L, digests, lens, md5, acc_tsv, path)` order matches; B3 index writes the same six columns.
- **B2 uses bound `pair_stream.py`** unmodified with registered radii (48,36)/(16,32)/(8,8)/(0,0) via `BEFORE`/`AFTER`; (48,36) byte-repro vs `8eb81ddc…61bb` fails closed.
- **B3 gate.** cf mode fails (`B3_DELTA_FAIL`, exit 2) if `delta_n != 4909206` (= 4,909,196 + 10).
- **Resources.** All four sbatch: `--cpus-per-task=2`, `--mem=16G`, `--partition=main`, `--constraint=epyc-7513`, `--account=biyik_1165`; 8:00:00 (B1/B2/B3), 2:00:00 (test). Unchanged by the fix commit; none raised.
- **Labels.** `s3=false`, `speed_claim=false`, `label=exploratory` present in B1/B2/B3/test outputs.

## 3. Frozen / bound file integrity (explicit check, re-run at `6c8004a`)

- `git merge-base --is-ancestor face7d6 6c8004a` → yes.
- `git diff --stat face7d6 6c8004a -- carc/sizing/pair_stream.py engineering/fast_update.py nrec/nrec.py halo/update.py halo/contract.py carc/sizing/xml_to_fasta.py` → **empty**.
- `git log --oneline face7d6..6c8004a -- carc/sizing/pair_stream.py` → **empty**.
- `git rev-parse face7d6:<path>` vs `6c8004a:<path>` identical for all six: `pair_stream.py` `8eee8db0…`, `fast_update.py` `ed4e49b7…`, `nrec.py` `a995f93e…`, `update.py` `d820a12b…`, `contract.py` `c030009b…`, `xml_to_fasta.py` `efa5e1e1…`.
- `git diff --name-only 09908fb 6c8004a` touches no frozen/bound file.

**Result: `pair_stream.py` and the five frozen modules are untouched at `6c8004a` relative to `face7d6` and relative to the `09908fb` parent lineage.**

## 4. Verdict

**blocking == 0? YES.**

Submit gating (exploratory; owner decides on MJ-2):

- **B1** (`pair_interpret_b1.py` + `.sbatch`): no blocking items; may submit. Caveats: MN-1, MN-2.
- **B2** (`pair_interpret_b2.sbatch`, four jobs, one per radius): no blocking items; may submit. Invariant gate and (48,36) repro are enforced in-job.
- **B3 stock-equivalence test** (`test_pair_interpret_b3.py` + `.sbatch`): no blocking items; may submit. It is the registered gate and must be green (all cases `ok=True`, including Swiss) before the UniRef-scale job.
- **B3 UniRef-scale `cf`** (`pair_interpret_b3.py` + `pair_interpret_b3.sbatch`): bound hashes in §1 are approved for it, **conditional on** the stock-equivalence test above passing on the CARC clone at `6c8004a`-equivalent file contents. Not to be submitted before that.

Open before/while spending CARC hours (non-blocking): MJ-2; minors MN-1..MN-6. Any later change to a §1 file invalidates its hash binding.
