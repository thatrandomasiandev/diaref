# Protocol: UniRef PAIR interpretation counterfactuals (Part B)

exploratory. s3=false. speed_claim=false. Not O1.

Method identity stays `sha256(utf8(header + '\n' + sequence))`. Every alternative
identity below is a **labeled counterfactual**, not a proposed result.

Frozen imports only: `engineering/fast_update.py`, `nrec/nrec.py`,
`carc/sizing/xml_to_fasta.py`, bound `carc/sizing/pair_stream.py` (read-only).

Inputs (read-only on CARC):

- `from_xml_2026_03.fasta` sha256 `75b84190495cfa2585767c6e09e001cf9cd18b5200d921b0fbbbcdd0d0c3d6bc`
- official 2026_04 `.gz` md5 `0dd988dc772143255691f30c0fb9e396`
- `uniref50_2026_03.xml.gz`
- 14874901 `work/` (delta indices, acc TSVs, PAIR)

Resources per job: 2 CPUs, 16G, ≤8 h, `epyc-7513`, `biyik_1165`, `main`.

---

## §1 reminder (binding)

\(B,A\) are **letter/separator positions** in the stream (frozen `nrec.sigma`), not
record counts. Radius \((0,0)\) means empty before/after regions → \(\sigma\) is only
edge padding; for retained identities, \(\sigma\) is identical across releases iff the
focal record’s own identity is unchanged and no neighbor segments enter — so
`W_window_only` must be 0 at \((0,0)\).

---

## B1 — Header field attribution (tests H1)

**Question.** Among the 4,001,496 header-only \(\Delta\) records, which UniRef header
fields differ (name text vs `n=` / `Tax=` / `TaxID=` / `RepID=` / other)?

**Method.** Join 14874901 `w_delta_rows.by_acc` (or rebuild from acc TSVs) with
classification header-only; stream old/new headers from the two FASTAs for those
accessions only (or from stored hdr digests + re-parse by streaming both FASTAs
once, selecting header-only Δ by index). Parse each header into name text (tokens
before the first `key=`) and `key=value` fields.

**Predicate.**

\[
\Big|\bigcup_k\{a:\text{field }k\text{ differs}\}\cup\{a:\text{name differs}\}\Big|
= 4{,}001{,}496.
\]

Report \(c_k\), \(c_{\mathrm{name}}\), and a co-occurrence table.

**Prediction.** \(c_{\mathrm{name}}\) is small relative to \(c_{n}\) / \(c_{\mathrm{Tax}}\) /
\(c_{\mathrm{TaxID}}\) / \(c_{\mathrm{RepID}}\) (H1). Exact counts unknown before the run.

**Stop.** Union \(< 4{,}001{,}496\), or OOM/TIMEOUT.

**Jobs.** ≤2.

---

## B2 — Radius sweep (tests H2)

**Question.** Does `W_window_only` fall with the \(\sigma\) letter budget while \(\Delta\)
and non-window W causes stay fixed?

**Radii.** \((B,A)\in\{(48,36),(16,32),(8,8),(0,0)\}\).  
Justification: (48,36) is the production / full-run radius; (16,32) is the
§6 Swiss alternate and the common engineering default in `nrec`; (8,8) is a
strictly smaller letter budget; (0,0) is the degenerate empty-window bound from
§1 (predict `W_window_only=0`). No substitution.

**Method.** Bound `pair_stream.py` unchanged (`--before`/`--after` only). Accept
xml03 ~1.36 h per job; do not patch the bound code to skip it.

**Predicates.**

1. Reproduction: \(\mathrm{PAIR}_{(48,36)}\equiv_{\mathrm{bytes}}\) file with sha256
   `8eb81ddc36d2f60adb7588e876865e903fc1fa3ac32815c897d333ca6a4d61bb`.
2. Invariance across all four radii: `AC_*`, `W_added`, `W_sequence_changed`,
   `W_header_only_changed` (and thus \(|\Delta|\) from those three) identical to
   14874901. Only `W_window_only` (hence `W_abs`) may move.
3. At \((0,0)\): `W_window_only = 0` and \(W=\Delta\) (*prediction* from §1).

**Report.** \(|W|/n_1\) and `W_window_only`/\(n_1\) per radius.

**Stop.** (48,36) not byte-identical to 14874901 PAIR; any invariant quantity moves;
OOM/TIMEOUT.

**Jobs.** 4 (one per radius).

---

## B3 — Counterfactual identity \(h'\) (header metadata out of the hash)

**Question.** If identity ignored header metadata,
\(h'(e)=\mathrm{SHA256}(\mathrm{utf8}(\mathrm{id}\,\|\,\texttt{"\\n"}\,\|\,\mathrm{seq}))\),
what is \(|W'|/n_1\) at (48,36) vs 0.954?

**Expected arithmetic for \(\Delta'\):**

\[
|\Delta'| = \texttt{AC\_added}+\texttt{AC\_sequence\_changed} = 4{,}909{,}206.
\]

**Method.** New wrapper only: imports frozen modules + bound `pair_stream` helpers;
does not edit them. Outputs labeled `counterfactual_identity=true`.

**Equivalence gate (before UniRef-scale).** Wrapper with \(h\) (stock identity) must
reproduce \(\mathrm{PAIR}_R\) byte-for-byte on §6 synthetic + Swiss-Prot cases.

**Stop.** Equivalence failure with \(h\); \(|\Delta'|\neq 4{,}909{,}206\); OOM/TIMEOUT;
reviewer blocking \(>0\).

**Jobs.** §6-style test jobs + 1 UniRef-scale after review.

**Separate reviewer** binds file hashes before the UniRef-scale B3 job.
