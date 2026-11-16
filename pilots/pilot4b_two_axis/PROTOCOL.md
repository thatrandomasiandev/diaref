# Pilot 4b: pre-registered two-axis cross-release halo replay

Prepared 2026-11-16. Registration is the git commit containing this protocol, runner, and
synthetic checks; record that commit before the first DIAMOND search. No pilot 4b searches
were used to choose this protocol. All outputs are PILOT / `not_a_result: true`.

## Revision history (before any search)
- `63dac2c`: initial registration (Codex).
- Extension (this commit), reviewed before any pilot 4b search: adds the P_neither arm
  (completing the 2×2 halo matrix); requires the controls to expose coupling on both axes, else
  INCONCLUSIVE; adds full-update timing next to search-only timing; states that Δ⁺ tests are
  separate. The draw, inputs, radii and main arm are unchanged. The registration of record is
  the extension commit.

## Question and prior evidence
Does cross-release replay preserve the complete new-release DIAMOND output when both the
reference subset and the query subset carry their original file-order neighbors?
Pilot 4 remains KILL. Its post-hoc query-halo repair motivates this independent draw and is
not confirmatory evidence. Stock is defined by the entire selected query file in its fixed
order, not by isolated queries or by the entire source genome.

## Locked inputs and draw
- DIAMOND 2.2.5, pilot 1 binary md5 `f2671a9f9a3ab3e42c8e65bea223212b`.
- Swiss-Prot 2026_01 compressed FASTA md5 `5245b19456d9a063b13c46602269bc5f`:
  574,627 entries, 208,482,574 letters.
- Swiss-Prot 2026_03 compressed FASTA md5 `bc9d398533e6df582b563c6c03093bd0`:
  575,748 entries, 209,017,843 letters.
- GCF_002853805.1 protein FASTA md5 `b170d133266427c46d87d99284e1fda3`.
  Reconstruct pilot 1's 300 indices with `Random(20261017)`. From the remaining indices,
  reconstruct pilot 4's 1,000 with `Random(20261202)`. Exclude both sets. Select 1,000 with
  `Random(20261117).sample(remaining, 1000)`, then sort indices into source-file order.
  No resampling after examining output, including after an INCONCLUSIVE outcome.
- Duplicate query or reference identifiers are a control failure. Store query indices and
  query-file md5; source hashes identify the runner, protocol and pilot 1 helper dependency.

Fixed search arguments inherited from pilot 1: `--min-score 40 -k 0 --motif-masking 0
-b 2.0 --comp-based-stats 1 --threads 2`, 12-column outfmt 6. All discovery/replay searches
pin `--dbsize 209017843`; stock searches use their full database without this override.
Use a new empty work directory; existing databases and search outputs must not be reused.

## Definitions and procedure
Entry identity, raw-residue context comparison, separator accounting, Δ, and Δ⁺ follow
pilot 4. Main radii are 16 before / 32 after on **both** inputs. Halos preserve file order
and include enough whole neighboring records to cover the radius, traversing short entries.
Each candidate's own neighborhood must be covered even when it is another candidate's halo.

1. Search the complete fixed query file against old stock to fill the cache.
2. Search the same file against new stock twice. These complete-query outputs are the oracle;
   no sampled-query stock oracle is used.
3. Discovery searches **all 1,000 queries** against Δ⁺ plus its reference halo, filtering to
   subjects in Δ⁺. Query context is already intact because no queries are removed.
4. For each query q, C_q is cached hits on stable subjects outside Δ⁺ plus discovery hits.
   U is the union of C_q. Q is the ordered set of queries with nonempty C_q.
5. Replay searches Q plus its **query halo in the fixed 1,000-query file**, against U plus its
   reference halo in the new release. Filter away rows of halo-only queries and halo-only
   subjects. Count retained pairs whose subject is not in C_q as tripwire violations;
   retain these rows for comparison rather than silently hiding them.
6. Compare retained rows against new stock as an ordered list of exact lines. No sorting,
   rounding, or E-value rewriting. Preserve missing/extra line multisets and the full filtered
   output; order-only mismatches also fail equality.

## Arms
**Halo matrix (all four combinations; Δ⁺ selection, 16/32):**
| Arm | Reference halo | Query halo | Role |
|---|---|---|---|
| **P** | yes | yes | main |
| **P_noquery** | yes | no | control: exposes the **query** axis |
| **P_nohalo** | no (discovery and replay) | yes | control: exposes the **reference** axis |
| **P_neither** | no | no | control: exposes any neighbor coupling |

**Other arms (descriptive; they don't affect the outcome):**
| Arm | Definition |
|---|---|
| S_old | Complete-query old stock/cache fill |
| S_new, S_new2 | Complete-query new stock, two searches for determinism |
| P_delta | Δ-only selection; both halos retained |
| P_48 | 48/48 contexts and halos on both inputs |
| Naive | Cached stable rows plus discovery rows, without replay |

The three non-P matrix arms are the controls. If P_delta is exact, report "Δ⁺ was not exercised by this
draw." **Targeted tests of Δ⁺ necessity are a separate, separately registered pilot**; nothing
here is evidence for or against Δ⁺. P_48 is a sensitivity check, not an opportunity to replace a
failing main radius.

## Outcomes, in precedence order
1. **CONTROLS_FAILED:** any input identity/count/uniqueness check fails, or S_new differs from
   S_new2. Missing inputs or a failed external command abort the run and cannot yield PASS.
2. **KILL:** P differs from S_new (including ordering), or its noncandidate-pair tripwire is nonzero.
   This takes precedence over an unexercised negative control or insufficient row count.
3. **INCONCLUSIVE:** fewer than 10,000 S_new rows, or the controls don't expose neighbor coupling
   on **both** axes. That means any of: P_noquery byte-identical (query axis unexposed),
   P_nohalo byte-identical (reference axis unexposed), or P_neither byte-identical. The reason
   names the unexposed axis. Failure of the controls is an expectation, not a guarantee for a
   random draw. An INCONCLUSIVE draw is not redrawn.
4. **PASS:** otherwise: P is byte-identical to S_new as an ordered list of lines, tripwire zero,
   row floor met, and all three control arms differ from S_new.

A KILL is preserved. Diagnose missing/extra rows using saved outputs, candidate/selection
membership, query neighborhoods and reference contexts. Any revised method or query draw
requires a separately registered follow-up; it cannot change this outcome.

## Recorded quantities and limits
Record diff counts and cause breakdown, candidate and halo query counts, reference subset
entries/letters, row/pair discrepancies, and the halo matrix.

**Timing (arm P), reported side by side:**
| Quantity | Update (P) | Stock (new release) |
|---|---|---|
| Search only | discovery + replay searches | full search |
| + database builds | + subset FASTA writes and `makedb` | + full FASTA write and `makedb` |
| **Full update** | parse new release + Δ/Δ⁺ diff + entire arm wall (candidate building, halos, query file, builds, searches, filtering) | full FASTA write + `makedb` + search |
| Full update incl. old parse | the above + parse old release (an implementation that stores old hashes and contexts in the cache wouldn't pay this) | — |

The reported speedups are search-only, with subset builds, full update vs. stock total, and full
update including old parse vs. stock total. Excluded: cache fill (S_old), comparison against
stock, arms other than P, and the 48/48 diff. Single laptop timings are descriptive, not
speed claims.

Raw-residue contexts may miss masking-induced changes near edited neighbors. Whole-record
halos do not establish a universal bound on masking, blocking, ordering, or other tool behavior.
A PASS supports this pinned configuration and draw; it does not prove general correctness,
validate automatic radius inference, establish Δ⁺ necessity, or extend to default top-N limits.

## Execution after registration
From the project root:

```sh
python3 -I pilots/pilot4b_two_axis/test_protocol_logic.py
# Record the registration commit before invoking this experiment:
git rev-parse HEAD > pilots/pilot4b_two_axis/run_commit.txt
python3 -I pilots/pilot4b_two_axis/two_axis_pilot4b.py
```

The runner writes `work/pilot4b.json` and per-arm output files. Preserve the registration
commit alongside archived results. Tests use synthetic records and a fake search adapter;
they do not invoke DIAMOND or inspect pilot 4b outcomes.
