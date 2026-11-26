# Protocol amendment: streaming UniRef 2026_03→2026_04 pair analysis

Exploratory. Not S3. Not O1. No speed claim.

## Problem

Job 14471750 OOM'd under `--mem=16G` in the in-memory S2–S5 path of
`fb738fd:carc/sizing/xml_cluster_strip_2026_03.sbatch` (`S_OOM ∈ {S2,S3}`, most
likely S3; provenance `c5c72bf`). One release alone exceeds 16 GiB in Python
lists (arithmetic in that record). Raising the memory request is not a fix.

## Replacement

`carc/sizing/pair_stream.py` computes the same `PAIR_2026_03_2026_04.txt` (17
lines, same labels and order as `fb738fd` lines 188–207) with bounded memory:

| Stage | Work | Memory strategy |
|---|---|---|
| xml03 | original `iterparse` + `elem.clear()` | ~3.5G measured (14470948) |
| index | stream FASTA (= `read_fasta_fast` split) → `bytearray` digests + `array('I')` lens + acc TSV on disk | digests \(32n\) B + lens \(4n\) B |
| O7 | sorted digests + sorted accessions | external `sort -S 2G` |
| Δ / N_rec | membership via sorted digests; `nrec.sigma` on `DigestList` | no Python `dict` of all digests |
| AC churn | sort-merge on accession | external `sort -S 2G` |
| W class | window_only from sets; Δ rows sort-merge to old | external `sort -S 2G` |
| PAIR | assemble from stage JSON files | trivial |

Frozen modules are imported and never edited: `engineering/fast_update.py`,
`nrec/nrec.py`, `carc/sizing/xml_to_fasta.py`.

## Semantics (must match §3 / fb738fd)

- Parse \(P(f)\): split on `"\n>"`; `id=hdr.split()[0]`; `seq=rest.replace("\n","")`; no `\r` strip.
- Identity \(h(e)=\mathrm{SHA256}(\mathrm{utf8}(hdr\|"\n"\|seq))\); \(\ell=|seq|\).
- Selection \((B,A)=(48,36)\): \(\Delta=\{i:h(e^1_i)\notin H_0\}\), \(N_{\mathrm{rec}}\) via frozen `sigma`.
- O7: unique hashes and unique accessions per release, else refuse with the same `ValueError` text family as `selection`.
- AC_* and W_* rules and partition as in the original loop; format_only via `norm` (strip one `Cluster: `, then `\\`→`\`).
- `n_raw` / `contexts_fast` / `diff_fast` neighbor causes are not PAIR fields and are not computed.

## Pass predicate (§6)

For every registered case,

\[
\mathrm{PAIR}_{\mathrm{stream}}\equiv_{\mathrm{bytes}}\mathrm{PAIR}_R,\quad
\mathrm{SHA256}(\mathrm{sorted}\,\Delta)_{\mathrm{stream}}=\mathrm{SHA256}(\mathrm{sorted}\,\Delta)_R,\quad
\mathrm{SHA256}(\mathrm{sorted}\,N_{\mathrm{rec}})_{\mathrm{stream}}=\mathrm{SHA256}(\mathrm{sorted}\,N_{\mathrm{rec}})_R.
\]

Refusals must agree. A mismatch is a finding; do not tweak until green.

## Budget

Predicted peak \(\widehat{M}_{\mathrm{peak}}\le 12\,\mathrm{GiB}\) under a 16G Slurm request. Per-stage
numbers live in `PREDICTION_PAIR_STREAM.md`. A larger request needs a user go.

## Inputs (read-only)

- `/scratch1/jjt_373/halo-carc/exploratory/xml-cluster-strip-14470948/from_xml_2026_03.fasta`
- same dir `uniref50_2026_03.xml.gz`
- `/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz`

Do not write into the 14470948 directory. Do not re-convert.

## Full UniRef job

`carc/sizing/xml_cluster_strip_2026_03_stream.sbatch` — **not submitted until the user says go.**
