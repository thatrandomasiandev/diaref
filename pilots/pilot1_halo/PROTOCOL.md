# Pilot 1: does a halo of file-order neighbors make DIAMOND subset replay exact?

Status: **DRAFT, not frozen.** Freeze by committing this file (and `halo_pilot1.py`) before
the first search. Label every output `PILOT` / `not_a_result: true`, as in v1.
Pilot data must stay disjoint from any later measured draw.

## Question
TARE v1 (pilot `g2_options.json`) showed that replaying 300 queries against only the subjects
they hit (subset U) loses 6 of 31,377 stock rows. Each lost row came back when exactly one
file-order neighbor was added. The neighbor was never itself a hit.

**Does adding the file-order halo of every entry in U, keeping release order, pinning `--dbsize`,
and dropping rows whose subject is a halo-only entry, reproduce the stock body byte for byte?**

This is the go/no-go for the paper. If halo replay is not exact on v1's own failing case,
direction 1 is dead or must change.

## Inputs (all pinned; the script stops if any check fails)
| Input | Identity |
|---|---|
| DIAMOND | 2.2.5, built from source tag `v2.2.5` (Mac). v1 Mac binary md5 `711d4c7b29e24c3fd6ec6a288ec1d326`; record ours, which may differ |
| Swiss-Prot 2026_03 | `uniprot_sprot_2026_03.fasta.gz`, 93,801,562 bytes; 575,748 entries; 209,017,843 letters |
| Queries | `GCF_002853805.1` protein FASTA; `sorted(random.Random(20261017).sample(range(n), 300))`; v1's file `e1_q.faa` had md5 `3e5efa5cbd22b83c5533d5c0bec6f9e9`. A mismatch is recorded, not fatal (the outcome is then about our draw, not v1's). |

## Command (identical to v1 g2 default)
```
diamond blastp --db DB --query Q --out OUT --min-score 40 -k 0 --motif-masking 0 \
  -b 2.0 --comp-based-stats 1 --threads 2 --outfmt 6 qseqid sseqid pident length \
  mismatch gapopen qstart qend sstart send evalue bitscore
```
Subset arms add `--dbsize 209017843` (the full release's letters), as v1 did.

## Arms
| Arm | Database | Rows kept | Expected |
|---|---|---|---|
| **A** stock | full 2026_03 | all | 31,377 rows if the query draw matches v1 |
| **A2** stock repeat | same DB, second search | all | byte-identical to A (control) |
| **B** subset | U = subjects in A, release order | all | ≥1 missing row (v1: 6). If 0, the test is **blind** → INCONCLUSIVE |
| **C** halo (main) | U ∪ H(16 before, 32 after) | subject ∈ U | **body == A → PASS** |
| **C0** halo unfiltered | same DB as C | all | report extra rows from halo entries (informational) |
| **R** radius sweep | U ∪ H(b, a) for (b, a) ∈ {(0,0), (8,0), (16,0), (0,16), (0,32), (16,16), (16,32), (48,48)} | subject ∈ U | dose-response. Expect exact only when b ≥ 16 and a ≥ 32 |
| **N** random pad (must-fail) | U ∪ \|H\| random non-adjacent entries (seed 20261201) | subject ∈ U | ≥1 missing. If N is exact, the effect isn't attributable to adjacency → INCONCLUSIVE |
| **BC** boundary-check reference | full DB with `--hamming-dist-boundary-check` | all | differs from A (v1: 40 rows dropped). Quantifies what the existing flag costs relative to default output |

**Halo H(b, a):** for each entry in U, walk predecessors in file order, adding whole entries until
the added residues plus one separator byte per entry reach ≥ b. Do the same for successors up to
≥ a. Short entries make this transitive. The subset is written in release order.

## Outcomes (decided before running)
- **CONTROLS_FAILED:** A ≠ A2, or any input check fails. Nothing else is interpreted.
- **INCONCLUSIVE:** B loses no rows (blind), or N is exact (not attributable), or A has fewer
  than 10,000 rows.
- **PASS:** C body equals A byte for byte, B loses ≥1 row, and N loses ≥1 row.
- **KILL:** C differs from A. Record every differing row with its subject's distance to the
  entry boundaries and its neighbors. Direction 1 needs rethinking before more work.
- The R sweep and BC arm are descriptive only; they don't change the outcome.

## Also recorded (pilots 3 and 4 piggyback, descriptive)
- Count and fraction of 2026_03 entries shorter than 16 and 32 residues (transitive-halo pressure).
- |H| / |U|, total subset letters, wall time per arm.

## Not decided by this pilot
- Cross-release replay (cache at 2026_01 → 2026_03, Δ⁺ selection). That's pilot 4.
- Whether a truncated halo (only the 16/32 boundary residues as synthetic entries) works. That
  would test whether neighbor masking state matters. It's pilot 1b, only if C passes.
- Thread counts, block sizes other than `-b 2.0` (one reference block), other sensitivity modes.

## Where it runs
This Mac (v1 ran g2 here; full search ≈ seconds to minutes at 300 queries). About 2 GB disk.
No cluster needed.
