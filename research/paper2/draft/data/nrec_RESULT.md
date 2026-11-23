# N_rec evaluation: result

Registration `97a0aa8` (`run_commit.txt`). The run used `python3 -I nrec/run_evaluation.py` into an empty `nrec/work/` (3.9 GB, git-ignored, not deleted). The full record is in `results/result.json` and the console output in `results/run.log`. One run, no redraws, no amendments. Frozen runners, earlier outcomes and diagnostic artifacts were checked by checksum and left unchanged.

## Conclusions (reported separately, as registered)
| Conclusion | Outcome |
|---|---|
| Construction | **PASSED**: 15/15 tests; N_raw ⊆ N_rec on all three real transitions |
| Coverage of known internal-context changes (reference + exploratory) | **COVERED**: 26/26 reference (20 test cases + 6 positive controls) and 2/2 exploratory |
| Coverage, query axis (outside the fixed-query contract) | COVERED: 28/28 (22 test + 6 controls). Reported separately; not part of the reference conclusion |
| Candidate completeness (M_rec = ∅) | **HELD** on W1, W2, W3, W4 |
| End-to-end output (rec output = stock, τ = 0) | **MATCHED** on W1, W2, W3, W4 |
| Correctness failures / invalid comparisons | none / none |

All four workloads passed every control:
- Fresh stock on E_0 reproduced each reused cache byte for byte.
- Both fresh stock runs on E_1 were identical to each other and to the historical oracle.
- Every stock and subset log reported one query block, `reference block 1/1`, and `Algorithm: Double-indexed`, which is condition (K) for these runs.
- The new code path with the raw rule equalled the frozen implementation in Δ, N, candidates, all three subset files and the output.

## Phase 1: construction
- **Unit tests:** 15/15 pass. The randomized check ran 2,000 trials: 379 entries in N_rec \ N_raw, 4,137 retained unselected entries checked against the simulated buffer, 0 violations. The negative control had 317 raw-rule misses.

**Real transitions** (no searches):

| Transition | Δ | removed | N_raw | N_rec | N_rec \ N_raw | N_raw \ N_rec | Δ⁺ raw → rec |
|---|---|---|---|---|---|---|---|
| Swiss-Prot 2026_01 → 2026_03 | 10,239 | 9,118 | 6,046 | 16,855 | 10,809 | **0** | 16,285 → 27,094 (+66%) |
| Deletion update (pilot 4d) | 0 | 71,968 | 113,628 | 145,099 | 31,471 | **0** | 113,628 → 145,099 (+28%) |
| Diagnostic reference X0 → X1 | 220 | 220 | 34 | 459 | 425 | **0** | 254 → 679 |

**Cause of N_rec \ N_raw:**
- *Real release:* 10,709 entries overlap a new or edited record; 100 lost a removed record; none have only retained records in their window.
- *Deletion update:* all 31,471 lost a removed record.
- *Diagnostic:* all 425 overlap an edited record.

In every case, the entries N_rec adds are exactly those whose byte reach covers a neighbor whose identity changed, with that neighbor's change lying outside the raw window. That is the mechanism the diagnostic exposed.

## Phase 2: coverage of the counterexamples
| Set | Cases with changed internal context | In N_rec | In N_raw | All cases in N_rec |
|---|---|---|---|---|
| Registered, reference axis | 26 (20 tests, 1 in the exploratory geometry; 6 positive controls) | **26** | 6 (the controls) | 220/220 |
| Exploratory (`explore.py`, `explore2.py`) | 2 (the AP k = 20, dist = 17 counterexample; the `explore.py` positive control) | **2** | 1 (the control) | 39/39 |
| Registered, query axis (outside contract) | 28 (22 tests, 6 controls) | 28 | 6 | 220/220 |

**Coverage is expected by construction.** Every constructed case edits a record inside the focal entry's byte reach, so the signature changes whether or not the internal bytes did. This phase shows that the rule includes every change actually observed. It does **not** show that N_rec captures internal-context changes that arise in other ways (Claim 2's assumptions).

## Phase 3: workloads
| Workload | T pairs | M_raw | M_rec | Raw output = stock | Rec output = stock | τ (rec) |
|---|---|---|---|---|---|---|
| W1 development (2026_01 → 03, pilot 4b queries) | 107,092 | 0 | **0** | yes | **yes** | 0 |
| W2 held-out (same transition, validation queries) | 105,798 | 0 | **0** | yes | **yes** | 0 |
| W3 deletion update (pilot 4d) | 93,618 | 0 | **0** | yes | **yes** | 0 |
| W4 masking counterexamples (diagnostic X0 → X1) | 317 | 0 | **0** | yes | **yes** | 0 |

**The raw arm also succeeded on all four workloads.** Its defect was not exercised at the output level on these inputs. As registered, **this is not evidence that the repair is unnecessary.** In W4, which contains the 20 reference-axis masking counterexamples, no focal output differed in the original diagnostic either. The cases were not redesigned to produce an output difference.

## Costs (descriptive; one run per arm, fixed order, no manifest)
| | W1 raw | W1 rec | W2 raw | W2 rec | W3 raw | W3 rec |
|---|---|---|---|---|---|---|
| Δ⁺ | 16,285 | 27,094 | 16,285 | 27,094 | 113,628 | 145,099 |
| Discovery DB entries | 32,382 | 42,417 | 32,382 | 42,417 | 242,386 | 289,834 |
| Discovery DB letters (M) | 12.77 | 16.19 (+27%) | 12.77 | 16.19 (+27%) | 89.17 | 104.77 (+17%) |
| Candidate pairs (= |T|) | 107,092 | 107,092 | 105,798 | 105,798 | 93,618 | 93,618 |
| Replay DB entries / letters (M) | 92,582 / 35.24 | same | 86,594 / 33.20 | same | 81,492 / 31.05 | same |
| Replay query records (query halo) | 992 (123) | same | 985 (116) | same | 991 (135) | same |
| T_update, s: frozen raw / new-path raw / rec | 9.21 / 10.21 / 10.51 | | 9.26 / 10.46 / 10.87 | | 13.73 / 14.75 / 15.37 | |
| Peak RSS of the arm process, GiB (rec) | 2.2 | | 2.1 | | 2.0 | |
| Peak DIAMOND child RSS, MiB: raw / rec | 233 / 233 | | 216 / 218 | | 403 / 463 | |

**Where the time goes:**
- *Candidates:* the extra Δ⁺ entries yielded **no new candidate pairs** on these workloads. The candidate set, replay database and query halo are identical under both rules. All of the added cost is in discovery and diffing.
- *Discovery search:* +0.19 s (W1), +0.25 s (W2), +0.90 s (W3).
- *Signatures:* computing σ for both releases adds about 1.1–1.5 s to the diff stage. The new-path arms compute both N_raw and N_rec, so their diff stage is the same under either rule.
- *Totals:* against the frozen raw arm, the rec arm took 14% (W1), 17% (W2) and 12% (W3) longer in total, in single runs. Both parse the old FASTA, so these times are **not comparable to the 1.88× warm-manifest benchmark, and that speedup is not claimed for the repaired method.**
- *Memory:* the arm process's peak RSS (about 2 GiB) comes from holding both releases in memory. It is similar under both rules.

## What this does and does not establish
- **Established for these runs:**
  - The repaired selection is a superset of the historical one (proved; also checked on real data).
  - It includes every observed internal-context change.
  - Candidate completeness held, and the final output was byte-identical with τ = 0, on two real-release query sets, a constructed deletion update, and the constructed masking-counterexample update.
- **Conditional (Claim 2):** equal signatures imply equal fingerprint-visible boundary bytes under per-record transformation (R)(i) and single-block layout (K). Lemma 1 then holds with N_rec, still under (D), (G), (L) and (O).
- **Not established:**
  - untraced boundary reads;
  - other masking modes, algorithms, or multi-block layout (O4);
  - algorithm switching at scale (O6);
  - output ordering (O5);
  - any speed claim.
- **Not tested:** whether the raw rule ever loses a pair in practice. No workload exercised its defect at the output level.

## Remaining proof obligations
- O1 (L): unchanged.
- O3: replaced. The requirement is now on N_rec, via Claim 2, with (K) as the new explicit hypothesis.
- O4 (block layout; now also the (K) hypothesis for selection): open.
- O5 (output order): open.
- O6 (globals, `--algo`): open.
- O7: duplicate hashes are now rejected explicitly by `nrec.selection`; the frozen path still does not check them.
- O8 (determinism): open.
- New: (K) is checked from logs per run, not proven. A manifest that stores identities and lengths, so that N_rec can use a warm path, is not built or measured.
