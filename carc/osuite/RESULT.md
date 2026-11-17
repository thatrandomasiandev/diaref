# CARC suite: result

**Run identity.** Registration `38d7d66` (`run_commit.txt`), committed 18:34:42. Job **14307624** was submitted
at 18:34:49 PST on 2026-11-16. It ran on an `epyc-7513` node and finished COMPLETED (exit 0) in 6 min 35 s,
using 11 min 58 s of CPU. Slurm's MaxRSS for the batch step was 1.55 GB.

**Registered code.** The checkout ran commit `38d7d66`. All recorded source hashes equal the registration table.
The production binary was `598df3d1…`, and the qualification gate (14307538 QUALIFIED) passed.

**Record.** `results/result.json` (complete) and `results/job-14307624.out`.

One run. No reruns, no revisions, no part failed with an infrastructure error.

## Results by part
**P1, O7 identities (7/7 as registered).**
- *Refusal cases:* duplicate query id; duplicate id in the old release; duplicate id in the new release; duplicated
  entry in the new release; a `\x01` header whose parser id differs from DIAMOND's.
  - All five were REFUSED with CONTRACT_REFUSAL.
  - DIAMOND was never invoked in the update directory, and nothing was published.
- *Allowed cases:* a reverse-ordered release, where every entry matches across releases; and a query id equal to a
  reference id. Both were PUBLISHED, with output equal to fresh CARC stock and τ = 0.

**P2, O4 detector (passed).** With `-b 0.0002` on 846,114 reference letters and 308,771 query letters, the log
showed query blocks {1, 2} and reference blocks 1/5–5/5, and `check_log` refused. The contract's log check
therefore detects real multi-block runs, on both axes.

**P3, O6.**
- *Algorithm switch (passed):* the 417,500,417-letter database was refused by `check_preconditions`. Run directly,
  DIAMOND chose **Query-indexed**, both with θ and with θ + `--dbsize 209017843`. This confirms from execution
  what the source shows: `--dbsize` does not pin the algorithm choice.
- *`--no-ranking` observation (descriptive):* on 2026_03 with the held-out queries, θ and θ + `--no-ranking` gave
  byte-identical output (105,798 rows), with 0 pairs found by only one of them. On this input, the ranking
  heuristic did not change stock output.

**P4, O5 ordering: EXACT; ties exercised.**
- *Output:* the stock output had 166 rows, the two stock runs were byte-identical, the update was PUBLISHED, its
  output was byte-identical to stock, τ = 0 and M = ∅.
- *Ties:* 18 groups (108 rows) tie on (query, e-value, bit score). In 4 of the 6 constructed tie groups, the copies'
  relative positions differ between E1 and the replay database.
- *Coverage:* 30 rows on tie copies, 24 on duplicated queries, and 9 on duplicated-domain targets, with at most one
  row per pair.

**P5, real-release matrix: 4/4 EXACT** (CARC stock against the CARC maintained update):
| Workload | stock rows | Δ | N_raw | N_rec | candidate pairs | replay entries | query halo | rows dropped by filter | update wall (s) |
|---|---|---|---|---|---|---|---|---|---|
| W1 dev | 107,092 | 10,239 | 6,046 | 16,855 | 107,092 | 92,582 | 123 | 2 | 19.9 |
| W2 held-out | 105,798 | 10,239 | 6,046 | 16,855 | 105,798 | 86,594 | 116 | 1 | 19.2 |
| W3 deletion | 93,618 | 0 | 113,628 | 145,099 | 93,618 | 81,492 | 135 | 3 | 28.8 |
| W4 diag ref | 317 | 220 | 34 | 459 | 317 | 692 | 249 | 0 | 0.5 |

- *Every workload:* the two stock runs were byte-identical, the update was PUBLISHED with I, A, K, τ = 0 and
  completed all true, and the output was byte-identical to stock with M = ∅.
- *Stock search wall times:* 17–22 s on the full releases.
- *Dropped rows:* the "rows dropped by filter" column counts replay rows whose query is a halo-only query or whose
  subject is outside U. The filter removed them, and they are absent from stock. **The filter's exclusion step
  (Proposition 1, part 3) was exercised on real data**: W1, W2 and W3 produced such rows.
- *Timing:* wall times are recorded only to size later jobs. They are not a benchmark.

**P6, cross-platform observation.** For W1–W3, the CARC stock outputs on both releases are **byte-identical** to the
Mac's historical files (Apple M4 Pro, NEON, Apple clang build). This is an observation only. It was not a
prerequisite, and Mac exactness was not inherited.

## Classification of the obligations (CARC, θ_CARC, production binary `598df3d1…`, single-block layout)
| Obligation | Classification | Basis |
|---|---|---|
| **O7** identities | **ENFORCED AS A CONTRACT RESTRICTION** | *Source:* DIAMOND prints the id cut at the first delimiter and enforces no uniqueness. *Wrapper:* `check_records` runs per input before any indexed structure, search or cache use. *Tests:* 14 unit tests, the qualification rejection, and P1 7/7 |
| **O4** block layout (K) | **ENFORCED AS A CONTRACT RESTRICTION** | *Source:* single-block bound and delimiter/padding layout traced. *Wrapper:* pre-search bounds, a post-search check of every progress line, cache stock facts, provisional output. *Tests:* the x86 layout dump (diagnostic build) and the P2 detector. Multi-block layouts are outside the contract and remain OPEN as a capability |
| **O6** globals | **database size → E-values:** DISCHARGED WITHIN THE STATED CONTRACT (pinned `--dbsize`). **Algorithm switch:** ENFORCED (refuse ≥ 256 MiB; log check; P3 confirmed the switch is real and not pinned by `--dbsize`). **Block count:** ENFORCED (O4). **Ranking chunk multiplier:** DISCHARGED WITHIN THE CONTRACT (equals 1 below 3×10⁹ letters). **Output-info counts:** no effect on the 12 fields. **Threads:** fixed by θ. **Adaptive ranking with early termination (per-query target set):** **OPEN**. The source shows a non-local mechanism (`extend.cpp:116–156, 273–336`) that θ does not neutralize, and only finite observations bear on it (P5 exact; P3 `--no-ranking` equal on one input). Overall: **OPEN (one item)** | `carc/O_REPORT.md` |
| **O5** output order | **DISCHARGED WITHIN THE STATED CONTRACT, given content fidelity (Prop. 1 part 2)** | *Source:* a total order on (e-value, score, block id) within a query; a ReorderQueue by query index; no length sort under θ; one HSP per pair; subsets preserve relative order. *Tests:* P4 with exercised ties. Content fidelity itself rests on O1, O2 and O6 |
| **O1** bounded locality | **OPEN** | The stage-1 radius (16, 32) is re-established for the executed AVX2 path. Other boundary reads are untraced, and the O6 ranking item is a non-local dependence in source. Neither is falsified by any observation |
| **O8** determinism | **SUPPORTED BY FINITE TESTS ONLY** | Repeated stock runs were byte-identical in every CARC workload, at 2 threads on one node type |
| O2 per-record representation | DISCHARGED WITHIN THE STATED CONTRACT (unchanged) | The source is architecture-independent C++ for tantan and encoding. The x86 layout dump agrees |
| O3 (raw ⇒ internal) | FALSIFIED (unchanged; Mac diagnostic). Replaced by N_rec and Lemma 2, whose hypothesis (K) is now enforced | — |

**Not established.** Candidate completeness and bounded locality in general; behavior on other node types,
thread counts, `--max-hsps` ≠ 1, explicit `--algo`, databases ≥ 256 MiB, and multi-block layouts. No performance
claim. The full benchmark was not rerun.
