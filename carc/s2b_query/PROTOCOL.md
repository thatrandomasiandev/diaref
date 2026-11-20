# S2b query axis: protocol

E0 = E1 = Swiss-Prot 2026_03. Q0 is W1. Only the query axis changes. Development equality is not O1. O1, O8 and the global-dependency part of O6 stay open. Phase (c) of job 14387477 is not a sufficiency result. No timing is recorded and the result has no speed field.

Prediction: `PREDICTION.md`, written first.

## Radii and gate

Rho is parsed from the one Radii sentence ("The counted maxima are ...") in `research/phase2/CONTEXT_SOURCE.md`: (before_q, after_q, before_e, after_e) = (16, 31, 48, 36). The last line of `research/phase2/REVIEW_CONTEXT.md` that starts with `rho_blocking_total:` must be exactly `rho_blocking_total: 0`, or the driver refuses.

Halo is `fast_update.halo`. Query calls use (before_q, after_q). Reference calls use (before_e, after_e). `s2b.BEFORE`, `s2b.AFTER` and the record interval (i-16, i+32] are not used.

## Definitions

- Delta Q- is deleted queries. Delta Q+ is added queries. A modified query keeps its identifier, changes its sequence, and is in both.
- N_Q1(Delta Q) is the unchanged queries `fast_update.halo` returns around any changed index in the Q1 stream, plus the nearest retained neighbor of each pure deletion (the successor, else the predecessor).
- For q outside Delta Q+ and outside N_Q1, U_q is the subject ids on q's lines in Out(Q0, E). For q inside either, U_q is the subject ids of a discovery search of q against E.
- Publication is the concatenation, in query order, of one replay per group (`s2b.group_ranges(len(Q1), s2b.G)`). A group replays against the U_g subjects plus their reference halo, and keeps lines whose subject is in U_g (`s2b.candidate_bytes`).
- Stock searches pass no `--dbsize`. Discovery and replay pass `--dbsize` of the counted L. `create_tmpdir` runs before every DIAMOND subprocess.
- d is `multiset_delta` from `carc/shard/compare.py` on full lines, stock (Q1, E) against the publication.

## Verification (`--verify`, registered false)

It builds the Q1 files from W1 and does not run the main cells.

The flipping query is WP_000135625.1 against `sp|A4WNY6|ATP6_CERS5`. The boundary result `/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json` is read only for its public cells (the keys `cell_public` writes in `carc/boundary/driver.py`), and the pair is identified by `name` = ATP6_CERS5. Those cells carry no neighbor sequence and none is read. The carrying seed starts at query index 252 and spans 12 letters, and the 7 counts the letters after that span (`carc/attrib/STAGES.md`). The driver requires `len(q) = 252 + 12 + 7 = 271`, so the neighbor's first residue is index 272 = `len(q) + 1`, one past the record. Any other length refuses. If a cell lacks a public key, names another q or e, or the geometry fails, the driver exits before any DIAMOND call.

The compared searches are the full files against full Swiss-Prot, all with `--dbsize 209017843`:

- the full W1 file, run once (two replicates) and reused by every edit;
- each full edited Q1 file, two replicates over the same bytes.

The pair line is the set of twelve-field lines whose qseqid is q and whose sseqid is e. An edit is kept only when its pair line differs from W1's. q alone and window slices are not searched.

The stock HSP is the one W1 pair line whose query interval holds the carrying seed (0-based 252, 1-based 253). `delta = send - qend`; the start diagonal `sstart - qstart` is recorded beside it. With q at stream offsets 0..len(q)-1 and a separator at len(q), the successor's residue k is read position `p = len(q) + 1 + k`, and its partner is subject index `i(p) = p + delta`.

Edits on q's successor:

1. insert a query directly after q;
2. modify q's successor in place;
3. delete q's successor.

Insert and modify are built for `match` and `mismatch`, at every read position inside the edited record. `match(p)` is the subject letter at `i(p)`. `mismatch(p)` is the BLOSUM62 minimizer of that letter, ties broken by position in `ARNDCQEGHILKMFPSTWYV` (the matrix is in the driver). A position with no partner keeps its original letter: `i(p)` outside the subject, or a subject letter outside the twenty standard letters. The edited record starts from the successor's own letters, so an insertion has the successor's length and is otherwise the diagonal content. Unmodified records keep their bytes; W1 re-serialization must reproduce the W1 file bytes. Delete has no body, so it is built once and still verified with both replicates.

The blastp count is 2 (W1) + 5 edits x 2 = 12. A 13th is refused. A replicate difference stops.

If none survive, the outcome is UNCONSTRUCTIBLE and nothing further is built. So it is if no W1 stock HSP holds the carrying seed. The untargeted file (10 deletions, 10 insertions, 10 modifications, `random.Random(20261127)`, prediction d_full = 0 only) is a separate path and stays unbuilt.

## Reverse verification

After a forward UNCONSTRUCTIBLE, `--verify-reverse` (env `HALO_S2B_QUERY_VERIFY_REVERSE=1`) rebuilds the same five Q1 files and swaps direction: each former Q1 is the baseline and stock W1 is the later file (\(Q_0\) = edited, \(Q_1 = W_1\)). A modified query keeps its identifier, changes its sequence, and is in both \(\Delta Q^-\) and \(\Delta Q^+\) (so an ID-only set difference of size 0 is not the driver's \(\lvert\Delta Q^+\rvert\)). Keep criteria by clause:

- `modify:*`: keep when a line appears for the modified query itself (\(q \in \Delta Q^{\mathrm{mod}}\)). That exercises the modified-query rule, not the neighbor clause \(q \notin \Delta Q^+ \cup \Delta Q^{\mathrm{mod}}\).
- `delete:none` (an insertion once reversed): keep when a line appears for an unchanged query (\(q \notin \Delta Q^+ \cup \Delta Q^{\mathrm{mod}}\)). That exercises \(N_{Q_1}(\Delta Q)\).
- `insert:*`: same unchanged-query appearing rule as delete (a deletion once reversed).

The budget remains 12 `blastp`. Main cells stay gated on `EDITS_REMAIN`. Untargeted stays unbuilt in the verification job.

## Main cells (`--verified RESULT`)

Run only on the first surviving content per kind from an EDITS_REMAIN verification result. Q1 is rebuilt and its sha256 must match the verification. Matching controls:

| Edit (reversed) | Clause | Control cell |
|---|---|---|
| `modify:*` | modified-query rule | `without_mod`: treat the modified query as unchanged and reuse its old \(U_q\) |
| `delete:none` | \(N_{Q_1}(\Delta Q)\) | `without_N`: neighborhood queries keep Out(Q0, E) |
| `insert:*` | \(N_{Q_1}(\Delta Q)\) | `without_N` |

Every kind also runs the full rule. A control with d = 0 is UNEXERCISED, not a pass.

## Known limits, stated before any run

- The boundary result was not readable when this was written, so the loader was exercised on synthetic public cells only.
- The geometry is the one recorded in `carc/attrib/STAGES.md` (length 271, neighbor index 272). If the real q has another length the driver exits rather than guess.
- When the stock HSP is gapped, `delta_at_start` and `delta` differ. The written diagonal uses `delta` (the end of the HSP), because every edited position lies after q's end. Both are recorded.
- A subject letter outside the twenty standard letters is treated as no partner for both contents, so match and mismatch stay on the same positions.
- Twelve full-W1 searches at `--threads 2` are the dominant cost; the sbatch limit was not changed.
