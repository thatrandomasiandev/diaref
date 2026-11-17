# CARC suite: O7 → O4 → O6 → O5, then the real-release matrix (registered)

Registration is the git commit containing this file, `run_osuite.py` and `carc/jobs/osuite.sbatch`. It must
precede the job submission, and `run_commit.txt` records it. One run under Slurm into a fresh directory.
No redraws, no case revisions after any result, no reruns of failed parts. Every measurement is kept.

## What ran before registration (disclosed; development or qualification, not this suite)
- **Builds:** 14307409 (failed: sqlite3.h missing), 14307427 (failed: manifest `grep` under `pipefail`), and
  14307442 (both binaries built and linked; the job then exited 2 at the `--log` probe step). No searches
  except the build job's two-record probe.
- **Runtime dispatch probes:** 14307508 (script error), 14307529 and 14307534 (`carc/QUALIFICATION.md`). A tiny θ search on 3,000 entries and 50 queries under gdb. Purpose:
  establish the executed fingerprint path.
- **Qualification:** attempts 14307509, 14307530 and 14307535 were invalid controls. **14307538 QUALIFIED**
  (`carc/QUALIFICATION.md`; `carc/qualify.py`). Its parts:
  - unit tests;
  - the x86 layout dump with the diagnostic build;
  - one synthetic end-to-end control (3,000 Swiss-Prot 2026_01 entries, 60 development queries);
  - two fault-injection rejection tests (a duplicate query id, and a removed cache row that forces the tripwire).
- **Not run before registration:** none of the cases below.
- **Draft commits:** draft versions of this protocol and runner were committed earlier (8bfc09f, 6a30284,
  08d0e1c) together with qualification fixes. They were never executed. The registration is the commit that
  `run_commit.txt` names.

## Production identity and configuration (frozen)
- **Executable:** `build/diamond-14307442/diamond/build/diamond`, SHA-256
  `598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e`. The runner refuses any other.
- **Source and build:** DIAMOND v2.2.5 `6dc5717` (tree `0315bcd`), unmodified. Built with gcc 13.3.0, cmake 3.29.4,
  Release `-O3 -DNDEBUG`, no `-march`; sqlite 3.43.2 linked statically; zlib from the system;
  libstdc++ from the gcc 13.3.0 module (loaded by `carc/env.sh`). Manifest: `carc/BUILD_MANIFEST.md`.
- **Platform:** `epyc-7513` nodes (AMD EPYC 7513, avx2, no avx512). The fingerprint path is established in
  `carc/O_REPORT.md`.
- **Options θ_CARC:** `--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2 --outfmt 6
  qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore`. Subset searches add
  `--dbsize <letters(E_1)>`.
- **Maintained implementation:** `halo/contract.py`, `halo/update.py`, `halo/test_halo.py`, with SHA-256s recorded in
  the result. They use the frozen `engineering/fast_update.py` and the registered `nrec/nrec.py` unchanged.
- **Allocation:** 1 node, 1 task, 4 CPUs, 24 GB, 2 h, `epyc-7513`, account `biyik_1165`, partition `main`.

**Publication condition (maintained code):** publish ⇒ I ∧ A ∧ K ∧ (τ = 0) ∧ completed.
- **I:** identity checks pass on the old release, the new release and the queries, before any indexed
  structure or search.
- **A:** every search's log shows `Algorithm: Double-indexed`, with the database under 256 MiB.
- **K:** single block. Before each search, letters must be within bounds. After it, the progress lines
  must show query block set {1} and reference block set {1/1} on every line; the block size must be 2×10⁹;
  and the target count must be unlimited. The cache's stock run must carry the same verified facts.
- **τ:** the noncandidate-pair tripwire.

Otherwise the status is REFUSED: either CONTRACT_REFUSAL, or EXECUTION_FAILURE if a command failed. The
output stays `update_output.provisional.m8`, if one was written. **These guards do not establish candidate
completeness (Lemma 1) or bounded locality (O1); determinism (O8) remains an assumption.**

## Implementation and test hashes at registration
| File | SHA-256 |
|---|---|
| `halo/contract.py` | `63aa178d5d732ba14fd55c0048af169f782de0dd5067589e6e89777c20e68a74` |
| `halo/update.py` | `8ac3c4dc3c3cd4d17583f1c00862aca7879092559885c2c978e12c98ddf21df7` |
| `halo/test_halo.py` | `bceb53bc9b29bb8c03608ab9359871e3da96f729722180151cd56470a15dd6f2` |
| `nrec/nrec.py` | `ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2` |
| `nrec/test_nrec.py` | `6c90fb67bc807599a7233cbb988b65af9c79804cf0c9d8a7ba417a4ee8a411de` |
| `engineering/fast_update.py` | `1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627` |
| `carc/osuite/run_osuite.py` | `a2759a0738739225b19496ddc6ddcdfc49c25bd1dd1e0316a59489882647b6d1` |
| `carc/jobs/osuite.sbatch` | `746b4101535b26133c425534f86d97677a344b3e53230f7456db01209bd61804` |
| `carc/env.sh` | `c29b55412651e2e6f5bde63196410156d57ddb56ec28b23a91dc2eca194bc303` |

The runner records the same hashes in `result.json`. Any difference from this table means the suite ran
code other than the registered code.

## Parts (in this order) and expected controls
**P1, O7 identities.**
- *Setup:* E0 is the first 2,000 Swiss-Prot 2026_03 entries; E1 is E0 with 10 point edits (seed 20261118); Q is
  the first 100 development queries.
- *Refusal cases* (expected CONTRACT_REFUSAL, no DIAMOND invocation in the update directory, nothing
  published):
  - a duplicate query id;
  - a duplicate id within the old release;
  - a duplicate id within the new release;
  - a duplicated entry (same header and sequence) within the new release;
  - a new-release header containing `\x01`, where the parser id differs from DIAMOND's printed id.
- *Allowed cases* (expected PUBLISHED, output equal to fresh CARC stock, τ = 0):
  - the new release is the old one in reverse order, so every entry matches across releases;
  - a query whose id equals a reference id.

**P2, O4 block detector.** DIAMOND with `-b 0.0002` (a detector control, not a configuration), on 3,000 entries
and the 1,000 development queries. Expected: the log shows more than one query block and more than one
reference block, and `check_log` refuses.

**P3, O6.**
- *Algorithm switch:* a database of about 418 M letters (2026_01 followed by 2026_03, with ids prefixed).
  Expected: `check_preconditions` refuses. DIAMOND is also run directly with θ and with θ + `--dbsize 209017843`,
  and the selected algorithm is recorded (descriptive).
- *`--no-ranking` observation* on 2026_03 with the held-out queries, against θ: bytes, rows, and pairs found by
  only one. This is a separately identified configuration; descriptive only.

**P4, O5 ordering.** A constructed update, defined before any search (seed 20261117):
- six groups of three identical reference copies under distinct ids;
- three duplicated queries, each with two extra copies;
- three duplicated-domain targets;
- E1 deletes every 7th base entry, inserts 120 records and edits 30, so subset positions shift, with
  halo-only records between tied candidates;
- Q is 400 development queries plus the duplicates.

Expected:
- EXACT: PUBLISHED, update output equal to the first stock run byte for byte (ordered, unsorted), the two
  stock runs identical, τ = 0, and M = ∅;
- **and** the ties exercised: at least one group of tied stock rows, and at least one tie group whose relative
  positions differ between E1 and the replay database. Otherwise O5's test is INCONCLUSIVE.

**P5, real-release matrix** (maintained update):
- W1: 2026_01 → 2026_03 with the development queries;
- W2: the same transition with the held-out queries;
- W3: the deletion update (must reproduce md5 `d483be09…`);
- W4: the diagnostic X0 → X1 with the held-out queries.

For each: fresh CARC stock on E0 as the cache, fresh stock on E1 twice, and the update. EXACT under the P4 rule.
The inputs are reused from earlier Mac work (disclosed); the Mac results are **not** inherited.

**P6, cross-platform observation.** The CARC stock outputs for W1–W3 are compared with the Mac's historical
files (bytes and pair sets). This is not a prerequisite.

## Outcomes and stopping rules
- **Start condition:** the suite starts only if qualification job 14307538's `qualify.json` says QUALIFIED
  (checked by `osuite.sbatch`).
- **No stopping between parts:** every part runs. A part that raises is recorded as INFRASTRUCTURE_FAILURE and
  not retried in this registration.
- **Labels:**
  - correctness failure: an EXACT requirement fails on a supported, PUBLISHED case, or a supported case is
    refused because of the tripwire;
  - contract refusal: an expected refusal;
  - unexpected refusal: a supported case refused for any other reason, reported as such and not counted
    as a correctness failure;
  - invalid control: P2 or P3 detection failing.
- **Obligation classification:** each obligation is classified afterwards as one of DISCHARGED WITHIN THE STATED
  CONTRACT, ENFORCED AS A CONTRACT RESTRICTION, SUPPORTED BY FINITE TESTS ONLY, OPEN, or FALSIFIED. The source
  argument, the wrapper enforcement and the experimental evidence are kept apart.

## Limits
- One binary, one node type, one thread count.
- The ties are constructed.
- `--max-hsps` other than 1, multiple blocks, databases of 256 MiB or more, and explicit `--algo` are outside
  θ_CARC.
- No timing comparison is made.
