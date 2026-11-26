# Prediction: streaming pair analysis (exploratory)

s3=false. speed_claim=false. label=exploratory. Not a measurement until jobs finish.

## Memory (arithmetic unless marked measured)

Target: \(\widehat{M}_{\mathrm{peak}}\le 12\,\mathrm{GiB}=1.288\times10^{10}\,\mathrm{B}\) under `--mem=16G`.

| Stage | \(\widehat{M}\) | Basis |
|---|---|---|
| xml03 | ≤ 4 GiB | *Measured* peak class: 14470948 MaxRSS 3560436K on the same iterparse style |
| index old | ≤ 2.0 GiB | \(32n_0+4n_0\) digests+lens ≈ 1.40e9 B + parse buffer + TSV writers |
| index new | ≤ 2.2 GiB | \(32n_1+4n_1\) with \(n_1\approx4.12\times10^7\) ≈ 1.48e9 B |
| O7 / sorts | ≤ 2G sort + indices | `sort -S 2G` |
| Δ / N_rec | ≤ 6 GiB | both digest buffers (~2.6e9) + sorted old copy (~1.24e9) + index sets + sigma temps |
| AC / W | ≤ 2G sort + small sets | merge joins; no full accession dict |
| **Peak** | **≤ 12 GiB** | stages not co-resident at full size except digests kept for Δ/N_rec |

CPython str-list path for one release remains \(\approx 2.3\times10^{10}\,\mathrm{B}>16\,\mathrm{GiB}\) (*arithmetic*, `c5c72bf`) — that path is not used.

## Wall time (predicted, not measured)

| Stage | \(\widehat{t}\) |
|---|---|
| xml03 | ~1.5–2 h |
| index ×2 | ~2–4 h (two ~17 GB FASTA / gz streams) |
| Δ / N_rec | ~1–3 h (σ on retained indices) |
| AC + W + PAIR | ~0.5–1 h |
| **Total** | **≤ 8 h** (Slurm `--time=08:00:00`) |

## §6 prefix scale (arithmetic)

For MaxRSS\(_{\mathrm{stream}}(m)\) and MaxRSS\(_R(m)\) at \(m=2\times10^6\),

\[
\widehat{M}(n)\approx \mathrm{MaxRSS}(m)\cdot n/m
\]

with \(n=n_0=3.884\times10^7\). Record both MaxRSS values from the prefix job; do not treat the scale-up as a measurement of the full run.

## Pass / kill

- §6 equivalence failure → stop; finding, not a patch loop.
- Full-run sampled MaxRSS > 16G (OOM) → stop; do not silently raise `--mem`.
- Predicted peak revised above 12 GiB without a design change → stop and report.
